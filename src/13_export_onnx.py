"""Convert models/resnet18_{colour,segmented}_best.pth to ONNX (same weights) and check them.

Used by .github/workflows/export-onnx.yml on every push that changes a checkpoint.
Writes models/onnx/*.onnx and fails if PyTorch and ONNX disagree by more than 1e-4.
"""
import hashlib
import sys
from pathlib import Path

import numpy as np
import onnxruntime as ort
import torch
from torchvision import models

MODELS = Path(__file__).resolve().parents[1] / "models"
OUT = MODELS / "onnx"
OUT.mkdir(exist_ok=True)
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
ok = True
for v in ["colour", "segmented"]:
    src, dst = MODELS / f"resnet18_{v}_best.pth", OUT / f"resnet18_{v}_best.onnx"
    m = models.resnet18(weights=None)
    m.fc = torch.nn.Linear(m.fc.in_features, 10)
    m.load_state_dict(torch.load(src, map_location="cpu", weights_only=True))
    m.eval()
    torch.onnx.export(m, torch.randn(1, 3, 224, 224), str(dst), input_names=["x"],
                      output_names=["logits"], opset_version=17, dynamo=False)
    x = torch.randn(8, 3, 224, 224)
    with torch.no_grad():
        p_t = torch.softmax(m(x), 1).numpy()
    sess = ort.InferenceSession(str(dst), providers=["CPUExecutionProvider"])
    z = np.concatenate([sess.run(None, {"x": x[i:i + 1].numpy()})[0] for i in range(8)])
    p_o = np.exp(z - z.max(1, keepdims=True))
    p_o /= p_o.sum(1, keepdims=True)
    diff = float(np.abs(p_t - p_o).max())
    ok &= diff < 1e-4
    print(f"{v}: max prob diff {diff:.2e} | pth {sha(src)} | onnx {sha(dst)}")
sys.exit(0 if ok else 1)
