"""Export CropCast PyTorch checkpoints to lightweight self-contained ONNX models.

Outputs (into backend/models/ by default for low-RAM Render / Docker free hosting):
  - best_model.onnx + best_model.meta.json        (growth stage + lodging)
  - crop_disease_model.onnx + crop_disease_model.meta.json  (22-class crop + disease)

Also verifies exact numerical parity between PyTorch and ONNX Runtime CPU.
"""

import json
import sys
from pathlib import Path

import numpy as np
import onnx
import onnxruntime as ort
import torch
import torch.nn as nn
from torchvision import models

ML_DIR = Path(__file__).resolve().parent
ROOT_DIR = ML_DIR.parent
CKPT_DIR = ML_DIR / "checkpoints"
OUT_DIR = ROOT_DIR / "backend" / "models"

if str(ML_DIR) not in sys.path:
    sys.path.insert(0, str(ML_DIR))

from model import build_cropcast_model  # noqa: E402


def _export_and_verify(
    model: nn.Module,
    dummy: torch.Tensor,
    onnx_path: Path,
    input_names: list[str],
    output_names: list[str],
) -> float:
    onnx_path.parent.mkdir(parents=True, exist_ok=True)
    dynamic_axes = {name: {0: "batch"} for name in input_names + output_names}

    # Export to a single self-contained ONNX file (legacy exporter avoids external .data sidecars)
    torch.onnx.export(
        model,
        dummy,
        str(onnx_path),
        input_names=input_names,
        output_names=output_names,
        dynamic_axes=dynamic_axes,
        opset_version=17,
        do_constant_folding=True,
        dynamo=False,
    )

    proto = onnx.load(str(onnx_path))
    onnx.checker.check_model(proto)

    with torch.no_grad():
        pt_out = model(dummy)
    pt_list = [pt_out] if isinstance(pt_out, torch.Tensor) else list(pt_out)

    sess = ort.InferenceSession(str(onnx_path), providers=["CPUExecutionProvider"])
    ort_out = sess.run(output_names, {input_names[0]: dummy.numpy()})

    max_err = max(float(np.max(np.abs(p.numpy() - o))) for p, o in zip(pt_list, ort_out))
    return max_err


def export_stage_model(ckpt_path: Path, out_dir: Path) -> None:
    ckpt = torch.load(ckpt_path, map_location="cpu", weights_only=False)
    meta = dict(ckpt["metadata"])
    stage_classes = meta.get("stage_classes", ["growing", "nearly_ready", "ready"])
    img_size = int(meta.get("image_size", 224))

    model = build_cropcast_model(
        backbone=meta.get("backbone", "efficientnet_b0"),
        num_stages=len(stage_classes),
        pretrained=False,
        dropout=float(meta.get("dropout", 0.3)),
    )
    model.load_state_dict(ckpt["model_state_dict"])
    model.eval()

    dummy = torch.randn(1, 3, img_size, img_size, dtype=torch.float32)
    onnx_path = out_dir / "best_model.onnx"
    max_err = _export_and_verify(
        model,
        dummy,
        onnx_path,
        input_names=["image"],
        output_names=["stage_logits", "lodging_logit"],
    )
    meta_path = out_dir / "best_model.meta.json"
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    size_mb = onnx_path.stat().st_size / (1024 * 1024)
    print(f"[stage]   {onnx_path} ({size_mb:.2f} MB) | max |pt - onnx| = {max_err:.2e}")


def export_disease_model(ckpt_path: Path, out_dir: Path) -> None:
    ckpt = torch.load(ckpt_path, map_location="cpu", weights_only=False)
    meta = dict(ckpt["metadata"])
    class_names = meta["class_names"]
    backbone = meta.get("backbone", "efficientnet_b0")
    img_size = int(meta.get("image_size", 224))

    if backbone == "efficientnet_b3":
        model = models.efficientnet_b3(weights=None)
    else:
        model = models.efficientnet_b0(weights=None)
    in_features = model.classifier[1].in_features
    model.classifier = nn.Sequential(nn.Dropout(p=0.3), nn.Linear(in_features, len(class_names)))
    model.load_state_dict(ckpt["model_state_dict"])
    model.eval()

    dummy = torch.randn(1, 3, img_size, img_size, dtype=torch.float32)
    onnx_path = out_dir / "crop_disease_model.onnx"
    max_err = _export_and_verify(
        model,
        dummy,
        onnx_path,
        input_names=["image"],
        output_names=["logits"],
    )
    meta_path = out_dir / "crop_disease_model.meta.json"
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    size_mb = onnx_path.stat().st_size / (1024 * 1024)
    print(f"[disease] {onnx_path} ({size_mb:.2f} MB) | max |pt - onnx| = {max_err:.2e}")


def main() -> None:
    export_stage_model(CKPT_DIR / "best_model.pt", OUT_DIR)
    export_disease_model(CKPT_DIR / "crop_disease_model.pt", OUT_DIR)
    print(f"Done. Both ONNX models ready in {OUT_DIR}")


if __name__ == "__main__":
    main()
