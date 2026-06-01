# HDA-FedDWC-Prox Federated IoT IDS

Research-oriented federated learning experiments for MQTT IoT intrusion detection.

## Main Method

`HDA-FedDWC-Prox` combines:

- class-weighted local training for imbalanced attack classes
- dynamic FedProx regularization for Non-IID clients
- FedDWC-style dynamic weighted clustering aggregation
- abnormal update suppression for robust aggregation

## Required Data Layout

Large datasets are not included in this repository. Place MQTT CSV files under:

```text
archive/Data/FINAL_CSV/
├─ train70.csv
├─ test30.csv
├─ train70_reduced.csv
└─ test30_reduced.csv
```

## Install

```bash
pip install numpy pandas scikit-learn matplotlib seaborn
```

Install a CUDA-enabled PyTorch build separately if running on GPU.

## Smoke Test

```bash
python test_setup.py
```

## Formal Run

```bash
python -u advanced_federated_ids.py \
  --preset hda_feddwc_prox \
  --data-path archive/Data/FINAL_CSV \
  --use-full-mqtt \
  --rounds 30 \
  --local-epochs 2 \
  --num-clients 10 \
  --partition dirichlet \
  --alpha 0.3 \
  --feddwc-clusters 2 \
  --batch-size 128 \
  --seed 42 \
  --results-dir results/final_hda_full_seed42
```

## Outputs

The experiment writes:

- `final_metrics.json`
- `classification_report.txt`
- `metrics_history.csv`
- `client_label_distribution.csv`
- `experiment_config.json`
- `best_model.pth`
