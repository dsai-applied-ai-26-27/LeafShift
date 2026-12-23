"""Convert models/resnet18_{colour,segmented}_best.pth to ONNX (same weights) and check them.

Used by .github/workflows/export-onnx.yml on every push that changes a checkpoint.
Each ONNX model has two outputs:
  logits  (1, 10)       - the unchanged classifier output
  cams    (1, 10, 7, 7) - Grad-CAM maps for every class at layer4[-1]
For ResNet18 (layer4 -> global average pool -> fc) the gradient of class c's logit
with respect to the layer4 activations is fc.weight[c] / 49 at every position, so
Grad-CAM = sum_k (fc.weight[c, k] / 49) * A_k exactly, without autograd. This is the
same map captum's LayerGradCam(model, model.layer4[-1]) gives in src/12_gradcam_eval.py.
Fails if PyTorch and ONNX disagree by more than 1e-4.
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


class WithCam(torch.nn.Module):
    def __init__(self, m):
        super().__init__()
        self.m = m

    def forward(self, x):
        m = self.m
        a = m.layer4(m.layer3(m.layer2(m.layer1(m.maxpool(m.relu(m.bn1(m.conv1(x))))))))
        logits = m.fc(torch.flatten(m.avgpool(a), 1))
        cams = torch.einsum("ck,bkhw->bchw", m.fc.weight, a) / (a.shape[2] * a.shape[3])
        return logits, cams


sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
ok = True
for v in ["colour", "segmented"]:
    src, dst = MODELS / f"resnet18_{v}_best.pth", OUT / f"resnet18_{v}_best.onnx"
    m = models.resnet18(weights=None)
    m.fc = torch.nn.Linear(m.fc.in_features, 10)
    m.load_state_dict(torch.load(src, map_location="cpu", weights_only=True))
    m.eval()
    w = WithCam(m).eval()
    torch.onnx.export(w, torch.randn(1, 3, 224, 224), str(dst), input_names=["x"],
                      output_names=["logits", "cams"], opset_version=17, dynamo=False)
    x = torch.randn(8, 3, 224, 224)
    with torch.no_grad():
        p_t = torch.softmax(m(x), 1).numpy()
        _, c_t = w(x)
    sess = ort.InferenceSession(str(dst), providers=["CPUExecutionProvider"])
    outs = [sess.run(None, {"x": x[i:i + 1].numpy()}) for i in range(8)]
    z = np.concatenate([o[0] for o in outs])
    c_o = np.concatenate([o[1] for o in outs])
    p_o = np.exp(z - z.max(1, keepdims=True))
    p_o /= p_o.sum(1, keepdims=True)
    dp = float(np.abs(p_t - p_o).max())
    dc = float(np.abs(c_t.numpy() - c_o).max() / (np.abs(c_t.numpy()).max() + 1e-12))
    ok &= dp < 1e-4 and dc < 1e-4
    print(f"{v}: max prob diff {dp:.2e} | max relative cam diff {dc:.2e} | pth {sha(src)} | onnx {sha(dst)}")
sys.exit(0 if ok else 1)
