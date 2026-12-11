import torch
from torch.utils.data import DataLoader, Subset
from torchvision import datasets, transforms

MEAN = (0.4914, 0.4822, 0.4465)
STD = (0.2470, 0.2435, 0.2616)


def make_loaders(root, batch_size, workers, seed, pin_memory):
    preprocess = [transforms.ToTensor(), transforms.Normalize(MEAN, STD)]
    augment = [transforms.RandomCrop(32, padding=4, padding_mode="reflect"),
               transforms.RandomHorizontalFlip()]
    train = datasets.CIFAR10(root, train=True, download=True,
                             transform=transforms.Compose(augment + preprocess))
    preprocess = transforms.Compose(preprocess)
    val = datasets.CIFAR10(root, train=True, transform=preprocess)
    test = datasets.CIFAR10(root, train=False, transform=preprocess)
    indices = torch.randperm(len(train), generator=torch.Generator().manual_seed(seed))
    val_indices = indices[:5000].tolist()
    train_indices = indices[5000:].tolist()
    options = dict(batch_size=batch_size, num_workers=workers,
                   pin_memory=pin_memory, persistent_workers=workers > 0)
    train_loader = DataLoader(Subset(train, train_indices), shuffle=True,
                              generator=torch.Generator().manual_seed(seed), **options)
    val_loader = DataLoader(Subset(val, val_indices), **options)
    test_loader = DataLoader(test, **options)
    return train_loader, val_loader, test_loader, test.classes
