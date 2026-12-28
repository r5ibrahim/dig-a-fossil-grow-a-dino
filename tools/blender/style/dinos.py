"""Every dino and mount in the blocky, studded style (Group "Dinos" -> assets/rebuild/Dinos).

  bash tools/blender/style/run.sh tools/blender/style/dinos.py export              # build and export all of them
  bash tools/blender/style/run.sh tools/blender/style/dinos.py front <dir> [ids]   # contact sheets, six a picture
  bash tools/blender/style/run.sh tools/blender/style/dinos.py side <dir> [ids]
  bash tools/blender/style/run.sh tools/blender/style/dinos.py pose <dir> [ids]    # limbs bent as DinoAnimator does
  bash tools/blender/style/run.sh tools/blender/style/dinos.py stats [ids]         # sizes and triangles only

Models face +Y, stand on z 0, and the dino's left is -X. Parts are built in cells: cell (i, j, k) spans
i +- 0.5, j +- 0.5 and k .. k + 1, so k = 0 sits on the ground. Voxels give the body, small free boxes give
eyes, teeth, claws and the finer features.
"""
import math
import os
import sys
import zlib

import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *  # noqa: E402,F403
from area import Group  # noqa: E402

# ------------------------------------------------------------------ materials
USE = ["white", "red", "pink", "yellow", "orange", "purple", "dark", "bone", "boneD", "gold", "met", "metD"]
EXTRA = {
    # skins and feathers
    "pebA": ("rock", "AEB2C6"), "pebB": ("rock", "8E90AC"), "pebTan": ("rock", "D2BC98"), "cream": ("leaf", "FFEFC6"),
    "mossA": ("leaf", "74C846"), "mossB": ("leaf", "4FA638"), "mossL": ("leaf", "B4E85C"),
    "honey": ("leaf", "F08E2C"), "honeyD": ("leaf", "BE641E"), "amberBlock": ("crystal", "FFBA2E"),
    "fernA": ("leaf", "46BC58"), "fernD": ("leaf", "2A9048"), "fernL": ("leaf", "A4E862"),
    "teal": ("leaf", "30B6D0"), "tealD": ("leaf", "1F84A8"), "mint": ("leaf", "CDF6F2"),
    "blueA": ("leaf", "5080EC"), "blueD": ("leaf", "3858C0"), "steel": ("metal", "C6D0E6"), "iron": ("metal", "737096"),
    "coral": ("leaf", "F26C50"), "magenta": ("leaf", "BC427C"), "violet": ("leaf", "78489F"), "peach": ("leaf", "FFD9A0"),
    "skyA": ("leaf", "7CCAFF"), "skyD": ("leaf", "3E90E4"), "cloudW": ("leaf", "FFFFFF"),
    "river": ("leaf", "279DA4"), "riverD": ("leaf", "1A6E86"), "wave": ("crystal", "4EBCF4"), "fin": ("stud", "FF6262"),
    "brown": ("leaf", "A26A42"), "brownD": ("leaf", "774A2E"), "tan": ("leaf", "F0CD8E"),
    "frost": ("leaf", "8FCBFF"), "frostD": ("leaf", "64A6F2"), "ice": ("crystal", "A8ECFF"), "iceD": ("crystal", "4F92F0"),
    "char": ("rock", "73363C"), "charD": ("rock", "54242F"), "basalt": ("rock", "8E4A40"),
    "cviolet": ("leaf", "8068E2"), "cvioletD": ("leaf", "5A44B8"), "aqua": ("crystal", "52EDDA"), "rose": ("crystal", "FF8CDA"),
    "glass": ("crystal", "6E54BC"), "glassD": ("stud", "4A368A"), "glassL": ("crystal", "B994FF"),
    "void": ("leaf", "512A96"), "voidD": ("leaf", "381C74"), "lilac": ("crystal", "D9A4FF"),
    "astral": ("leaf", "4B5AD4"), "astralD": ("leaf", "3440A8"), "nebula": ("leaf", "8762EE"),
    "pearl": ("tile", "F6F8FF"), "pearlD": ("leaf", "CAD6FA"),
    "crust": ("rock", "8A5E86"), "crustD": ("rock", "603C62"),
    # mounts
    "lime": ("leaf", "5CC64E"), "limeD": ("leaf", "3B9C3E"), "tang": ("leaf", "FF9048"), "tangD": ("leaf", "D85C2C"),
    "leather": ("wood", "B4683A"), "leatherD": ("wood", "74401F"),
    # glows: "detail" in the name stops AssetLibrary from tinting these parts with the species colour
    "detailAmber": ("glow", "FFC236", "glow"), "detailLava": ("glow", "FF5A12", "glow"), "detailFire": ("glow", "FFC22E", "glow"),
    "detailMag": ("glow", "E24AFF", "glow"), "detailCyan": ("glow", "46F2FF", "glow"), "detailStar": ("glow", "FFF2A6", "glow"),
    "detailPink": ("glow", "FF62BC", "glow"),
}

LIMIT = 6000
# length, height, width of today's models (assets/models/*.glb) and the y of their middle
OLD = {
    "PebbleRaptor": (6.0, 5.40, 2.93, -0.64), "MossTrike": (6.0, 3.93, 3.68, 0.0), "AmberRaptor": (6.0, 5.14, 2.07, -0.27),
    "FernStego": (6.0, 4.21, 2.76, -0.15), "SwiftRaptor": (6.0, 4.00, 1.99, -0.13), "ShieldTrike": (6.0, 4.23, 3.46, -0.04),
    "SunsetStego": (6.0, 4.49, 2.03, -0.07), "SkyPtero": (6.0, 4.80, 8.20, -0.31), "RiverSpino": (6.0, 4.19, 2.31, -0.17),
    "TyrantRex": (9.0, 7.71, 4.19, -0.58), "FrostRex": (9.5, 6.40, 4.05, -0.35), "MagmaRex": (9.5, 7.13, 4.95, -0.52),
    "CrystalSpino": (7.0, 4.01, 2.26, -0.22), "ObsidianTrike": (7.0, 4.06, 4.27, 0.03), "VoidTitan": (11.5, 9.46, 7.55, -0.77),
    "AstralPtero": (7.5, 5.46, 10.20, -0.75), "CelestialTitan": (12.0, 11.26, 11.26, -0.84), "MeteorRex": (10.0, 7.54, 3.66, -1.14),
    "Mount_Raptor": (7.5, 4.69, 2.32, -0.25), "Mount_Triceratops": (7.0, 4.54, 3.84, 0.5),
    "Mount_Pterodactyl": (7.0, 4.18, 7.86, 0.21), "Mount_InfernalRex": (10.0, 7.92, 5.03, -0.29),
}
SEATS = {"Mount_Raptor": 3.16, "Mount_Triceratops": 3.40, "Mount_Pterodactyl": 2.44, "Mount_InfernalRex": 4.31}
# Block size in studs. About 0.4 on most (not 0.5): with 0.5 the models come out 20 to 60 percent bigger than today's.
CELL = {
    "PebbleRaptor": 0.415, "MossTrike": 0.41, "AmberRaptor": 0.40, "FernStego": 0.42, "SwiftRaptor": 0.36, "ShieldTrike": 0.385,
    "SunsetStego": 0.375, "SkyPtero": 0.38, "RiverSpino": 0.375, "CrystalSpino": 0.37, "ObsidianTrike": 0.405, "AstralPtero": 0.36,
    "TyrantRex": 0.42, "FrostRex": 0.425, "MagmaRex": 0.425, "MeteorRex": 0.44, "VoidTitan": 0.64, "CelestialTitan": 0.62,
    "Mount_Raptor": 0.42, "Mount_Triceratops": 0.46, "Mount_Pterodactyl": 0.39, "Mount_InfernalRex": 0.44,
}
ORDER = ["Body", "Wing", "Tail", "Head", "LegFL", "Jaw", "LegFR", "LegBL", "LegBR", "ArmL", "ArmR", "LegL", "LegR", "WingL", "WingR"]


# ------------------------------------------------------------------ building
def span(a):
    return (a, a) if isinstance(a, (int, float)) else (min(a), max(a))


def side(s, a, b=None):
    """x range a..b on the side s (-1 left, +1 right)."""
    return tuple(sorted((s * a, s * (a if b is None else b))))


def blot(a, b, thresh=0.12, scale=0.42, seed=3.0):
    """Two close colours in soft patches."""
    return lambda i, j, k: b if wobble((i, j, k), scale, seed) > thresh else a


class Part:
    def __init__(self, name, seed):
        self.name, self.v, self.boxes, self.off = name, Vox(seed), [], (0.0, 0.0, 0.0)

    def box(self, x, y, z, mat):
        x, y, z = span(x), span(y), span(z)
        self.v.fill((x[0], y[0], z[0]), (x[1], y[1], z[1]), lambda i, j, k: True, mat)

    def rbox(self, x, y, z, mat, cut=2):
        """Box with its edges (cut=2) or only its corners (cut=3) taken off."""
        x, y, z = span(x), span(y), span(z)

        def test(i, j, k):
            ends = sum(1 for v, (a, b) in ((i, x), (j, y), (k, z)) if b - a > 1 and v in (a, b))
            return ends < cut
        self.v.fill((x[0], y[0], z[0]), (x[1], y[1], z[1]), test, mat)

    def paint(self, mat, x=None, y=None, z=None, where=None):
        rx, ry, rz = (None if a is None else span(a) for a in (x, y, z))
        for i, j, k in list(self.v.cells):
            if all(r is None or r[0] <= v <= r[1] for v, r in ((i, rx), (j, ry), (k, rz))) and (where is None or where(i, j, k)):
                self.v.cells[i, j, k] = mat(i, j, k) if callable(mat) else mat

    def cube(self, c, s, mat, rot=None, shade=None, tile=2.0):
        """Free box: centre and size in cells."""
        if isinstance(rot, tuple):
            rot = (Matrix.Rotation(rot[2], 3, "Z") @ Matrix.Rotation(rot[1], 3, "Y") @ Matrix.Rotation(rot[0], 3, "X"))
        self.boxes.append((V(c), V(s), mat, rot, shade, tile))

    def shard(self, base, d, length, width, mat, tip=None, steps=3, flat=1.0):
        """Stepped blocky spike along d: crystals, horns, blades, flames."""
        base, d = V(base), V(d).normalized()
        rot = d.to_track_quat("Z", "Y").to_matrix()
        for n in range(steps):
            w = width * (1 - n * 0.62 / max(1, steps - 1))
            at = base + d * (length * (n + 0.5) / steps)
            self.cube(at, (w, w * flat, length / steps + 0.08), tip if tip and n == steps - 1 else mat, rot)

    def chain(self, points, sizes, mats):
        """Blocks along a line of points: necks of crests, tentacles, fronds."""
        for n, (p, s) in enumerate(zip(points, sizes)):
            self.cube(p, (s, s, s), mats[n % len(mats)])


class Dino:
    def __init__(self, name):
        self.name, self.cell, self.parts = name, CELL[name], {}

    def __call__(self, part):
        if part not in self.parts:
            self.parts[part] = Part(part, zlib.crc32((self.name + part).encode()) % 97)
        return self.parts[part]

    def meshes(self, kit, dy=0.0):
        """One kit Mesh per part. Parts are grown by a hair, each by its own amount, so faces never flicker."""
        out = {}
        for name, p in self.parts.items():
            c = self.cell
            m = Mesh(kit, f"{self.name}_{name}")
            if p.v.cells:
                p.v.emit(m, c, (0, 0, c / 2), tile=c * 2, vary=0.13)
            for at, size, mat, rot, shade, tile in p.boxes:
                if callable(mat):  # a patterned skin: take the colour at the box's middle
                    mat = mat(round(at.x), round(at.y), round(at.z))
                m.box(size * c, at * c, mat, tile * c, rot, shade)
            grow = 1 + 0.0016 * ORDER.index(name)
            off = V(p.off) * c + V((0, dy, 0))
            for key, (verts, uvs) in m.parts.items():
                m.parts[key] = ([(v[0] * grow + off.x, v[1] * grow + off.y, max(0.0, v[2] * grow + off.z)) for v in verts], uvs)
            out[name] = m
        return out

    def bounds(self):
        lo, hi = V((1e9,) * 3), V((-1e9,) * 3)
        for p in self.parts.values():
            off = V(p.off)
            pts = [V((i, j, k + 0.5)) + V(e) for i, j, k in p.v.cells for e in ((-0.5,) * 3, (0.5,) * 3)]
            for at, size, mat, rot, _, _ in p.boxes:
                for sx in (-1, 1):
                    for sy in (-1, 1):
                        for sz in (-1, 1):
                            q = V((sx * size.x, sy * size.y, sz * size.z)) / 2
                            pts.append(at + (rot @ q if rot else q))
            for q in pts:
                lo, hi = V(map(min, lo, q + off)), V(map(max, hi, q + off))
        return lo * self.cell, hi * self.cell

    def shift(self):
        """Mounts keep their authored origin (the rider sits over it); pen dinos are centred as today's are."""
        if self.name in SEATS:
            return 0.0
        lo, hi = self.bounds()
        return OLD[self.name][3] - (lo.y + hi.y) / 2


# ------------------------------------------------------------------ shared features
def eye(p, s, xf, yf, z, w=1.7, h=2.0, iris=None, brow=None, length=1.8, fierce=0.26, lid=0.0):
    """Big eye wrapped round the front corner of a head. xf, yf: the faces it sits on; z: its lower edge."""
    zc = z + h / 2
    p.cube((s * (xf - w / 2 + 0.06), yf, zc), (w, 0.24, h), "white", shade=2)
    p.cube((s * xf, yf - length / 2 + 0.08, zc), (0.24, length, h), "white", shade=2)
    if iris:
        p.cube((s * (xf - w * 0.52), yf + 0.08, z + h * 0.42), (w * 0.72, 0.24, h * 0.76), iris, shade=1)
        p.cube((s * (xf + 0.08), yf - length * 0.38, z + h * 0.42), (0.24, length * 0.66, h * 0.76), iris, shade=1)
    p.cube((s * (xf - w * 0.56), yf + 0.16, z + h * 0.40), (w * 0.46, 0.22, h * 0.56), "dark", shade=0)
    p.cube((s * (xf + 0.16), yf - length * 0.36, z + h * 0.40), (0.22, length * 0.42, h * 0.56), "dark", shade=0)
    p.cube((s * (xf - w * 0.44), yf + 0.26, z + h * 0.58), (w * 0.22, 0.2, h * 0.2), "white", shade=2)
    p.cube((s * (xf + 0.26), yf - length * 0.27, z + h * 0.58), (0.2, length * 0.2, h * 0.2), "white", shade=2)
    if lid:  # sleepy upper lid
        p.cube((s * (xf - w / 2 + 0.06), yf + 0.2, z + h - lid / 2), (w + 0.1, 0.3, lid), brow)
        p.cube((s * (xf + 0.2), yf - length / 2 + 0.08, z + h - lid / 2), (0.3, length + 0.1, lid), brow)
    if brow:
        p.cube((s * (xf - w / 2), yf + 0.2, z + h + 0.2), (w + 0.35, 0.65, 0.55), brow, (0, -s * fierce, 0))
        p.cube((s * (xf + 0.2), yf - length / 2, z + h + 0.2), (0.65, length + 0.25, 0.55), brow, (-fierce * 0.8, 0, 0))


def teeth(p, x, y0, y1, z, n, size=0.45, long=0.65, front=True, mat="bone"):
    """A row of teeth hanging under a snout on both sides (z is the snout's underside)."""
    for s in (-1, 1):
        for t in range(n):
            y = y0 + (y1 - y0) * t / max(1, n - 1)
            p.cube((s * x, y, z - long / 2 + 0.12), (size * 0.8, size, long), mat, shade=2)
        if front:
            p.cube((s * (x - size * 1.3), y1 + size * 0.45, z - long / 2 + 0.12), (size, size * 0.8, long * 0.9), mat, shade=2)


def jaw(p, hw, y0, y1, z, mat, lower=True, tooth=0.4, tongue=True):
    """One layer of blocks under the snout, with a red floor to the mouth and two or four small fangs."""
    p.box((-hw, hw), (y0, y1), z, mat)
    if tongue:
        p.cube((0, (y0 + y1) / 2 + 0.25, z + 1.0), (2 * hw + 0.3, y1 - y0 + 0.2, 0.22), "red", shade=1)
    if lower:
        for s in (-1, 1):
            p.cube((s * (hw - 0.05), y1 + 0.42, z + 1.12), (tooth, tooth, tooth * 1.6), "bone", shade=2)
            p.cube((s * (hw + 0.45), y1 - 0.4, z + 1.05), (tooth * 0.8, tooth, tooth * 1.4), "bone", shade=2)


def nostrils(p, x, y, z, size=0.45):
    for s in (-1, 1):
        p.cube((s * x, y, z), (size, 0.2, size), "dark", shade=0)


def claws(p, xs, y, z=0.34, mat="bone", size=0.5):
    for x in xs:
        p.cube((x, y + 0.18, z), (size, 0.6, 0.62), mat, shade=2)


def leg2(p, s, a, b, y, hip, mat, foot=None, claw="bone", toe=2):
    """Two-legged dino's leg: thigh into the body, shin, and a long foot with claws."""
    xs, foot = side(s, a, b), foot or mat
    p.rbox(xs, (y - 1, y + 1), (max(2, hip - 2), hip), mat, 3 if b - a < 2 else 2)
    if hip > 3:
        p.box(xs, (y - 1, y), (1, hip - 3), mat)
    else:
        p.box(xs, (y - 1, y), 1, mat)
    p.box(xs, (y - 1, y + toe - 1), 0, foot)
    claws(p, range(xs[0], xs[1] + 1), y + toe - 0.5, mat=claw)


def leg4(p, s, a, b, y, top, mat, foot=None, claw="bone", taper=False):
    """Stocky column leg with toenails."""
    xs, foot = side(s, a, b), foot or mat
    y0, y1 = span(y)
    p.rbox(xs, (y0, y1), (1, top), mat, 3)
    p.box(xs, (y0, y1), 0, foot)
    p.box(s * (a - 1), (y0, y1), top, mat)  # hip, hidden in the body: keeps the joint closed
    claws(p, range(xs[0], xs[1] + 1), y1 + 0.5, 0.36, claw, 0.55)


def arm(p, s, x, y, z, mat, claw="bone", reach=2, drop=2):
    """Little two-part arm: down from the shoulder, then forward to the claws."""
    X = s * x
    p.cube((X - s * 0.9, y - 0.3, z - 0.1), (1.8, 1.7, 1.4), mat)  # shoulder, into the body
    p.cube((X, y, z - drop / 2 + 0.5), (1.15, 1.3, drop + 0.2), mat)
    p.cube((X, y + reach / 2 + 0.2, z - drop + 0.5), (1.05, reach, 0.95), mat)
    for dx in (-0.3, 0.3):
        p.cube((X + dx, y + reach + 0.4, z - drop + 0.35), (0.38, 0.55, 0.42), claw, shade=2)


def segs(p, rows, mat):
    """Tail or neck as a run of rounded blocks: (half width, y0, y1, z0, z1)."""
    for hw, y0, y1, z0, z1 in rows:
        p.rbox((-hw, hw), (y0, y1), (z0, z1), mat, 2 if hw > 0 else 3)


def belly(p, mat, hw, z=None, y=None):
    """Pale underside and chest: cells within hw of the middle that are open below (or in front)."""
    cells = p.v.cells
    marks = [(i, j, k) for i, j, k in cells if abs(i) <= hw and (
        (z is not None and k <= z and (i, j, k - 1) not in cells) or
        (y is not None and j >= y[0] and y[1] <= k <= y[2] and (i, j + 1, k) not in cells))]
    for q in marks:
        cells[q] = mat


def saddle(p, seat, y0, y1, w, cell, base, blanket="red", trim="yellow", flap=2.4):
    """Flat seat whose top is exactly at `seat` studs; base is the top of the body under it, in cells."""
    top = seat / cell
    mid, length = (y0 + y1) / 2, y1 - y0
    cover = base + 0.15
    if top - 0.6 > cover:
        p.cube((0, mid, (top - 0.6 + cover) / 2), (w - 0.3, length - 0.3, top - 0.6 - cover), "leatherD")
    p.cube((0, mid, top - 0.3), (w, length, 0.6), "leather", shade=2)
    for yy, t in ((y0, 0.55), (y1, 0.55)):
        p.cube((0, yy, top - 0.45), (w + 0.25, t, 0.9), "leatherD")
    p.cube((0, mid, cover), (w + 0.7, length + 0.9, 0.34), blanket)
    for s in (-1, 1):
        x = s * (w / 2 + 0.35)
        p.cube((x, mid, cover - flap / 2), (0.34, length + 0.9, flap), blanket)
        p.cube((x + s * 0.1, mid, cover - flap), (0.36, length + 1.1, 0.4), trim)
        p.cube((x + s * 0.3, mid + 0.2, (top + cover - flap) / 2 - 0.3), (0.22, 0.5, top - cover + flap - 0.2), "leatherD")
        p.cube((x + s * 0.4, mid + 0.2, cover - flap - 0.7), (0.3, 1.1, 0.4), "gold")
    for s in (-1, 1):
        p.cube((s * (w / 2 - 0.3), y1 + 0.05, top - 0.2), (0.6, 0.6, 0.4), "gold")


def rein(p, points, mat="leatherD", thick=0.32):
    for a, b in zip(points, points[1:]):
        a, b = V(a), V(b)
        d = b - a
        p.cube((a + b) / 2, (thick, thick, d.length + thick * 0.6), mat, d.to_track_quat("Z", "Y").to_matrix())


def star(p, c, r, mat, core=None, thick=0.45, plane="xz"):
    """Blocky four-pointed star, flat in the xz (facing front), yz (facing side) or xy (lying) plane."""
    c = V(c)
    u, v, n = {"xz": ((1, 0, 0), (0, 0, 1), (0, 1, 0)), "yz": ((0, 1, 0), (0, 0, 1), (1, 0, 0)), "xy": ((1, 0, 0), (0, 1, 0), (0, 0, 1))}[plane]
    u, v, n = V(u), V(v), V(n)

    def box(at, lu, lv, lt, m):
        p.cube(c + at, V(map(abs, u)) * lu + V(map(abs, v)) * lv + V(map(abs, n)) * lt, m)
    box(V(), r * 0.9, r * 0.9, thick * 1.3, core or mat)
    for d, other in ((u, False), (-u, False), (v, True), (-v, True)):
        for k, (dist, wide, long) in enumerate(((0.62, 0.55, 0.5), (1.05, 0.28, 0.45))):
            box(d * r * dist, r * (wide if other else long), r * (long if other else wide), thick - k * 0.06, mat)


# ------------------------------------------------------------------ Common
def pebble_raptor():
    """Chubby raptor made of loose stones: a cairn stacked on its head and a boulder for a tail."""
    d = Dino("PebbleRaptor")
    skin = blot("pebA", "pebB", 0.18, 0.5)
    b = d("Body")
    b.rbox((-2, 2), (-3, 1), (2, 6), skin)
    b.rbox((-1, 1), (-1, 1), (6, 6), skin, 3)
    belly(b, "cream", 1, z=2, y=(0, 2, 5))
    b.cube((-1.6, -2.6, 6.6), (2.0, 1.8, 1.1), "pebTan", (0.15, -0.2, 0.3))
    b.cube((1.5, -1.6, 6.5), (1.5, 1.5, 0.9), "pebB", (-0.1, 0.15, -0.4))
    b.cube((0.1, -3.4, 5.2), (1.7, 1.2, 1.4), "pebTan", (0.1, 0.1, 0.2))
    h = d("Head")
    h.rbox((-3, 3), (-1, 3), (7, 10), skin)
    h.rbox((-2, 2), (3, 5), (7, 8), skin, 3)
    h.box((-1, 1), (0, 1), 6, skin)
    for s in (-1, 1):
        eye(h, s, 3.5, 3.5, 8.0, 1.6, 2.1, None, "pebB", 1.9, 0.16)
        h.cube((s * 3.7, -0.3, 8.6), (0.8, 1.6, 1.6), "pebTan", (0.3, 0, 0))
    nostrils(h, 0.9, 5.55, 8.5)
    teeth(h, 2.35, 3.8, 5.3, 7, 2, 0.45, 0.6, False)
    # cairn
    h.cube((0, 0.6, 11.35), (3.6, 2.9, 1.0), "pebTan", (0.04, 0.05, 0.25))
    h.cube((0.25, 0.5, 12.25), (2.5, 2.1, 0.95), "pebB", (-0.06, -0.08, -0.3))
    h.cube((-0.1, 0.7, 13.05), (1.4, 1.3, 0.8), "pebA", (0.1, 0.1, 0.5))
    jaw(d("Jaw"), 2, 0, 5, 6, "cream")
    t = d("Tail")
    segs(t, [(1, -4, -2, 3, 4), (1, -5, -4, 3, 5)], skin)
    t.rbox((-2, 2), (-7, -5), (3, 6), blot("pebB", "pebTan", 0.2))
    t.cube((0.9, -6.3, 7.3), (1.9, 1.9, 1.4), "pebTan", (0.1, 0.2, 0.5))
    t.cube((-2.4, -6.2, 5.0), (1.0, 1.7, 1.6), "pebA", (0.2, 0.1, 0))
    t.cube((-0.6, -7.5, 5.4), (1.6, 1.0, 1.5), "pebTan", (0, 0.3, 0.2))
    for n, s in (("L", -1), ("R", 1)):
        a = d("Arm" + n)
        arm(a, s, 2.95, 0.6, 5, skin, "white", 1.8, 2)
        a.cube((s * 3.2, 0.5, 5.6), (1.2, 1.5, 1.1), "pebB", (0.1, s * 0.2, 0))
        leg = d("Leg" + n)
        leg2(leg, s, 2, 3, -1, 3, skin, "pebB", "white")
        leg.cube((s * 3.45, -1.3, 2.9), (0.9, 1.6, 1.4), "pebTan", (0.25, 0, 0))
    return d


def moss_trike():
    """A walking forest floor: low and sleepy, a toadstool and flowers growing on a mossy hump."""
    d = Dino("MossTrike")
    skin = blot("mossA", "mossB", 0.2)
    b = d("Body")
    b.rbox((-3, 3), (-4, 1), (2, 5), skin)
    belly(b, "cream", 2, z=2)
    moss = blot("mossB", "mossL", 0.14, 0.55, 8.0)
    b.rbox((-3, 3), (-4, 0), (6, 6), moss, 2)
    b.rbox((-2, 2), (-3, -1), (7, 7), moss, 2)
    for s in (-1, 1):  # moss hanging over the flanks
        for y, z, h in ((-4, 5.0, 1.6), (-3, 4.6, 2.4), (-2, 5.2, 1.2), (-1, 4.8, 2.0), (0, 5.4, 0.9)):
            b.cube((s * 3.62, y, z + 0.0), (0.45, 0.95, h), "mossL" if y % 2 else "mossB")
    # toadstool
    b.cube((-1.0, -2.3, 8.6), (1.0, 1.0, 1.6), "cream")
    b.cube((-1.0, -2.3, 9.65), (3.6, 3.6, 0.8), "red")
    b.cube((-1.0, -2.3, 10.3), (2.4, 2.4, 0.55), "red")
    for dx, dy, dz in ((-0.6, -0.5, 10.6), (0.7, 0.5, 10.6), (1.83, -0.6, 9.7), (-0.2, 1.83, 9.7), (-1.83, 0.3, 9.7)):
        b.cube((-1.0 + dx, -2.3 + dy, dz), (0.6, 0.6, 0.22) if dz > 10 else (0.3, 0.6, 0.45) if abs(dx) > 1.5 else (0.6, 0.3, 0.45), "white", shade=2)
    b.cube((1.8, -0.6, 7.3), (0.6, 0.6, 1.2), "cream")
    b.cube((1.8, -0.6, 8.1), (1.7, 1.7, 0.6), "orange")
    for x, y, z, col in ((1.9, -3.3, 7.3, "pink"), (-2.4, -0.3, 7.3, "white"), (0.6, -1.9, 8.3, "yellow")):
        for dx, dy in ((-0.45, 0), (0.45, 0), (0, -0.45), (0, 0.45)):
            b.cube((x + dx, y + dy, z), (0.5, 0.5, 0.3), col, shade=2)
        b.cube((x, y, z + 0.12), (0.45, 0.45, 0.35), "yellow" if col != "yellow" else "orange", shade=2)
    h = d("Head")
    # round frill of leaves
    for i in range(-4, 5):
        for k in range(3, 9):
            r = math.hypot(i / 4.4, (k + 0.5 - 5.6) / 3.4)
            if r <= 1.05:
                h.box(i, 1, k, "mossL" if r < 0.62 else "mossA")
    for x, z in ((-4.3, 4.6), (-4.1, 7.2), (-2.6, 8.7), (0, 9.2), (2.6, 8.7), (4.1, 7.2), (4.3, 4.6)):
        h.cube((x, 1, z), (1.15, 0.75, 1.15), "mossB", (0, math.atan2(x, z - 5.6) + 0.785, 0))
    h.rbox((-2, 2), (2, 4), (3, 6), skin)
    h.rbox((-1, 1), (5, 5), (3, 4), skin, 3)
    h.cube((0, 5.75, 3.9), (1.5, 0.6, 1.1), "cream")
    for s in (-1, 1):
        eye(h, s, 2.5, 4.5, 4.6, 1.3, 1.7, None, "mossB", 1.6, 0.0, 0.6)
        h.shard((s * 1.7, 3.4, 6.4), (s * 0.25, 0.55, 1), 2.4, 0.8, "boneD", "bone")
        h.cube((s * 2.25, 4.2, 8.0), (0.9, 0.45, 0.6), "mossL", (0.2, s * 0.4, 0))
    nostrils(h, 0.6, 5.55, 4.6, 0.35)
    h.shard((0, 5.2, 4.8), (0, 0.6, 1), 1.3, 0.75, "boneD", "bone", 2)
    j = d("Jaw")
    jaw(j, 1, 2, 5, 2, "cream", False)
    for x, y, l in ((-0.9, 5.3, 0.6), (0, 5.4, 0.9), (0.9, 5.3, 0.6)):
        j.cube((x, y, 2.1 - l / 2), (0.7, 0.5, l), "mossB")
    t = d("Tail")
    segs(t, [(2, -5, -3, 2, 4), (1, -6, -5, 2, 3)], skin)
    for x, a in ((-1.1, -0.55), (0, 0), (1.1, 0.55)):
        t.cube((x, -6.9, 3.0 if x else 3.3), (0.9, 1.8, 0.45), "mossL" if x == 0 else "mossB", (0.35, 0, -a))
    t.cube((0, -4.6, 5.3), (1.8, 1.6, 0.8), "mossB")
    for n, s, y in (("FL", -1, (0, 1)), ("FR", 1, (0, 1)), ("BL", -1, (-4, -3)), ("BR", 1, (-4, -3))):
        leg = d("Leg" + n)
        leg4(leg, s, 2, 3, y, 3, skin, "mossB")
        leg.cube((s * 2.5, y[0] + 0.5, 1.55), (2.3, 2.3, 0.4), "brown" if False else "leather")
    return d


def amber_raptor():
    """Slim, long-necked raptor with big blocks of amber growing out of its back, tail and brow."""
    d = Dino("AmberRaptor")
    skin = blot("honey", "honeyD", 0.24)
    b = d("Body")
    b.rbox((-2, 2), (-3, 1), (4, 6), skin)
    belly(b, "cream", 1, z=4, y=(0, 4, 6))
    # the amber
    b.cube((-0.2, -1.9, 8.2), (2.9, 2.9, 2.9), "amberBlock", (0.5, 0.55, 0.3))
    b.cube((1.6, -0.4, 7.4), (1.7, 1.7, 2.3), "amberBlock", (-0.3, 0.45, 0.2))
    b.cube((-1.7, -0.2, 7.1), (1.3, 1.3, 1.8), "amberBlock", (-0.25, -0.6, 0))
    b.cube((1.2, -3.2, 6.9), (1.4, 1.4, 1.7), "amberBlock", (0.8, 0.35, 0))
    b.cube((-0.2, -1.9, 9.95), (0.9, 0.9, 0.5), "detailAmber", (0.5, 0.55, 0.3))
    b.cube((-1.5, -1.9, 8.6), (0.6, 0.8, 0.8), "dark", (0.5, 0.55, 0.3))  # a bug caught inside
    for s in (-1, 1):
        b.cube((s * 2.55, -1.6, 5.6), (0.55, 1.7, 1.5), "amberBlock", (0.4, 0, 0))
    h = d("Head")
    h.rbox((-1, 1), (0, 2), (6, 8), skin, 3)
    h.box((-1, 1), 2, (6, 8), "cream")
    h.rbox((-2, 2), (0, 3), (9, 11), skin)
    h.box((-1, 1), (4, 5), (9, 10), skin)
    for s in (-1, 1):
        eye(h, s, 2.5, 3.5, 9.45, 1.35, 1.65, "yellow", "honeyD", 1.8, 0.24)
    nostrils(h, 0.65, 5.55, 10.4, 0.35)
    teeth(h, 1.35, 3.9, 5.2, 9, 3, 0.4, 0.55)
    h.shard((0, 0.9, 11.6), (0, -0.65, 1), 2.8, 1.35, "amberBlock")
    h.shard((0.9, 0.5, 11.2), (0.6, -0.8, 0.7), 1.7, 0.8, "amberBlock", steps=2)
    h.cube((0, 0.55, 12.3), (0.4, 0.4, 0.4), "detailAmber", (0.6, 0, 0))
    jaw(d("Jaw"), 1, 1, 5, 8, "cream")
    t = d("Tail")
    segs(t, [(1, -4, -2, 4, 6), (1, -5, -4, 5, 6), (0, -6, -5, 6, 7)], skin)
    t.cube((0, -6.4, 7.9), (2.0, 2.0, 2.0), "amberBlock", (0.75, 0.4, 0.3))
    t.cube((0, -6.4, 9.25), (0.6, 0.6, 0.6), "detailAmber", (0.75, 0.4, 0.3))
    t.shard((0, -4.2, 6.8), (0, -0.4, 1), 1.6, 0.8, "amberBlock", steps=2)
    for n, s in (("L", -1), ("R", 1)):
        arm(d("Arm" + n), s, 2.55, 0.7, 6, "honey", "bone", 1.9, 1.7)
        leg = d("Leg" + n)
        leg2(leg, s, 1, 2, -1, 4, skin, "honeyD", "bone")
        leg.off = (s * 0.3, 0, 0)
        leg.cube((s * 2.6, -0.8, 3.6), (0.7, 1.1, 1.3), "amberBlock", (0.3, s * 0.3, 0))
    return d


# ------------------------------------------------------------------ Uncommon
def fern_leaf(p, s, y, base, w, h, x=1.2, lean=0.25):
    """One plate of a stego row, made of fern: the same pointed blade as a stego plate, with a midrib, herringbone
    veins and a notched edge. s: which row (-1 left, +1 right). w, h: width along the back and height, in cells."""
    core, vein, t = ("mossL", "fernA", 0.56) if s > 0 else ("fernL", "fernD", 0.66)
    at, rot = back_plate(p, s, y, base, w, h, core, "yellow", t, x, lean)
    p.cube(at + rot @ V((0, 0, h * 0.45)), (t + 0.24, 0.26, h * 0.86), "fernD", rot)

    def half(v):  # the blade's half width at this fraction of its height
        return w / 2 * next(f for a, b, f in PLATE if v <= b)
    for v in (0.14, 0.34, 0.54, 0.7):
        long = half(v + 0.14) * 1.05
        for e in (-1, 1):
            at2 = at + rot @ V((0, e * long / 2 * math.cos(0.7), h * v + long / 2 * math.sin(0.7)))
            p.cube(at2, (t + 0.16, long, 0.3), vein, rot @ Matrix.Rotation(e * 0.7, 3, "X"))
    for v in (0.29, 0.5, 0.68, 0.83):  # teeth along the edge, so it still reads as a fern
        for e in (-1, 1):
            p.cube(at + rot @ V((0, e * half(v), h * v)), (t - 0.12, 0.5, 0.5), core, rot @ Matrix.Rotation(0.785, 3, "X"))


def fern_stego():
    """High-backed stego carrying a whole fern garden, with a curled fiddlehead for a tail."""
    d = Dino("FernStego")
    skin = blot("fernA", "fernD", 0.22)
    b = d("Body")
    b.rbox((-2, 2), (-4, 1), (2, 4), skin)
    b.rbox((-2, 2), (-3, 0), (4, 5), skin)
    belly(b, "cream", 1, z=2)
    # two staggered rows of fern plates, tallest over the hips
    for side_, y, base, w, h in ((1, 0.6, 5.5, 2.3, 3.2), (-1, -1.05, 6.1, 2.8, 4.3), (1, -2.85, 5.7, 3.3, 5.45), (-1, -4.65, 5.0, 2.6, 3.9)):
        fern_leaf(b, side_, y, base, w, h)
    b.cube((0, 1.4, 5.8), (1.0, 0.5, 1.0), "orange")
    for dx, dz in ((-0.8, 0), (0.8, 0), (0, -0.8), (0, 0.8)):
        b.cube((dx, 1.35, 5.8 + dz), (0.75, 0.4, 0.75), "yellow", shade=2)
    h = d("Head")
    h.box((-1, 1), (1, 2), (2, 3), skin)
    h.rbox((-2, 2), (2, 4), (2, 5), skin)
    h.rbox((-1, 1), (5, 5), (2, 3), skin, 3)
    for s in (-1, 1):
        eye(h, s, 2.5, 4.5, 3.35, 1.35, 1.75, "orange", "fernD", 1.7, 0.1)
        h.cube((s * 2.7, 2.6, 3.6), (0.4, 1.9, 1.2), "fernL", (0.5, 0, 0))
        h.cube((s * 2.9, 2.0, 2.8), (0.4, 1.6, 0.8), "fernA", (-0.3, 0, 0))
        # curled sprout antennae
        for x, y, z, sy, sz in ((1.0, 3.0, 6.3, 0.55, 1.1), (1.2, 2.85, 7.15, 0.55, 1.0), (1.35, 3.0, 7.8, 0.75, 0.55), (1.45, 3.55, 7.65, 0.6, 0.6), (1.45, 3.65, 7.15, 0.45, 0.6)):
            h.cube((s * x, y, z), (0.55, sy, sz), "fernL")
        h.cube((s * 2.6, 4.0, 2.7), (0.2, 0.9, 0.6), "pink")
    nostrils(h, 0.65, 5.55, 3.4, 0.35)
    jaw(d("Jaw"), 1, 2, 5, 1, "cream", False)
    t = d("Tail")
    segs(t, [(1, -5, -3, 2, 4), (1, -6, -5, 2, 3)], skin)
    curl = [(0, -6.4, 2.9, 1.5), (0, -7.0, 3.8, 1.35), (0, -7.0, 5.0, 1.25), (0, -6.2, 5.9, 1.15), (0, -5.2, 5.8, 1.0), (0, -4.8, 5.0, 0.9), (0, -5.4, 4.5, 0.8)]
    for n, (x, y, z, r) in enumerate(curl):
        t.cube((x, y, z), (r * 0.9, r, r), "fernL" if n % 2 else "fernD", (n * 0.5, 0, 0))
    fern_leaf(t, 1, -5.95, 3.6, 1.9, 2.9, x=0.95, lean=0.35)
    for n, s, y in (("FL", -1, (0, 1)), ("FR", 1, (0, 1)), ("BL", -1, (-4, -2)), ("BR", 1, (-4, -2))):
        leg = d("Leg" + n)
        leg4(leg, s, 2, 3, y, 2 if n[0] == "F" else 3, skin, "fernD", "yellow")
        for x, yy, rz in ((s * 3.6, (y[0] + y[1]) / 2, 0), (s * 2.5, y[1] + 0.62, 0)):
            leg.cube((x, yy, 1.45), (0.35, 1.3, 1.1) if x == s * 3.6 else (1.5, 0.35, 1.1), "fernL")
            leg.cube((x, yy, 0.75), (0.34, 0.6, 0.6) if x == s * 3.6 else (0.6, 0.34, 0.6), "fernL")
    return d


def swift_raptor():
    """Built like an arrow: low flat neck, needle snout, long feathers all swept back."""
    d = Dino("SwiftRaptor")
    skin = blot("teal", "tealD", 0.28)
    b = d("Body")
    b.rbox((-1, 1), (-3, 1), (4, 6), skin, 3)
    belly(b, "mint", 1, z=4, y=(0, 4, 5))
    for s in (-1, 1):  # speed flashes
        b.cube((s * 1.6, -0.6, 5.9), (0.34, 3.6, 0.6), "orange", (0.12, 0, 0))
        b.cube((s * 1.6, -1.0, 5.0), (0.34, 2.4, 0.45), "yellow", (0.06, 0, 0))
    for n, y in enumerate((0.3, -0.9, -2.1)):
        b.cube((0, y - 0.8, 7.3 + n * 0.05), (0.5, 2.6, 0.7), "orange" if n % 2 == 0 else "yellow", (-0.48, 0, 0))
    h = d("Head")
    h.box((-1, 1), (-1, 3), (6, 7), skin)  # the neck runs back into the body so the joint never opens
    h.rbox((-1, 1), (2, 5), (7, 9), skin, 3)
    h.box((-1, 1), 6, 7, skin)
    h.box(0, (7, 8), 7, skin)
    h.cube((0, 6.6, 8.1), (1.7, 1.4, 0.55), "teal")
    for s in (-1, 1):
        eye(h, s, 1.5, 5.5, 7.7, 1.15, 1.45, "yellow", "orange", 1.7, 0.42)
    nostrils(h, 0.28, 8.55, 7.65, 0.22)
    teeth(h, 0.95, 6.2, 8.0, 7, 4, 0.32, 0.42, False)
    # crest of long swept feathers
    for x, l, up, col, ww in ((0, 5.0, 0.7, "orange", 1.3), (-0.95, 4.2, 0.45, "yellow", 1.1), (0.95, 4.2, 0.45, "yellow", 1.1)):
        a = V((x, 3.0, 9.4 - abs(x) * 0.4))
        dirv = V((x * 0.12, -1, up)).normalized()
        h.shard(a, dirv, l, ww, col, "orange" if col != "orange" else "yellow", 3, 0.75)
    jaw(d("Jaw"), 1, 2, 6, 6, "mint", False, tongue=False)
    d("Jaw").box(0, (7, 8), 6, "mint")
    d("Jaw").cube((0, 4.4, 7.0), (2.4, 4.0, 0.2), "red")
    t = d("Tail")
    segs(t, [(1, -4, -2, 5, 6), (0, -7, -4, 5, 5), (0, -8, -7, 6, 6)], skin)
    for s in (-1, 1):
        for y, l, col in ((-4.4, 2.2, "tealD"), (-5.5, 2.5, "yellow"), (-6.4, 2.8, "orange")):
            t.cube((s * (0.6 + l * 0.22), y - l * 0.36, 6.0 + l * 0.05), (1.1, l, 0.6), col, (0.1, 0, -s * 0.62))
    t.cube((0, -8.6, 6.8), (0.8, 2.0, 0.45), "orange", (-0.35, 0, 0))
    for n, s in (("L", -1), ("R", 1)):
        a = d("Arm" + n)
        arm(a, s, 1.95, 0.8, 5, "teal", "bone", 1.6, 1.5)
        for k, col in enumerate(("orange", "yellow", "tealD")):
            a.cube((s * 2.5, 0.0 - k * 0.55, 4.3 + k * 0.6), (0.45, 2.9 - k * 0.3, 0.75), col, (-0.28 - k * 0.1, 0, s * 0.12))
        leg = d("Leg" + n)
        xs = side(s, 1, 2)
        leg.rbox(xs, (-2, 0), (4, 5), skin, 3)
        leg.box(s * 2, (-2, -2), (2, 3), "tealD")
        leg.box(s * 2, (-1, -1), (1, 2), "tealD")
        leg.box(s * 2, (-1, 1), 0, "tealD")
        claws(leg, (s * 2,), 1.5, size=0.55)
        leg.cube((s * 2.05, 0.6, 1.2), (0.4, 0.5, 0.9), "bone", (-0.4, 0, 0))  # sickle claw
        leg.cube((s * 2.0, -3.0, 3.4), (0.35, 1.9, 0.6), "orange", (-0.5, 0, 0))
    return d


# ------------------------------------------------------------------ Rare
def shield_trike():
    """A walking fortress: a knight's kite shield for a frill, plated flanks and a spiked mace."""
    d = Dino("ShieldTrike")
    skin = blot("blueA", "blueD", 0.3)
    b = d("Body")
    b.rbox((-3, 3), (-4, 0), (2, 5), skin)
    belly(b, "cream", 2, z=2)
    for n, y in enumerate((-3.6, -1.9, -0.2)):  # three bands of armour
        b.cube((0, y, 6.25), (5.6, 1.45, 0.55), "steel")
        for s in (-1, 1):
            b.cube((s * 3.65, y, 4.6), (0.55, 1.45, 2.6), "steel")
            b.cube((s * 3.1, y, 5.9), (0.9, 1.45, 0.9), "steel", (0, s * 0.78, 0))
            b.cube((s * 4.0, y, 4.3), (0.35, 0.6, 0.6), "gold")
        b.shard((0, y, 6.4), (0, -0.25, 1), 1.5, 0.95, "gold", steps=2)
    h = d("Head")
    rows = {9: (-4, -3, 0, 3, 4), 8: range(-4, 5), 7: range(-4, 5), 6: range(-4, 5), 5: range(-3, 4), 4: range(-3, 4), 3: range(-2, 3), 2: range(-1, 2)}
    for k, xs in rows.items():
        for i in xs:
            rim = k >= 8 or i == min(xs) or i == max(xs) or k == 2 or (abs(i) == 3 and k in (4, 5)) or (abs(i) == 2 and k == 3)
            h.box(i, 1, k, "gold" if rim else "steel" if (i < 0) == (k >= 6) and i else "blueD")
    for x in (-4, 0, 4):
        h.cube((x, 1, 10.4), (0.75, 0.75, 1.0), "steel")
    for x, z in ((-4, 8), (4, 8), (-4, 6.5), (4, 6.5), (-3, 4.5), (3, 4.5)):
        h.cube((x, 1.62, z + 0.5), (0.6, 0.35, 0.6), "steel")
    star(h, (0, 1.75, 7.9), 1.45, "gold", "yellow", 0.5)
    h.rbox((-2, 2), (2, 4), (2, 5), skin)
    h.rbox((-1, 1), (5, 5), (2, 4), "steel", 3)
    h.cube((0, 5.55, 2.6), (1.4, 0.7, 1.2), "steel")
    h.box((-2, 2), 4, 5, "blueD")
    for s in (-1, 1):
        eye(h, s, 2.5, 4.5, 3.3, 1.35, 1.6, "yellow", "blueD", 1.6, 0.3)
        h.shard((s * 1.7, 3.6, 5.4), (s * 0.22, 0.75, 0.75), 3.6, 1.05, "bone", "gold")
        h.cube((s * 1.95, 4.25, 6.1), (1.0, 0.4, 1.0), "gold", (0.78, 0, 0))
    h.shard((0, 5.2, 4.7), (0, 0.45, 1), 1.9, 1.0, "bone", "gold")
    jaw(d("Jaw"), 1, 2, 5, 1, "cream", False)
    d("Jaw").cube((0, 5.62, 1.5), (1.3, 0.4, 0.8), "steel")
    t = d("Tail")
    segs(t, [(2, -5, -3, 2, 4), (1, -6, -5, 2, 3)], skin)
    t.cube((0, -5.6, 3.3), (3.5, 0.8, 2.6), "steel")
    t.rbox((-1, 1), (-8, -6), (2, 4), "iron", 3)
    for c, v in (((-1.6, -7, 3.5), (-1, 0, 0)), ((1.6, -7, 3.5), (1, 0, 0)), ((0, -7, 5.0), (0, 0, 1)), ((0, -8.5, 3.5), (0, -1, 0)),
                 ((0, -8.2, 4.8), (0, -0.7, 0.7)), ((0, -7, 2.0), (0, 0, -1))):
        t.shard(V(c) - V(v).normalized() * 0.15, v, 1.2, 0.85, "gold", steps=2)
    for n, s, y in (("FL", -1, (0, 1)), ("FR", 1, (0, 1)), ("BL", -1, (-4, -3)), ("BR", 1, (-4, -3))):
        leg = d("Leg" + n)
        leg4(leg, s, 2, 3, y, 3, skin, "blueD", "gold")
        leg.cube((s * 2.5, y[0] + 0.5, 1.5), (2.35, 2.35, 0.65), "steel")
        leg.cube((s * 3.75, y[0] + 0.5, 1.5), (0.3, 0.6, 0.45), "gold")
    return d


PLATE = ((0.0, 0.16, 0.5), (0.16, 0.42, 1.0), (0.42, 0.6, 0.78), (0.6, 0.76, 0.54), (0.76, 0.9, 0.32), (0.9, 1.0, 0.14))


def back_plate(p, s, y, base, w, h, mat, tip, t, x=1.1, lean=0.2):
    """A pointed stego plate standing on the back. s: which row (-1 left, +1 right), leaning outward."""
    rot = Matrix.Rotation(s * lean, 3, "Y")
    at, up = V((s * x, y, base)), rot @ V((0, 0, 1))
    for n, (a, b, f) in enumerate(PLATE):
        p.cube(at + up * (h * (a + b) / 2), (t - 0.015 * n, w * f, h * (b - a) + 0.04), tip if n == len(PLATE) - 1 else mat, rot)
    return at, rot


def painted_sun(p, s, at, rot, h, t, k):
    """A setting sun on the outer face of a plate: horizon, half disc with a glowing heart, three rays."""
    def put(u, v, du, dv, mat, depth, turn=0.0):
        p.cube(at + rot @ V((s * (t / 2 + depth), u * k, z + v * k)), (0.16, du * k, dv * k), mat, rot @ Matrix.Rotation(turn, 3, "X"))
    z = h * 0.2
    put(0, 0, 2.7, 0.36, "violet", 0.07)
    for dz, du, dv in ((0.48, 2.3, 0.62), (1.05, 1.8, 0.55), (1.5, 1.0, 0.4)):
        put(0, dz, du, dv, "yellow", 0.04)
    put(0, 0.62, 1.15, 0.75, "detailStar", 0.1)
    for a in (-0.82, 0.0, 0.82):
        put(math.sin(a) * 1.75, 1.1 + math.cos(a) * 1.55, 0.36, 0.85, "yellow", 0.04, -a)


def sunset_stego():
    """A stegosaurus at sunset: two rows of plates, yellow at the neck through orange and pink to purple on the
    tail, the setting sun painted on the two biggest, the biggest of all over the hips, and four tail spikes."""
    d = Dino("SunsetStego")

    def dusk(i, j, k):
        kk = k + (1 if wobble((i, j, 0), 0.6, 4.0) > 0.15 else 0)
        return "violet" if kk <= 1 else "magenta" if kk <= 3 else "coral"
    b = d("Body")
    b.rbox((-2, 2), (-4, 1), (2, 5), dusk)
    b.rbox((-2, 2), (-3, 0), (6, 6), dusk)  # the arched back, highest at the hips
    belly(b, "peach", 1, z=2)
    back_plate(b, 1, 0.5, 5.4, 1.9, 3.7, "orange", "yellow", 0.72)
    for s, y, base, w, h, mat, tip, k in ((-1, -1.05, 6.3, 2.3, 5.0, "coral", "yellow", 0.56), (1, -2.8, 6.3, 2.9, 7.0, "pink", "peach", 0.68)):
        at, rot = back_plate(b, s, y, base, w, h, mat, tip, 0.86)
        painted_sun(b, s, at, rot, h, 0.86, k)
    back_plate(b, -1, -4.65, 5.2, 2.2, 4.6, "magenta", "pink", 0.72)
    h = d("Head")
    h.box((-1, 1), (1, 2), (2, 3), dusk)
    h.rbox((-2, 2), (2, 4), (2, 5), lambda i, j, k: "orange" if k >= 5 else "coral")
    h.rbox((-1, 1), (5, 5), (2, 3), "coral", 3)
    for s in (-1, 1):
        eye(h, s, 2.5, 4.5, 3.3, 1.4, 1.75, "purple", "magenta", 1.7, 0.14)
    nostrils(h, 0.65, 5.55, 3.4, 0.35)
    h.cube((0, 4.62, 5.25), (0.8, 0.3, 0.8), "detailStar", (0, 0.785, 0))  # a little sun on the brow
    back_plate(h, -1, 3.25, 5.7, 1.5, 2.3, "yellow", "peach", 0.66, x=0.9)
    back_plate(h, 1, 1.85, 4.8, 1.8, 3.4, "yellow", "peach", 0.66, x=0.9)
    jaw(d("Jaw"), 1, 2, 5, 1, "peach", False)
    t = d("Tail")
    segs(t, [(1, -5, -3, 2, 4), (1, -6, -5, 2, 3), (0, -7, -6, 2, 3)], dusk)
    back_plate(t, 1, -6.0, 3.6, 1.8, 3.4, "purple", "pink", 0.66, x=0.85)
    for s in (-1, 1):  # tail spikes
        t.shard((s * 0.5, -6.6, 3.2), (s * 0.72, -0.5, 0.95), 3.4, 0.95, "bone", "yellow", 3)
        t.shard((s * 0.4, -7.2, 2.6), (s * 0.6, -1.0, 0.36), 3.1, 0.9, "bone", "yellow", 3)
    for n, s, y in (("FL", -1, (0, 1)), ("FR", 1, (0, 1)), ("BL", -1, (-4, -2)), ("BR", 1, (-4, -2))):
        leg = d("Leg" + n)
        leg4(leg, s, 1, 2, y, 3, dusk, "violet", "yellow")
        leg.off = (s * 0.42, 0, 0)
    return d


def wing_feathers(w, s, x0, n, z0, rise, lead, sweep, cols, cover, length=4.0, step=1.0):
    """Feathered wing: a stepped arm along the front, flight feathers trailing back, coverts on top."""
    for k in range(n):
        x = s * (x0 + k * step)
        z = z0 + k * rise
        y = lead - 0.22 * max(0, k - n * 0.45) ** 1.5
        w.cube((x, y, z), (step + 0.12, 1.5, 0.95), cover)
        ln = length * (0.75 + 0.45 * math.sin(math.pi * min(1, (k + 1) / n) * 0.8)) * (1 if k < n - 1 else 0.85)
        yaw = -s * sweep * k / n
        rot = (0, -s * math.atan(rise / step), yaw)
        mid = V((x + s * math.sin(sweep * k / n) * ln * 0.45, y - 0.5 - math.cos(sweep * k / n) * ln / 2, z - 0.12 - (k % 2) * 0.1))
        w.cube(mid, (step * 0.92, ln, 0.36), cols[k % len(cols)], rot)
        w.cube((x, y - 1.0, z + 0.3 - (k % 2) * 0.08), (step * 0.94, 1.7, 0.34), "cloudW" if k % 2 else "skyA", rot)


def sky_ptero():
    """A bird of the clouds: feathered wings, long sunny beak, swept crest and puffs round its feet."""
    d = Dino("SkyPtero")
    skin = blot("skyA", "skyD", 0.34)
    b = d("Body")
    b.rbox((-2, 2), (-2, 1), (3, 6), skin)
    belly(b, "cloudW", 1, z=3, y=(0, 3, 5))
    for x, y, z, r in ((-1.7, 1.4, 6.2, 1.3), (-0.6, 1.9, 6.0, 1.5), (0.7, 1.9, 6.1, 1.4), (1.8, 1.3, 6.3, 1.2), (0, -1.9, 6.6, 1.2)):
        b.cube((x, y, z), (r, r, r), "cloudW")
    h = d("Head")
    h.box((-1, 1), (-2, 1), (6, 8), skin)
    h.rbox((-2, 2), (-1, 3), (7, 10), skin)
    h.box((-1, 1), (4, 4), 7, "orange")
    h.box(0, (4, 5), 8, "orange")
    h.box(0, (5, 7), 7, "orange")
    h.cube((0, 7.75, 6.8), (0.7, 0.7, 0.9), "orange")
    h.cube((0, 4.4, 9.1), (0.8, 1.4, 0.35), "yellow")
    for s in (-1, 1):
        eye(h, s, 2.5, 3.5, 8.0, 1.45, 1.9, "skyD", "skyD", 2.0, 0.12)
    for x, l, up, col, ww in ((0, 4.0, 0.95, "orange", 1.0), (-0.9, 3.3, 0.65, "yellow", 0.8), (0.9, 3.3, 0.65, "yellow", 0.8), (0, 2.8, 0.35, "skyD", 0.8)):
        h.shard((x, 0.4, 10.4 - abs(x) * 0.3), (x * 0.18, -1, up), l, ww, col, "cloudW" if col == "skyD" else None, 3, 0.6)
    jaw(d("Jaw"), 1, 1, 5, 6, "yellow", False, tongue=False)
    d("Jaw").box(0, 6, 6, "yellow")
    d("Jaw").cube((0, 3.3, 7.0), (2.4, 4.0, 0.2), "red")
    t = d("Tail")
    segs(t, [(1, -4, -2, 3, 4)], skin)
    for k, col in enumerate(("orange", "yellow", "cloudW", "yellow", "orange")):
        a = (k - 2) * 0.33
        t.cube((math.sin(a) * 2.2, -5.2 - (0.5 if k == 2 else 0), 4.0 + (2 - abs(k - 2)) * 0.12), (0.85, 2.9, 0.34), col, (-0.18, 0, a))
    for x in (-1, 0, 1):
        t.cube((x, -3.8, 4.9 - abs(x) * 0.3), (1.2, 1.2, 1.1), "cloudW")
    for n, s in (("L", -1), ("R", 1)):
        w = d("Wing" + n)
        w.cube((s * 2.2, 0.0, 5.6), (2.4, 2.0, 2.4), "skyD")  # shoulder
        wing_feathers(w, s, 3.0, 6, 5.2, 0.62, 0.6, 0.55, ("skyD", "skyA"), "skyA", 3.9)
        w.cube((s * 2.6, 0.4, 5.1), (1.4, 1.8, 1.2), "cloudW")
        leg = d("Leg" + n)
        leg.rbox(side(s, 1, 2), (-2, 0), (2, 3), skin, 3)
        leg.box(s * 2, (-1, -1), 1, "orange")
        leg.box(s * 2, (-1, 1), 0, "orange")
        claws(leg, (s * 2,), 1.5, size=0.5)
        leg.cube((s * 1.35, 0.9, 0.3), (0.6, 0.9, 0.55), "orange")
        leg.cube((s * 2.65, 0.9, 0.3), (0.6, 0.9, 0.55), "orange")
        for x, y, z, r in ((2.6, -1.4, 1.8, 1.3), (1.6, -2.0, 1.7, 1.1), (2.8, -0.2, 1.9, 0.9)):
            leg.cube((s * x, y, z), (r, r, r), "cloudW")
    return d


# ------------------------------------------------------------------ Epic
def river_spino():
    """Low river hunter: its sail is a breaking wave with white foam, its tail a paddle, a lily rides along."""
    d = Dino("RiverSpino")
    skin = blot("river", "riverD", 0.22)
    b = d("Body")
    b.rbox((-2, 2), (-3, 1), (2, 4), skin)
    belly(b, "mint", 1, z=2)
    wave = {5: (-4, 0), 6: (-3, 0), 7: (-2, 1), 8: (-1, 2), 9: (0, 2)}
    for k, (y0, y1) in wave.items():
        b.box(0, (y0, y1), k, "riverD" if k < 6 else "wave")
    b.box(0, 3, (7, 8), "wave")
    b.box(0, -5, 5, "wave")
    for y, z, r in ((-4.6, 6.4, 0.9), (-3.4, 7.3, 1.0), (-2.3, 8.3, 1.05), (-1.1, 9.4, 1.15), (0.2, 10.15, 1.25), (1.6, 10.2, 1.2), (2.8, 9.5, 1.15), (3.3, 8.4, 1.0), (3.1, 7.3, 0.8), (2.3, 7.1, 0.55)):
        b.cube((0, y, z), (0.95, r, r), "cloudW")
    for s in (-1, 1):
        for y, z in ((-2.2, 6.2), (-1.0, 7.2), (0.2, 8.1), (1.4, 8.6)):
            b.cube((s * 0.55, y, z), (0.3, 0.8, 0.8), "cloudW")
        for y0, z0 in ((-2.6, 4.9), (-1.0, 4.9), (0.6, 4.9)):  # coral spines
            b.cube((s * 0.62, y0 + 0.5, z0 + 0.9), (0.34, 0.45, 2.2), "fin", (-0.55, 0, 0))
    h = d("Head")
    h.box((-1, 1), (1, 2), (3, 4), skin)
    h.rbox((-2, 2), (2, 4), (3, 5), skin, 3)
    h.box((-1, 1), (5, 6), 3, skin)
    h.rbox((-1, 1), (7, 8), 3, skin, 3)
    h.box(0, (5, 6), 4, skin)
    belly(h, "mint", 0, z=3)
    for s in (-1, 1):
        eye(h, s, 2.5, 4.5, 3.7, 1.3, 1.5, "yellow", "riverD", 1.7, 0.34)
        h.shard((s * 2.2, 2.6, 4.6), (s * 0.75, -0.7, 0.45), 2.6, 0.95, "fin", "orange", 3, 0.45)
        h.shard((s * 2.2, 2.4, 3.6), (s * 0.85, -0.65, -0.05), 2.0, 0.8, "fin", "orange", 2, 0.45)
    h.shard((0, 3.2, 5.8), (0, -0.55, 1), 1.9, 1.0, "fin", "orange", 3, 0.5)
    nostrils(h, 0.45, 8.55, 3.65, 0.4)
    teeth(h, 1.25, 5.2, 8.1, 3, 4, 0.36, 0.6, False)
    j = d("Jaw")
    jaw(j, 1, 2, 7, 2, "mint", False)
    j.cube((0, 8.0, 2.55), (2.3, 1.0, 0.9), "mint")
    for x in (-0.8, 0.8):
        j.cube((x, 8.35, 3.1), (0.35, 0.35, 0.7), "bone", shade=2)
    t = d("Tail")
    segs(t, [(1, -5, -3, 2, 4), (0, -9, -5, 3, 3)], skin)
    for k, (z0, z1) in enumerate(((3.6, 5.6), (3.8, 6.2), (3.9, 6.4), (3.4, 5.6))):
        y = -5.6 - k
        t.cube((0, y, (z0 + z1) / 2), (0.55, 1.05, z1 - z0), "fin" if k % 2 else "wave")
        t.cube((0, y - 0.15, 2.45 - (0.3 if k in (1, 2) else 0)), (0.55, 1.05, 1.1), "wave" if k % 2 else "fin")
    t.cube((0, -4.2, 5.2), (3.2, 2.6, 0.35), "mossA")
    t.cube((0, -4.2, 5.45), (2.2, 1.8, 0.35), "mossL")
    for dx, dy in ((-0.55, 0), (0.55, 0), (0, -0.55), (0, 0.55)):
        t.cube((dx, -4.2 + dy, 5.95), (0.65, 0.65, 0.55), "pink", shade=2)
    t.cube((0, -4.2, 6.25), (0.55, 0.55, 0.55), "yellow", shade=2)
    for n, s in (("L", -1), ("R", 1)):
        a = d("Arm" + n)
        arm(a, s, 2.6, 0.7, 4, "river", "bone", 1.8, 1.4)
        a.cube((s * 3.3, 0.6, 3.2), (0.3, 1.6, 1.0), "fin", (-0.45, 0, 0))
        leg = d("Leg" + n)
        xs = side(s, 2, 3)
        leg.rbox(xs, (-3, -1), (1, 3), skin, 3)
        leg.box(xs, (-2, 0), 0, "riverD")
        leg.cube((s * 2.5, 0.9, 0.22), (2.9, 1.0, 0.42), "fin")
        claws(leg, (s * 1.6, s * 2.5, s * 3.4), 1.35, 0.25, size=0.36)
    return d


def tyrant_rex():
    """The scarred old king: gold crown, ragged red cape, iron collar and a war mace of a tail."""
    d = Dino("TyrantRex")
    skin = blot("brown", "brownD", 0.2)
    b = d("Body")
    b.rbox((-3, 3), (-4, 2), (4, 9), skin)
    b.rbox((-2, 2), (-3, 0), (10, 10), skin)
    belly(b, "tan", 2, z=4, y=(1, 4, 8))
    # cape
    for j in range(-5, 2):
        b.cube((0, j, 10.55 if -3 <= j <= 0 else 10.1), (6.4, 1.05, 0.5), "red")
        for s in (-1, 1):
            drop = (4.6, 3.6, 5.0, 3.2, 4.4, 2.8, 3.4)[(j + 5 + (s > 0) * 3) % 7]
            b.cube((s * 3.75, j, 10.0 - drop / 2), (0.45, 1.05, drop), "red" if j % 2 else "magenta")
            b.cube((s * 3.3, j, 10.0), (1.0, 1.05, 0.9), "red", (0, s * 0.6, 0))
            b.cube((s * 3.95, j, 10.25 - drop), (0.3, 0.7, 0.45), "gold")
    for x in (-3, -1.5, 0, 1.5, 3):
        b.cube((x, -5.6, 8.7 - (abs(x) % 2)), (1.45, 0.45, 3.0 + abs(x) % 2), "red")
    for y in (-2.6, -0.6):
        b.shard((0, y, 10.6), (0, -0.5, 1), 2.1, 1.2, "iron", "steel", 3)
    h = d("Head")
    h.rbox((-2, 2), (1, 4), (8, 10), skin, 3)
    h.rbox((-3, 3), (2, 6), (10, 13), skin)
    h.rbox((-2, 2), (7, 9), (10, 11), skin, 3)
    h.box((-1, 1), (7, 8), 12, skin)
    for s in (-1, 1):
        eye(h, s, 3.5, 6.5, 11.1, 1.45, 1.6, "red", "brownD", 2.2, 0.42)
        h.shard((s * 3.2, 2.8, 11.0), (s * 0.8, -0.55, 0.2), 2.0, 1.0, "tan")
    for k in range(3):  # three claw scars across one eye
        h.cube((3.68, 4.0 + k * 0.7, 11.6), (0.28, 0.32, 2.6), "tan", (0.5, 0, 0))
    nostrils(h, 1.2, 9.55, 11.4, 0.55)
    teeth(h, 2.35, 7.0, 9.2, 10, 4, 0.55, 0.95)
    h.shard((0, 8.6, 11.8), (0, -0.2, 1), 1.1, 0.7, "tan", steps=2)
    # collar
    h.cube((0, 2.6, 8.55), (6.4, 4.2, 0.9), "iron")
    for s in (-1, 1):
        for y in (1.6, 3.6):
            h.shard((s * 3.1, y, 8.55), (s, 0, -0.05), 1.3, 0.7, "steel", steps=2)
    h.cube((0, 4.9, 8.4), (1.2, 0.7, 1.2), "fin", (0, 0.785, 0))
    # crown
    h.cube((0, 3.9, 14.45), (5.0, 4.4, 0.9), "gold")
    for x, y, tall in ((-2.1, 5.7, 1.3), (0, 5.8, 2.0), (2.1, 5.7, 1.3), (-2.2, 2.1, 1.3), (2.2, 2.1, 1.3), (0, 2.0, 1.3), (-2.3, 3.9, 1.0), (2.3, 3.9, 1.0)):
        h.cube((x, y, 14.9 + tall / 2), (0.8, 0.8, tall), "gold")
        h.cube((x, y, 15.1 + tall), (0.55, 0.55, 0.55), "detailCyan" if x == 0 else "fin", (0.6, 0.6, 0))
    h.cube((0, 6.15, 14.45), (1.0, 0.3, 0.8), "fin")
    jaw(d("Jaw"), 2, 3, 9, 9, "tan", True, 0.6)
    d("Jaw").box((-1, 1), (3, 7), 8, "tan")
    t = d("Tail")
    segs(t, [(2, -6, -3, 5, 8), (1, -8, -6, 5, 7), (1, -9, -8, 6, 7)], skin)
    t.cube((0, -7.0, 6.6), (3.8, 0.9, 3.8), "gold")
    t.rbox((-2, 2), (-11, -9), (5, 9), "iron")
    for c, v in (((-2.4, -10, 7.5), (-1, 0, 0)), ((2.4, -10, 7.5), (1, 0, 0)), ((0, -10, 9.8), (0, 0, 1)), ((0, -11.4, 7.5), (0, -1, 0)), ((0, -10, 5.2), (0, 0, -1))):
        t.shard(V(c) - V(v) * 0.2, v, 1.5, 1.0, "steel", steps=2)
    for n, s in (("L", -1), ("R", 1)):
        a = d("Arm" + n)
        arm(a, s, 3.9, 2.2, 7, "brown", "bone", 2.2, 2)
        a.cube((s * 4.2, 2.0, 7.6), (1.5, 2.0, 1.1), "iron")
        a.shard((s * 4.6, 2.0, 7.9), (s * 0.6, 0, 1), 1.4, 0.7, "gold", steps=2)
        leg = d("Leg" + n)
        leg2(leg, s, 2, 4, -1, 6, skin, "brownD", "bone", 3)
        leg.cube((s * 3.0, -0.9, 1.6), (3.5, 2.5, 0.7), "gold")
        leg.cube((s * 4.6, -1.0, 4.6), (0.4, 2.4, 2.4), "iron")
        leg.cube((s * 4.9, -1.0, 4.6), (0.3, 0.8, 0.8), "gold")
    return d


# ------------------------------------------------------------------ Legendary
def frost_rex():
    """A hunched glacier beast: ice crown, a mountain of crystals on its shoulders and a beard of icicles."""
    d = Dino("FrostRex")
    skin = blot("frost", "frostD", 0.24)
    b = d("Body")
    b.rbox((-3, 3), (-4, 2), (4, 8), skin)
    b.rbox((-3, 3), (-2, 2), (8, 9), skin)
    belly(b, "cloudW", 2, z=4, y=(1, 4, 7))
    b.rbox((-3, 3), (-2, 1), (10, 10), "cloudW")
    for s in (-1, 1):
        for j, drop in ((-2, 1.6), (-1, 2.8), (0, 1.2), (1, 2.2)):
            b.cube((s * 3.62, j, 10.0 - drop / 2), (0.45, 0.95, drop), "cloudW")
    for base, v, l, w, m in (((0, -0.6, 10.6), (0, -0.45, 1), 5.0, 2.4, "iceD"), ((-1.9, 0.4, 10.3), (-0.55, -0.2, 1), 3.8, 1.8, "ice"),
                             ((2.0, -0.2, 10.3), (0.6, -0.3, 1), 4.2, 1.9, "ice"), ((-1.4, -2.2, 9.8), (-0.35, -0.7, 1), 3.4, 1.6, "ice"),
                             ((1.3, -2.6, 9.4), (0.3, -0.85, 0.8), 3.0, 1.5, "iceD"), ((-3.2, -0.8, 9.0), (-1, -0.3, 0.6), 2.4, 1.3, "iceD"),
                             ((3.2, 0.6, 9.0), (1, -0.1, 0.55), 2.4, 1.3, "iceD")):
        b.shard(base, v, l, w, m, "cloudW", 3)
    b.cube((0, -0.6, 11.1), (0.7, 2.6, 0.7), "detailCyan")
    h = d("Head")
    h.rbox((-2, 2), (2, 4), (6, 8), skin, 3)
    h.rbox((-3, 3), (3, 7), (7, 10), skin)
    h.rbox((-2, 2), (8, 9), (7, 8), skin, 3)
    h.box((-1, 1), (8, 8), 9, skin)
    for s in (-1, 1):
        eye(h, s, 3.5, 7.5, 8.05, 1.45, 1.7, "detailCyan", "cloudW", 2.2, 0.45)
        h.shard((s * 3.2, 4.4, 9.6), (s * 0.95, -0.15, 0.55), 2.6, 1.15, "iceD", "ice")
    nostrils(h, 1.0, 9.55, 8.4, 0.5)
    teeth(h, 2.35, 7.9, 9.2, 7, 3, 0.55, 0.95, True, "cloudW")
    # the crown: a deep blue circlet with upright ice points, readable as a crown from far off
    for x, y, sx, sy in ((0, 7.2, 6.2, 0.7), (0, 2.9, 6.2, 0.7), (-2.75, 5.05, 0.7, 3.7), (2.75, 5.05, 0.7, 3.7)):
        h.cube((x, y, 11.55), (sx, sy, 1.15), "blueA")
    for x, y, l, w in ((0, 7.25, 4.2, 1.25), (-2.7, 7.2, 3.0, 1.1), (2.7, 7.2, 3.0, 1.1), (-2.75, 5.0, 2.0, 0.9), (2.75, 5.0, 2.0, 0.9),
                       (-2.7, 2.95, 2.8, 1.05), (2.7, 2.95, 2.8, 1.05), (0, 2.9, 3.4, 1.1)):
        h.shard((x, y, 12.0), (x * 0.05, (y - 5.05) * 0.04, 1), l, w, "iceD", "cloudW", 3)
    h.cube((0, 7.65, 11.6), (0.9, 0.35, 0.9), "detailCyan", (0, 0.785, 0))
    j = d("Jaw")
    jaw(j, 2, 4, 9, 6, "frostD", True, 0.6)
    for x, y, l in ((0, 9.5, 2.6), (-1.1, 9.4, 1.7), (1.1, 9.4, 1.9), (-2.2, 9.0, 1.2), (2.2, 9.0, 1.1), (-2.4, 7.6, 1.0), (2.4, 7.4, 1.1), (0, 8.2, 1.6)):
        j.shard((x, y, 6.15), (0, 0.05, -1), l, 0.9, "ice", "cloudW", 3)
    t = d("Tail")
    segs(t, [(2, -6, -3, 4, 7), (1, -8, -6, 4, 6), (0, -9, -8, 5, 6)], skin)
    for y, z, l in ((-4.2, 7.8, 2.2), (-6.4, 6.8, 1.8)):
        t.shard((0, y, z), (0, -0.55, 1), l, 1.25, "iceD", "cloudW")
    t.rbox((-1, 1), (-10, -8), (5, 7), "iceD")
    for v in ((-1, -0.2, 0.2), (1, -0.2, 0.2), (0, -0.4, 1), (0, -1, 0), (-0.7, -0.7, -0.5), (0.7, -0.7, -0.5)):
        t.shard(V((0, -9, 6.5)) + V(v).normalized() * 1.1, v, 2.0, 1.15, "ice", "cloudW")
    for n, s in (("L", -1), ("R", 1)):
        a = d("Arm" + n)
        arm(a, s, 3.9, 2.0, 7, "frost", "iceD", 2.1, 2)
        a.shard((s * 4.3, 1.8, 7.0), (s * 0.8, -0.3, 0.8), 2.0, 1.0, "ice", "cloudW")
        leg = d("Leg" + n)
        leg2(leg, s, 2, 4, -1, 5, skin, "frostD", "iceD", 3)
        leg.cube((s * 3.0, -1.0, 1.55), (3.5, 2.6, 0.9), "cloudW")
        for dx, dy in ((-1.3, 1.3), (1.3, 1.3), (1.6, -0.5), (0, -1.6)):
            leg.cube((s * 3.0 + dx, -1.0 + dy, 1.0), (0.6, 0.6, 0.8), "cloudW")
        leg.shard((s * 4.3, -1.2, 4.4), (s * 0.8, -0.4, 0.7), 1.8, 0.9, "iceD", "ice", 2)
    return d


def magma_rex():
    """A walking volcano: a smoking crater on its back, lava cracks, ram horns and underbite tusks."""
    d = Dino("MagmaRex")
    skin = blot("char", "charD", 0.1, 0.36)
    b = d("Body")
    b.rbox((-3, 3), (-4, 2), (4, 9), skin)
    belly(b, "basalt", 2, z=4, y=(1, 4, 8))
    for k, hw, y0, y1 in ((10, 3, -4, 1), (11, 3, -4, 0), (12, 2, -3, 0), (13, 2, -3, -1)):
        b.rbox((-hw, hw), (y0, y1), k, blot("met", "metD", 0.05, 0.6, 5.0), 2)
    for x, y in ((-1, -3), (1, -3), (-1, -1), (1, -1), (-2, -2), (2, -2), (0, -3), (0, -1)):
        b.cube((x, y, 14.45), (1.05, 1.05, 1.1), "met")
    b.cube((0, -2, 14.2), (2.6, 1.7, 0.45), "detailLava")
    b.cube((0.2, -2.0, 15.2), (1.1, 1.0, 1.6), "detailLava", (0.0, 0.25, 0.2))
    b.cube((0.6, -2.1, 16.4), (0.8, 0.8, 1.2), "detailFire", (0, 0.35, 0.4))
    b.cube((-0.9, -1.7, 15.4), (0.75, 0.75, 1.5), "detailFire", (0, -0.35, 0))
    b.cube((0.0, -3.0, 17.3), (1.0, 1.0, 1.0), "metD", (0.5, 0.5, 0.2))
    b.cube((-0.9, -3.8, 18.1), (0.7, 0.7, 0.7), "met", (0.3, 0.6, 0.5))
    for c, sz in (((1.75, -3.4, 14.0), (0.9, 0.9, 0.4)), ((-2.6, -1.6, 13.3), (0.6, 0.9, 1.9)), ((-2.62, -1.6, 12.2), (1.5, 0.9, 0.4)),
                  ((-3.6, -1.6, 11.3), (0.45, 0.8, 1.9)), ((2.62, -3.0, 13.0), (0.55, 0.8, 1.6)), ((3.55, -3.0, 11.2), (0.45, 0.8, 2.0)),
                  ((0.5, 0.62, 12.4), (0.8, 0.45, 2.4)), ((0.9, 1.62, 10.6), (0.7, 0.45, 1.9))):
        b.cube(c, sz, "detailLava")
    for s in (-1, 1):  # cracks running down the flanks
        for y, z, ly, lz in ((-2.8, 8.6, 0.45, 2.0), (-2.2, 7.4, 1.4, 0.45), (-1.4, 6.4, 0.45, 2.2), (-0.4, 5.6, 1.7, 0.45), (0.5, 6.8, 0.45, 2.6), (1.2, 8.0, 1.2, 0.45), (-3.6, 6.2, 0.45, 1.6)):
            b.cube((s * 3.53, y, z), (0.16, ly, lz), "detailLava" if lz > 1 else "detailFire")
    h = d("Head")
    h.rbox((-2, 2), (1, 4), (7, 10), skin, 3)
    h.rbox((-3, 3), (2, 6), (9, 12), skin)
    h.rbox((-2, 2), (7, 9), (9, 10), skin, 3)
    h.box((-2, 2), 6, 13, "charD")
    for s in (-1, 1):
        eye(h, s, 3.5, 6.5, 10.05, 1.45, 1.6, "detailFire", "charD", 2.1, 0.52)
        # ram horns that curl out, back and forward again
        for c, sz, m in (((3.6, 3.6, 12.4), (1.8, 1.6, 1.6), "charD"), ((4.9, 3.0, 12.8), (1.6, 1.6, 1.5), "charD"), ((5.7, 2.9, 11.8), (1.3, 1.5, 1.6), "basalt"),
                         ((5.9, 3.5, 10.7), (1.15, 1.3, 1.3), "orange"), ((5.9, 4.8, 10.5), (0.9, 1.5, 0.9), "orange"), ((5.85, 6.0, 10.8), (0.65, 1.2, 0.65), "yellow")):
            h.cube((s * c[0], c[1], c[2]), sz, m, (0, s * 0.15, 0))
        h.cube((s * 3.55, 4.0, 9.7), (0.16, 2.2, 0.4), "detailLava")
    nostrils(h, 1.1, 9.55, 10.45, 0.6)
    h.cube((0, 8.2, 11.05), (0.4, 2.6, 0.16), "detailLava")
    teeth(h, 2.35, 7.0, 9.1, 9, 3, 0.55, 0.9)
    j = d("Jaw")
    jaw(j, 2, 3, 9, 8, "charD", False)
    j.box((-1, 1), (3, 7), 7, "basalt")
    j.cube((0, 6.2, 9.05), (2.2, 4.6, 0.2), "detailLava")
    for s in (-1, 1):
        j.shard((s * 2.55, 8.9, 8.5), (s * 0.3, 0.45, 1), 1.9, 0.95, "bone", "boneD")
        j.cube((s * 2.62, 6.4, 9.05), (0.45, 0.55, 1.0), "bone")
        j.cube((s * 1.2, 9.55, 7.7), (0.45, 0.2, 1.7 if s > 0 else 1.1), "detailLava")
    t = d("Tail")
    for hw, y0, y1, z0, z1 in ((2, -6, -4, 4, 8), (1, -8, -7, 4, 7), (1, -10, -9, 5, 7), (0, -11, -11, 6, 7)):
        t.rbox((-hw, hw), (y0, y1), (z0, z1), skin, 3)
        t.cube((0, (y0 + y1) / 2 - 0.3, z1 + 1.25), (0.8, 0.8, 0.8), "basalt", (0.7, 0, 0))
    for y, hw, z0, z1 in ((-6.5, 1.3, 4.8, 6.8), (-8.5, 1.0, 5.0, 6.6), (-3.5, 1.6, 4.8, 7.2)):
        t.cube((0, y, (z0 + z1) / 2), (hw * 2, 0.6, z1 - z0), "detailLava")
    t.cube((0, -12.0, 7.0), (1.2, 1.2, 1.2), "detailLava", (0.6, 0.5, 0))
    t.cube((0, -12.3, 8.0), (0.65, 0.65, 0.9), "detailFire", (0.5, 0, 0))
    for n, s in (("L", -1), ("R", 1)):
        a = d("Arm" + n)
        arm(a, s, 3.9, 2.2, 7, "char", "detailFire", 2.2, 2)
        a.cube((s * 4.5, 2.0, 7.0), (0.35, 1.0, 0.45), "detailLava")
        leg = d("Leg" + n)
        leg2(leg, s, 2, 4, -1, 5, skin, "charD", "boneD", 3)
        leg.cube((s * 3.0, -1.0, 1.5), (3.3, 2.4, 0.4), "detailLava")
        leg.cube((s * 4.6, -1.0, 4.3), (0.6, 2.0, 2.0), "basalt")
        leg.cube((s * 4.95, -1.0, 4.3), (0.16, 0.45, 1.4), "detailFire")
    return d


def crystal_spino():
    """A river dragon turned to gemstone: its sail is a fan of tall standing crystals."""
    d = Dino("CrystalSpino")
    skin = blot("cviolet", "cvioletD", 0.22)
    b = d("Body")
    b.rbox((-2, 2), (-4, 1), (2, 4), skin)
    belly(b, "mint", 1, z=2)
    cols = ("aqua", "rose", "aqua", "lilac", "aqua", "rose", "aqua")
    heights = (2.6, 3.9, 5.0, 5.9, 5.1, 4.0, 2.7)
    for n, (col, l) in enumerate(zip(cols, heights)):
        y = -4.0 + n * 0.9
        lean = -0.55 + n * 0.15
        b.shard((0, y, 4.6), (0, lean, 1), l + 0.6, 1.5, col, "white" if n % 2 else None, 3, 0.7)
    for s in (-1, 1):
        for y, l, col in ((-3.0, 1.8, "rose"), (-1.4, 2.3, "lilac"), (0.2, 1.7, "rose")):
            b.shard((s * 1.7, y, 4.5), (s * 0.6, -0.35, 1), l, 0.8, col, steps=2)
        b.cube((s * 2.55, -1.6, 3.6), (0.16, 3.4, 0.35), "detailCyan")
    h = d("Head")
    h.box((-1, 1), (1, 2), (3, 4), skin)
    h.rbox((-2, 2), (2, 5), (3, 5), skin, 3)
    h.box((-1, 1), (6, 7), 3, skin)
    h.box(0, 6, 4, skin)
    h.rbox((-1, 1), (8, 9), 3, skin, 3)
    h.cube((0, 8.5, 4.3), (0.7, 0.7, 0.9), "aqua", (0.5, 0, 0))
    belly(h, "mint", 0, z=3)
    for s in (-1, 1):
        eye(h, s, 2.5, 5.5, 3.7, 1.3, 1.5, "detailCyan", "cvioletD", 1.8, 0.34)
        h.shard((s * 1.6, 3.0, 5.2), (s * 0.3, -1, 0.8), 3.0, 1.0, "aqua", "white", 3)
        h.shard((s * 2.2, 3.0, 4.0), (s * 0.5, -1, 0.1), 2.0, 0.8, "rose", steps=2)
    h.shard((0, 3.4, 5.8), (0, -0.5, 1), 2.6, 1.0, "rose", "white", 3)
    teeth(h, 1.25, 6.2, 9.0, 3, 5, 0.34, 0.65, False, "white")
    j = d("Jaw")
    jaw(j, 1, 2, 8, 2, "mint", False)
    j.cube((0, 9.0, 2.5), (2.2, 1.0, 1.0), "mint")
    j.shard((0, 9.0, 2.2), (0, 0.25, -1), 1.3, 0.8, "aqua", steps=2)
    t = d("Tail")
    segs(t, [(1, -6, -4, 2, 4), (0, -9, -6, 3, 3)], skin)
    for k, y in enumerate((-4.8, -6.4, -8.0)):
        t.shard((0, y, 4.6 - (k > 0) * 0.8), (0, -0.55, 1), 2.0 - k * 0.3, 0.8, cols[k + 1], steps=2)
    for v, l, col in (((0, -1, 0.7), 3.2, "aqua"), ((0, -0.3, 1), 2.4, "rose"), ((0, -1, -0.1), 2.4, "lilac"), ((0.75, -0.8, 0.4), 1.8, "rose"), ((-0.75, -0.8, 0.4), 1.8, "rose")):
        t.shard((0, -9.0, 3.6), v, l, 0.95, col, "white", 3)
    for n, s in (("L", -1), ("R", 1)):
        a = d("Arm" + n)
        arm(a, s, 2.6, 0.6, 4, "cviolet", "aqua", 1.9, 1.4)
        a.shard((s * 2.9, 0.3, 4.0), (s * 0.8, -0.6, 0.6), 1.6, 0.7, "aqua", steps=2)
        leg = d("Leg" + n)
        xs = side(s, 2, 3)
        leg.rbox(xs, (-4, -2), (1, 3), skin, 3)
        leg.box(xs, (-3, -1), 0, "cvioletD")
        claws(leg, (s * 2, s * 3), -0.5, mat="aqua")
        leg.shard((s * 3.3, -3.2, 2.4), (s * 0.9, -0.4, 0.6), 1.6, 0.75, "rose", steps=2)
    return d


# ------------------------------------------------------------------ Mythic
def obsidian_trike():
    """A crouched war machine of volcanic glass: a fan of razor blades round the frill and along the back."""
    d = Dino("ObsidianTrike")
    skin = blot("glassD", "glass", 0.14)
    b = d("Body")
    b.rbox((-3, 3), (-4, 0), (2, 5), skin)
    b.rbox((-2, 2), (-4, -1), (6, 6), skin)
    for y, l in ((-3.6, 2.2), (-2.0, 2.9), (-0.4, 2.3)):
        b.shard((0, y, 6.6), (0, -0.55, 1), l, 1.5, "glass", "glassL", 3, 0.45)
        for s in (-1, 1):
            b.shard((s * 2.8, y - 0.3, 5.4), (s * 0.85, -0.6, 0.75), l * 0.85, 1.3, "glass", "glassL", 3, 0.45)
    for s in (-1, 1):
        for y, z, ly, lz in ((-3.0, 4.4, 1.8, 0.35), (-2.1, 3.8, 0.35, 1.5), (-1.3, 3.2, 1.6, 0.35), (-0.5, 4.0, 0.35, 1.8)):
            b.cube((s * 3.53, y, z), (0.16, ly, lz), "detailMag")
    h = d("Head")
    # the frill: a plate with long glass razors all round it
    for i in range(-3, 4):
        for k in range(3, 8):
            if abs(i) + max(0, k - 5) <= 3:
                h.box(i, 1, k, "glassD" if abs(i) < 3 and k < 7 else "glassL")
    centre = V((0, 1, 4.4))
    for n, a in enumerate((-18, 8, 36, 62, 90, 118, 144, 172, 198)):
        a = math.radians(a)
        v = V((math.cos(a), -0.12, math.sin(a)))
        l = 3.2 if n % 2 == 0 else 2.3
        h.shard(centre + v * 3.1, v, l, 1.5, "glass", "glassL", 3, 0.4)
    h.cube((0, 1.6, 6.7), (1.0, 0.35, 1.0), "detailMag", (0, 0.785, 0))
    h.rbox((-2, 2), (2, 4), (2, 5), skin)
    h.rbox((-1, 1), (5, 6), (2, 3), skin, 3)
    h.cube((0, 6.55, 2.4), (1.2, 0.8, 1.0), "glassL")
    for s in (-1, 1):
        eye(h, s, 2.5, 4.5, 3.2, 1.35, 1.55, "detailMag", "glassL", 1.6, 0.5)
        h.shard((s * 1.9, 3.6, 5.4), (s * 0.3, 1, 0.55), 4.2, 1.1, "glassL", "detailMag", 4, 0.55)
        h.shard((s * 2.4, 3.0, 2.6), (s, 0.1, -0.2), 2.0, 1.0, "glass", "glassL", 2, 0.45)
    h.shard((0, 5.8, 3.8), (0, 0.55, 1), 2.2, 0.9, "glassL", "detailMag", 3, 0.6)
    jaw(d("Jaw"), 1, 2, 6, 1, "glass", False)
    for x in (-0.8, 0.8):
        d("Jaw").cube((x, 6.5, 2.0), (0.4, 0.4, 0.9), "lilac")
    t = d("Tail")
    segs(t, [(2, -5, -3, 2, 4), (1, -6, -5, 2, 3)], skin)
    t.shard((0, -4.4, 5.0), (0, -0.6, 1), 1.9, 1.1, "glass", "glassL", 2, 0.45)
    for v in ((0, -1, 0.45), (0.75, -1, 0.25), (-0.75, -1, 0.25)):
        t.shard((0, -6.2, 3.2), v, 2.6, 1.2, "glass", "glassL", 3, 0.45)
    t.cube((0, -6.2, 4.1), (0.6, 0.6, 0.35), "detailMag")
    for n, s, y in (("FL", -1, (0, 1)), ("FR", 1, (0, 1)), ("BL", -1, (-4, -3)), ("BR", 1, (-4, -3))):
        leg = d("Leg" + n)
        leg4(leg, s, 3, 4, y, 3, skin, "glassD", "lilac")
        leg.cube((s * 3.5, y[0] + 0.5, 1.4), (2.3, 2.3, 0.3), "detailMag")
        leg.shard((s * 4.3, y[0] + 0.4, 2.6), (s * 0.8, -0.45, 0.8), 2.1, 1.1, "glass", "glassL", 3, 0.45)
    return d


def void_titan():
    """A cyclops torn out of space: one great eye, a broken portal ring and pieces of void floating about."""
    d = Dino("VoidTitan")
    skin = blot("void", "voidD", 0.08, 0.45)
    b = d("Body")
    b.rbox((-2, 2), (-5, 0), (4, 7), skin)
    b.rbox((-2, 2), (-2, 1), (7, 8), skin)
    for i, (y, z, l) in enumerate(((-4.4, 8.0, 1.6), (-3.0, 8.3, 2.3), (-1.4, 9.3, 2.0))):
        b.shard((0, y, z), (0, -0.55, 1), l, 1.0, "voidD", "detailMag", 3, 0.6)
    for s in (-1, 1):
        for y, z, ly, lz in ((-3.9, 6.6, 1.3, 0.25), (-3.2, 6.0, 0.25, 1.3), (-2.4, 5.4, 1.5, 0.25), (-1.6, 6.3, 0.25, 1.9), (-0.8, 7.2, 1.4, 0.25)):
            b.cube((s * 2.53, y, z), (0.14, ly, lz), "detailMag")
        for y, z in ((-4.0, 5.0), (-0.4, 5.6)):
            b.cube((s * 2.55, y, z), (0.14, 0.4, 0.4), "detailCyan")
    # broken portal ring standing behind the shoulders
    cy, cz = -2.6, 9.6
    for a0 in (-20, 3, 26, 62, 85, 108, 140, 163, 186):
        a = math.radians(a0)
        v = V((math.cos(a), 0, math.sin(a)))
        rot = (0, -a, 0)
        b.cube(V((0, cy, cz)) + v * 4.6, (0.9, 0.9, 1.65), "lilac" if a0 % 3 == 0 else "void", rot)
        b.cube(V((0, cy + 0.1, cz)) + v * 3.95, (0.4, 0.5, 1.2), "detailMag", rot)
    for x, y, z, sz, m in ((-4.6, 0.2, 9.6, 1.0, "void"), (4.9, -0.8, 7.0, 1.15, "lilac"), (-4.0, -3.8, 5.4, 0.75, "lilac"), (3.6, -4.6, 10.4, 0.8, "void"),
                           (-2.3, -4.4, 13.0, 0.7, "lilac"), (4.3, 0.8, 11.7, 0.65, "voidD")):
        b.cube((x, y, z), (sz, sz, sz), m, (0.6, 0.5, 0.4))
        b.cube((x, y, z + sz * 0.62), (sz * 0.4, sz * 0.4, 0.2), "detailCyan", (0.6, 0.5, 0.4))
    h = d("Head")
    h.rbox((-1, 1), (0, 2), (7, 10), skin, 3)
    h.rbox((-2, 2), (1, 4), (9, 13), skin)
    # the eye
    h.cube((0, 4.55, 11.3), (3.8, 0.35, 3.4), "white", shade=2)
    h.cube((0, 4.75, 11.2), (2.7, 0.3, 2.6), "detailMag")
    h.cube((0, 4.92, 11.2), (1.6, 0.28, 1.9), "detailCyan")
    h.cube((0, 5.08, 11.2), (0.6, 0.26, 1.7), "dark", shade=0)
    h.cube((0.65, 5.2, 11.9), (0.55, 0.22, 0.55), "white", shade=2)
    h.cube((0, 4.75, 13.2), (4.4, 0.9, 0.7), "voidD", (0, 0, 0))
    for s in (-1, 1):
        h.cube((s * 2.15, 4.75, 12.65), (0.8, 0.85, 0.8), "voidD", (0, s * 0.6, 0))
        h.shard((s * 1.9, 2.6, 13.6), (s * 0.55, -0.25, 1), 3.2, 1.2, "voidD", "detailMag", 4)
        h.shard((s * 2.5, 2.4, 11.4), (s * 1, -0.45, 0.2), 2.4, 0.9, "void", "lilac", 3)
    h.shard((0, 2.0, 13.8), (0, -0.4, 1), 2.0, 0.9, "void", "lilac", 3)
    j = d("Jaw")
    jaw(j, 2, 2, 4, 8, "voidD", False)
    for x in (-1.9, -0.95, 0, 0.95, 1.9):
        j.cube((x, 4.55, 9.0), (0.42, 0.34, 0.9 if x % 1.9 == 0 else 0.6), "lilac", shade=2)
    for x, l in ((-1.5, 1.6), (-0.5, 2.4), (0.6, 2.0), (1.6, 1.4)):
        j.chain([(x, 4.0, 7.8 - n * 0.55) for n in range(int(l / 0.55) + 1)], [0.6 - n * 0.07 for n in range(int(l / 0.55) + 1)], ["void", "lilac"])
    t = d("Tail")
    segs(t, [(1, -7, -4, 4, 6), (0, -8, -7, 4, 5)], skin)
    for dx, dz, col in ((0, 1.0, "lilac"), (1.0, -0.55, "void"), (-1.0, -0.55, "void")):
        pts = [(dx * n * 0.55, -8.4 - n * 0.62 + (0.35 * (n - 2) ** 2 if n > 3 else 0), 4.7 + dz * n * 0.55 + (0.3 * (n - 3) ** 2 if n > 3 and dz > 0 else 0)) for n in range(6)]
        t.chain(pts, [1.25, 1.1, 0.95, 0.8, 0.7, 0.6], ["void", "voidD"])
        t.cube(pts[-1], (0.75, 0.75, 0.75), "detailMag", (0.7, 0.6, 0))
    for n, s, y in (("FL", -1, (-1, 0)), ("FR", 1, (-1, 0)), ("BL", -1, (-5, -4)), ("BR", 1, (-5, -4))):
        leg = d("Leg" + n)
        xs = side(s, 2, 3)
        leg.rbox(xs, y, (3, 5), skin, 3)
        leg.cube((s * 2.5, (y[0] + y[1]) / 2, 2.55), (0.8, 0.8, 1.1), "detailMag")  # the shin has broken away
        leg.rbox(xs, y, (0, 1), "voidD", 3)
        leg.box(xs, y, 0, "voidD")
        claws(leg, (s * 2, s * 3), y[1] + 0.5, 0.4, "lilac", 0.55)
        leg.cube((s * 3.75, y[0] + 0.5, 4.2), (0.7, 1.2, 1.5), "lilac", (0.35, s * 0.35, 0))
    return d


# ------------------------------------------------------------------ Secret
def star_wing(w, s):
    """Night-sky membrane: stepped navy panels with a scalloped edge, pale finger bones, stars and a tip star."""
    cols = [(3, -3.2, 1.4), (4, -2.2, 1.9), (5, -4.2, 2.1), (6, -2.8, 2.2), (7, -4.6, 2.0), (8, -2.8, 1.8), (9, -4.0, 1.4), (10, -2.4, 0.9)]
    for n, (x, y0, y1) in enumerate(cols):
        z = 5.0 + n * 0.55
        rot = (0, -s * 0.5, 0)
        w.cube((s * x, (y0 + y1) / 2, z), (1.2, y1 - y0, 0.45), "astralD" if n % 2 else "astral", rot)
        w.cube((s * x, y0 + 0.28, z - 0.03), (1.16, 0.55, 0.52), "nebula", rot)
        w.cube((s * x, y1, z + 0.08), (1.22, 0.7, 0.75), "skyA", rot)
    for x, y0 in ((5, -4.2), (7, -4.6), (9, -4.0)):
        z = 5.0 + (x - 3) * 0.55
        w.cube((s * x, y0 / 2 + 0.6, z + 0.25), (0.34, -y0 + 0.6, 0.34), "skyA", (0, -s * 0.5, 0))
    for x, y, r, m in ((3.8, -0.8, 0.75, "yellow"), (5.6, -2.2, 0.55, "white"), (6.4, 0.4, 0.9, "detailStar"), (8.0, -1.4, 0.6, "yellow"), (8.8, 0.3, 0.45, "white"), (5.0, 0.8, 0.4, "white")):
        z = 5.0 + (x - 3) * 0.55 + 0.42
        star(w, (s * x, y, z), r, m, None, 0.3, "xy")
    star(w, (s * 11.2, 0.2, 9.6), 1.5, "yellow", "detailStar", 0.6, "xz")


def astral_ptero():
    """The night sky with a beak: starry wings, a crescent-moon crest and a shooting star for a tail."""
    d = Dino("AstralPtero")
    skin = blot("astral", "astralD", 0.18)
    b = d("Body")
    b.rbox((-2, 2), (-2, 1), (3, 6), skin)
    belly(b, "skyA", 1, z=3, y=(0, 3, 5))
    b.cube((0, 1.7, 5.0), (1.3, 0.35, 1.3), "detailStar", (0, 0.785, 0))
    for s in (-1, 1):
        star(b, (s * 2.6, -0.8, 4.8), 0.7, "yellow", None, 0.3, "yz")
        b.cube((s * 2.55, 0.2, 3.8), (0.2, 0.45, 0.45), "white")
    b.cube((0, 0.6, 6.55), (4.2, 2.0, 0.55), "gold")
    h = d("Head")
    h.box((-1, 1), (-2, 1), (6, 8), skin)
    h.rbox((-2, 2), (0, 3), (7, 9), skin)
    h.box((-1, 1), (4, 6), 7, "nebula")
    h.box(0, (4, 5), 8, "nebula")
    h.box(0, (7, 8), 7, "skyA")
    h.cube((0, 9.0, 7.35), (0.55, 1.2, 0.45), "white")
    for s in (-1, 1):
        eye(h, s, 2.5, 3.5, 7.6, 1.4, 1.65, "detailCyan", "astralD", 1.9, 0.2)
        h.shard((s * 2.0, 0.8, 9.0), (s * 0.6, -1, 0.45), 3.4, 0.9, "nebula", "skyA", 3, 0.6)
    # crescent moon crest standing over the head
    for a in range(105, 346, 24):
        r = math.radians(a)
        t = 1 - abs(a - 225) / 140
        h.cube((0, 1.2 + math.cos(r) * 2.5, 12.6 + math.sin(r) * 2.5), (0.9, 0.75 + t * 0.9, 0.75 + t * 0.9), "yellow", (r, 0, 0))
    h.cube((0, 0.9, 9.9), (0.9, 1.4, 1.0), "gold")
    star(h, (0, 1.9, 12.9), 0.95, "white", "detailStar", 0.45, "yz")
    jaw(d("Jaw"), 1, 1, 6, 6, "skyA", False, tongue=False)
    d("Jaw").box(0, 7, 6, "skyA")
    d("Jaw").cube((0, 3.4, 7.0), (2.4, 4.0, 0.2), "nebula")
    t = d("Tail")
    segs(t, [(1, -4, -2, 3, 4), (0, -7, -4, 4, 4), (0, -8, -7, 5, 5)], skin)
    t.cube((0, -5.0, 4.5), (1.7, 0.6, 1.7), "gold")
    star(t, (0, -9.8, 6.2), 2.0, "yellow", "detailStar", 0.9, "yz")
    for x, z, l, col in ((0.0, 7.4, 3.4, "skyA"), (-0.7, 5.3, 3.0, "nebula"), (0.7, 5.3, 3.0, "nebula")):
        t.shard((x, -10.2, z), (x * 0.2, -1, 0.3 if x == 0 else -0.05), l, 0.8, col, "white", 3, 0.5)
    for n, s in (("L", -1), ("R", 1)):
        star_wing(d("Wing" + n), s)
        d("Wing" + n).cube((s * 2.2, -0.9, 5.6), (2.4, 2.2, 2.6), "astral")  # shoulder
        leg = d("Leg" + n)
        leg.rbox(side(s, 1, 2), (-2, 0), (2, 3), skin, 3)
        leg.box(s * 2, (-1, -1), 1, "astralD")
        leg.box(s * 2, (-1, 1), 0, "astralD")
        claws(leg, (s * 2,), 1.5, mat="yellow")
        leg.cube((s * 1.35, 0.9, 0.3), (0.6, 0.9, 0.55), "astralD")
        leg.cube((s * 2.65, 0.9, 0.3), (0.6, 0.9, 0.55), "astralD")
        leg.cube((s * 2.0, -1.0, 1.6), (1.4, 1.4, 0.4), "gold")
    return d


# ------------------------------------------------------------------ Celestial
def angel_wing(w, s):
    """Layered feathers rising from the shoulder: white flight feathers tipped with gold, blue and gold coverts."""
    w.cube((s * 1.7, -2.2, 8.0), (2.8, 1.5, 3.0), "pearl")  # root, into the shoulder
    arm_pts = [(2.6, 8.4), (3.6, 9.6), (4.7, 10.7), (5.8, 11.6), (6.8, 12.3)]
    for n, (x, z) in enumerate(arm_pts):
        w.cube((s * x, -2.2 - n * 0.12, z), (1.5, 1.1, 1.3), "pearl", (0, -s * 0.7, 0))
        w.cube((s * x, -1.6 - n * 0.12, z), (1.2, 0.4, 0.8), "gold", (0, -s * 0.7, 0))
    for n, (x, z, ang, l) in enumerate(((2.8, 8.2, -82, 3.3), (3.5, 8.9, -70, 3.7), (4.3, 9.7, -58, 4.0), (5.0, 10.5, -46, 4.2), (5.6, 11.2, -34, 4.1),
                                        (6.1, 11.8, -20, 3.7), (6.4, 12.4, -4, 3.2), (6.4, 13.0, 18, 2.8))):
        a = math.radians(ang)
        v = V((s * math.cos(a), -0.12, math.sin(a)))
        base = V((s * x, -2.5 - n * 0.08 - (n % 2) * 0.12, z))
        rot = v.to_track_quat("Z", "Y").to_matrix()
        w.cube(base + v * l * 0.42, (1.75, 0.34, l * 0.84), "pearl" if n % 2 else "pearlD", rot)
        w.cube(base + v * (l * 0.84 + 0.4), (1.2, 0.36, 0.9), "gold", rot)
        w.cube(base + v * l * 0.22 + V((0, 0.3, 0)), (1.45, 0.34, l * 0.44), "skyA" if n % 2 else "cloudW", rot)


def celestial_titan():
    """The rarest: a pearl titan in gold, with a sun halo, angel wings and a little sky of its own."""
    d = Dino("CelestialTitan")
    skin = blot("pearl", "pearlD", 0.3, 0.5)
    b = d("Body")
    b.rbox((-2, 2), (-5, 0), (4, 7), skin)
    b.rbox((-2, 2), (-2, 1), (7, 8), skin)
    for y in (-4.3, -0.9):  # gold bands
        b.cube((0, y, 8.1 if y < -2 else 9.1), (4.6, 0.8, 0.3), "gold")
        for s in (-1, 1):
            b.cube((s * 2.55, y, 6.0), (0.3, 0.8, 3.6), "gold")
    b.cube((0, 1.65, 6.4), (2.6, 0.4, 2.2), "gold")
    b.cube((0, 1.9, 6.4), (1.2, 0.3, 1.2), "detailCyan", (0, 0.785, 0))
    for y, z, l in ((-4.4, 8.1, 1.2), (-3.0, 8.1, 1.7), (-1.6, 9.1, 1.5)):
        b.shard((0, y, z), (0, -0.5, 1), l, 1.0, "gold", "detailStar", 3, 0.6)
    for s in (-1, 1):
        star(b, (s * 2.62, -2.6, 6.2), 0.9, "gold", "yellow", 0.3, "yz")
    h = d("Head")
    h.rbox((-1, 1), (0, 2), (7, 12), skin, 3)
    for z in (8.4, 10.2):
        h.cube((0, 1.0, z), (3.4, 3.4, 0.55), "gold")
    h.rbox((-2, 2), (1, 4), (11, 13), skin)
    h.box((-1, 1), (5, 6), (11, 11), skin)
    h.cube((0, 4.0, 14.2), (1.2, 2.6, 0.4), "gold")
    h.cube((0, 5.5, 12.15), (1.2, 1.4, 0.35), "gold")
    h.cube((0, 4.65, 13.4), (0.8, 0.35, 0.8), "detailCyan", (0, 0.785, 0))
    for s in (-1, 1):
        eye(h, s, 2.5, 4.5, 11.55, 1.35, 1.6, "detailCyan", "gold", 1.7, 0.14)
        h.shard((s * 1.7, 2.0, 13.7), (s * 0.45, -0.3, 1), 3.2, 1.0, "gold", "detailStar", 4)
        h.shard((s * 2.4, 2.2, 12.6), (s * 0.9, -0.7, 0.25), 2.2, 0.9, "pearlD", "gold", 3, 0.45)
        h.shard((s * 2.4, 2.0, 11.6), (s * 0.85, -0.75, -0.15), 1.7, 0.8, "cloudW", "gold", 2, 0.45)
    nostrils(h, 0.6, 6.55, 11.6, 0.3)
    # sun halo standing behind the head
    c = V((0, -0.2, 13.4))
    for n in range(16):
        a = math.tau * n / 16
        v = V((math.cos(a), 0, math.sin(a)))
        rot = (0, -a, 0)
        h.cube(c + v * 3.7, (0.65, 0.6, 1.6), "gold", rot)
        if n % 2 == 0 and v.z > -0.8:
            h.cube(c + v * 4.6, (1.2 if n % 4 == 0 else 0.6, 0.45, 0.55), "yellow", rot)
            if n % 4 == 0:
                h.cube(c + v * 5.35, (0.55, 0.45, 0.35), "detailStar", rot)
    j = d("Jaw")
    jaw(j, 1, 2, 6, 10, "pearlD", False)
    j.shard((0, 5.9, 10.2), (0, 0.15, -1), 1.9, 0.9, "gold", "yellow", 3, 0.7)
    for x in (-0.9, 0.9):
        j.shard((x, 5.5, 10.2), (x * 0.1, 0.1, -1), 1.2, 0.6, "gold", "yellow", 2, 0.7)
    t = d("Tail")
    segs(t, [(1, -7, -4, 4, 6), (0, -9, -7, 4, 5)], skin)
    for y, z, w in ((-5.6, 5.5, 3.5), (-8.0, 5.0, 1.6)):
        t.cube((0, y, z), (w, 0.55, w), "gold")
    tip = V((0, -9.2, 5.0))
    for n, a in enumerate((-58, -29, 0, 29, 58)):
        r = math.radians(a)
        v = V((math.sin(r), -0.62 * math.cos(r), 0.82 * math.cos(r))).normalized()
        rot = v.to_track_quat("Z", "Y").to_matrix()
        l = 3.6 - abs(n - 2) * 0.3
        t.cube(tip + v * l * 0.45, (0.9, 0.35, l * 0.9), "skyA" if n % 2 else "pearl", rot)
        t.cube(tip + v * (l * 0.9 + 0.4), (1.05, 0.45, 1.05), "gold", rot)
        t.cube(tip + v * (l * 0.9 + 0.4) + V((0, 0.3, 0.2)), (0.5, 0.3, 0.5), "detailCyan", rot)
    for x, y, z, col in ((-5.0, 2.4, 9.0, "orange"), (5.0, 3.2, 10.0, "skyA"), (4.2, -6.0, 8.6, "nebula")):  # its own planets
        h_or_b = b
        h_or_b.cube((x, y, z), (1.2, 1.2, 1.2), col)
        h_or_b.cube((x, y, z), (2.1, 2.1, 0.22), "gold", (0.35, 0.25, 0))
    for n, s in (("L", -1), ("R", 1)):
        angel_wing(d("Wing" + n), s)
    for n, s, y in (("FL", -1, (-1, 0)), ("FR", 1, (-1, 0)), ("BL", -1, (-5, -4)), ("BR", 1, (-5, -4))):
        leg = d("Leg" + n)
        xs = side(s, 2, 3)
        leg.rbox(xs, y, (1, 5), skin, 3)
        leg.box(xs, y, 0, "gold")
        leg.cube((s * 2.5, (y[0] + y[1]) / 2, 1.0), (2.35, 2.35, 1.5), "gold")
        leg.cube((s * 2.5, y[1] + 0.82, 1.1), (0.55, 0.3, 0.55), "detailCyan", (0, 0.785, 0))
        claws(leg, (s * 2, s * 3), y[1] + 0.6, 0.34, "cloudW", 0.55)
        leg.cube((s * 3.75, (y[0] + y[1]) / 2, 2.6), (0.35, 0.8, 1.8), "gold", (0.4, 0, 0))
    return d


def meteor_rex():
    """A falling star with teeth: cratered meteor crust, a mane of pink fire and the meteor itself on its tail."""
    d = Dino("MeteorRex")
    skin = blot("crust", "crustD", 0.05, 0.4)
    b = d("Body")
    b.rbox((-3, 3), (-4, 2), (4, 9), skin)
    belly(b, "met", 2, z=4, y=(1, 4, 8))

    for x, y, z, sx, sy, sz, tilt in ((-2.2, -2.6, 10.2, 2.4, 2.6, 1.5, 0.35), (2.3, -1.2, 10.1, 2.2, 2.4, 1.7, -0.3), (-2.5, 0.6, 9.9, 1.9, 1.9, 1.4, 0.25)):
        b.cube((x, y, z - 0.55), (sx * 0.85, sy * 0.85, 0.5), "detailPink", (0.1, tilt, tilt))
        b.cube((x, y, z), (sx, sy, sz), "metD", (0.1, tilt, tilt))
        b.cube((x * 1.05, y + 0.2, z + sz * 0.5), (sx * 0.55, sy * 0.55, 0.6), "met", (0.2, tilt * 1.4, -tilt))

    def crater(p, x, y, z, s, r=1.6, glow="detailPink"):
        p.cube((x + s * 0.12, y, z), (0.4, r, r), "crustD")
        p.cube((x + s * 0.28, y, z), (0.24, r * 0.55, r * 0.55), glow, (0.785, 0, 0))
        for n in range(7):  # a broken rim of rock lumps, not a neat frame
            a = n * 2 * math.pi / 7 + y
            q = r * (0.36 + 0.14 * ((n * 3) % 4) / 3)
            p.cube((x + s * (0.22 + 0.08 * (n % 2)), y + math.cos(a) * r * 0.66, z + math.sin(a) * r * 0.66),
                   (0.55 + 0.2 * (n % 3 == 0), q * 1.25, q), ("met", "metD", "crust")[n % 3], (a + 0.4, 0, 0))
    for s in (-1, 1):
        crater(b, s * 3.5, -2.4, 7.4, s, 1.8)
        crater(b, s * 3.5, 0.4, 5.8, s, 1.4)
        for y, z, ly, lz in ((-0.9, 8.6, 1.6, 0.35), (0.0, 7.9, 0.35, 1.7), (-3.6, 5.6, 0.35, 1.8), (-2.8, 5.0, 1.5, 0.35)):
            b.cube((s * 3.53, y, z), (0.16, ly, lz), "detailPink")
    for y, z, l in ((-3.6, 10.0, 3.0), (-1.8, 10.0, 4.0), (0.2, 10.0, 3.4)):
        b.shard((0, y, z - 0.4), (0, -0.75, 1), l, 1.9, "pink", "detailPink", 3, 0.6)
        for s in (-1, 1):
            b.shard((s * 2.0, y - 0.3, z - 0.6), (s * 0.45, -0.85, 1), l * 0.62, 1.3, "magenta", "pink", 3, 0.6)
    h = d("Head")
    h.rbox((-2, 2), (1, 4), (7, 10), skin, 3)
    h.rbox((-3, 3), (2, 6), (9, 12), skin)
    h.rbox((-2, 2), (7, 9), (9, 10), skin, 3)
    h.box((-1, 1), (7, 7), 11, skin)
    for s in (-1, 1):
        eye(h, s, 3.5, 6.5, 10.1, 1.55, 1.7, "detailPink", "met", 2.1, 0.5)
        h.shard((s * 2.8, 3.6, 12.0), (s * 0.8, -0.35, 0.75), 3.0, 1.4, "met", None, 3)
        h.shard((s * 4.5, 2.9, 13.6), (s * 0.15, -0.6, 1), 2.4, 0.95, "crustD", "detailPink", 3)
        crater(h, s * 3.5, 3.0, 10.0, s, 1.1)
    for y, l, w in ((5.2, 1.8, 1.5), (3.8, 3.0, 1.9), (2.4, 3.2, 1.9)):
        h.shard((0, y, 12.7), (0, -0.8, 1), l, w, "pink", "detailPink", 3, 0.6)
    nostrils(h, 1.1, 9.55, 10.45, 0.6)
    teeth(h, 2.35, 7.0, 9.1, 9, 4, 0.55, 0.95)
    j = d("Jaw")
    jaw(j, 2, 3, 9, 8, "crustD", True, 0.6)
    j.box((-1, 1), (3, 7), 7, "met")
    j.cube((0, 6.2, 9.08), (2.2, 4.6, 0.2), "detailPink")
    for x in (-1.0, 1.0):
        j.shard((x, 8.4, 7.2), (x * 0.1, 0.2, -1), 1.4, 0.8, "met", steps=2)
    t = d("Tail")
    segs(t, [(2, -6, -3, 5, 8), (1, -8, -6, 5, 7), (0, -9, -8, 6, 7)], skin)
    for y, z, l in ((-4.4, 8.6, 2.4), (-6.4, 7.8, 2.0)):
        t.shard((0, y, z), (0, -0.85, 1), l, 1.4, "magenta", "detailPink", 3, 0.6)
    cy, cz = -10.4, 7.6
    t.v.ellipsoid((0, cy, cz - 0.5), (2.35, 2.35, 2.35), blot("met", "metD", 0.0, 0.5, 9.0))
    for s in (-1, 1):
        crater(t, s * 2.3, cy, cz, s, 1.5)
    t.cube((0, cy, cz + 2.55), (1.2, 1.2, 0.3), "detailPink")
    for x, z, l, w, col in ((0, 1.3, 3.8, 1.7, "pink"), (1.3, 0.2, 2.8, 1.2, "magenta"), (-1.3, 0.2, 2.8, 1.2, "magenta"), (0, -0.8, 2.4, 1.1, "orange")):
        t.shard((x, cy - 1.7, cz + z), (x * 0.18, -1, 0.55), l, w, col, "detailPink", 3, 0.7)
    for x, y, z, sz in ((2.6, -12.6, 11.0, 1.0), (-2.4, -13.4, 9.6, 1.25), (0.8, -14.0, 12.2, 0.75)):  # debris in its wake
        t.cube((x, y, z), (sz, sz, sz), "crust", (0.6, 0.5, 0.3))
        t.cube((x, y - sz * 0.7, z + sz * 0.3), (sz * 0.55, sz * 0.8, sz * 0.55), "pink", (-0.45, 0, 0))
    for n, s in (("L", -1), ("R", 1)):
        a = d("Arm" + n)
        arm(a, s, 3.9, 2.2, 7, "crust", "detailPink", 2.2, 2)
        a.shard((s * 4.3, 2.0, 7.2), (s * 0.55, -0.7, 0.75), 2.2, 1.0, "pink", "detailPink", 3, 0.6)
        leg = d("Leg" + n)
        leg2(leg, s, 2, 4, -1, 5, skin, "crustD", "met", 3)
        crater(leg, s * 4.45, -1.0, 4.0, s, 1.3)
        for y in (-2.4, -1.2):
            leg.shard((s * 4.0, y, 1.4), (s * 0.45, -0.7, 0.75), 1.8, 0.8, "pink", "detailPink", 3, 0.6)
    return d


# ------------------------------------------------------------------ mounts
def mount_raptor():
    """Racing raptor in war paint: feather mane, feather fan tail, red blanket and reins."""
    d = Dino("Mount_Raptor")
    skin = blot("lime", "limeD", 0.26)
    seat = SEATS[d.name]
    b = d("Body")
    b.rbox((-2, 2), (-3, 2), (3, 4), skin, 3)
    b.box((-1, 1), (-3, 2), 5, skin)
    belly(b, "cream", 1, z=3, y=(1, 3, 4))
    saddle(b, seat, -1.7, 1.5, 3.2, d.cell, 6, "red", "yellow", 1.7)
    b.cube((0, -2.6, 6.0), (5.3, 0.45, 0.4), "yellow")
    h = d("Head")
    h.box((-1, 1), (2, 3), (4, 6), skin)
    h.box((-1, 1), 3, (4, 5), "cream")
    h.box((-1, 1), (3, 4), (6, 7), skin)
    h.rbox((-2, 2), (3, 5), (7, 9), skin)
    h.box((-1, 1), (6, 7), 7, skin)
    h.box((-1, 1), 6, 8, skin)
    for s in (-1, 1):
        eye(h, s, 2.5, 5.5, 7.6, 1.3, 1.55, "yellow", "limeD", 1.8, 0.3)
        h.cube((s * 1.6, 6.6, 7.55), (0.2, 1.8, 0.45), "yellow")
        rein(h, [(s * 1.75, 6.4, 7.2), (s * 2.0, 4.2, 6.0), (s * 1.75, 2.4, 6.1)])
        h.cube((s * 1.75, 6.5, 7.2), (0.45, 0.6, 0.6), "gold")
    nostrils(h, 0.6, 7.55, 7.7, 0.3)
    h.cube((0, 6.2, 8.0), (3.45, 0.5, 0.35), "leatherD")
    teeth(h, 1.3, 6.0, 7.3, 7, 3, 0.36, 0.55)
    for y, z, l, col in ((3.6, 9.8, 3.0, "red"), (2.8, 9.2, 3.2, "orange"), (2.4, 8.0, 3.0, "yellow"), (2.0, 6.8, 2.7, "red"), (1.8, 5.8, 2.2, "orange")):
        h.shard((0, y + 1.6, z - 0.6), (0, -0.75, 0.66), l * 0.9, 0.95, col, "yellow" if col != "yellow" else "red", 3, 0.75)
    jaw(d("Jaw"), 1, 3, 7, 6, "cream", False)
    rein(b, [(1.75, 2.4, 6.1), (1.7, 1.6, seat / d.cell - 0.25)])
    rein(b, [(-1.75, 2.4, 6.1), (-1.7, 1.6, seat / d.cell - 0.25)])
    t = d("Tail")
    segs(t, [(1, -5, -3, 3, 5), (0, -7, -5, 4, 4), (0, -8, -7, 5, 5)], skin)
    for y in (-3.8, -5.4):
        t.cube((0, y, 5.0 if y > -5 else 4.5), (3.3 if y > -5 else 1.4, 0.55, 2.2 if y > -5 else 1.4), "yellow")
    for k, col in enumerate(("red", "orange", "yellow", "orange", "red")):
        a = (k - 2) * 0.36
        t.cube((math.sin(a) * 1.5, -9.0 - (0.5 if k == 2 else 0), 5.9 + (2 - abs(k - 2)) * 0.2), (0.75, 2.6, 0.4), col, (-0.35, 0, a))
    for n, s in (("L", -1), ("R", 1)):
        a = d("Arm" + n)
        arm(a, s, 2.55, 2.0, 5, "lime", "bone", 1.6, 1.6)
        for k, col in enumerate(("yellow", "orange")):
            a.cube((s * 3.15, 1.2 - k * 0.5, 4.3 - k * 0.6), (0.3, 2.2, 0.55), col, (-0.25, 0, 0))
        leg = d("Leg" + n)
        leg2(leg, s, 2, 3, -1, 4, skin, "limeD", "bone", 3)
        leg.off = (-s * 0.55, 0, 0)
        leg.cube((s * 2.5, -1.0, 1.5), (2.3, 2.3, 0.45), "yellow")
    return d


def mount_trike():
    """Cavalry trike: painted frill with a sunburst, gold-capped horns, saddlebags and bedroll."""
    d = Dino("Mount_Triceratops")
    skin = blot("blueA", "blueD", 0.3)
    seat = SEATS[d.name]
    b = d("Body")
    b.rbox((-3, 3), (-4, 1), (2, 5), skin)
    belly(b, "cream", 2, z=2)
    saddle(b, seat, -2.0, 0.8, 4.2, d.cell, 6, "red", "cream", 2.6)
    for s in (-1, 1):
        b.cube((s * 4.0, -3.4, 4.2), (1.1, 1.9, 2.0), "leather")
        b.cube((s * 4.1, -3.4, 5.25), (1.3, 2.1, 0.5), "leatherD")
        b.cube((s * 4.65, -3.4, 4.6), (0.3, 0.55, 0.55), "gold")
    b.cube((0, -3.6, 6.2), (6.2, 1.3, 1.1), "cream")
    for x in (-2, 2):
        b.cube((x, -3.6, 6.2), (0.45, 1.45, 1.2), "leatherD")
    h = d("Head")
    for i in range(-4, 5):
        for k in range(3, 9):
            r = math.hypot(i / 4.4, (k + 0.5 - 5.0) / 4.0)
            if r <= 1.05:
                h.box(i, 2, k, "cream" if r > 0.74 else "blueD")
    for n, a in enumerate((15, 52, 90, 128, 165)):
        a = math.radians(a)
        v = V((math.cos(a), 0, math.sin(a)))
        h.cube(V((0, 2.6, 6.0)) + v * 1.9, (0.7, 0.35, 2.1), "red" if n % 2 == 0 else "yellow", (0, math.pi / 2 - a, 0))
    for x, z in ((-4.4, 5.0), (-3.9, 7.4), (-2.2, 8.85), (0, 9.15), (2.2, 8.85), (3.9, 7.4), (4.4, 5.0)):
        h.cube((x, 2, z), (0.85, 0.75, 0.85), "gold", (0, math.atan2(x, z - 5.0) + 0.785, 0))
    h.rbox((-2, 2), (3, 5), (2, 5), skin)
    h.rbox((-1, 1), (6, 6), (2, 4), "cream", 3)
    h.cube((0, 6.55, 2.7), (1.3, 0.7, 1.1), "boneD")
    for s in (-1, 1):
        eye(h, s, 2.5, 5.5, 3.4, 1.3, 1.55, "yellow", "blueD", 1.6, 0.22)
        h.shard((s * 1.8, 4.6, 5.4), (s * 0.2, 0.85, 0.65), 4.0, 1.05, "bone", "gold", 4)
        rein(h, [(s * 1.9, 5.9, 2.6), (s * 3.0, 4.2, 2.6), (s * 3.1, 2.4, 4.2)])
        h.cube((s * 1.85, 6.0, 2.7), (0.45, 0.6, 0.6), "gold")
    h.cube((0, 6.2, 3.8), (3.45, 0.5, 0.35), "leatherD")
    h.shard((0, 6.1, 4.8), (0, 0.45, 1), 1.9, 1.0, "bone", "gold")
    for s in (-1, 1):
        rein(b, [(s * 3.1, 2.4, 4.2), (s * 2.4, 0.7, seat / d.cell - 0.25)])
    jaw(d("Jaw"), 1, 3, 6, 1, "cream", False)
    t = d("Tail")
    segs(t, [(2, -5, -3, 2, 4), (1, -6, -5, 2, 3), (0, -7, -6, 2, 3)], skin)
    t.cube((0, -5.7, 3.0), (3.4, 0.55, 2.4), "gold")
    for y in (-4.2, -6.4):
        t.shard((0, y, 4.6 if y > -5 else 3.8), (0, -0.55, 1), 1.3, 0.85, "bone", steps=2)
    for n, s, y in (("FL", -1, (0, 1)), ("FR", 1, (0, 1)), ("BL", -1, (-4, -3)), ("BR", 1, (-4, -3))):
        leg = d("Leg" + n)
        leg4(leg, s, 2, 3, y, 3, skin, "blueD", "bone")
        leg.cube((s * 2.5, y[0] + 0.5, 1.5), (2.3, 2.3, 0.55), "gold")
    return d


def mount_ptero():
    """Glider with a long blade crest, sunset-and-sky striped wings and a flying saddle."""
    d = Dino("Mount_Pterodactyl")
    skin = blot("tang", "tangD", 0.3)
    seat = SEATS[d.name]
    b = d("Body")
    b.rbox((-2, 2), (-2, 2), (2, 4), skin)
    belly(b, "cream", 1, z=2, y=(1, 2, 4))
    saddle(b, seat, -1.5, 1.3, 3.0, d.cell, 5, "skyD", "cream", 1.2)
    for s in (-1, 1):
        b.cube((s * 2.0, -2.2, 3.4), (1.2, 1.8, 1.2), "cream")
        b.cube((s * 2.0, -2.2, 3.4), (1.35, 0.45, 1.35), "leatherD")
    h = d("Head")
    h.box((-1, 1), (2, 3), (3, 4), skin)
    h.box((-1, 1), (3, 4), (5, 5), skin)
    h.rbox((-2, 2), (3, 5), (5, 7), skin, 3)
    h.box((-1, 1), (6, 7), 5, "cream")
    h.cube((0, 8.0, 5.45), (0.75, 1.3, 0.55), "skyA")
    h.box(0, 6, 6, "cream")
    for s in (-1, 1):
        eye(h, s, 2.5, 5.5, 5.4, 1.25, 1.45, "skyA", "tangD", 1.8, 0.24)
        rein(h, [(s * 1.6, 6.5, 5.3), (s * 2.3, 4.6, 4.4), (s * 1.6, 2.6, 4.3)])
        h.cube((s * 1.6, 6.6, 5.3), (0.45, 0.6, 0.6), "gold")
    for n, (y, z, ly, lz, col) in enumerate(((3.6, 9.2, 1.3, 2.4, "skyD"), (2.7, 9.9, 1.2, 3.0, "cream"), (1.9, 10.2, 1.1, 3.0, "skyA"), (1.2, 10.3, 1.0, 2.4, "cream"), (0.6, 10.3, 0.9, 1.6, "skyD"))):
        h.cube((0, y + 0.4, z - lz / 2 + 0.55 - (0 if y > 1 else 0.0)), (0.6, ly, lz), col, (-0.2, 0, 0))
    h.cube((0, 2.6, 8.6), (0.85, 2.4, 1.6), "tangD", (-0.3, 0, 0))
    jaw(d("Jaw"), 1, 3, 6, 4, "cream", False, tongue=False)
    d("Jaw").box(0, 7, 4, "cream")
    d("Jaw").cube((0, 5.0, 5.0), (2.4, 3.2, 0.2), "red")
    for s in (-1, 1):
        rein(b, [(s * 1.6, 2.6, 4.3), (s * 1.25, 1.35, seat / d.cell - 0.25)])
    t = d("Tail")
    segs(t, [(1, -4, -2, 2, 3), (0, -7, -4, 3, 3)], skin)
    for k, col in enumerate(("skyD", "cream", "skyA", "cream", "skyD")):
        a = (k - 2) * 0.34
        t.cube((math.sin(a) * 1.6, -7.55 - (0.45 if k == 2 else 0), 3.8 + (2 - abs(k - 2)) * 0.15), (0.75, 2.4, 0.35), col, (-0.22, 0, a))
    for n, s in (("L", -1), ("R", 1)):
        w = d("Wing" + n)
        stripes = ("cream", "skyA", "skyD", "skyA", "cream", "skyA", "tang")
        cols = [(2.2, -2.6, 1.6), (3.3, -1.8, 2.0), (4.4, -3.0, 2.1), (5.5, -2.0, 2.0), (6.6, -3.2, 1.9), (7.7, -1.9, 1.6), (8.8, -2.2, 0.9)]
        for k, (x, y0, y1) in enumerate(cols):
            z = 3.8 + k * 0.3
            rot = (0, -s * 0.25, 0)
            w.cube((s * x, (y0 + y1) / 2, z), (1.2, y1 - y0, 0.4), stripes[k], rot)
            w.cube((s * x, y1, z + 0.1), (1.22, 0.85, 0.75), "tang", rot)
            w.cube((s * x, y0 + 0.3, z - 0.03), (1.15, 0.6, 0.46), "tangD", rot)
        for dx in (-0.3, 0.3):
            w.cube((s * (5.5 + dx), 2.55, 4.6), (0.35, 0.8, 0.45), "bone")
        leg = d("Leg" + n)
        leg.rbox(side(s, 1, 2), (-2, 0), (1, 2), skin, 3)
        leg.box(s * 2, (-1, 1), 0, "tangD")
        claws(leg, (s * 2,), 1.5)
        leg.cube((s * 1.35, 0.9, 0.3), (0.6, 0.9, 0.55), "tangD")
        leg.cube((s * 2.65, 0.9, 0.3), (0.6, 0.9, 0.55), "tangD")
    return d


def mount_infernal():
    """Demon war horse: crown of horns, mane of fire, lava cracks and spiked iron armour."""
    d = Dino("Mount_InfernalRex")
    skin = blot("charD", "char", 0.16, 0.38)
    seat = SEATS[d.name]
    top = seat / d.cell
    b = d("Body")
    b.rbox((-3, 3), (-4, 2), (4, 7), skin)
    belly(b, "basalt", 2, z=4, y=(1, 4, 6))
    saddle(b, seat, -2.2, 1.0, 4.4, d.cell, 8, "red", "gold", 2.4)
    for s in (-1, 1):
        for y, z, ly, lz in ((-3.6, 6.8, 0.45, 2.0), (-3.0, 5.9, 1.3, 0.4), (1.9, 6.4, 0.45, 2.2), (1.2, 5.3, 1.6, 0.4)):
            b.cube((s * 3.53, y, z), (0.16, ly, lz), "detailLava")
        # pauldrons with blades
        b.cube((s * 3.9, 1.4, 6.6), (1.3, 2.2, 1.6), "iron")
        b.cube((s * 4.15, 1.4, 5.7), (1.0, 2.4, 0.4), "detailFire")
        b.shard((s * 4.4, 1.4, 7.0), (s * 0.85, -0.35, 0.3), 2.2, 1.0, "steel", steps=3)
        b.shard((s * 3.8, -3.8, 7.0), (s * 0.5, -0.8, 0.45), 1.7, 0.9, "iron", "steel", 2)
    b.cube((0, -3.6, top - 0.75), (6.4, 1.0, 0.6), "iron")
    h = d("Head")
    h.box((-2, 2), (2, 4), (6, 9), skin)
    h.box((-1, 1), (3, 4), (10, 10), skin)
    h.rbox((-3, 3), (3, 7), (10, 13), skin)
    h.rbox((-2, 2), (8, 10), (10, 11), skin, 3)
    h.cube((0, 6.5, 14.2), (3.0, 3.6, 0.55), "iron")
    h.cube((0, 8.9, 12.2), (2.6, 2.6, 0.5), "iron")
    h.cube((0, 8.35, 13.9), (0.9, 0.35, 0.9), "detailFire", (0, 0.785, 0))
    for s in (-1, 1):
        eye(h, s, 3.5, 7.5, 11.1, 1.45, 1.55, "detailFire", "iron", 2.1, 0.55)
        h.shard((s * 2.8, 4.8, 13.4), (s * 0.75, -0.25, 0.75), 3.0, 1.5, "basalt", "detailLava", 4)
        h.shard((s * 4.6, 4.3, 15.1), (s * 0.05, 0.75, 0.8), 2.5, 0.85, "detailLava", "detailFire", 3)
        h.shard((s * 3.2, 4.0, 10.6), (s * 0.85, -0.6, -0.05), 2.2, 1.0, "basalt", "orange", 3)
        h.cube((s * 3.55, 5.4, 10.5), (0.16, 2.2, 0.35), "detailLava")
        rein(h, [(s * 2.7, 9.2, 10.6), (s * 3.7, 6.0, 9.2), (s * 3.0, 3.0, 8.4)], "red", 0.4)
        h.cube((s * 2.65, 9.3, 10.6), (0.45, 0.7, 0.7), "steel")
    nostrils(h, 1.1, 10.55, 11.45, 0.55)
    teeth(h, 2.35, 8.0, 10.1, 10, 4, 0.55, 0.95)
    for y, z, l in ((3.0, 13.4, 3.0), (2.4, 11.8, 3.2), (2.0, 10.0, 3.0), (2.0, 8.6, 2.0)):
        h.shard((0, y + 1.4, z - 0.3), (0, -0.65, 0.8), l, 1.7, "orange", "detailFire", 3, 0.6)
        for s in (-1, 1):
            h.shard((s * 1.4, y + 1.6, z - 0.9), (s * 0.3, -0.75, 0.65), l * 0.6, 1.1, "red", "orange", 3, 0.6)
    j = d("Jaw")
    jaw(j, 2, 4, 10, 9, "charD", True, 0.6)
    j.box((-1, 1), (4, 8), 8, "basalt")
    j.cube((0, 7.2, 10.08), (2.2, 4.6, 0.2), "detailLava")
    for x in (-0.9, 0.9):
        j.shard((x, 9.4, 8.2), (x * 0.1, 0.2, -1), 1.5, 0.8, "iron", "steel", 2)
    for s in (-1, 1):
        rein(b, [(s * 3.0, 3.0, 8.4), (s * 2.0, 1.1, top - 0.4)], "red", 0.4)
    t = d("Tail")
    segs(t, [(2, -6, -3, 4, 7), (1, -8, -6, 4, 6), (1, -10, -8, 5, 6), (0, -11, -10, 6, 7)], skin)
    for y, z, l in ((-4.4, 7.8, 2.4), (-6.6, 6.8, 2.2), (-8.6, 6.8, 2.0)):
        t.shard((0, y, z), (0, -0.7, 1), l, 1.4, "orange", "detailFire", 3, 0.6)
    t.cube((0, -7.0, 5.5), (3.6, 0.7, 3.4), "iron")
    for s in (-1, 1):
        t.shard((s * 1.6, -7.0, 5.5), (s, -0.1, 0), 1.3, 0.7, "steel", steps=2)
    for v, l, col in (((0, -0.8, 0.8), 3.2, "orange"), ((0.55, -0.85, 0.45), 2.2, "red"), ((-0.55, -0.85, 0.45), 2.2, "red")):
        t.shard((0, -11.0, 7.2), v, l, 1.3, col, "detailFire", 3, 0.7)
    for n, s in (("L", -1), ("R", 1)):
        a = d("Arm" + n)
        arm(a, s, 3.7, 3.0, 6, "char", "detailFire", 2.0, 2)
        a.cube((s * 3.7, 4.0, 4.5), (1.5, 0.8, 1.35), "iron")
        leg = d("Leg" + n)
        leg2(leg, s, 2, 4, -1, 5, skin, "charD", "steel", 3)
        leg.cube((s * 4.7, -1.0, 4.4), (0.6, 2.2, 1.9), "iron")
        leg.shard((s * 4.9, -1.0, 4.6), (s, -0.1, 0.25), 1.4, 0.7, "steel", steps=2)
        for y in (-2.3, -1.1, 0.1):  # burning hooves
            leg.shard((s * 4.45, y, 0.9), (s * 0.35, -0.55, 1), 1.9, 0.8, "orange", "detailFire", 3, 0.7)
    return d


SPECIES = [
    ("PebbleRaptor", pebble_raptor), ("MossTrike", moss_trike), ("AmberRaptor", amber_raptor), ("FernStego", fern_stego),
    ("SwiftRaptor", swift_raptor), ("ShieldTrike", shield_trike), ("SunsetStego", sunset_stego), ("SkyPtero", sky_ptero),
    ("RiverSpino", river_spino), ("CrystalSpino", crystal_spino), ("ObsidianTrike", obsidian_trike), ("AstralPtero", astral_ptero),
    ("TyrantRex", tyrant_rex), ("FrostRex", frost_rex), ("MagmaRex", magma_rex), ("MeteorRex", meteor_rex),
    ("VoidTitan", void_titan), ("CelestialTitan", celestial_titan),
    ("Mount_Raptor", mount_raptor), ("Mount_Triceratops", mount_trike), ("Mount_Pterodactyl", mount_ptero), ("Mount_InfernalRex", mount_infernal),
]
BIPED = {"Body", "Head", "Jaw", "Tail", "LegL", "LegR", "ArmL", "ArmR"}
QUAD = {"Body", "Head", "Jaw", "Tail", "LegFL", "LegFR", "LegBL", "LegBR"}
FLYER = {"Body", "Head", "Jaw", "Tail", "LegL", "LegR", "WingL", "WingR"}


def check(d):
    names = set(d.parts)
    assert names in (BIPED, QUAD, FLYER, QUAD | {"WingL", "WingR"}), (d.name, sorted(names))


def report(name, meshes):
    lo, hi = V((1e9,) * 3), V((-1e9,) * 3)
    tris, per = 0, {}
    for part, m in meshes.items():
        for verts, _ in m.parts.values():
            tris += len(verts) // 2
            per[part] = per.get(part, 0) + len(verts) // 2
            for v in verts:
                lo, hi = V(map(min, lo, v)), V(map(max, hi, v))
    l, h, w, _ = OLD[name]
    size = hi - lo
    flags = "".join(f" {tag}{(now / old - 1) * 100:+.0f}%" for tag, now, old in (("L", size.y, l), ("H", size.z, h), ("W", size.x, w)) if abs(now / old - 1) > 0.15)
    line = f"STAT {name:18s} tris {tris:5d}  L {size.y:5.2f}/{l:5.2f}  H {size.z:5.2f}/{h:5.2f}  W {size.x:5.2f}/{w:5.2f}  z0 {lo.z:.3f} y {lo.y:.2f}..{hi.y:.2f}{flags}"
    if name in SEATS:
        top = max(v[2] for verts, _ in [meshes["Body"].parts[""]] for v in verts)
        line += f"  seat {top:.3f}/{SEATS[name]}"
    print(line)
    assert tris <= LIMIT, f"{name}: {tris} triangles"
    return tris


# ------------------------------------------------------------------ preview
def limb_hinge(limb, lo, hi):
    """DinoAnimator.placeHinges, in Blender coordinates (game -Z is +Y here)."""
    c, h = (lo + hi) / 2, hi.z - lo.z
    if limb.startswith(("Leg", "Arm")):
        return V((c.x, c.y, hi.z - h * 0.1))
    if limb == "Head":
        return V((c.x, lo.y, lo.z + h * 0.3))
    if limb == "Jaw":
        return V((c.x, lo.y, hi.z))
    if limb == "Tail":
        return V((c.x, hi.y, c.z))
    return V((lo.x if c.x > 0 else hi.x, c.y, c.z))


def build_preview(kit, name, fn, pose=None):
    """The dino as objects under one empty. pose: {limb: (axis, degrees)} about the game's hinge."""
    d = fn()
    meshes = d.meshes(kit, d.shift())
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    holders, boxes = {}, {}
    for part, m in meshes.items():
        lo, hi = V((1e9,) * 3), V((-1e9,) * 3)
        for verts, _ in m.parts.values():
            for v in verts:
                lo, hi = V(map(min, lo, v)), V(map(max, hi, v))
        boxes[part] = (lo, hi)
        ob = m.build()
        ob.parent = root
        holders[part] = ob
    if pose:
        matrices = {}
        for part, ob in holders.items():
            turns = pose.get(part, [])
            mat = Matrix.Identity(4)
            hinge = limb_hinge(part, *boxes[part])
            for axis, deg in turns:
                mat = Matrix.Translation(hinge) @ Matrix.Rotation(math.radians(deg), 4, axis) @ Matrix.Translation(-hinge) @ mat
            matrices[part] = mat
        if "Head" in matrices:  # the jaw rides on the head
            matrices["Jaw"] = matrices["Head"] @ matrices.get("Jaw", Matrix.Identity(4))
        for part, ob in holders.items():
            ob.matrix_basis = matrices[part]
    return root, meshes


# the furthest DinoMoves pushes a joint: leg lead 0.9 rad, jaw 0.85, wing 1.2
LIMITS = (
    ("up", {"LegFL": [("X", 50)], "LegFR": [("X", 50)], "LegL": [("X", 50)], "LegR": [("X", -50)], "LegBL": [("X", -50)], "LegBR": [("X", -50)],
            "Jaw": [("X", -49)], "WingL": [("Y", 69)], "WingR": [("Y", -69)], "Tail": [("Z", 35)]}),
    ("down", {"LegFL": [("X", -50)], "LegFR": [("X", -50)], "LegL": [("X", -50)], "LegR": [("X", 50)], "LegBL": [("X", 50)], "LegBR": [("X", 50)],
              "Head": [("X", 30), ("Z", 30)], "Jaw": [("X", -49)], "WingL": [("Y", -55)], "WingR": [("Y", 55)], "Tail": [("Z", -35)]}),
)


def drop(root):
    for ob in list(root.children_recursive) + [root]:
        bpy.data.objects.remove(ob)


def floor(kit, radius):
    m = Mesh(kit, "Floor")
    n = int(radius // 2) + 1
    for i in range(-n, n):
        for j in range(-n, n):
            if math.hypot(i * 2 + 1, j * 2 + 1) < radius:
                m.quad([(i * 2, j * 2, -0.01), (i * 2 + 2, j * 2, -0.01), (i * 2 + 2, j * 2 + 2, -0.01), (i * 2, j * 2 + 2, -0.01)], "grassA" if (i + j) % 2 else "grassB")
    return m.build()


def tile_render(path, scale, height, tilt, px):
    """Orthographic shot looking +Y, a little from above, `scale` studs wide."""
    sc = bpy.context.scene
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.type, cam.data.ortho_scale = "ORTHO", scale
    direction = V((0, math.cos(tilt), -math.sin(tilt)))
    cam.location = V((0, 0, height)) - direction * 100
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.resolution_x = sc.render.resolution_y = px
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)


def compose(paths, out, cols, px):
    rows = (len(paths) + cols - 1) // cols
    sheet = np.ones((rows * px, cols * px, 4), dtype=np.float32)
    for n, path in enumerate(paths):
        img = bpy.data.images.load(path)
        data = np.empty(px * px * 4, dtype=np.float32)
        img.pixels.foreach_get(data)
        r, c = rows - 1 - n // cols, n % cols
        sheet[r * px:(r + 1) * px, c * px:(c + 1) * px] = data.reshape(px, px, 4)
        sheet[r * px:(r + 1) * px, c * px:c * px + 3, :3] = 0.15
        sheet[r * px:r * px + 3, c * px:(c + 1) * px, :3] = 0.15
        bpy.data.images.remove(img)
        os.remove(path)
    img = bpy.data.images.new("sheet", cols * px, rows * px)
    img.pixels.foreach_set(sheet.ravel())
    img.filepath_raw, img.file_format = out, "PNG"
    img.save()
    bpy.data.images.remove(img)
    print("SHEET", out)


POSES = (
    ("A", {"LegFL": [("X", 25)], "LegBR": [("X", 25)], "LegFR": [("X", -25)], "LegBL": [("X", -25)], "LegL": [("X", 25)], "LegR": [("X", -25)],
           "ArmL": [("X", -25)], "ArmR": [("X", 25)], "Head": [("X", 25)], "Jaw": [("X", -25)], "Tail": [("Z", 25)],
           "WingL": [("Y", 25)], "WingR": [("Y", -25)]}),
    ("B", {"LegFL": [("X", -25)], "LegBR": [("X", -25)], "LegFR": [("X", 25)], "LegBL": [("X", 25)], "LegL": [("X", -25)], "LegR": [("X", 25)],
           "ArmL": [("X", 25)], "ArmR": [("X", -25)], "Head": [("X", -25), ("Z", 15)], "Jaw": [("X", -40)], "Tail": [("Z", -25), ("X", 12)],
           "WingL": [("Y", -35)], "WingR": [("Y", 35)]}),
)


def preview(mode, out, ids):
    os.makedirs(out, exist_ok=True)
    reset()
    light_scene()
    kit = Kit("Dinos", EXTRA, USE)
    stage = Kit("DinoStage", None, ["grassA", "grassB", "shirt", "skin", "pants"])
    chosen = [(n, f) for n, f in SPECIES if not ids or n in ids]
    poses = LIMITS if mode == "limit" else POSES
    if mode in ("pose", "limit"):
        jobs = [(n, f, tag, pose) for n, f in chosen for tag, pose in (("rest", None),) + poses]
        cols, per = 3, 12
    else:
        jobs = [(n, f, "", None) for n, f in chosen]
        cols, per = 3, 6
    px = 640 if mode not in ("pose", "limit") else 520
    for page in range(0, len(jobs), per):
        group = jobs[page:page + per]
        big = max(max(OLD[n][0], OLD[n][1] * 1.1, OLD[n][2]) for n, *_ in group)
        paths = []
        for k, (name, fn, tag, pose) in enumerate(group):
            root, _ = build_preview(kit, name, fn, pose)
            # sheets scale each picture to its row's biggest; a pose row fits its own dino
            size = max(OLD[name][0], OLD[name][1] * 1.1, OLD[name][2]) if mode in ("pose", "limit") else big
            turn = {"front": math.radians(180 - 36), "side": math.radians(-90), "back": math.radians(36), "pose": math.radians(-60), "limit": math.radians(-60), "face": math.radians(180)}[mode]
            root.rotation_euler = (0, 0, turn)
            scale = size * (1.12 if mode in ("pose", "limit") else 1.2)
            extra = [root, floor(stage, size * 0.75)]
            if k == 0 and mode not in ("pose", "limit"):
                scale += 4.6
                root.location = (2.3, 0, 0)
                man = dummy(stage, (-scale * 0.5 + 2.3, 0, 0), math.pi + 0.2)
                extra.append(man)
            made = text(name.replace("_", " ") + (f"  {tag}" if tag else ""), scale * 0.05, (0, -size * 0.55, scale * 0.015), "FFFFFF")
            path = os.path.join(out, f"_tile{k}.png")
            tile_render(path, scale, size * 0.34, math.radians(16 if mode != "side" else 6), px)
            paths.append(path)
            for ob in extra:
                drop(ob)
            for ob in made:
                bpy.data.objects.remove(ob)
        tag = f"{page // per + 1}" if not ids else "_".join(n.replace("Mount_", "M") for n, *_ in group[:2])
        compose(paths, os.path.join(out, f"{mode}_{tag}.png"), cols, px)


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["stats"]
    mode = args[0]
    if mode == "export":
        reset()
        g = Group("Dinos", EXTRA, USE)
        total = 0
        for name, fn in SPECIES:
            if args[1:] and name not in args[1:]:
                continue
            d = fn()
            check(d)
            meshes = d.meshes(g.kit, d.shift())
            total += report(name, meshes)
            info = {"seat": SEATS[name]} if name in SEATS else {}
            root = g.export("Dino_" + name, meshes, **info)
            drop(root)
        print(f"MATERIALS {len(g.kit.mats)}  TRIANGLES {total}")
        g.save()
    elif mode == "stats":
        reset()
        kit = Kit("Dinos", EXTRA, USE)
        print(f"MATERIALS {len(kit.mats)}")
        for name, fn in SPECIES:
            if not args[1:] or name in args[1:]:
                d = fn()
                check(d)
                report(name, d.meshes(kit, d.shift()))
    else:
        preview(mode, args[1], args[2:])


if __name__ == "__main__":
    main()
