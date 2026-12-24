#!/usr/bin/env python3
"""Build the classic matte Claude icon for macOS 15 and earlier (v2.2.0).

Source: assets/claude-official-legacy.png — the user-supplied enlarged render
of the classic orange/cream Claude icon on a dark backdrop (1372x1382 WebP
decoded losslessly to PNG).  The opaque artwork is 1278x1278 at (47,61); it is
resampled as RGBA with Lanczos to the standard 824px macOS tile and placed at
(100,100) on a 1024px canvas.

Why a contour matte:
  * The salmon field, warm cream starburst, subtle shading and every grain
    speckle stay in the supplied pixels — nothing is repainted or vectorized.
  * Only the silhouette contour is keyed from the dark screenshot backdrop.
    Coverage comes from the red channel between local backdrop/interior
    extrema (11px window, robust to the blurred backdrop and blue wallpaper).
    Partial pixels borrow the adjacent interior colour, so no dark fringe is
    carried onto light wallpapers before downsampling.
  * A standard soft macOS shadow (Gaussian 16, down 10, strength 80/255) is
    added beneath the opaque silhouette.  Interior pixels are never filtered
    by the shadow.

Outputs:
  assets/claude-legacy-preview.png  (1024x1024 RGBA, canonical preview)
  assets/claude-legacy.icns         (iconset 16...1024 via iconutil)
"""
from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from PIL import Image, ImageChops, ImageFilter

BASE = Path(__file__).resolve().parent.parent
ASSETS = BASE / "assets"
SOURCE = ASSETS / "claude-official-legacy.png"
SIZE = 1024
TILE = 824
LEFT = (SIZE - TILE) // 2


def extract_matte() -> tuple[Image.Image, int, int]:
    """Return (cropped RGBA artwork, opaque pixel count, partial pixel count)."""
    src = np.asarray(Image.open(SOURCE).convert("RGB"), dtype=np.float32)
    r, g, b = src.transpose(2, 0, 1)

    def rgb_image(channel: np.ndarray) -> Image.Image:
        return Image.fromarray(np.uint8(np.clip(channel, 0, 255)), "L")

    # The orange tile is bright in red; the blurred dark/blue desktop is not.
    # The cream starburst is enclosed by the tile and therefore also interior.
    core = r > 100.0
    padded = np.pad(core, 2)
    windows = sliding_window_view(padded, (5, 5))
    eroded = windows.all(axis=(2, 3))
    dilated = windows.any(axis=(2, 3))

    # Local extrema follow the backdrop gradient and orange shading around the
    # rim.  The 5px windows above define a narrow contour band; the 11px
    # filters estimate the foreground/background red endpoints on that band.
    red_image = rgb_image(r)
    background_r = np.asarray(red_image.filter(ImageFilter.MinFilter(11)), dtype=np.float32)
    foreground_r = np.asarray(red_image.filter(ImageFilter.MaxFilter(11)), dtype=np.float32)

    alpha = np.zeros(core.shape, dtype=np.float32)
    alpha[eroded] = 1.0
    contour = dilated & ~eroded
    coverage = (r - background_r) / np.maximum(foreground_r - background_r, 1.0)
    alpha[contour] = np.clip(coverage[contour], 0.0, 1.0)

    # Drop compression noise outside the real warm silhouette.
    alpha[(~core) & (alpha < 0.055)] = 0.0
    alpha[(~core) & ((r - b) <= 10.0)] = 0.0

    # Opaque interior pixels are copied verbatim.  Partially covered contour
    # pixels take the brightest nearby interior colour instead of retaining a
    # dark, background-premultiplied fringe.
    foreground = src.copy()
    partial = (alpha > 0.0) & (alpha < 0.999)
    extrema = [
        np.asarray(rgb_image(channel).filter(ImageFilter.MaxFilter(11)), dtype=np.float32)
        for channel in (r, g, b)
    ]
    for index in range(3):
        foreground[:, :, index][partial] = extrema[index][partial]

    alpha8 = np.uint8(np.round(alpha * 255.0))
    rgba = np.dstack([np.uint8(np.round(np.clip(foreground, 0, 255))), alpha8])
    tile = Image.fromarray(rgba, "RGBA")
    bbox = tile.getchannel("A").getbbox()
    if bbox is None:
        raise RuntimeError("legacy icon source has no opaque artwork")
    x0, y0, x1, y1 = bbox
    if (x1 - x0) != (y1 - y0):
        raise RuntimeError(f"legacy icon artwork is not square: {bbox}")
    return tile.crop(bbox), int((alpha8 == 255).sum()), int(((alpha8 > 0) & (alpha8 < 255)).sum())


def build() -> tuple[Image.Image, Image.Image, int, int]:
    artwork, opaque, partial = extract_matte()
    small = artwork.resize((TILE, TILE), Image.Resampling.LANCZOS)
    layer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    layer.paste(small, (LEFT, LEFT), small.split()[3])

    # Standard macOS application-icon shadow, beneath the silhouette only.
    a_full = Image.new("L", (SIZE, SIZE), 0)
    a_full.paste(small.getchannel("A"), (LEFT, LEFT))
    blur = a_full.filter(ImageFilter.GaussianBlur(16))
    shadow_alpha = ImageChops.offset(blur, 0, 10).point(lambda v: int(v * 80 / 255))
    shadow = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    shadow.putalpha(shadow_alpha)
    return Image.alpha_composite(shadow, layer), small, opaque, partial


def main() -> None:
    out, small, opaque, partial = build()
    out.save(ASSETS / "claude-legacy-preview.png", optimize=True)

    with tempfile.TemporaryDirectory(prefix="claude-legacy-iconset-") as td:
        iconset = Path(td) / "ClaudeLegacy.iconset"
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
            ["iconutil", "-c", "icns", str(iconset), "-o", str(ASSETS / "claude-legacy.icns")],
            check=True,
        )

    print("wrote", ASSETS / "claude-legacy-preview.png", "and claude-legacy.icns")
    print("source artwork matte:", opaque + partial, "px; scaled to", small.size, "at", (LEFT, LEFT))
    print("opaque artwork pixels:", opaque, "partial contour pixels:", partial)
    print("tile alpha bbox:", small.getchannel("A").getbbox(), "canvas alpha bbox:", out.getchannel("A").getbbox())


if __name__ == "__main__":
    main()
