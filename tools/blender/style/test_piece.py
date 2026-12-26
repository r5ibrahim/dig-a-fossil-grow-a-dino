"""Test piece for the map rebuild: the hub, one base (copied into its 8 places) and stage 1 with its meteors.

Run from the project root:
  blender --background --factory-startup --python tools/blender/style/test_piece.py -- <output folder> [view ...]
Nothing here is exported yet. It is the look the other builders copy once it is approved.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *  # noqa: E402,F403

EXTRA = {
    # stage 1, Amber Meadow
    "honeyA": ("grass", "F0CB3C"), "honeyB": ("grass", "DDB02F"), "honeyDrip": ("leaf", "F5D24A"),
    "honeyPathA": ("path", "FFE2A6"), "honeyPathB": ("path", "F6CF8A"), "honeyEdge": ("stud", "A8632A"),
    "ambA": ("rock", "D07F35"), "ambB": ("rock", "B0662A"), "autA": ("leaf", "FFB02B"), "autB": ("leaf", "F58E1E"), "autC": ("leaf", "FFD04A"),
    "amberC": ("crystal", "FFA51F", "glow"), "amberD": ("glow", "FF8412", "glow"),
    "rockA": ("rock", "6F6280"), "rockB": ("rock", "5E5270"), "rockRim": ("rock", "9D8DB0"), "rockPit": ("rock", "42375A"),
    # stage 2 shell, only so the lane does not end in empty space
    "tarA": ("rock", "7B6552"), "tarB": ("rock", "6B5646"), "tarWallA": ("rock", "5B4A55"), "tarWallB": ("rock", "49394A"), "tarTop": ("leaf", "7F8F3D"),
    # dinos
    "rexA": ("leaf", "FF7A2F"), "rexB": ("leaf", "E55A1C"), "rexBelly": ("leaf", "FFE0A0"), "rexSpike": ("stud", "7D2EDB"),
    "triA": ("leaf", "3FB8F2"), "triB": ("leaf", "2495DC"), "triBelly": ("leaf", "D8F6FF"), "triSpike": ("stud", "FFC928"),
    "eggA": ("leaf", "FFF1CF"), "eggB": ("leaf", "4FD06A"), "boulder": ("rock", "8D97AF"),
}
BASES = [(-92, -48, -90), (-92, -104, -90), (-92, -160, -90), (92, -48, 90), (92, -104, 90), (92, -160, 90), (-28, -212, 0), (28, -212, 0)]
HEART = (0, -96)  # hub centrepiece


# ------------------------------------------------------------------ dinos (style sample)
def rex(v, a, b, belly, spike, horns=False):
    """A chunky two-legged dino in cells, facing +Y."""
    skin = lambda i, j, k: b if (j + (k // 3)) % 5 == 0 and k > 8 else a
    v.ellipsoid((0, 0, 9), (4.4, 6.2, 4.4), skin)
    v.ellipsoid((0, 5, 12), (3, 3.2, 3.6), skin)
    for n in range(7):  # tail
        v.ellipsoid((0, -5 - n * 1.8, 9 + n * 0.45), (3.4 - n * 0.42, 2, 3.2 - n * 0.4), skin)
    for s in (-1, 1):
        v.ellipsoid((s * 4, -1, 6.4), (1.8, 3, 3.4), skin)
        v.box((s * 4 - 1, -1, 1), (s * 4 + 1, 1, 4), a)
        v.box((s * 4 - 1, -1, 0), (s * 4 + 1, 3, 0), b)
        for t in (-1, 1):
            v.cells[s * 4 + t, 4, 0] = "bone"
        v.box((s * 4 + (s < 0), 5, 8), (s * 4 + (s < 0), 7, 8), a)
        v.cells[s * 4 + (s < 0), 8, 8] = "bone"
    v.paint(lambda i, j, k: abs(i) <= 2 and j > -4 and k <= 8 and (i, j, k - 1) not in v.cells, belly)
    v.paint(lambda i, j, k: abs(i) <= 2 and (i, j + 1, k) not in v.cells and 5 < k < 13 and j > 2, belly)
    v.box((-3, 5, 14), (3, 11, 18), a)
    v.box((-3, 12, 14), (3, 15, 16), a)
    v.box((-2, 6, 11), (2, 14, 11), belly)
    v.box((-2, 6, 12), (2, 9, 13), "red")
    for j in range(10, 16, 2):
        for s in (-3, 3):
            v.cells[s, j, 13] = "bone"
    v.cells[-1, 15, 13] = v.cells[1, 15, 13] = "bone"
    for s in (-3, 3):
        v.box((s, 10, 16), (s, 11, 17), "white")
        v.cells[s, 11, 16] = v.cells[s, 11, 17] = "dark"
        v.box((s, 9, 19), (s, 11, 19), spike)
        v.cells[s // 3, 15, 16] = "dark"
        if horns:
            v.box((s, 11, 20), (s, 11, 22), "bone")
    for n, j in enumerate(range(8, -16, -3)):  # back spikes follow the top of the body
        top = max((k for (i, jj, k) in v.cells if i == 0 and jj == j), default=None)
        if top is not None:
            size = 1 if j < -8 else 2
            v.box((0, j, top + 1), (0, j + 1, top + size), spike)


def dino(kit, name, a, b, belly, spike, cell=0.5, horns=False):
    v = Vox(5)
    rex(v, a, b, belly, spike, horns)
    m = Mesh(kit, name)
    v.emit(m, cell, (0, 0, cell / 2), tile=cell * 2, floor=0, vary=0.12)
    return m.build()


def rock_ball(v, c, r, pits, pit_floor, seed, veins=None):
    """The basic meteor: a clean ball with raised pale crater rims, dark or glowing pits, and optional veins."""
    v.ellipsoid(c, r, lambda i, j, k: "rockA" if wobble((i, j, k), 0.2, seed) > -0.05 else "rockB", 0.07)
    if veins:
        v.paint(lambda i, j, k: abs(wobble((i, j, k), 0.13, seed + 3)) < 0.03, veins)
    for p, size in pits:
        near = lambda q, n, p=p: math.dist(q, p) <= n
        v.paint(lambda i, j, k: near((i, j, k), size + 1.25), "rockRim")
        for i, j, k in [q for q in v.cells if size < math.dist(q, p) <= size + 1.25]:  # lift the rim by one block
            out = max(range(3), key=lambda a: abs((i, j, k)[a] - c[a]) / r[a])
            q = [i, j, k]
            q[out] += 1 if q[out] >= c[out] else -1
            if tuple(q) not in v.cells and near(q, size + 1.5) and not near(q, size):
                v.cells[tuple(q)] = "rockRim"
        v.carve(p, (size, size, size), pit_floor)
    v.cut(lambda i, j, k: k < 0)


# ------------------------------------------------------------------ hub
def hub_field():
    x, y = HEART
    loop = curve([(x + 33 * math.cos(a) * (1.08 if n % 2 else 0.94), y + 44 * math.sin(a) * (0.95 if n % 2 else 1.06)) for n, a in
                  enumerate(TAU * n / 8 for n in range(8))], closed=True)
    lines = [(loop, 15), (curve([(0, 4), (3, -14), (-2, -34), (0, -54)]), 18)]
    for bx, by, rot in BASES:
        if rot:
            s = 1 if bx > 0 else -1
            lines.append((curve([(s * 30, HEART[1] + (by - HEART[1]) * 0.55), (s * 44, by + 5), (s * 58, by)]), 11))
        else:
            lines.append((curve([(bx * 0.6, -136), (bx * 1.05, -156), (bx, -178)]), 11))
    return path_field(lines)


def in_base(x, y):
    return any((abs(x - bx) < 36 and abs(y - by) < 27) if rot else (abs(x - bx) < 27 and abs(y - by) < 36) for bx, by, rot in BASES)


def stall(kit, name, stripe, label, goods):
    m = Mesh(kit, name)
    for x in (-6.4, 6.4):
        m.box((1.2, 1.2, 9.4), (x, -3.6, 4.7), "wood")
        m.box((1.2, 1.2, 8), (x, 3.6, 4), "wood")
    m.box((14, 0.8, 8), (0, -4, 4), "woodL")
    m.box((14, 3, 3.6), (0, 3.2, 1.8), "wood", 2)
    m.box((15, 4, 0.7), (0, 3.2, 3.9), "woodL", 2)
    for n in range(8):  # awning: striped steps coming down towards the front
        x, c = -7.875 + n * 2.25 + 0, stripe if n % 2 else "white"
        for s in range(6):
            m.box((2.25, 2.0, 0.7), (x, -4.6 + s * 2, 11.6 - s * 0.62), c, 2.25)
        m.box((2.25, 0.5, 1.3), (x, 6.5, 7.6), c, 2.25)
        m.box((1.2, 0.5, 0.6), (x, 6.5, 6.7), c, 2.25)
    m.box((10, 0.6, 2.8), (0, 5.4, 13.0), "woodD", 2)
    m.box((10.8, 0.4, 3.6), (0, 5.2, 13.0), "wood", 2)
    for x in (-4, 4):
        m.box((0.7, 0.7, 4), (x, 4.7, 11.5), "woodD")
    for n, item in enumerate(goods):  # on the counter
        x = -4.5 + n * 3
        if item == "egg":
            v = Vox(n)
            v.ellipsoid((0, 0, 1.6), (1.5, 1.5, 2), lambda i, j, k: "eggB" if (i * 3 + j * 5 + k * 2) % 5 == 0 else "eggA")
            v.emit(m, 0.6, (x, 3.4, 4.5), vary=0)
        elif item == "crate":
            m.box((2.2, 2.2, 2), (x, 3.3, 5.25), "woodD", 2.2)
        elif item == "gem":
            for q, h in ((-0.6, 1.4), (0, 2.2), (0.7, 1.1)):
                m.box((0.7, 0.7, h), (x + q, 3.3, 4.2 + h / 2), "amberC", 2)
        else:
            v = Vox(n + 4)
            v.ellipsoid((0, 0, 1.3), (1.9, 1.9, 1.7), lambda i, j, k: "metD" if (i + j * 2 + k) % 4 == 0 else "met", 0.3)
            v.emit(m, 0.6, (x, 3.4, 4.5))
    m.box((3, 3, 3), (9.2, 1.5, 1.5), "wood", 3)
    m.box((2.2, 2.2, 2.2), (9.4, 1.4, 4.1), "woodL", 2.2)
    return m.build(), label


def stone_frame(kit, name):
    """Tall mossy stone frame with a glowing floor pad."""
    m = Mesh(kit, name)
    m.box((16, 6, 1), (0, -5, 0.5), ("stoneA", "stoneB"), 2)
    for s in (-1, 1):
        m.box((4, 4, 3), (s * 6, -5, 2), "stoneB", 2)
        m.box((3, 3, 11), (s * 6, -5, 8.5), "stoneA", 3)
        m.box((4, 4, 2), (s * 6, -5, 14.5), "stoneB", 2)
        m.box((3.3, 3.3, 0.8), (s * 6, -5, 8), "moss", 1.6)
        m.box((1.6, 0.5, 2.6), (s * 6 - 0.6, -3.3, 6.4), "moss", 1.6)
    m.box((17, 4, 3), (0, -5, 17), ("stoneA", "stoneB"), 3)
    m.box((9, 3.4, 2), (0, -5, 19.5), "stoneB", 3)
    m.box((17.4, 4.4, 0.7), (0, -5, 18.7), "moss", 2)
    for x, d in ((-7, 2.6), (-3.5, 1.4), (1, 2), (5, 1.3), (7.6, 2.2)):
        m.box((1.8, 0.6, d), (x, -2.8, 18.6 - d / 2), "moss", 1.8)
    m.box((3, 0.6, 2), (0, -2.8, 17), "bone", 3)  # small carved skull
    for s in (-1, 1):
        m.box((0.8, 0.3, 0.8), (s * 0.7, -2.45, 17.2), "dark", 1)
    m.box((11, 11, 0.5), (0, 4, 0.25), "stoneB", 2.75)
    m.box((9, 9, 0.5), (0, 4, 0.45), "padGlow", 3)
    return m.build()


def gate(kit):
    """Timber gate between the hub and the lane. Local front (+Y) faces the lane."""
    m = Mesh(kit, "TimberGate")
    for s in (-1, 1):
        x = s * 31
        for dx in (-2, 2):
            for dy in (-2, 2):
                m.box((3, 3, 30), (x + dx, dy, 15), "wood", 4)
        for z in (5, 15, 25):
            m.box((8.4, 8.4, 1.6), (x, 0, z), "woodD", 4)
        m.box((10, 10, 2.4), (x, 0, 1.2), "stoneB", 3.3)
        m.box((10, 10, 1.6), (x, 0, 30.8), "woodD", 4)
        m.beam((x - s * 3, 0, 17), (x - s * 14, 0, 27), 2, "wood")
        m.box((3, 3, 4), (x, 0, 33.6), "bulb", 3)
        m.box((4, 4, 0.8), (x, 0, 36), "woodD", 4)
    for y in (-2.4, 2.4):
        m.box((74, 2.4, 3), (0, y, 28), "wood", 4)
    m.box((70, 1.6, 2.4), (0, 0, 23.6), "woodL", 4)
    for n in range(7):
        m.box((2, 6, 2), (-27 + n * 9, 0, 30.4), "woodD", 2)
    for x in (-9, 9):  # chains and hanging sign
        for z in range(4):
            m.box((0.5, 0.9, 0.9) if z % 2 else (0.9, 0.5, 0.9), (x, 0, 21.8 - z), "metal", 1)
    m.box((26, 1.4, 7), (0, 0, 14.8), "woodL", 3.5)
    for z in (11.4, 18.2):
        m.box((27.4, 2, 1), (0, 0, z), "woodD", 4)
    for x in (-13.2, 13.2):
        m.box((1.2, 2, 7.8), (x, 0, 14.8), "woodD", 4)
    v = Vox(2)  # horned dino skull on top, looking into the hub
    v.ellipsoid((0, 3, 5), (5, 4.4, 4.6), "bone")
    v.box((-2, -5, 1), (2, 0, 4), "bone")
    v.box((-2, -4, -2), (2, 1, -1), "boneD")
    v.box((-1, -4, 0), (1, 0, 0), "dark")
    for x in (-2, 0, 2):
        v.cells[x, -5, 0] = v.cells[x, -4, 0] = "bone"
    for s in (-1, 1):
        v.carve((s * 3, -0.6, 5.4), (1.5, 1.6, 1.7), "dark")
        v.cells[s, -5, 4] = "dark"
        for n, (x, z) in enumerate(((5, 8), (6, 9), (7, 10), (7, 11), (7, 12), (6, 13))):
            v.box((s * x, 2, z), (s * x, 3 - n // 4, z), "bone" if n < 4 else "boneD")
    v.paint(lambda i, j, k: k == 9 or (abs(i) > 3 and k > 6), "boneD")
    v.emit(m, 1.0, (0, -1, 33.4), vary=0.1)
    for s in (-1, 1):
        lights(m, (s * 27, -4, 26), (0, -4, 25), 3.4, 12)
        lights(m, (s * 27, 4, 26), (0, 4, 25), 3.4, 12)
    return m.build()


def centrepiece(kit):
    """A giant dino roaring on top of a crashed amber meteor."""
    m = Mesh(kit, "Centrepiece")
    for n, r in enumerate((19, 16, 13)):
        v = Vox(n)
        v.fill((-r, -r, 0), (r, r, 0), lambda i, j, k, r=r: math.hypot(i, j) <= r / 2 + 0.3 and k == 0, lambda i, j, k: ("stoneA", "stoneB")[(i + j) % 2])
        v.emit(m, 2, (0, 0, 0.6 + n * 1.2), floor=0, vary=0)
    v = Vox(9)
    rock_ball(v, (0, 0, 2.4), (8, 8, 6), [((6, -5.4, 5), 2.6), ((-6.6, -4, 4), 2.3), ((0, -8, 2.6), 2.2), ((7.5, 3, 3), 2.4), ((-6, 5, 5), 2.6), ((1, 8, 3.4), 2.5)], "amberD", 9)
    v.emit(m, 1.8, (0, 0, 4.4), floor=0)
    d = Vox(5)
    rex(d, "rexA", "rexB", "rexBelly", "rexSpike", True)
    d.emit(m, 1.15, (0, 0, 18.6), vary=0.12, tile=2.3, rot=Matrix.Rotation(math.radians(24), 3, "Z"))
    for a in range(8):
        p = V((math.cos(TAU * a / 8 + 0.4) * 17, math.sin(TAU * a / 8 + 0.4) * 17, 0))
        h = 3 + (a % 3) * 1.6
        m.box((2, 2, h), p + V((0, 0, h / 2)), "amberC", 2, Matrix.Rotation(a * 0.7, 3, "Z"))
        m.box((1.2, 1.2, h * 0.6), p + V((1.5, 0.6, h * 0.3)), "amberC", 2)
    return m.build()


def hub(kit, extra):
    field = hub_field()
    g = Mesh(kit, "HubGround")
    ground(g, -128, 128, -248, 0, field, keep=lambda x, y: not in_base(x, y) and not (abs(x) > 56 and y < -188) and not (abs(x) > 62 and y > -20))
    g.build()
    print("hub ground", g.tris())

    step = lambda i, j, a: round(wobble((i // 3, j // 3, a), 0.9) * 2.4)
    side = Mesh(kit, "HubCliffSide")
    cliff(side, 6, 68, lambda i, j: 5 + (5 - i) // 2 * 2 + step(i, j, 1), pos=(-152, -272, 0))
    side.build()
    copy_side = Mesh(kit, "HubCliffEast")
    cliff(copy_side, 6, 68, lambda i, j: 5 + i // 2 * 2 + step(i, j, 7), pos=(128, -272, 0))
    copy_side.build()
    back = Mesh(kit, "HubCliffBack")
    cliff(back, 64, 6, lambda i, j: 6 + (5 - j) // 2 * 2 + step(i, j, 3), pos=(-128, -272, 0))
    back.build()
    for s in (-1, 1):
        corners = Mesh(kit, f"HubCliffCorner{s}")
        cliff(corners, 18, 15, lambda i, j, s=s: max(2, 7 - max(0, (i if s > 0 else 17 - i) < 4) * 2 - j // 4 + step(i, j, 5 + s)), pos=(-128 if s < 0 else 56, -248, 0))
        cliff(corners, 16, 5, lambda i, j, s=s: 5 + ((i if s > 0 else 15 - i) // 5) + step(i, j, 9 + s), pos=(-128 if s < 0 else 64, -20, 0))
        corners.build()
    print("cliffs", side.tris(), back.tris(), corners.tris())

    kinds = []
    for n, (h, c) in enumerate(((36, 15), (30, 12), (26, 11))):
        t = Mesh(kit, f"Tree{n}")
        tree(t, h, c, seed=n + 2)
        kinds.append(t.build())
        kinds[-1].location = (0, 0, -500)
    tops = [(-142, -30, 30, 0), (-140, -78, 30, 1), (-143, -128, 32, 0), (-140, -176, 30, 2), (-138, -222, 30, 0), (142, -40, 30, 1), (140, -92, 30, 0), (143, -140, 32, 2),
            (140, -190, 30, 0), (-100, -222, 26, 1), (-76, -236, 22, 2), (100, -222, 26, 0), (76, -236, 22, 1), (-50, -262, 34, 0), (0, -264, 34, 1), (48, -262, 34, 0),
            (-104, -9, 24, 2), (-80, -8, 21, 1), (84, -9, 21, 2), (108, -8, 24, 0)]
    for n, (x, y, z, kind) in enumerate(tops):
        copy(kinds[kind], (x, y, z - 6), n * 1.57, 0.85 + (n % 4) * 0.09)
    for n, (x, y, s) in enumerate([(0, -166, 0.5)]):
        copy(kinds[n % 3], (x, y, 0), n * 1.57, s)
    for n in range(26):  # bushes and flowers on the grass islands
        r = random.Random(n)
        x, y = r.uniform(-54, 54), r.uniform(-174, -14)
        if field(x, y) < 4 or abs(x) > 40 or math.hypot(x, y - HEART[1]) < 22:
            continue
        b = Mesh(kit, f"Bush{n}")
        v = Vox(n)
        v.ellipsoid((0, 0, 0.6), (2.2, 2, 1.8), lambda i, j, k: "leafC" if (i + j + k) % 3 == 0 else "leafA", 0.3)
        v.emit(b, 1.2, (0, 0, 0.6), floor=0)
        for q in range(4):
            c = ("pink", "yellow", "white", "orange")[(n + q) % 4]
            p = V((r.uniform(-5, 5), r.uniform(-5, 5), 0))
            b.box((0.3, 0.3, 1.6), p + V((0, 0, 0.8)), "leafB", 2)
            b.box((1.3, 1.3, 0.6), p + V((0, 0, 1.8)), c, 1.3)
        b.build().location = (x, y, 0)

    centrepiece(kit).location = (*HEART, 0)
    gate(kit).location = (0, -24, 0)
    text("METEOR FIELDS", 5, (0, -24.9, 14.9), "FFF3D0", width=22)
    text("WELCOME BACK", 5, (0, -23.1, 14.9), "FFF3D0", back=True, width=22)

    shops = [("StallTools", "red", "TOOLS", ("gem", "crate", "met", "gem"), (-49, -76), -90), ("StallMounts", "blue", "MOUNTS", ("egg", "egg", "crate", "egg"), (49, -76), 90),
             ("StallTrails", "purple", "TRAILS", ("gem", "egg", "gem", "crate"), (-49, -132), -90), ("StallTraps", "orange", "TRAPS", ("crate", "met", "met", "crate"), (49, -132), 90)]
    for name, stripe, label, goods, (x, y), rot in shops:
        ob, _ = stall(kit, name, stripe, label, goods)
        a = math.radians(rot)
        ob.location, ob.rotation_euler = (x, y, 0), (0, 0, a)
        n = Matrix.Rotation(a, 3, "Z") @ V((0, 5.8, 0))
        text(label, 2.3, (x + n.x, y + n.y, 13.0), "FFE27A", back=True, width=8.6, rot=a)
    frame_ob = stone_frame(kit, "StoneFrame")
    for n, (x, y, rot, label) in enumerate(((-47, -12, -160, "INDEX"), (47, -12, 160, "REBIRTH"))):
        a = math.radians(rot)
        if n:
            copy(frame_ob, (x, y, 0), a)
        else:
            frame_ob.location, frame_ob.rotation_euler = (x, y, 0), (0, 0, a)
        n2 = Matrix.Rotation(a, 3, "Z") @ V((0, 4, 0))
        text(label, 2.6, (x + n2.x, y + n2.y, 6.5), "8CFF9E", back=True, rot=a)
    poles = Mesh(kit, "HubPoles")
    spots = [(-52, -34), (-22, -50), (22, -50), (52, -34)]
    for x, y in spots:
        poles.box((1.4, 1.4, 16), (x, y, 8), "wood")
        poles.box((2.4, 2.4, 1), (x, y, 16.3), "woodD", 2.4)
        poles.box((3, 3, 1.4), (x, y, 0.7), "stoneB", 3)
    for (ax, ay), (bx, by) in ((spots[0], spots[1]), (spots[2], spots[3])):
        bunting(poles, (ax, ay, 15.6), (bx, by, 15.6), 3, ["red", "yellow", "blue", "white", "purple"], segs=12)
    poles.build()


# ------------------------------------------------------------------ base
def fence(m, a, b, h=3.6, gap=6.0):
    a, b = V((*a, 0)), V((*b, 0))
    n = max(1, round((b - a).length / gap))
    turn = Matrix.Rotation(math.atan2((b - a).y, (b - a).x), 3, "Z")
    for i in range(n + 1):
        p = a.lerp(b, i / n)
        m.box((1.2, 1.2, h + 0.6), p + V((0, 0, h / 2 + 0.3)), "wood", 4, turn)
        m.box((1.7, 1.7, 0.5), p + V((0, 0, h + 0.8)), "woodD", 2, turn)
    for z in (h * 0.42, h * 0.84):
        m.box(((b - a).length, 0.5, 0.8), (a + b) / 2 + V((0, 0, z)), "woodL", 4, turn)


def base(kit):
    """Local front is +Y. Footprint 54 by 72."""
    m = Mesh(kit, "Base")
    lane = path_field([(curve([(0, 40), (0.6, 26), (-0.6, 14), (0, 4)]), 9)])
    ground(m, -28, 28, -36, 36, lane, path=("dirtL", "dirtM"), keep=None)
    for x in (-16, 16):  # stone pads
        m.box((13, 13, 0.6), (x, 22, 0.3), ("stoneA", "stoneB"), 3.25)
        for sx in (-1, 1):
            for sy in (-1, 1):
                m.box((2, 2, 1.6), (x + sx * 6, 22 + sy * 6, 0.8), "stoneB", 2)
    e = 26.4
    fence(m, (-e, 35), (-8.5, 35))
    fence(m, (8.5, 35), (e, 35))
    fence(m, (-e, 35), (-e, -35))
    fence(m, (e, 35), (e, -35))
    fence(m, (-e, -35), (e, -35))
    fence(m, (-e, 9), (-6, 9))
    fence(m, (6, 9), (e, 9))
    for s in (-1, 1):  # pen gate posts with skull caps, then the stone arch at the front
        m.box((1.8, 1.8, 6.4), (s * 6, 9, 3.2), "woodD", 3)
        m.box((2.4, 2.4, 1.6), (s * 6, 9, 7), "bone", 2.4)
        m.box((4.6, 4.6, 2), (s * 9, 35, 1), "stoneB", 2.3)
        m.box((3.4, 3.4, 10), (s * 9, 35, 7), "stoneA", 3.4)
        m.box((4.4, 4.4, 1.6), (s * 9, 35, 12.6), "stoneB", 2.2)
        for face in (-1, 1):  # carved footprint
            y = 35 + face * 1.8
            m.box((1.4, 0.3, 1.4), (s * 9, y, 7), "dark", 2)
            for t in (-0.9, 0, 0.9):
                m.box((0.5, 0.3, 1), (s * 9 + t, y, 8.4 + (t == 0) * 0.3), "dark", 2)
        m.box((3.7, 3.7, 0.7), (s * 9, 35, 4.4), "moss", 1.85)
        m.box((1.4, 0.5, 2.2), (s * 9 + 0.7, 36.8, 3.4), "moss", 1.4)
    m.box((24, 4, 3), (0, 35, 14.9), ("stoneA", "stoneB"), 3)
    m.box((15, 3.4, 2.4), (0, 35, 17.6), "stoneB", 2.5)
    m.box((8, 3, 1.6), (0, 35, 19.6), "stoneA", 2.7)
    m.box((24.4, 4.4, 0.6), (0, 35, 16.6), "moss", 2)
    for x, d in ((-11, 2.4), (-7.4, 1.2), (-2, 1.0), (4.5, 1.6), (8, 1), (11, 2.8)):
        for face in (-1, 1):
            m.box((1.8, 0.6, d), (x, 35 + face * 2.3, 16.6 - d / 2), "moss", 1.8)
    m.box((3.6, 1.6, 3.4), (0, 36.6, 18.4), "bone", 1.8)  # little skull keystone
    for s in (-1, 1):
        m.box((0.9, 0.4, 1), (s * 0.9, 37.5, 18.8), "dark", 2)
    # egg pedestal
    for n, r in enumerate((8, 6)):
        m.box((r, r, 1.1), (-16, 22, 1.1 + n * 1.1), "stoneB" if n else "stoneA", 2)
    nest = Vox(3)
    nest.fill((-5, -5, 0), (5, 5, 1), lambda i, j, k: 2.6 < math.hypot(i, j) < 4.4 and (k == 0 or (i + j) % 2 == 0), "rope")
    nest.emit(m, 0.8, (-16, 22, 3.1))
    egg = Vox(4)
    egg.ellipsoid((0, 0, 4), (3.4, 3.4, 4.6), lambda i, j, k: "eggB" if wobble((i, j, k), 0.42, 8) > 0.17 else "eggA")
    egg.emit(m, 0.8, (-16, 22, 3.2), vary=0.12)
    rock = Vox(6)  # training boulder
    rock.ellipsoid((0, 0, 2.6), (3.6, 3.4, 3.4), "boulder", 0.3)
    rock.carve((2.5, 3, 4), (1.6, 1.6, 1.6), "stone")
    rock.cut(lambda i, j, k: k < 0)
    rock.emit(m, 1.1, (16, 22, 1.1), floor=0)
    for x, y in ((-21, -30), (20, -28), (22, 2)):  # greenery in the pen
        v = Vox(int(x))
        v.ellipsoid((0, 0, 0.6), (2, 2, 1.7), lambda i, j, k: "leafC" if (i + j + k) % 3 == 0 else "leafB", 0.3)
        v.emit(m, 1.1, (x, y, 0.55), floor=0)
    m.box((9, 6, 0.4), (-14, -14, 0.1), "teal", 3)  # water
    for n in range(12):
        a = TAU * n / 12
        m.box((1.8, 1.8, 1), (-14 + math.cos(a) * 5.6, -14 + math.sin(a) * 4.2, 0.4), "stone", 1.8, Matrix.Rotation(a, 3, "Z"))
    ob = m.build()
    print("base", m.tris())
    return ob


# ------------------------------------------------------------------ stage 1
def meteors(kit):
    """Four different amber meteors, about 16 to 22 studs wide, with their feet in a ring of thrown-up earth."""
    made = []

    def finish(name, v, cell, z, rim):
        m = Mesh(kit, name)
        v.cut(lambda i, j, k: k < 0)
        v.emit(m, cell, (0, 0, z), floor=0)
        r = random.Random(zlib.crc32(name.encode()))
        for n in range(16):
            a = TAU * n / 16 + r.uniform(-0.1, 0.1)
            s = r.uniform(1.4, 3)
            m.box((s, s, s), (math.cos(a) * rim, math.sin(a) * rim, s * 0.28), "honeyEdge" if n % 3 else "rockB", 2, Matrix.Rotation(r.uniform(0, 1.5), 3, "Z") @ Matrix.Rotation(r.uniform(-0.4, 0.4), 3, "X"))
        made.append(m.build())
        print(name, m.tris())

    cell = 1.25
    v = Vox(1)  # A: round, cratered, veined with amber
    rock_ball(v, (0, 0, 6), (8, 8, 7.8), [((6.4, 4.4, 9), 3), ((-4.6, 6.6, 7), 2.8), ((0.5, -1, 14), 2.8), ((5.6, -6, 5), 2.7), ((-7.6, -2.4, 8), 2.8), ((-1.6, -7.8, 9.5), 2.9), ((3, 8.2, 4), 1.8), ((8.4, -0.6, 3.4), 1.7)],
              "rockPit", 1, "amberD")
    finish("Meteor_1_A", v, cell, 0.6, 11)

    v = Vox(2)  # B: split open, both halves full of amber
    rock_ball(v, (0, 0, 5.6), (9.4, 7.6, 7.6), [((8, 3.6, 7), 2.6), ((-8, 3, 8), 2.8), ((-6.4, -5.4, 4.6), 2.6), ((7, -4.6, 9), 2.5), ((-4, 0, 13), 2.2)], "rockPit", 2)
    lean = lambda i, j, k: i + (k - 5) * 0.30 + wobble((0, j, k), 0.4, 4) * 1.3
    v.paint(lambda i, j, k: abs(lean(i, j, k)) < 3.6 and ((j / 6.4) ** 2 + ((k - 5.4) / 6.4) ** 2) < 1, "amberC")
    v.cut(lambda i, j, k: abs(lean(i, j, k)) < 1.9 and k > 0)
    finish("Meteor_1_B", v, cell, 0.6, 12.4)

    v = Vox(3)  # C: egg-shaped and leaning, with amber crystals bursting out
    rock_ball(v, (0, 0, 7.6), (6.8, 6.8, 9.6), [((5.4, 3.6, 7), 2.7), ((-4.6, 4.8, 11), 2.5), ((-5.8, -2.6, 5), 2.6), ((2, -5.8, 12), 2.3), ((3, 5.6, 14), 1.8)], "amberD", 6)
    v.cells = {(i + round((k - 4) * 0.24), j, k): c for (i, j, k), c in v.cells.items()}
    for (x, y, z), (dx, dy, dz), n in (((-4, 4, 6), (-0.7, 0.5, 0.6), 8), ((5, 0, 13), (0.7, -0.1, 0.7), 7), ((2, -6, 5), (0.2, -0.8, 0.5), 7), ((-3, -2, 13), (-0.6, -0.3, 0.8), 6)):
        for t in range(n):
            w = 1 if t < n - 3 else 0
            p = [round(x + dx * t), round(y + dy * t), round(z + dz * t)]
            v.box(p, [q + w for q in p], "amberC")
    finish("Meteor_1_C", v, cell, 0.6, 10)

    v = Vox(4)  # D: low and wide, a bowl of amber under a fossil rib cage
    rock_ball(v, (0, 0, 2.6), (9.6, 9, 6), [((8.6, 4, 4), 2.3), ((-7, 6.4, 3.6), 2.5), ((-8.4, -4, 4), 2.2), ((5, -8, 3.4), 2.4)], "rockPit", 4)
    for i, j, k in list(v.cells):
        if ((i / 6.6) ** 2 + (j / 6.2) ** 2 + ((k - 9) / 5) ** 2) <= 1:
            del v.cells[i, j, k]
    v.paint(lambda i, j, k: (i / 6.6) ** 2 + (j / 6.2) ** 2 + ((k - 8) / 5) ** 2 <= 1, "amberC")
    for j in (-4, -1, 2, 5):
        for s in (-1, 1):
            for t in range(16):
                a = math.pi * 0.5 * t / 15
                v.cells[round(s * 7 * math.cos(a)), j, round(5 + 7.4 * math.sin(a))] = "bone" if t % 5 else "boneD"
    v.box((0, -6, 12), (0, 7, 13), "bone")
    v.box((-1, 7, 11), (1, 10, 13), "bone")
    v.cells[-1, 10, 13] = v.cells[1, 10, 13] = "dark"
    finish("Meteor_1_D", v, cell, 0.6, 12.6)
    return made


def stage_shell(kit, n, title, floor, path, edge, wall, top, drip, colour, trim, y0, trail, seed, lit=None):
    field = path_field([(trail, 12)])
    g = Mesh(kit, f"Stage{n}_Floor")
    ground(g, -60, 60, y0 - 8, y0 + 120, field, floor, path, edge)
    g.build()
    for s in (-1, 1):
        w = Mesh(kit, f"Stage{n}_Wall{s}")
        out = lambda i: i if s > 0 else 5 - i
        hs = lambda i, j: 4 + out(i) // 2 * 2 + (out(i) > 0) + round(wobble((out(i) // 2, j // 3, seed + s), 0.9) * 3.2)
        cliff(w, 6, 32, hs, wall, top, drip, pos=(60 if s > 0 else -84, y0 - 8, 0))
        if lit:  # glowing lumps set into the wall
            r = random.Random(seed + s)
            for _ in range(9):
                y, z = y0 + r.uniform(4, 114), r.uniform(4, 17)
                for _ in range(3):
                    h = r.uniform(2, 4.5)
                    w.box((r.uniform(1.4, 2.6), r.uniform(1.4, 2.6), h), (s * (60.2 + r.uniform(-0.6, 0.8)), y + r.uniform(-2.4, 2.4), z + r.uniform(-1.6, 1.6)), lit, 2,
                          Matrix.Rotation(r.uniform(-0.5, 0.5), 3, "X") @ Matrix.Rotation(-s * r.uniform(0.2, 0.7), 3, "Y"))
        w.build()
        print("wall", w.tris())
    b = Mesh(kit, f"Stage{n}_Banner")
    y = y0 + 12
    for s in (-1, 1):
        b.box((2, 2, 33), (s * 34, y, 16.5), "wood", 4)
        b.box((3.4, 3.4, 1.2), (s * 34, y, 33.4), "woodD", 3.4)
        b.box((4.4, 4.4, 2), (s * 34, y, 1), "stoneB", 2.2)
        b.box((1.6, 1.6, 1.6), (s * 34, y, 34.8), colour, 1.6)
        bunting(b, (s * 34, y, 31), (s * 60, y, 27), 3, [colour, trim, "yellow", "white"], segs=8)
    b.box((70, 1.4, 1.4), (0, y, 31), "woodL", 4)
    cloth(b, 60, 13, (0, y - 0.9, 30.6), colour, trim, wave=0.35)
    v = Vox(n)  # round emblem: a cratered meteor
    v.fill((-5, 0, -5), (5, 0, 5), lambda i, j, k: math.hypot(i, k) <= 5.2, lambda i, j, k: "dark" if math.hypot(i, k) > 4.2 else "amberC" if abs(wobble((i, 1, k), 0.4, 4)) < 0.09 else "rockRim" if i + k > 3 else "rockA")
    v.emit(b, 0.95, (-22, y - 1.8, 24.4), vary=0)
    for x in range(4):  # poles and wires down both sides
        for s in (-1, 1):
            py = y0 + 22 + x * 28
            b.box((1.4, 1.4, 20), (s * 57, py, 10), "wood", 4)
            b.box((5, 1, 1), (s * 56, py, 18.6), "woodD", 4)
            b.box((1.8, 1.8, 2.2), (s * 54, py, 16.8), "bulb", 2)
            if x < 3:
                rope(b, (s * 57, py, 19.6), (s * 57, py + 28, 19.6), 2.2)
                bunting(b, (s * 56, py, 18.4), (s * 56, py + 28, 18.4), 3, [colour, trim, "red", "yellow"], segs=10)
    b.build()
    text(f"Zone {n} - {title}", 5, (5.5, y - 1.9, 24.3), "FFFFFF", width=42)
    return field


def stage1(kit):
    trail = curve([(0, -2), (10, 18), (-8, 40), (-20, 62), (4, 84), (16, 104), (0, 130)])
    field = stage_shell(kit, 1, "Amber Meadow", ("honeyA", "honeyB"), ("honeyPathA", "honeyPathB"), "honeyEdge", ("ambA", "ambB"), "honeyA", "honeyDrip", "orange", "cream", 8, trail, 11, "amberC")
    kinds = meteors(kit)
    radius = (10.4, 11.8, 9.6, 12)
    for k in kinds:
        k.location = (0, 0, -500)
    r, spots = random.Random(21), []
    for _ in range(30000):
        kind = len(spots) % 4
        size = r.choice((0.9, 1.0, 1.05)) if len(spots) < 9 else r.choice((0.7, 0.8, 0.9))
        x, y, rad = r.uniform(-49, 49), r.uniform(24, 122), radius[kind] * size
        if abs(x) + rad > 57 or field(x, y) < rad - 3 or any(math.hypot(x - a, y - b) < rad + c + 4 for a, b, c in spots):
            continue
        spots.append((x, y, rad))
        copy(kinds[kind], (x, y, 0), r.uniform(0, TAU), size)
        if len(spots) == 18:
            break
    print("meteors placed", len(spots))
    small = Mesh(kit, "Stage1_Rubble")
    for n in range(46):
        x, y = r.uniform(-56, 56), r.uniform(10, 126)
        if field(x, y) < 2.5 or any(math.hypot(x - a, y - b) < c + 1.5 for a, b, c in spots):
            continue
        v = Vox(n)
        q = r.uniform(1.3, 2.5)
        v.ellipsoid((0, 0, 0.8), (q, q, q * 0.85), lambda i, j, k: "amberD" if (i * 2 + j * 3 + k) % 7 == 0 else "rockA", 0.3)
        v.emit(small, 1, (x, y, 0.4), floor=0)
    for n in range(40):  # tufts and flowers
        x, y = r.uniform(-58, 58), r.uniform(10, 126)
        if field(x, y) < 2.5 or any(math.hypot(x - a, y - b) < c + 0.5 for a, b, c in spots):
            continue
        for q in range(3):
            small.box((0.5, 0.5, r.uniform(1.4, 2.6)), (x + q * 0.7, y + (q % 2) * 0.8, 0.9), "honeyDrip", 2)
        if n % 2:
            small.box((1.4, 1.4, 0.7), (x + 0.7, y, 2.5), ("orange", "white", "red")[n % 3], 1.4)
    small.build()
    print("rubble", small.tris())
    trees = []
    for n, (h, c) in enumerate(((32, 13), (26, 10))):
        t = Mesh(kit, f"AmberTree{n}")
        tree(t, h, c, ("autA", "autB", "autC"), seed=n + 7)
        trees.append(t.build())
        trees[-1].location = (0, 0, -500)
    for n in range(8):
        s = 1 if n % 2 else -1
        copy(trees[n % 2], (s * 76, 18 + n * 14, 26), n * 1.57, 0.9 + (n % 3) * 0.1)
    # stage 2 is only a shell here, so the lane has something behind it
    far = curve([(0, 128), (-10, 170), (8, 210), (0, 260)])
    stage_shell(kit, 2, "Tar Pits", ("tarA", "tarB"), ("honeyPathA", "honeyPathB"), "dark", ("tarWallA", "tarWallB"), "tarTop", "tarTop", "purple", "yellow", 136, far, 31)


# ------------------------------------------------------------------ views
VIEWS = {  # name: (camera, target, field of view)
    "hub_street": ((-17, -30, 8), (4, -110, 20), 86),
    "hub_high": ((-64, 6, 74), (6, -122, 0), 66),
    "hub_shops": ((-6, -54, 9), (-60, -84, 6), 78),
    "hub_gate": ((-8, -80, 9), (0, -10, 15), 72),
    "base": ((-26, -99, 10), (-92, -105, 7), 72),
    "stage_entry": ((3, -21, 8), (0, 50, 15), 84),
    "stage_inside": ((1, 28, 9), (2, 96, 8), 84),
    "stage_high": ((0, -8, 58), (0, 70, 0), 70),
    "meteor_kinds": ((0, -424, 24), (0, -516, 5), 66),
}


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out, only = args[0], args[1:]
    reset()
    light_scene()
    kit = Kit("Test", {**EXTRA, "dirtL": ("path", "C98A55"), "dirtM": ("path", "B87A47")})
    hub(kit, None)
    home = base(kit)
    home.location, home.rotation_euler = (*BASES[0][:2], 0), (0, 0, math.radians(BASES[0][2]))
    for x, y, rot in BASES[1:]:
        copy(home, (x, y, 0), math.radians(rot))
    red = dino(kit, "SampleRex", "rexA", "rexB", "rexBelly", "rexSpike", 0.5)
    red.location, red.rotation_euler = (-104, -96, 0), (0, 0, math.radians(-70))
    blue = dino(kit, "SampleBlue", "triA", "triB", "triBelly", "triSpike", 0.42, True)
    blue.location, blue.rotation_euler = (-108, -116, 0), (0, 0, math.radians(-120))
    copy(blue, (-106, -48, 0), -1.2)
    copy(red, (104, -60, 0), 1.3)
    text("Zone Explorer's Base", 2.4, (-54.7, -104, 15), "FFF3D0", back=True, rot=math.radians(-90), width=17)
    stage1(kit)
    for x, y, a in ((4, -60, 0.4), (-18, -38, 2.4), (-52, -98, 1.2), (5, 22, 0.2), (-14, 52, 0.7), (3, 82, 3.0), (30, -150, 1)):
        dummy(kit, (x, y, 0), a)
    if not only or "meteor_kinds" in only:  # line-up on its own patch of floor
        g = Mesh(kit, "LineUp")
        ground(g, -120, 120, -600, -440, lambda x, y: 99, ("honeyA", "honeyB"))
        g.build()
        for n, ob in enumerate(sorted((o for o in bpy.data.objects if o.name.startswith("Meteor_1_") and o.type == "EMPTY" and "copy" not in o.name), key=lambda o: o.name)):
            copy(ob, (-42 + n * 28, -516, 0), math.pi + 0.5)
        dummy(kit, (-28, -498, 0))
    clouds(kit, [(-150, 330, 130, 2.4), (60, 420, 160, 3), (190, 240, 140, 2.2), (-210, -120, 120, 2.4), (-60, -420, 140, 3), (120, -400, 120, 2.4), (230, -90, 130, 2.2)])
    for name, (pos, target, fov) in VIEWS.items():
        if not only or name in only:
            shot(os.path.join(out, name + ".png"), pos, target, fov)
            print("rendered", name)


main()
