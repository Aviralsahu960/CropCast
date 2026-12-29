"""Backend wrapper for loading trained EfficientNet checkpoints (Phase 4 bridge).

Keeps inference honest: if `ml/checkpoints/best_model.pt` does not exist yet (before
field photos are collected and trained), returns `model_status="not_trained_yet"`
instead of silently fabricating predictions.
"""

from dataclasses import dataclass
from pathlib import Path

DEFAULT_CHECKPOINT = Path(__file__).resolve().parents[3] / "ml" / "checkpoints" / "best_model.pt"


@dataclass(frozen=True)
class StagePrediction:
    model_status: str  # "trained" or "not_trained_yet"
    model_version: str
    predicted_stage: str | None
    stage_confidence: float | None
    lodging_detected: bool | None
    lodging_confidence: float | None
    stage_probabilities: dict[str, float] | None

    def to_dict(self) -> dict:
        return {
            "model_status": self.model_status,
            "model_version": self.model_version,
            "predicted_stage": self.predicted_stage,
            "stage_confidence": self.stage_confidence,
            "lodging_detected": self.lodging_detected,
            "lodging_confidence": self.lodging_confidence,
            "stage_probabilities": self.stage_probabilities,
        }


class CropCastPredictor:
    """Lazy loader around the local PyTorch EfficientNet checkpoint."""

    def __init__(self, checkpoint_path: Path = DEFAULT_CHECKPOINT) -> None:
        self.checkpoint_path = Path(checkpoint_path)
        self._model = None
        self._meta = None
        self._device = None
        self._transform = None

    @property
    def is_available(self) -> bool:
        return self.checkpoint_path.exists()

    def _ensure_loaded(self) -> bool:
        if self._model is not None:
            return True
        if not self.checkpoint_path.exists():
            return False

        import sys

        import torch
        from torchvision import transforms

        ml_dir = str(self.checkpoint_path.resolve().parents[1])
        if ml_dir not in sys.path:
            sys.path.insert(0, ml_dir)

        from model import build_cropcast_model  # type: ignore

        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        checkpoint = torch.load(self.checkpoint_path, map_location=device, weights_only=False)
        meta = checkpoint["metadata"]

        model = build_cropcast_model(
            backbone=meta.get("backbone", "efficientnet_b0"),
            num_stages=len(meta.get("stage_classes", ["growing", "nearly_ready", "ready"])),
            pretrained=False,
            dropout=float(meta.get("dropout", 0.3)),
        )
        model.load_state_dict(checkpoint["model_state_dict"])
        model.to(device)
        model.eval()

        img_size = int(meta.get("image_size", 224))
        self._transform = transforms.Compose(
            [
                transforms.Resize((img_size, img_size)),
                transforms.ToTensor(),
                transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
            ]
        )
        self._model = model
        self._meta = meta
        self._device = device
        return True

    def predict_image_bytes(self, raw_bytes: bytes) -> StagePrediction:
        """Predict crop growth stage & lodging from image bytes."""
        if not self._ensure_loaded():
            return StagePrediction(
                model_status="not_trained_yet",
                model_version="untrained",
                predicted_stage=None,
                stage_confidence=None,
                lodging_detected=None,
                lodging_confidence=None,
                stage_probabilities=None,
            )

        import io

        import torch
        from PIL import Image

        image = Image.open(io.BytesIO(raw_bytes)).convert("RGB")
        tensor = self._transform(image).unsqueeze(0).to(self._device)

        with torch.no_grad():
            stage_logits, lodging_logit = self._model(tensor)
            stage_probs = torch.softmax(stage_logits, dim=1)[0].cpu().tolist()
            lodging_prob = float(torch.sigmoid(lodging_logit)[0].item())

        classes = self._meta["stage_classes"]
        best_idx = int(max(range(len(stage_probs)), key=lambda i: stage_probs[i]))
        probs_map = {cls: round(float(p), 4) for cls, p in zip(classes, stage_probs)}

        return StagePrediction(
            model_status="trained",
            model_version=str(self._meta.get("model_version", "effnet-v1")),
            predicted_stage=classes[best_idx],
            stage_confidence=round(float(stage_probs[best_idx]), 4),
            lodging_detected=lodging_prob >= 0.5,
            lodging_confidence=round(lodging_prob, 4),
            stage_probabilities=probs_map,
        )
