#!/usr/bin/env python3
"""Build the Claude icon for dsh-claude-logo-switcher from the official installer screenshot.

The icon body is NOT redrawn: it is the actual Claude icon cropped from the official
macOS installer screenshot (assets/claude-official-installer.png), preserving the
native orange, white star, and its very fine Liquid Glass rim highlight.

The crop is the exact chromatic icon bounds in the screenshot (chroma > 20):
(222, 251) to (450, 478), i.e. 228 x 227 px. It is scaled into the clean 812px
macOS rounded-square silhouette from the 1.0 official-touch preview. We do NOT
derive the alpha from the screenshot pixels (that gave a fuzzy/chroma fringe),
and we do NOT use a mask larger than the screenshot icon (that gave a white
outline). The result keeps the fine rim bright but has no white outside border.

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
# exact icon bounds in the 1176x690 installer screenshot (chroma > 20 includes the tiny rim highlight)
CROP = (222, 251, 450, 478)


def _clean_tile_mask() -> Image.Image:
    """812px, antialias-clean rounded-square silhouette from the official 1.0 preview."""
    ref = Image.open(ASSETS / "claude-official-touch-1024.png").convert("RGBA")
    alpha = np.asarray(ref.getchannel("A"))
    mask = Image.fromarray(np.uint8((alpha > 200) * 255))
    bbox = mask.getbbox()
    if bbox is None or bbox[2] - bbox[0] != TILE or bbox[3] - bbox[1] != TILE:
        raise SystemExit(f"unexpected reference silhouette bbox: {bbox}")
    return mask.crop(bbox)


def build() -> Image.Image:
    screenshot = Image.open(ASSETS / "claude-official-installer.png").convert("RGB")
    body = screenshot.crop(CROP).resize((TILE, TILE), Image.Resampling.LANCZOS)
    mask = _clean_tile_mask()
    tile = body.convert("RGBA")
    tile.putalpha(mask)

    layer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    layer.paste(tile, (LEFT, LEFT), tile)

    # standard macOS drop shadow from the clean tile silhouette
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
