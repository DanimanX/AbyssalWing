#!/usr/bin/env python3
"""
Processes ReplicantGaiden / Darius Gaiden concept art renders into
crisp, zero-halo, H700-optimized 32-bit arcade PNG assets for Abyssal Wing.
"""

import glob
import os
from collections import deque
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

ART_DIR = "/home/danimanx/.gemini/antigravity-cli/brain/5b749ba9-61fc-40af-9e21-db063f73ab3e"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPRITE_DIR = os.path.join(ROOT, "assets", "sprites")
os.makedirs(SPRITE_DIR, exist_ok=True)


def find_raw(prefix: str) -> str:
    matches = sorted(glob.glob(os.path.join(ART_DIR, f"{prefix}*.jpg")))
    if not matches:
        raise FileNotFoundError(f"Missing raw asset {prefix}")
    return matches[-1]


def chroma_key_green(img: Image.Image) -> Image.Image:
    """
    Flood-fill green chroma-key remover with green-despill & crisp edge cleanup.
    Starts from all border green pixels so internal sprite details stay intact.
    """
    rgba = np.array(img.convert("RGBA"), dtype=np.int16)
    h, w, _ = rgba.shape
    r, g, b = rgba[:, :, 0], rgba[:, :, 1], rgba[:, :, 2]

    # Identify chroma-green candidates (bright green dominant over R and B)
    is_green = (g > 110) & ((g - np.maximum(r, b)) > 32)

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

    # Fast 4-neighbor BFS flood-fill
    while q:
        cy, cx = q.popleft()
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx] and is_green[ny, nx]:
                visited[ny, nx] = True
                q.append((ny, nx))

    # Also catch enclosed green holes inside claws/tentacles/legs that are pure vivid green
    vivid_green = (g > 180) & (r < 95) & (b < 95) & ((g - np.maximum(r, b)) > 110)
    bg_mask = visited | vivid_green

    # Dilate bg_mask by 1px to catch JPEG green anti-aliasing fringe
    pad = np.pad(bg_mask, 1, mode="constant", constant_values=True)
    near_bg = pad[:-2, 1:-1] | pad[2:, 1:-1] | pad[1:-1, :-2] | pad[1:-1, 2:]
    fringe = near_bg & (~bg_mask) & ((g - np.maximum(r, b)) > 12)
    bg_mask = bg_mask | fringe

    # Soft despill on remaining edge pixels adjacent to background
    pad2 = np.pad(bg_mask, 2, mode="constant", constant_values=True)
    edge2 = (
        pad2[0:-4, 2:-2] | pad2[4:, 2:-2] | pad2[2:-2, 0:-4] | pad2[2:-2, 4:]
        | pad2[1:-3, 2:-2] | pad2[3:-1, 2:-2] | pad2[2:-2, 1:-3] | pad2[2:-2, 3:-1]
    ) & (~bg_mask)

    out = rgba.copy()
    out[bg_mask, 3] = 0
    # Suppress any green spill along outer silhouette
    max_rb = np.maximum(out[:, :, 0], out[:, :, 2])
    spill = edge2 & (out[:, :, 1] > max_rb)
    out[spill, 1] = max_rb[spill]
    # Darken slightly if a residual bright edge remains
    bright_fringe = edge2 & ((g - np.maximum(r, b)) > 4)
    out[bright_fringe, 0] = (out[bright_fringe, 0] * 0.72).astype(np.int16)
    out[bright_fringe, 1] = (out[bright_fringe, 1] * 0.65).astype(np.int16)
    out[bright_fringe, 2] = (out[bright_fringe, 2] * 0.72).astype(np.int16)

    res = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA")
    bbox = res.getbbox()
    if bbox:
        res = res.crop(bbox)
    return res


def fit_sprite(img: Image.Image, max_w: int, max_h: int, sharpen: float = 1.25) -> Image.Image:
    """Downscales cleanly to arcade sprite size with crisp edges and alpha cleanup."""
    w, h = img.size
    scale = min(max_w / float(w), max_h / float(h))
    nw = max(8, int(round(w * scale)))
    nh = max(8, int(round(h * scale)))
    resized = img.resize((nw, nh), Image.LANCZOS)
    if sharpen > 1.0:
        # Sharpen RGB only, keep alpha clean
        r, g, b, a = resized.split()
        rgb = Image.merge("RGB", (r, g, b))
        rgb = ImageEnhance.Sharpness(rgb).enhance(sharpen)
        r2, g2, b2 = rgb.split()
        resized = Image.merge("RGBA", (r2, g2, b2, a))
    arr = np.array(resized)
    # Hard arcade alpha threshold so pixels stay razor sharp under Nearest filter
    arr[arr[:, :, 3] < 110, 3] = 0
    arr[arr[:, :, 3] >= 110, 3] = 255
    # Final despill pass after downscale
    r_c, g_c, b_c, a_c = arr[:, :, 0].astype(int), arr[:, :, 1].astype(int), arr[:, :, 2].astype(int), arr[:, :, 3]
    greenish = (a_c > 0) & ((g_c - np.maximum(r_c, b_c)) > 26)
    arr[greenish, 1] = np.maximum(r_c, b_c)[greenish]
    return Image.fromarray(arr, "RGBA")


def save_png(img: Image.Image, name: str, quantize_colors: int = 0):
    path = os.path.join(SPRITE_DIR, name)
    if quantize_colors > 0:
        if img.mode == "RGBA":
            img = img.quantize(colors=quantize_colors, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.FLOYDSTEINBERG)
        else:
            img = img.quantize(colors=quantize_colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.FLOYDSTEINBERG)
    img.save(path, "PNG", optimize=True)


def make_seamless_horizontal(img: Image.Image, blend_px: int = 96) -> Image.Image:
    """Makes an image wrap seamlessly left-to-right via smooth horizontal crossfade."""
    arr = np.array(img.convert("RGB"), dtype=np.float32)
    h, w, _ = arr.shape
    # Shift by half width so seam is in center, blend with mirrored overlap
    half = w // 2
    shifted = np.roll(arr, half, axis=1)
    # Crossfade the seam region using original border pixels
    out = arr.copy()
    for i in range(blend_px):
        t = i / float(blend_px)
        # Smoothstep
        s = t * t * (3.0 - 2.0 * t)
        # Blend right edge smoothly into left edge
        left_px = arr[:, i]
        right_px = arr[:, w - blend_px + i]
        out[:, w - blend_px + i] = right_px * (1.0 - s) + left_px * s
    # Trim the blended overlap tail? No, wrap aligns right_px(end) == left_px(0)!
    # Verify: at i = blend_px-1 (rightmost col), s -> 1.0 so rightmost col == arr[:, blend_px-1]
    # Better: crop width by blend_px so col (w-blend_px) transitions into col 0!
    w_new = w - blend_px
    res = np.zeros((h, w_new, 3), dtype=np.float32)
    res[:, :] = arr[:, :w_new]
    for i in range(blend_px):
        t = i / float(blend_px)
        s = t * t * (3.0 - 2.0 * t)
        # Fade tail arr[:, w_new + i] into start arr[:, i]
        res[:, i] = arr[:, i] * s + arr[:, w_new + i] * (1.0 - s)
    return Image.fromarray(np.clip(res, 0, 255).astype(np.uint8), "RGB")


def to_darius_tintable(img: Image.Image) -> Image.Image:
    """
    Converts a rich illustration into a bright neutral-silver luminance texture
    preserving full tonal contrast & pixel detail so Godot Color.lerp modulation
    can shift the scene across every Darius color palette vividly!
    """
    arr = np.array(img.convert("RGB"), dtype=np.float32)
    lum = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    # Expand contrast slightly and lift midtones so modulation stays luminous
    p5, p98 = np.percentile(lum, [4, 98])
    norm = np.clip((lum - p5) / max(1.0, p98 - p5), 0.0, 1.0)
    # Gentle gamma lift so dark cities still show rich detail when tinted
    lifted = np.power(norm, 0.78) * 255.0
    # Blend 82% luminance + 18% original subtle hue variation for depth
    out = np.zeros_like(arr)
    for c in range(3):
        out[:, :, c] = lifted * 0.86 + arr[:, :, c] * 0.14
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB")


def tint_red_captain(img: Image.Image) -> Image.Image:
    """Creates a vivid crimson-gold Darius orb-carrier captain variant."""
    arr = np.array(img.convert("RGBA"), dtype=np.float32)
    mask = arr[:, :, 3] > 0
    lum = (0.3 * arr[:, :, 0] + 0.59 * arr[:, :, 1] + 0.11 * arr[:, :, 2])
    out = arr.copy()
    out[mask, 0] = np.clip(lum[mask] * 1.45 + 32.0, 0, 255)
    out[mask, 1] = np.clip(lum[mask] * 0.52, 0, 255)
    out[mask, 2] = np.clip(lum[mask] * 0.36, 0, 255)
    return Image.fromarray(out.astype(np.uint8), "RGBA")


def tint_abyssal_jelly(img: Image.Image) -> Image.Image:
    """Creates a glowing violet-cyan bioluminescent Abyssal Medusa from the Nautilus sprite."""
    arr = np.array(img.convert("RGBA"), dtype=np.float32)
    mask = arr[:, :, 3] > 0
    lum = (0.3 * arr[:, :, 0] + 0.59 * arr[:, :, 1] + 0.11 * arr[:, :, 2])
    out = arr.copy()
    out[mask, 0] = np.clip(lum[mask] * 0.85 + 22.0, 0, 255)
    out[mask, 1] = np.clip(lum[mask] * 0.58 + 18.0, 0, 255)
    out[mask, 2] = np.clip(lum[mask] * 1.38 + 38.0, 0, 255)
    return Image.fromarray(out.astype(np.uint8), "RGBA")


def make_midboss_from_piranha(piranha_hi: Image.Image) -> Image.Image:
    """Builds a hefty weathered mid-boss dreadnought with glowing magenta Darius Capture Sphere."""
    mb = fit_sprite(piranha_hi, 114, 72, sharpen=1.3)
    # Warm bronze-crimson heavy armor shift
    arr = np.array(mb, dtype=np.float32)
    mask = arr[:, :, 3] > 0
    arr[mask, 0] = np.clip(arr[mask, 0] * 1.18 + 10.0, 0, 255)
    arr[mask, 1] = np.clip(arr[mask, 1] * 0.94, 0, 255)
    arr[mask, 2] = np.clip(arr[mask, 2] * 0.86, 0, 255)
    mb = Image.fromarray(arr.astype(np.uint8), "RGBA")
    # Paint glowing magenta-pink Darius Gaiden Capture Control Orb on dorsal crest!
    d = ImageDraw.Draw(mb)
    cx, cy = mb.width // 2 - 4, 11
    for rr, col in [(9, (255, 45, 165, 140)), (6, (255, 95, 200, 255)), (3, (255, 240, 255, 255))]:
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=col)
    return mb


def main():
    # 1. Slice 3x2 sheet (raw_sheet_ships)
    sheet = Image.open(find_raw("raw_sheet_ships"))
    sw, sh = sheet.size
    cw, ch = sw // 3, sh // 2

    raw_player = chroma_key_green(sheet.crop((0, 0, cw, ch)))
    raw_minnow = chroma_key_green(sheet.crop((cw, 0, cw * 2, ch)))
    raw_king_fossil = chroma_key_green(sheet.crop((cw * 2, 0, sw, ch)))
    raw_piranha = chroma_key_green(sheet.crop((0, ch, cw, sh)))
    raw_nautilus = chroma_key_green(sheet.crop((cw, ch, cw * 2, sh)))
    raw_manta = chroma_key_green(sheet.crop((cw * 2, ch, sw, sh)))

    # 2. Extract giant bosses
    raw_lobster = chroma_key_green(Image.open(find_raw("raw_boss_leviathan")))
    raw_squid = chroma_key_green(Image.open(find_raw("raw_boss_kraken")))

    # Save crisp arcade sprites (keeping H700 VRAM & PCK tiny!)
    player_sp = fit_sprite(raw_player, 68, 40, sharpen=1.25)
    save_png(player_sp, "player_ship.png")

    # Vertical mini life icon from the real Silver Hawk sprite!
    life_sp = fit_sprite(raw_player.rotate(90, expand=True), 18, 22, sharpen=1.2)
    save_png(life_sp, "hud_life.png")

    minnow_sp = fit_sprite(raw_minnow, 48, 26, sharpen=1.2)
    save_png(minnow_sp, "enemy_minnow.png")
    save_png(tint_red_captain(minnow_sp), "enemy_minnow_red.png")

    piranha_sp = fit_sprite(raw_piranha, 54, 38, sharpen=1.25)
    save_png(piranha_sp, "enemy_piranha.png")

    nautilus_sp = fit_sprite(raw_nautilus, 50, 44, sharpen=1.25)
    save_png(nautilus_sp, "enemy_nautilus.png")

    manta_sp = fit_sprite(raw_manta, 64, 36, sharpen=1.25)
    save_png(manta_sp, "enemy_manta.png")

    jelly_sp = fit_sprite(tint_abyssal_jelly(raw_nautilus.rotate(-18, expand=True)), 48, 44, sharpen=1.15)
    save_png(jelly_sp, "enemy_jelly.png")

    midboss_sp = make_midboss_from_piranha(raw_piranha)
    save_png(midboss_sp, "midboss_hammerhead.png")

    # 3 Colossal ReplicantGaiden Bosses!
    boss_kf = fit_sprite(raw_king_fossil, 232, 162, sharpen=1.3)
    boss_ds = fit_sprite(raw_lobster, 244, 146, sharpen=1.3)
    boss_tl = fit_sprite(raw_squid, 250, 134, sharpen=1.3)
    save_png(boss_kf, "boss_coelacanth.png")
    save_png(boss_ds, "boss_leviathan.png")
    save_png(boss_tl, "boss_kraken.png")

    # 3. Title Screen Key Art (640x480 crisp quantized 256-color PNG for tiny H700 footprint)
    title_raw = Image.open(find_raw("raw_title_art")).convert("RGB")
    title_640 = title_raw.resize((640, 480), Image.LANCZOS)
    title_640 = ImageEnhance.Sharpness(title_640).enhance(1.15)
    save_png(title_640, "title_art.png", quantize_colors=256)

    # App icon 64x64 from title art
    icon = title_raw.crop((144, 0, 1008, 864)).resize((64, 64), Image.LANCZOS)
    save_png(icon, "icon.png")

    # 4. Seamless Horizontal Panorama Layers for Darius Color Cycling!
    pano_raw = Image.open(find_raw("raw_bg_panorama")).convert("RGB")
    pano_scaled = pano_raw.resize((1056, 480), Image.LANCZOS)
    pano_seamless = make_seamless_horizontal(pano_scaled, blend_px=96)  # -> 960 x 480!
    pano_tintable = to_darius_tintable(pano_seamless)

    # Split cleanly at horizon (y = 312) into:
    # - bg_sky_city.png (960x316): ringed planet + storm clouds + cyberpunk megacity towers
    # - bg_ocean_pano.png (960x168): turbulent alien ocean + sunken ruins (raster-strip scrolled!)
    sky_city = pano_tintable.crop((0, 0, 960, 316))
    ocean_pano = pano_tintable.crop((0, 312, 960, 480))
    save_png(sky_city, "bg_sky_city.png", quantize_colors=192)
    save_png(ocean_pano, "bg_ocean_pano.png", quantize_colors=192)

    # Contact sheet preview on dark slate background to verify ZERO green halo!
    preview = Image.new("RGBA", (860, 620), (16, 12, 28, 255))
    items = [
        player_sp, life_sp, minnow_sp, tint_red_captain(minnow_sp),
        piranha_sp, nautilus_sp, manta_sp, jelly_sp, midboss_sp,
        boss_kf, boss_ds, boss_tl,
    ]
    x, y, rh = 16, 16, 0
    for im in items:
        if x + im.width + 16 > preview.width:
            x = 16
            y += rh + 16
            rh = 0
        preview.alpha_composite(im, (x, y))
        x += im.width + 16
        rh = max(rh, im.height)
    preview.save(os.path.join(ART_DIR, "scratch", "new_sprites_preview.png"))
    print("Processed all ReplicantGaiden concept art sprites & panoramas successfully!")


if __name__ == "__main__":
    main()
