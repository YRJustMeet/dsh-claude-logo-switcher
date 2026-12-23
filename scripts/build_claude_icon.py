#!/usr/bin/env python3
"""Build the Claude icon for dsh-claude-logo-switcher from the official installer screenshot.

The icon body is NOT redrawn. We crop the actual Claude icon from the official
macOS installer screenshot (assets/claude-official-installer.png), including the
very thin Liquid Glass edge highlight. Only the outer macOS icon-grid mask and
the standard Dock shadow are added. The previous 1.0 official-touch preview is
used as the source of the clean 812px rounded-square silhouette.

Outputs:
  assets/claude-preview.png  (1024 RGBA)
  assets/claude.icns          (via iconutil)
"""
from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

BASE = Path(__file__).resolve().parent.parent
ASSETS = BASE / "assets"
SIZE = 1024
TILE = 812
LEFT = (SIZE - TILE) // 2
# tight square around the icon in the 1176x690 installer screenshot, with the rim pixels kept
CROP = (221, 250, 451, 480)


def _tile_alpha() -> Image.Image:
    """Clean 812px rounded-square silhouette (anti-aliased) from the official touch preview."""
    ref = Image.open(ASSETS / "claude-official-touch-1024.png").convert("RGBA")
    alpha = np.asarray(ref.getchannel("A"))
    mask = Image.fromarray(((alpha > 200) * 255).astype(np.uint8))
    bbox = mask.getbbox()
    if bbox is None or bbox[2] - bbox[0] != TILE or bbox[3] - bbox[1] != TILE:
        raise SystemExit(f"unexpected reference silhouette bbox: {bbox}")
    return mask.crop(bbox)


def build() -> Image.Image:
    screenshot = Image.open(ASSETS / "claude-official-installer.png").convert("RGB")
    icon = screenshot.crop(CROP).resize((TILE, TILE), Image.Resampling.LANCZOS)
    icon.putalpha(_tile_alpha())

    # 1:1 shadow from the clean tile alpha, same standard as macOS icon grid outputs
    a_full = Image.new("L", (SIZE, SIZE), 0)
    a_full.paste(icon.getchannel("A"), (LEFT, LEFT))
    blur = a_full.filter(ImageFilter.GaussianBlur(16))
    shadow_alpha = ImageChops.offset(blur, 0, 10).point(lambda v: int(v * 80 / 255))
    shadow = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    shadow.putalpha(shadow_alpha)

    tile = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    tile.paste(icon, (LEFT, LEFT), icon)
    return Image.alpha_composite(shadow, tile)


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
