#!/usr/bin/env python3
"""Build the Claude icon for dsh-claude-logo-switcher from the official dark-background Dock screenshot.

v1.3.0 source: assets/claude-official-dark-dock.png (a 568x586 macOS Dock screenshot
with the real rendered Claude icon). On the dark backdrop the antialias is easy to
separate, so we take the icon body from that screenshot as-is (orange gradient,
white starburst, fine Liquid Glass rim) instead of re-drawing or fitting an arbitrary
rounded rectangle.

In the screenshot the orange bounds are (194,332)-(399,537), 206x206 px. The crop below
includes 1px of antialias margin on each side (208x208). The alpha is derived from the
brightest channel against the near-black dock background; interior pixels (including
the white star) stay fully opaque, leaving the real macOS squircle curve intact.
Only the standard macOS icon-grid shadow is added.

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
# 208x208 crop with 1px antialias margin; orange icon bbox is (194,332)-(399,537)
CROP = (193, 331, 401, 539)


def build() -> Image.Image:
    screenshot = Image.open(ASSETS / "claude-official-dark-dock.png").convert("RGB")
    sub = screenshot.crop(CROP)
    a = np.asarray(sub).astype(np.float32)

    # Dock background is near black (brightest channel ~20); orange/white is 230-255.
    # Use the brightest channel as a smooth alpha matte; the white star is therefore opaque.
    mx = a.max(axis=2)
    alpha = np.clip((mx - 26.0) / (170.0 - 26.0), 0.0, 1.0)

    # The screenshot has 1-2 px of pale glass rim. Trim 2 source pixels from the mask,
    # then crop to the resulting bounding box and scale BACK up to fill the standard
    # 812px tile: no smaller-looking logo, and the pale outer fringe is gone.
    mask = alpha > 0.5
    for _ in range(2):
        eroded = np.zeros_like(mask)
        eroded[1:-1, 1:-1] = (mask[1:-1, 1:-1] & mask[:-2, 1:-1] &
                               mask[2:, 1:-1] & mask[1:-1, :-2] & mask[1:-1, 2:])
        mask = eroded
    ys, xs = np.where(mask)
    box = (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)

    # Restore full 812px tile scale from the trimmed bbox (fixes the "logo is slightly smaller" issue).
    body = sub.crop(box).resize((TILE, TILE), Image.Resampling.LANCZOS)

    # Rebuild the alpha boundary analytically, not from the low-res screenshot mask.
    # Measured silhouette fit: superellipse exponent n=4.5 (IoU 0.9898 vs the dark screenshot);
    # supersampled 4x then downsampled so corners have no staircase jaggies.
    ss = 4
    W = TILE * ss
    yy, xx = np.mgrid[0:W, 0:W].astype(np.float32)
    c = (W - 1) / 2.0
    ax = W / 2.0 - 1e-4
    r = (np.abs((xx - c) / ax) ** 4.5 + np.abs((yy - c) / ax) ** 4.5) <= 1.0
    alpha_tile = Image.fromarray(np.uint8(r) * 255).resize((TILE, TILE), Image.Resampling.LANCZOS)
    alpha_tile = alpha_tile.filter(ImageFilter.GaussianBlur(0.6))

    tile = body.convert("RGBA")
    tile.putalpha(alpha_tile)
    layer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    layer.paste(tile, (LEFT, LEFT), tile)

    # standard macOS drop shadow from the feathered silhouette
    a_full = Image.new("L", (SIZE, SIZE), 0)
    a_full.paste(alpha_tile, (LEFT, LEFT))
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
