#!/usr/bin/env python3
"""Build the Claude logo used by dsh-claude-logo-switcher (macOS Liquid Glass edition).

Inputs (all in assets/):
  - claude-official-touch-1024.png : official Claude Apple touch layout (for the star mask)
  - claude-official-touch-180.png  : untouched official reference asset
Outputs:
  - claude-preview.png  (1024, alpha, macOS 812px icon grid + standard soft shadow)
  - claude.icns         (via iconutil, generated in a temp iconset)

The star geometry is the official claude.com star (inside the official touch artwork).
The 26/27 treatment is self-drawn: orange gradient, top-left glass sheen, light rim,
inner warm shadow, gleam, soft grain, floating white star with a restrained contact shadow.
"""
from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

BASE = Path(__file__).resolve().parent.parent
ASSETS = BASE / "assets"
S = 1024
SS = 2
TILE = (106, 106, 918, 918)          # 812px icon grid used by macOS 26/27 Dock icons
RADIUS = 185
WHITE = np.array([255.0, 255.0, 255.0], dtype=np.float32)


def _lerp(c0, c1, t):
    return np.asarray(c0, dtype=np.float32) * (1.0 - t[..., None]) + np.asarray(c1, dtype=np.float32) * t[..., None]


def _mask() -> np.ndarray:
    hi = Image.new("L", (S * SS, S * SS), 0)
    ImageDraw.Draw(hi).rounded_rectangle(
        tuple(v * SS for v in TILE), radius=RADIUS * SS, fill=255
    )
    return np.asarray(hi.resize((S, S), Image.Resampling.LANCZOS), dtype=np.float32) / 255.0


def _blur(mask: np.ndarray, radius: float) -> np.ndarray:
    img = Image.fromarray(np.uint8(np.clip(mask, 0.0, 1.0) * 255.0))
    return np.asarray(img.filter(ImageFilter.GaussianBlur(radius)), dtype=np.float32) / 255.0


def _erode(mask: np.ndarray, size: int) -> np.ndarray:
    img = Image.fromarray(np.uint8(np.clip(mask, 0.0, 1.0) * 255.0))
    return np.asarray(img.filter(ImageFilter.MinFilter(size)), dtype=np.float32) / 255.0


def build() -> Image.Image:
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    u = (xx - TILE[0]) / (TILE[2] - TILE[0])
    v = (yy - TILE[1]) / (TILE[3] - TILE[1])
    mask = _mask()

    # ---- orange brand body: warm diagonal gradient sampled from the official installer ----
    t = np.clip(0.58 * v + 0.42 * u, 0.0, 1.0)
    top = _lerp((246.0, 137.0, 101.0), (236.0, 103.0, 72.0), np.clip(t / 0.52, 0.0, 1.0))
    bottom = _lerp((236.0, 103.0, 72.0), (221.0, 78.0, 46.0), np.clip((t - 0.52) / 0.48, 0.0, 1.0))
    col = np.where((t < 0.52)[..., None], top, bottom)

    # top-left broad glass sheen: light turns the orange peachy/red toward the corner
    g1 = np.exp(-(((u - 0.23) / 0.42) ** 2 + ((v - 0.12) / 0.28) ** 2))
    col = col * (1.0 - 0.25 * g1[..., None]) + np.array([255.0, 205.0, 181.0], dtype=np.float32) * (0.25 * g1[..., None])

    # narrow diagonal streak (where the glass bends the light)
    band_c = v - (0.115 + 0.20 * u)
    band = np.exp(-((band_c / 0.032) ** 2)) * np.exp(-(((u - 0.36) / 0.34) ** 2))
    band2 = np.exp(-((band_c / 0.075) ** 2)) * np.exp(-(((u - 0.36) / 0.38) ** 2))
    col = col * (1.0 - 0.085 * band[..., None]) + np.array([255.0, 239.0, 226.0], dtype=np.float32) * (0.085 * band[..., None])
    col = col * (1.0 - 0.055 * band2[..., None]) + np.array([255.0, 222.0, 204.0], dtype=np.float32) * (0.055 * band2[..., None])

    # bottom/right inner warm shade: the tile feels thicker, less flat
    dv = np.clip((v - 0.45) / 0.55, 0.0, 1.0)
    col = col * (1.0 - 0.085 * dv[..., None])

    # fine candy-grain (very subtle; keeps gradients from looking synthetic at 1024)
    rng = np.random.default_rng(41)
    grain = rng.normal(0.0, 0.85, size=(S, S, 1)).astype(np.float32)
    col += grain

    # ---- glass rim: bright upper/left arc + muted dark lower arc ----
    ring = np.clip(mask - _erode(mask, 5), 0.0, 1.0)
    upper = np.clip(1.0 - v * 1.15, 0.0, 1.0) ** 1.35
    lower = np.clip((v - 0.44) / 0.56, 0.0, 1.0)
    col = col * (1.0 - 0.30 * (ring * upper)[..., None]) + WHITE * (0.30 * (ring * upper)[..., None])
    col = col * (1.0 - 0.20 * (ring * lower)[..., None])

    # second, softer light along the very top inner edge
    top_glow = np.exp(-((v - 0.012) / 0.025) ** 2) * np.exp(-(((u - 0.43) / 0.33) ** 2)) * mask
    col = col * (1.0 - 0.18 * top_glow[..., None]) + np.array([255.0, 232.0, 216.0], dtype=np.float32) * (0.18 * top_glow[..., None])

    # small specular bead near top-left (the "liquid" catch-light)
    bead = np.exp(-(((u - 0.11) / 0.055) ** 2 + ((v - 0.055) / 0.035) ** 2))
    col = col * (1.0 - 0.22 * bead[..., None]) + WHITE * (0.22 * bead[..., None])

    # ---- star from the official touch layout, pure white, floating over the glass ----
    prev = Image.open(ASSETS / "claude-official-touch-1024.png").convert("RGB")
    arr = np.asarray(prev, dtype=np.float32)
    star_alpha = np.clip((arr.min(axis=2) - 150.0) / 100.0, 0.0, 1.0) * mask

    # light halo (soft glass glow) behind the star
    halo = _blur(star_alpha, 10) * 0.18
    col = col * (1.0 - halo[..., None]) + np.array([255.0, 244.0, 232.0], dtype=np.float32) * halo[..., None]

    # contact shadow under the star, shifted down by 6px and blurred
    sh = _blur(star_alpha, 7.0)
    sh = np.roll(sh, 6, axis=0) * 0.32
    col = col * (1.0 - sh[..., None]) + np.array([86.0, 24.0, 10.0], dtype=np.float32) * sh[..., None]

    # star face: near-white with an extremely light cool-to-warm falloff (keeps it luminous)
    star = np.zeros((S, S, 3), dtype=np.float32)
    star[..., 0] = 255.0
    star[..., 1] = 254.0 - 4.0 * v
    star[..., 2] = 252.0 - 10.0 * v
    col = col * (1.0 - star_alpha[..., None]) + star * star_alpha[..., None]

    # a tiny top-left specular on the star itself
    edge_hi = np.clip(star_alpha - np.roll(star_alpha, 1, axis=0), 0.0, 1.0) * 0.10
    col = col * (1.0 - edge_hi[..., None]) + WHITE * edge_hi[..., None]

    rgba = np.dstack([np.clip(col, 0, 255), (mask * 255.0)]).astype(np.uint8)
    tile = Image.fromarray(rgba, "RGBA")

    # ---- standard macOS drop shadow (same 812 grid, alpha bbox ~69..956) ----
    sh_img = Image.new("RGBA", (S * SS, S * SS), (0, 0, 0, 0))
    ImageDraw.Draw(sh_img).rounded_rectangle(
        (TILE[0] * SS, (TILE[1] + 10) * SS, TILE[2] * SS, (TILE[3] + 10) * SS),
        radius=RADIUS * SS, fill=(0, 0, 0, 80),
    )
    sh_img = sh_img.filter(ImageFilter.GaussianBlur(16 * SS)).resize((S, S), Image.Resampling.LANCZOS)
    out = Image.alpha_composite(sh_img, tile)
    return out


def main() -> None:
    out = build()
    out.save(ASSETS / "claude-preview.png")

    with tempfile.TemporaryDirectory(prefix="claude-iconset-") as td:
        iconset = Path(td) / "Claude.iconset"
        iconset.mkdir()
        for sz, nm in [
            (16, "icon_16x16.png"), (32, "icon_16x16@2x.png"),
            (32, "icon_32x32.png"), (64, "icon_32x32@2x.png"),
            (128, "icon_128x128.png"), (256, "icon_128x128@2x.png"),
            (256, "icon_256x256.png"), (512, "icon_256x256@2x.png"),
            (512, "icon_512x512.png"), (1024, "icon_512x512@2x.png"),
        ]:
            out.resize((sz, sz), Image.Resampling.LANCZOS).save(iconset / nm)
        subprocess.run(
            ["iconutil", "-c", "icns", str(iconset), "-o", str(ASSETS / "claude.icns")],
            check=True,
        )
    print("wrote", ASSETS / "claude-preview.png", "and claude.icns")
    print("alpha bbox:", out.split()[3].getbbox())


if __name__ == "__main__":
    main()
