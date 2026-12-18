"""Fetch the two optional local vision models and verify pinned SHA-256 digests."""
import hashlib
import os
from pathlib import Path
import shutil
import tempfile
import urllib.request

ASSETS = Path(__file__).resolve().parents[1] / "assets"
MODELS = [
    ("clipseg/clipseg_rd64_quantized.onnx",
     "Xenova/clipseg-rd64-refined/resolve/main/onnx/model_quantized.onnx",
     "049010b152839f339d6115e668d560860d0031f7b750b24828c07167ba68812a"),
    ("depth_anything_v2/depth_anything_v2_small.onnx",
     "onnx-community/depth-anything-v2-small/resolve/main/onnx/model.onnx",
     "afb6a5c28f3b6bf1618c6e43f02073ef9dfdc70e937502d51603e57b0a1df10c"),
]


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as src:
        for chunk in iter(lambda: src.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def install(name, url, expected):
    target = ASSETS / name
    if target.exists():
        if digest(target) != expected:
            raise ValueError(f"Unexpected existing weights. Move {target} aside before retrying.")
        print("Verified", name)
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as work:
        tmp = Path(work) / "download"
        with urllib.request.urlopen("https://huggingface.co/" + url, timeout=120) as src:
            with tmp.open("wb") as dest:
                shutil.copyfileobj(src, dest)
        if digest(tmp) != expected:
            raise ValueError(f"SHA-256 mismatch for {name}")
        os.replace(tmp, target)
    print("Installed", name)


if __name__ == "__main__":
    for model in MODELS:
        install(*model)
