#!/usr/bin/env python3
"""
Packs pre-rendered 3D PBR frames (from Blender or Godot 3D SubViewport) into
crisp 1994/1995 Pulstar/Darius-style indexed-palette 2D sprite sheets for
zero-3D-cost 60 FPS playback on Allwinner H700!
"""

import os
import numpy as np
from PIL import Image, ImageEnhance

BAKED_DIR = "/home/danimanx/.gemini/antigravity-cli/brain/5b749ba9-61fc-40af-9e21-db063f73ab3e/scratch/baked3d"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPRITE_DIR = os.path.join(ROOT, "assets", "sprites")


def stylize_1995_prerender(im: Image.Image, target_w: int, target_h: int, colors: int = 32, outline: bool = True) -> Image.Image:
    """Fits a 3D RGBA render into an exact arcade frame cell with 1995 Silicon Graphics dithered polish + 1px dark outline."""
    im = im.convert("RGBA")
    # Preserve consistent centering inside frame!
    inner_w = target_w - (2 if outline else 0)
    inner_h = target_h - (2 if outline else 0)
    resized = im.resize((inner_w, inner_h), Image.LANCZOS)

    r, g, b, a = resized.split()
    rgb = Image.merge("RGB", (r, g, b))
    rgb = ImageEnhance.Contrast(rgb).enhance(1.18)
    rgb = ImageEnhance.Color(rgb).enhance(1.15)
    rgb = ImageEnhance.Sharpness(rgb).enhance(1.30)
    q_rgb = rgb.quantize(colors=colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.FLOYDSTEINBERG).convert("RGB")
    r2, g2, b2 = q_rgb.split()
    out = Image.merge("RGBA", (r2, g2, b2, a))
    arr = np.array(out)
    arr[arr[:, :, 3] < 96, 3] = 0
    arr[arr[:, :, 3] >= 96, 3] = 255

    if outline:
        padded = np.pad(arr, ((1, 1), (1, 1), (0, 0)), mode="constant", constant_values=0)
        pa = padded[:, :, 3] > 0
        pad_a = np.pad(pa, 1, mode="constant", constant_values=False)
        neigh = pad_a[:-2, 1:-1] | pad_a[2:, 1:-1] | pad_a[1:-1, :-2] | pad_a[1:-1, 2:]
        padded[neigh & (~pa)] = (10, 8, 20, 255)
        arr = padded

    return Image.fromarray(arr, "RGBA")


def pack_strip(prefix: str, count: int, fw: int, fh: int, out_name: str, colors: int = 32):
    # Compute shared bounding box across all frames so animation doesn't jitter!
    frames = [Image.open(os.path.join(BAKED_DIR, f"{prefix}_f{i}.png")).convert("RGBA") for i in range(count)]
    boxes = [im.getbbox() for im in frames if im.getbbox()]
    x0 = min(b[0] for b in boxes)
    y0 = min(b[1] for b in boxes)
    x1 = max(b[2] for b in boxes)
    y1 = max(b[3] for b in boxes)
    bw, bh = x1 - x0, y1 - y0
    # Compute uniform aspect-preserving fit inside (fw, fh)
    scale = min((fw - 2) / float(bw), (fh - 2) / float(bh))
    dw = max(4, int(round(bw * scale)))
    dh = max(4, int(round(bh * scale)))

    sheet = Image.new("RGBA", (fw * count, fh), (0, 0, 0, 0))
    for i, im in enumerate(frames):
        cropped = im.crop((x0, y0, x1, y1))
        styled = stylize_1995_prerender(cropped, dw + 2, dh + 2, colors=colors, outline=True)
        ox = i * fw + (fw - styled.width) // 2
        oy = (fh - styled.height) // 2
        sheet.alpha_composite(styled, (ox, oy))
    sheet.save(os.path.join(SPRITE_DIR, out_name), "PNG", optimize=True)
    return sheet


def tint_orb_strip(base_strip: Image.Image, rgb_mult, out_name: str):
    arr = np.array(base_strip, dtype=np.float32)
    m = arr[:, :, 3] > 0
    for c in range(3):
        arr[m, c] = np.clip(arr[m, c] * rgb_mult[c], 0, 255)
    Image.fromarray(arr.astype(np.uint8), "RGBA").save(os.path.join(SPRITE_DIR, out_name), "PNG", optimize=True)


def main():
    hawk_strip = pack_strip("silver_hawk", 5, 42, 26, "player_ship_3d_sheet.png", colors=28)
    gyro_strip = pack_strip("gyro_mine", 8, 28, 28, "enemy_jelly_3d_sheet.png", colors=24)

    # ALL 6 Pre-Rendered 3D Animated Boss Sprite Sheets (4 frames each, 140x86 cells!)
    b_coel = pack_strip("boss_coelacanth", 4, 140, 86, "boss_coelacanth_3d.png", colors=44)
    b_levi = pack_strip("boss_leviathan", 4, 146, 82, "boss_leviathan_3d.png", colors=44)
    b_krak = pack_strip("boss_kraken", 4, 136, 88, "boss_kraken_3d.png", colors=44)
    b_lobs = pack_strip("boss_lobster", 4, 144, 86, "boss_lobster_3d.png", colors=44)
    b_anem = pack_strip("boss_anemone", 4, 132, 88, "boss_anemone_3d.png", colors=44)
    b_mant = pack_strip("boss_manta", 4, 142, 92, "boss_manta_3d.png", colors=44)

    orb_base = pack_strip("orb", 8, 14, 14, "orb_base_3d_sheet.png", colors=20)
    tint_orb_strip(orb_base, (1.28, 0.34, 0.24), "orb_red_3d.png")
    tint_orb_strip(orb_base, (0.30, 1.24, 0.42), "orb_green_3d.png")
    tint_orb_strip(orb_base, (0.28, 0.88, 1.30), "orb_blue_3d.png")
    tint_orb_strip(orb_base, (1.28, 1.06, 0.24), "orb_gold_3d.png")
    os.remove(os.path.join(SPRITE_DIR, "orb_base_3d_sheet.png"))

    # Full 6-Boss 3D Pre-Render Inspection Contact Sheet!
    prev = Image.new("RGBA", (610, 560), (14, 10, 26, 255))
    for idx, st in enumerate([b_coel, b_levi, b_krak, b_lobs, b_anem, b_mant]):
        prev.alpha_composite(st, (10, 8 + idx * 91))
    prev.save("/home/danimanx/.gemini/antigravity-cli/brain/5b749ba9-61fc-40af-9e21-db063f73ab3e/scratch/bosses_3d_all6.png")
    print("Packed ALL 6 animated 3D boss sprite sheets!")


if __name__ == "__main__":
    main()
