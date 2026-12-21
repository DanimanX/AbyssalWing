#!/usr/bin/env python3
"""
High-Detail 3D Biomechanical Model Builder for Abyssal Wing (1995 Pre-Rendered 3D Pipeline).
Builds 6 distinct, richly armored biomechanical marine bosses + Silver Hawk + Gyro-Mine + Power Orbs
as multi-material Wavefront OBJ + MTL files (4 animated poses per boss!) under assets/models/.
Compatible with both Blender (tools/blender_prerender.py) and Godot 4 PBR SubViewport pre-rendering.
"""

import math
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_DIR = os.path.join(ROOT, "assets", "models")
os.makedirs(MODEL_DIR, exist_ok=True)


class MeshBuilder:
    def __init__(self):
        self.verts = []
        self.faces = []
        self.materials = {}

    def add_mat(self, name, kd, ke=(0.0, 0.0, 0.0), metallic=0.42, rough=0.24):
        self.materials[name] = {"kd": kd, "ke": ke, "metallic": metallic, "rough": rough}

    def _add_v(self, x, y, z):
        self.verts.append((x, y, z))
        return len(self.verts)

    def _xf(self, p, cx, cy, cz, rx, ry, rz):
        x, y, z = p
        if rx != 0.0:
            c, s = math.cos(rx), math.sin(rx)
            y, z = y * c - z * s, y * s + z * c
        if ry != 0.0:
            c, s = math.cos(ry), math.sin(ry)
            x, z = x * c + z * s, -x * s + z * c
        if rz != 0.0:
            c, s = math.cos(rz), math.sin(rz)
            x, y = x * c - y * s, x * s + y * c
        return (x + cx, y + cy, z + cz)

    def add_box(self, cx, cy, cz, sx, sy, sz, mat, rot_x=0.0, rot_y=0.0, rot_z=0.0):
        hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
        corners = [
            (-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
            (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz),
        ]
        idx = [self._add_v(*self._xf(p, cx, cy, cz, rot_x, rot_y, rot_z)) for p in corners]
        for a, b, c, d in [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (0, 4, 7, 3), (1, 2, 6, 5)]:
            self.faces.append((mat, [idx[a], idx[b], idx[c], idx[d]]))

    def add_loft(self, rings, mat, cap_start=True, cap_end=True):
        n_rings, n_seg = len(rings), len(rings[0])
        ring_idx = [[self._add_v(*p) for p in r] for r in rings]
        for i in range(n_rings - 1):
            r0, r1 = ring_idx[i], ring_idx[i + 1]
            for j in range(n_seg):
                jn = (j + 1) % n_seg
                self.faces.append((mat, [r0[j], r1[j], r1[jn], r0[jn]]))
        if cap_start:
            c0 = self._add_v(*[sum(p[k] for p in rings[0]) / n_seg for k in range(3)])
            for j in range(n_seg):
                self.faces.append((mat, [c0, ring_idx[0][(j + 1) % n_seg], ring_idx[0][j]]))
        if cap_end:
            c1 = self._add_v(*[sum(p[k] for p in rings[-1]) / n_seg for k in range(3)])
            for j in range(n_seg):
                self.faces.append((mat, [c1, ring_idx[-1][j], ring_idx[-1][(j + 1) % n_seg]]))

    def add_cylinder_x(self, x0, x1, cy, cz, r0, r1, segs, mat, y_scale=1.0, z_scale=1.0):
        ring0, ring1 = [], []
        for j in range(segs):
            a = j * math.tau / segs
            ring0.append((x0, cy + math.sin(a) * r0 * y_scale, cz + math.cos(a) * r0 * z_scale))
            ring1.append((x1, cy + math.sin(a) * r1 * y_scale, cz + math.cos(a) * r1 * z_scale))
        self.add_loft([ring0, ring1], mat, True, True)

    def add_sphere(self, cx, cy, cz, rx, ry, rz, segs, rings_n, mat):
        rings = []
        for i in range(1, rings_n):
            phi = math.pi * i / rings_n
            rings.append([
                (
                    cx + math.sin(phi) * math.cos(j * math.tau / segs) * rx,
                    cy + math.cos(phi) * ry,
                    cz + math.sin(phi) * math.sin(j * math.tau / segs) * rz,
                )
                for j in range(segs)
            ])
        top_v = self._add_v(cx, cy + ry, cz)
        bot_v = self._add_v(cx, cy - ry, cz)
        ring_idx = [[self._add_v(*p) for p in r] for r in rings]
        for j in range(segs):
            jn = (j + 1) % segs
            self.faces.append((mat, [top_v, ring_idx[0][j], ring_idx[0][jn]]))
            self.faces.append((mat, [bot_v, ring_idx[-1][jn], ring_idx[-1][j]]))
        for i in range(len(ring_idx) - 1):
            for j in range(segs):
                jn = (j + 1) % segs
                self.faces.append((mat, [ring_idx[i][j], ring_idx[i + 1][j], ring_idx[i + 1][jn], ring_idx[i][jn]]))

    def add_wing_prism(self, pts_xy, z0, z1, mat):
        n = len(pts_xy)
        front = [self._add_v(x, y, z1) for x, y in pts_xy]
        back = [self._add_v(x, y, z0) for x, y in pts_xy]
        for i in range(1, n - 1):
            self.faces.append((mat, [front[0], front[i], front[i + 1]]))
            self.faces.append((mat, [back[0], back[i + 1], back[i]]))
        for i in range(n):
            inext = (i + 1) % n
            self.faces.append((mat, [front[i], back[i], back[inext], front[inext]]))

    def add_beveled_fin(self, pts_xy, thickness, mat, z_center=0.0):
        """Creates a sharp beveled 3D fin (diamond cross-section) that catches SGI specular light!"""
        n = len(pts_xy)
        cx = sum(p[0] for p in pts_xy) / n
        cy = sum(p[1] for p in pts_xy) / n
        rim = [self._add_v(x, y, z_center) for x, y in pts_xy]
        front_c = self._add_v(cx, cy, z_center + thickness)
        back_c = self._add_v(cx, cy, z_center - thickness)
        for i in range(n):
            inext = (i + 1) % n
            self.faces.append((mat, [front_c, rim[i], rim[inext]]))
            self.faces.append((mat, [back_c, rim[inext], rim[i]]))

    def save(self, base_name):
        obj_path = os.path.join(MODEL_DIR, f"{base_name}.obj")
        mtl_path = os.path.join(MODEL_DIR, f"{base_name}.mtl")
        with open(mtl_path, "w") as mf:
            for name, m in self.materials.items():
                kd, ke = m["kd"], m["ke"]
                mf.write(f"newmtl {name}\nKd {kd[0]:.4f} {kd[1]:.4f} {kd[2]:.4f}\n")
                mf.write(f"Ke {ke[0]:.4f} {ke[1]:.4f} {ke[2]:.4f}\n")
                mf.write(f"Pm {m['metallic']:.3f}\nPr {m['rough']:.3f}\nKs 0.9 0.9 0.95\nNs 140.0\nd 1.0\nillum 2\n\n")
        with open(obj_path, "w") as of:
            of.write(f"mtllib {base_name}.mtl\n")
            for v in self.verts:
                of.write(f"v {v[0]:.5f} {v[1]:.5f} {v[2]:.5f}\n")
            cur_mat = None
            for mat, f in self.faces:
                if mat != cur_mat:
                    of.write(f"usemtl {mat}\n")
                    cur_mat = mat
                of.write("f " + " ".join(str(i) for i in f) + "\n")
        return obj_path


# ---------------------------------------------------------------------------
# 1. SILVER HAWK 3D + ORB + GYRO MINE
# ---------------------------------------------------------------------------
def build_silver_hawk():
    mb = MeshBuilder()
    mb.add_mat("hull_white", (0.90, 0.94, 1.0), metallic=0.38, rough=0.22)
    mb.add_mat("hull_steel", (0.48, 0.56, 0.68), metallic=0.45, rough=0.26)
    mb.add_mat("stripe_red", (0.94, 0.16, 0.18), metallic=0.28, rough=0.28)
    mb.add_mat("canopy_blue", (0.14, 0.64, 1.0), ke=(0.10, 0.36, 0.65), metallic=0.20, rough=0.10)
    mb.add_mat("glow_cyan", (0.28, 0.95, 1.0), ke=(0.45, 1.0, 1.0), metallic=0.1, rough=0.1)
    mb.add_mat("glow_orange", (1.0, 0.56, 0.14), ke=(1.0, 0.66, 0.18), metallic=0.1, rough=0.1)

    profile = [(-1.05, 0.15, 0.18), (-0.65, 0.24, 0.30), (-0.10, 0.28, 0.36), (0.45, 0.22, 0.28), (0.92, 0.12, 0.14), (1.28, 0.02, 0.02)]
    mb.add_loft([[(x, math.sin(j * math.tau / 10) * ry, math.cos(j * math.tau / 10) * rz) for j in range(10)] for x, ry, rz in profile], "hull_white")
    mb.add_cylinder_x(0.86, 1.32, 0.0, 0.0, 0.12, 0.015, 10, "stripe_red")
    mb.add_box(0.05, 0.0, 0.0, 1.15, 0.12, 0.72, "stripe_red")
    mb.add_sphere(0.32, 0.22, 0.0, 0.42, 0.16, 0.18, 12, 8, "canopy_blue")
    for side in (-1.0, 1.0):
        mb.add_box(-0.18, -0.02, side * 0.72, 0.85, 0.08, 0.98, "hull_white", rot_y=side * 0.36)
        mb.add_box(-0.12, 0.01, side * 0.76, 0.42, 0.09, 0.88, "stripe_red", rot_y=side * 0.36)
        mb.add_cylinder_x(-1.12, -0.18, -0.02, side * 0.46, 0.17, 0.15, 12, "hull_steel")
        mb.add_cylinder_x(-1.20, -1.08, -0.02, side * 0.46, 0.13, 0.16, 12, "glow_orange")
        mb.add_cylinder_x(-0.62, 0.35, -0.02, side * 1.18, 0.06, 0.04, 8, "hull_steel")
        mb.add_cylinder_x(0.32, 0.44, -0.02, side * 1.18, 0.045, 0.02, 8, "glow_cyan")
    mb.add_beveled_fin([(-0.92, 0.16), (-0.42, 0.78), (-0.18, 0.75), (-0.34, 0.16)], 0.09, "hull_white")
    mb.add_wing_prism([(-0.78, 0.24), (-0.40, 0.70), (-0.28, 0.69), (-0.46, 0.24)], -0.06, 0.06, "stripe_red")
    mb.add_beveled_fin([(-0.78, -0.14), (-0.44, -0.38), (-0.24, -0.36), (-0.28, -0.14)], 0.07, "hull_steel")
    mb.save("silver_hawk")


def build_power_orb():
    mb = MeshBuilder()
    mb.add_mat("crystal", (0.95, 0.96, 1.0), ke=(0.28, 0.28, 0.32), metallic=0.25, rough=0.12)
    mb.add_mat("cage_metal", (0.86, 0.90, 0.98), metallic=0.45, rough=0.18)
    mb.add_sphere(0.0, 0.0, 0.0, 0.72, 0.72, 0.72, 6, 4, "crystal")
    for i in range(12):
        ang = i * math.tau / 12.0
        mb.add_box(math.cos(ang) * 0.84, 0.0, math.sin(ang) * 0.84, 0.26, 0.14, 0.14, "cage_metal", rot_y=-ang)
    mb.save("power_orb_3d")


def build_gyro_mine():
    mb = MeshBuilder()
    mb.add_mat("steel_hi", (0.82, 0.88, 0.98), metallic=0.42, rough=0.20)
    mb.add_mat("crimson", (0.92, 0.20, 0.26), metallic=0.32, rough=0.24)
    mb.add_mat("core_mag", (1.0, 0.24, 0.82), ke=(1.0, 0.34, 0.90), metallic=0.1, rough=0.1)
    mb.add_mat("core_cyan", (0.24, 0.94, 1.0), ke=(0.35, 0.98, 1.0), metallic=0.1, rough=0.1)
    mb.add_sphere(0.0, 0.0, 0.0, 0.56, 0.56, 0.56, 10, 6, "steel_hi")
    mb.add_sphere(0.0, 0.0, 0.42, 0.28, 0.28, 0.24, 10, 6, "core_mag")
    mb.add_sphere(0.0, 0.0, -0.42, 0.28, 0.28, 0.24, 10, 6, "core_mag")
    for i in range(6):
        ang = i * math.tau / 6.0
        mb.add_box(math.cos(ang) * 0.82, math.sin(ang) * 0.82, 0.0, 0.52, 0.20, 0.26, "crimson", rot_z=ang)
        mb.add_sphere(math.cos(ang) * 1.08, math.sin(ang) * 1.08, 0.0, 0.11, 0.11, 0.11, 6, 4, "core_cyan")
    mb.save("gyro_mine_3d")


# ---------------------------------------------------------------------------
# 2. SIX HIGH-DETAIL 3D BIOMECHANICAL BOSSES (Bright SGI Chrome + Glowing Cores!)
# ---------------------------------------------------------------------------
def build_boss_coelacanth(phase=0.0):
    """BOSS 1: IRON FOSSIL — Gleaming Chrome-Silver & Crimson Coelacanth Battleship!"""
    jaw_open = 0.12 + 0.26 * (0.5 + 0.5 * math.sin(phase))
    tail_b = math.sin(phase)
    mb = MeshBuilder()
    mb.add_mat("chrome_hull", (0.76, 0.84, 0.96), metallic=0.40, rough=0.20)
    mb.add_mat("steel_mid", (0.48, 0.56, 0.70), metallic=0.44, rough=0.28)
    mb.add_mat("crimson_armor", (0.88, 0.18, 0.22), metallic=0.32, rough=0.24)
    mb.add_mat("copper_pipe", (0.92, 0.60, 0.26), metallic=0.45, rough=0.22)
    mb.add_mat("eye_gold", (1.0, 0.82, 0.16), ke=(1.0, 0.65, 0.10), metallic=0.1, rough=0.1)
    mb.add_mat("glow_cyan", (0.24, 0.94, 1.0), ke=(0.40, 1.0, 1.0), metallic=0.1, rough=0.1)

    profile = [
        (-1.46, 0.28, 0.28), (-1.12, 0.54, 0.44), (-0.56, 0.72, 0.56),
        (0.08, 0.74, 0.58), (0.68, 0.58, 0.46), (1.16, 0.38, 0.32), (1.56, 0.24, 0.22),
    ]
    rings = []
    for x, ry, rz in profile:
        bz = tail_b * max(0.0, x - 0.1) ** 2 * 0.22
        by = tail_b * max(0.0, x - 0.1) * 0.12
        rings.append([(x, math.sin(j * math.tau / 14) * ry + by, math.cos(j * math.tau / 14) * rz + bz) for j in range(14)])
    mb.add_loft(rings, "chrome_hull")

    # Sculpted crimson armor collar ribs + riveted steel mid-plates!
    for bx, bry, brz in [(-0.84, 0.66, 0.54), (-0.22, 0.78, 0.64), (0.44, 0.68, 0.56), (0.98, 0.48, 0.40)]:
        mb.add_cylinder_x(bx - 0.14, bx + 0.14, 0.0, 0.0, 1.0, 1.0, 14, "crimson_armor", y_scale=bry, z_scale=brz)
    # Heavy armor side pods + raised shoulder turrets
    for side in (-1.0, 1.0):
        mb.add_box(0.02, -0.02, side * 0.54, 0.88, 0.34, 0.22, "steel_mid")
        mb.add_sphere(-1.04, 0.22, side * 0.38, 0.16, 0.14, 0.11, 10, 8, "eye_gold")
        mb.add_sphere(-1.04, 0.22, side * 0.34, 0.21, 0.19, 0.08, 10, 6, "steel_mid")
        # 5 glowing cyan rib plasma vents
        for vx in [-0.36, -0.20, -0.04, 0.12, 0.28]:
            mb.add_box(vx, 0.36, side * 0.54, 0.09, 0.24, 0.10, "glow_cyan")
        # Copper hydraulic conduits + exhaust stacks
        mb.add_cylinder_x(-0.72, 0.96, -0.14, side * 0.58, 0.075, 0.075, 8, "copper_pipe")
        mb.add_cylinder_x(-0.56, 0.88, -0.32, side * 0.52, 0.065, 0.065, 8, "copper_pipe")
        # Pectoral mechanical fin
        mb.add_beveled_fin([(-0.52, -0.34), (-0.12, -0.96), (0.28, -0.84), (0.04, -0.32)], 0.12, "chrome_hull", z_center=side * 0.44)

    # Articulated chomping lower jaw + metallic teeth + cyan plasma throat!
    mb.add_box(-1.26, -0.30 - jaw_open * 0.26, 0.0, 0.64, 0.22, 0.46, "steel_mid", rot_z=jaw_open)
    mb.add_sphere(-1.18, -0.10, 0.0, 0.22, 0.18, 0.26, 10, 6, "glow_cyan")
    for tx in [-1.50, -1.38, -1.26, -1.14]:
        for sz in (-0.17, 0.17):
            mb.add_box(tx, -0.08, sz, 0.055, 0.15, 0.06, "chrome_hull")
            mb.add_box(tx + 0.04, -0.22 - jaw_open * 0.22, sz, 0.055, 0.14, 0.06, "chrome_hull")

    # Beveled Dorsal & Rear Fins + Triple Plasma Tail Nozzles!
    mb.add_beveled_fin([(-0.34, 0.64), (0.22, 1.32), (0.64, 1.02), (0.50, 0.58)], 0.14, "chrome_hull")
    mb.add_beveled_fin([(-0.14, 0.72), (0.22, 1.22), (0.48, 0.98), (0.32, 0.66)], 0.16, "crimson_armor")
    mb.add_beveled_fin([(0.72, 0.48), (1.16, 0.96), (1.28, 0.44)], 0.11, "crimson_armor")
    mb.add_beveled_fin([(0.66, -0.46), (1.06, -0.92), (1.18, -0.42)], 0.11, "steel_mid")

    tb_y, tb_z = tail_b * 0.24, tail_b * 0.35
    mb.add_beveled_fin([(1.48, 0.14 + tb_y), (2.16, 0.84 + tb_y), (1.96, 0.0 + tb_y), (2.16, -0.84 + tb_y), (1.48, -0.14 + tb_y)], 0.14, "crimson_armor", z_center=tb_z)
    for ny in [-0.26, 0.0, 0.26]:
        mb.add_cylinder_x(1.42, 2.02, ny + tb_y, tb_z, 0.15, 0.12, 10, "steel_mid")
        mb.add_cylinder_x(1.98, 2.16, ny + tb_y, tb_z, 0.10, 0.04, 10, "glow_cyan")
    return mb


def build_boss_sawshark(phase=0.0):
    """BOSS 2: GREAT THING — Navy-Titanium & Gold Cyber-Sawshark Dreadnought!"""
    tail_b = math.sin(phase)
    saw_off = 0.065 * (1.0 if math.sin(phase * 2.0) >= 0.0 else 0.0)
    mb = MeshBuilder()
    mb.add_mat("navy_chrome", (0.30, 0.48, 0.78), metallic=0.42, rough=0.20)
    mb.add_mat("gold_armor", (0.96, 0.76, 0.28), metallic=0.45, rough=0.20)
    mb.add_mat("blade_silver", (0.86, 0.92, 1.0), metallic=0.45, rough=0.16)
    mb.add_mat("core_orange", (1.0, 0.52, 0.10), ke=(1.0, 0.62, 0.12), metallic=0.1, rough=0.1)
    mb.add_mat("eye_red", (1.0, 0.18, 0.14), ke=(1.0, 0.30, 0.20), metallic=0.1, rough=0.1)

    profile = [(-1.12, 0.24, 0.26), (-0.60, 0.50, 0.44), (0.08, 0.64, 0.54), (0.78, 0.46, 0.40), (1.38, 0.24, 0.22), (1.84, 0.12, 0.12)]
    rings = []
    for x, ry, rz in profile:
        bz = tail_b * max(0.0, x) ** 2 * 0.16
        by = tail_b * max(0.0, x) * 0.12
        rings.append([(x, math.sin(j * math.tau / 14) * ry + by, math.cos(j * math.tau / 14) * rz + bz) for j in range(14)])
    mb.add_loft(rings, "navy_chrome")

    # Gleaming Gold Ribbed Armored Underbelly & Dorsal Ridge!
    mb.add_box(0.06, -0.34, 0.0, 1.82, 0.32, 0.76, "gold_armor")
    for gx in [-0.52, -0.10, 0.36, 0.80]:
        mb.add_cylinder_x(gx - 0.08, gx + 0.08, 0.0, 0.0, 1.0, 1.0, 14, "gold_armor", y_scale=0.64 - abs(gx) * 0.18, z_scale=0.56 - abs(gx) * 0.14)

    # Spinning Mechanical Chainsaw Rostrum (-2.38..-1.05)!
    mb.add_box(-1.74, -0.02, 0.0, 1.36, 0.16, 0.22, "blade_silver")
    for i in range(10):
        tx = -2.34 + i * 0.125 + saw_off
        mb.add_box(tx, 0.12, 0.0, 0.055, 0.11, 0.14, "gold_armor")
        mb.add_box(tx, -0.15, 0.0, 0.055, 0.11, 0.14, "gold_armor")

    # Giant Glowing Orange Core + Armored Turret Ring + Predator Eyes!
    for side in (-1.0, 1.0):
        mb.add_sphere(0.16, 0.04, side * 0.50, 0.30, 0.30, 0.14, 12, 8, "gold_armor")
        mb.add_sphere(0.16, 0.04, side * 0.54, 0.22, 0.22, 0.12, 12, 8, "core_orange")
        mb.add_sphere(-0.84, 0.18, side * 0.36, 0.13, 0.10, 0.09, 10, 6, "eye_red")
        mb.add_beveled_fin([(-0.24, -0.38), (0.28, -1.04), (0.58, -0.44)], 0.12, "navy_chrome", z_center=side * 0.34)

    mb.add_beveled_fin([(-0.14, 0.54), (0.48, 1.26), (0.70, 0.50)], 0.15, "navy_chrome")
    mb.add_beveled_fin([(0.04, 0.58), (0.46, 1.12), (0.58, 0.54)], 0.17, "gold_armor")
    tb_y = tail_b * 0.24
    mb.add_beveled_fin([(1.68, 0.10 + tb_y), (2.38, 0.94 + tb_y), (2.06, 0.0 + tb_y), (2.30, -0.86 + tb_y), (1.68, -0.10 + tb_y)], 0.13, "gold_armor")
    return mb


def build_boss_nautilus(phase=0.0):
    """BOSS 3: NEON ILLUSION — Gleaming Violet & Chrome Chambered Nautilus!"""
    mb = MeshBuilder()
    mb.add_mat("shell_violet", (0.82, 0.36, 0.96), metallic=0.38, rough=0.20)
    mb.add_mat("shell_chrome", (0.86, 0.92, 1.0), metallic=0.45, rough=0.18)
    mb.add_mat("gold_trim", (0.98, 0.80, 0.30), metallic=0.42, rough=0.22)
    mb.add_mat("core_cyan", (0.22, 0.96, 1.0), ke=(0.45, 1.0, 1.0), metallic=0.1, rough=0.1)
    mb.add_mat("core_mag", (1.0, 0.24, 0.80), ke=(1.0, 0.32, 0.85), metallic=0.1, rough=0.1)

    spiral_rings = []
    for s in range(24):
        t = s / 23.0
        ang = t * math.tau * 1.18 - 0.5
        rad_orbit = 0.12 + t * 0.88
        tube_r = 0.12 + t * 0.44
        cx, cy = 0.54 + math.cos(ang) * rad_orbit, math.sin(ang) * rad_orbit
        spiral_rings.append([
            (cx + math.cos(ang) * math.cos(j * math.tau / 12) * tube_r,
             cy + math.sin(ang) * math.cos(j * math.tau / 12) * tube_r,
             math.sin(j * math.tau / 12) * tube_r * 0.82)
            for j in range(12)
        ])
    mb.add_loft(spiral_rings, "shell_violet")

    for k in range(12):
        ang = k * (math.tau / 12.0) + phase * 0.25
        rx, ry = 0.54 + math.cos(ang) * 0.86, math.sin(ang) * 0.86
        mb.add_sphere(rx, ry, 0.34, 0.14, 0.14, 0.14, 8, 6, "gold_trim")
        mb.add_sphere(rx, ry, 0.46, 0.08, 0.08, 0.08, 6, 4, "core_mag")

    mb.add_sphere(0.54, 0.0, 0.36, 0.32, 0.32, 0.22, 12, 8, "shell_chrome")
    mb.add_sphere(0.54, 0.0, 0.50, 0.18, 0.18, 0.16, 10, 6, "core_mag")

    mb.add_sphere(-0.28, 0.0, 0.0, 0.58, 0.62, 0.52, 14, 10, "shell_chrome")
    mb.add_sphere(-0.72, 0.0, 0.0, 0.28, 0.30, 0.28, 12, 8, "core_cyan")

    for ti in range(6):
        base_y = -0.48 + ti * 0.19
        base_z = ((ti % 2) * 2 - 1) * 0.22
        t_rings = []
        for s in range(7):
            u = s / 6.0
            tx = -0.62 - u * 1.54
            ty = base_y + math.sin(phase + ti * 1.15 + u * 3.5) * (0.14 + u * 0.20)
            tz = base_z + math.cos(phase + ti * 0.9 + u * 2.8) * 0.14
            tr = 0.105 * (1.0 - u * 0.42)
            t_rings.append([(tx, ty + math.sin(j * math.tau / 6) * tr, tz + math.cos(j * math.tau / 6) * tr) for j in range(6)])
        mb.add_loft(t_rings, "shell_chrome" if ti % 2 == 0 else "shell_violet")
        mb.add_sphere(-2.16, base_y + math.sin(phase + ti * 1.15 + 3.5) * 0.34, base_z, 0.10, 0.10, 0.10, 8, 6, "core_cyan")
    return mb


def build_boss_lobster(phase=0.0):
    """BOSS 4: DUAL SHEARS — Giant Crimson-Steel Armored Lobster with Snapping 3D Claws!"""
    snap = 0.24 * (0.5 + 0.5 * math.sin(phase))
    leg_sway = math.sin(phase) * 0.22
    mb = MeshBuilder()
    mb.add_mat("shell_crimson", (0.90, 0.22, 0.20), metallic=0.38, rough=0.22)
    mb.add_mat("armor_steel", (0.74, 0.80, 0.90), metallic=0.44, rough=0.22)
    mb.add_mat("copper", (0.90, 0.54, 0.24), metallic=0.44, rough=0.24)
    mb.add_mat("eye_glow", (1.0, 0.85, 0.18), ke=(1.0, 0.70, 0.12), metallic=0.1, rough=0.1)
    mb.add_mat("vent_orange", (1.0, 0.42, 0.12), ke=(1.0, 0.48, 0.12), metallic=0.1, rough=0.1)

    # Segmented armored crustacean carapace + curving lobster tail!
    segs_data = [
        (-0.82, 0.14, 0.46, 0.48), (-0.28, 0.22, 0.58, 0.58), (0.30, 0.22, 0.54, 0.54),
        (0.84, 0.16, 0.44, 0.46), (1.32, 0.04, 0.36, 0.38), (1.72, -0.14, 0.28, 0.32),
    ]
    for i, (cx, cy, ry, rz) in enumerate(segs_data):
        mat = "shell_crimson" if i % 2 == 0 else "armor_steel"
        mb.add_sphere(cx, cy, 0.0, 0.42, ry, rz, 12, 8, mat)
        if i < 4:
            mb.add_beveled_fin([(cx - 0.16, cy + ry * 0.82), (cx + 0.08, cy + ry + 0.26), (cx + 0.24, cy + ry * 0.78)], 0.09, "armor_steel")

    # Articulated fan tail
    mb.add_beveled_fin([(1.80, -0.18), (2.34, 0.18), (2.28, -0.52), (1.76, -0.32)], 0.14, "shell_crimson")

    # Twin Giant Snapping 3D Mechanical Pincer Claws reaching LEFT!
    for side, y_off in [(1.0, -0.22), (-1.0, 0.18)]:
        z_off = side * 0.46
        mb.add_box(-1.12, y_off, z_off, 0.72, 0.24, 0.26, "copper", rot_z=0.15)
        # Upper & lower scissor pincer blades snapping open/shut!
        mb.add_beveled_fin([(-1.38, y_off + 0.04), (-2.26, y_off + 0.30 + snap), (-1.92, y_off + 0.02)], 0.16, "shell_crimson", z_center=z_off)
        mb.add_beveled_fin([(-1.38, y_off - 0.06), (-2.18, y_off - 0.32 - snap), (-1.88, y_off - 0.04)], 0.16, "armor_steel", z_center=z_off)
        # Glowing core inside claw hinge
        mb.add_sphere(-1.42, y_off, z_off + side * 0.08, 0.12, 0.12, 0.12, 8, 6, "vent_orange")

    # 4 Articulated Mechanical Walking Legs underneath!
    for li, lx in enumerate([-0.38, 0.06, 0.50, 0.92]):
        sw = leg_sway * (1.0 if li % 2 == 0 else -1.0)
        mb.add_box(lx + sw * 0.2, -0.52, 0.34, 0.16, 0.62, 0.16, "armor_steel", rot_z=0.22 + sw)
        mb.add_box(lx - 0.10 + sw * 0.3, -0.92, 0.36, 0.14, 0.44, 0.14, "copper", rot_z=-0.25 + sw)

    # Glowing eyes + sweeping antennae
    for side in (-1.0, 1.0):
        mb.add_sphere(-1.08, 0.24, side * 0.28, 0.14, 0.14, 0.12, 10, 6, "eye_glow")
        mb.add_box(-1.45, 0.64, side * 0.22, 1.15, 0.05, 0.05, "armor_steel", rot_z=-0.38)
    return mb


def build_boss_anemone(phase=0.0):
    """BOSS 5: ELECTRIC FAN — Rotating Teal-Chrome & Gold Sea-Anemone Bio-Fortress!"""
    mb = MeshBuilder()
    mb.add_mat("teal_chrome", (0.24, 0.82, 0.86), metallic=0.40, rough=0.20)
    mb.add_mat("gold_hub", (0.96, 0.74, 0.24), metallic=0.45, rough=0.20)
    mb.add_mat("silver_arm", (0.84, 0.90, 0.98), metallic=0.44, rough=0.20)
    mb.add_mat("core_pink", (1.0, 0.24, 0.78), ke=(1.0, 0.38, 0.88), metallic=0.1, rough=0.1)
    mb.add_mat("glow_yellow", (1.0, 0.92, 0.28), ke=(1.0, 0.88, 0.32), metallic=0.1, rough=0.1)

    # Central armored conical bell + glowing magenta reactor core!
    mb.add_cylinder_x(-0.32, 1.26, 0.0, 0.0, 0.88, 0.42, 14, "teal_chrome")
    mb.add_cylinder_x(0.32, 0.76, 0.0, 0.0, 0.96, 0.82, 14, "gold_hub")
    mb.add_sphere(-0.44, 0.0, 0.0, 0.44, 0.48, 0.48, 14, 10, "core_pink")

    # 8 Rotating 3D Armored Anemone Plasma Petals / Fan Blades!
    for i in range(8):
        ang = phase * 0.5 + i * (math.tau / 8.0)
        py = math.sin(ang) * 0.96
        pz = math.cos(ang) * 0.66
        mb.add_box(-0.76, py, pz, 0.92, 0.24, 0.22, "silver_arm" if i % 2 == 0 else "teal_chrome", rot_z=math.sin(ang) * 0.35)
        mb.add_sphere(-1.28, py * 1.12, pz * 1.05, 0.16, 0.16, 0.16, 8, 6, "glow_yellow")

    # Rear thruster pods
    for sy in (-0.36, 0.36):
        mb.add_cylinder_x(1.12, 1.66, sy, 0.0, 0.24, 0.16, 10, "gold_hub")
        mb.add_cylinder_x(1.60, 1.82, sy, 0.0, 0.14, 0.06, 10, "core_pink")
    return mb


def build_boss_manta(phase=0.0):
    """BOSS 6: STORM CAUSER — Colossal Flapping 3D Titanium-Cobalt Manta Dreadnought!"""
    flap = math.sin(phase) * 0.32
    mb = MeshBuilder()
    mb.add_mat("cobalt_chrome", (0.28, 0.58, 0.96), metallic=0.42, rough=0.20)
    mb.add_mat("silver_wing", (0.84, 0.90, 1.0), metallic=0.44, rough=0.18)
    mb.add_mat("gold_core", (1.0, 0.78, 0.24), ke=(0.95, 0.62, 0.14), metallic=0.25, rough=0.15)
    mb.add_mat("glow_cyan", (0.22, 0.96, 1.0), ke=(0.45, 1.0, 1.0), metallic=0.1, rough=0.1)

    # Broad armored manta fuselage
    mb.add_sphere(0.0, 0.0, 0.0, 1.15, 0.42, 0.62, 14, 10, "cobalt_chrome")
    mb.add_sphere(-0.20, 0.14, 0.0, 0.52, 0.32, 0.38, 12, 8, "gold_core")

    # Colossal Swept Top/Bottom Flapping 3D Wings!
    for sy in (-1.0, 1.0):
        fy = sy * (0.98 + flap * 0.45)
        mb.add_beveled_fin([(-0.92, sy * 0.18), (0.04, fy * 1.38), (0.92, fy * 0.92), (0.64, sy * 0.14)], 0.16, "silver_wing")
        mb.add_beveled_fin([(-0.56, sy * 0.24), (0.06, fy * 1.16), (0.58, fy * 0.80), (0.36, sy * 0.20)], 0.20, "cobalt_chrome")
        # Wingtip cyan plasma emitters
        mb.add_sphere(0.06, fy * 1.38, 0.0, 0.16, 0.16, 0.16, 8, 6, "glow_cyan")
        # Twin cephalic forward laser horns
        mb.add_box(-1.38, sy * 0.28, 0.0, 0.92, 0.14, 0.18, "silver_wing", rot_z=sy * 0.14)
        mb.add_sphere(-1.86, sy * 0.34, 0.0, 0.11, 0.11, 0.11, 8, 6, "glow_cyan")

    # Articulated barbed whip tail
    for s in range(6):
        tx = 1.04 + s * 0.24
        ty = math.sin(phase + s * 0.7) * (0.08 + s * 0.04)
        mb.add_box(tx, ty, 0.0, 0.24, 0.12 - s * 0.012, 0.12, "cobalt_chrome")
    mb.add_sphere(2.46, math.sin(phase + 4.2) * 0.28, 0.0, 0.14, 0.14, 0.14, 8, 6, "gold_core")
    return mb


def main():
    build_silver_hawk()
    build_power_orb()
    build_gyro_mine()

    builders = {
        "coelacanth": build_boss_coelacanth,
        "leviathan": build_boss_sawshark,
        "kraken": build_boss_nautilus,
        "lobster": build_boss_lobster,
        "anemone": build_boss_anemone,
        "manta": build_boss_manta,
    }
    for name, fn in builders.items():
        fn(0.0).save(f"boss_{name}_3d")
        for f in range(4):
            ph = f * (math.tau / 4.0)
            fn(ph).save(f"boss_{name}_f{f}")

    print("Exported Silver Hawk, Orbs, Gyro-Mine, and ALL 6 animated 3D bosses (.obj/.mtl)!")


if __name__ == "__main__":
    main()
