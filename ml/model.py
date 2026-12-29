"""Multi-head EfficientNet model for CropCast growth stage and lodging detection."""

import torch
import torch.nn as nn
from torchvision import models

STAGE_CLASSES = ("growing", "nearly_ready", "ready")


class CropCastEfficientNet(nn.Module):
    """Shared EfficientNet backbone with stage (3-class) and lodging (binary) heads."""

    def __init__(
        self,
        backbone: str = "efficientnet_b0",
        num_stages: int = 3,
        pretrained: bool = True,
        dropout: float = 0.3,
    ) -> None:
        super().__init__()
        self.backbone_name = backbone

        if backbone == "efficientnet_b0":
            weights = models.EfficientNet_B0_Weights.DEFAULT if pretrained else None
            base = models.efficientnet_b0(weights=weights)
        elif backbone == "efficientnet_b3":
            weights = models.EfficientNet_B3_Weights.DEFAULT if pretrained else None
            base = models.efficientnet_b3(weights=weights)
        else:
            raise ValueError(f"Unsupported backbone: {backbone!r}. Use 'efficientnet_b0' or 'efficientnet_b3'.")

        in_features = base.classifier[1].in_features
        base.classifier = nn.Identity()
        self.backbone = base
        self.dropout = nn.Dropout(p=dropout)
        self.stage_head = nn.Linear(in_features, num_stages)
        self.lodging_head = nn.Linear(in_features, 1)

    def freeze_backbone(self) -> None:
        for param in self.backbone.parameters():
            param.requires_grad = False

    def unfreeze_top_blocks(self, num_blocks: int = 3) -> None:
        """Unfreeze the last `num_blocks` stages of the EfficientNet feature extractor."""
        for param in self.backbone.parameters():
            param.requires_grad = False
        features = self.backbone.features
        for block in list(features.children())[-num_blocks:]:
            for param in block.parameters():
                param.requires_grad = True

    def forward(self, x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        feat = self.dropout(self.backbone(x))
        stage_logits = self.stage_head(feat)
        lodging_logit = self.lodging_head(feat).squeeze(-1)
        return stage_logits, lodging_logit


def build_cropcast_model(
    backbone: str = "efficientnet_b0",
    num_stages: int = 3,
    pretrained: bool = True,
    dropout: float = 0.3,
) -> CropCastEfficientNet:
    return CropCastEfficientNet(
        backbone=backbone,
        num_stages=num_stages,
        pretrained=pretrained,
        dropout=dropout,
    )
