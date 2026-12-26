"""Hand tools, traps, eggs and loot in the blocky studded style (Group "Items").

Run:  bash tools/blender/style/run.sh tools/blender/style/items.py [preview folder] [view ...]
Close-up views eggs_a eggs_b loot_a loot_b are only rendered when named.
Every run exports all models to assets/rebuild/Items. With a preview folder it also renders
(views: tools hand eggs loot traps; none given = all).

Front is +Y. Tools: grip at the origin, shaft along +Z. Everything else: origin at the ground centre.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *  # noqa: E402,F403
from area import Group  # noqa: E402

# ------------------------------------------------------------------ materials
USE = ("grassA", "grassB", "wood", "woodD", "woodL", "rope", "bone", "boneD", "metal", "gold", "stone", "moss",
       "leafB", "leafC", "white", "cream", "red", "blue", "yellow", "orange", "pink", "dark", "amber", "bulb",
       "skin", "shirt", "pants")
EXTRA = {
    # tools
    "stoneD": ("rock", "7C84A6"), "iron": ("metal", "B9CBE6"), "ironD": ("metal", "6C7FA8"),
    "laserR": ("metal", "F0343C"), "laserK": ("metal", "3B3358"), "cosP": ("metal", "8A45F0"), "cosD": ("metal", "4B2A9E"),
    "cyan": ("crystal", "30E0F5"),
    # glows
    "redG": ("glow", "FF5A6A", "glow"), "lavaG": ("glow", "FF6A10", "glow"), "purpG": ("glow", "B450FF", "glow"),
    "cyanG": ("glow", "4FFFF0", "glow"), "iceG": ("glow", "A8ECFF", "glow"), "goldG": ("glow", "FFD84A", "glow"),
    "pinkG": ("glow", "FF5AE0", "glow"),
    # eggs
    "e1": ("rock", "A9AAB6"), "e1b": ("rock", "8C8E9E"), "e1d": ("rock", "5E5A72"),
    "e2": ("rock", "8FB86A"), "e3": ("crystal", "FFA528"), "e3b": ("crystal", "FFDC6E"),
    "e4": ("leaf", "3CB45A"), "e4b": ("leaf", "AAF06E"), "e5": ("leaf", "32AAC8"), "e5b": ("stud", "FF783C"),
    "e6": ("leaf", "5078E6"), "e7": ("leaf", "EB6E50"), "e8": ("leaf", "82CDFF"), "e8b": ("cloth", "4F9FF0"),
    "e9": ("leaf", "288C96"), "e10": ("leaf", "8C5F3C"), "e11": ("crystal", "C4EAFF"), "e12": ("rock", "6A2C34"),
    "e13": ("crystal", "785FD7"), "e14": ("crystal", "3E3064"), "e14b": ("crystal", "6A4CA8"),
    "e15": ("rock", "3E1C78"), "e16": ("stud", "4B55CD"), "e17": ("stud", "F5F8FF"),
    # loot
    "slab": ("rock", "C98A55"), "slabD": ("rock", "9C5F3A"), "ambA": ("crystal", "FF9A20"), "ambB": ("crystal", "FFBC38"),
    "ambD": ("crystal", "D86A10"), "bug": ("stud", "57231A"), "goldR": ("rock", "D99A1E"),
    "dia": ("crystal", "8FEAF8"), "diaD": ("crystal", "4FB8E8"), "mag": ("rock", "5C2A34"), "ice": ("crystal", "9FD6FF"),
    "vd": ("rock", "442078"), "vdL": ("crystal", "B890F0"), "ast": ("rock", "5566E0"), "div": ("tile", "FFF3BE"),
    "gx": ("rock", "4A2A9A"), "gxB": ("crystal", "E65AFF"),
    # traps
    "tar": ("stud", "43295E"), "tarL": ("stud", "69459A"),
}


# ------------------------------------------------------------------ helpers
def box(m, size, pos, mat, tile=1.0, rot=None, **k):
    m.box(size, pos, mat, tile, rot, **k)


def rx(a):
    return Matrix.Rotation(math.radians(a), 3, "X")


def ry(a):
    return Matrix.Rotation(math.radians(a), 3, "Y")


def rz(a):
    return Matrix.Rotation(math.radians(a), 3, "Z")


def spike(m, base, d, length, width, mats, steps=3, tile=1.0):
    """Stepped pointed shard: shrinking blocks from base along d. mats: one name, or (root ... tip)."""
    d = V(d).normalized()
    rot = d.to_track_quat("Z", "Y").to_matrix()
    mats = (mats,) if isinstance(mats, str) else mats
    step = length / steps
    for s in range(steps):
        w = width * (1 - s / steps * 0.8)
        box(m, (w, w, step * 1.06), V(base) + d * step * (s + 0.5), mats[min(len(mats) - 1, s * len(mats) // steps)],
            tile, rot, skip="" if s == 0 else "b")


def star(m, pos, size, mat, turn=0.0):
    """A little four-point star, facing +Y."""
    r = rz(turn)
    t = size * 0.28
    box(m, (size, t, t), pos, mat, size, r)
    box(m, (t, t, size), pos, mat, size, r)
    box(m, (size * 0.5, t * 1.25, size * 0.5), pos, mat, size, r)


def band(m, z, half, h, mat, centre=(0, 0), t=None, tile=0.5):
    """Square collar round a shaft."""
    box(m, (half * 2, half * 2, h), (centre[0], centre[1], z), mat, tile)


def pixels(m, rows, key, cell, depth, origin, tile=None, bumps=None):
    """Pixel art standing in the XZ plane, facing +Y. rows: strings, top first. key: char -> material.
    Character columns run left to right as seen from the front (from +Y that is -X). bumps: char -> extra depth."""
    v = {}
    h, w = len(rows), len(rows[0])
    for r, line in enumerate(rows):
        for c, ch in enumerate(line):
            if ch in key:
                v[c, h - 1 - r] = ch
    o = V(origin)
    left = dict(v)
    for r in range(h):
        for c in range(w):
            ch = left.get((c, r))
            if ch is None:
                continue
            c1 = c
            while left.get((c1 + 1, r)) == ch:
                c1 += 1
            r1 = r
            while all(left.get((i, r1 + 1)) == ch for i in range(c, c1 + 1)):
                r1 += 1
            for i in range(c, c1 + 1):
                for j in range(r, r1 + 1):
                    del left[i, j]
            d = depth + (bumps or {}).get(ch, 0)
            size = ((c1 - c + 1) * cell, d, (r1 - r + 1) * cell)
            x = ((w - 1) / 2 - (c + c1) / 2) * cell
            box(m, size, o + V((x, d / 2, (r + r1 + 1) / 2 * cell)), key[ch], tile or cell, skip="k")


# ------------------------------------------------------------------ tools
def wooden_shovel(m):
    box(m, (0.24, 0.24, 2.3), (0, 0, 0.55), "woodL", 1.0)  # shaft
    # D handle: a yoke, two uprights and the bar, with a real hole between them
    box(m, (0.82, 0.24, 0.18), (0, 0, -0.57), "woodD", 0.6)
    for x in (-0.32, 0.32):
        box(m, (0.18, 0.24, 0.4), (x, 0, -0.84), "woodD", 0.4)
    box(m, (0.82, 0.28, 0.18), (0, 0, -1.08), "wood", 0.6)
    band(m, -0.42, 0.17, 0.14, "rope")
    # one collar where the blade meets the shaft
    for z, half in ((1.3, 0.19), (1.44, 0.22), (1.58, 0.2)):
        band(m, z, half, 0.14, "rope")
    # one wide scooped blade, longer than it is broad: flat shoulders, straight sides, a rounded point
    z0, z1, z2, full = 1.72, 2.72, 3.52, 1.22

    def course(z, h, w):  # the middle plank sits back, the two outer ones come forward
        mid = min(w, 0.44)
        box(m, (mid, 0.12, h), (0, -0.04, z), "woodL", 0.9)
        if w > mid:
            side = (w - mid) / 2
            for s in (-1, 1):
                box(m, (side + 0.01, 0.12, h), (s * (mid + side) / 2, 0.05, z), "wood", 0.9)

    course((z0 + z1) / 2, z1 - z0, full)
    rows = 6
    for n in range(rows):
        course(z1 + (n + 0.5) * (z2 - z1) / rows, (z2 - z1) / rows + 0.008, full * (1 - ((n + 0.5) / rows) ** 1.7) + 0.12)
    for s in (-1, 1):
        box(m, (0.13, 0.26, z1 - z0 + 0.1), (s * 0.64, 0.14, (z0 + z1) / 2 + 0.05), "woodD", 1.2)  # raised edges
        a, c = V((s * 0.62, 0.12, z1)), V((s * 0.45, 0.1, 3.14))
        box(m, (0.12, 0.2, (c - a).length + 0.08), (a + c) / 2, "woodD", 1.0, (c - a).to_track_quat("Z", "Y").to_matrix())
        box(m, (0.48, 0.36, 0.14), (s * 0.45, 0.04, z0), "woodD", 0.5)  # flat tread for the foot
        for x, z in ((0.42, 1.98), (0.42, 2.55)):
            box(m, (0.11, 0.08, 0.11), (s * x, 0.13, z), "ironD", 0.11, skip="k")
    box(m, (0.3, 0.2, 0.75), (0, 0.05, 2.04), "woodD", 0.8)  # the shaft's socket running into the blade
    box(m, (0.18, 0.15, 0.36), (0, 0.04, 2.58), "woodD", 0.5)
    box(m, (0.11, 0.08, 0.11), (0, 0.17, 2.0), "ironD", 0.11, skip="k")


def pick_head(m, z, half, cell, mats, droop, thick, tall, chip=0.0, seed=0):
    """Voxel pick head lying along Y with its tips curving down."""
    v = Vox(seed)
    n = round(half / cell)
    for j in range(-n, n + 1):
        t = abs(j) / n
        h = max(1, round(tall * (1 - t * 0.75)))
        w = thick if t < 0.6 else 1
        top = round((-droop * t * t) / cell) + h // 2
        for i in range(-(w // 2), w // 2 + 1):
            for k in range(top - h + 1, top + 1):
                if chip and abs(i) == w // 2 and w > 1 and m.rnd.random() < chip:
                    continue
                v.cells[i, j, k] = mats[0] if wobble((i, j, k), 0.55, seed + 2) > -0.05 else mats[1]
    v.emit(m, cell, (0, 0, z), tile=cell * 2, vary=0.25)


def stone_pick(m):
    box(m, (0.28, 0.28, 1.7), (0, 0, -0.05), "wood", 1.0)
    box(m, (0.27, 0.27, 1.9), (0.03, 0, 1.7), "woodL", 1.0, ry(1.5))
    box(m, (0.4, 0.4, 0.22), (0, 0, -0.9), "woodD", 0.4)
    for z in (-0.28, -0.08, 0.12, 0.32):
        band(m, z, 0.19, 0.13, "rope")
    pick_head(m, 2.62, 1.45, 0.23, ("stone", "stoneD"), 0.62, 3, 3, 0.3, 4)
    for a in (42, -42):  # rope tied crosswise over the stone, both sides
        box(m, (0.86, 0.18, 1.05), (0, 0, 2.66), "rope", 0.5, rx(a))
    for z in (2.0, 2.16):
        band(m, z, 0.21, 0.11, "rope")
    box(m, (0.34, 0.34, 0.28), (0.03, 0, 3.12), "woodL", 0.4)


def iron_pick(m):
    box(m, (0.27, 0.27, 3.5), (0, 0, 0.95), "woodD", 1.0)
    box(m, (0.44, 0.44, 0.24), (0, 0, -0.92), "iron", 0.5)
    for n in range(5):
        band(m, -0.34 + n * 0.19, 0.19 if n % 2 else 0.2, 0.17, "blue")
    band(m, -0.5, 0.2, 0.12, "ironD")
    band(m, 0.56, 0.2, 0.12, "ironD")
    for s in (-1, 1):  # smooth stepped arms, sharp white tips
        for n, (y, z, t, h, mat) in enumerate(((0.5, 2.74, 0.34, 0.46, "iron"), (0.83, 2.65, 0.3, 0.38, "iron"),
                                               (1.13, 2.49, 0.24, 0.32, "iron"), (1.37, 2.28, 0.18, 0.25, "white"),
                                               (1.54, 2.06, 0.11, 0.2, "white"))):
            box(m, (t, 0.44 if n < 3 else 0.34, h), (0, s * y, z), mat, 0.5)
        box(m, (0.16, 0.8, 0.12), (0, s * 0.7, 2.98), "white", 0.5, rx(-s * 14))
    box(m, (0.62, 0.66, 0.74), (0, 0, 2.72), "ironD", 0.7)
    for z in (2.42, 3.02):
        box(m, (0.7, 0.74, 0.14), (0, 0, z), "iron", 0.7)
    for s in (-1, 1):
        box(m, (0.1, 0.34, 0.34), (s * 0.33, 0, 2.72), "blue", 0.34, rx(45))
    box(m, (0.3, 0.3, 0.2), (0, 0, 3.18), "iron", 0.3)
    band(m, 2.2, 0.2, 0.26, "iron")
    band(m, 2.0, 0.18, 0.12, "blue")


def round_block(m, width, height, z, mat, tile=0.5):
    """An eight-sided disc: two squares turned 45 degrees to each other."""
    box(m, (width, width, height), (0, 0, z), mat, tile)
    box(m, (width * 0.98, width * 0.98, height * 0.96), (0, 0, z), mat, tile, rz(45))


def bone_drill(m):
    box(m, (0.28, 0.28, 1.45), (0, 0, -0.08), "bone", 0.8)  # grip bone
    for x in (-0.18, 0.18):
        box(m, (0.32, 0.4, 0.3), (x, 0, -0.86), "bone", 0.4)
    for n in range(4):
        band(m, -0.3 + n * 0.2, 0.19, 0.14, "red" if n % 2 else "boneD")
    # motor housing: a core caged by four dino bones, two bone handles and a gauge
    box(m, (0.74, 0.74, 0.86), (0, 0, 1.05), "boneD", 0.8)
    for x in (-0.4, 0.4):
        for y in (-0.4, 0.4):
            box(m, (0.2, 0.2, 0.78), (x, y, 1.05), "bone", 0.8)
            for z in (0.63, 1.47):
                box(m, (0.3, 0.3, 0.18), (x, y, z), "bone", 0.3)
    for s in (-1, 1):
        box(m, (0.6, 0.18, 0.18), (s * 0.68, 0, 1.08), "bone", 0.6)
        box(m, (0.22, 0.28, 0.5), (s * 1.02, 0, 1.08), "laserK", 0.5)  # hand grip
        for z in (0.78, 1.38):
            box(m, (0.3, 0.34, 0.14), (s * 1.02, 0, z), "bone", 0.3)
        box(m, (0.46, 0.1, 0.46), (0, s * 0.45, 1.06), "gold", 0.5)
        box(m, (0.3, 0.1, 0.3), (0, s * 0.51, 1.06), "cyanG", 0.3)
        box(m, (0.06, 0.05, 0.2), (0.03, s * 0.57, 1.1), "laserK", 0.2, ry(35))  # needle
    # round gold chuck holding the bit
    round_block(m, 0.84, 0.2, 1.6, "gold")
    round_block(m, 0.62, 0.16, 1.77, "gold")
    # the bit: a slim dark steel core with a bone flight winding round it, open gaps between the turns
    z0, z1 = 1.86, 3.5

    def outer(t):
        return 0.56 - 0.4 * t

    for n, w in enumerate((0.3, 0.27, 0.23, 0.19, 0.15)):
        box(m, (w, w, (z1 - z0) / 5 + 0.02), (0, 0, z0 + (n + 0.5) * (z1 - z0) / 5), "ironD", 0.4)
    pitch, per = 0.52, 10
    count = int((z1 - z0 - 0.06) / pitch * per)
    for n in range(count):
        t = n / count
        a = TAU * n / per
        r = outer(t)
        inner = 0.05
        mid = (r + inner) / 2
        slope = math.degrees(math.atan2(pitch, TAU * r * 0.8))
        z = z0 + pitch * n / per
        turn = rz(math.degrees(a)) @ rx(slope)
        box(m, (r - inner, TAU * r * 0.8 / per + 0.04, 0.17), (math.cos(a) * mid, math.sin(a) * mid, z),
            "bone", 0.6, turn)
    for w, h, z, mat in ((0.24, 0.2, 3.56, "gold"), (0.17, 0.18, 3.72, "iron"), (0.11, 0.16, 3.86, "iron"), (0.055, 0.12, 3.97, "white")):
        box(m, (w, w, h), (0, 0, z), mat, 0.3, rz(45))


def laser_excavator(m):
    box(m, (0.3, 0.36, 1.3), (0, 0, 0.0), "laserK", 0.6)
    for z in (-0.36, -0.12, 0.12, 0.36):
        band(m, z, 0.2, 0.11, "laserR")
    box(m, (0.6, 0.66, 0.36), (0, 0, -0.82), "laserR", 0.5)
    box(m, (0.4, 0.46, 0.14), (0, 0, -1.04), "laserK", 0.4)
    box(m, (0.2, 0.7, 0.14), (0, 0, -0.82), "redG", 0.3)
    box(m, (0.12, 0.14, 0.9), (0, 0.42, -0.2), "laserK", 0.5)  # hand guard
    box(m, (0.12, 0.5, 0.12), (0, 0.24, -0.6), "laserK", 0.4)
    # body
    box(m, (0.9, 0.94, 1.15), (0, 0, 1.24), "laserK", 0.6)
    box(m, (0.66, 0.66, 0.2), (0, 0, 0.6), "laserR", 0.5)
    for s in (-1, 1):  # red armour plates and vents
        box(m, (0.16, 0.8, 0.92), (s * 0.5, -0.04, 1.3), "laserR", 0.5)
        for z in (1.02, 1.24, 1.46):
            box(m, (0.1, 0.46, 0.1), (s * 0.59, 0.02, z), "redG" if z == 1.24 else "laserK", 0.3)
        box(m, (0.22, 0.3, 0.5), (s * 0.5, 0.02, 1.9), "laserR", 0.4)
    box(m, (0.6, 0.14, 0.8), (0, 0.5, 1.24), "laserR", 0.5)
    box(m, (0.26, 0.1, 0.4), (0, 0.6, 1.3), "redG", 0.3)
    box(m, (0.44, 0.34, 0.86), (0, -0.62, 1.3), "laserR", 0.5)  # power pack
    for z in (0.92, 1.68):
        box(m, (0.52, 0.42, 0.14), (0, -0.62, z), "metal", 0.4)
    box(m, (0.18, 0.1, 0.5), (0, -0.82, 1.3), "redG", 0.3)
    # barrel: a glowing core caged by dark coils
    box(m, (0.38, 0.38, 1.0), (0, 0, 2.3), "redG", 1.0)
    for z in (1.93, 2.27, 2.61):
        box(m, (0.62, 0.62, 0.13), (0, 0, z), "laserK", 0.4)
    for x, y in ((0.27, 0.27), (-0.27, 0.27), (0.27, -0.27), (-0.27, -0.27)):
        box(m, (0.1, 0.1, 0.92), (x, y, 2.3), "metal", 0.5)
    box(m, (0.72, 0.72, 0.22), (0, 0, 2.86), "laserR", 0.5)
    for x, y in ((0.28, 0), (-0.28, 0), (0, 0.28), (0, -0.28)):
        box(m, (0.15, 0.15, 0.4), (x * 1.15, y * 1.15, 3.13), "laserR", 0.3)
        box(m, (0.15, 0.15, 0.14), (x * 0.8, y * 0.8, 3.33), "laserK", 0.3)
    box(m, (0.24, 0.24, 0.3), (0, 0, 3.1), "redG", 0.3)


def cosmic_jackhammer(m):
    box(m, (0.28, 0.28, 2.3), (0, 0, 0.5), "cosD", 0.6)
    for z in (-0.3, -0.06, 0.18, 0.42):
        band(m, z, 0.2, 0.15, "cyan")
    box(m, (1.3, 0.24, 0.24), (0, 0, -0.72), "cosP", 0.5)  # T handle
    for s in (-1, 1):
        box(m, (0.3, 0.36, 0.36), (s * 0.68, 0, -0.72), "cyan", 0.36)
    box(m, (0.34, 0.34, 0.34), (0, 0, -0.72), "gold", 0.34)
    box(m, (0.22, 0.22, 0.22), (0, 0, -0.99), "pinkG", 0.22, ry(45))
    box(m, (0.56, 0.56, 0.2), (0, 0, 1.45), "gold", 0.4)
    box(m, (0.44, 0.44, 0.3), (0, 0, 1.68), "cosP", 0.4)
    # hammer head: a frame round the galaxy core, striking along Y
    z = 2.5
    for dz in (-0.55, 0.55):
        box(m, (0.92, 1.3, 0.24), (0, 0, z + dz), "cosP", 0.6)
        box(m, (0.6, 1.0, 0.1), (0, 0, z + dz * 1.29), "gold", 0.6)
    for s in (-1, 1):
        box(m, (0.92, 0.26, 0.86), (0, s * 0.56, z), "cosP", 0.6)
        box(m, (1.04, 0.3, 1.46), (0, s * 0.82, z), "cosD", 0.6)
        box(m, (1.12, 0.14, 0.18), (0, s * 0.82, z + 0.5), "gold", 0.4)
        box(m, (1.12, 0.14, 0.18), (0, s * 0.82, z - 0.5), "gold", 0.4)
    spike(m, (0, 0.95, z), (0, 1, 0), 0.8, 0.82, ("cyan", "cyan", "cyanG"), 3, 0.5)  # chisel
    box(m, (0.72, 0.3, 0.72), (0, -1.1, z), "gold", 0.5)
    box(m, (0.4, 0.16, 0.4), (0, -1.3, z), "pinkG", 0.4, ry(45))
    v = Vox(9)
    v.ellipsoid((0, 0, 0), (2.3, 2.3, 2.3), lambda i, j, k: "pinkG" if (i + k * 2 - j) % 5 == 0 else
                "cyanG" if (i - k + j * 2) % 7 == 0 else "gx")
    v.emit(m, 0.19, (0, 0, z), tile=0.38, vary=0.1)
    for x, y, dz, s, mat in ((0.95, 0.55, 0.55, 0.42, "goldG"), (-1.0, -0.2, 0.25, 0.5, "cyanG"), (0.85, -0.8, -0.55, 0.3, "cyanG"),
                             (-0.8, 0.9, -0.6, 0.32, "goldG"), (0.2, -0.3, 0.9, 0.36, "goldG")):
        star(m, (x, y, z + dz), s, mat, 40 if x > 0 else -40)


def bone_club(m):
    for z0, z1, w, mat in ((-0.85, 0.7, 0.3, "bone"), (0.7, 1.4, 0.4, "bone"), (1.4, 2.0, 0.54, "bone"), (2.0, 2.6, 0.7, "bone")):
        box(m, (w, w, z1 - z0), (0, 0, (z0 + z1) / 2), mat, 0.6)
    for x in (-0.19, 0.19):
        box(m, (0.38, 0.44, 0.34), (x, 0, -0.96), "boneD", 0.4)
    v = Vox(6)
    for s in (-1, 1):
        v.ellipsoid((s * 1.9, 0, 0.3 * s), (2.4, 2.5, 2.5), "bone", 0.1)
    v.ellipsoid((0, 0, -1.6), (2.6, 2.2, 2.0), "boneD")
    v.emit(m, 0.22, (0, 0, 2.8), tile=0.44, vary=0.15)
    for n in range(5):
        band(m, -0.36 + n * 0.2, 0.2, 0.16, "rope" if n % 2 else "red")
    for z in (1.62, 1.82):
        band(m, z, 0.31, 0.12, "rope")
    for d, at in (((1, 0.4, 0.3), (0.5, 0.2, 2.9)), ((-1, 0.3, 0.2), (-0.5, 0.2, 2.6)), ((0.2, 1, 0.2), (0.15, 0.4, 2.45)),
                  ((-0.3, -1, 0.3), (-0.2, -0.4, 2.85))):
        spike(m, at, d, 0.55, 0.26, ("boneD", "ironD"), 3, 0.3)


TOOLS = {"Tool_WoodenShovel": wooden_shovel, "Tool_StonePick": stone_pick, "Tool_IronPick": iron_pick, "Tool_BoneDrill": bone_drill,
         "Tool_LaserExcavator": laser_excavator, "Tool_CosmicJackhammer": cosmic_jackhammer, "BoneClub": bone_club}


# ------------------------------------------------------------------ traps
def bear_trap(m):
    for size, mat in (((3.2, 1.9, 0.3), "ironD"), ((1.9, 3.2, 0.3), "ironD"), ((2.6, 2.6, 0.36), "metal")):
        box(m, size, (0, 0, size[2] / 2), mat, 1.3, skip="b")
    box(m, (1.5, 1.5, 0.22), (0, 0, 0.42), "red", 0.75)
    box(m, (0.8, 0.8, 0.16), (0, 0, 0.6), "yellow", 0.8, rz(45))
    box(m, (0.6, 5.0, 0.24), (0, 0, 0.12), "ironD", 0.6)
    for s in (-1, 1):  # hinges
        box(m, (0.9, 0.5, 0.75), (0, s * 2.45, 0.38), "laserK", 0.5)
        box(m, (1.1, 0.26, 0.26), (0, s * 2.45, 0.58), "gold", 0.4)
    for side in (-1, 1):  # two open jaws with dino teeth
        pts = [V((side * 2.55 * math.sin(a), -2.45 * math.cos(a), 0.34)) for a in (math.pi * n / 8 for n in range(9))]
        for a, b in zip(pts, pts[1:]):
            d = b - a
            box(m, (0.46, d.length + 0.12, 0.42), (a + b) / 2, "metal", 0.6, rz(-math.degrees(math.atan2(d.x, d.y))))
        for n, p in enumerate(pts[1:-1]):
            inward = V((-p.x, -p.y, 0)).normalized()
            tall = 1.25 if n % 2 == 0 else 0.95
            spike(m, p + V((0, 0, 0.12)), inward * 0.38 + V((0, 0, 1)), tall, 0.46, ("boneD", "bone", "white"), 3, 0.4)
    for n in range(4):  # chain to a peg
        box(m, (0.34, 0.2 if n % 2 else 0.34, 0.14 if n % 2 == 0 else 0.3), (-0.2 * n, -2.95 - n * 0.2, 0.15), "ironD", 0.3)
    box(m, (0.34, 0.34, 0.8), (-0.85, -3.7, 0.4), "woodD", 0.4)


def tar_trap(m):
    cell = 0.36
    v = Vox(8)
    for i in range(-10, 11):
        for j in range(-10, 11):
            d = math.hypot(i, j * 1.06) * cell - 2.75 - 0.5 * wobble((i, j, 0), 0.3, 3.0)
            if d <= 0:
                v.cells[i, j, 0] = "slabD" if d > -0.38 else "tarL" if d > -0.8 or wobble((i, j, 0), 0.22, 11.0) > 0.28 else "tar"
    v.emit(m, cell, (0, 0, -0.1), tile=cell * 2, floor=0, vary=0.3)
    for x, y, r, h in ((0.75, 0.55, 2.0, 1.9), (-1.1, -0.1, 1.5, 1.5), (-0.1, -1.3, 1.4, 1.2), (1.35, -0.9, 0.9, 0.9), (-0.45, 1.35, 0.9, 0.9)):
        w, t = r * 0.42, h * 0.24
        for size, z in (((w, w, t * 0.5), 0.3), ((w * 0.86, w * 0.86, t * 0.4), 0.3 + t * 0.4), ((w * 0.54, w * 0.54, t * 0.3), 0.3 + t * 0.72)):
            for turn in (0, 45) if z == 0.3 else (0,):
                box(m, (size[0] * 1.3, size[1] * 1.3, size[2]), (x, y, z), "tarL", 0.5, rz(turn), skip="b")
        if r > 1.45:
            box(m, (w * 0.3, w * 0.3, 0.1), (x + w * 0.22, y + w * 0.18, 0.3 + t * 0.96), "purpG" if r > 1.8 else "white", 0.3)
    for x, y, lean, turn in ((-2.6, 1.2, 14, 25), (2.55, 1.35, -12, -28), (1.6, -2.3, -8, 20), (-1.9, -2.0, 10, -15)):
        r = rz(turn) @ ry(lean)
        big = y > 0
        height = 2.3 if big else 1.6
        top = V((x, y, 0)) + r @ V((0, 0, height))
        box(m, (0.28, 0.28, height), V((x, y, 0)) + r @ V((0, 0, height / 2)), "woodD", 0.6, r)
        spike(m, top, r @ V((0, 0, 1)), 0.36, 0.3, "woodL", 2, 0.3)
        if big:  # warning board with a skull
            c = top - r @ V((0, 0, 0.55))
            box(m, (1.15, 0.16, 0.85), c + r @ V((0, 0.18, 0)), "yellow", 0.6, r)
            for dx, dz, w, h, mat in ((0, 0.08, 0.48, 0.36, "white"), (0, -0.17, 0.3, 0.2, "white"),
                                      (0.12, 0.08, 0.13, 0.13, "dark"), (-0.12, 0.08, 0.13, 0.13, "dark")):
                box(m, (w, 0.08, h), c + r @ V((dx, 0.29 + (0.03 if mat == "dark" else 0), dz)), mat, 0.5, r)
        elif x < 0:
            box(m, (0.4, 0.4, 0.3), top - r @ V((0, 0, 0.25)), "red", 0.4, r)
    box(m, (1.1, 0.2, 0.2), (-0.1, 0.45, 0.33), "bone", 0.4, rz(35) @ ry(-18))  # a bone sinking in


# ------------------------------------------------------------------ eggs
def egg_cells(cell, radius, height, mat, seed=0, taper=0.13):
    """Voxel egg standing on z = 0, narrower at the top. mat(x, y, z, u) in studs; u is 0 at the bottom, 1 at the top."""
    v = Vox(seed)
    n = int(radius / cell) + 2
    for k in range(int(height / cell + 0.5)):
        z = (k + 0.5) * cell
        u = z / height
        s = 2 * u - 1
        r = radius * math.sqrt(max(0, 1 - s * s * 0.97)) * (1 - taper * s) * 1.02
        for i in range(-n, n + 1):
            for j in range(-n, n + 1):
                if math.hypot(i, j) * cell <= r:
                    v.cells[i, j, k] = mat(i * cell, j * cell, z, u) if callable(mat) else mat
    return v


def egg_emit(m, v, cell, vary=0.2):
    v.emit(m, cell, (0, 0, cell / 2), tile=cell, floor=0, vary=vary)


def radius_at(radius, height, z):
    s = 2 * z / height - 1
    return radius * math.sqrt(max(0, 1 - s * s * 0.97)) * (1 - 0.13 * s)


def on_egg(radius, height, az, z, out=0.0):
    """Point on the egg's surface; az in degrees from the front (+Y)."""
    r = radius_at(radius, height, z) + out
    a = math.radians(az)
    return V((math.sin(a) * r, math.cos(a) * r, z))


def patch(m, radius, height, az, z, size, mat, out=0.05, tile=None, roll=0.0):
    """A block stuck on the shell, turned to face outwards. size: width, depth, height."""
    box(m, size, on_egg(radius, height, az, z, out), mat, tile or max(size), rz(-az) @ ry(roll))


def az_of(x, y):
    return math.degrees(math.atan2(x, y))


C = 0.4


def egg1(m):  # stone: cracked, chipped, with pebbles round it
    R, H = 1.52, 3.9
    v = egg_cells(C, R, H, lambda x, y, z, u: "e1" if wobble((x, y, z), 1.1, 1.0) > -0.12 else "e1b", 1)
    egg_emit(m, v, C)
    for path in (((-6, 3.7), (10, 3.25), (-8, 2.8), (9, 2.3), (-2, 1.85), (12, 1.45)), ((9, 2.3), (34, 2.2), (44, 1.8))):
        for (a0, z0), (a1, z1) in zip(path, path[1:]):
            p, q = on_egg(R, H, a0, z0, 0.14), on_egg(R, H, a1, z1, 0.14)
            box(m, (0.17, 0.17, (q - p).length + 0.14), (p + q) / 2, "e1d", 0.3, (q - p).to_track_quat("Z", "Y").to_matrix())
    for az, z, s in ((-55, 2.3, 0.6), (70, 1.2, 0.5), (-130, 1.4, 0.55), (150, 2.6, 0.5)):
        patch(m, R, H, az, z, (s, 0.3, s * 0.8), "e1b", 0.04)
    for az, s in ((-60, 0.75), (40, 0.55), (75, 0.4), (-20, 0.35), (170, 0.6), (-135, 0.45)):
        a = math.radians(az)
        box(m, (s, s, s * 0.7), (math.sin(a) * 1.35, math.cos(a) * 1.35, s * 0.35), "e1", s, rz(az * 1.7))


def egg2(m):  # moss: a mossy cap dripping down, flower and mushroom
    R, H = 1.52, 3.85

    def mat(x, y, z, u):
        if z > H * 0.68 + 0.55 * wobble((x, y, 0), 1.6, 2.0):
            return "moss"
        if wobble((x, y, z), 0.9, 7.0) > 0.34 or u < 0.14:
            return "leafB"
        return "e2"
    egg_emit(m, egg_cells(C, R, H, mat, 2), C)
    for az, z, ln in ((-40, 2.5, 0.8), (15, 2.4, 0.55), (60, 2.5, 1.0), (-110, 2.4, 0.7), (140, 2.4, 0.9)):
        patch(m, R, H, az, z - ln / 2 + 0.25, (0.4, 0.24, ln), "moss", 0.08, 0.4)
    for dx, dz, w in ((0, 0, 0.3), (0.3, 0, 0.3), (-0.3, 0, 0.3), (0, 0.3, 0.3), (0, -0.3, 0.3)):  # flower
        c = on_egg(R, H, -28, 3.15, 0.3)
        box(m, (w, 0.14, w), c + rz(28) @ V((dx, 0, dz)), "pink" if dx or dz else "yellow", w, rz(28))
    box(m, (0.2, 0.2, 0.45), (0.15, 0.1, H + 0.1), "cream", 0.3)
    box(m, (0.65, 0.65, 0.22), (0.15, 0.1, H + 0.4), "red", 0.33)
    box(m, (0.4, 0.4, 0.16), (0.15, 0.1, H + 0.57), "red", 0.33)
    for x, y in ((0.0, 0.3), (0.3, -0.05)):
        box(m, (0.13, 0.13, 0.06), (x, y, H + 0.53), "white", 0.13)


def egg3(m):  # amber: glassy lumps, with a beetle caught inside
    R, H = 1.5, 3.85
    v = egg_cells(C, R, H, lambda x, y, z, u: "e3b" if wobble((x, y, z), 0.9, 4.0) > 0.22 else "e3", 3)
    egg_emit(m, v, C)
    for az, z, s in ((-52, 2.7, 0.75), (58, 1.6, 0.85), (125, 2.8, 0.7), (-100, 1.1, 0.8), (-160, 2.2, 0.75), (25, 3.35, 0.55)):
        patch(m, R, H, az, z, (s, 0.34, s), "e3b", 0.08, s, 15)
        patch(m, R, H, az, z, (s * 0.55, 0.3, s * 0.55), "e3", 0.24, s, 15)
    c = on_egg(R, H, 0, 1.95, 0.24)
    for dx, dz, w, h in ((0, 0, 0.55, 0.75), (0, 0.55, 0.36, 0.34), (-0.16, 0.84, 0.1, 0.26), (0.16, 0.84, 0.1, 0.26),
                         (-0.42, 0.24, 0.34, 0.12), (0.42, 0.24, 0.34, 0.12), (-0.46, -0.08, 0.4, 0.12), (0.46, -0.08, 0.4, 0.12),
                         (-0.42, -0.4, 0.34, 0.12), (0.42, -0.4, 0.34, 0.12)):
        box(m, (w, 0.14, h), c + V((dx, 0, dz)), "bug", 0.5)


def egg4(m):  # fern: fronds curling up the shell
    R, H = 1.45, 3.85
    egg_emit(m, egg_cells(C, R, H, lambda x, y, z, u: "moss" if wobble((x, y, z), 1.2, 3.0) > 0.25 else "e4", 4), C)
    for n, az in enumerate((-35, 45, 125, -125)):
        top = 3.0 if n % 2 == 0 else 2.5
        for s in range(6):
            z = 0.3 + (top - 0.3) * s / 5
            patch(m, R, H, az, z, (0.2, 0.24, 0.55), "e4b", 0.16, 0.4)
            w = 0.55 * (1 - s / 7)
            for side in (-1, 1):
                p = on_egg(R, H, az, z, 0.14) + rz(-az) @ V((side * (w / 2 + 0.06), 0, 0.12))
                box(m, (w, 0.16, 0.24), p, "e4b", 0.3, rz(-az + side * 14) @ ry(-side * 28))
        patch(m, R, H, az, top + 0.35, (0.34, 0.3, 0.34), "e4b", 0.26)
    for dx, dz, w in ((0, 0.15, 0.22), (0, 0.45, 0.2), (0.16, 0.68, 0.2), (0.38, 0.62, 0.18), (0.36, 0.42, 0.16)):
        box(m, (w, w, 0.32), (dx, 0, H + dz), "e4b", 0.3)


def egg5(m):  # raptor: hunting stripes, a crest and two sickle claws
    R, H = 1.48, 4.0

    def mat(x, y, z, u):
        if 0.2 < u < 0.92 and (z * 1.25 + abs(x) * 0.75 - abs(y) * 0.2) % 1.35 < 0.45:
            return "e5b"
        return "e5"
    egg_emit(m, egg_cells(C, R, H, mat, 5), C, 0.12)
    for y, z, h in ((0.45, 3.9, 0.55), (0.05, 4.0, 0.8), (-0.35, 3.95, 0.65), (-0.75, 3.65, 0.5)):
        spike(m, (0, y, z - 0.2), (0, -0.55, 1), h + 0.2, 0.34, ("e5b", "yellow"), 3, 0.4)
    for s in (-1, 1):
        for az, z, sz in ((s * 62, 0.75, 1.0),):
            spike(m, on_egg(R, H, az, z, 0.05), (s * 0.5, 0.7, 0.5), 0.75, 0.42, "boneD", 2, 0.4)
            spike(m, on_egg(R, H, az, z, 0.05) + V((s * 0.25, 0.4, 0.3)), (s * 0.1, 0.8, -0.8), 0.75, 0.32, "bone", 3, 0.4)
    for s in (-1, 1):  # slit eyes
        patch(m, R, H, s * 24, 2.75, (0.5, 0.2, 0.34), "yellow", 0.12)
        patch(m, R, H, s * 24, 2.75, (0.13, 0.2, 0.36), "dark", 0.18)
        patch(m, R, H, s * 24, 3.03, (0.66, 0.3, 0.18), "e5b", 0.14, 0.3, s * 18)


def egg6(m):  # trike: bony frill behind, three horns in front
    R, H = 1.45, 3.7
    egg_emit(m, egg_cells(C, R, H, lambda x, y, z, u: "cream" if u < 0.2 else "e6", 6), C, 0.15)
    for n in range(-5, 6):  # frill: a fan of slats with a horn tip each
        a = math.radians(n * 19)
        r = ry(n * 19)
        base = V((0, -0.55, 2.45))
        box(m, (0.64, 0.32, 1.75), base + r @ V((0, -0.03 * (n % 2), 0.92)), "bone", 0.6, r)
        spike(m, base + r @ V((0, 0, 1.75)), r @ V((0, 0, 1)), 0.4, 0.36, "e5b", 2, 0.4)
        box(m, (0.3, 0.38, 0.4), base + r @ V((0, 0, 1.35)), "e6", 0.4, r)
    for s in (-1, 1):
        spike(m, on_egg(R, H, s * 34, 2.85, -0.1), (s * 0.25, 0.75, 0.75), 1.35, 0.44, ("boneD", "bone", "white"), 4, 0.4)
        patch(m, R, H, s * 30, 2.3, (0.42, 0.2, 0.46), "white", 0.1)
        patch(m, R, H, s * 30, 2.28, (0.2, 0.2, 0.28), "dark", 0.17)
    spike(m, on_egg(R, H, 0, 1.75, -0.1), (0, 1, 0.5), 0.8, 0.5, ("bone", "white"), 3, 0.4)
    patch(m, R, H, 0, 1.05, (0.8, 0.3, 0.45), "yellow", 0.12)


def egg7(m):  # stego: two rows of plates over the top, spikes at the tail
    R, H = 1.55, 3.6
    egg_emit(m, egg_cells(C, R, H, lambda x, y, z, u: "cream" if u < 0.18 and y > 0.2 else "e7", 7), C, 0.15)
    c = V((0, 0, H * 0.52))
    for n, deg in enumerate((50, 8, -34, -76)):  # measured from the top towards the front
        a = math.radians(deg)
        d = V((0, math.sin(a), math.cos(a)))
        reach = abs(d.y) * R * 0.9 + abs(d.z) * H * 0.46
        big = 1.15 if n in (1, 2) else 0.9
        p = c + d * (reach + 0.28 * big)
        box(m, (0.3, 0.92 * big, 0.92 * big), p, "yellow", 1.0, rx(-deg + 45))
        box(m, (0.38, 0.4 * big, 0.4 * big), p, "e5b", 0.5, rx(-deg + 45))
    for s in (-1, 1):
        spike(m, on_egg(R, H, 180 + s * 30, 0.8, -0.1), (s * 0.7, -0.6, 0.55), 0.7, 0.34, ("bone", "white"), 3, 0.4)
        for az, z in ((s * 62, 1.5), (s * 108, 2.3)):
            patch(m, R, H, az, z, (0.5, 0.22, 0.5), "yellow", 0.06, 0.5, 45)
        patch(m, R, H, s * 24, 1.9, (0.26, 0.2, 0.34), "dark", 0.13)
        patch(m, R, H, s * 40, 1.5, (0.4, 0.18, 0.2), "pink", 0.1)


def egg8(m):  # ptero: wings folded round the shell, beak crest
    R, H = 1.3, 4.1
    egg_emit(m, egg_cells(C, R, H, lambda x, y, z, u: "cream" if y > 0.6 and u < 0.55 else "e8", 8), C, 0.15)
    for s in (-1, 1):
        for n, az in enumerate((146, 116, 86, 56)):  # membrane slats between bony fingers
            zt, zb = 3.05 - n * 0.18, 0.55 + (n % 2) * 0.4
            patch(m, R, H, s * az, (zb + zt) / 2, (0.52, 0.18, zt - zb), "e8b", 0.18, 0.7)
            patch(m, R, H, s * (az + 15), (zt + 0.4) / 2 + 0.05, (0.16, 0.24, zt - 0.3), "e5b", 0.3, 0.8)
            patch(m, R, H, s * az, zt + 0.1, (0.74, 0.32, 0.26), "e5b", 0.26, 0.4)
            spike(m, on_egg(R, H, s * (az + 15), 0.55, 0.3), (0, 0, -1), 0.4, 0.22, "white", 2, 0.3)
        spike(m, on_egg(R, H, s * 62, 2.9, 0.3), (s * 0.9, 0.2, 0.75), 1.25, 0.34, ("e5b", "yellow", "white"), 4, 0.4)  # thumb claw
        patch(m, R, H, s * 22, 2.85, (0.3, 0.2, 0.38), "dark", 0.14)
    for y, z, w, ln in ((-0.15, 4.1, 0.5, 0.6), (-0.62, 4.2, 0.36, 0.55), (-1.05, 4.32, 0.22, 0.5)):
        box(m, (0.3, ln, w), (0, y, z), "e5b", 0.6, rx(-14))
    for w, d, z, out in ((0.62, 0.5, 2.3, 0.2), (0.42, 0.45, 2.22, 0.6), (0.22, 0.34, 2.12, 0.92)):  # beak
        box(m, (w, d, 0.36), (0, radius_at(R, H, z) + out, z), "yellow", 0.4)


def egg9(m):  # spino: a tall striped sail, glowing spots along its rim
    R, H = 1.42, 4.0
    egg_emit(m, egg_cells(C, R, H, lambda x, y, z, u: "cream" if y > 0.5 and u < 0.45 and abs(x) < 0.9 else
                          "e9" if (abs(z - 2.0) > 0.9 or (x * 1.3 + z) % 1.1 > 0.4) else "e5", 9), C, 0.15)
    for n, deg in enumerate(range(52, -115, -18)):
        a = math.radians(deg)
        d = V((0, math.sin(a), math.cos(a)))
        base = V((0, 0, 2.0)) + V((0, d.y * R * 0.88, d.z * 1.9))
        h = 0.55 + 0.75 * math.sin((n + 0.6) / 10.2 * math.pi)
        box(m, (0.26, 0.5, h), base + d * h / 2, "red" if n % 2 else "orange", 0.5, rx(-deg))
        box(m, (0.34, 0.24, 0.24), base + d * (h + 0.1), "redG", 0.3, rx(-deg))
    for s in (-1, 1):
        patch(m, R, H, s * 27, 2.55, (0.4, 0.2, 0.4), "yellow", 0.1)
        patch(m, R, H, s * 27, 2.55, (0.14, 0.2, 0.32), "dark", 0.17)
        for k, az in enumerate((66, 100, 135)):
            patch(m, R, H, s * az, 0.9 + k * 0.1, (0.3, 0.24, 0.3), "redG" if k == 1 else "red", 0.08, 0.3, 45)
        for az in (7, 22):
            spike(m, on_egg(R, H, s * az, 1.75, 0.05), (0, 0.35, -1), 0.45, 0.22, "white", 2, 0.3)
    patch(m, R, H, 0, 1.92, (1.2, 0.3, 0.3), "e9", 0.1)


def egg10(m):  # t-rex: a tall egg with a thin toothy grin, fierce eyes and a king's crest
    R, H, taper, cell = 1.5, 4.55, 0.2, 0.34

    def at(az, z, out=0.0):
        s = 2 * z / H - 1
        r = R * math.sqrt(max(0, 1 - s * s * 0.97)) * (1 - taper * s) + out
        a = math.radians(az)
        return V((math.sin(a) * r, math.cos(a) * r, z))

    def stick(az, z, size, mat, out=0.05, roll=0.0):
        box(m, size, at(az, z, out), mat, max(size), rz(-az) @ ry(roll))

    egg_emit(m, egg_cells(cell, R, H, lambda x, y, z, u: "boneD" if y > 0.5 and u < 0.33 and abs(x) < 0.9 else
                          "e10" if wobble((x, y, z), 0.9, 10.0) > -0.2 else "woodD", 10, taper), cell, 0.15)
    for az in range(-80, 81, 20):  # a thin mouth, curling up at the corners
        lift = (abs(az) / 80) ** 2 * 0.32
        stick(az, 1.86 + lift, (0.56, 0.2, 0.3), "bug", 0.07)
        stick(az, 2.05 + lift, (0.57, 0.3, 0.13), "red", 0.09)
        stick(az, 1.67 + lift, (0.55, 0.3, 0.13), "red", 0.09)
    for n, az in enumerate(range(-70, 71, 20)):
        lift = (abs(az) / 80) ** 2 * 0.32
        spike(m, at(az, 2.01 + lift, 0.21), (0, 0, -1), 0.36 if n in (2, 5) else 0.24, 0.2, "white", 2, 0.3)
        if az < 70:
            spike(m, at(az + 10, 1.71 + lift, 0.21), (0, 0, 1), 0.2, 0.17, "white", 2, 0.3)
    for s in (-1, 1):
        stick(s * 30, 2.93, (0.5, 0.2, 0.4), "bulb", 0.14)
        stick(s * 29, 2.91, (0.13, 0.2, 0.36), "dark", 0.22)
        stick(s * 30, 3.22, (0.72, 0.36, 0.2), "woodD", 0.18, s * 22)
        stick(s * 9, 2.42, (0.15, 0.2, 0.13), "dark", 0.14)
        spike(m, at(s * 76, 1.15), (s * 0.7, 0.8, 0.1), 0.45, 0.3, "e10", 2, 0.4)  # tiny arms
        spike(m, at(s * 76, 1.15) + V((s * 0.26, 0.31, 0)), (0.0, 0.5, -1), 0.32, 0.18, "white", 2, 0.3)
        for k in (-1, 0, 1):  # toes
            box(m, (0.22, 0.36, 0.2), (s * 0.62 + k * 0.26, 1.02 - abs(k) * 0.1, 0.1), "white", 0.3)
        box(m, (0.82, 0.62, 0.34), (s * 0.62, 0.66, 0.2), "woodD", 0.5)
    for y, z, h in ((0.45, 4.3, 0.55), (0.0, 4.5, 0.75), (-0.45, 4.32, 0.7), (-0.82, 3.95, 0.62), (-1.12, 3.4, 0.55), (-1.3, 2.75, 0.45)):
        spike(m, (0, y, z - 0.2), (0, -0.45 if y < 0.2 else 0.1, 1), h, 0.34, ("orange", "yellow"), 3, 0.4)


def egg11(m):  # frost rex: ice shell, frost spikes, snow and icicles
    R, H = 1.5, 4.2
    egg_emit(m, egg_cells(C, R, H, lambda x, y, z, u: "white" if z > H * 0.8 + 0.4 * wobble((x, y, 0), 1.5, 11.0) else
                          "e11" if wobble((x, y, z), 0.9, 11.0) > -0.1 else "ice", 11), C, 0.2)
    for d, ln, w in (((0, 0, 1), 1.0, 0.62), ((0.55, 0.1, 1), 0.85, 0.46), ((-0.55, -0.15, 1), 0.8, 0.46), ((0.1, -0.6, 1), 0.7, 0.4)):
        spike(m, (d[0] * 0.5, d[1] * 0.5, H - 0.45), d, ln, w, ("ice", "e11", "iceG"), 3, 0.5)
    for s in (-1, 1):
        for az, z, ln in ((s * 72, 2.2, 1.2), (s * 120, 1.3, 1.0), (s * 150, 2.9, 0.8)):
            a = math.radians(az)
            spike(m, on_egg(R, H, az, z, -0.25), (math.sin(a), math.cos(a), 0.7), ln * 0.85, 0.55, ("blue", "ice", "iceG"), 3, 0.5)
        patch(m, R, H, s * 25, 2.6, (0.42, 0.2, 0.36), "blue", 0.1)
        patch(m, R, H, s * 25, 2.6, (0.18, 0.2, 0.18), "iceG", 0.18)
        patch(m, R, H, s * 26, 2.9, (0.66, 0.28, 0.18), "white", 0.14, 0.3, s * 18)
    for az, ln in ((-48, 0.55), (-14, 0.35), (16, 0.6), (50, 0.4), (95, 0.5), (-95, 0.45)):
        spike(m, on_egg(R, H, az, 3.3, 0.1), (0, 0, -1), ln, 0.26, ("white", "ice"), 2, 0.3)
    for n, az in enumerate(range(0, 360, 45)):
        patch(m, R, H, az, 0.28, (0.8, 0.55, 0.5 if n % 2 else 0.34), "white", 0.1, 0.5)


def egg12(m):  # magma rex: rock shell split by lava, curved horns
    R, H = 1.55, 4.25

    def mat(x, y, z, u):
        a = wobble((x, y, z), 0.85, 12.0)
        return "lavaG" if abs(a) < 0.045 else "e12" if a > -0.2 else "mag"
    egg_emit(m, egg_cells(0.34, R, H, mat, 12), 0.34, 0.2)
    for s in (-1, 1):
        spike(m, on_egg(R, H, s * 80, 3.3, -0.2), (s, 0.15, 0.55), 0.8, 0.55, "mag", 2, 0.4)
        spike(m, on_egg(R, H, s * 80, 3.3, -0.2) + V((s * 0.6, 0.1, 0.3)), (s * 0.15, 0.1, 1), 0.95, 0.4, ("e12", "orange", "lavaG"), 3, 0.4)
        patch(m, R, H, s * 26, 2.75, (0.5, 0.24, 0.26), "goldG", 0.1, 0.4, -s * 20)
        patch(m, R, H, s * 28, 3.02, (0.75, 0.36, 0.2), "mag", 0.16, 0.4, s * 20)
    for n, az in enumerate((-60, -20, 15, 55, 100, 150, -150, -105)):
        a = math.radians(az)
        box(m, (0.6, 0.6, 0.5 if n % 2 else 0.34), (math.sin(a) * 1.35, math.cos(a) * 1.35, 0.2), "mag", 0.4, rz(-az + 20))
    for az, z, ln in ((-5, 1.4, 0.8), (38, 1.7, 0.6), (-52, 2.0, 0.7)):
        patch(m, R, H, az, z - ln / 2, (0.24, 0.2, ln), "lavaG", 0.1, 0.3)
        patch(m, R, H, az, z - ln, (0.34, 0.3, 0.26), "lavaG", 0.14, 0.3)


def egg13(m):  # crystal: a geode egg bristling with crystals
    R, H = 1.38, 4.0
    egg_emit(m, egg_cells(C, R, H, lambda x, y, z, u: "cosP" if wobble((x, y, z), 1.0, 13.0) > 0.18 else "e13", 13), C, 0.3)
    for az, z, up, ln, w, glow in ((0, 3.6, 3.0, 1.15, 0.6, True), (45, 2.6, 0.7, 1.0, 0.52, False), (-50, 3.0, 0.9, 1.05, 0.52, True),
                                   (-88, 1.5, 0.45, 1.15, 0.6, False), (92, 1.6, 0.5, 1.1, 0.55, True), (38, 0.8, 0.5, 0.85, 0.45, True),
                                   (-30, 0.7, 0.45, 0.75, 0.42, False), (140, 2.6, 0.8, 1.0, 0.55, False), (-135, 2.4, 0.8, 1.0, 0.55, True),
                                   (180, 1.2, 0.5, 0.9, 0.5, True), (15, 2.0, 0.2, 0.6, 0.36, True)):
        a = math.radians(az)
        d = V((math.sin(a) * (0.15 if up > 2 else 1), math.cos(a) * (0.15 if up > 2 else 1), up))
        spike(m, on_egg(R, H, az, z, -0.2), d, ln * (1.0 if up > 2 else 0.95), w * 1.25, ("cyan", "cyanG" if glow else "cyan", "cyanG" if glow else "white"), 3, 0.6)


def egg14(m):  # obsidian: polished black-violet glass ringed with blades
    R, H = 1.45, 4.1

    def mat(x, y, z, u):
        return "e14b" if (x * 0.9 + y * 0.6 + z * 1.1) % 1.7 < 0.42 else "e14"
    egg_emit(m, egg_cells(C, R, H, mat, 14), C, 0.25)
    for n, az in enumerate(range(22, 382, 45)):  # crown of blades from the ground
        a = math.radians(az)
        tall = 2.2 if n % 2 == 0 else 1.35
        d = V((math.sin(a) * 0.32, math.cos(a) * 0.32, 1))
        base = V((math.sin(a) * 1.22, math.cos(a) * 1.22, 0.1))
        spike(m, base, d, tall, 0.55, ("e14", "e14b", "e14b", "purpG"), 4, 0.5)
    for d, ln in (((0, 0, 1), 1.0), ((0.6, 0, 1), 0.7), ((-0.6, 0, 1), 0.7)):
        spike(m, (d[0] * 0.6, 0, H - 0.4), d, ln, 0.42, ("e14b", "e14b", "purpG"), 3, 0.4)
    for p, q in (((-30, 3.1), (0, 2.55)), ((0, 2.55), (30, 3.1)), ((0, 2.55), (0, 1.85))):
        a, b = on_egg(R, H, *p, 0.16), on_egg(R, H, *q, 0.16)
        box(m, (0.2, 0.18, (b - a).length + 0.14), (a + b) / 2, "purpG", 0.3, (b - a).to_track_quat("Z", "Y").to_matrix())


def ring(m, centre, radius, tilt, mat, size, count, gaps=()):
    for n in range(count):
        if n in gaps:
            continue
        a = TAU * n / count
        p = V(centre) + tilt @ V((math.cos(a) * radius, math.sin(a) * radius, 0))
        box(m, size, p, mat, max(size), tilt @ rz(math.degrees(a)))


def egg15(m):  # void titan: a tilted ring, one great eye, horns
    R, H = 1.45, 4.2
    egg_emit(m, egg_cells(C, R, H, lambda x, y, z, u: "purpG" if abs(wobble((x, y, z), 0.8, 15.0)) < 0.022 else
                          "e15" if wobble((x, y, z), 0.9, 3.0) > -0.15 else "vd", 15), C, 0.2)
    for w, h, mat, out in ((1.1, 0.8, "vdL", 0.1), (0.66, 0.66, "purpG", 0.22), (0.18, 0.56, "dark", 0.3)):
        patch(m, R, H, 0, 2.55, (w, 0.2, h), mat, out, 0.6)
    patch(m, R, H, 0, 3.08, (1.25, 0.36, 0.26), "vd", 0.16, 0.4)
    tilt = rx(16) @ ry(14)
    ring(m, (0, 0, 1.7), 2.1, tilt, "cosP", (0.3, 0.62, 0.2), 22)
    for n in (2, 8, 13, 19):
        a = TAU * n / 22
        box(m, (0.48, 0.48, 0.48), V((0, 0, 1.7)) + tilt @ V((math.cos(a) * 2.1, math.sin(a) * 2.1, 0)), "purpG", 0.5, rz(45) @ rx(35))
    for s in (-1, 1):
        spike(m, (s * 0.7, 0, H - 0.7), (s * 0.75, 0, 0.75), 0.75, 0.48, "vd", 2, 0.4)
        spike(m, (s * 1.18, 0, H - 0.25), (s * 0.05, 0, 1), 0.9, 0.34, ("cosP", "vdL", "purpG"), 3, 0.4)


def egg16(m):  # astral: night-sky shell, stars in orbit, a crescent moon
    R, H = 1.45, 4.1
    egg_emit(m, egg_cells(C, R, H, lambda x, y, z, u: "cosD" if wobble((x, y, z), 0.8, 16.0) > 0.15 else "e16", 16), C, 0.2)
    for az, z, s in ((-35, 2.9, 0.62), (30, 1.5, 0.75), (75, 2.8, 0.45), (-70, 1.3, 0.45), (8, 3.45, 0.34), (-12, 0.9, 0.34), (130, 2.0, 0.6),
                     (-130, 2.6, 0.6), (180, 1.5, 0.5)):
        c = on_egg(R, H, az, z, 0.2)
        r = rz(-az)
        t = s * 0.28
        for size in ((s, 0.14, t), (t, 0.14, s), (s * 0.5, 0.2, s * 0.5)):
            box(m, size, c, "cream", s, r)
    tilt = rx(-14) @ ry(-12)
    ring(m, (0, 0, 2.0), 1.75, tilt, "iceG", (0.13, 0.24, 0.1), 30, gaps=tuple(range(1, 30, 2)))
    for a, s in ((40, 0.68), (140, 0.55), (225, 0.6), (320, 0.5)):
        p = V((0, 0, 2.0)) + tilt @ V((math.cos(math.radians(a)) * 1.75, math.sin(math.radians(a)) * 1.75, 0))
        star(m, p, s, "goldG", 0)
    for a in range(-140, 141, 28):  # crescent, open towards one side
        t = math.radians(a + 180)
        w = 0.44 - abs(a) / 140 * 0.3
        box(m, (w, 0.3, 0.34), (math.cos(t) * 0.62 - 0.05, 0, H + 0.45 + math.sin(t) * 0.62), "goldG", 0.5, ry(-a))


def wing(m, at, s, mat, tipmat, scale=1.0):
    """Stepped feather wing spreading towards side s (+1 is +X)."""
    at = V(at)
    for n, (ln, ang) in enumerate(((1.55, 58), (1.4, 36), (1.15, 15), (0.85, -7))):
        r = ry(s * (90 - ang))
        box(m, (0.34 * scale, 0.18, ln * scale), at + r @ V((0, -0.03 * n, ln * scale / 2)), mat, 0.5, r)
        box(m, (0.24 * scale, 0.2, 0.34 * scale), at + r @ V((0, -0.03 * n, (ln + 0.12) * scale)), tipmat, 0.4, r)


def egg17(m):  # celestial: white and gold, wings and a halo
    R, H = 1.42, 3.75

    def mat(x, y, z, u):
        return "gold" if 0.9 < z < 1.3 or (z < 0.4) else "e17"
    egg_emit(m, egg_cells(C, R, H, mat, 17), C, 0.1)
    for w, mat_, out in ((0.66, "gold", 0.14), (0.34, "goldG", 0.26)):
        patch(m, R, H, 0, 2.25, (w, 0.2, w), mat_, out, 0.5, 45)
    for dz in (0.6, -0.6):
        patch(m, R, H, 0, 2.25 + dz, (0.18, 0.2, 0.34), "gold", 0.16)
    for s in (-1, 1):
        patch(m, R, H, s * 27, 2.25, (0.34, 0.2, 0.18), "gold", 0.14)
        wing(m, (s * 1.15, -0.25, 2.0), s, "white", "goldG", 1.05)
        for az in (60, 120):
            patch(m, R, H, s * az, 2.7, (0.34, 0.2, 0.34), "gold", 0.06, 0.34, 45)
    ring(m, (0, 0, H + 0.75), 1.0, rx(-8), "goldG", (0.3, 0.42, 0.2), 16)
    for x, z, s in ((-1.7, 4.0, 0.36), (1.75, 3.7, 0.3), (1.2, 0.5, 0.26)):
        star(m, (x, 0.5, z), s, "goldG")


# eggs whose decorations reach further than today's are shrunk to match
EGG_FIT = {6: 0.9, 7: 0.9, 11: 0.9, 13: 0.9}
EGGS = [egg1, egg2, egg3, egg4, egg5, egg6, egg7, egg8, egg9, egg10, egg11, egg12, egg13, egg14, egg15, egg16, egg17]


# ------------------------------------------------------------------ loot
# pixel art, seen from the front
SKULL = [  # side view, snout to the right
    "..sssss.......",
    ".sssssss......",
    "sssooossssss..",
    "sssoeossssssss",
    "sssooosssoosss",
    "ssssssssssssss",
    "soossswswswsws",
    "soos..........",
    ".sss..........",
    ".sssw.w.w.w...",
    "..sssssssssss.",
    "....ssssssss..",
]
BUG = [
    "a.......a",
    ".a.bbb.a.",
    "..abebaa.",
    "wwwbbbwww",
    ".wwbcbww.",
    "aaabbbaaa",
    "...bcb...",
    "..abbba..",
    ".a..b..a.",
]


def fossil_core(m, p):
    """A dark stepped rock slab with a dino skull standing proud of its face."""
    slab, rim, sk = p["slab"], p["rim"], p["skull"]
    box(m, (2.3, 0.62, 1.75), (0, -0.16, 1.02), slab, 1.2)
    box(m, (1.6, 0.52, 0.28), (0.1, -0.18, 2.03), slab, 0.6)
    box(m, (1.7, 0.78, 0.28), (-0.1, -0.14, 0.14), rim, 0.6)
    for x, z, w, h in ((1.22, 0.75, 0.26, 0.8), (-1.22, 1.3, 0.26, 0.8), (0.98, 1.82, 0.4, 0.3), (-0.98, 0.42, 0.36, 0.4),
                       (-0.62, 2.04, 0.34, 0.26)):
        box(m, (w, 0.56, h), (x, -0.18, z), rim, 0.45)
    pixels(m, SKULL, {"s": sk, "o": p["hole"], "w": p["tooth"], "e": p["eye"]}, 0.142, 0.24, (0, 0.15, 0.22), 0.3, {"o": -0.17, "e": -0.1, "w": -0.06})
    box(m, (1.2, 0.14, 0.22), (0.05, -0.52, 1.1), sk, 1.3, ry(-32))  # a rib on the back


def amber_core(m, p):
    """A tall cut amber gem with a beetle caught in its clear middle."""
    a, b, d = p["amb"], p["lit"], p["deep"]
    box(m, (1.9, 0.82, 1.2), (0, -0.08, 1.12), a, 1.0)
    for w, depth, h, z, mat in ((1.5, 0.74, 0.3, 1.87, a), (1.0, 0.62, 0.26, 2.14, b), (0.5, 0.46, 0.18, 2.35, b),
                                (1.5, 0.74, 0.3, 0.38, d), (1.0, 0.62, 0.24, 0.12, d)):
        box(m, (w, depth, h), (0, -0.08, z), mat, 0.7)
    for s in (-1, 1):
        box(m, (0.2, 0.62, 0.8), (s * 1.04, -0.08, 1.12), d, 0.45)
    box(m, (1.36, 0.14, 1.36), (0, 0.36, 1.12), b, 1.4)  # the clear window
    for x, z, w in ((0.52, 1.96, 0.22), (-0.8, 1.6, 0.16)):  # glints
        box(m, (w, 0.14, w), (x, 0.4, z), "white", w)
    pixels(m, BUG, {"a": p["bug"], "b": p["bug"], "c": d, "w": a, "e": p["eye"]}, 0.125, 0.08, (0, 0.43, 0.56), 0.3, {"b": 0.04, "e": 0.05, "c": 0.05})
    for x, z, w, h, r in ((0.3, 1.45, 0.3, 0.7, 25), (0.05, 0.95, 0.3, 0.6, -5), (-0.3, 0.6, 0.24, 0.45, -48)):  # a claw on the back
        box(m, (w, 0.12, h), (x, -0.55, z), p["bug"], 0.8, ry(r))


def cut_diamond(m, pos, s, mats=("cyanG", "dia", "diaD")):
    """Girdle, stepped crown and pointed base."""
    x, y, z = pos
    r = rz(45)
    box(m, (s, s, s * 0.22), pos, mats[1], s, r)
    box(m, (s * 0.66, s * 0.66, s * 0.22), (x, y, z + s * 0.22), mats[0], s, r)
    box(m, (s * 0.66, s * 0.66, s * 0.22), (x, y, z - s * 0.22), mats[2], s, r)
    box(m, (s * 0.34, s * 0.34, s * 0.22), (x, y, z - s * 0.43), mats[2], s, r)


def ingot(m, pos, turn=0.0, s=1.0):
    r = rz(turn)
    box(m, (0.72 * s, 0.4 * s, 0.14 * s), pos, "gold", 0.4, r)
    box(m, (0.56 * s, 0.28 * s, 0.14 * s), V(pos) + V((0, 0, 0.13 * s)), "gold", 0.4, r)


def m_gold(m):
    for pos, turn in (((0.85, 0.52, 0.1), 18), ((-0.85, 0.52, 0.1), -24), ((-0.72, 0.5, 0.42), 8), ((0.0, 0.72, 0.1), -5)):
        ingot(m, pos, turn, 1.3)
    box(m, (1.3, 0.5, 0.26), (0, -0.12, 2.5), "gold", 0.7)  # crown
    for x, h in ((-0.54, 0.62), (0, 0.8), (0.54, 0.62)):
        spike(m, (x, -0.12, 2.55), (x * 0.3, 0, 1), h, 0.34, "gold", 2, 0.4)
        box(m, (0.14, 0.14, 0.14), (x * 1.3, -0.12, 2.6 + h), "goldG", 0.2, ry(45))
    box(m, (0.22, 0.1, 0.22), (0, 0.16, 2.5), "red", 0.3, ry(45))
    for x, z, w in ((-1.45, 2.05, 0.6), (1.5, 1.7, 0.42)):
        star(m, (x, 0.3, z), w, "goldG")


def m_diamond(m):
    cut_diamond(m, (0, -0.1, 2.9), 1.0)
    for d, at, ln, w in (((0.8, 0, 1), (0.9, -0.2, 1.6), 0.95, 0.5), ((-0.8, 0, 1), (-0.9, -0.2, 1.6), 0.95, 0.5),
                         ((1, 0.1, 0.0), (1.05, -0.1, 0.7), 0.6, 0.44), ((-1, 0.1, 0.0), (-1.05, -0.1, 0.7), 0.6, 0.44)):
        spike(m, at, d, ln, w, ("diaD", "dia", "cyanG"), 3, 0.5)
    cut_diamond(m, (0.9, 0.6, 0.38), 0.62)
    cut_diamond(m, (-0.86, 0.6, 0.32), 0.52)


def flame(m, x, z, w, h):
    box(m, (w, 0.3, h * 0.45), (x, -0.2, z + h * 0.22), "red", 0.5)
    box(m, (w * 0.7, 0.34, h * 0.36), (x + w * 0.1, -0.2, z + h * 0.58), "orange", 0.5)
    box(m, (w * 0.38, 0.38, h * 0.3), (x - w * 0.06, -0.2, z + h * 0.86), "lavaG", 0.4)


def m_magma(m):
    for x, w, h in ((-0.85, 0.5, 0.8), (-0.15, 0.62, 1.15), (0.65, 0.54, 0.9)):
        flame(m, x, 2.0, w, h)
    for x, z, ln in ((-0.95, 1.95, 0.8), (0.3, 2.18, 0.32), (1.05, 1.95, 1.05)):
        box(m, (0.24, 0.16, ln), (x, 0.24, z - ln / 2), "lavaG", 0.4)
        box(m, (0.34, 0.24, 0.24), (x, 0.26, z - ln), "lavaG", 0.4)
    box(m, (2.7, 1.5, 0.14), (0, 0.05, 0.07), "lavaG", 1.6)
    for x, y, w, d, h in ((1.2, 0.45, 0.55, 0.55, 0.5), (-1.22, 0.4, 0.5, 0.6, 0.66), (0.45, 0.75, 0.45, 0.3, 0.26), (-0.4, 0.72, 0.36, 0.36, 0.2)):
        box(m, (w, d, h), (x, y, h / 2), "mag", 0.45, rz(x * 20))


def m_frozen(m):
    box(m, (1.9, 0.86, 0.24), (0.05, -0.14, 2.28), "white", 1.0)
    box(m, (1.0, 0.66, 0.24), (-0.2, -0.16, 2.5), "white", 0.6)
    for x, ln in ((-0.72, 0.5), (-0.35, 0.3), (0.5, 0.36), (0.85, 0.7)):
        spike(m, (x, 0.3, 2.22), (0, 0, -1), ln, 0.22, ("white", "ice"), 2, 0.4)
    for s in (-1, 1):
        spike(m, (s * 0.85, -0.3, 1.2), (s * 0.45, 0, 1), 1.9 if s > 0 else 1.6, 0.6, ("ice", "ice", "iceG"), 3, 0.7)
        spike(m, (s * 1.05, -0.1, 0.4), (s * 0.9, 0.2, 0.55), 0.85, 0.5, ("ice", "iceG"), 2, 0.5)
    for x, y, w, h in ((0, 0.48, 1.4, 0.24), (-0.95, 0.5, 0.65, 0.4), (0.98, 0.45, 0.65, 0.34)):
        box(m, (w, 0.52, h), (x, y, h / 2), "white", 0.6)


def m_void(m):
    c = V((0, -0.55, 1.3))
    for n in range(14):  # a torn portal behind
        a = TAU * n / 14
        d = V((math.cos(a), 0, math.sin(a)))
        long = 0.62 if n % 2 == 0 else 0.4
        spike(m, c + d * 1.08, d, long, 0.44, ("vd", "purpG") if n % 2 == 0 else "vd", 2, 0.5)
    for x, z, w in ((-1.35, 0.35, 0.3), (1.4, 0.55, 0.26), (1.05, 2.55, 0.2)):
        box(m, (w, w, w), (x, 0.35, z), "purpG", 0.4, rz(45) @ rx(35))


def m_astral(m):
    for a in range(-125, 126, 25):  # a great crescent cradling the slab from behind
        t = math.radians(a + 55)
        w = 0.62 - abs(a) / 125 * 0.42
        box(m, (0.6, 0.34, w), (math.cos(t) * 1.55, -0.6, 1.3 + math.sin(t) * 1.55), "cream", 0.8, ry(90 - math.degrees(t) - 180))
    tilt = rx(-24) @ ry(-18)
    c = V((0, 0, 1.0))
    ring(m, c, 1.45, tilt, "iceG", (0.11, 0.34, 0.09), 22, gaps=tuple(range(1, 22, 2)))
    for a, w in ((20, 0.62), (130, 0.45), (210, 0.6), (315, 0.45)):
        star(m, c + tilt @ V((math.cos(math.radians(a)) * 1.45, math.sin(math.radians(a)) * 1.45, 0)), w, "goldG")
    star(m, (0.55, -0.2, 2.75), 0.7, "goldG")


def m_divine(m):
    ring(m, (0, -0.05, 2.9), 0.78, rx(16), "bulb", (0.24, 0.52, 0.18), 10)
    for s in (-1, 1):
        wing(m, (s * 0.92, -0.4, 1.25), s, "white", "bulb", 0.68)
    for x, y, w, d, h in ((0, 0.3, 1.7, 0.7, 0.22), (-0.85, 0.35, 0.8, 0.65, 0.4), (0.88, 0.3, 0.8, 0.65, 0.34)):
        box(m, (w, d, h), (x, y, h / 2), "white", 0.7)


def m_galaxy(m):
    tilt = rx(-24) @ ry(15)
    c = V((0, 0, 1.1))
    for arm, mats in ((0.0, ("pinkG", "gxB")), (math.pi, ("cyan", "cyanG"))):
        for n in range(9):
            t = n / 8
            a = arm + t * math.pi * 1.3
            r = 1.3 + 0.35 * t
            p = c + tilt @ V((math.cos(a) * r, math.sin(a) * r, 0))
            w = 0.46 - 0.3 * t
            box(m, (w, 0.66 - 0.28 * t, w * 0.7), p, mats[n % 2], 0.8, tilt @ rz(math.degrees(a)))
    for x, y, z, w, mat in ((-1.25, 0.1, 2.35, 0.55, "goldG"), (1.3, 0.3, 2.0, 0.42, "cyanG"), (0.55, 0.2, 2.8, 0.4, "pinkG")):
        star(m, (x, y, z), w, mat)
    p = V((-0.35, -0.1, 2.75))  # a ringed planet on top
    for size, mat in (((0.72, 0.48, 0.48), "gxB"), ((0.48, 0.72, 0.48), "pinkG"), ((0.48, 0.48, 0.72), "gxB")):
        box(m, size, p, mat, 0.8)
    ring(m, p, 0.64, rx(18) @ ry(-20), "cyanG", (0.1, 0.5, 0.06), 8)


def pal(slab, rim, skull, hole, tooth, eye, amb, lit, deep, bug):
    return dict(slab=slab, rim=rim, skull=skull, hole=hole, tooth=tooth, eye=eye, amb=amb, lit=lit, deep=deep, bug=bug)


MUTATIONS = {
    #          slab     rim      skull     hole     tooth     eye      amber    window    deep     beetle
    "": (pal("slabD", "woodD", "bone", "bug", "white", "bug", "ambA", "ambB", "ambD", "bug"), None),
    "Gold": (pal("woodD", "bug", "gold", "bug", "cream", "goldG", "goldR", "yellow", "woodD", "bug"), m_gold),
    "Diamond": (pal("e8b", "diaD", "white", "blue", "white", "cyanG", "diaD", "dia", "e8b", "blue"), m_diamond),
    "Magma": (pal("mag", "e12", "orange", "mag", "yellow", "goldG", "e12", "orange", "mag", "mag"), m_magma),
    "Frozen": (pal("e8b", "ice", "white", "blue", "white", "iceG", "e8b", "ice", "cosD", "cosD"), m_frozen),
    "Void": (pal("vd", "e15", "vdL", "dark", "white", "purpG", "cosD", "vdL", "vd", "dark"), m_void),
    "Astral": (pal("ast", "cosD", "cream", "cosD", "white", "iceG", "ast", "ice", "cosD", "cosD"), m_astral),
    "Divine": (pal("e17", "gold", "gold", "woodD", "white", "bulb", "gold", "cream", "goldR", "woodD"), m_divine),
    "Galaxy": (pal("gx", "cosD", "pink", "dark", "white", "cyanG", "gx", "gxB", "cosD", "cyan"), m_galaxy),
}


# ------------------------------------------------------------------ build, export, preview
def limit(name):
    return 2500 if name.startswith("Tool_") or name == "BoneClub" else 2000 if name.startswith("Egg_") else 1200


def build():
    g = Group("Items", EXTRA, USE)
    jobs = dict(TOOLS)
    for name, fn, s in (("BearTrap", bear_trap, 0.85), ("TarTrap", tar_trap, 0.85)):
        def trap_job(m, fn=fn, s=s):
            m.at = Matrix.Scale(s, 4)
            fn(m)
        jobs[name] = trap_job
    for n, fn in enumerate(EGGS):
        def egg_job(m, fn=fn, s=EGG_FIT.get(n + 1, 1.0)):
            m.at = Matrix.Scale(s, 4)
            fn(m)
        jobs[f"Egg_{n + 1}"] = egg_job
    for kind, core in (("Fossil", fossil_core), ("Amber", amber_core)):
        for mut, (colours, deco) in MUTATIONS.items():
            def job(m, core=core, colours=colours, deco=deco):
                m.at = Matrix.Scale(0.78 if deco else 0.86, 4)  # fits today's loot
                core(m, colours)
                if deco:
                    deco(m)
            jobs[f"Loot_{kind}" + (f"_{mut}" if mut else "")] = job
    over = []
    for name, fn in jobs.items():
        m = Mesh(g.kit, name)
        fn(m)
        g.export(name, m)
        a = g.assets[name]
        size = [round(h - l, 2) for l, h in zip(a["low"], a["high"])]
        print(f"ASSET {name} tris={a['tris']} size={size} low={a['low']} high={a['high']} glow={list(a['glow'])}")
        if a["tris"] > limit(name):
            over.append((name, a["tris"]))
    g.save()
    print("MATERIALS", len(g.kit.mats), "OVER", over)
    return g


def label(body, pos, size=0.55):
    text(body, size, pos, "FFFFFF", back=True, thick=0.02)


def stage(g, x0, x1, y0, y1, z=0.0):
    f = Mesh(g.kit, f"Floor{x0}{y0}")
    ground(f, x0, x1, y0, y1, lambda x, y: 99, z=z)
    ob = f.build()
    return ob


def put(g, name, pos, rot=0.0):
    r = g.roots[name]
    c = copy(r, pos, math.radians(rot))
    return c


def views(g, out, only):
    light_scene()
    bpy.data.objects["sun"].rotation_euler = (math.radians(40), math.radians(16), math.radians(208))
    for r in g.roots.values():  # the originals stay far below the floor
        r.location = (0, 0, -500)
    want = lambda n: not only or n in only

    def scene(make, path, pos, target, fov, w=1600, h=900):
        before = set(bpy.data.objects)
        make()
        shot(os.path.join(out, path + ".png"), pos, target, fov, w, h)
        print("rendered", path)
        for ob in set(bpy.data.objects) - before:
            bpy.data.objects.remove(ob)

    def tools():
        stage(g, -20, 20, -16, 8)
        dummy(g.kit, (11.6, 0, 0))
        for n, name in enumerate(TOOLS):
            x = 8 - n * 3.3
            low = g.assets[name]["low"][2]
            put(g, name, (x, 0, -low + 0.05), 58)
            label(name.replace("Tool_", ""), (x, 1.6, 0.15), 0.42)

    def hand():
        stage(g, -12, 12, -12, 8)
        for n, name in enumerate(("Tool_StonePick", "Tool_CosmicJackhammer", "Tool_WoodenShovel")):
            x = 5.5 - n * 5.5
            m = Mesh(g.kit, f"Holder{n}")
            m.box((2, 1, 2), (0, 0, 3), "shirt")
            m.box((1.2, 1.2, 1.2), (0, 0, 4.6), "skin")
            for s in (-1, 1):
                m.box((1, 1, 2), (s * 0.5, 0, 1), "pants")
            m.box((1, 1, 2), (1.5, 0, 3), "skin")
            m.box((1, 2, 1), (-1.5, 0.5, 3.5), "skin")  # right arm held out, as the game holds a tool
            ob = m.build()
            ob.location = (x, 0, 0)
            put(g, name, (x - 1.5, 1.1, 3.5))

    def eggs():
        stage(g, -28, 28, -28, 16)
        for n in range(17):
            row, col = (0, n) if n < 9 else (1, n - 9)
            x = (19.6 - col * 4.9) if row == 0 else (17.15 - col * 4.9)
            y = -5.0 if row == 0 else 4.0
            put(g, f"Egg_{n + 1}", (x, y, 0), 22)
            label(f"{n + 1}", (x, y + 3.0, 0.4), 0.9)

    def loot():
        stage(g, -28, 28, -28, 20)
        muts = list(MUTATIONS)
        for k, kind in enumerate(("Fossil", "Amber")):
            for n, mut in enumerate(muts):
                x, y = 16 - n * 4.0, -4.0 + k * 7.0
                put(g, f"Loot_{kind}" + (f"_{mut}" if mut else ""), (x, y, 0), 16)
                label(mut or kind, (x, y + 2.3, 0.4), 0.6)

    def traps():
        stage(g, -16, 16, -16, 12)
        put(g, "BearTrap", (4.2, 0, 0), 30)
        put(g, "TarTrap", (-4.2, 0, 0))
        dummy(g.kit, (9, -1.5, 0))

    def close(names, step, cols, rot):
        def make():
            stage(g, -16, 16, -16, 12)
            for n, name in enumerate(names):
                col, row = n % cols, n // cols
                x = ((cols - 1) / 2 - col) * step
                put(g, name, (x, row * step, 0 if not name.startswith(("Tool", "Bone")) else 1.1), rot)
        return make

    def pair(turn):
        def make():
            stage(g, -12, 12, -12, 8)
            for x, name in ((1.7, "Tool_WoodenShovel"), (-1.7, "Tool_BoneDrill")):
                put(g, name, (x, 0, -g.assets[name]["low"][2] + 0.05), turn)
        return make

    for view, turn in (("redo_front", 0), ("redo_side", 90), ("redo_quarter", 40)):
        if view in only:
            scene(pair(turn), view, (0, 10, 3.9), (0, 0, 2.55), 45, 1200, 900)
    def alone(name, turn, extra=()):
        def make():
            stage(g, -16, 16, -16, 12)
            put(g, name, (0, 0, 0), turn)
            for other, x in extra:
                put(g, other, (x, 0, 0), turn)
        return make

    for view, name, turn in (("bear", "BearTrap", 30), ("tar", "TarTrap", 0)):
        if view in only:
            scene(alone(name, turn), view, (0, 9.5, 7.5), (0, 0, 0.5), 46, 1200, 900)
        if view + "_eye" in only:  # as a walking player sees it
            scene(alone(name, turn), view + "_eye", (0, 17, 5.5), (0, 0, 0.6), 34, 1200, 700)
    if "egg10" in only:
        scene(alone("Egg_10", 20, (("Egg_9", 5.0), ("Egg_11", -5.0))), "egg10", (0, 15, 6.5), (0, 0, 2.3), 52, 1600, 800)
    if "egg10_sides" in only:
        def make():
            stage(g, -16, 16, -16, 12)
            for x, turn in ((4.6, 0), (0.0, 45), (-4.6, 100)):
                put(g, "Egg_10", (x, 0, 0), turn)
        scene(make, "egg10_sides", (0, 15, 5.0), (0, 0, 2.3), 52, 1600, 800)
    if want("tools"):
        scene(tools, "tools", (0.2, 27, 7), (0.2, 0, 2.3), 56, 1900, 700)
    if want("hand"):
        scene(hand, "hand", (-7, 15, 7.5), (-1, 0, 3.2), 52)
    if want("eggs"):
        scene(eggs, "eggs", (0, 30, 27), (0, -0.6, 0.6), 60, 1900, 950)
    if want("loot"):
        scene(loot, "loot", (0, 27, 15), (0, -0.3, 0.9), 71, 1900, 800)
    if want("traps"):
        scene(traps, "traps", (1, 15, 9), (0.5, 0, 0.8), 52)
    for view, names in (("eggs_a", [f"Egg_{n}" for n in range(1, 9)]), ("eggs_b", [f"Egg_{n}" for n in range(9, 18)])):
        if view in only:
            scene(close(names, 5.6, 5 if view == "eggs_b" else 4, 32), view, (0, 24, 16), (0, 2.6, 1.6), 62, 1800, 900)
    for view, kind in (("loot_a", "Fossil"), ("loot_b", "Amber")):
        if view in only:
            names = [f"Loot_{kind}" + (f"_{mut}" if mut else "") for mut in MUTATIONS]
            scene(close(names, 4.4, 5, 14), view, (0, 19, 13), (0, 2.0, 0.9), 62, 1800, 900)


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    reset()
    g = build()
    if args:
        os.makedirs(args[0], exist_ok=True)
        views(g, args[0], args[1:])


main()
