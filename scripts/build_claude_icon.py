#!/usr/bin/env python3
"""Build the Claude icon for dsh-claude-logo-switcher from the official installer screenshot.

The icon body is NOT redrawn. We crop the actual Claude icon from the official
macOS installer screenshot (assets/claude-official-installer.png) and keep its
native orange, white star, and very fine Liquid Glass rim highlight.

The screenshot background is cream. A hard silhouette would therefore leave a
cream/white fringe around the icon. Here the alpha is derived from the shot:
 - the solid interior (including the white star) is fully opaque,
 - only the outermost 1px rim gets a soft alpha transition from the screenshot
   chroma, so there is no white border outside the logo,
 - only the standard macOS icon grid + soft shadow are added.

Outputs:
  assets/claude-preview.png  (1024 RGBA)
  assets/claude.icns          (via iconutil)
"""
from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageFilter

BASE = Path(__file__).resolve().parent.parent
ASSETS = BASE / "assets"
SIZE = 1024
TILE = 812
LEFT = (SIZE - TILE) // 2
# Tight square around the icon in the 1176x690 installer screenshot (includes the fine rim).
CROP = (221, 250, 451, 480)


def _flood_outside(barrier: np.ndarray) -> np.ndarray:
    """Boolean outside-mask for a 2D barrier array; sets border-connected empty pixels."""
    h, w = barrier.shape
    outside = np.zeros((h, w), dtype=bool)
    stack = []

    def push(y: int, x: int) -> None:
        if not barrier[y, x] and not outside[y, x]:
            outside[y, x] = True
            stack.append((y, x))

    for x in range(w):
        push(0, x)
        push(h - 1, x)
    for y in range(h):
        push(y, 0)
        push(y, w - 1)
    while stack:
        y, x = stack.pop()
        if y > 0:
            push(y - 1, x)
        if y + 1 < h:
            push(y + 1, x)
        if x > 0:
            push(y, x - 1)
        if x + 1 < w:
            push(y, x + 1)
    return outside


def _screenshot_alpha(icon: Image.Image) -> Image.Image:
    """Soft alpha from the screenshot: solid interior, soft 1px rim, no cream halo."""
    a = np.asarray(icon).astype(np.float32)
    chroma = a.max(axis=2) - a.min(axis=2)

    # the screenshot's cream background has chroma <= 12; orange/white interior is above 20
    barrier = chroma > 20
    inside = ~_flood_outside(barrier)          # includes the white star, keeps holes filled
    core_img = Image.fromarray((inside * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(3))
    core = np.asarray(core_img) > 0             # interior is fully opaque

    # The thin glass highlight is the 1px rim outside the core; fade it via chroma
    # instead of making it a solid white border.
    soft = np.clip((chroma - 18.0) / 45.0, 0.0, 1.0)
    alpha = np.where(core, 1.0, soft) * inside
    return Image.fromarray(np.uint8(np.clip(alpha, 0.0, 1.0) * 255.0))


def build() -> Image.Image:
    screenshot = Image.open(ASSETS / "claude-official-installer.png").convert("RGB")
    src = screenshot.crop(CROP)                   # 230 x 230 px, includes the fine rim
    alpha = _screenshot_alpha(src)
    rgba = np.dstack([np.asarray(src), np.asarray(alpha)])
    tile = Image.fromarray(rgba).resize((TILE, TILE), Image.Resampling.LANCZOS)

    layer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    layer.paste(tile, (LEFT, LEFT), tile)

    # standard macOS drop shadow from the tile alpha
    a_full = Image.new("L", (SIZE, SIZE), 0)
    a_full.paste(tile.getchannel("A"), (LEFT, LEFT))
    blur = a_full.filter(ImageFilter.GaussianBlur(16))
    shadow_alpha = ImageChops.offset(blur, 0, 10).point(lambda v: int(v * 80 / 255))
    shadow = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    shadow.putalpha(shadow_alpha)
    return Image.alpha_composite(shadow, layer)


def main() -> None:
    out = build()
    out.save(ASSETS / "claude-preview.png")

    with tempfile.TemporaryDirectory(prefix="claude-iconset-") as td:
        iconset = Path(td) / "Claude.iconset"
        iconset.mkdir()
        for sz, name in [
            (16, "icon_16x16.png"), (32, "icon_16x16@2x.png"),
            (32, "icon_32x32.png"), (64, "icon_32x32@2x.png"),
            (128, "icon_128x128.png"), (256, "icon_128x128@2x.png"),
            (256, "icon_256x256.png"), (512, "icon_256x256@2x.png"),
            (512, "icon_512x512.png"), (1024, "icon_512x512@2x.png"),
        ]:
            out.resize((sz, sz), Image.Resampling.LANCZOS).save(iconset / name)
        subprocess.run(
            ["iconutil", "-c", "icns", str(iconset), "-o", str(ASSETS / "claude.icns")],
            check=True,
        )

    print("wrote", ASSETS / "claude-preview.png", "and claude.icns")
    print("alpha bbox:", out.split()[3].getbbox())


if __name__ == "__main__":
    main()
