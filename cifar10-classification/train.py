import argparse
import json
import os
from pathlib import Path
import random
from time import perf_counter

import numpy as np
import torch
from torch import nn

from data import make_loaders
from model import SmallCNN
from report import plot_errors, plot_history, write_comparison


def run_epoch(model, loader, criterion, device, optimizer=None, errors=None):
    training = optimizer is not None
    model.train(training)
    total_loss = torch.zeros((), device=device)
    correct = torch.zeros((), dtype=torch.long, device=device)
    count = 0
    with torch.set_grad_enabled(training):
        for images, targets in loader:
            images = images.to(device, non_blocking=True, memory_format=torch.channels_last)
            targets = targets.to(device, non_blocking=True)
            if training:
                optimizer.zero_grad(set_to_none=True)
            logits = model(images)
            loss = criterion(logits, targets)
            if training:
                loss.backward()
                optimizer.step()

            predictions = logits.detach().argmax(dim=1)
            total_loss += loss.detach() * targets.size(0)
            correct += (predictions == targets).sum()
            count += targets.size(0)
            if errors is not None and len(errors) < 12:
                wrong = (predictions != targets).nonzero(as_tuple=True)[0][:12 - len(errors)]
                errors.extend(zip(images[wrong].cpu(), targets[wrong].tolist(),
                                  predictions[wrong].tolist()))

    return {"loss": total_loss.item() / count, "accuracy": correct.item() / count}


def save_checkpoint(path, state):
    temporary = path.with_suffix(".tmp")
    torch.save(state, temporary)
    temporary.replace(path)


def run_experiment(name, args, device):
    random.seed(args.seed)
    np.random.seed(args.seed)
    torch.manual_seed(args.seed)
    train, val, test, classes = make_loaders(args.data_dir, args.batch_size,
                                            args.workers, args.seed, device.type == "cuda")
    model = SmallCNN(residual=name == "residual").to(device, memory_format=torch.channels_last)
    criterion = nn.CrossEntropyLoss()
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=0.001)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=args.epochs)
    path = args.output_dir / name
    path.mkdir(parents=True, exist_ok=True)
    config = {**vars(args), "device": str(device)}
    config = {key: str(value) if isinstance(value, Path) else value
              for key, value in config.items()}
    history = []
    best_accuracy = -1
    start = perf_counter()

    for epoch in range(1, args.epochs + 1):
        lr = optimizer.param_groups[0]["lr"]
        train_metrics = run_epoch(model, train, criterion, device, optimizer)
        val_metrics = run_epoch(model, val, criterion, device)
        scheduler.step()
        history.append(dict(epoch=epoch, lr=lr, train=train_metrics, val=val_metrics))
        state = {
            "architecture": name,
            "epoch": epoch,
            "model": model.state_dict(),
            "optimizer": optimizer.state_dict(),
            "scheduler": scheduler.state_dict(),
            "val_accuracy": val_metrics["accuracy"],
            "config": config,
        }
        save_checkpoint(path / "last.pt", state)
        if val_metrics["accuracy"] > best_accuracy:
            best_accuracy = val_metrics["accuracy"]
            save_checkpoint(path / "best.pt", state)
        print(f"{name:8} {epoch:02d}/{args.epochs:02d}  "
              f"train loss {train_metrics['loss']:.4f}  acc {train_metrics['accuracy']:.2%}  "
              f"val loss {val_metrics['loss']:.4f}  acc {val_metrics['accuracy']:.2%}  "
              f"lr {lr:.2g}", flush=True)

    checkpoint = torch.load(path / "best.pt", map_location=device, weights_only=True)
    model.load_state_dict(checkpoint["model"])
    errors = []
    test_metrics = run_epoch(model, test, criterion, device, errors=errors)
    result = {
        "config": config,
        "parameters": sum(p.numel() for p in model.parameters()),
        "best_epoch": checkpoint["epoch"],
        "best_val_accuracy": best_accuracy,
        "test": test_metrics,
        "seconds": round(perf_counter() - start, 1),
        "history": history,
    }
    (path / "metrics.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    plot_history(history, path / "curves.png")
    plot_errors(errors, classes, path / "misclassified.png")
    print(f"{name} test accuracy: {test_metrics['accuracy']:.2%}", flush=True)
    return result


def main():
    parser = argparse.ArgumentParser(description="Train and evaluate a small CNN on CIFAR-10.")
    parser.add_argument("--model", choices=("baseline", "residual", "both"), default="both")
    parser.add_argument("--epochs", type=int, default=10)
    parser.add_argument("--batch-size", type=int, default=256)
    parser.add_argument("--lr", type=float, default=0.002)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--threads", type=int, default=min(4, os.cpu_count() or 1))
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument("--output-dir", type=Path, default=Path("results"))
    args = parser.parse_args()
    if min(args.epochs, args.batch_size, args.threads) < 1 or args.workers < 0 or args.lr <= 0:
        parser.error("epochs, batch size, threads and learning rate must be positive; workers >= 0")

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    torch.set_num_threads(args.threads)
    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.benchmark = False
    print(f"Training on {device}", flush=True)
    names = ("baseline", "residual") if args.model == "both" else (args.model,)
    results = {name: run_experiment(name, args, device) for name in names}
    if args.model == "both":
        write_comparison(results, args.output_dir / "comparison.md")


if __name__ == "__main__":
    main()
