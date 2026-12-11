from torch import nn


def conv_bn(in_channels, out_channels):
    return nn.Sequential(
        nn.Conv2d(in_channels, out_channels, 3, padding=1, bias=False),
        nn.BatchNorm2d(out_channels),
    )


class ResidualBlock(nn.Module):
    def __init__(self, channels):
        super().__init__()
        self.layers = nn.Sequential(
            conv_bn(channels, channels),
            nn.ReLU(inplace=True),
            conv_bn(channels, channels),
        )
        self.activate = nn.ReLU(inplace=True)

    def forward(self, x):
        return self.activate(x + self.layers(x))


class SmallCNN(nn.Module):
    def __init__(self, residual=False):
        super().__init__()
        self.features = nn.Sequential(
            conv_bn(3, 24), nn.ReLU(inplace=True), nn.MaxPool2d(2),
            conv_bn(24, 48), nn.ReLU(inplace=True), nn.MaxPool2d(2),
            conv_bn(48, 64), nn.ReLU(inplace=True), nn.MaxPool2d(2),
        )
        self.refine = ResidualBlock(64) if residual else nn.Identity()
        self.head = nn.Sequential(
            nn.AdaptiveAvgPool2d(1), nn.Flatten(), nn.Dropout(0.25), nn.Linear(64, 10),
        )

    def forward(self, x):
        return self.head(self.refine(self.features(x)))
