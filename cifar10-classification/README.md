# CIFAR-10 Image Classification

Train two CNNs from scratch on CIFAR-10. The second model adds a residual block to test the improvement requested in Part 2.

## Tech stack

| Component | Technology |
| --- | --- |
| Runtime | Python |
| Models and training | PyTorch |
| Dataset and transforms | Torchvision |
| Reproducibility | Python, NumPy, and PyTorch seeds |
| Plots | Matplotlib |

## How it works

```mermaid
flowchart LR
    A[CIFAR-10] --> B[Split train and validation data]
    B --> C[Train baseline and residual CNNs]
    C --> D[Select best validation checkpoints]
    A --> E[Official test set]
    D --> F[Evaluate each model]
    E --> F
    F --> G[Save results, curves, and example errors]
```

## Setup and run

From the `cifar10-classification` folder, run these commands in PowerShell. The pinned dependencies were installed locally with Python 3.15. The script downloads CIFAR-10 on the first run and uses CUDA when available.

```powershell
py -3.15 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe train.py
```

- Use `--model baseline` or `--model residual` to train one model.
- Use `--output-dir runs/my-run` to save a separate run.
- For Colab, upload `train.py`, `data.py`, `model.py`, and `report.py` together. Select a GPU runtime and run `!python train.py`.

## Training setup

| Setting | Value |
| --- | --- |
| Train / validation / test | 45,000 / 5,000 / 10,000 images |
| Preprocessing | CIFAR-10 channel normalization |
| Training augmentation | Padded random crops and horizontal flips |
| Epochs / batch size / seed | 10 / 256 / 42 |
| Optimization | Cross-entropy, AdamW, 0.002 learning rate, 0.001 weight decay, cosine decay |
| Checkpoint selection | Highest validation accuracy |

- The **baseline** has three convolution stages with 24, 48, and 64 channels. Each stage uses batch normalization, ReLU, and max pooling. The head uses global average pooling, dropout, and a ten-class linear layer.
- The **residual model** adds two 64-channel convolutions at the final 4-by-4 feature map, with an identity skip connection.

## Results

| Model | Parameters | Validation accuracy | Test accuracy |
| --- | ---: | ---: | ---: |
| Baseline CNN | 39,586 | 68.26% | 67.30% |
| CNN with residual block | 113,570 | 80.50% | 79.46% |

The residual model gained **12.16 percentage points** in test accuracy in the saved Colab CUDA run. Both models used the same split, seed, and training schedule.

| Path | Contents |
| --- | --- |
| `data.py` and `model.py` | Data pipeline and both model definitions |
| `train.py` and `report.py` | Training, test evaluation, and plots |
| `results/<model>/` | Best and last checkpoints, metrics, curves, and misclassified examples |
| [results/comparison.md](results/comparison.md) | Full comparison, including test loss |

Dataset reference [Learning Multiple Layers of Features from Tiny Images](https://cave.cs.toronto.edu/kriz/cifar.html).
