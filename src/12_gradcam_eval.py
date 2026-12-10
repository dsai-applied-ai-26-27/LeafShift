import csv
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch
from captum.attr import LayerGradCam
from PIL import Image
from torchvision import transforms
from torchvision.models import resnet18

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
PV_ROOT = ROOT / "data" / "PlantVillage-Dataset" / "raw" / "color"
SEG_ROOT = ROOT / "data" / "PlantVillage-Dataset" / "raw" / "segmented"
MODELS = ROOT / "models"
OUT = ROOT / "outputs" / "gradcam"
OUT.mkdir(parents=True, exist_ok=True)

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
CLASS_TO_IDX = {folder: i for i, (folder, _n) in enumerate(CLASSES)}
NAME_TO_IDX = {name: i for i, (_f, name) in enumerate(CLASSES)}
VAL_LABELS = [0, 1, 2, 3, 4, 5, 7, 8, 9]
MEAN = torch.tensor([0.485, 0.456, 0.406]).view(1, 3, 1, 1)
STD = torch.tensor([0.229, 0.224, 0.225]).view(1, 3, 1, 1)
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
EVAL_TF = transforms.Compose([transforms.Resize(256), transforms.CenterCrop(224), transforms.ToTensor()])
STRIP = np.zeros((224, 224), dtype=bool)
STRIP[:44, :] = True
STRIP[180:, :] = True
STRIP[:, :44] = True
STRIP[:, 180:] = True


def segmented_relpath(image_path):
    folder, filename = image_path.split("/", 1)
    return f"{folder}/{Path(filename).stem}_final_masked.jpg"


def load_model(variant):
    model = resnet18(weights=None)
    model.fc = torch.nn.Linear(model.fc.in_features, 10)
    ckpt = MODELS / f"resnet18_{variant}_best.pth"
    model.load_state_dict(torch.load(ckpt, map_location=DEVICE))
    model = model.to(DEVICE)
    model.eval()
    return model


def image_and_tensor(row, variant):
    if variant == "segmented":
        path = SEG_ROOT / segmented_relpath(row["image_path"])
    else:
        path = PV_ROOT / row["image_path"]
    pil = Image.open(path).convert("RGB")
    tensor = EVAL_TF(pil)
    display = (tensor.numpy().transpose(1, 2, 0) * 255).astype(np.uint8)
    x = ((tensor - MEAN.squeeze(0).view(3, 1, 1)) / STD.squeeze(0).view(3, 1, 1)).unsqueeze(0).to(DEVICE)
    return display, x


def cam_map(attributor, x, target_idx):
    attr = attributor.attribute(x, target=int(target_idx))
    m = attr[0].sum(dim=0)
    m = torch.relu(m)
    peak = m.max()
    if float(peak) > 0:
        m = m / peak
    m = torch.nn.functional.interpolate(m.unsqueeze(0).unsqueeze(0), size=(224, 224), mode="bilinear", align_corners=False)[0, 0]
    return m.detach().cpu().numpy()


def overlay(display, heat):
    color = plt.cm.get_cmap("jet")(heat)[..., :3] * 255
    return (0.55 * display.astype(float) + 0.45 * color).astype(np.uint8)


def make_figure(path, rows_pairs, attributor, variant, title):
    fig, axes = plt.subplots(9, 2, figsize=(10, 34))
    for r, cls_idx in enumerate(VAL_LABELS):
        items = rows_pairs[cls_idx]
        for c in range(2):
            ax = axes[r][c]
            if c >= len(items) or items[c] is None:
                ax.axis("off")
                continue
            row = items[c]
            display, x = image_and_tensor(row, variant)
            heat = cam_map(attributor, x, row["_pred_idx"])
            ax.imshow(overlay(display, heat))
            ax.set_title(f"true: {CLASSES[row['_true_idx']][1]} | pred: {CLASSES[row['_pred_idx']][1]} | {row['_conf']:.3f}", fontsize=7)
            ax.axis("off")
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)
    print("saved", path, flush=True)


def main():
    split = list(csv.DictReader(open(PROCESSED / "06_plantvillage_frozen_split.csv", encoding="utf-8-sig")))
    val_rows = [r for r in split if r["split"] == "validation"]
    ratio_rows = []
    summary = {}

    for variant in ("colour", "segmented"):
        preds = list(csv.DictReader(open(PROCESSED / f"09_cnn_{variant}_validation_predictions.csv", encoding="utf-8-sig")))
        assert [r["image_path"] for r in preds] == [r["image_path"] for r in val_rows], variant
        enriched = []
        for row, p in zip(val_rows, preds):
            enriched.append({**row, "_true_idx": NAME_TO_IDX[p["true_class"]], "_pred_idx": NAME_TO_IDX[p["pred_class"]], "_conf": float(p["max_prob"])})

        model = load_model(variant)
        attributor = LayerGradCam(model, model.layer4[-1])

        ratios = []
        for i, row in enumerate(enriched):
            _display, x = image_and_tensor(row, variant)
            heat = cam_map(attributor, x, row["_pred_idx"])
            total = float(heat.sum())
            ratio = float(heat[STRIP].sum() / total) if total > 0 else 0.0
            ratios.append(ratio)
            ratio_rows.append({"variant": variant, "image_path": row["image_path"],
                               "true_class": CLASSES[row["_true_idx"]][1], "pred_class": CLASSES[row["_pred_idx"]][1],
                               "correct": row["_true_idx"] == row["_pred_idx"], "border_ratio": round(ratio, 6)})
            if (i + 1) % 500 == 0:
                print(variant, "border", i + 1, "/", len(enriched), flush=True)

        ratios = np.array(ratios)
        correct_mask = np.array([r["_true_idx"] == r["_pred_idx"] for r in enriched])
        summary[variant] = {
            "border_ratio_overall": round(float(ratios.mean()), 4),
            "border_ratio_correct": round(float(ratios[correct_mask].mean()), 4),
            "border_ratio_wrong": round(float(ratios[~correct_mask].mean()), 4) if (~correct_mask).any() else None,
            "n": int(len(ratios)), "n_wrong": int((~correct_mask).sum()),
        }
        print(variant, summary[variant], flush=True)

        correct_pairs, failure_pairs = {}, {}
        for cls_idx in VAL_LABELS:
            in_class = [r for r in enriched if r["_true_idx"] == cls_idx]
            corrects = [r for r in in_class if r["_pred_idx"] == cls_idx]
            wrongs = [r for r in in_class if r["_pred_idx"] != cls_idx]
            med = float(np.median([r["_conf"] for r in corrects]))
            closest = min(corrects, key=lambda r: (abs(r["_conf"] - med), enriched.index(r)))
            highest = max(corrects, key=lambda r: r["_conf"])
            correct_pairs[cls_idx] = [closest, highest]
            failure_pairs[cls_idx] = [
                max(wrongs, key=lambda r: r["_conf"]) if wrongs else None,
                min(corrects, key=lambda r: r["_conf"]),
            ]

        make_figure(OUT / f"{variant}_correct_panels.png", correct_pairs, attributor, variant, f"Grad-CAM correct examples ({variant}, predicted class)")
        make_figure(OUT / f"{variant}_failure_panels.png", failure_pairs, attributor, variant, f"Grad-CAM failure appendix ({variant}, predicted class)")
        del model, attributor
        if DEVICE == "cuda":
            torch.cuda.empty_cache()

    with open(PROCESSED / "09_gradcam_border_ratios.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["variant", "image_path", "true_class", "pred_class", "correct", "border_ratio"])
        w.writeheader()
        w.writerows(ratio_rows)
    (OUT / "border_ratio_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("SUMMARY", json.dumps(summary), flush=True)
    (OUT / "DONE.flag").write_text("done", encoding="utf-8")
    print("GRADCAM_DONE", flush=True)


if __name__ == "__main__":
    main()
