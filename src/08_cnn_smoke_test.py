import csv
import time
from pathlib import Path

import torch
from PIL import Image
from torchvision import transforms
from torchvision.models import ResNet18_Weights, resnet18

ROOT = Path(__file__).resolve().parents[1]
MEAN = [0.485, 0.456, 0.406]
STD = [0.229, 0.224, 0.225]


def run_steps(model, device, batch):
    opt = torch.optim.AdamW(model.parameters(), lr=1e-3)
    x = torch.randn(batch, 3, 224, 224, device=device)
    y = torch.randint(0, 10, (batch,), device=device)
    loss_fn = torch.nn.CrossEntropyLoss()
    t0 = time.time()
    for _ in range(20):
        opt.zero_grad()
        loss = loss_fn(model(x), y)
        loss.backward()
        opt.step()
    return time.time() - t0


def main() -> None:
    print("torch", torch.__version__, "cuda", torch.cuda.is_available())
    if torch.cuda.is_available():
        print("gpu", torch.cuda.get_device_name(0))
    device = "cuda" if torch.cuda.is_available() else "cpu"
    weights = ResNet18_Weights.IMAGENET1K_V1
    print("weights cache dir:", Path(torch.hub.get_dir()) / "checkpoints")
    model = resnet18(weights=weights)
    model.fc = torch.nn.Linear(model.fc.in_features, 10)
    model = model.to(device)
    batch = 32
    try:
        secs = run_steps(model, device, batch)
    except RuntimeError as exc:
        print("batch 32 failed:", type(exc).__name__)
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        batch = 16
        secs = run_steps(model, device, batch)
    print("chosen batch:", batch, "| 20 steps secs:", round(secs, 1), "| secs/step:", round(secs / 20, 3))
    if torch.cuda.is_available():
        print("peak vram mb:", round(torch.cuda.max_memory_allocated() / 1e6, 1))

    x = torch.randn(1, 3, 224, 224, device=device)
    try:
        from pytorch_grad_cam import GradCAM
        from pytorch_grad_cam.utils.model_targets import ClassifierOutputTarget

        cam = GradCAM(model=model, target_layers=[model.layer4[-1]], use_cuda=(device == "cuda"))
        gray = cam(input_tensor=x, targets=[ClassifierOutputTarget(0)])
        print("gradcam runtime ok", tuple(gray.shape), "decision: grad-cam")
    except Exception as exc:
        print("grad-cam failed:", type(exc).__name__, exc)
        try:
            from captum.attr import LayerGradCam

            attr = LayerGradCam(model, model.layer4[-1]).attribute(x, target=0)
            print("captum runtime ok", tuple(attr.shape), "decision: captum")
        except Exception as exc2:
            print("captum also unavailable:", type(exc2).__name__, exc2)
            print("decision: install-captum-required")

    rows = list(csv.DictReader(open(ROOT / "data/processed/06_plantvillage_frozen_split.csv", encoding="utf-8-sig")))
    train_rows = [r for r in rows if r["split"] == "train"][:200]
    pv_root = ROOT / "data" / "PlantVillage-Dataset" / "raw" / "color"
    tf = transforms.Compose(
        [
            transforms.Resize(256),
            transforms.RandomCrop(224),
            transforms.RandomHorizontalFlip(0.5),
            transforms.RandomVerticalFlip(0.5),
            transforms.RandomRotation(30),
            transforms.ColorJitter(brightness=0.2, contrast=0.2, saturation=0.2, hue=0.02),
            transforms.ToTensor(),
            transforms.Normalize(MEAN, STD),
        ]
    )
    t0 = time.time()
    for r in train_rows:
        img = Image.open(pv_root / r["image_path"]).convert("RGB")
        _ = tf(img)
    load_secs = time.time() - t0
    per_batch = load_secs / 200 * batch
    batches_epoch = -(-13734 // batch)
    print("real-data: 200 imgs secs:", round(load_secs, 2), "| projected epoch load mins:", round(per_batch * batches_epoch / 60, 2), "at batch", batch)


if __name__ == "__main__":
    main()
