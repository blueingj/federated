import argparse
import copy
import csv
import json
import os
import random
import time
from dataclasses import asdict, dataclass
from typing import Dict, Iterable, List, Tuple

os.environ.setdefault("LOKY_MAX_CPU_COUNT", str(os.cpu_count() or 1))

import numpy as np
import torch
import torch.nn as nn #神经网络模块
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    classification_report,
    f1_score,
    precision_score,
    recall_score,
)
"""
accuracy              准确率
balanced_accuracy     平衡准确率
classification_report 每类 precision / recall / F1
f1_score              F1
precision_score       精确率
recall_score          召回率
"""
from sklearn.cluster import KMeans #kmeans聚类算法
from torch.utils.data import DataLoader, Subset

from data_loader import load_csv_data, load_mqtt_data#导入数据加载函数

@dataclass #生成结构配置表，训练结束后，把本次实验参数完整保存到 experiment_config.json
class ExperimentConfig:
    data_source: str
    preset: str
    data_path: str
    train_file: str
    test_file: str
    label_col: str
    drop_cols: str
    use_full_mqtt: bool
    max_train_samples: int
    max_test_samples: int
    model: str
    hidden_dim: int
    num_blocks: int
    dropout: float
    algorithm: str
    aggregator: str
    partition: str
    alpha: float
    num_clients: int
    rounds: int
    local_epochs: int
    batch_size: int
    lr: float
    weight_decay: float
    fedprox_mu: float
    dynamic_prox: bool
    heterogeneity_lambda: float
    feddwc_clusters: int
    robust_update_weighting: bool
    update_clip_norm: float
    update_clip_factor: float
    class_weighted: bool
    malicious_clients: int
    attack: str
    attack_scale: float
    seed: int
    device: str
    results_dir: str

class ResidualBlock(nn.Module):#残差模块
    def __init__(self, dim: int, dropout: float):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(dim, dim),
            nn.BatchNorm1d(dim),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(dim, dim),
            nn.BatchNorm1d(dim),
        )
        self.activation = nn.GELU()

    def forward(self, x):#前向传播
        return self.activation(x + self.net(x))#残差连接

class ResidualTabularIDS(nn.Module):#主模型，基于残差块设计的全连接网络
    def __init__(self, input_features: int, num_classes: int,
                 hidden_dim: int = 128, num_blocks: int = 2, dropout: float = 0.2):
        super().__init__()
        self.input = nn.Sequential(
            nn.Linear(input_features, hidden_dim),
            nn.BatchNorm1d(hidden_dim),
            nn.GELU(),
        )
        self.blocks = nn.Sequential(*[
            ResidualBlock(hidden_dim, dropout) for _ in range(num_blocks)
        ])
        self.classifier = nn.Sequential(
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, num_classes),
        )

    def forward(self, x):
        x = self.input(x)
        x = self.blocks(x)
        return self.classifier(x)

def set_seed(seed: int):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def get_labels(dataset) -> np.ndarray:
    if hasattr(dataset, "labels"):
        labels = dataset.labels
        return labels.cpu().numpy() if hasattr(labels, "cpu") else np.asarray(labels)
    if isinstance(dataset, Subset):
        parent = get_labels(dataset.dataset)
        return parent[np.asarray(dataset.indices)]
    return np.asarray([int(dataset[i][1]) for i in range(len(dataset))])


def _rebalance_empty_clients(client_indices, rng):
    for client_id, indices in enumerate(client_indices):
        if len(indices) > 0:
            continue
        donor_id = int(np.argmax([len(x) for x in client_indices]))
        if len(client_indices[donor_id]) <= 1:
            continue
        move_pos = rng.integers(0, len(client_indices[donor_id]))
        indices.append(client_indices[donor_id].pop(move_pos))
    return client_indices


def split_dataset_for_clients(dataset, num_clients=5, iid=True,
                              partition=None, alpha=0.5, seed=None):
    """Split a dataset into IID, Dirichlet Non-IID, or label-shard clients."""
    total_size = len(dataset)
    rng = np.random.default_rng(seed)
    indices = np.arange(total_size)

    if partition is None:
        partition = "iid" if iid else "label_shard"

    if partition == "iid":
        rng.shuffle(indices)
        client_indices = [idx.tolist() for idx in np.array_split(indices, num_clients)]
    elif partition == "dirichlet":
        labels = get_labels(dataset)
        client_indices = [[] for _ in range(num_clients)]
        for cls in np.unique(labels):
            cls_indices = np.where(labels == cls)[0]
            rng.shuffle(cls_indices)
            proportions = rng.dirichlet(np.repeat(alpha, num_clients))
            split_points = (np.cumsum(proportions)[:-1] * len(cls_indices)).astype(int)
            for client_id, split in enumerate(np.split(cls_indices, split_points)):
                client_indices[client_id].extend(split.tolist())
        client_indices = _rebalance_empty_clients(client_indices, rng)
        for idx in client_indices:
            rng.shuffle(idx)
    elif partition == "label_shard":
        labels = get_labels(dataset)
        sorted_indices = indices[np.argsort(labels)]
        client_indices = [idx.tolist() for idx in np.array_split(sorted_indices, num_clients)]
    else:
        raise ValueError(f"Unknown partition: {partition}")

    return [Subset(dataset, client_idx) for client_idx in client_indices]


def stratified_limit(dataset, max_samples: int, seed: int):
    if not max_samples or max_samples <= 0 or max_samples >= len(dataset):
        return dataset

    rng = np.random.default_rng(seed)
    labels = get_labels(dataset)
    selected = []

    for cls in np.unique(labels):
        cls_indices = np.where(labels == cls)[0]
        quota = max(1, int(round(max_samples * len(cls_indices) / len(labels))))
        quota = min(quota, len(cls_indices))
        selected.extend(rng.choice(cls_indices, quota, replace=False).tolist())

    if len(selected) > max_samples:
        selected = rng.choice(selected, max_samples, replace=False).tolist()
    elif len(selected) < max_samples:
        remaining = np.setdiff1d(np.arange(len(dataset)), np.asarray(selected), assume_unique=False)
        extra = min(max_samples - len(selected), len(remaining))
        selected.extend(rng.choice(remaining, extra, replace=False).tolist())

    rng.shuffle(selected)
    return Subset(dataset, selected)


def build_model(args, input_features: int, num_classes: int):
    return ResidualTabularIDS(
        input_features=input_features,
        num_classes=num_classes,
        hidden_dim=args.hidden_dim,
        num_blocks=args.num_blocks,
        dropout=args.dropout,
    )


def state_dict_cpu(model: nn.Module) -> Dict[str, torch.Tensor]:
    return {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}


def compute_class_weights(dataset, num_classes: int) -> torch.Tensor:
    labels = get_labels(dataset)
    counts = np.bincount(labels, minlength=num_classes).astype(np.float32)
    safe_counts = np.maximum(counts, 1.0)
    weights = counts.sum() / (num_classes * safe_counts)
    weights[counts == 0] = 0.0
    return torch.tensor(weights, dtype=torch.float32)


def class_distribution(dataset, num_classes: int) -> np.ndarray:
    labels = get_labels(dataset)
    counts = np.bincount(labels, minlength=num_classes).astype(np.float64)
    total = counts.sum()
    if total <= 0:
        return np.ones(num_classes, dtype=np.float64) / num_classes
    return counts / total


def js_divergence(p: np.ndarray, q: np.ndarray, eps: float = 1e-12) -> float:
    p = np.asarray(p, dtype=np.float64) + eps
    q = np.asarray(q, dtype=np.float64) + eps
    p = p / p.sum()
    q = q / q.sum()
    m = 0.5 * (p + q)
    kl_pm = np.sum(p * np.log(p / m))
    kl_qm = np.sum(q * np.log(q / m))
    return float(0.5 * (kl_pm + kl_qm))


def client_heterogeneity_scores(client_datasets, num_classes: int) -> List[float]:
    global_counts = np.zeros(num_classes, dtype=np.float64)
    client_counts = []

    for dataset in client_datasets:
        labels = get_labels(dataset)
        counts = np.bincount(labels, minlength=num_classes).astype(np.float64)
        client_counts.append(counts)
        global_counts += counts

    global_dist = global_counts / max(global_counts.sum(), 1.0)
    scores = []
    for counts in client_counts:
        dist = counts / max(counts.sum(), 1.0)
        scores.append(js_divergence(dist, global_dist))
    return scores


def train_one_client(model: nn.Module,
                     train_data,
                     global_state: Dict[str, torch.Tensor],
                     args,
                     class_weights: torch.Tensor,
                     device: torch.device,
                     prox_mu: float = 0.0) -> Tuple[Dict[str, torch.Tensor], float]:
    model.to(device)
    model.train()
    loader = DataLoader(train_data, batch_size=args.batch_size, shuffle=True, drop_last=False)
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=args.weight_decay)
    criterion = nn.CrossEntropyLoss(
        weight=class_weights.to(device) if args.class_weighted else None
    )

    total_loss = 0.0
    steps = 0
    for _ in range(args.local_epochs):
        for data, target in loader:
            data = data.to(device)
            target = target.to(device)
            optimizer.zero_grad()
            loss = criterion(model(data), target)

            if prox_mu > 0:
                prox = torch.zeros((), device=device)
                for name, param in model.named_parameters():
                    prox = prox + torch.sum((param - global_state[name].to(device)) ** 2)
                loss = loss + 0.5 * prox_mu * prox

            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), max_norm=10.0)
            optimizer.step()
            total_loss += float(loss.detach().cpu())
            steps += 1

    return state_dict_cpu(model), total_loss / max(steps, 1)


def evaluate_accuracy_only(model: nn.Module, dataset, batch_size: int, device: torch.device) -> float:
    loader = DataLoader(dataset, batch_size=batch_size, shuffle=False)
    model.to(device)
    model.eval()
    correct = 0
    total = 0

    with torch.no_grad():
        for data, target in loader:
            logits = model(data.to(device))
            pred = torch.argmax(logits, dim=1).cpu()
            correct += int((pred == target).sum())
            total += int(target.numel())

    return correct / max(total, 1)


def aggregate_states(client_states: List[Dict[str, torch.Tensor]],
                     client_sizes: List[int],
                     method: str,
                     trim_ratio: float = 0.1) -> Dict[str, torch.Tensor]:
    if not client_states:
        raise ValueError("No client states to aggregate.")

    total = float(sum(client_sizes))
    aggregated = copy.deepcopy(client_states[0])

    for key in aggregated:
        base = client_states[0][key]
        if not torch.is_floating_point(base):
            aggregated[key] = base.clone()
            continue

        stacked = torch.stack([state[key].float() for state in client_states], dim=0)
        if method == "mean":
            weights = torch.tensor(client_sizes, dtype=torch.float32).view(-1, *([1] * (stacked.ndim - 1)))
            value = (stacked * (weights / total)).sum(dim=0)
        elif method == "median":
            value = stacked.median(dim=0).values
        elif method == "trimmed_mean":
            sorted_values = stacked.sort(dim=0).values
            trim = int(len(client_states) * trim_ratio)
            if trim > 0 and len(client_states) > 2 * trim:
                sorted_values = sorted_values[trim:-trim]
            value = sorted_values.mean(dim=0)
        else:
            raise ValueError(f"Unknown aggregator: {method}")

        aggregated[key] = value.to(dtype=base.dtype)

    return aggregated


def flatten_update(client_state: Dict[str, torch.Tensor],
                   global_state: Dict[str, torch.Tensor]) -> torch.Tensor:
    chunks = []
    for key in client_state:
        if torch.is_floating_point(client_state[key]):
            chunks.append((client_state[key].float() - global_state[key].float()).reshape(-1))
    return torch.cat(chunks) if chunks else torch.zeros(1)


def weighted_average_subset(client_states: List[Dict[str, torch.Tensor]],
                            weights: List[float]) -> Dict[str, torch.Tensor]:
    total = float(sum(weights))
    if total <= 0:
        weights = [1.0 for _ in weights]
        total = float(sum(weights))

    aggregated = copy.deepcopy(client_states[0])
    for key in aggregated:
        base = client_states[0][key]
        if not torch.is_floating_point(base):
            aggregated[key] = base.clone()
            continue
        value = torch.zeros_like(base, dtype=torch.float32)
        for state, weight in zip(client_states, weights):
            value += (weight / total) * state[key].float()
        aggregated[key] = value.to(dtype=base.dtype)
    return aggregated


def aggregate_feddwc_states(client_states: List[Dict[str, torch.Tensor]],
                            client_sizes: List[int],
                            client_scores: List[float],
                            global_state: Dict[str, torch.Tensor],
                            n_clusters: int,
                            seed: int,
                            robust_update_weighting: bool = False,
                            update_clip_norm: float = 0.0,
                            update_clip_factor: float = 3.0) -> Dict[str, torch.Tensor]:
    """
    FedDWC-style baseline: cluster clients by update direction, aggregate within
    clusters using dynamic performance-size weights, then aggregate clusters.
    """
    if len(client_states) <= 1:
        return copy.deepcopy(client_states[0])

    update_vectors = [flatten_update(state, global_state) for state in client_states]
    vectors = torch.stack(update_vectors).numpy()
    update_norms = np.asarray([float(torch.linalg.vector_norm(vec)) for vec in update_vectors])

    robust_factors = np.ones(len(client_states), dtype=np.float64)
    if robust_update_weighting:
        if update_clip_norm > 0:
            threshold = update_clip_norm
        else:
            positive_norms = update_norms[update_norms > 0]
            threshold = float(np.median(positive_norms) * update_clip_factor) if len(positive_norms) else 1.0
        robust_factors = np.minimum(1.0, threshold / (update_norms + 1e-12))

    n_clusters = max(1, min(n_clusters, len(client_states)))
    if n_clusters == 1:
        weights = [
            max(float(size) * max(float(score), 1e-6) * float(factor), 1e-6)
            for size, score, factor in zip(client_sizes, client_scores, robust_factors)
        ]
        return weighted_average_subset(client_states, weights)

    labels = KMeans(n_clusters=n_clusters, random_state=seed, n_init=10).fit_predict(vectors)
    cluster_states = []
    cluster_weights = []

    for cluster_id in range(n_clusters):
        members = [i for i, label in enumerate(labels) if label == cluster_id]
        if not members:
            continue
        member_states = [client_states[i] for i in members]
        member_weights = [
            max(float(client_sizes[i]) * max(float(client_scores[i]), 1e-6) * float(robust_factors[i]), 1e-6)
            for i in members
        ]
        cluster_states.append(weighted_average_subset(member_states, member_weights))
        cluster_weights.append(sum(member_weights))

    return weighted_average_subset(cluster_states, cluster_weights)


def poison_update(client_state: Dict[str, torch.Tensor],
                  global_state: Dict[str, torch.Tensor],
                  attack: str,
                  scale: float) -> Dict[str, torch.Tensor]:
    if attack == "none":
        return client_state

    poisoned = copy.deepcopy(client_state)
    if attack == "sign_flip":
        for key in poisoned:
            if torch.is_floating_point(poisoned[key]):
                delta = poisoned[key] - global_state[key]
                poisoned[key] = global_state[key] - scale * delta
        return poisoned

    raise ValueError(f"Unknown attack: {attack}")


def evaluate(model: nn.Module, dataset, batch_size: int, device: torch.device,
             target_names: Iterable[str] = None):
    loader = DataLoader(dataset, batch_size=batch_size, shuffle=False)
    model.to(device)
    model.eval()
    preds = []
    labels = []

    with torch.no_grad():
        for data, target in loader:
            logits = model(data.to(device))
            preds.extend(torch.argmax(logits, dim=1).cpu().numpy().tolist())
            labels.extend(target.numpy().tolist())

    metrics = {
        "accuracy": accuracy_score(labels, preds),
        "balanced_accuracy": balanced_accuracy_score(labels, preds),
        "macro_f1": f1_score(labels, preds, average="macro", zero_division=0),
        "weighted_f1": f1_score(labels, preds, average="weighted", zero_division=0),
        "macro_precision": precision_score(labels, preds, average="macro", zero_division=0),
        "macro_recall": recall_score(labels, preds, average="macro", zero_division=0),
    }
    report = classification_report(
        labels,
        preds,
        labels=list(range(len(target_names))) if target_names is not None else None,
        target_names=target_names,
        digits=4,
        zero_division=0,
    )
    return metrics, report


def client_distribution_rows(client_datasets, class_names: List[str]):
    heterogeneity = client_heterogeneity_scores(client_datasets, len(class_names))
    rows = []
    for client_id, dataset in enumerate(client_datasets, start=1):
        counts = np.bincount(get_labels(dataset), minlength=len(class_names))
        row = {
            "client": client_id,
            "samples": int(counts.sum()),
            "js_divergence": float(heterogeneity[client_id - 1]),
        }
        row.update({str(class_names[i]): int(counts[i]) for i in range(len(class_names))})
        rows.append(row)
    return rows


def apply_preset(args):
    if args.preset == "custom":
        return args

    if args.preset == "hda_feddwc_prox":
        args.algorithm = "fedprox"
        args.aggregator = "feddwc"
        args.class_weighted = True
        args.dynamic_prox = True
        args.robust_update_weighting = True
        return args

    raise ValueError(f"Unknown preset: {args.preset}")


def save_csv(path: str, rows: List[Dict]):
    if not rows:
        return
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def load_data(args):
    if args.data_source == "mqtt":
        train_dataset, test_dataset, feature_names, label_encoder, scaler = load_mqtt_data(
            data_path=args.data_path,
            use_reduced=not args.use_full_mqtt,
            verbose=not args.quiet,
        )
    else:
        drop_cols = [col.strip() for col in args.drop_cols.split(",") if col.strip()]
        train_dataset, test_dataset, feature_names, label_encoder, scaler = load_csv_data(
            train_file=args.train_file,
            test_file=args.test_file or None,
            label_col=args.label_col,
            drop_cols=drop_cols,
            max_rows=args.max_rows or None,
            verbose=not args.quiet,
        )

    train_dataset = stratified_limit(train_dataset, args.max_train_samples, args.seed)
    test_dataset = stratified_limit(test_dataset, args.max_test_samples, args.seed + 1)
    return train_dataset, test_dataset, feature_names, label_encoder, scaler


def run_experiment(args):
    args = apply_preset(args)
    set_seed(args.seed)
    os.makedirs(args.results_dir, exist_ok=True)

    device = torch.device(args.device)
    train_dataset, test_dataset, feature_names, label_encoder, _ = load_data(args)
    class_names = [str(x) for x in label_encoder.classes_]
    num_features = len(feature_names)
    num_classes = len(class_names)

    client_datasets = split_dataset_for_clients(
        train_dataset,
        num_clients=args.num_clients,
        iid=args.partition == "iid",
        partition=args.partition,
        alpha=args.alpha,
        seed=args.seed,
    )
    save_csv(
        os.path.join(args.results_dir, "client_label_distribution.csv"),
        client_distribution_rows(client_datasets, class_names),
    )
    heterogeneity_scores = client_heterogeneity_scores(client_datasets, num_classes)

    global_model = build_model(args, num_features, num_classes).to(device)
    global_state = state_dict_cpu(global_model)
    class_weights = compute_class_weights(train_dataset, num_classes)
    history = []
    best_macro_f1 = -1.0
    best_state = None

    malicious_ids = set(range(1, min(args.malicious_clients, args.num_clients) + 1))
    started = time.time()

    for round_id in range(1, args.rounds + 1):
        client_states = []
        client_sizes = []
        losses = []
        local_scores = []
        round_started = time.time()

        for client_id, client_data in enumerate(client_datasets, start=1):
            client_model = build_model(args, num_features, num_classes)
            client_model.load_state_dict(global_state)
            prox_mu = 0.0
            if args.algorithm == "fedprox":
                prox_mu = args.fedprox_mu
                if args.dynamic_prox:
                    prox_mu = args.fedprox_mu * (
                        1.0 + args.heterogeneity_lambda * heterogeneity_scores[client_id - 1]
                    )
            client_state, loss = train_one_client(
                client_model, client_data, global_state, args, class_weights, device, prox_mu=prox_mu
            )
            local_score = evaluate_accuracy_only(client_model, client_data, args.batch_size, device)
            if client_id in malicious_ids:
                client_state = poison_update(client_state, global_state, args.attack, args.attack_scale)
            client_states.append(client_state)
            client_sizes.append(len(client_data))
            losses.append(loss)
            local_scores.append(local_score)

        if args.aggregator == "feddwc":
            global_state = aggregate_feddwc_states(
                client_states,
                client_sizes,
                local_scores,
                global_state,
                args.feddwc_clusters,
                args.seed + round_id,
                robust_update_weighting=args.robust_update_weighting,
                update_clip_norm=args.update_clip_norm,
                update_clip_factor=args.update_clip_factor,
            )
        else:
            global_state = aggregate_states(client_states, client_sizes, args.aggregator)
        global_model.load_state_dict(global_state)
        metrics, _ = evaluate(global_model, test_dataset, args.batch_size, device, class_names)

        row = {
            "round": round_id,
            "loss": float(np.mean(losses)),
            "seconds": time.time() - round_started,
            **metrics,
        }
        history.append(row)
        print(
            f"Round {round_id:03d} | loss={row['loss']:.4f} | "
            f"acc={row['accuracy']:.4f} | macro_f1={row['macro_f1']:.4f} | "
            f"bal_acc={row['balanced_accuracy']:.4f}"
        )

        if row["macro_f1"] > best_macro_f1:
            best_macro_f1 = row["macro_f1"]
            best_state = copy.deepcopy(global_state)
            torch.save(best_state, os.path.join(args.results_dir, "best_model.pth"))

    if best_state is not None:
        global_model.load_state_dict(best_state)

    final_metrics, report = evaluate(global_model, test_dataset, args.batch_size, device, class_names)
    save_csv(os.path.join(args.results_dir, "metrics_history.csv"), history)
    with open(os.path.join(args.results_dir, "classification_report.txt"), "w", encoding="utf-8") as f:
        f.write(report)
    with open(os.path.join(args.results_dir, "final_metrics.json"), "w", encoding="utf-8") as f:
        json.dump(final_metrics, f, indent=2, ensure_ascii=False)

    config = ExperimentConfig(
        data_source=args.data_source,
        preset=args.preset,
        data_path=args.data_path,
        train_file=args.train_file,
        test_file=args.test_file,
        label_col=args.label_col,
        drop_cols=args.drop_cols,
        use_full_mqtt=args.use_full_mqtt,
        max_train_samples=args.max_train_samples,
        max_test_samples=args.max_test_samples,
        model=args.model,
        hidden_dim=args.hidden_dim,
        num_blocks=args.num_blocks,
        dropout=args.dropout,
        algorithm=args.algorithm,
        aggregator=args.aggregator,
        partition=args.partition,
        alpha=args.alpha,
        num_clients=args.num_clients,
        rounds=args.rounds,
        local_epochs=args.local_epochs,
        batch_size=args.batch_size,
        lr=args.lr,
        weight_decay=args.weight_decay,
        fedprox_mu=args.fedprox_mu,
        dynamic_prox=args.dynamic_prox,
        heterogeneity_lambda=args.heterogeneity_lambda,
        feddwc_clusters=args.feddwc_clusters,
        robust_update_weighting=args.robust_update_weighting,
        update_clip_norm=args.update_clip_norm,
        update_clip_factor=args.update_clip_factor,
        class_weighted=args.class_weighted,
        malicious_clients=args.malicious_clients,
        attack=args.attack,
        attack_scale=args.attack_scale,
        seed=args.seed,
        device=str(device),
        results_dir=args.results_dir,
    )
    with open(os.path.join(args.results_dir, "experiment_config.json"), "w", encoding="utf-8") as f:
        json.dump(asdict(config), f, indent=2, ensure_ascii=False)

    print("\nFinal metrics")
    for key, value in final_metrics.items():
        print(f"  {key}: {value:.4f}")
    print(f"Saved outputs to: {args.results_dir}")
    print(f"Elapsed: {(time.time() - started):.1f}s")


def parse_args():
    parser = argparse.ArgumentParser(description="Advanced federated IDS experiments")
    parser.add_argument("--preset", choices=["custom", "hda_feddwc_prox"], default="custom")
    parser.add_argument("--data-source", choices=["mqtt", "csv"], default="mqtt")
    parser.add_argument("--data-path", default="archive/Data/FINAL_CSV")
    parser.add_argument("--train-file", default="")
    parser.add_argument("--test-file", default="")
    parser.add_argument("--label-col", default="target")
    parser.add_argument("--drop-cols", default="")
    parser.add_argument("--max-rows", type=int, default=0)
    parser.add_argument("--use-full-mqtt", action="store_true")
    parser.add_argument("--max-train-samples", type=int, default=0)
    parser.add_argument("--max-test-samples", type=int, default=0)

    parser.add_argument("--model", choices=["residual"], default="residual")
    parser.add_argument("--hidden-dim", type=int, default=128)
    parser.add_argument("--num-blocks", type=int, default=2)
    parser.add_argument("--dropout", type=float, default=0.2)

    parser.add_argument("--algorithm", choices=["fedavg", "fedprox"], default="fedprox")
    parser.add_argument("--aggregator", choices=["mean", "median", "trimmed_mean", "feddwc"], default="mean")
    parser.add_argument("--partition", choices=["iid", "dirichlet", "label_shard"], default="dirichlet")
    parser.add_argument("--alpha", type=float, default=0.3)
    parser.add_argument("--num-clients", type=int, default=5)
    parser.add_argument("--rounds", type=int, default=20)
    parser.add_argument("--local-epochs", type=int, default=2)
    parser.add_argument("--batch-size", type=int, default=128)
    parser.add_argument("--lr", type=float, default=1e-3)
    parser.add_argument("--weight-decay", type=float, default=1e-4)
    parser.add_argument("--fedprox-mu", type=float, default=0.01)
    parser.add_argument("--dynamic-prox", action="store_true")
    parser.add_argument("--heterogeneity-lambda", type=float, default=5.0)
    parser.add_argument("--feddwc-clusters", type=int, default=2)
    parser.add_argument("--robust-update-weighting", action="store_true")
    parser.add_argument("--update-clip-norm", type=float, default=0.0)
    parser.add_argument("--update-clip-factor", type=float, default=3.0)
    parser.add_argument("--class-weighted", action="store_true")

    parser.add_argument("--malicious-clients", type=int, default=0)
    parser.add_argument("--attack", choices=["none", "sign_flip"], default="none")
    parser.add_argument("--attack-scale", type=float, default=5.0)

    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    parser.add_argument("--results-dir", default="results/advanced_experiment")
    parser.add_argument("--quiet", action="store_true")
    return parser.parse_args()


if __name__ == "__main__":
    run_experiment(parse_args())
