import matplotlib

matplotlib.use("Agg")
from matplotlib import pyplot as plt
import torch

from data import MEAN, STD


def plot_history(history, path):
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.5), layout="constrained")
    epochs = [row["epoch"] for row in history]
    for axis, metric, label in zip(axes, ("loss", "accuracy"),
                                   ("Cross-entropy", "Accuracy (%)")):
        scale = 100 if metric == "accuracy" else 1
        for split in ("train", "val"):
            axis.plot(epochs, [scale * row[split][metric] for row in history],
                      marker="o", label={"train": "Train", "val": "Validation"}[split])
        axis.set(xlabel="Epoch", ylabel=label)
        axis.legend()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def plot_errors(errors, classes, path):
    if not errors:
        return
    mean = torch.tensor(MEAN)[:, None, None]
    std = torch.tensor(STD)[:, None, None]
    fig, axes = plt.subplots(3, 4, figsize=(8, 6), layout="constrained")
    for axis in axes.flat:
        axis.axis("off")
    for axis, (image, target, prediction) in zip(axes.flat, errors):
        image = (image * std + mean).clamp(0, 1).permute(1, 2, 0)
        axis.imshow(image, interpolation="nearest")
        axis.set_title(f"True: {classes[target]}\nPred: {classes[prediction]}", fontsize=9)
    fig.savefig(path, dpi=160)
    plt.close(fig)


def write_comparison(results, path):
    lines = [
        "# CIFAR-10 results", "",
        "| Model | Parameters | Best epoch | Validation accuracy | Test loss | Test accuracy |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for name, result in results.items():
        test = result["test"]
        lines.append(
            f"| {name} | {result['parameters']:,} | {result['best_epoch']} | "
            f"{result['best_val_accuracy']:.2%} | {test['loss']:.4f} | {test['accuracy']:.2%} |"
        )
    delta = results["residual"]["test"]["accuracy"] - results["baseline"]["test"]["accuracy"]
    lines += [
        "", f"Residual minus baseline test accuracy: {100 * delta:+.2f} percentage points.",
        "", "Both models used the same split, seed, augmentation, and training schedule. "
        "The reported test metrics come from the checkpoint with the highest validation accuracy "
        "for each model. This comparison covers one seed.", "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")
