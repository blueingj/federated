import pandas as pd
import numpy as np
import torch
from torch.utils.data import Dataset
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.model_selection import train_test_split
import pickle
import os


class MQTTDataset(Dataset):
    """
    MQTT入侵检测数据集
    """
    def __init__(self, features, labels):
        self.features = torch.FloatTensor(features)
        self.labels = torch.LongTensor(labels)

    def __len__(self):
        return len(self.labels)

    def __getitem__(self, idx):
        return self.features[idx], self.labels[idx]


def _log(verbose, *args, **kwargs):
    if verbose:
        print(*args, **kwargs)


def _safe_mixed_value(value):
    if pd.isna(value):
        return np.nan
    if isinstance(value, str):
        text = value.strip()
        if text == '':
            return np.nan
        if text.startswith('0x'):
            # TCP/MQTT flag fields are short hex values; long payloads are not useful numeric features.
            if len(text) <= 18:
                try:
                    return int(text, 16)
                except ValueError:
                    return np.nan
            return np.nan
        if len(text) > 32:
            return np.nan
        return text
    return value


def _coerce_mixed_feature_frames(X_train, X_test):
    """Convert hex/numeric-like columns and fill unsafe values."""
    X_train = X_train.copy()
    X_test = X_test.copy()

    for col in X_train.columns:
        if X_train[col].dtype == 'object':
            X_train[col] = X_train[col].apply(_safe_mixed_value)
            X_test[col] = X_test[col].apply(_safe_mixed_value)

    X_train = X_train.apply(pd.to_numeric, errors='coerce')
    X_test = X_test.apply(pd.to_numeric, errors='coerce')

    X_train = X_train.fillna(0).replace([np.inf, -np.inf], 0)
    X_test = X_test.fillna(0).replace([np.inf, -np.inf], 0)
    return X_train, X_test


def _safe_numeric_matrix(frame, clip_abs=1e12):
    """Return a finite clipped float matrix before StandardScaler."""
    values = frame.to_numpy(dtype=np.float64, copy=True)
    values = np.nan_to_num(values, nan=0.0, posinf=clip_abs, neginf=-clip_abs)
    np.clip(values, -clip_abs, clip_abs, out=values)
    return values


def load_mqtt_data(data_path='archive/Data/FINAL_CSV',
                   use_reduced=True,
                   verbose=True):
    """
    加载MQTT数据集

    Args:
        data_path: 数据集路径
        use_reduced: 是否使用reduced版本（更小，训练更快）
        verbose: 是否打印详细信息

    Returns:
        train_dataset, test_dataset, feature_names, label_encoder, scaler
    """
    _log(verbose, "="*70)
    _log(verbose, "加载MQTT数据集")
    _log(verbose, "="*70)

    # 选择数据文件
    if use_reduced:
        train_file = os.path.join(data_path, 'train70_reduced.csv')
        test_file = os.path.join(data_path, 'test30_reduced.csv')
    else:
        train_file = os.path.join(data_path, 'train70.csv')
        test_file = os.path.join(data_path, 'test30.csv')

    _log(verbose, f"训练集: {train_file}")
    _log(verbose, f"测试集: {test_file}")

    # 读取数据
    _log(verbose, "\n正在读取训练集...")
    train_df = pd.read_csv(train_file)

    _log(verbose, "正在读取测试集...")
    test_df = pd.read_csv(test_file)

    _log(verbose, f"\n训练集大小: {train_df.shape}")
    _log(verbose, f"测试集大小: {test_df.shape}")

    # 查看标签分布
    _log(verbose, "\n标签分布:")
    if verbose:
        print(train_df['target'].value_counts())

    # 分离特征和标签
    X_train = train_df.drop('target', axis=1)#删除答案
    y_train = train_df['target']#只保留答案

    X_test = test_df.drop('target', axis=1)
    y_test = test_df['target']

    # 保存特征名称
    feature_names = X_train.columns.tolist()

    _log(verbose, f"\n特征数量: {len(feature_names)}")
    _log(verbose, f"前10个特征: {feature_names[:10]}")

    # 处理十六进制字符串（转换为整数）
    _log(verbose, "\n正在处理数据类型...")
    X_train, X_test = _coerce_mixed_feature_frames(X_train, X_test)

    # 标签编码
    label_encoder = LabelEncoder()
    y_train_encoded = label_encoder.fit_transform(y_train)
    y_test_encoded = label_encoder.transform(y_test)

    _log(verbose, f"\n类别映射:")
    if verbose:
        for i, label in enumerate(label_encoder.classes_):
            print(f"  {i}: {label}")

    # 特征标准化
    scaler = StandardScaler()
    X_train_values = _safe_numeric_matrix(X_train)
    X_test_values = _safe_numeric_matrix(X_test)
    X_train_scaled = scaler.fit_transform(X_train_values)
    X_test_scaled = scaler.transform(X_test_values)
    X_train_scaled = np.nan_to_num(X_train_scaled, nan=0.0, posinf=0.0, neginf=0.0).astype(np.float32)
    X_test_scaled = np.nan_to_num(X_test_scaled, nan=0.0, posinf=0.0, neginf=0.0).astype(np.float32)

    _log(verbose, f"\n数据预处理完成！")
    _log(verbose, f"训练样本数: {len(X_train_scaled)}")
    _log(verbose, f"测试样本数: {len(X_test_scaled)}")
    _log(verbose, f"类别数: {len(label_encoder.classes_)}")

    # 创建PyTorch数据集
    train_dataset = MQTTDataset(X_train_scaled, y_train_encoded)
    test_dataset = MQTTDataset(X_test_scaled, y_test_encoded)

    _log(verbose, "="*70)

    return train_dataset, test_dataset, feature_names, label_encoder, scaler


def _encode_or_coerce_generic_features(X_train, X_test, max_categories=128):
    """Prepare generic tabular IDS features for cross-dataset experiments."""
    X_train = X_train.copy()
    X_test = X_test.copy()

    for col in X_train.columns:
        train_num = X_train[col].apply(_safe_mixed_value)
        test_num = X_test[col].apply(_safe_mixed_value)

        train_num = pd.to_numeric(train_num, errors='coerce')
        test_num = pd.to_numeric(test_num, errors='coerce')
        numeric_ratio = pd.concat([train_num, test_num]).notna().mean()

        if numeric_ratio >= 0.95:
            X_train[col] = train_num
            X_test[col] = test_num
            continue

        combined = pd.concat([X_train[col], X_test[col]], axis=0).fillna('__missing__').astype(str)
        if combined.nunique(dropna=False) > max_categories:
            # High-cardinality payload/id columns usually leak poorly across datasets.
            X_train[col] = 0
            X_test[col] = 0
            continue

        codes, uniques = pd.factorize(combined, sort=True)
        X_train[col] = codes[:len(X_train)]
        X_test[col] = codes[len(X_train):]

    X_train = X_train.apply(pd.to_numeric, errors='coerce').fillna(0).replace([np.inf, -np.inf], 0)
    X_test = X_test.apply(pd.to_numeric, errors='coerce').fillna(0).replace([np.inf, -np.inf], 0)
    return X_train, X_test


def load_csv_data(train_file,
                  test_file=None,
                  label_col='target',
                  drop_cols=None,
                  test_size=0.3,
                  random_state=42,
                  max_rows=None,
                  max_categories=128,
                  verbose=True):
    """
    加载通用CSV分类数据集，便于迁移到其他IoT/IDS数据集。

    Args:
        train_file: 训练CSV路径；如果test_file为空，则从该文件分层切分训练/测试集
        test_file: 测试CSV路径
        label_col: 标签列名
        drop_cols: 需要丢弃的ID、时间戳等列
        test_size: 单文件输入时的测试集比例
        random_state: 随机种子
        max_rows: 调试时最多读取多少行
        max_categories: 类别特征最大保留类别数，过高则置零以避免ID泄漏
        verbose: 是否打印日志

    Returns:
        train_dataset, test_dataset, feature_names, label_encoder, scaler
    """
    drop_cols = drop_cols or []
    _log(verbose, "="*70)
    _log(verbose, "加载通用CSV数据集")
    _log(verbose, "="*70)
    _log(verbose, f"训练文件: {train_file}")
    if test_file:
        _log(verbose, f"测试文件: {test_file}")

    train_df = pd.read_csv(train_file, nrows=max_rows)
    if test_file:
        test_df = pd.read_csv(test_file, nrows=max_rows)
    else:
        if label_col not in train_df.columns:
            raise ValueError(f"标签列不存在: {label_col}")
        train_df, test_df = train_test_split(
            train_df,
            test_size=test_size,
            random_state=random_state,
            stratify=train_df[label_col]
        )

    if label_col not in train_df.columns or label_col not in test_df.columns:
        raise ValueError(f"标签列不存在: {label_col}")

    usable_drop_cols = [col for col in drop_cols if col in train_df.columns]
    X_train = train_df.drop([label_col] + usable_drop_cols, axis=1)
    y_train = train_df[label_col]
    X_test = test_df.drop([label_col] + usable_drop_cols, axis=1)
    y_test = test_df[label_col]

    missing_in_test = [col for col in X_train.columns if col not in X_test.columns]
    if missing_in_test:
        raise ValueError(f"测试集缺少训练集特征列: {missing_in_test[:5]}")
    X_test = X_test[X_train.columns]

    feature_names = X_train.columns.tolist()
    _log(verbose, f"特征数量: {len(feature_names)}")
    _log(verbose, f"训练集大小: {train_df.shape}, 测试集大小: {test_df.shape}")
    _log(verbose, "正在处理数值/类别特征...")

    X_train, X_test = _encode_or_coerce_generic_features(
        X_train, X_test, max_categories=max_categories
    )

    label_encoder = LabelEncoder()
    y_train_encoded = label_encoder.fit_transform(y_train)
    y_test_encoded = label_encoder.transform(y_test)

    scaler = StandardScaler()
    X_train_values = _safe_numeric_matrix(X_train)
    X_test_values = _safe_numeric_matrix(X_test)
    X_train_scaled = scaler.fit_transform(X_train_values)
    X_test_scaled = scaler.transform(X_test_values)
    X_train_scaled = np.nan_to_num(X_train_scaled, nan=0.0, posinf=0.0, neginf=0.0).astype(np.float32)
    X_test_scaled = np.nan_to_num(X_test_scaled, nan=0.0, posinf=0.0, neginf=0.0).astype(np.float32)

    if verbose:
        print("类别映射:")
        for i, label in enumerate(label_encoder.classes_):
            print(f"  {i}: {label}")
        print(f"训练样本数: {len(X_train_scaled)}")
        print(f"测试样本数: {len(X_test_scaled)}")

    train_dataset = MQTTDataset(X_train_scaled, y_train_encoded)
    test_dataset = MQTTDataset(X_test_scaled, y_test_encoded)
    return train_dataset, test_dataset, feature_names, label_encoder, scaler

def load_mqtt_data_with_feature_selection(data_path='archive/Data/FINAL_CSV',
                                          selected_features=None,
                                          use_reduced=True,
                                          verbose=True):

    # 先加载完整数据
    train_dataset, test_dataset, feature_names, label_encoder, scaler = load_mqtt_data(
        data_path, use_reduced, verbose
    )

    # 如果指定了特征选择
    if selected_features is not None:
        if verbose:
            print(f"\n应用特征选择: 从 {len(feature_names)} 个特征中选择 {len(selected_features)} 个")

        # 提取选中的特征
        train_features = train_dataset.features[:, selected_features]
        test_features = test_dataset.features[:, selected_features]

        # 创建新的数据集
        train_dataset = MQTTDataset(train_features.numpy(), train_dataset.labels.numpy())
        test_dataset = MQTTDataset(test_features.numpy(), test_dataset.labels.numpy())

        # 更新特征名称
        selected_feature_names = [feature_names[i] for i in selected_features]

        if verbose:
            print(f"选中的特征: {selected_feature_names[:10]}...")

        return train_dataset, test_dataset, selected_feature_names, label_encoder, scaler

    return train_dataset, test_dataset, feature_names, label_encoder, scaler


def save_preprocessed_data(train_dataset, test_dataset, feature_names,
                          label_encoder, scaler, save_dir='preprocessed_data'):

    os.makedirs(save_dir, exist_ok=True)

    # 保存数据集
    torch.save(train_dataset, os.path.join(save_dir, 'train_dataset.pt'))
    torch.save(test_dataset, os.path.join(save_dir, 'test_dataset.pt'))

    # 保存其他信息
    with open(os.path.join(save_dir, 'metadata.pkl'), 'wb') as f:
        pickle.dump({
            'feature_names': feature_names,
            'label_encoder': label_encoder,
            'scaler': scaler
        }, f)

    print(f"预处理数据已保存到: {save_dir}")


def load_preprocessed_data(save_dir='preprocessed_data'):
    """
    加载预处理后的数据
    """
    train_dataset = torch.load(os.path.join(save_dir, 'train_dataset.pt'))
    test_dataset = torch.load(os.path.join(save_dir, 'test_dataset.pt'))

    with open(os.path.join(save_dir, 'metadata.pkl'), 'rb') as f:
        metadata = pickle.load(f)

    return (train_dataset, test_dataset,
            metadata['feature_names'],
            metadata['label_encoder'],
            metadata['scaler'])


# 测试代码
if __name__ == "__main__":
    print("测试MQTT数据集加载\n")

    # 加载数据
    train_dataset, test_dataset, feature_names, label_encoder, scaler = load_mqtt_data(
        data_path='archive/Data/FINAL_CSV',
        use_reduced=True,  # 使用reduced版本（更快）
        verbose=True
    )

    print("\n数据集加载成功！")
    print(f"训练集样本数: {len(train_dataset)}")
    print(f"测试集样本数: {len(test_dataset)}")
    print(f"特征维度: {train_dataset.features.shape[1]}")
    print(f"类别数: {len(label_encoder.classes_)}")

    # 查看第一个样本
    print("\n第一个训练样本:")
    sample_features, sample_label = train_dataset[0]
    print(f"特征形状: {sample_features.shape}")
    print(f"标签: {sample_label.item()} ({label_encoder.classes_[sample_label]})")

    # 保存预处理数据（可选）
    save_choice = input("\n是否保存预处理数据以便下次快速加载？(y/n): ")
    if save_choice.lower() == 'y':
        save_preprocessed_data(train_dataset, test_dataset, feature_names,
                              label_encoder, scaler)
