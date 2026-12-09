import argparse
import csv
import json
import random
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from sklearn.metrics import f1_score
from torch.utils.data import DataLoader, Dataset
from torchvision import transforms
from torchvision.models import ResNet18_Weights, resnet18

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
PV_ROOT = ROOT / "data" / "PlantVillage-Dataset" / "raw" / "color"
SEG_ROOT = ROOT / "data" / "PlantVillage-Dataset" / "raw" / "segmented"
MODELS = ROOT / "models"

CLASSES = [
    ("Tomato___healthy", "Tomato healthy"),
    ("Tomato___Bacterial_spot", "Tomato bacterial spot"),
    ("Tomato___Early_blight", "Tomato early blight"),
    ("Tomato___Late_blight", "Tomato late blight"),
    ("Tomato___Leaf_Mold", "Tomato leaf mold"),
    ("Tomato___Septoria_leaf_spot", "Tomato Septoria leaf spot"),
    ("Tomato___Tomato_mosaic_virus", "Tomato mosaic virus"),
    ("Tomato___Tomato_Yellow_Leaf_Curl_Virus", "Tomato yellow leaf curl virus"),
    ("Potato___Early_blight", "Potato early blight"),
    ("Potato___Late_blight", "Potato late blight"),
]
CLASS_TO_IDX = {folder: i for i, (folder, _name) in enumerate(CLASSES)}
NAME_TO_IDX = {name: i for i, (_folder, name) in enumerate(CLASSES)}
VAL_LABELS = [0, 1, 2, 3, 4, 5, 7, 8, 9]
MEAN = [0.485, 0.456, 0.406]
STD = [0.229, 0.224, 0.225]


def macro_f1_9(y_true_idx, y_pred_idx):
    return f1_score(y_true_idx, y_pred_idx, labels=VAL_LABELS, average="macro", zero_division=0)


def segmented_relpath(image_path: str) -> str:
    folder, filename = image_path.split("/", 1)
    return f"{folder}/{Path(filename).stem}_final_masked.jpg"


class LeafDataset(Dataset):
    def __init__(self, rows, variant, transform):
        self.rows = rows
        self.variant = variant
        self.transform = transform

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, i):
        row = self.rows[i]
        if self.variant == "segmented":
            path = SEG_ROOT / segmented_relpath(row["image_path"])
        else:
            path = PV_ROOT / row["image_path"]
        img = Image.open(path).convert("RGB")
        return self.transform(img), CLASS_TO_IDX[row["class_folder"]]


def build_model():
    model = resnet18(weights=ResNet18_Weights.IMAGENET1K_V1)
    model.fc = torch.nn.Linear(model.fc.in_features, 10)
    return model


@torch.no_grad()
def evaluate(model, loader, device):
    model.eval()
    y_true, y_pred, probs = [], [], []
    for x, y in loader:
        logits = model(x.to(device))
        p = torch.softmax(logits, dim=1).cpu().numpy()
        probs.append(p)
        y_pred.extend(p.argmax(axis=1).tolist())
        y_true.extend(y.tolist())
    probs = np.vstack(probs)
    return macro_f1_9(y_true, y_pred), y_true, y_pred, probs


def check_b1_metric():
    rows = list(csv.DictReader(open(PROCESSED / "06_baseline_validation_predictions.csv", encoding="utf-8-sig")))
    y_true = [NAME_TO_IDX[r["true_class"]] for r in rows]
    y_pred = [NAME_TO_IDX[r["b1_pred"]] for r in rows]
    value = macro_f1_9(y_true, y_pred)
    print("B1 recompute with CNN metric:", round(value, 4))
    assert abs(value - 0.7263) < 5e-5, f"B1 metric mismatch: {value}"
    return value


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", choices=["colour", "segmented"], required=True)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--batch-size", type=int, default=32)
    ap.add_argument("--head-epochs", type=int, default=4)
    ap.add_argument("--finetune-epochs", type=int, default=12)
    ap.add_argument("--patience", type=int, default=3)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--device", choices=["auto", "cuda", "cpu"], default="auto")
    args = ap.parse_args()

    random.seed(args.seed)
    np.random.seed(args.seed % (2**32))
    torch.manual_seed(args.seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(args.seed)
    torch.backends.cudnn.benchmark = False
    try:
        torch.use_deterministic_algorithms(True, warn_only=True)
    except TypeError:
        try:
            torch.use_deterministic_algorithms(True)
        except Exception as exc:
            print("deterministic algorithms unavailable:", type(exc).__name__)
    except Exception as exc:
        print("deterministic algorithms unavailable:", type(exc).__name__)

    device = "cuda" if (args.device == "auto" and torch.cuda.is_available()) else ("cpu" if args.device != "cuda" else "cuda")
    if args.device == "cuda" and not torch.cuda.is_available():
        raise SystemExit("CUDA requested but not available")
    print("device:", device, "variant:", args.variant, "batch:", args.batch_size, "limit:", args.limit)

    check_b1_metric()

    rows = list(csv.DictReader(open(PROCESSED / "06_plantvillage_frozen_split.csv", encoding="utf-8-sig")))
    train_rows = [r for r in rows if r["split"] == "train"]
    val_rows = [r for r in rows if r["split"] == "validation"]
    if args.limit is not None:
        train_rows = train_rows[: args.limit]
        val_rows = val_rows[: args.limit]
    print("train rows:", len(train_rows), "val rows:", len(val_rows))

    train_tf = transforms.Compose([
        transforms.Resize(256),
        transforms.RandomCrop(224),
        transforms.RandomHorizontalFlip(0.5),
        transforms.RandomVerticalFlip(0.5),
        transforms.RandomRotation(30),
        transforms.ColorJitter(brightness=0.2, contrast=0.2, saturation=0.2, hue=0.02),
        transforms.ToTensor(),
        transforms.Normalize(MEAN, STD),
    ])
    eval_tf = transforms.Compose([
        transforms.Resize(256),
        transforms.CenterCrop(224),
        transforms.ToTensor(),
        transforms.Normalize(MEAN, STD),
    ])

    gen = torch.Generator()
    gen.manual_seed(args.seed)
    train_loader = DataLoader(LeafDataset(train_rows, args.variant, train_tf), batch_size=args.batch_size, shuffle=True, num_workers=0, generator=gen)
    val_loader = DataLoader(LeafDataset(val_rows, args.variant, eval_tf), batch_size=args.batch_size, shuffle=False, num_workers=0)

    MODELS.mkdir(exist_ok=True)
    smoke = args.limit is not None
    ckpt = MODELS / (f"resnet18_{args.variant}_smoke.pth" if smoke else f"resnet18_{args.variant}_best.pth")
    meta_path = MODELS / (f"resnet18_{args.variant}_smoke_metadata.json" if smoke else f"resnet18_{args.variant}_best_metadata.json")
    pred_path = PROCESSED / (f"09_cnn_{args.variant}_smoke_validation_predictions.csv" if smoke else f"09_cnn_{args.variant}_validation_predictions.csv")
    summ_path = PROCESSED / (f"09_cnn_{args.variant}_smoke_summary.json" if smoke else f"09_cnn_{args.variant}_summary.json")

    model = build_model().to(device)
    loss_fn = torch.nn.CrossEntropyLoss()

    best_score = -1.0
    best_epoch = 0
    epoch_counter = 0
    t_start = time.time()

    def run_epochs(n_epochs, optimizer_factory, phase_name, patience=None):
        nonlocal best_score, best_epoch, epoch_counter
        bad = 0
        opt = optimizer_factory()
        for ep in range(1, n_epochs + 1):
            epoch_counter += 1
            model.train()
            if phase_name == "head":
                for name, module in model.named_children():
                    if name != "fc":
                        module.eval()
            t0 = time.time()
            for x, y in train_loader:
                opt.zero_grad()
                loss = loss_fn(model(x.to(device)), y.to(device))
                loss.backward()
                opt.step()
            score, _, _, _ = evaluate(model, val_loader, device)
            improved = score > best_score
            if improved:
                best_score = score
                best_epoch = epoch_counter
                torch.save(model.state_dict(), ckpt)
                bad = 0
            else:
                bad += 1
            print(f"{phase_name} epoch {ep} ({epoch_counter}): val macro-F1 {score:.4f} best {best_score:.4f} ({round(time.time() - t0, 1)}s)")
            if patience is not None and bad >= patience:
                print("early stop:", phase_name)
                break

    for p in model.parameters():
        p.requires_grad = False
    for p in model.fc.parameters():
        p.requires_grad = True
    run_epochs(args.head_epochs, lambda: torch.optim.AdamW(model.fc.parameters(), lr=1e-3, weight_decay=1e-4), "head")

    for p in model.parameters():
        p.requires_grad = True

    def finetune_opt():
        backbone = [p for n, p in model.named_parameters() if not n.startswith("fc.")]
        return torch.optim.AdamW([
            {"params": backbone, "lr": 1e-4},
            {"params": model.fc.parameters(), "lr": 1e-3},
        ], weight_decay=1e-4)

    run_epochs(args.finetune_epochs, finetune_opt, "finetune", patience=args.patience)

    model.load_state_dict(torch.load(ckpt, map_location=device))
    score, y_true, y_pred, probs = evaluate(model, val_loader, device)
    print("final (best checkpoint) val macro-F1:", round(score, 4), "best epoch:", best_epoch)

    with open(pred_path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["image_path", "true_class", "pred_class", "max_prob"] + [f"prob_{i}" for i in range(10)])
        for row, yt, yp, pr in zip(val_rows, y_true, y_pred, probs):
            w.writerow([row["image_path"], CLASSES[yt][1], CLASSES[yp][1], f"{pr.max():.6f}"] + [f"{v:.6f}" for v in pr])
    print("wrote", pred_path, "rows", len(val_rows))

    per_class = f1_score(y_true, y_pred, labels=VAL_LABELS, average=None, zero_division=0)
    per_class_map = {CLASSES[i][1]: round(float(v), 4) for i, v in zip(VAL_LABELS, per_class)}
    total_secs = round(time.time() - t_start, 1)
    metadata = {
        "variant": args.variant,
        "seed": args.seed,
        "batch_size": args.batch_size,
        "device": device,
        "weights": "ResNet18_Weights.IMAGENET1K_V1",
        "torch": torch.__version__,
        "torchvision": __import__("torchvision").__version__,
        "class_order": [folder for folder, _ in CLASSES],
        "val_labels": VAL_LABELS,
        "train_transform": "Resize(256) RandomCrop(224) HFlip(0.5) VFlip(0.5) Rotation(30) ColorJitter(0.2,0.2,0.2,0.02) ToTensor Normalize(ImageNet)",
        "eval_transform": "Resize(256) CenterCrop(224) ToTensor Normalize(ImageNet)",
        "phase1": {"epochs_requested": args.head_epochs, "lr_head": 1e-3, "backbone": "frozen+eval"},
        "phase2": {"epochs_requested": args.finetune_epochs, "lr_backbone": 1e-4, "lr_head": 1e-3, "patience": args.patience},
        "loss": "cross_entropy unweighted",
        "best_epoch": best_epoch,
        "best_val_macro_f1": round(float(best_score), 4),
        "final_val_macro_f1": round(float(score), 4),
        "per_class_f1": per_class_map,
        "train_rows": len(train_rows),
        "val_rows": len(val_rows),
        "limit": args.limit,
        "seconds_total": total_secs,
        "checkpoint": ckpt.name,
        "predictions": str(pred_path.relative_to(ROOT)),
        "command": " ".join([f"--{k}={v}" for k, v in vars(args).items()]),
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
    }
    with open(meta_path, "w", encoding="utf-8") as fh:
        json.dump(metadata, fh, indent=2)
    with open(summ_path, "w", encoding="utf-8") as fh:
        json.dump({k: metadata[k] for k in ("variant", "seed", "best_epoch", "best_val_macro_f1", "final_val_macro_f1", "per_class_f1", "train_rows", "val_rows", "seconds_total", "checkpoint")}, fh, indent=2)
    print("wrote", meta_path)
    print("wrote", summ_path)


if __name__ == "__main__":
    main()
