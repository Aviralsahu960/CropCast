"""Train an offline EfficientNet Crop + Disease classifier on your RTX 4050 GPU.

Works directly on standard folder-per-class image datasets such as:
- Wheat Plant Diseases Dataset (14k+ real-world images)
- Corn or Maize Leaf Disease Dataset (~4k+ images)
- Bean / Chickpea / Mung Bean disease datasets
- New Plant Diseases Dataset (87k images, 38 classes)
- PlantDoc (real-field images)

Expected folder structure:
    data/crop_disease/
      wheat___healthy/
      wheat___leaf_rust/
      corn___healthy/
      corn___common_rust/
      corn___northern_leaf_blight/
      pulses___healthy/
      pulses___bean_rust/
      ...

Run:
    python train_crop_disease.py --data-dir data/crop_disease --out-dir checkpoints --epochs 12 --batch-size 32
"""

import argparse
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from PIL import ImageFile
import torch

ImageFile.LOAD_TRUNCATED_IMAGES = True
import torch.nn as nn
from sklearn.metrics import classification_report, f1_score
from sklearn.model_selection import train_test_split
from torch.utils.data import DataLoader, Subset
from torchvision import datasets, models, transforms


def build_classifier(backbone: str, num_classes: int, pretrained: bool = True, dropout: float = 0.3) -> nn.Module:
    if backbone == "efficientnet_b0":
        weights = models.EfficientNet_B0_Weights.DEFAULT if pretrained else None
        model = models.efficientnet_b0(weights=weights)
    elif backbone == "efficientnet_b3":
        weights = models.EfficientNet_B3_Weights.DEFAULT if pretrained else None
        model = models.efficientnet_b3(weights=weights)
    else:
        raise ValueError(f"Unsupported backbone: {backbone}")
    in_features = model.classifier[1].in_features
    model.classifier = nn.Sequential(nn.Dropout(p=dropout), nn.Linear(in_features, num_classes))
    return model


def build_transforms(image_size: int):
    train_tf = transforms.Compose(
        [
            transforms.RandomResizedCrop(image_size, scale=(0.75, 1.0)),
            transforms.RandomHorizontalFlip(p=0.5),
            transforms.RandomVerticalFlip(p=0.15),
            transforms.RandomRotation(degrees=15),
            transforms.ColorJitter(brightness=0.25, contrast=0.25, saturation=0.2, hue=0.04),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
        ]
    )
    eval_tf = transforms.Compose(
        [
            transforms.Resize((image_size, image_size)),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
        ]
    )
    return train_tf, eval_tf


def evaluate(model: nn.Module, loader: DataLoader, device: torch.device, use_amp: bool):
    model.eval()
    y_true: list[int] = []
    y_pred: list[int] = []
    with torch.no_grad():
        for images, labels in loader:
            images = images.to(device, non_blocking=True)
            with torch.amp.autocast(device_type="cuda", enabled=use_amp):
                logits = model(images)
            preds = logits.argmax(dim=1).cpu().tolist()
            y_true.extend(labels.tolist())
            y_pred.extend(preds)
    acc = float(np.mean(np.array(y_true) == np.array(y_pred)))
    macro_f1 = float(f1_score(y_true, y_pred, average="macro", zero_division=0))
    return acc, macro_f1, y_true, y_pred


def main() -> None:
    parser = argparse.ArgumentParser(description="Train CropCast Crop + Disease EfficientNet model on RTX 4050.")
    parser.add_argument("--data-dir", type=Path, required=True, help="Folder containing one subfolder per class.")
    parser.add_argument("--out-dir", type=Path, default=Path("checkpoints"))
    parser.add_argument("--backbone", type=str, default="efficientnet_b0", choices=["efficientnet_b0", "efficientnet_b3"])
    parser.add_argument("--image-size", type=int, default=224)
    parser.add_argument("--batch-size", type=int, default=128, help="128 maximizes RTX 4050 6GB throughput with FP16 AMP.")
    parser.add_argument("--epochs", type=int, default=10)
    parser.add_argument("--warmup-epochs", type=int, default=2)
    parser.add_argument("--patience", type=int, default=3, help="Stop early after N epochs without val Macro F1 gain (0 disables).")
    parser.add_argument("--resume", type=Path, default=None, help="Resume fine-tuning from an existing checkpoint (.pt).")
    parser.add_argument("--lr", type=float, default=3e-4)
    parser.add_argument("--num-workers", type=int, default=6)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--model-version", type=str, default="crop-disease-b0-v1")
    parser.add_argument("--no-pretrained", action="store_true")
    args = parser.parse_args()

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    use_amp = device.type == "cuda"
    if use_amp:
        torch.backends.cudnn.benchmark = True
    print(f"[CropCast Disease ML] Device: {device} | AMP FP16: {use_amp} | batch={args.batch_size} | workers={args.num_workers}", flush=True)

    train_tf, eval_tf = build_transforms(args.image_size)
    full_train = datasets.ImageFolder(args.data_dir, transform=train_tf)
    full_eval = datasets.ImageFolder(args.data_dir, transform=eval_tf)
    class_names = full_train.classes
    targets = [y for _, y in full_train.samples]
    print(f"[CropCast Disease ML] Loaded {len(full_train)} images across {len(class_names)} classes.", flush=True)

    # Stratified 70 / 15 / 15 split so rare diseases stay balanced across splits.
    indices = list(range(len(targets)))
    train_idx, temp_idx, _, temp_y = train_test_split(
        indices, targets, test_size=0.30, random_state=args.seed, stratify=targets
    )
    val_idx, test_idx = train_test_split(
        temp_idx, test_size=0.50, random_state=args.seed, stratify=temp_y
    )

    pin = device.type == "cuda"
    persist = args.num_workers > 0
    train_loader = DataLoader(
        Subset(full_train, train_idx),
        batch_size=args.batch_size,
        shuffle=True,
        num_workers=args.num_workers,
        pin_memory=pin,
        persistent_workers=persist,
    )
    val_loader = DataLoader(
        Subset(full_eval, val_idx),
        batch_size=args.batch_size,
        shuffle=False,
        num_workers=args.num_workers,
        pin_memory=pin,
        persistent_workers=persist,
    )
    test_loader = DataLoader(
        Subset(full_eval, test_idx),
        batch_size=args.batch_size,
        shuffle=False,
        num_workers=args.num_workers,
        pin_memory=pin,
        persistent_workers=persist,
    )

    # Class weights for imbalanced disease folders
    counts = Counter(targets[i] for i in train_idx)
    total = sum(counts.values())
    weights = torch.tensor(
        [total / (len(class_names) * max(counts.get(i, 0), 1)) for i in range(len(class_names))],
        dtype=torch.float32,
        device=device,
    )

    model = build_classifier(args.backbone, len(class_names), pretrained=not args.no_pretrained).to(device)
    if use_amp:
        model = model.to(memory_format=torch.channels_last)
    criterion = nn.CrossEntropyLoss(weight=weights)
    scaler = torch.amp.GradScaler("cuda", enabled=use_amp)

    args.out_dir.mkdir(parents=True, exist_ok=True)
    best_path = args.out_dir / "crop_disease_model.pt"
    best_f1 = -1.0
    no_improve = 0
    unfrozen = False

    if args.resume and args.resume.exists():
        print(f"[CropCast Disease ML] Resuming weights from {args.resume} (skipping warmup)...", flush=True)
        prev = torch.load(args.resume, map_location=device, weights_only=False)
        model.load_state_dict(prev["model_state_dict"])
        best_f1 = float(prev.get("metadata", {}).get("best_val_macro_f1", -1.0))
        for block in list(model.features.children())[-4:]:
            for p in block.parameters():
                p.requires_grad = True
        optimizer = torch.optim.AdamW(filter(lambda p: p.requires_grad, model.parameters()), lr=args.lr * 0.5, weight_decay=1e-4)
        scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=max(1, args.epochs))
        unfrozen = True
    else:
        # Stage 1: train head only
        for p in model.features.parameters():
            p.requires_grad = False
        optimizer = torch.optim.AdamW(model.classifier.parameters(), lr=args.lr * 3, weight_decay=1e-4)
        scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=max(1, args.epochs - args.warmup_epochs))

    for epoch in range(1, args.epochs + 1):
        if (not unfrozen) and epoch == args.warmup_epochs + 1:
            print("[CropCast Disease ML] Unfreezing top 4 EfficientNet blocks...", flush=True)
            for block in list(model.features.children())[-4:]:
                for p in block.parameters():
                    p.requires_grad = True
            optimizer = torch.optim.AdamW(filter(lambda p: p.requires_grad, model.parameters()), lr=args.lr, weight_decay=1e-4)
            scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=max(1, args.epochs - args.warmup_epochs))
            unfrozen = True

        model.train()
        running_loss = 0.0
        n_batches = len(train_loader)
        for b_idx, (images, labels) in enumerate(train_loader, start=1):
            images = images.to(device, non_blocking=True)
            if use_amp:
                images = images.to(memory_format=torch.channels_last)
            labels = labels.to(device, non_blocking=True)
            optimizer.zero_grad(set_to_none=True)
            with torch.amp.autocast(device_type="cuda", enabled=use_amp):
                logits = model(images)
                loss = criterion(logits, labels)
            scaler.scale(loss).backward()
            scaler.step(optimizer)
            scaler.update()
            running_loss += float(loss.item()) * images.size(0)
            if b_idx % 200 == 0 or b_idx == n_batches:
                print(f"  [epoch {epoch:02d}] batch {b_idx}/{n_batches} | cur_loss={loss.item():.4f}", flush=True)

        train_loss = running_loss / len(train_idx)
        val_acc, val_f1, _, _ = evaluate(model, val_loader, device, use_amp)
        if epoch > args.warmup_epochs:
            scheduler.step()
        print(f"Epoch {epoch:02d}/{args.epochs} | loss={train_loss:.4f} | val_acc={val_acc:.4f} | val_macro_f1={val_f1:.4f}", flush=True)

        if val_f1 > best_f1:
            best_f1 = val_f1
            no_improve = 0
            torch.save(
                {
                    "model_state_dict": model.state_dict(),
                    "metadata": {
                        "task": "crop_and_disease",
                        "model_version": args.model_version,
                        "backbone": args.backbone,
                        "image_size": args.image_size,
                        "class_names": class_names,
                        "best_val_macro_f1": round(best_f1, 4),
                        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
                    },
                },
                best_path,
            )
        else:
            no_improve += 1
            if args.patience > 0 and unfrozen and no_improve >= args.patience:
                print(f"[CropCast Disease ML] Early stopping triggered after {args.patience} epochs without gain.", flush=True)
                break

    ckpt = torch.load(best_path, map_location=device, weights_only=False)
    model.load_state_dict(ckpt["model_state_dict"])
    test_acc, test_f1, y_true, y_pred = evaluate(model, test_loader, device, use_amp)
    report = classification_report(y_true, y_pred, target_names=class_names, output_dict=True, zero_division=0)

    summary = {
        "model_version": args.model_version,
        "backbone": args.backbone,
        "num_classes": len(class_names),
        "class_names": class_names,
        "test_accuracy": round(test_acc, 4),
        "test_macro_f1": round(test_f1, 4),
        "classification_report": report,
    }
    (args.out_dir / "crop_disease_eval.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    # Save training bar chart of per-class F1
    f1s = [report[c]["f1-score"] for c in class_names]
    fig, ax = plt.subplots(figsize=(max(7, len(class_names) * 0.45), 4.5))
    ax.barh(class_names, f1s, color="#1e6b38")
    ax.set_xlim(0, 1.0)
    ax.set_xlabel("F1 Score (test split)")
    ax.set_title(f"CropCast Crop + Disease Test Macro F1 = {test_f1:.3f}")
    fig.tight_layout()
    fig.savefig(args.out_dir / "crop_disease_f1.png", dpi=150)
    plt.close(fig)

    print(f"[CropCast Disease ML] Test Accuracy={test_acc:.4f} | Macro F1={test_f1:.4f}", flush=True)
    print(f"[CropCast Disease ML] Saved -> {best_path}", flush=True)


if __name__ == "__main__":
    main()
