"""Backend wrappers for CropCast EfficientNet models (stage/lodging + crop/disease).

Prefers lightweight ONNX Runtime CPU models under `backend/models/*.onnx` (~100 MB RAM,
zero PyTorch dependency — fits comfortably on Render Free 512 MB RAM tier), with an
optional PyTorch fallback if only a `.pt` checkpoint is supplied.

Stays honest: if a model file does not exist yet on disk, returns
`model_status="not_trained_yet"` instead of fabricating predictions.
"""

import io
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image

BACKEND_MODELS_DIR = Path(__file__).resolve().parent.parent.parent / "models"
ML_CHECKPOINTS_DIR = Path(__file__).resolve().parents[3] / "ml" / "checkpoints"

DEFAULT_STAGE_ONNX = BACKEND_MODELS_DIR / "best_model.onnx"
DEFAULT_STAGE_CHECKPOINT = ML_CHECKPOINTS_DIR / "best_model.pt"

DEFAULT_DISEASE_ONNX = BACKEND_MODELS_DIR / "crop_disease_model.onnx"
DEFAULT_DISEASE_CHECKPOINT = ML_CHECKPOINTS_DIR / "crop_disease_model.pt"

DISEASE_LABELS_PATH = Path(__file__).resolve().parent.parent / "data" / "disease_labels.json"

IMAGENET_MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32).reshape(1, 3, 1, 1)
IMAGENET_STD = np.array([0.229, 0.224, 0.225], dtype=np.float32).reshape(1, 3, 1, 1)


def _preprocess_numpy(raw_bytes: bytes, img_size: int) -> np.ndarray:
    image = Image.open(io.BytesIO(raw_bytes)).convert("RGB").resize((img_size, img_size), Image.Resampling.BILINEAR)
    arr = np.asarray(image, dtype=np.float32) / 255.0  # HWC
    arr = np.transpose(arr, (2, 0, 1))[np.newaxis, ...]  # NCHW
    return (arr - IMAGENET_MEAN) / IMAGENET_STD


def _softmax(logits: np.ndarray) -> np.ndarray:
    shifted = logits - np.max(logits)
    exps = np.exp(shifted)
    return exps / np.sum(exps)


def _sigmoid(x: float) -> float:
    return float(1.0 / (1.0 + np.exp(-x)))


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


@dataclass(frozen=True)
class CropDiseasePrediction:
    model_status: str  # "trained" or "not_trained_yet"
    model_version: str
    class_key: str | None
    detected_crop: str | None
    confidence: float | None
    healthy: bool | None
    label_en: str | None
    label_hi: str | None
    advice_en: str | None
    advice_hi: str | None
    top_predictions: list[dict]

    def to_dict(self) -> dict:
        return {
            "model_status": self.model_status,
            "model_version": self.model_version,
            "class_key": self.class_key,
            "detected_crop": self.detected_crop,
            "confidence": self.confidence,
            "healthy": self.healthy,
            "label_en": self.label_en,
            "label_hi": self.label_hi,
            "advice_en": self.advice_en,
            "advice_hi": self.advice_hi,
            "top_predictions": self.top_predictions,
        }


class CropCastPredictor:
    """Lazy loader around the growth stage & lodging EfficientNet model (ONNX preferred)."""

    def __init__(self, checkpoint_path: Path | None = None) -> None:
        if checkpoint_path is not None:
            self.checkpoint_path = Path(checkpoint_path)
            self.onnx_path = (
                self.checkpoint_path
                if self.checkpoint_path.suffix.lower() == ".onnx"
                else self.checkpoint_path.with_suffix(".onnx")
            )
        else:
            self.onnx_path = DEFAULT_STAGE_ONNX
            self.checkpoint_path = DEFAULT_STAGE_CHECKPOINT

        self._backend: str | None = None  # "onnx" | "torch"
        self._ort_session = None
        self._model = None
        self._meta = None
        self._device = None
        self._transform = None

    @property
    def is_available(self) -> bool:
        return self.onnx_path.exists() or self.checkpoint_path.exists()

    def _ensure_loaded(self) -> bool:
        if self._backend is not None:
            return True

        meta_path = self.onnx_path.with_suffix(".meta.json")
        if self.onnx_path.exists() and meta_path.exists():
            import onnxruntime as ort

            self._meta = json.loads(meta_path.read_text(encoding="utf-8"))
            self._ort_session = ort.InferenceSession(str(self.onnx_path), providers=["CPUExecutionProvider"])
            self._backend = "onnx"
            return True

        if not self.checkpoint_path.exists() or self.checkpoint_path.suffix.lower() != ".pt":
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
        self._backend = "torch"
        return True

    def predict_image_bytes(self, raw_bytes: bytes) -> StagePrediction:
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

        if self._backend == "onnx":
            img_size = int(self._meta.get("image_size", 224))
            batch = _preprocess_numpy(raw_bytes, img_size)
            stage_logits, lodging_logit = self._ort_session.run(
                ["stage_logits", "lodging_logit"],
                {"image": batch},
            )
            stage_probs = _softmax(stage_logits[0]).tolist()
            lodging_prob = _sigmoid(float(lodging_logit[0]))
        else:
            import torch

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


class CropDiseasePredictor:
    """Lazy loader around the 22-class Crop + Disease EfficientNet model (ONNX preferred)."""

    def __init__(
        self,
        checkpoint_path: Path | None = None,
        labels_path: Path = DISEASE_LABELS_PATH,
    ) -> None:
        if checkpoint_path is not None:
            self.checkpoint_path = Path(checkpoint_path)
            self.onnx_path = (
                self.checkpoint_path
                if self.checkpoint_path.suffix.lower() == ".onnx"
                else self.checkpoint_path.with_suffix(".onnx")
            )
        else:
            self.onnx_path = DEFAULT_DISEASE_ONNX
            self.checkpoint_path = DEFAULT_DISEASE_CHECKPOINT

        self.labels_path = Path(labels_path)
        self._backend: str | None = None  # "onnx" | "torch"
        self._ort_session = None
        self._model = None
        self._meta = None
        self._labels: dict = {}
        self._device = None
        self._transform = None

    @property
    def is_available(self) -> bool:
        return self.onnx_path.exists() or self.checkpoint_path.exists()

    def _ensure_loaded(self) -> bool:
        if self._backend is not None:
            return True

        meta_path = self.onnx_path.with_suffix(".meta.json")
        if self.onnx_path.exists() and meta_path.exists():
            import onnxruntime as ort

            self._meta = json.loads(meta_path.read_text(encoding="utf-8"))
            if self.labels_path.exists():
                self._labels = json.loads(self.labels_path.read_text(encoding="utf-8"))
            self._ort_session = ort.InferenceSession(str(self.onnx_path), providers=["CPUExecutionProvider"])
            self._backend = "onnx"
            return True

        if not self.checkpoint_path.exists() or self.checkpoint_path.suffix.lower() != ".pt":
            return False

        import torch
        import torch.nn as nn
        from torchvision import models, transforms

        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        checkpoint = torch.load(self.checkpoint_path, map_location=device, weights_only=False)
        meta = checkpoint["metadata"]
        class_names = meta["class_names"]
        backbone = meta.get("backbone", "efficientnet_b0")

        if backbone == "efficientnet_b3":
            model = models.efficientnet_b3(weights=None)
        else:
            model = models.efficientnet_b0(weights=None)
        in_features = model.classifier[1].in_features
        model.classifier = nn.Sequential(nn.Dropout(p=0.3), nn.Linear(in_features, len(class_names)))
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
        if self.labels_path.exists():
            self._labels = json.loads(self.labels_path.read_text(encoding="utf-8"))

        self._model = model
        self._meta = meta
        self._device = device
        self._backend = "torch"
        return True

    def predict_image_bytes(self, raw_bytes: bytes) -> CropDiseasePrediction:
        if not self._ensure_loaded():
            return CropDiseasePrediction(
                model_status="not_trained_yet",
                model_version="untrained",
                class_key=None,
                detected_crop=None,
                confidence=None,
                healthy=None,
                label_en=None,
                label_hi=None,
                advice_en=None,
                advice_hi=None,
                top_predictions=[],
            )

        if self._backend == "onnx":
            img_size = int(self._meta.get("image_size", 224))
            batch = _preprocess_numpy(raw_bytes, img_size)
            (logits,) = self._ort_session.run(["logits"], {"image": batch})
            probs = _softmax(logits[0]).tolist()
        else:
            import torch

            image = Image.open(io.BytesIO(raw_bytes)).convert("RGB")
            tensor = self._transform(image).unsqueeze(0).to(self._device)
            with torch.no_grad():
                logits = self._model(tensor)
                probs = torch.softmax(logits, dim=1)[0].cpu().tolist()

        class_names = self._meta["class_names"]
        ranked = sorted(enumerate(probs), key=lambda x: x[1], reverse=True)
        best_idx, best_prob = ranked[0]
        best_key = class_names[best_idx]
        info = self._labels.get(best_key, {})
        detected_crop = info.get("crop") or (best_key.split("___")[0] if "___" in best_key else None)

        top_preds = []
        for idx, p in ranked[:3]:
            key = class_names[idx]
            meta_info = self._labels.get(key, {})
            top_preds.append(
                {
                    "class_key": key,
                    "crop": meta_info.get("crop") or key.split("___")[0],
                    "label_en": meta_info.get("label_en", key),
                    "label_hi": meta_info.get("label_hi", key),
                    "confidence": round(float(p), 4),
                }
            )

        return CropDiseasePrediction(
            model_status="trained",
            model_version=str(self._meta.get("model_version", "crop-disease-b0-v1")),
            class_key=best_key,
            detected_crop=detected_crop,
            confidence=round(float(best_prob), 4),
            healthy=info.get("healthy"),
            label_en=info.get("label_en", best_key),
            label_hi=info.get("label_hi", best_key),
            advice_en=info.get("advice_en"),
            advice_hi=info.get("advice_hi"),
            top_predictions=top_preds,
        )
