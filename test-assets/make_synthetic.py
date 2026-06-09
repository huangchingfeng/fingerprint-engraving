"""產生合成指紋測試圖（驗證 pipeline 用，非真實指紋）。
產出兩張：一張清晰、一張過度模糊，用來驗證影像處理流程與模糊偵測門檻。
"""
import numpy as np
from PIL import Image, ImageFilter

H, W = 900, 700


def make_fingerprint():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float64)
    cx, cy = W * 0.5, H * 0.45
    dx, dy = xx - cx, yy - cy
    r = np.sqrt(dx ** 2 + dy ** 2)
    theta = np.arctan2(dy, dx)

    # 紋脊頻率約每 9px 一條，混入螺旋讓它像漩渦/箕型紋
    ridge_period = 9.0
    phase = r / ridge_period + 2.5 * np.sin(theta) + 0.6 * theta
    ridges = 0.5 + 0.5 * np.sin(2 * np.pi * phase)

    # 指紋落在橢圓區域，外圍淡出成背景
    oval = (dx / (W * 0.34)) ** 2 + (dy / (H * 0.34)) ** 2
    mask = np.clip(1.2 - oval, 0, 1)
    ridges = ridges * mask + (1 - mask) * 0.9

    # 不均勻光照（模擬手機拍照側光）
    grad = 0.78 + 0.22 * (xx / W) - 0.12 * (yy / H)
    img = ridges * grad
    img = 0.30 + 0.62 * img  # 壓進中高灰階，像真實照片

    rng = np.random.default_rng(42)
    img = np.clip(img + rng.normal(0, 0.025, img.shape), 0, 1)
    arr = (img * 255).astype(np.uint8)
    return Image.fromarray(arr, mode="L").convert("RGB")


base = make_fingerprint()
# 清晰版：輕微對焦柔化，仍可辨識紋路
base.filter(ImageFilter.GaussianBlur(0.8)).save("synthetic-fingerprint.png")
# 模糊版：重度模糊，應觸發「太模糊請重拍」
base.filter(ImageFilter.GaussianBlur(6.0)).save("synthetic-fingerprint-blurry.png")
print("written: synthetic-fingerprint.png, synthetic-fingerprint-blurry.png")
