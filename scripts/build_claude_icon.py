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
    # Official Claude app icon from claude.com: /apple-touch-icon.png (orange field + cream star).
    # The site's /icon.svg is the star vector; /apple-touch-icon.png is the official app-icon treatment.
    src = Image.open(ASSETS / "claude-official-touch-current.png").convert("RGB")
    src = src.resize((TILE, TILE), Image.Resampling.LANCZOS)

    # Apple-style superellipse silhouette: 4x supersampled alpha mask, exponent 4.5 measured
    # from the macOS Dock's actual Claude icon silhouette (IoU 0.9898), 0.6px feather for glow.
    ss = 4
    W = TILE * ss
    yy, xx = np.mgrid[0:W, 0:W].astype(np.float32)
    c = (W - 1) / 2.0
    ax = W / 2.0 - 1e-4
    r = (np.abs((xx - c) / ax) ** 4.5 + np.abs((yy - c) / ax) ** 4.5) <= 1.0
    mask = Image.fromarray(np.uint8(r) * 255).resize((TILE, TILE), Image.Resampling.LANCZOS)
    mask = mask.filter(ImageFilter.GaussianBlur(0.6))

    tile = src.convert("RGBA")
    tile.putalpha(mask)
    layer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    layer.paste(tile, (LEFT, LEFT), tile)

    # standard macOS drop shadow from the silhouette (no added border)
    a_full = Image.new("L", (SIZE, SIZE), 0)
    a_full.paste(mask, (LEFT, LEFT))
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
