#!/usr/bin/env python3
"""Build the Claude Dock icon for dsh-claude-logo-switcher (macOS 27 new glass, v2.3.0).

Source: assets/claude-official-macos27.png — the user-supplied macOS 26
render of Claude's orange superellipse icon on a dark (#252525) backdrop.
The icon body is already 824x824 at (48,52)-(871,875), exactly the standard
macOS app-icon tile on a 1024px canvas with 100px margins.

Why this is a matte extraction rather than a redraw:
  * macOS 26 Liquid Glass lives in the source pixels: the white starburst,
    the vivid orange field, and the 12–15px peach/pink rim light all stay
    untouched. We never vectorize, recolor, blur, or fitted-mask the body.
  * The render is moved 1:1 to the icon grid at (100,100), so every fully
    covered interior pixel is bit-exact and the rim is never resampled.
  * Only the one-pixel antialias contour is matted. Dark-backdrop coverage
    is recovered from the red channel, which has strong contrast against
    #252525; partially covered pixels are un-premultiplied so no dark fringe
    follows the icon onto light surfaces. Near-black chroma ringing outside
    the contour is discarded, not mistaken for artwork.
  * A standard macOS soft drop shadow is added beneath the extracted body.
    The lower shadow at the bottom of the screenshot is background, not icon.

Outputs:
  assets/claude-macos27-preview.png  (1024x1024 RGBA, canonical preview)
  assets/claude.icns         (iconset 16...1024 via iconutil)
"""
from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageFilter

BASE = Path(__file__).resolve().parent.parent
ASSETS = BASE / "assets"
SOURCE = ASSETS / "claude-official-macos27.png"
SIZE = 1024
TILE = 824
LEFT = (SIZE - TILE) // 2
# 1:1 icon body inside the 922x942 source screenshot.
CROP = (70, 56, 894, 880)
# Dark neutral backdrop measured in the source render (RGB 37,37,37).
BACKDROP = 30.0
# Red-channel estimate for the liquid-glass rim at partial coverage.
RIM_RED = 250.0


def extract_body() -> tuple[Image.Image, Image.Image]:
    """Return (RGBA tile 824x824, 8-bit coverage mask)."""
    x0, y0, x1, y1 = CROP
    src = np.asarray(Image.open(SOURCE).convert("RGB"), dtype=np.float32)
    rgb = src[y0:y1, x0:x1].copy()
    height, width = rgb.shape[:2]
    r, g, b = rgb.transpose(2, 0, 1)

    # At the contour the rim is bright orange/pink (R well above 140); the
    # backdrop and its near-black WebP ringing are not. The white starburst
    # is enclosed by this body and therefore fully opaque.
    core = r > 140.0
    padded = np.pad(core, 1)
    dilated = np.zeros_like(core)
    eroded = np.ones_like(core)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dx or dy:
                shifted = padded[1 + dy:1 + dy + height, 1 + dx:1 + dx + width]
                dilated |= shifted
                eroded &= shifted

    boundary_inside = core & ~eroded
    ring_outside = dilated & ~core
    raw_coverage = (r - BACKDROP) / (RIM_RED - BACKDROP)
    # Only chromatic antialias pixels count as partial foreground; pure dark
    # ringing (G/B below the neutral backdrop) is lossy compression residue.
    antialias_outside = (
        ring_outside
        & (r > 50.0)
        & (g > 37.0)
        & (b > 37.0)
        & (raw_coverage > 0.06)
    )

    alpha = np.ones((height, width), dtype=np.float32)
    alpha[boundary_inside] = np.clip(raw_coverage[boundary_inside], 0.48, 1.0)
    alpha[antialias_outside] = np.clip(raw_coverage[antialias_outside], 0.0, 0.48)
    alpha[~core & ~antialias_outside] = 0.0

    # Straight-alpha RGBA. Interior pixels stay exactly as supplied. For the
    # few partially covered contour pixels, undo the dark-backdrop blend.
    foreground = rgb.copy()
    partial = (alpha > 0.0) & (alpha < 0.999)
    a = alpha[partial][:, None]
    foreground[partial] = np.clip(
        BACKDROP + (rgb[partial] - BACKDROP) / a, 0.0, 255.0
    )

    mask = Image.fromarray(np.uint8(np.round(alpha * 255.0)), "L")
    rgba = np.dstack(
        [np.uint8(np.round(foreground)), np.uint8(np.round(alpha * 255.0))]
    )
    return Image.fromarray(rgba, "RGBA"), mask


def build() -> tuple[Image.Image, Image.Image]:
    tile, mask = extract_body()
    layer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    layer.paste(tile, (LEFT, LEFT), tile.split()[3])

    # Standard macOS application-icon shadow, below the silhouette only.
    a_full = Image.new("L", (SIZE, SIZE), 0)
    a_full.paste(mask, (LEFT, LEFT))
    blur = a_full.filter(ImageFilter.GaussianBlur(16))
    shadow_alpha = ImageChops.offset(blur, 0, 10).point(lambda v: int(v * 80 / 255))
    shadow = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    shadow.putalpha(shadow_alpha)
    return Image.alpha_composite(shadow, layer), tile


def main() -> None:
    out, tile = build()
    out.save(ASSETS / "claude-macos27-preview.png")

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
            ["iconutil", "-c", "icns", str(iconset), "-o", str(ASSETS / "claude-macos27.icns")],
            check=True,
        )

    alpha = np.asarray(tile.getchannel("A"))
    print("wrote", ASSETS / "claude-macos27-preview.png", "and claude-macos27.icns")
    print("source tile:", tile.size, "placed 1:1 at", (LEFT, LEFT), "on", (SIZE, SIZE))
    print("body alpha bbox:", tile.getchannel("A").getbbox())
    print("canvas alpha bbox:", out.getchannel("A").getbbox())
    print("opaque body pixels:", int((alpha == 255).sum()),
          "partial antialias pixels:", int(((alpha > 0) & (alpha < 255)).sum()))


if __name__ == "__main__":
    main()
