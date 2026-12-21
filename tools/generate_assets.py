#!/usr/bin/env python3
"""
Asset generator for Abyssal Wing (Darius Gaiden-inspired Biomechanical Space Shmup).
Generates crisp pixel-art PNG sprites (aligned with the Metallic Bio-Battleship concept)
and lightweight 22.05 kHz mono WAV retro audio (Zuntata-inspired loops + arcade SFX).
"""

import math
import os
import wave
import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPRITE_DIR = os.path.join(ROOT, "assets", "sprites")
AUDIO_DIR = os.path.join(ROOT, "assets", "audio")
os.makedirs(SPRITE_DIR, exist_ok=True)
os.makedirs(AUDIO_DIR, exist_ok=True)


def save_img(img: Image.Image, name: str):
    path = os.path.join(SPRITE_DIR, name)
    img.save(path, "PNG", optimize=True)


def px_outline(img: Image.Image, color=(14, 16, 26, 255)) -> Image.Image:
    """Adds a clean 1px dark arcade outline around opaque pixels."""
    arr = np.array(img)
    alpha = arr[:, :, 3] > 20
    h, w = alpha.shape
    out = arr.copy()
    padded = np.pad(alpha, 1, mode="constant", constant_values=False)
    neigh = (
        padded[:-2, 1:-1]
        | padded[2:, 1:-1]
        | padded[1:-1, :-2]
        | padded[1:-1, 2:]
    )
    border = neigh & (~alpha)
    out[border] = color
    return Image.fromarray(out, "RGBA")


def metallic_shade(img: Image.Image, highlight=(230, 240, 250), mid=(140, 152, 168), shadow=(48, 56, 72)):
    """Applies directional top-left metallic lighting + subtle Bayer dithering to grayscale mask."""
    arr = np.array(img).astype(np.float32)
    h, w, _ = arr.shape
    out = np.zeros((h, w, 4), dtype=np.uint8)
    bayer = np.array([[0, 2], [3, 1]], dtype=np.float32) / 4.0 - 0.375
    for y in range(h):
        for x in range(w):
            a = arr[y, x, 3]
            if a < 20:
                continue
            lum = arr[y, x, 0] / 255.0
            d = lum + bayer[y % 2, x % 2] * 0.08
            d = max(0.0, min(1.0, d))
            if d > 0.55:
                t = (d - 0.55) / 0.45
                c = [mid[i] + (highlight[i] - mid[i]) * t for i in range(3)]
            else:
                t = d / 0.55
                c = [shadow[i] + (mid[i] - shadow[i]) * t for i in range(3)]
            out[y, x] = (int(c[0]), int(c[1]), int(c[2]), int(a))
    return Image.fromarray(out, "RGBA")


def draw_glow_dot(d: ImageDraw.ImageDraw, cx: int, cy: int, r: int, core, halo):
    for rr in range(r + 2, 0, -1):
        t = rr / (r + 2)
        col = tuple(int(core[i] * (1 - t) + halo[i] * t) for i in range(3)) + (int(255 * (1 - 0.55 * t)),)
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=col)
    d.ellipse([cx - max(1, r // 2), cy - max(1, r // 2), cx + max(1, r // 2), cy + max(1, r // 2)], fill=core + (255,))


# ---------------------------------------------------------------------------
# 1. PLAYER SHIP ("Abyssal Hawk" / Silver Hawk homage from concept.jpg)
# ---------------------------------------------------------------------------
def make_player_ship():
    w, h = 60, 32
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Engine thruster glow (left)
    d.polygon([(0, 16), (11, 12), (11, 20)], fill=(70, 200, 255, 220))
    d.polygon([(4, 16), (11, 14), (11, 18)], fill=(235, 250, 255, 255))

    # Rear swept wings (silver-white + crimson stripes)
    d.polygon([(12, 13), (26, 3), (34, 4), (27, 13)], fill=(195, 208, 222, 255))
    d.polygon([(15, 13), (27, 5), (31, 5), (23, 13)], fill=(215, 48, 42, 255))
    d.polygon([(12, 19), (26, 29), (34, 28), (27, 19)], fill=(150, 164, 182, 255))
    d.polygon([(15, 19), (27, 27), (31, 27), (23, 19)], fill=(185, 36, 34, 255))

    # Tail stabilizer fins
    d.polygon([(8, 12), (16, 6), (20, 7), (15, 13)], fill=(170, 182, 198, 255))
    d.polygon([(8, 20), (16, 26), (20, 25), (15, 19)], fill=(128, 140, 158, 255))

    # Main fuselage body
    d.polygon([(10, 13), (22, 10), (44, 12), (57, 16), (44, 20), (22, 22), (10, 19)], fill=(218, 226, 236, 255))
    # Lower hull shading
    d.polygon([(10, 16), (57, 16), (44, 20), (22, 22), (10, 19)], fill=(142, 154, 172, 255))
    # Top highlight ridge
    d.line([(16, 12), (44, 13), (54, 15)], fill=(250, 252, 255, 255), width=1)
    # Red nose stripe & thruster housing
    d.polygon([(43, 14), (55, 16), (43, 18)], fill=(224, 52, 44, 255))
    d.rectangle([9, 12, 13, 20], fill=(74, 84, 100, 255))
    d.rectangle([10, 13, 12, 19], fill=(120, 134, 154, 255))

    # Canopy (deep electric blue glass with white glint)
    d.polygon([(26, 13), (35, 11), (43, 14), (35, 16), (26, 15)], fill=(38, 118, 215, 255))
    d.polygon([(28, 13), (35, 12), (40, 14), (35, 14)], fill=(120, 218, 255, 255))
    d.line([(31, 12), (37, 13)], fill=(245, 252, 255, 255), width=1)

    # Wingtip laser emitters (cyan glow)
    d.rectangle([28, 3, 33, 5], fill=(90, 230, 255, 255))
    d.rectangle([28, 27, 33, 29], fill=(90, 230, 255, 255))

    img = px_outline(img)
    save_img(img, "player_ship.png")

    # Vertical mini HUD life icon (matching the 3 mini hawks in concept.jpg!)
    life = Image.new("RGBA", (18, 22), (0, 0, 0, 0))
    dl = ImageDraw.Draw(life)
    dl.polygon([(9, 1), (12, 8), (16, 15), (12, 16), (9, 19), (6, 16), (2, 15), (6, 8)], fill=(215, 224, 236, 255))
    dl.polygon([(9, 2), (11, 7), (7, 7)], fill=(220, 48, 42, 255))
    dl.polygon([(4, 13), (7, 10), (7, 15)], fill=(215, 48, 42, 255))
    dl.polygon([(14, 13), (11, 10), (11, 15)], fill=(215, 48, 42, 255))
    dl.rectangle([8, 8, 10, 12], fill=(70, 195, 255, 255))
    dl.rectangle([8, 18, 10, 20], fill=(90, 225, 255, 255))
    save_img(px_outline(life), "hud_life.png")

    # App icon 64x64
    icon = Image.new("RGBA", (64, 64), (18, 12, 34, 255))
    di = ImageDraw.Draw(icon)
    for y in range(64):
        c = (int(22 + y * 0.4), int(14 + y * 0.15), int(54 + y * 0.5), 255)
        di.line([(0, y), (64, y)], fill=c)
    di.ellipse([6, 6, 58, 58], outline=(80, 220, 255, 210), width=2)
    ship_scaled = img.resize((52, 28), Image.NEAREST)
    icon.alpha_composite(ship_scaled, (6, 18))
    save_img(icon, "icon.png")


# ---------------------------------------------------------------------------
# 2. BIOMECHANICAL FISH ENEMIES (Facing LEFT)
# ---------------------------------------------------------------------------
def make_enemy_minnow(name: str, body_hi, body_mid, body_lo, accent):
    w, h = 34, 20
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Tail fin (right)
    d.polygon([(24, 10), (32, 3), (30, 10), (32, 17)], fill=accent + (255,))
    # Dorsal/ventral mechanical fins
    d.polygon([(12, 5), (21, 1), (22, 6)], fill=body_mid + (255,))
    d.polygon([(14, 14), (21, 18), (22, 14)], fill=body_lo + (255,))
    # Armored fish body
    d.polygon([(2, 10), (9, 5), (20, 5), (27, 9), (27, 11), (20, 15), (9, 15)], fill=body_mid + (255,))
    d.polygon([(4, 9), (10, 6), (20, 6), (25, 9)], fill=body_hi + (255,))
    d.polygon([(4, 11), (10, 14), (20, 14), (25, 11)], fill=body_lo + (255,))
    # Armor seam lines
    d.line([(12, 6), (12, 14)], fill=(35, 40, 52, 255))
    d.line([(18, 6), (18, 14)], fill=(35, 40, 52, 255))
    # Bioluminescent cyan gill vents
    d.line([(14, 8), (14, 12)], fill=(70, 235, 255, 255))
    d.line([(16, 8), (16, 12)], fill=(70, 235, 255, 255))
    # Glowing orange eye
    d.rectangle([6, 8, 8, 10], fill=(255, 130, 30, 255))
    d.point((7, 8), fill=(255, 240, 170, 255))
    save_img(px_outline(img), name)


def make_enemy_piranha():
    w, h = 42, 28
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Tail & fins
    d.polygon([(30, 14), (40, 5), (37, 14), (40, 23)], fill=(95, 112, 134, 255))
    d.polygon([(15, 5), (26, 1), (28, 7)], fill=(180, 74, 48, 255))
    d.polygon([(16, 22), (26, 26), (27, 21)], fill=(120, 52, 40, 255))
    # Bulky armored torso
    d.polygon([(3, 11), (10, 5), (25, 5), (33, 12), (33, 16), (25, 23), (10, 23), (4, 18)], fill=(122, 136, 156, 255))
    d.polygon([(6, 10), (12, 6), (24, 6), (30, 11)], fill=(190, 204, 222, 255))
    d.polygon([(6, 18), (12, 22), (24, 22), (30, 17)], fill=(64, 74, 92, 255))
    # Open mechanical jaw + razor teeth (left)
    d.polygon([(2, 13), (11, 13), (11, 19), (3, 18)], fill=(28, 22, 34, 255))
    for tx in [4, 6, 8, 10]:
        d.point((tx, 14), fill=(220, 245, 255, 255))
        d.point((tx, 17), fill=(220, 245, 255, 255))
    # Rib plating & cyan plasma vents
    for x in [16, 20, 24]:
        d.line([(x, 7), (x, 21)], fill=(40, 48, 62, 255))
        d.line([(x + 1, 9), (x + 1, 13)], fill=(60, 230, 255, 255))
    # Fierce orange eye
    draw_glow_dot(d, 11, 10, 2, (255, 235, 120), (255, 85, 20))
    save_img(px_outline(img), "enemy_piranha.png")


def make_enemy_nautilus():
    w, h = 40, 38
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Mechanical tentacles pointing left
    for ty in [16, 21, 26, 30]:
        d.line([(2, ty), (13, ty - 2)], fill=(130, 148, 170, 255), width=2)
        d.point((3, ty), fill=(70, 235, 255, 255))
    # Spiral armored ammonite shell
    d.ellipse([9, 3, 37, 31], fill=(158, 142, 118, 255), outline=(60, 54, 48, 255))
    d.ellipse([12, 5, 34, 27], fill=(208, 188, 154, 255))
    d.ellipse([15, 9, 30, 24], fill=(118, 104, 88, 255))
    d.ellipse([18, 12, 27, 21], fill=(58, 66, 82, 255))
    # Radial shell ribs
    for a in range(0, 360, 45):
        rad = math.radians(a)
        x1 = int(23 + math.cos(rad) * 5)
        y1 = int(17 + math.sin(rad) * 5)
        x2 = int(23 + math.cos(rad) * 13)
        y2 = int(17 + math.sin(rad) * 13)
        d.line([(x1, y1), (x2, y2)], fill=(70, 62, 54, 255))
    # Glowing core eye
    draw_glow_dot(d, 22, 17, 3, (255, 240, 170), (255, 100, 30))
    # Head cowl
    d.polygon([(8, 14), (16, 12), (16, 28), (9, 27)], fill=(90, 106, 128, 255))
    d.rectangle([10, 17, 13, 20], fill=(70, 235, 255, 255))
    save_img(px_outline(img), "enemy_nautilus.png")


def make_enemy_manta():
    w, h = 54, 38
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Long whip tail (right)
    d.line([(36, 19), (52, 19)], fill=(120, 136, 158, 255), width=2)
    d.rectangle([48, 17, 52, 21], fill=(255, 110, 40, 255))
    # Swept mechanical manta wings
    d.polygon([(6, 19), (24, 2), (36, 4), (32, 19), (36, 34), (24, 36)], fill=(124, 142, 168, 255))
    d.polygon([(10, 19), (24, 5), (32, 6), (27, 19)], fill=(192, 210, 232, 255))
    d.polygon([(10, 19), (24, 33), (32, 32), (27, 19)], fill=(72, 86, 108, 255))
    # Wingtip plasma pods
    d.rectangle([23, 2, 30, 5], fill=(60, 235, 255, 255))
    d.rectangle([23, 33, 30, 36], fill=(60, 235, 255, 255))
    # Central armored spine + twin cephalic horns
    d.polygon([(2, 13), (12, 15), (12, 17), (3, 15)], fill=(180, 196, 214, 255))
    d.polygon([(2, 25), (12, 23), (12, 21), (3, 23)], fill=(140, 156, 176, 255))
    d.ellipse([11, 14, 35, 24], fill=(88, 102, 124, 255))
    d.line([(15, 19), (33, 19)], fill=(70, 235, 255, 255), width=2)
    draw_glow_dot(d, 15, 19, 2, (255, 235, 140), (255, 90, 25))
    save_img(px_outline(img), "enemy_manta.png")


def make_enemy_jelly():
    w, h = 36, 42
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Mechanical bio-tentacles trailing down/right
    for tx, ph in [(10, 0), (15, 1), (21, 2), (26, 0)]:
        pts = [(tx, 21), (tx + (2 if ph else -2), 28), (tx - 1, 35), (tx + 2, 40)]
        d.line(pts, fill=(90, 215, 245, 220), width=2)
    # Translucent bioluminescent bell + metallic rim
    d.pieslice([4, 3, 32, 31], 180, 360, fill=(135, 78, 195, 235))
    d.pieslice([8, 6, 28, 26], 180, 360, fill=(195, 130, 255, 235))
    d.rectangle([5, 17, 31, 22], fill=(145, 158, 178, 255))
    for rx in range(7, 30, 4):
        d.point((rx, 19), fill=(70, 240, 255, 255))
    draw_glow_dot(d, 18, 13, 3, (255, 245, 190), (255, 100, 210))
    save_img(px_outline(img), "enemy_jelly.png")


def make_midboss_hammerhead():
    w, h = 104, 62
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Articulated tail fin
    d.polygon([(78, 31), (101, 10), (94, 31), (101, 52)], fill=(120, 136, 158, 255))
    d.polygon([(84, 31), (98, 16), (92, 31)], fill=(185, 200, 218, 255))
    # Dorsal & pectoral armored fins
    d.polygon([(36, 15), (58, 2), (66, 16)], fill=(148, 164, 184, 255))
    d.polygon([(40, 45), (60, 58), (68, 45)], fill=(96, 110, 130, 255))
    # Main shark hull
    d.polygon([
        (6, 27), (16, 16), (48, 14), (82, 23), (84, 39),
        (48, 48), (16, 46), (8, 36)
    ], fill=(132, 146, 168, 255))
    d.polygon([(14, 18), (48, 16), (78, 24), (78, 30), (14, 28)], fill=(194, 208, 226, 255))
    d.polygon([(14, 34), (78, 34), (78, 39), (48, 46), (14, 44)], fill=(70, 82, 100, 255))
    # Hammerhead cephalofoil front blade + glowing optic
    d.polygon([(2, 12), (16, 15), (16, 47), (2, 50), (6, 31)], fill=(164, 178, 198, 255))
    draw_glow_dot(d, 7, 17, 2, (255, 235, 130), (255, 90, 20))
    draw_glow_dot(d, 7, 45, 2, (255, 235, 130), (255, 90, 20))
    # Glowing cyan gill ribs & mechanical pipes
    for gx in [28, 34, 40, 46, 52]:
        d.line([(gx, 20), (gx, 42)], fill=(44, 52, 68, 255), width=2)
        d.line([(gx + 2, 22), (gx + 2, 31)], fill=(65, 230, 255, 255), width=2)
    # Bronze exhaust conduits
    d.line([(56, 25), (72, 25)], fill=(195, 112, 58, 255), width=3)
    d.line([(56, 37), (72, 37)], fill=(160, 88, 44, 255), width=3)
    # Capturable glowing control sphere on dorsal ridge (Darius Gaiden signature!)
    draw_glow_dot(d, 46, 12, 4, (255, 255, 220), (255, 70, 180))
    save_img(px_outline(img), "midboss_hammerhead.png")


# ---------------------------------------------------------------------------
# 3. GIANT BIOMECHANICAL FISH BOSSES (Concept-faithful Metallic Bio-Battleship + 2 more!)
# ---------------------------------------------------------------------------
def make_boss_coelacanth():
    """Zone A Boss: METALLIC BIO-BATTLESHIP (directly inspired by concept.jpg!)"""
    w, h = 236, 146
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Caudal (tail) mechanical fin on far right
    d.polygon([(192, 68), (233, 30), (222, 62), (234, 74), (222, 86), (232, 118), (192, 82)], fill=(112, 126, 144, 255))
    d.polygon([(198, 66), (226, 38), (218, 64)], fill=(176, 192, 210, 255))
    for fy in [44, 56, 74, 92, 104]:
        d.line([(198, 74), (226, fy)], fill=(48, 56, 72, 255), width=2)

    # Large spiny dorsal fin (matching concept.jpg)
    d.polygon([(98, 34), (154, 4), (176, 16), (178, 38)], fill=(128, 142, 162, 255))
    d.polygon([(110, 32), (154, 8), (168, 18), (156, 34)], fill=(184, 198, 216, 255))
    for sx, sy in [(132, 16), (148, 10), (162, 14), (172, 22)]:
        d.line([(128, 36), (sx, sy)], fill=(52, 62, 78, 255), width=2)
        d.line([(sx - 2, sy + 4), (sx - 6, sy + 12)], fill=(75, 225, 255, 255), width=2)

    # Rear secondary dorsal fin
    d.polygon([(180, 36), (214, 16), (218, 44)], fill=(118, 132, 152, 255))
    d.line([(190, 38), (211, 22)], fill=(80, 225, 255, 255), width=2)

    # Heavy ventral/pectoral armored fin (bottom)
    d.polygon([(98, 104), (146, 140), (174, 132), (156, 104)], fill=(104, 118, 138, 255))
    d.polygon([(110, 106), (146, 134), (164, 128), (144, 106)], fill=(154, 168, 188, 255))
    d.line([(122, 114), (150, 130)], fill=(70, 225, 255, 255), width=2)
    d.line([(134, 112), (162, 124)], fill=(50, 58, 74, 255), width=2)

    # Massive armored battleship body hull
    hull_pts = [
        (14, 58), (38, 36), (86, 26), (152, 28), (200, 48),
        (214, 72), (200, 98), (150, 116), (84, 116), (34, 104), (12, 86)
    ]
    d.polygon(hull_pts, fill=(122, 134, 152, 255))

    # Top metallic highlight plating
    d.polygon([
        (20, 54), (42, 38), (88, 29), (150, 31), (194, 50),
        (194, 62), (146, 54), (84, 52), (34, 58)
    ], fill=(188, 200, 216, 255))

    # Underbelly deep shadow armor
    d.polygon([
        (22, 92), (84, 114), (150, 114), (196, 96),
        (196, 84), (148, 96), (84, 96), (30, 84)
    ], fill=(64, 74, 90, 255))

    # Dark mechanical interior bay / mouth cavity (left)
    d.polygon([(8, 64), (48, 68), (52, 88), (16, 94), (6, 84)], fill=(22, 24, 36, 255))
    # Glowing cyan plasma throat inside jaw (like concept.jpg!)
    d.polygon([(14, 70), (42, 72), (42, 84), (16, 86)], fill=(40, 165, 225, 255))
    d.polygon([(20, 74), (38, 75), (38, 81), (20, 82)], fill=(175, 245, 255, 255))

    # Lower armored jaw plate
    d.polygon([(8, 86), (48, 88), (58, 102), (26, 104), (10, 95)], fill=(142, 154, 172, 255))
    d.polygon([(12, 93), (48, 95), (54, 102), (26, 103)], fill=(80, 90, 106, 255))

    # Razor metallic teeth (upper & lower jaw!)
    for tx in range(12, 46, 6):
        d.polygon([(tx, 65), (tx + 5, 65), (tx + 2, 74)], fill=(225, 240, 250, 255))
        d.polygon([(tx + 1, 88), (tx + 6, 88), (tx + 3, 79)], fill=(205, 224, 240, 255))

    # Segmented armored head cowl + rivets
    d.line([(62, 30), (54, 110)], fill=(36, 42, 56, 255), width=3)
    d.line([(92, 28), (88, 114)], fill=(36, 42, 56, 255), width=3)
    d.line([(132, 29), (130, 114)], fill=(36, 42, 56, 255), width=3)
    d.line([(168, 36), (166, 108)], fill=(36, 42, 56, 255), width=3)

    # Iconic glowing cyan rib vents along upper flank (matching concept.jpg!)
    d.rectangle([98, 40, 146, 54], fill=(24, 34, 52, 255), outline=(60, 72, 92, 255))
    for vx in range(102, 144, 7):
        d.polygon([(vx, 42), (vx + 4, 42), (vx + 2, 52), (vx - 2, 52)], fill=(70, 225, 255, 255))
        d.line([(vx + 1, 43), (vx, 50)], fill=(210, 250, 255, 255))

    # Central battleship reactor core + bronze/copper biomechanical pipes (matching concept.jpg!)
    d.rectangle([86, 60, 162, 88], fill=(42, 48, 62, 255), outline=(170, 184, 202, 255))
    # Copper ribbed cables
    for py in [64, 72, 80]:
        d.line([(62, py), (186, py)], fill=(185, 105, 52, 255), width=4)
        for rx in range(66, 184, 8):
            d.line([(rx, py - 2), (rx, py + 2)], fill=(96, 48, 24, 255))
    # Exhaust stacks on mid-upper hull
    for ex, ey in [(144, 54), (158, 50), (172, 54)]:
        d.polygon([(ex, ey + 14), (ex + 8, ey), (ex + 14, ey + 4), (ex + 6, ey + 18)], fill=(166, 178, 194, 255))
        d.ellipse([ex + 7, ey - 1, ex + 14, ey + 5], fill=(255, 145, 45, 255))
    # Glowing orange stern reactor vent
    d.rectangle([176, 68, 196, 78], fill=(255, 120, 30, 255))
    d.rectangle([180, 71, 192, 75], fill=(255, 235, 140, 255))

    # Rivets across armor plates
    for rx, ry in [(34, 48), (48, 42), (72, 36), (72, 102), (108, 34), (108, 104), (144, 34), (144, 104), (178, 46), (178, 96)]:
        d.rectangle([rx, ry, rx + 2, ry + 2], fill=(228, 238, 248, 255))
        d.point((rx + 2, ry + 2), fill=(42, 48, 62, 255))

    # Fierce glowing orange-red eye (matching concept.jpg!)
    d.ellipse([34, 46, 54, 62], fill=(38, 32, 44, 255), outline=(185, 198, 214, 255))
    draw_glow_dot(d, 44, 54, 6, (255, 235, 120), (245, 68, 18))

    # Forehead sensor lamp
    draw_glow_dot(d, 64, 42, 3, (255, 240, 170), (255, 130, 30))

    save_img(px_outline(img), "boss_coelacanth.png")


def make_boss_leviathan():
    """Zone B/E Boss: CRIMSON LEVIATHAN (Armored Cyber-Angler / Shark Battleship)"""
    w, h = 236, 136
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Crescent scythe tail fin
    d.polygon([(188, 66), (233, 18), (218, 66), (233, 118)], fill=(150, 44, 56, 255))
    d.polygon([(194, 66), (225, 30), (214, 66)], fill=(215, 78, 86, 255))

    # Swept shark dorsal blade + ventral fin
    d.polygon([(82, 32), (146, 4), (154, 34)], fill=(176, 52, 64, 255))
    d.polygon([(94, 32), (144, 10), (146, 32)], fill=(228, 104, 108, 255))
    d.polygon([(90, 98), (138, 130), (154, 98)], fill=(112, 34, 46, 255))

    # Sleek armored crimson-titanium shark body
    d.polygon([
        (10, 62), (46, 34), (118, 26), (196, 52), (206, 68),
        (196, 86), (120, 108), (48, 102), (14, 82)
    ], fill=(154, 48, 60, 255))
    d.polygon([(18, 58), (50, 37), (118, 29), (190, 54), (190, 64), (48, 62)], fill=(214, 86, 94, 255))
    d.polygon([(22, 82), (52, 100), (120, 105), (190, 84), (190, 74), (48, 78)], fill=(84, 30, 44, 255))

    # Bioluminescent angler lure stalk curving out in front!
    d.arc([4, 6, 72, 60], 180, 320, fill=(185, 198, 214, 255), width=3)
    draw_glow_dot(d, 14, 26, 6, (220, 255, 255), (40, 225, 255))

    # Snarling jaw + teeth
    d.polygon([(12, 68), (56, 70), (54, 88), (16, 86)], fill=(24, 16, 28, 255))
    for tx in range(16, 52, 6):
        d.polygon([(tx, 69), (tx + 4, 69), (tx + 2, 77)], fill=(245, 245, 255, 255))
        d.polygon([(tx + 1, 87), (tx + 5, 87), (tx + 3, 79)], fill=(215, 225, 240, 255))

    # Armored steel collar + glowing cyan shark gill slits
    d.polygon([(62, 33), (84, 31), (80, 102), (60, 100)], fill=(120, 132, 152, 255))
    for gx in [92, 102, 112, 122, 132]:
        d.line([(gx, 46), (gx - 4, 84)], fill=(32, 22, 36, 255), width=4)
        d.line([(gx, 48), (gx - 3, 82)], fill=(65, 235, 255, 255), width=2)

    # Spine reactor core
    d.rectangle([142, 54, 182, 80], fill=(46, 52, 68, 255), outline=(215, 224, 238, 255))
    draw_glow_dot(d, 162, 67, 7, (255, 245, 180), (255, 110, 30))

    # Predator yellow-cyan eye
    draw_glow_dot(d, 44, 54, 5, (255, 255, 160), (255, 160, 20))
    save_img(px_outline(img), "boss_leviathan.png")


def make_boss_kraken():
    """Zone C/D/F Boss: ABYSSAL NAUTILUS (Colossal Biomechanical Ammonite-Kraken)"""
    w, h = 224, 152
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Articulated biomechanical tentacles reaching LEFT (5 heavy armored arms)
    tentacle_ys = [36, 56, 76, 98, 118]
    for idx, ty in enumerate(tentacle_ys):
        amp = (idx - 2) * 8
        pts = [(8, ty + amp // 2), (34, ty - 4), (62, ty + 4), (92, 76 + (idx - 2) * 14)]
        d.line(pts, fill=(96, 112, 136, 255), width=9)
        d.line(pts, fill=(158, 174, 198, 255), width=4)
        for seg in range(3):
            sx = int(14 + seg * 24)
            sy = int(ty + (seg % 2) * 3 - 1)
            d.rectangle([sx, sy, sx + 5, sy + 4], fill=(70, 235, 255, 255))
        draw_glow_dot(d, 10, ty + amp // 2, 3, (255, 240, 170), (255, 90, 40))

    # Colossal golden-bronze & titanium spiral nautilus shell (right)
    d.ellipse([78, 8, 220, 144], fill=(138, 118, 84, 255), outline=(44, 38, 30, 255))
    d.ellipse([86, 14, 212, 136], fill=(198, 174, 126, 255))
    d.ellipse([102, 28, 196, 120], fill=(112, 98, 76, 255))
    d.ellipse([120, 46, 180, 104], fill=(54, 62, 82, 255))
    # Armored spiral chamber ribs + cyan energy conduits
    for deg in range(0, 360, 30):
        rad = math.radians(deg)
        x1 = int(150 + math.cos(rad) * 26)
        y1 = int(75 + math.sin(rad) * 26)
        x2 = int(150 + math.cos(rad) * 66)
        y2 = int(75 + math.sin(rad) * 64)
        d.line([(x1, y1), (x2, y2)], fill=(52, 46, 38, 255), width=3)
        mx = int(150 + math.cos(rad) * 48)
        my = int(75 + math.sin(rad) * 46)
        d.rectangle([mx - 2, my - 2, mx + 2, my + 2], fill=(75, 230, 255, 255))

    # Central glowing singularity eye inside the spiral
    draw_glow_dot(d, 150, 75, 14, (255, 245, 195), (255, 65, 175))

    # Armored head shield plate + twin plasma cannons
    d.polygon([(66, 40), (110, 34), (114, 118), (66, 112), (56, 76)], fill=(124, 138, 160, 255))
    d.polygon([(70, 44), (104, 40), (104, 72), (62, 72)], fill=(182, 196, 216, 255))
    draw_glow_dot(d, 82, 62, 6, (255, 235, 120), (255, 80, 20))
    draw_glow_dot(d, 82, 90, 5, (200, 255, 255), (50, 220, 255))

    save_img(px_outline(img), "boss_kraken.png")


def make_boss_turret():
    """Destructible swivel turret mounted on boss fins/hull."""
    w, h = 26, 16
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 6, 12, 10], fill=(195, 208, 224, 255))
    d.rectangle([0, 7, 4, 9], fill=(255, 165, 60, 255))
    d.ellipse([9, 2, 24, 14], fill=(134, 148, 168, 255))
    d.ellipse([12, 4, 21, 11], fill=(196, 208, 226, 255))
    d.rectangle([14, 6, 17, 9], fill=(70, 235, 255, 255))
    save_img(px_outline(img), "boss_turret.png")


# ---------------------------------------------------------------------------
# 4. POWERUP ORBS & MISSILES
# ---------------------------------------------------------------------------
def make_orbs_and_missile():
    orbs = [
        ("orb_red.png", (255, 90, 75), (175, 24, 28), "S"),
        ("orb_green.png", (90, 255, 130), (22, 145, 58), "B"),
        ("orb_blue.png", (95, 225, 255), (25, 105, 195), "A"),
        ("orb_gold.png", (255, 235, 100), (205, 130, 18), "*"),
    ]
    for fname, hi, lo, sym in orbs:
        img = Image.new("RGBA", (20, 20), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        d.ellipse([2, 2, 17, 17], fill=lo + (255,), outline=(245, 250, 255, 255))
        d.ellipse([4, 4, 15, 15], fill=hi + (255,))
        d.ellipse([5, 5, 9, 9], fill=(255, 255, 255, 230))
        # Tiny iconic pixel letter/glyph in center
        if sym == "S":
            d.line([(8, 7), (12, 7), (8, 10), (12, 10), (12, 13), (8, 13)], fill=(30, 12, 18, 255))
        elif sym == "B":
            d.rectangle([8, 7, 12, 13], outline=(10, 35, 18, 255))
            d.line([(8, 10), (12, 10)], fill=(10, 35, 18, 255))
        elif sym == "A":
            d.line([(8, 13), (10, 7), (12, 13)], fill=(12, 24, 52, 255))
            d.line([(9, 11), (11, 11)], fill=(12, 24, 52, 255))
        else:
            d.line([(10, 6), (10, 14)], fill=(60, 30, 5, 255))
            d.line([(6, 10), (14, 10)], fill=(60, 30, 5, 255))
        save_img(px_outline(img), fname)

    # White/red arcing missile (matching concept.jpg!)
    m = Image.new("RGBA", (18, 9), (0, 0, 0, 0))
    dm = ImageDraw.Draw(m)
    dm.polygon([(2, 2), (5, 4), (2, 7)], fill=(220, 52, 42, 255))
    dm.rectangle([4, 3, 13, 6], fill=(235, 242, 250, 255))
    dm.polygon([(13, 3), (17, 4), (17, 5), (13, 6)], fill=(230, 56, 44, 255))
    dm.point((1, 4), fill=(255, 215, 90, 255))
    save_img(px_outline(m), "missile.png")


# ---------------------------------------------------------------------------
# 5. PARALLAX BACKGROUND ASSETS (Neutral-toned for Darius color cycling!)
# ---------------------------------------------------------------------------
def make_backgrounds():
    # A. Giant Ringed Planet (grayscale/warm-neutral so modulate shifts it cleanly!)
    pw, ph = 220, 176
    p = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    arr = np.zeros((ph, pw, 4), dtype=np.uint8)
    cx, cy, R = 104, 88, 56
    # Back half of rings
    for y in range(ph):
        for x in range(pw):
            dx = x - cx
            dy = y - cy
            # Rotated ellipse for Saturn ring
            ang = -0.34
            rx = dx * math.cos(ang) - dy * math.sin(ang)
            ry = dx * math.sin(ang) + dy * math.cos(ang)
            ring_r = math.sqrt((rx / 102.0) ** 2 + (ry / 22.0) ** 2)
            if 0.68 <= ring_r <= 1.0 and ry < 0:
                band = 0.65 + 0.35 * math.sin(ring_r * 42.0)
                if 0.81 <= ring_r <= 0.85:
                    band *= 0.25  # Cassini division
                v = int(215 * band)
                arr[y, x] = (v, int(v * 0.94), int(v * 0.98), int(190 * band))
    # Planet sphere with bands + crescent shadow
    for y in range(ph):
        for x in range(pw):
            dx = x - cx
            dy = y - cy
            d2 = dx * dx + dy * dy
            if d2 <= R * R:
                nx = dx / R
                ny = dy / R
                nz = math.sqrt(max(0.0, 1.0 - nx * nx - ny * ny))
                # Light from top-left
                lit = max(0.08, nx * -0.55 + ny * -0.45 + nz * 0.72)
                bands = 0.85 + 0.15 * math.sin(ny * 14.0 + math.sin(nx * 5.0) * 0.6)
                v = int(min(255, 240 * lit * bands))
                arr[y, x] = (v, int(v * 0.92), int(v * 0.96), 255)
    # Front half of rings
    for y in range(ph):
        for x in range(pw):
            dx = x - cx
            dy = y - cy
            ang = -0.34
            rx = dx * math.cos(ang) - dy * math.sin(ang)
            ry = dx * math.sin(ang) + dy * math.cos(ang)
            ring_r = math.sqrt((rx / 102.0) ** 2 + (ry / 22.0) ** 2)
            if 0.68 <= ring_r <= 1.0 and ry >= 0:
                band = 0.72 + 0.28 * math.sin(ring_r * 42.0)
                if 0.81 <= ring_r <= 0.85:
                    band *= 0.2
                v = int(235 * band)
                arr[y, x] = (v, int(v * 0.95), int(v * 0.98), int(225 * band))
    p = Image.fromarray(arr, "RGBA")
    save_img(p, "bg_planet.png")

    # B. Drifting derelict space hulk (sky silhouette)
    sw, sh = 128, 72
    s = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    ds = ImageDraw.Draw(s)
    ds.polygon([(12, 58), (48, 12), (96, 16), (112, 34), (66, 62), (24, 66)], fill=(125, 130, 148, 235))
    ds.polygon([(22, 52), (52, 18), (90, 22), (62, 54)], fill=(170, 174, 192, 235))
    # Broken hull struts & cavities
    ds.polygon([(46, 32), (68, 26), (74, 40), (50, 44)], fill=(58, 62, 78, 240))
    ds.line([(6, 64), (36, 46)], fill=(150, 155, 172, 220), width=3)
    ds.line([(86, 18), (118, 6)], fill=(140, 146, 164, 210), width=2)
    ds.line([(78, 52), (108, 64)], fill=(120, 125, 144, 200), width=2)
    save_img(s, "bg_wreck_sky.png")

    # C. Tileable alien storm clouds (320x110, seamless horizontally!)
    cw, ch = 320, 110
    carr = np.zeros((ch, cw, 4), dtype=np.uint8)
    blobs = [
        (30, 74, 46, 26), (78, 64, 54, 34), (132, 78, 48, 28),
        (190, 60, 60, 38), (248, 72, 52, 30), (296, 68, 44, 28),
        (106, 52, 38, 24), (222, 48, 42, 26), (160, 86, 64, 24),
    ]
    bayer = np.array([[0, 2], [3, 1]], dtype=np.float32) / 4.0
    for y in range(ch):
        for x in range(cw):
            val = 0.0
            top_lit = 0.0
            for bx, by, rx, ry in blobs:
                dx = min(abs(x - bx), cw - abs(x - bx))
                dy = y - by
                dist = (dx / rx) ** 2 + (dy / ry) ** 2
                if dist < 1.0:
                    wgt = 1.0 - dist
                    if wgt > val:
                        val = wgt
                        top_lit = max(0.0, min(1.0, 0.55 - dy / (ry * 1.4)))
            if val > 0.14:
                shade = 0.35 + 0.65 * top_lit
                q = int((shade + bayer[y % 2, x % 2] * 0.12) * 4) / 4.0
                v = int(min(255, max(75, q * 245)))
                a = int(min(220, (val - 0.14) * 380))
                carr[y, x] = (v, v, v, a)
    save_img(Image.fromarray(carr, "RGBA"), "bg_clouds.png")

    # D. Sunken biomechanical battleship ruin jutting out of the ocean (matching concept.jpg!)
    rw, rh = 136, 92
    r = Image.new("RGBA", (rw, rh), (0, 0, 0, 0))
    dr = ImageDraw.Draw(r)
    dr.polygon([(14, 88), (22, 24), (44, 10), (74, 46), (118, 88)], fill=(116, 124, 142, 255))
    dr.polygon([(24, 86), (28, 30), (44, 16), (62, 46), (86, 86)], fill=(176, 184, 200, 255))
    # Antenna spires & crooked girders
    dr.line([(26, 28), (10, 4)], fill=(190, 198, 214, 255), width=2)
    dr.line([(40, 18), (32, 2)], fill=(190, 198, 214, 255), width=2)
    dr.line([(68, 54), (116, 44), (128, 72)], fill=(140, 148, 166, 255), width=4)
    # Dark portholes & ocean foam at base
    for px, py in [(34, 42), (42, 54), (50, 66), (62, 72)]:
        dr.rectangle([px, py, px + 5, py + 6], fill=(42, 48, 64, 255))
    for fx in range(8, 128, 6):
        dr.rectangle([fx, 84 + (fx % 4), fx + 5, 90], fill=(235, 244, 255, 210))
    save_img(px_outline(r, (24, 28, 42, 255)), "bg_ocean_ruin.png")

    # E. Seamless alien ocean wave texture (320x120) for raster-strip parallax scrolling!
    ow, oh = 320, 120
    oarr = np.zeros((oh, ow, 4), dtype=np.uint8)
    for y in range(oh):
        t = y / float(oh)  # 0 = horizon, 1 = foreground
        freq = 1.0 + (1.0 - t) * 4.0
        for x in range(ow):
            nx = x / float(ow) * math.tau
            w1 = math.sin(nx * 4.0 + y * 0.25 * freq)
            w2 = math.sin(nx * 9.0 - y * 0.42) * 0.5
            w3 = math.sin(nx * 17.0 + y * 0.7) * 0.25
            crest = (w1 + w2 + w3) * 0.5 + 0.5
            # Horizon shimmer + foreground dark troughs & bright crests
            base = 0.34 + 0.42 * (1.0 - t)
            if crest > 0.76 - 0.12 * (1.0 - t):
                lum = min(1.0, base + 0.55)
            elif crest > 0.52:
                lum = base + 0.18
            else:
                lum = base * 0.65
            v = int(min(255, max(25, lum * 255)))
            oarr[y, x] = (v, v, v, 255)
    save_img(Image.fromarray(oarr, "RGBA"), "bg_ocean.png")


# ---------------------------------------------------------------------------
# 6. RETRO SYNTHESIZED AUDIO (22050 Hz Mono 16-bit WAV — Zuntata & Arcade SFX!)
# ---------------------------------------------------------------------------
SR = 22050


def save_wav(samples: np.ndarray, name: str):
    samples = np.clip(samples, -1.0, 1.0)
    pcm = (samples * 32767.0).astype(np.int16)
    path = os.path.join(AUDIO_DIR, name)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def make_sfx():
    # 1. Vulcan/Shot
    t = np.linspace(0, 0.085, int(SR * 0.085), endpoint=False)
    freq = 920 * np.exp(-t * 28.0) + 180
    phase = 2 * np.pi * np.cumsum(freq) / SR
    sig = np.sign(np.sin(phase)) * np.exp(-t * 32.0) * 0.45
    save_wav(sig, "sfx_shot.wav")

    # 2. Laser
    t = np.linspace(0, 0.13, int(SR * 0.13), endpoint=False)
    freq = 1480 * np.exp(-t * 18.0) + 280
    phase = 2 * np.pi * np.cumsum(freq) / SR
    sig = (0.6 * np.sin(phase) + 0.4 * np.sin(2.5 * phase)) * np.exp(-t * 20.0) * 0.48
    save_wav(sig, "sfx_laser.wav")

    # 3. Darius Twin Wave (distinctive shimmering FM sweep!)
    t = np.linspace(0, 0.16, int(SR * 0.16), endpoint=False)
    f0 = 620 + 260 * np.sin(2 * np.pi * 38 * t) * np.exp(-t * 8)
    phase = 2 * np.pi * np.cumsum(f0) / SR
    sig = np.sin(phase + 1.4 * np.sin(2.0 * phase)) * np.exp(-t * 14.0) * 0.48
    save_wav(sig, "sfx_wave.wav")

    # 4. Missile launch
    t = np.linspace(0, 0.14, int(SR * 0.14), endpoint=False)
    rng = np.random.default_rng(42)
    noise = rng.uniform(-1, 1, len(t))
    sig = (noise * 0.5 + np.sin(2 * np.pi * 240 * t) * 0.3) * np.exp(-t * 18.0) * 0.42
    save_wav(sig, "sfx_missile.wav")

    # 5. Metallic Hit
    t = np.linspace(0, 0.06, int(SR * 0.06), endpoint=False)
    sig = (np.sin(2 * np.pi * 1120 * t) + np.sin(2 * np.pi * 1690 * t)) * 0.28 * np.exp(-t * 48.0)
    save_wav(sig, "sfx_hit.wav")

    # 6. Small explosion
    t = np.linspace(0, 0.24, int(SR * 0.24), endpoint=False)
    rng = np.random.default_rng(7)
    noise = rng.uniform(-1, 1, len(t))
    # Simple lowpass via cumulative moving average
    lp = np.convolve(noise, np.ones(9) / 9.0, mode="same")
    boom = np.sin(2 * np.pi * np.cumsum(140 * np.exp(-t * 8.0) + 35) / SR)
    sig = (lp * 0.65 + boom * 0.5) * np.exp(-t * 11.0) * 0.72
    save_wav(sig, "sfx_explode_small.wav")

    # 7. Big boss explosion
    t = np.linspace(0, 0.75, int(SR * 0.75), endpoint=False)
    rng = np.random.default_rng(99)
    noise = rng.uniform(-1, 1, len(t))
    lp = np.convolve(noise, np.ones(17) / 17.0, mode="same")
    sub = np.sin(2 * np.pi * np.cumsum(110 * np.exp(-t * 3.5) + 28) / SR)
    sig = (lp * 0.75 + sub * 0.6) * np.exp(-t * 3.6) * 0.85
    save_wav(sig, "sfx_explode_big.wav")

    # 8. Powerup orb chime (classic ascending FM arpeggio!)
    notes = [523.25, 659.25, 783.99, 1046.5]
    chunks = []
    for n in notes:
        tn = np.linspace(0, 0.065, int(SR * 0.065), endpoint=False)
        chunks.append((np.sin(2 * np.pi * n * tn) + 0.35 * np.sin(4 * np.pi * n * tn)) * np.exp(-tn * 14.0) * 0.45)
    save_wav(np.concatenate(chunks), "sfx_powerup.wav")

    # 9. Shield absorb
    t = np.linspace(0, 0.18, int(SR * 0.18), endpoint=False)
    freq = 440 + 480 * np.sin(2 * np.pi * 24 * t)
    sig = np.sin(2 * np.pi * np.cumsum(freq) / SR) * np.exp(-t * 14.0) * 0.55
    save_wav(sig, "sfx_shield_hit.wav")

    # 10. Black Hole Bomb (deep gravity warp + cosmic implode!)
    t = np.linspace(0, 1.35, int(SR * 1.35), endpoint=False)
    f = 420 * np.exp(-t * 2.1) + 48 + 90 * np.sin(2 * np.pi * 9 * t)
    ph = 2 * np.pi * np.cumsum(f) / SR
    rng = np.random.default_rng(123)
    whoosh = np.convolve(rng.uniform(-1, 1, len(t)), np.ones(13) / 13.0, mode="same")
    env = np.minimum(1.0, t / 0.12) * np.exp(-np.maximum(0, t - 0.5) * 2.4)
    sig = (0.65 * np.sin(ph + 1.5 * np.sin(0.5 * ph)) + 0.45 * whoosh) * env * 0.82
    save_wav(sig, "sfx_blackhole.wav")

    # 11. Iconic Darius WARNING Klaxon Siren!
    t = np.linspace(0, 0.9, int(SR * 0.9), endpoint=False)
    cyc = (t % 0.45) / 0.45
    freq = 360 + 540 * np.sin(np.pi * cyc)
    ph = 2 * np.pi * np.cumsum(freq) / SR
    sig = (0.55 * np.sign(np.sin(ph)) + 0.45 * np.sin(ph)) * 0.52
    save_wav(sig, "sfx_warning.wav")

    # 12. Player death
    t = np.linspace(0, 0.55, int(SR * 0.55), endpoint=False)
    rng = np.random.default_rng(55)
    lp = np.convolve(rng.uniform(-1, 1, len(t)), np.ones(11) / 11.0, mode="same")
    f = 520 * np.exp(-t * 5.0) + 55
    sig = (lp * 0.55 + np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.5) * np.exp(-t * 4.5) * 0.78
    save_wav(sig, "sfx_player_die.wav")

    # 13. Zone Clear fanfare
    fanfare = [523.25, 659.25, 783.99, 1046.5, 987.77, 1046.5]
    durs = [0.11, 0.11, 0.11, 0.22, 0.11, 0.36]
    parts = []
    for f, dur in zip(fanfare, durs):
        tn = np.linspace(0, dur, int(SR * dur), endpoint=False)
        parts.append((np.sin(2 * np.pi * f * tn) + 0.4 * np.sin(2 * np.pi * f * 2 * tn)) * np.exp(-tn * 4.5) * 0.45)
    save_wav(np.concatenate(parts), "sfx_zone_clear.wav")


def midi_to_hz(m):
    return 440.0 * (2.0 ** ((m - 69) / 12.0))


def synth_loop(bpm, steps, bass_seq, lead_seq, arp_seq, name, intense=False):
    step_dur = 60.0 / bpm / 4.0  # 16th notes
    total_samples = int(round(steps * step_dur * SR))
    buf = np.zeros(total_samples, dtype=np.float64)
    rng = np.random.default_rng(2026)

    for i in range(steps):
        s0 = int(round(i * step_dur * SR))
        s1 = int(round((i + 1) * step_dur * SR))
        n = s1 - s0
        if n <= 0:
            continue
        t = np.arange(n) / float(SR)

        # Driving synth bass
        bn = bass_seq[i % len(bass_seq)]
        if bn > 0:
            fb = midi_to_hz(bn)
            ph = 2 * np.pi * fb * t
            bass = (0.55 * np.sin(ph + 1.2 * np.sin(ph)) + 0.25 * np.sign(np.sin(ph))) * np.exp(-t * 9.5)
            buf[s0:s1] += bass * (0.34 if intense else 0.28)

        # Ethereal Zuntata FM lead
        ln = lead_seq[i % len(lead_seq)]
        if ln > 0:
            fl = midi_to_hz(ln)
            vib = 1.0 + 0.008 * np.sin(2 * np.pi * 6.0 * t)
            ph = 2 * np.pi * fl * vib * t
            lead = np.sin(ph + (2.0 if intense else 1.1) * np.sin(2.0 * ph)) * np.exp(-t * 5.2)
            buf[s0:s1] += lead * 0.24

        # Shimmering cosmic arpeggio
        an = arp_seq[i % len(arp_seq)]
        if an > 0:
            fa = midi_to_hz(an)
            arp = np.sin(2 * np.pi * fa * t) * np.exp(-t * 15.0)
            buf[s0:s1] += arp * 0.14

        # Percussion (kick on 0,4,8,12; snare on 4,12; hat on odd 16ths)
        if i % 4 == 0:
            kf = 125 * np.exp(-t * 36.0) + 42
            kick = np.sin(2 * np.pi * np.cumsum(kf) / SR) * np.exp(-t * 22.0)
            buf[s0:s1] += kick * 0.34
        if i % 8 == 4:
            sn = rng.uniform(-1, 1, n) * np.exp(-t * 28.0)
            buf[s0:s1] += sn * (0.24 if intense else 0.16)
        elif i % 2 == 1:
            hh = rng.uniform(-1, 1, n) * np.exp(-t * 68.0)
            buf[s0:s1] += hh * 0.08

    # Gentle crossfade at loop seam so it loops click-free
    fade = min(400, total_samples // 20)
    ramp = np.linspace(0.0, 1.0, fade)
    buf[:fade] *= ramp
    buf[-fade:] *= ramp[::-1]
    buf *= 0.85 / max(1e-6, np.max(np.abs(buf)))
    save_wav(buf, name)


def make_music():
    # Title: atmospheric mysterious space-ocean pulse (D minor)
    synth_loop(
        bpm=112,
        steps=64,
        bass_seq=[38, 0, 38, 0, 41, 0, 45, 0, 36, 0, 36, 0, 40, 0, 43, 0],
        lead_seq=[62, 0, 0, 65, 69, 0, 67, 0, 65, 0, 64, 0, 62, 0, 57, 0,
                  62, 0, 0, 65, 72, 0, 70, 0, 69, 0, 67, 0, 64, 0, 0, 0],
        arp_seq=[74, 77, 81, 77, 72, 76, 79, 76],
        name="bgm_title.wav",
        intense=False,
    )

    # Stage: Driving Darius Gaiden-style cosmic voyage (E minor / Phrygian tint)
    synth_loop(
        bpm=134,
        steps=128,
        bass_seq=[40, 40, 52, 40, 40, 40, 50, 40, 38, 38, 50, 38, 36, 36, 48, 39],
        lead_seq=[
            64, 0, 67, 0, 71, 0, 69, 67, 66, 0, 64, 0, 62, 0, 59, 0,
            64, 0, 67, 0, 74, 0, 72, 71, 69, 0, 67, 0, 66, 0, 0, 0,
            76, 0, 74, 0, 71, 0, 69, 0, 67, 0, 69, 0, 71, 0, 64, 0,
            62, 0, 64, 0, 67, 0, 66, 0, 64, 0, 0, 0, 59, 0, 62, 0,
        ],
        arp_seq=[76, 79, 83, 88, 83, 79, 74, 79],
        name="bgm_stage.wav",
        intense=False,
    )

    # Boss: Relentless biomechanical battleship theme (F# minor / diminished tension)
    synth_loop(
        bpm=152,
        steps=96,
        bass_seq=[42, 42, 42, 45, 42, 42, 48, 45, 40, 40, 40, 43, 41, 41, 44, 41],
        lead_seq=[
            66, 0, 69, 72, 69, 0, 66, 0, 73, 0, 72, 69, 66, 0, 64, 0,
            66, 0, 69, 73, 76, 0, 73, 0, 72, 69, 66, 64, 61, 0, 0, 0,
        ],
        arp_seq=[78, 81, 84, 81, 78, 81, 85, 84],
        name="bgm_boss.wav",
        intense=True,
    )


def make_contact_sheet():
    """Creates a preview contact sheet in scratch dir so we can visually inspect every sprite."""
    names = [
        "player_ship.png", "hud_life.png", "missile.png",
        "orb_red.png", "orb_green.png", "orb_blue.png", "orb_gold.png",
        "enemy_minnow.png", "enemy_minnow_red.png", "enemy_piranha.png",
        "enemy_nautilus.png", "enemy_manta.png", "enemy_jelly.png",
        "boss_turret.png", "midboss_hammerhead.png",
        "boss_coelacanth.png", "boss_leviathan.png", "boss_kraken.png",
        "bg_planet.png", "bg_wreck_sky.png", "bg_ocean_ruin.png",
    ]
    sheet = Image.new("RGBA", (820, 620), (22, 16, 42, 255))
    x, y, row_h = 12, 12, 0
    for n in names:
        im = Image.open(os.path.join(SPRITE_DIR, n)).convert("RGBA")
        if x + im.width + 12 > sheet.width:
            x = 12
            y += row_h + 12
            row_h = 0
        if y + im.height + 12 > sheet.height:
            break
        sheet.alpha_composite(im, (x, y))
        x += im.width + 12
        row_h = max(row_h, im.height)
    scratch = "/home/danimanx/.gemini/antigravity-cli/brain/5b749ba9-61fc-40af-9e21-db063f73ab3e/scratch/sprites_preview.png"
    os.makedirs(os.path.dirname(scratch), exist_ok=True)
    sheet.save(scratch)


def main():
    make_player_ship()
    make_enemy_minnow("enemy_minnow.png", (195, 212, 232), (118, 138, 165), (56, 68, 90), (88, 152, 215))
    make_enemy_minnow("enemy_minnow_red.png", (255, 132, 108), (205, 52, 52), (110, 24, 34), (255, 180, 60))
    make_enemy_piranha()
    make_enemy_nautilus()
    make_enemy_manta()
    make_enemy_jelly()
    make_midboss_hammerhead()
    make_boss_coelacanth()
    make_boss_leviathan()
    make_boss_kraken()
    make_boss_turret()
    make_orbs_and_missile()
    make_backgrounds()
    make_sfx()
    make_music()
    make_contact_sheet()
    print("Generated all Abyssal Wing sprites and audio successfully!")


if __name__ == "__main__":
    main()
