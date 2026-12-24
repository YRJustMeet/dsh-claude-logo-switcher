#!/usr/bin/env python3
"""Offline assertions for the three version-matched Claude icon resources."""
from pathlib import Path
import struct

import numpy as np
from PIL import Image

ASSETS = Path(__file__).resolve().parent.parent / "assets"


def check_icns(path: Path) -> None:
    raw = path.read_bytes()
    assert raw[:4] == b"icns" and len(raw) > 100_000, path
    declared = struct.unpack(">I", raw[4:8])[0]
    assert declared == len(raw), (path, declared, len(raw))
    # iconutil may alias identical 1x/@2x PNG payloads, so validate the chunk
    # table itself. ic04..ic14 cover 16, 32, 128, 256, 512 and 1024px entries.
    offset, types = 8, set()
    while offset + 8 <= len(raw):
        kind, length = raw[offset:offset + 4], struct.unpack(">I", raw[offset + 4:offset + 8])[0]
        assert length >= 8 and offset + length <= len(raw), (path, kind, length)
        types.add(kind.decode("latin1"))
        offset += length
    assert offset == len(raw), path
    assert {"ic04", "ic05", "ic07", "ic08", "ic09", "ic10", "ic11", "ic12", "ic13", "ic14"} <= types, (path, types)


def main() -> None:
    for name in ("claude.icns", "claude-legacy.icns", "claude-macos27.icns", "dsh.icns"):
        check_icns(ASSETS / name)

    glass = Image.open(ASSETS / "claude-preview.png").convert("RGBA")
    legacy = Image.open(ASSETS / "claude-legacy-preview.png").convert("RGBA")
    macos27 = Image.open(ASSETS / "claude-macos27-preview.png").convert("RGBA")
    for icon in (glass, legacy, macos27):
        assert icon.size == (1024, 1024)
        assert min(icon.getpixel((512, 512))[:3]) >= 248  # cream-to-white starburst centre from the source pixels
        assert icon.getpixel((10, 10))[3] == 0  # transparent outside with soft shadow below
        assert icon.getpixel((150, 200))[3] == 255  # opaque orange tile
        assert icon.getchannel("A").getextrema() == (0, 255)
    # Distinct silhouettes: Liquid Glass fills the 824 grid; the classic tile is rounder.
    glass_bbox, legacy_bbox = glass.getchannel("A").getbbox(), legacy.getchannel("A").getbbox()
    assert glass_bbox == (66, 76, 958, 968), glass_bbox
    assert legacy_bbox == (67, 77, 957, 967), legacy_bbox
    assert macos27.getchannel("A").getbbox() == glass_bbox, macos27.getchannel("A").getbbox()
    assert glass.tobytes() != macos27.tobytes()  # macOS 27 is distinct artwork from macOS 26
    # Liquid Glass has its bright peach rim; the classic icon is soft/matte instead.
    assert max(glass.getpixel((512, 108))[:3]) >= 245  # bright peach glass rim
    assert max(legacy.getpixel((512, 108))[:3]) < 240  # matte classic rim stays subdued
    # The classic large screenshot's grain/texture survives downsampling.
    patch = np.asarray(legacy.crop((170, 180, 230, 240)).convert("RGB"), dtype=np.float32)
    assert float(patch.std(axis=(0, 1)).mean()) > 0.25, patch.std(axis=(0, 1))
    print("icons verified:", glass_bbox, legacy_bbox, "macOS27", macos27.getchannel("A").getbbox(), "legacy patch σ", round(float(patch.std(axis=(0, 1)).mean()), 3))


if __name__ == "__main__":
    main()
