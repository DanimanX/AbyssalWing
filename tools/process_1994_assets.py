#!/usr/bin/env python3
"""
1994 Taito F3 / Darius Gaiden Pixel-Art Asset Processor for Abyssal Wing.
Converts the newly generated 1994 arcade assets into native 320x240-scale
indexed-palette pixel-art PNGs with Bayer dithering, zero chroma-key halo,
chunky 5-frame pixel explosions, and an authentic 8x8 arcade bitmap font atlas.
"""

import glob
import os
from collections import deque
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance

ART_DIR = "/home/danimanx/.gemini/antigravity-cli/brain/5b749ba9-61fc-40af-9e21-db063f73ab3e"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPRITE_DIR = os.path.join(ROOT, "assets", "sprites")
os.makedirs(SPRITE_DIR, exist_ok=True)


def find_raw(prefix: str) -> str:
    matches = sorted(glob.glob(os.path.join(ART_DIR, f"{prefix}*.jpg")))
    if not matches:
        raise FileNotFoundError(f"Missing {prefix}*.jpg in {ART_DIR}")
    return matches[-1]


def chroma_key_green(img: Image.Image) -> Image.Image:
    rgba = np.array(img.convert("RGBA"), dtype=np.int16)
    h, w, _ = rgba.shape
    r, g, b = rgba[:, :, 0], rgba[:, :, 1], rgba[:, :, 2]

    is_green = (g > 110) & ((g - np.maximum(r, b)) > 34)
    visited = np.zeros((h, w), dtype=bool)
    q = deque()
    for x in range(w):
        if is_green[0, x]:
            visited[0, x] = True
            q.append((0, x))
        if is_green[h - 1, x]:
            visited[h - 1, x] = True
            q.append((h - 1, x))
    for y in range(h):
        if is_green[y, 0] and not visited[y, 0]:
            visited[y, 0] = True
            q.append((y, 0))
        if is_green[y, w - 1] and not visited[y, w - 1]:
            visited[y, w - 1] = True
            q.append((y, w - 1))

    while q:
        cy, cx = q.popleft()
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx] and is_green[ny, nx]:
                visited[ny, nx] = True
                q.append((ny, nx))

    vivid_green = (g > 175) & (r < 95) & (b < 95) & ((g - np.maximum(r, b)) > 105)
    bg_mask = visited | vivid_green

    pad = np.pad(bg_mask, 1, mode="constant", constant_values=True)
    near_bg = pad[:-2, 1:-1] | pad[2:, 1:-1] | pad[1:-1, :-2] | pad[1:-1, 2:]
    bg_mask = bg_mask | (near_bg & (~bg_mask) & ((g - np.maximum(r, b)) > 10))

    out = rgba.copy()
    out[bg_mask, 3] = 0
    # Despill border pixels
    pad2 = np.pad(bg_mask, 1, mode="constant", constant_values=True)
    edge = (pad2[:-2, 1:-1] | pad2[2:, 1:-1] | pad2[1:-1, :-2] | pad2[1:-1, 2:]) & (~bg_mask)
    max_rb = np.maximum(out[:, :, 0], out[:, :, 2])
    spill = edge & (out[:, :, 1] > max_rb)
    out[spill, 1] = max_rb[spill]

    res = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA")
    bbox = res.getbbox()
    return res.crop(bbox) if bbox else res


def to_1994_sprite(img: Image.Image, max_w: int, max_h: int, colors: int = 24, outline: bool = True) -> Image.Image:
    """
    Downscales into authentic chunky 1994 arcade pixel art:
    - Crisp downscale to 320x240 native sprite dimensions
    - Indexed 16-32 color arcade palette quantization (crisp clusters, no muddy gradients)
    - Clean 1px dark arcade ink outline
    """
    w, h = img.size
    scale = min(max_w / float(w), max_h / float(h))
    nw = max(8, int(round(w * scale)))
    nh = max(8, int(round(h * scale)))
    resized = img.resize((nw, nh), Image.LANCZOS)

    # Boost saturation & contrast slightly for authentic 1994 arcade CRT punch
    r, g, b, a = resized.split()
    rgb = Image.merge("RGB", (r, g, b))
    rgb = ImageEnhance.Contrast(rgb).enhance(1.16)
    rgb = ImageEnhance.Color(rgb).enhance(1.14)
    rgb = ImageEnhance.Sharpness(rgb).enhance(1.35)

    # Quantize RGB to authentic 1994 indexed sprite palette (no Floyd diffusion fuzz)
    q_rgb = rgb.quantize(colors=colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert("RGB")
    r2, g2, b2 = q_rgb.split()
    out = Image.merge("RGBA", (r2, g2, b2, a))
    arr = np.array(out)

    # Hard arcade alpha mask
    arr[arr[:, :, 3] < 120, 3] = 0
    arr[arr[:, :, 3] >= 120, 3] = 255
    # Final green despill
    rc, gc, bc, ac = arr[:, :, 0].astype(int), arr[:, :, 1].astype(int), arr[:, :, 2].astype(int), arr[:, :, 3]
    greenish = (ac > 0) & ((gc - np.maximum(rc, bc)) > 24)
    arr[greenish, 1] = np.maximum(rc, bc)[greenish]

    # Add 1px crisp arcade ink outline for maximum readability over cycling backgrounds
    if outline:
        alpha = arr[:, :, 3] > 0
        padded_arr = np.pad(arr, ((1, 1), (1, 1), (0, 0)), mode="constant", constant_values=0)
        pa = padded_arr[:, :, 3] > 0
        pad_a = np.pad(pa, 1, mode="constant", constant_values=False)
        neigh = pad_a[:-2, 1:-1] | pad_a[2:, 1:-1] | pad_a[1:-1, :-2] | pad_a[1:-1, 2:]
        border = neigh & (~pa)
        padded_arr[border] = (12, 10, 22, 255)
        arr = padded_arr

    return Image.fromarray(arr, "RGBA")


def save_png(img: Image.Image, name: str):
    img.save(os.path.join(SPRITE_DIR, name), "PNG", optimize=True)


def make_seamless_horizontal(img: Image.Image, blend_px: int = 48) -> Image.Image:
    arr = np.array(img.convert("RGB"), dtype=np.float32)
    h, w, _ = arr.shape
    w_new = w - blend_px
    res = arr[:, :w_new].copy()
    for i in range(blend_px):
        t = i / float(blend_px)
        s = t * t * (3.0 - 2.0 * t)
        res[:, i] = arr[:, i] * s + arr[:, w_new + i] * (1.0 - s)
    return Image.fromarray(np.clip(res, 0, 255).astype(np.uint8), "RGB")


def bayer4_dither_palette(img: Image.Image, levels: int = 10) -> Image.Image:
    """Applies authentic 1994 16-bit Bayer 4x4 ordered dithering to neutral luminance-balanced art."""
    arr = np.array(img.convert("RGB"), dtype=np.float32)
    lum = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    p3, p98 = np.percentile(lum, [3, 98])
    norm = np.clip((lum - p3) / max(1.0, p98 - p3), 0.0, 1.0)
    lifted = np.power(norm, 0.80) * 255.0

    # Keep 85% neutral luminance + 15% original hue variation so Darius palette-cycling pops!
    mix = np.zeros_like(arr)
    for c in range(3):
        mix[:, :, c] = lifted * 0.85 + arr[:, :, c] * 0.15

    bayer = (
        np.array([
            [0, 8, 2, 10],
            [12, 4, 14, 6],
            [3, 11, 1, 9],
            [15, 7, 13, 5],
        ], dtype=np.float32) / 16.0 - 0.5
    )
    h, w, _ = mix.shape
    tile = np.tile(bayer, (h // 4 + 1, w // 4 + 1))[:h, :w, None]
    step = 255.0 / float(levels - 1)
    dithered = np.clip(np.round((mix + tile * step * 0.72) / step) * step, 0, 255).astype(np.uint8)
    return Image.fromarray(dithered, "RGB")


def make_chunky_1994_orbs_and_fx():
    # 1. Compact 10x10 1994 Darius Powerup Orbs (fit 320x240 crisply!)
    orbs = [
        ("orb_red.png", (255, 80, 56), (172, 18, 28), (255, 224, 150)),
        ("orb_green.png", (72, 248, 110), (16, 136, 48), (210, 255, 195)),
        ("orb_blue.png", (72, 212, 255), (20, 88, 192), (210, 250, 255)),
        ("orb_gold.png", (255, 232, 72), (196, 116, 14), (255, 255, 220)),
    ]
    for fname, mid, dark, hi in orbs:
        im = Image.new("RGBA", (12, 12), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.ellipse([1, 1, 10, 10], fill=dark + (255,), outline=(12, 10, 22, 255))
        d.ellipse([2, 2, 9, 9], fill=mid + (255,))
        d.rectangle([3, 3, 5, 5], fill=hi + (255,))
        d.point((4, 4), fill=(255, 255, 255, 255))
        save_png(im, fname)

    # 2. Compact 10x5 1994 white/red missile
    m = Image.new("RGBA", (11, 5), (0, 0, 0, 0))
    dm = ImageDraw.Draw(m)
    dm.rectangle([1, 1, 8, 3], fill=(232, 240, 252, 255))
    dm.rectangle([7, 1, 10, 3], fill=(235, 44, 38, 255))
    dm.point((1, 0), fill=(235, 44, 38, 255))
    dm.point((1, 4), fill=(235, 44, 38, 255))
    dm.point((0, 2), fill=(255, 220, 72, 255))
    save_png(m, "missile.png")

    # 3. Compact 14x9 1994 boss swivel turret
    t = Image.new("RGBA", (14, 9), (0, 0, 0, 0))
    dt = ImageDraw.Draw(t)
    dt.rectangle([0, 3, 6, 5], fill=(195, 212, 232, 255))
    dt.rectangle([0, 4, 2, 4], fill=(255, 190, 50, 255))
    dt.ellipse([5, 1, 13, 8], fill=(120, 136, 162, 255), outline=(12, 10, 22, 255))
    dt.rectangle([7, 3, 10, 5], fill=(255, 80, 45, 255))
    save_png(t, "boss_turret.png")

    # 4. Authentic 5-frame chunky 1994 pixel-art explosion sheet (5 x 24x24 = 120x24)!
    exp = Image.new("RGBA", (120, 24), (0, 0, 0, 0))
    de = ImageDraw.Draw(exp)
    rng = np.random.default_rng(1994)
    pals = [
        [(255, 255, 220), (255, 224, 72), (255, 118, 24)],
        [(255, 250, 200), (255, 180, 38), (224, 58, 22)],
        [(255, 210, 82), (236, 86, 24), (140, 28, 36)],
        [(210, 96, 36), (132, 36, 44), (66, 24, 38)],
        [(112, 48, 52), (62, 32, 46), (34, 22, 36)],
    ]
    for f in range(5):
        ox = f * 24 + 12
        oy = 12
        base_r = [4, 8, 10, 10, 8][f]
        # Draw clustered chunky retro explosion puffs
        blobs = 5 + f * 2
        for b in range(blobs):
            ang = (b / float(blobs)) * 6.283 + f * 0.7
            dist = (f * 1.6) + rng.uniform(0.0, 2.5)
            bx = int(ox + np.cos(ang) * dist)
            by = int(oy + np.sin(ang) * dist)
            br = max(2, int(base_r * rng.uniform(0.45, 0.78)))
            de.ellipse([bx - br, by - br, bx + br, by + br], fill=pals[f][2] + (255,))
        if f < 4:
            de.ellipse([ox - base_r + 2, oy - base_r + 2, ox + base_r - 2, oy + base_r - 2], fill=pals[f][1] + (255,))
        if f < 3:
            ir = max(2, base_r - 4)
            de.ellipse([ox - ir, oy - ir, ox + ir, oy + ir], fill=pals[f][0] + (255,))
        if f >= 3:
            # Hollow smoke center in final frames (classic Metal Slug / Darius Gaiden look!)
            hr = f
            de.ellipse([ox - hr, oy - hr, ox + hr, oy + hr], fill=(0, 0, 0, 0))
    save_png(exp, "fx_explosion.png")


def build_arcade_font_8x8():
    """
    Generates an authentic 1994 8x8 Japanese arcade bitmap font atlas (ASCII 32..95)
    with crisp 1px dark outline and subtle vertical arcade gradient so HUD text looks
    100% like a real 1994 Taito F3 / Neo Geo board (zero smooth modern TTF!).
    """
    # Clean 7x7 uppercase/digits/symbols bitmap table (rendered into 8x8 cells with 1px shadow)
    glyphs = {
        " ": ["0000000", "0000000", "0000000", "0000000", "0000000", "0000000", "0000000"],
        "!": ["0011000", "0011000", "0011000", "0011000", "0000000", "0011000", "0011000"],
        "-": ["0000000", "0000000", "0000000", "0111110", "0000000", "0000000", "0000000"],
        ".": ["0000000", "0000000", "0000000", "0000000", "0000000", "0110000", "0110000"],
        "/": ["0000011", "0000110", "0001100", "0011000", "0110000", "1100000", "1000000"],
        ":": ["0000000", "0011000", "0011000", "0000000", "0011000", "0011000", "0000000"],
        "?": ["0111110", "1100011", "0000110", "0011100", "0011000", "0000000", "0011000"],
        "+": ["0000000", "0011000", "0011000", "1111110", "0011000", "0011000", "0000000"],
        ">": ["1100000", "0110000", "0011000", "0001100", "0011000", "0110000", "1100000"],
        "<": ["0001100", "0011000", "0110000", "1100000", "0110000", "0011000", "0001100"],
        "[": ["0111100", "0110000", "0110000", "0110000", "0110000", "0110000", "0111100"],
        "]": ["0011110", "0000110", "0000110", "0000110", "0000110", "0000110", "0011110"],
        "(": ["0001100", "0011000", "0110000", "0110000", "0110000", "0011000", "0001100"],
        ")": ["0110000", "0011000", "0001100", "0001100", "0001100", "0011000", "0110000"],
        "*": ["0000000", "0101010", "0011100", "1111111", "0011100", "0101010", "0000000"],
        "0": ["0111110", "1100111", "1101111", "1111011", "1110011", "1100011", "0111110"],
        "1": ["0011100", "0111100", "0001100", "0001100", "0001100", "0001100", "0111111"],
        "2": ["0111110", "1100011", "0000011", "0011110", "0110000", "1100000", "1111111"],
        "3": ["0111110", "1100011", "0000011", "0011110", "0000011", "1100011", "0111110"],
        "4": ["0001110", "0011110", "0110110", "1100110", "1111111", "0000110", "0000110"],
        "5": ["1111111", "1100000", "1111110", "0000011", "0000011", "1100011", "0111110"],
        "6": ["0011110", "0110000", "1100000", "1111110", "1100011", "1100011", "0111110"],
        "7": ["1111111", "1100011", "0000110", "0001100", "0011000", "0011000", "0011000"],
        "8": ["0111110", "1100011", "1100011", "0111110", "1100011", "1100011", "0111110"],
        "9": ["0111110", "1100011", "1100011", "0111111", "0000011", "0000110", "0111100"],
        "A": ["0011100", "0110110", "1100011", "1100011", "1111111", "1100011", "1100011"],
        "B": ["1111110", "1100011", "1100011", "1111110", "1100011", "1100011", "1111110"],
        "C": ["0111110", "1100011", "1100000", "1100000", "1100000", "1100011", "0111110"],
        "D": ["1111100", "1100110", "1100011", "1100011", "1100011", "1100110", "1111100"],
        "E": ["1111111", "1100000", "1100000", "1111110", "1100000", "1100000", "1111111"],
        "F": ["1111111", "1100000", "1100000", "1111110", "1100000", "1100000", "1100000"],
        "G": ["0111110", "1100011", "1100000", "1101111", "1100011", "1100011", "0111110"],
        "H": ["1100011", "1100011", "1100011", "1111111", "1100011", "1100011", "1100011"],
        "I": ["0111110", "0011100", "0011100", "0011100", "0011100", "0011100", "0111110"],
        "J": ["0011111", "0000110", "0000110", "0000110", "1100110", "1100110", "0111100"],
        "K": ["1100011", "1100110", "1101100", "1111000", "1101100", "1100110", "1100011"],
        "L": ["1100000", "1100000", "1100000", "1100000", "1100000", "1100000", "1111111"],
        "M": ["1100011", "1110111", "1111111", "1101011", "1100011", "1100011", "1100011"],
        "N": ["1100011", "1110011", "1111011", "1101111", "1100111", "1100011", "1100011"],
        "O": ["0111110", "1100011", "1100011", "1100011", "1100011", "1100011", "0111110"],
        "P": ["1111110", "1100011", "1100011", "1111110", "1100000", "1100000", "1100000"],
        "Q": ["0111110", "1100011", "1100011", "1100011", "1101011", "1100110", "0111101"],
        "R": ["1111110", "1100011", "1100011", "1111110", "1101100", "1100110", "1100011"],
        "S": ["0111110", "1100011", "1100000", "0111110", "0000011", "1100011", "0111110"],
        "T": ["1111111", "0011100", "0011100", "0011100", "0011100", "0011100", "0011100"],
        "U": ["1100011", "1100011", "1100011", "1100011", "1100011", "1100011", "0111110"],
        "V": ["1100011", "1100011", "1100011", "1100011", "0110110", "0011100", "0001000"],
        "W": ["1100011", "1100011", "1100011", "1101011", "1111111", "1110111", "1100011"],
        "X": ["1100011", "0110110", "0011100", "0011100", "0110110", "1100011", "1100011"],
        "Y": ["1100011", "1100011", "0110110", "0011100", "0011100", "0011100", "0011100"],
        "Z": ["1111111", "0000110", "0001100", "0011000", "0110000", "1100000", "1111111"],
    }
    # Pack ASCII 32..95 into a 16x4 grid of 8x8 cells -> 128x32 PNG!
    atlas = Image.new("RGBA", (128, 32), (0, 0, 0, 0))
    px = atlas.load()
    # Classic Taito F3 vertical metallic shading per row (bright top, crisp mid, slightly shaded bottom)
    row_shade = [255, 255, 245, 230, 215, 198, 185]
    for code in range(32, 96):
        ch = chr(code)
        bmp = glyphs.get(ch, glyphs[" "])
        gx = ((code - 32) % 16) * 8
        gy = ((code - 32) // 16) * 8
        # Draw 1px solid dark shadow first at (+1, +1)
        for y in range(7):
            for x in range(7):
                if bmp[y][x] == "1":
                    px[gx + x + 1, gy + y + 1] = (10, 8, 20, 255)
        # Draw crisp lit foreground pixels
        for y in range(7):
            v = row_shade[y]
            for x in range(7):
                if bmp[y][x] == "1":
                    px[gx + x, gy + y] = (v, v, v, 255)
    save_png(atlas, "arcade_font_8x8.png")


def main():
    # 1. Slice new 1994 3x2 enemy & player sprite sheet
    sheet = Image.open(find_raw("abyssal_wing_spritesheet_3x2"))
    sw, sh = sheet.size
    cw, ch = sw // 3, sh // 2

    raw_player = chroma_key_green(sheet.crop((0, 0, cw, ch)))
    raw_barracuda = chroma_key_green(sheet.crop((cw, 0, cw * 2, ch)))
    raw_captain = chroma_key_green(sheet.crop((cw * 2, 0, sw, ch)))
    raw_seahorse = chroma_key_green(sheet.crop((0, ch, cw, sh)))
    raw_ammonite = chroma_key_green(sheet.crop((cw, ch, cw * 2, sh)))
    raw_hammerhead = chroma_key_green(sheet.crop((cw * 2, ch, sw, sh)))

    # Convert to native 320x240 arcade pixel sizes (16-28 colors, crisp 1px outline!)
    player_sp = to_1994_sprite(raw_player, 36, 22, colors=20)
    save_png(player_sp, "player_ship.png")

    life_sp = to_1994_sprite(raw_player.rotate(90, expand=True), 10, 13, colors=14)
    save_png(life_sp, "hud_life.png")

    save_png(to_1994_sprite(raw_barracuda, 28, 16, colors=16), "enemy_minnow.png")
    save_png(to_1994_sprite(raw_captain, 30, 20, colors=18), "enemy_minnow_red.png")
    save_png(to_1994_sprite(raw_seahorse, 24, 30, colors=18), "enemy_piranha.png")
    save_png(to_1994_sprite(raw_ammonite, 26, 24, colors=18), "enemy_nautilus.png")
    save_png(to_1994_sprite(raw_hammerhead, 34, 24, colors=18), "enemy_manta.png")

    # Violet-glowing Abyssal Medusa/Ammonite variant for Jellyfish archetype
    arr_a = np.array(to_1994_sprite(raw_ammonite.rotate(-25, expand=True), 26, 24, colors=16), dtype=np.float32)
    m_a = arr_a[:, :, 3] > 0
    arr_a[m_a, 0] = np.clip(arr_a[m_a, 0] * 1.15 + 18, 0, 255)
    arr_a[m_a, 1] = np.clip(arr_a[m_a, 1] * 0.62, 0, 255)
    arr_a[m_a, 2] = np.clip(arr_a[m_a, 2] * 1.35 + 28, 0, 255)
    save_png(Image.fromarray(arr_a.astype(np.uint8), "RGBA"), "enemy_jelly.png")

    # Mid-Boss: Heavy 1994 Crimson-Cobalt Hammerhead Escort with glowing magenta Capture Sphere!
    midboss_sp = to_1994_sprite(raw_hammerhead, 56, 40, colors=22)
    dm = ImageDraw.Draw(midboss_sp)
    cx, cy = midboss_sp.width // 2, 7
    dm.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], fill=(220, 20, 140, 255), outline=(12, 10, 22, 255))
    dm.ellipse([cx - 3, cy - 3, cx + 3, cy + 3], fill=(255, 110, 220, 255))
    dm.rectangle([cx - 1, cy - 2, cx, cy - 1], fill=(255, 255, 255, 255))
    save_png(midboss_sp, "midboss_hammerhead.png")

    # 2. Slice 3-row vertical 1994 Boss Sheet (Iron Fossil / Great Thing / Neon Light Illusion)
    bsheet = Image.open(find_raw("biomechanical_marine_bosses_sheet"))
    bw, bh = bsheet.size
    rh = bh // 3
    raw_boss_a = chroma_key_green(bsheet.crop((0, 0, bw, rh)))
    raw_boss_b = chroma_key_green(bsheet.crop((0, rh, bw, rh * 2)))
    raw_boss_c = chroma_key_green(bsheet.crop((0, rh * 2, bw, bh)))

    boss_a = to_1994_sprite(raw_boss_a, 136, 84, colors=32)
    boss_b = to_1994_sprite(raw_boss_b, 144, 78, colors=32)
    boss_c = to_1994_sprite(raw_boss_c, 132, 86, colors=32)
    save_png(boss_a, "boss_coelacanth.png")
    save_png(boss_b, "boss_leviathan.png")
    save_png(boss_c, "boss_kraken.png")

    # 3. 1994 320x240 Title Screen Pixel Art (Bayer-quantized 96-color arcade palette!)
    title_raw = Image.open(find_raw("abyssal_wing_title_art")).convert("RGB")
    title_320 = title_raw.resize((320, 240), Image.LANCZOS)
    title_320 = ImageEnhance.Contrast(title_320).enhance(1.12)
    title_320 = title_320.quantize(colors=96, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.FLOYDSTEINBERG)
    save_png(title_320, "title_art.png")

    # App icon 64x64
    icon = title_raw.crop((144, 0, 1008, 864)).resize((64, 64), Image.LANCZOS)
    save_png(icon, "icon.png")

    # 4. 1994 Seamless Darius Gaiden Stage Panorama (480x240 Bayer-dithered for 320x240 viewport!)
    pano_raw = Image.open(find_raw("darius_gaiden_1994_bg_panorama")).convert("RGB")
    pano_scaled = pano_raw.resize((528, 240), Image.LANCZOS)
    pano_seamless = make_seamless_horizontal(pano_scaled, blend_px=48)  # 480x240!
    pano_dither = bayer4_dither_palette(pano_seamless, levels=12)

    sky_city = pano_dither.crop((0, 0, 480, 160))
    ocean_pano = pano_dither.crop((0, 156, 480, 240))
    save_png(sky_city, "bg_sky_city.png")
    save_png(ocean_pano, "bg_ocean_pano.png")

    # 5. Orbs, missiles, turrets, 5-frame chunky explosions, and 8x8 arcade bitmap font!
    make_chunky_1994_orbs_and_fx()
    build_arcade_font_8x8()

    # Contact sheet preview (upscaled 2x Nearest so we see exact 640x480 H700 crispness!)
    prev = Image.new("RGBA", (320, 260), (14, 10, 26, 255))
    items = [
        player_sp, life_sp,
        Image.open(os.path.join(SPRITE_DIR, "enemy_minnow.png")),
        Image.open(os.path.join(SPRITE_DIR, "enemy_minnow_red.png")),
        Image.open(os.path.join(SPRITE_DIR, "enemy_piranha.png")),
        Image.open(os.path.join(SPRITE_DIR, "enemy_nautilus.png")),
        Image.open(os.path.join(SPRITE_DIR, "enemy_manta.png")),
        Image.open(os.path.join(SPRITE_DIR, "enemy_jelly.png")),
        midboss_sp, boss_a, boss_b, boss_c,
    ]
    x, y, row_h = 6, 6, 0
    for im in items:
        if x + im.width + 6 > prev.width:
            x = 6
            y += row_h + 6
            row_h = 0
        if y + im.height + 6 <= prev.height:
            prev.alpha_composite(im, (x, y))
        x += im.width + 6
        row_h = max(row_h, im.height)
    prev.resize((640, 520), Image.NEAREST).save(os.path.join(ART_DIR, "scratch", "sprites_1994_preview.png"))
    print("Processed all authentic 1994 320x240 arcade sprites, explosions, and 8x8 font!")


if __name__ == "__main__":
    main()
