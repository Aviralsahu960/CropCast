"""Single-image CLI predictor for CropCast EfficientNet checkpoints."""

import argparse
import json
from pathlib import Path

import torch
from PIL import Image
from torchvision import transforms

from model import build_cropcast_model


def main() -> None:
    parser = argparse.ArgumentParser(description="Predict crop stage & lodging on a single photo.")
    parser.add_argument("--checkpoint", type=Path, default=Path("checkpoints/best_model.pt"))
    parser.add_argument("--image", type=Path, required=True)
    args = parser.parse_args()

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    ckpt = torch.load(args.checkpoint, map_location=device, weights_only=False)
    meta = ckpt["metadata"]

    model = build_cropcast_model(
        backbone=meta.get("backbone", "efficientnet_b0"),
        num_stages=len(meta["stage_classes"]),
        pretrained=False,
        dropout=float(meta.get("dropout", 0.3)),
    ).to(device)
    model.load_state_dict(ckpt["model_state_dict"])
    model.eval()

    img_size = int(meta.get("image_size", 224))
    tf = transforms.Compose(
        [
            transforms.Resize((img_size, img_size)),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
        ]
    )

    image = Image.open(args.image).convert("RGB")
    tensor = tf(image).unsqueeze(0).to(device)
    with torch.no_grad():
        stage_logits, lodging_logit = model(tensor)
        probs = torch.softmax(stage_logits, dim=1)[0].cpu().tolist()
        lodging_prob = float(torch.sigmoid(lodging_logit)[0].item())

    classes = meta["stage_classes"]
    best_idx = int(max(range(len(probs)), key=lambda i: probs[i]))
    print(
        json.dumps(
            {
                "model_version": meta.get("model_version"),
                "device": str(device),
                "predicted_stage": classes[best_idx],
                "stage_confidence": round(probs[best_idx], 4),
                "lodging_detected": lodging_prob >= 0.5,
                "lodging_confidence": round(lodging_prob, 4),
                "probabilities": {c: round(p, 4) for c, p in zip(classes, probs)},
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
