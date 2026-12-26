"""The player base, built once; the game places it eight times. Read docs/map-rebuild/CONTRACT.md first.

  bash tools/blender/style/run.sh tools/blender/style/bases.py [<preview folder> [view ...]]

Always exports assets/rebuild/Bases/. With a preview folder it also renders (all views, or the named ones).
Base space: front +Y, footprint x -27..27 (the floor runs to -28..28, the strip the hub leaves free), y -36..36.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from area import Group  # noqa: E402
from kit import *  # noqa: E402,F403

EXTRA = {
    "water": ("crystal", "36C6F5"), "waterL": ("crystal", "7FE3FF"), "straw": ("wood", "F4CC55"), "strawD": ("wood", "DCA532"),
    "fernA": ("leaf", "2FB84A"), "fernB": ("leaf", "57D657"), "boulderA": ("rock", "9AA5C4"), "boulderB": ("rock", "8490B0"),
    "crack": ("stud", "4A3F66"), "signStone": ("tile", "6F7699"), "stoneD": ("tile", "7C84A6"), "stoneW": ("tile", "E8ECF6"),
}

PAD_X, PAD_Y = 16, 22
PAD_TOP = 0.7
FREE = ((0, -13), (32, 28))  # centre and size of the pen floor that stays empty for the dinos
FENCE_X, FENCE_FRONT, FENCE_BACK, PEN_Y = 26.1, 35.0, -35.0, 9.0
SKULL_CELL, SKULL_TILT = 0.62, 18
RAIL = 5.6  # fence sections are spaced 5.0 to 5.9 apart


def turn(angle, axis="Z"):
    return Matrix.Rotation(angle, 3, axis)


def blk(m, size, pos, mat, tile=None, rot=None, skip="", shade=None):
    """A box with one pattern tile per face unless told otherwise."""
    m.box(size, pos, mat, tile or max(size), rot, shade, skip)


def emit(v, m, cell, pos=(0, 0, 0), rot=None):
    """Like Vox.emit with a floor at layer 0, but neighbouring faces that share a pattern tile (2 x 2 cells) become
    one quad, so a base stays cheap enough to place eight times. Shade comes from the face direction only."""
    rm, o, has = rot or Matrix.Identity(3), V(pos), v.cells
    tiles = {}
    for c, mat in has.items():
        for n, a, b in SIDES:
            if (c[0] + n[0], c[1] + n[1], c[2] + n[2]) in has or (n[2] < 0 and c[2] <= 0):
                continue
            u = sum(x * y for x, y in zip(c, a))
            w = sum(x * y for x, y in zip(c, b))
            depth = sum(x * y for x, y in zip(c, n))
            tiles.setdefault((n, a, b, depth, u // 2, w // 2, mat), []).append((u % 2, w % 2))
    for (n, a, b, depth, tu, tw, mat), found in tiles.items():
        left = set(found)
        while left:
            i, j = min(left, key=lambda q: (q[1], q[0]))
            wide = 2 if i == 0 and (1, j) in left else 1
            high = 2 if j == 0 and all((i + d, 1) in left for d in range(wide)) else 1
            left -= {(i + d, j + e) for d in range(wide) for e in range(high)}
            u0, w0 = tu * 2 + i - 0.5, tw * 2 + j - 0.5
            pts = [o + rm @ ((V(n) * (depth + 0.5) + V(a) * u + V(b) * w) * cell)
                   for u, w in ((u0, w0), (u0 + wide, w0), (u0 + wide, w0 + high), (u0, w0 + high))]
            m.quad(pts, mat, 2 if n[2] > 0 else 0 if n[2] < 0 else 1, (i / 2, j / 2, (i + wide) / 2, (j + high) / 2))


# ------------------------------------------------------------------ small shared shapes
def stamp(m, rows, pos, cell, mat, depth=0.3, face=1):
    """A carving painted just proud of a wall facing +Y (face=1) or -Y. rows: strings, top first; "#" is a block."""
    x0, y, z0 = pos
    w, h = len(rows[0]), len(rows)
    for r, row in enumerate(rows):
        c = 0
        while c < w:
            if row[c] != "#":
                c += 1
                continue
            e = c
            while e < w and row[e] == "#":
                e += 1
            cx = x0 + face * ((c + e) / 2 - w / 2) * cell
            z, half, front = z0 + (h / 2 - r - 0.5) * cell, (e - c) * cell / 2 * face, y + face * depth / 2
            m.quad([(cx + half, front, z - cell / 2), (cx - half, front, z - cell / 2), (cx - half, front, z + cell / 2), (cx + half, front, z + cell / 2)], mat, 1)
            c = e


PAW = [".#.#.#.", ".#.#.#.", ".......", "..###..", ".#####.", ".#####.", "..#.#.."]
SHELL = [".#####.", "#.....#", "#.###.#", "#.#.#.#", "#.#...#", "#.####.", ".#....."]
FISHBONE = ["#...#...#..", ".#...#...##", "###########", ".#...#...##", "#...#...#.."]


def flat(m, w, d, pos, mat, rot=None, shade=1):
    """An inlay or print: just the top face."""
    rot, o = rot or Matrix.Identity(3), V(pos)
    m.quad([o + rot @ V((x * w / 2, y * d / 2, 0)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], mat, shade)


def tuft(m, x, y, h=1.0, mat="fernB", z=0.0):
    for dx, dy, k in ((0, 0, 1.0), (0.55, 0.3, 0.6)):
        blk(m, (0.35, 0.35, h * k), (x + dx, y + dy, z + h * k / 2), mat, skip="b")


def flower(m, x, y, colour, h=1.0):
    blk(m, (0.25, 0.25, h), (x, y, h / 2), "fernA", skip="bt")
    blk(m, (0.95, 0.95, 0.4), (x, y, h + 0.2), colour, skip="b")
    blk(m, (0.4, 0.4, 0.3), (x, y, h + 0.5), "yellow" if colour != "yellow" else "orange", skip="b")


# ------------------------------------------------------------------ ground
def path_lines():
    lines = [([(0, 44), (0, 33)], 11), ([(0, 33), (0.4, 27), (-0.3, 15), (0, 5)], 8.6)]
    for s in (-1, 1):
        lines.append(([(0, PAD_Y), (s * 5, PAD_Y + 0.6), (s * 10, PAD_Y)], 6))
    return path_field(lines)


def build_ground(g):
    m = Mesh(g.kit, "Base_Ground")
    field = path_lines()
    ground(m, -28, 28, -36, 36, field)
    r = random.Random(5)
    pads = lambda x, y: abs(abs(x) - PAD_X) < 8.5 and abs(y - PAD_Y) < 8.5
    placed = 0
    while placed < 16:  # grass tufts and pebbles
        x, y = r.uniform(-25, 25), r.uniform(-33, 33)
        if field(x, y) < 3 or pads(x, y) or (abs(x) < 16 and -28 < y < 1):
            continue
        tuft(m, x, y, r.uniform(0.7, 1.3), ("fernB", "leafC", "drip")[placed % 3])
        placed += 1
    for x, y, s in ((-13, -9, 1.1), (-11.4, -8.3, 0.7), (9, -20, 1.2), (6, -3, 0.8), (-4, -24, 0.9), (12, -6, 0.6), (-7, -16, 0.6)):
        blk(m, (s, s * 0.8, 0.25), (x, y, 0.12), "stone", skip="b", rot=turn(x))  # flat pebbles, nothing a dino trips on
    for x, y, a in ((3.0, -6, 0.3), (-3.5, -14, -0.2), (4.0, -21, 0.5)):  # big dino footprints in the pen
        rot = turn(a)
        for dx, dy, w, d in ((0, 0, 2.2, 1.8), (-1.2, 1.7, 0.7, 1.3), (0, 2.0, 0.7, 1.4), (1.2, 1.7, 0.7, 1.3)):
            flat(m, w, d, V((x, y, 0.05)) + rot @ V((dx, dy, 0)), "edge", rot, 2)
    g.export("Base_Ground", m)


# ------------------------------------------------------------------ arch
def skull(m, pos):
    """A horned dino skull facing +Y: tall face with big eye holes, short low snout, separate teeth over an open jaw.
    Tipped forward so the face looks down at whoever walks in. The snout must stay low, or it hides the eyes."""
    v = Vox(2)
    v.box((-5, -4, 3), (5, 0, 11), "bone")  # cranium, corners knocked off
    v.cut(lambda i, j, k: (abs(i) == 5 and (k in (3, 11) or j == -4)) or (j == -4 and k in (3, 11)) or (abs(i) == 4 and k == 11))
    v.box((-3, 1, 3), (3, 4, 4), "bone")  # snout
    v.box((-3, -2, 0), (3, 3, 0), "boneD")  # lower jaw
    for s in (-1, 1):
        v.box((s * 4, -2, 0), (s * 4, 0, 2), "boneD")  # jaw hinge
    v.box((-3, -2, 1), (3, 1, 2), "dark")  # inside of the mouth
    for x in (-3, -1, 1, 3):
        v.cells[x, 4, 2] = "white"  # front teeth, one gap between each
    for s in (-1, 1):
        v.cells[s * 3, 2, 2] = "white"
        for x in (2, 3, 4):  # eye sockets
            for k in (7, 8, 9):
                if (x, k) not in ((4, 9), (2, 7)):
                    v.cells[s * x, 0, k] = "dark"
        v.box((s * 2 - (s < 0) * 2, 1, 10), (s * 2 + (s > 0) * 2, 1, 10), "boneD")  # brow
        v.cells[s, 4, 4] = "dark"  # nostril holes
        for lo, hi in (((6, 8), (7, 9)), ((7, 10), (8, 12))):  # thick horns, sweeping out and up
            v.box((min(s * lo[0], s * hi[0]), -2, lo[1]), (max(s * lo[0], s * hi[0]), -1, hi[1]), "bone")
        v.box((s * 8, -2, 13), (s * 8, -1, 13), "boneD")
    v.box((0, -3, 12), (0, -1, 12), "amberBone")  # amber crest
    v.cells[0, -2, 13] = "amberBone"
    v.cells = {(i, j, k + 1): c for (i, j, k), c in v.cells.items()}  # one layer up, so the underside is closed
    emit(v, m, SKULL_CELL, pos, turn(math.radians(-SKULL_TILT), "X"))


def build_arch(g):
    m = Mesh(g.kit, "Base_Arch")
    Y = 35
    for s in (-1, 1):
        x = s * 9
        blk(m, (4, 4.2, 1.4), (x, Y, 0.7), "stoneB", 2.1, skip="b")
        blk(m, (3.7, 3.8, 0.6), (x, Y, 1.7), "stoneA", 2, skip="b")
        for n in range(4):  # courses of carved blocks
            w = 3.4 if n % 2 else 3.1
            blk(m, (w, w, 2.3), (x, Y, 3.15 + n * 2.3), "stoneA" if n % 2 else "stoneW", 3.4, skip="tb")
        blk(m, (3.9, 4, 0.7), (x, Y, 11.55), "stoneB", 2)
        blk(m, (4.4, 4.5, 0.9), (x, Y, 12.35), "stoneA", 2.25)
        for face in (-1, 1):
            y = Y + face * 1.75
            stamp(m, PAW, (x, y, 8.0), 0.38, "crack", face=face)
            if face > 0:
                stamp(m, SHELL, (x, Y + 1.6, 3.6), 0.34, "crack")
        # moss creeping up the foot and round one course
        blk(m, (4.0, 4.4, 0.35), (x, Y, 1.55), "moss", 2.2, skip="b")
        blk(m, (1.3, 0.5, 2.0), (x + s * 1.2, Y + 1.85, 2.5), "moss", 1.3)
        blk(m, (0.8, 0.5, 1.1), (x + s * 0.2, Y + 1.85, 2.0), "drip", 0.8)
        blk(m, (0.5, 1.4, 2.6), (x + s * 1.8, Y + 0.6, 2.8), "moss", 1.4)
        blk(m, (3.6, 3.7, 0.35), (x, Y, 5.6), "moss", 1.85, skip="b")
    # lintel: blocks, then a framed sign face that nothing covers
    for n in range(7):
        x = -9.6 + n * 3.2
        blk(m, (3.2, 4.0, 4.4), (x, Y, 15), "stoneA" if n % 2 else "stoneB", 3.2, skip="t")
    blk(m, (17.0, 0.3, 3.0), (0, 37.0, 15), "signStone", 3.0, skip="k", shade=1)  # front face at y 37.15
    for z in (13.3, 16.7):
        blk(m, (17.8, 0.5, 0.4), (0, 37.15, z), "woodD", 4.4, skip="k")
    for s in (-1, 1):
        blk(m, (0.4, 0.5, 3.0), (s * 8.7, 37.15, 15), "woodD", 3.0, skip="ktb")
        for z in (13.3, 16.7):
            blk(m, (0.75, 0.65, 0.75), (s * 8.95, 37.2, z), "gold", skip="k")
        stamp(m, ["#.#.#", ".....", ".###.", "#####"], (s * 10.2, 37.1, 15), 0.28, "crack", face=1)
    stamp(m, FISHBONE, (-4, Y - 2.1, 15), 0.45, "crack", face=-1)
    stamp(m, PAW, (4, Y - 2.1, 15), 0.45, "crack", face=-1)
    blk(m, (22.6, 4.3, 0.5), (0, Y, 17.45), "moss", 3.2)
    for x, d in ((-10.6, 2.6), (-9.6, 1.4), (10.1, 1.9), (11.0, 3.2)):  # long drips stay outside the sign
        blk(m, (1.0, 0.5, d), (x, 37.15, 17.3 - d / 2), "moss", 1.0)
    for x, d in ((-7.6, 0.45), (-5.2, 0.3), (-1.8, 0.4), (3.4, 0.3), (6.8, 0.45)):  # short ones stop at the frame
        blk(m, (1.4, 0.5, d), (x, 37.1, 17.3 - d / 2), "drip", 1.4)
    for x, d in ((-10, 1.8), (-6, 0.9), (-2.4, 1.3), (5, 0.8), (9, 2.2)):
        blk(m, (1.6, 0.5, d), (x, 32.9, 17.2 - d / 2), "moss", 1.6)
    # vines: strings of leaves outside the sign and the walking space
    r = random.Random(12)
    for x, y, top, n in ((-11.5, 36.2, 16.6, 10), (11.4, 34.6, 16.6, 8), (-11.2, 33.4, 16.4, 6), (11.5, 36.3, 16.4, 5), (-6.7, 33.6, 12.8, 3), (6.9, 36.0, 12.8, 2), (-10.3, 37.1, 12.8, 5), (10.4, 37.1, 12.8, 3)):
        blk(m, (0.22, 0.22, n * 0.85), (x, y, top - n * 0.425), "fernA", skip="tb")
        for i in range(n):
            z = top - i * 0.85
            blk(m, (0.75, 0.75, 0.5), (x + r.uniform(-0.3, 0.3), y + r.uniform(-0.25, 0.25), z - 0.6), ("leafA", "leafC", "drip")[i % 3], rot=turn(r.uniform(0, 1.5)), skip="b")
    # lanterns on the outer side of each pillar
    for s in (-1, 1):
        blk(m, (2.0, 0.4, 0.4), (s * 11.3, 36.4, 10.6), "woodD")
        blk(m, (0.18, 0.18, 0.7), (s * 12.0, 36.4, 10.1), "metal", skip="tb")
        blk(m, (1.3, 1.3, 0.3), (s * 12.0, 36.4, 9.6), "woodD")
        blk(m, (0.95, 0.95, 1.2), (s * 12.0, 36.4, 8.85), "bulb", skip="t")
        blk(m, (1.3, 1.3, 0.3), (s * 12.0, 36.4, 8.1), "woodD")
    # dino skull on a little carved seat
    blk(m, (8.6, 3.8, 0.7), (0, Y, 18.0), "stoneB", 2.9, skip="b")
    blk(m, (4.4, 2.6, 1.1), (0, Y - 1.0, 18.85), "stoneA", 4.4, skip="b")  # set back, so the jaw shows from below
    skull(m, (0, Y - 0.1, 19.0))
    for s in (-1, 1):  # round stones at the lintel ends
        blk(m, (2.2, 3.2, 1.3), (s * 9.9, Y, 18.3), "stoneA", 2.2, skip="b")
        blk(m, (1.2, 1.2, 1.0), (s * 9.9, Y, 19.45), "amberGem", skip="b", rot=turn(0.78))
    g.export("Base_Arch", m)


# ------------------------------------------------------------------ fences
def build_fences(g):
    m = Mesh(g.kit, "Base_Fence")  # one post and the rails to the next, running along +X
    blk(m, (1.1, 1.1, 4.0), (0, 0, 2.0), "wood", 4, skip="bt")
    blk(m, (1.5, 1.5, 0.45), (0, 0, 4.2), "woodD", skip="b")
    for z, mat, lean in ((1.55, "woodL", 0.0), (3.1, "woodL", 0.02)):
        blk(m, (RAIL - 0.3, 0.45, 0.75), (RAIL / 2 + 0.15, 0, z), mat, 5, rot=turn(lean, "Y"), skip="lrb")
    g.export("Base_Fence", m)

    m = Mesh(g.kit, "Base_FencePost")  # ends a run
    blk(m, (1.35, 1.35, 4.4), (0, 0, 2.2), "wood", 4.4, skip="bt")
    blk(m, (1.8, 1.8, 0.45), (0, 0, 4.6), "woodD")
    blk(m, (0.9, 0.9, 0.5), (0, 0, 5.05), "woodL", skip="b")
    g.export("Base_FencePost", m)

    m = Mesh(g.kit, "Base_GatePost")  # the two sides of the open pen gateway, inner faces 10 apart when centred at 5.85
    blk(m, (2.0, 2.0, 0.8), (0, 0, 0.4), "stoneB", skip="b")
    blk(m, (1.6, 1.6, 6.2), (0, 0, 3.9), "woodD", 3.1, skip="bt")
    for z in (2.2, 5.4):
        blk(m, (1.7, 1.7, 0.45), (0, 0, z), "rope", skip="tb")
    blk(m, (1.7, 1.7, 0.4), (0, 0, 7.2), "wood")
    v = Vox(3)  # little skull cap
    v.box((-2, -2, 1), (2, 1, 4), "bone")
    v.box((-1, 2, 1), (1, 3, 2), "bone")
    v.box((-1, -1, 0), (1, 2, 0), "boneD")
    for s in (-1, 1):
        v.cells[s, 1, 3] = "dark"
        v.cells[s * 2, -1, 5] = v.cells[s * 3, -1, 5] = v.cells[s * 3, -1, 6] = "boneD"
        del v.cells[s * 2, 1, 4], v.cells[s * 2, -2, 4]
    emit(v, m, 0.42, (0, 0, 7.6))
    g.export("Base_GatePost", m)

    m = Mesh(g.kit, "Base_Flag")
    blk(m, (1.1, 1.1, 0.5), (0, 0, 0.25), "stoneB", skip="b")
    blk(m, (0.4, 0.4, 9.5), (0, 0, 5.0), "woodL", 4.75, skip="bt")
    blk(m, (0.75, 0.75, 0.75), (0, 0, 10.1), "gold")
    o = V((0.2, 0, 9.5))
    for i, mat in enumerate(("orange", "yellow", "orange")):  # stepped pennant
        a, b = i * 1.2, (i + 1) * 1.2
        ya, yb = math.sin(a * 1.7) * 0.3, math.sin(b * 1.7) * 0.3
        h, k = 2.6 - i * 0.75, 2.6 - (i + 1) * 0.75
        p = [o + V((a, ya, -1.3 - h / 2)), o + V((b, yb, -1.3 - k / 2)), o + V((b, yb, -1.3 + k / 2)), o + V((a, ya, -1.3 + h / 2))]
        p = [q + V((0, 0, 1.3)) for q in p]
        m.quad(p, mat, 1)
        m.quad([p[1], p[0], p[3], p[2]], mat, 1)
    g.export("Base_Flag", m)


def run(a, p, q):
    """Fence sections from p to q, with solid collision along the run."""
    p, q = V((*p, 0)), V((*q, 0))
    d = q - p
    n = max(1, round(d.length / RAIL))
    step = d.length / n
    assert 4.9 < step < 6.0, f"fence run of {d.length}: sections {step} apart"
    ang = math.degrees(math.atan2(d.y, d.x))
    for i in range(n):
        a.place("Base_Fence", p + d * (i / n), ang)
    a.solid((p + q) / 2 + V((0, 0, 2.5)), (d.length, 1.0, 5.0), ang)


def place_fences(a):
    e = FENCE_X
    for s in (-1, 1):
        run(a, (s * 11.2, FENCE_FRONT), (s * e, FENCE_FRONT))
        run(a, (s * e, FENCE_FRONT), (s * e, PEN_Y))
        run(a, (s * e, PEN_Y), (s * e, FENCE_BACK))
        run(a, (s * e, PEN_Y), (s * 6, PEN_Y))
        a.place("Base_FencePost", (s * 11.2, FENCE_FRONT, 0))
        a.place("Base_FencePost", (s * e, FENCE_FRONT, 0))
        a.place("Base_FencePost", (s * e, PEN_Y, 0))
        a.place("Base_FencePost", (s * e, FENCE_BACK, 0))
        a.place("Base_GatePost", (s * 6.0, PEN_Y, 0), 0)
        a.solid((s * 6.0, PEN_Y, 2.5), (1.7, 1.7, 5))
        a.solid((s * 9, 35, 6.5), (4, 4, 13))
        a.place("Base_Flag", (s * 24.4, 33.2, 0), 0 if s < 0 else 180)
    run(a, (-e, FENCE_BACK), (e, FENCE_BACK))


# ------------------------------------------------------------------ pads and game props
def pad(g, name, inlay, gem):
    m = Mesh(g.kit, name)
    blk(m, (14, 14, 0.35), (0, 0, 0.175), "stoneD", 3.5, skip="b")
    for i in range(4):  # checker of stone tiles
        for j in range(4):
            x, y = -4.5 + i * 3, -4.5 + j * 3
            blk(m, (3, 3, 0.35), (x, y, 0.525), "stoneB" if (i + j) % 2 else "stone", skip="b" + ("l" if i else "") + ("r" if i < 3 else "") + ("k" if j else "") + ("f" if j < 3 else ""))
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * 6.4, sy * 6.4
            blk(m, (1.8, 1.8, 0.9), (x, y, 0.45), "stoneW", skip="b")
            blk(m, (0.9, 0.9, 0.3), (x, y, 1.05), gem, skip="b", rot=turn(0.78))
    for q in range(4):  # inlays on each side of the pad
        rot = turn(q * math.pi / 2)
        for dx, dy, w, d in inlay:
            flat(m, w, d, rot @ V((dx, 6.4 + dy, 0.39)), "crack", rot)
    blk(m, (1.6, 0.9, 0.3), (-3.4, 7.3, 0.15), "moss", skip="b")
    blk(m, (0.9, 1.8, 0.3), (7.3, -2.6, 0.15), "moss", skip="b")
    g.export(name, m, size=14, top=PAD_TOP)


def build_pads(g):
    pad(g, "Base_EggPad", [(0, 0, 1.0, 0.8), (-0.65, 0.55, 0.3, 0.3), (0, 0.65, 0.3, 0.3), (0.65, 0.55, 0.3, 0.3)], "teal")
    pad(g, "Base_TrainingPad", [(x, x * 0.0, 0.28, 0.95) for x in (-0.6, 0, 0.6)], "red")


def build_pedestal(g):
    m = Mesh(g.kit, "IncubatorPedestal")
    blk(m, (7.6, 7.6, 0.7), (0, 0, 0.35), "stoneB", 3.8, skip="b")
    blk(m, (6.4, 6.4, 0.5), (0, 0, 0.95), "stoneA", 3.2, skip="b")
    blk(m, (5.0, 5.0, 0.9), (0, 0, 1.65), "stone", 2.5, skip="tb")
    for q in range(4):
        rot = turn(q * math.pi / 2)
        blk(m, (1.2, 1.2, 1.0), rot @ V((2.5, 2.5, 1.65)), "stoneW", rot=rot, skip="tb")  # corner columns
        for dx, dz, w, h in ((0, -0.12, 0.9, 0.4), (-0.6, 0.24, 0.28, 0.28), (0, 0.3, 0.28, 0.28), (0.6, 0.24, 0.28, 0.28)):
            blk(m, (w, 0.14, h), rot @ V((dx, 2.55, 1.65 + dz)), "crack", rot=rot, skip="k")
    blk(m, (6.6, 6.6, 0.6), (0, 0, 2.4), "stoneA", 3.3)
    blk(m, (4.4, 4.4, 0.3), (0, 0, 2.85), "strawD", 2.2, skip="b")  # nest floor, top at 3
    r = random.Random(3)
    for ring, (rad, z, n) in enumerate(((3.0, 2.95, 13), (2.75, 3.4, 11))):
        for i in range(n):
            ang = TAU * (i + ring * 0.5) / n
            rot = turn(ang + math.pi / 2 + r.uniform(-0.25, 0.25)) @ turn(r.uniform(-0.2, 0.2), "Y")
            blk(m, (1.75, 0.65, 0.55), (math.cos(ang) * rad, math.sin(ang) * rad, z + r.uniform(-0.08, 0.1)), ("straw", "rope", "strawD", "woodL")[(i + ring) % 4], rot=rot)
    for x, y in ((-3.1, 2.9), (2.7, -3.2), (3.2, 2.4)):
        blk(m, (1.2, 0.9, 0.3), (x, y, 0.85), "moss", skip="b")
    g.export("IncubatorPedestal", m, solids=[((0, 0, 1.5), (7, 7, 3), 0)], top=3.0)


def build_boulder(g):
    m = Mesh(g.kit, "TrainingBoulder")
    cell = 0.8
    v = Vox(6)
    v.ellipsoid((0, 0, 3.2), (4.1, 3.7, 4.3), lambda i, j, k: "boulderA" if wobble((i, j, k), 0.3, 2) > -0.05 else "boulderB", 0.22)
    v.cut(lambda i, j, k: k < 0)
    front = lambda i, k: max((j for (a, j, c) in v.cells if a == i and c == k), default=None)
    emit(v, m, cell, (0, 0, cell / 2))
    face = lambda i, k: max((j for (a, j, c) in v.cells if a == i and c == k), default=None)
    for i, k, steps in ((-3, 5, "rlrlr"), (2, 6, "lrlrlr"), (-1, 7, "lr")):  # thin zigzag cracks down the front
        x, z = i * cell, (k + 1) * cell
        for n, lean in enumerate(steps):
            col, row = round(x / cell), round((z - cell) / cell)
            j = face(col, row)
            if j is None:
                break
            nx, nz = x + (0.45 if lean == "r" else -0.35), z - cell
            y, w = (j + 0.5) * cell + 0.04, 0.2 - n * 0.025
            m.quad([(nx + w, y, nz), (nx - w, y, nz), (x - w, y, z), (x + w, y, z)], "crack", 0)
            x, z = nx, nz
    for s in (-1, 1):  # wooden braces strapped round the rock
        blk(m, (0.7, 0.7, 5.0), (s * 3.9, 0, 2.5), "wood", 2.5, skip="b")
        blk(m, (1.0, 1.0, 0.35), (s * 3.9, 0, 5.1), "woodD")
        m.beam((s * 5.2, 0, 0), (s * 3.9, 0, 3.4), 0.55, "woodD", 4)
        for z in (1.5, 4.1):
            blk(m, (0.95, 0.95, 0.4), (s * 3.9, 0, z), "rope", skip="tb")
    # target on the front
    y = max(j for (i, j, k) in v.cells if abs(i) <= 1 and 2 <= k <= 4) * cell + 0.55
    for n, (size, mat) in enumerate(((3.0, "red"), (2.2, "white"), (1.4, "red"), (0.6, "yellow"))):
        blk(m, (size, 0.28, size * 0.55), (0, y + n * 0.06, 2.9), mat, skip="k")
        blk(m, (size * 0.55, 0.3, size), (0, y + n * 0.06, 2.9), mat, skip="k")
    for x, yy, s in ((-3.4, 3.0, 1.0), (3.2, 3.2, 0.7), (-4.4, 2.0, 0.6), (4.6, -1.8, 0.9)):  # chips knocked off
        blk(m, (s, s, s * 0.8), (x, yy, s * 0.4), "boulderB", skip="b", rot=turn(x))
    g.export("TrainingBoulder", m, solids=[((0, 0, 3), (7, 5.6, 6), 0)])


# ------------------------------------------------------------------ dressing
def build_pond(g):
    m = Mesh(g.kit, "Base_Pond")
    for n, (w, d) in enumerate(((8, 5.4), (6, 7.2))):  # stepped round pool
        blk(m, (w, d, 0.25 + n * 0.01), (0, 0, 0.125 + n * 0.005), "water", 2.7, skip="b")
    r = random.Random(8)
    for i in range(15):
        a = TAU * i / 15
        s = r.uniform(1.3, 1.9)
        blk(m, (s, 1.1, r.uniform(0.6, 1.1)), (math.cos(a) * 4.5, math.sin(a) * 4.0, 0.4), "stone" if i % 3 else "stoneB", skip="b", rot=turn(a + math.pi / 2))
    for x, y in ((1.6, 1.4), (-2.1, -0.6), (0.6, -2.0)):
        blk(m, (1.3, 1.3, 0.14), (x, y, 0.33), "leafC", skip="b", rot=turn(x))
    blk(m, (0.6, 0.6, 0.35), (1.6, 1.4, 0.55), "pink", skip="b")
    for x, y in ((-0.4, 0.8), (-1.4, 1.9), (2.4, -0.9)):
        blk(m, (1.1, 0.25, 0.08), (x, y, 0.3), "waterL", skip="b")
    for x, y, h in ((-3.3, -3.0, 3.2), (-2.5, -3.5, 2.4), (-4.0, -2.3, 2.0)):  # reeds
        blk(m, (0.25, 0.25, h), (x, y, h / 2), "fernA", skip="b")
        blk(m, (0.5, 0.5, 0.9), (x, y, h - 0.2), "woodD")
    g.export("Base_Pond", m)


def build_trough(g):
    m = Mesh(g.kit, "Base_Trough")  # long side along Y
    for y in (-3.2, 3.2):
        blk(m, (3.0, 0.7, 1.8), (0, y, 0.9), "woodD", 3, skip="b")
    for s in (-1, 1):
        blk(m, (0.4, 6.4, 1.1), (s * 1.3, 0, 1.3), "wood", 3.2)
        blk(m, (0.6, 6.6, 0.25), (s * 1.3, 0, 1.95), "woodL", 3.3)
    blk(m, (2.2, 6.0, 0.4), (0, 0, 0.95), "woodD", 3)
    r = random.Random(4)
    for i in range(11):
        x, y = r.uniform(-0.7, 0.7), -2.5 + i * 0.5
        blk(m, (0.5, 1.3, 0.35), (x, y, 1.8 + r.uniform(-0.1, 0.4)), ("fernA", "fernB", "straw")[i % 3], rot=turn(r.uniform(-1, 1)) @ turn(r.uniform(-0.3, 0.3), "X"))
    for x, y, z, rz in ((-0.1, 5.4, 1.0, 0.15), (0.2, -5.4, 1.0, -0.2)):  # hay bales
        blk(m, (2.8, 2.2, 1.9), (x, y, z - 0.05), "straw", 2.2, rot=turn(rz), skip="b" if z < 2 else "")
        for dx in (-0.7, 0.7):
            blk(m, (0.25, 2.32, 2.02), V((x, y, z - 0.05)) + turn(rz) @ V((dx, 0, 0)), "woodD", rot=turn(rz), skip="b")
    g.export("Base_Trough", m)


def bone_stick(m, a, b, t=0.55):
    a, b = V(a), V(b)
    m.beam(a, b, t, "bone", 4)
    for p in (a, b):
        blk(m, (t * 1.8, t * 1.8, t * 1.3), p, "boneD")


def build_bones(g):
    m = Mesh(g.kit, "Base_Bones")
    blk(m, (7, 6, 0.2), (0, 0, 0.1), "dirtA", 3.5, skip="b", rot=turn(0.2))
    bone_stick(m, (-3.0, -2.0, 0.55), (2.2, 1.4, 0.55))
    bone_stick(m, (2.6, -2.2, 0.55), (-2.2, 1.0, 1.0), 0.45)
    bone_stick(m, (-3.2, 1.6, 0.4), (-0.6, 2.8, 0.4), 0.45)
    for n, x in enumerate((-1.4, 0, 1.4)):  # rib cage
        h = 2.8 - n * 0.3
        for s in (-1, 1):
            m.beam((x, s * 1.7, 0.2), (x, s * 1.5, h * 0.7), 0.42, "bone", 4)
            m.beam((x, s * 1.5, h * 0.7), (x, s * 0.3, h), 0.42, "bone", 4)
    m.beam((-2.0, 0, 2.85), (2.0, 0, 2.3), 0.6, "boneD", 4)
    v = Vox(7)
    v.box((-2, -1, 0), (2, 2, 3), "bone")
    v.box((-1, 3, 0), (1, 4, 1), "bone")
    for s in (-1, 1):
        v.cells[s, 2, 2] = "dark"
        del v.cells[s * 2, 2, 3], v.cells[s * 2, -1, 3]
    emit(v, m, 0.55, (3.2, 0.9, 0.45), turn(-0.5))
    g.export("Base_Bones", m)


def build_plants(g):
    m = Mesh(g.kit, "Base_Bush")
    v = Vox(11)
    v.ellipsoid((0, 0, 0.5), (1.7, 1.6, 1.5), lambda i, j, k: "leafC" if (i + j + k) % 3 == 0 else "leafA", 0.25)
    v.cut(lambda i, j, k: k < 0)
    emit(v, m, 1.3, (0, 0, 0.6))
    for x, y, z, c in ((1.3, 1.2, 2.3, "pink"), (-1.5, 0.3, 2.0, "white"), (0.1, -0.6, 2.9, "yellow")):
        blk(m, (0.55, 0.55, 0.45), (x, y, z), c)
    g.export("Base_Bush", m)

    m = Mesh(g.kit, "Base_Flowers")
    for x, y, c, h in ((0, 0, "pink", 1.1), (1.5, 0.7, "white", 0.8), (-1.2, 1.1, "yellow", 0.9), (-0.6, -1.4, "purple", 0.8)):
        flower(m, x, y, c, h)
    tuft(m, 0.9, -0.8, 0.8)
    g.export("Base_Flowers", m)

    m = Mesh(g.kit, "Base_Fern")  # tall prehistoric fern
    blk(m, (0.8, 0.8, 2.0), (0, 0, 1.0), "bark", skip="b")
    for i in range(6):
        a = TAU * i / 6
        d = V((math.cos(a), math.sin(a), 0))
        pts = [V((0, 0, 1.9)), d * 1.3 + V((0, 0, 3.4)), d * 2.5 + V((0, 0, 3.3)), d * 3.4 + V((0, 0, 2.3))]
        for n, (p, q) in enumerate(zip(pts, pts[1:])):
            e = q - p
            blk(m, (e.length + 0.2, 1.3 - n * 0.35, 0.3), (p + q) / 2, "fernA" if i % 2 else "fernB", rot=turn(a) @ turn(-math.atan2(e.z, math.hypot(e.x, e.y)), "Y"), skip="l")
    g.export("Base_Fern", m)

    m = Mesh(g.kit, "Base_Rocks")
    for (x, y, sx, sy, sz, a, mat) in ((0, 0, 4.0, 3.0, 2.6, 0.2, "boulderA"), (2.8, -0.4, 2.4, 2.4, 1.7, -0.3, "boulderB"), (-2.7, 0.5, 2.2, 2.0, 1.2, 0.6, "boulderB")):
        blk(m, (sx, sy, sz), (x, y, sz / 2), mat, 2.0, rot=turn(a), skip="b")
        blk(m, (sx * 0.65, sy * 0.65, 0.6), (x - 0.2, y, sz + 0.3), mat, 2.0, rot=turn(a + 0.3), skip="b")
    blk(m, (1.8, 1.4, 0.3), (-0.3, 0, 3.35), "moss", skip="b")
    for x, y, h in ((1.6, 1.8, 1.5), (-1.4, 1.9, 1.1)):  # amber crystals
        blk(m, (0.7, 0.7, h), (x, y, h / 2), "amberGem", skip="b", rot=turn(x) @ turn(0.25, "X"))
    g.export("Base_Rocks", m)


def place_dressing(a):
    a.place("Base_Ground")
    a.place("Base_Arch")
    a.place("Base_EggPad", (-PAD_X, PAD_Y, 0))
    a.place("Base_TrainingPad", (PAD_X, PAD_Y, 0))
    a.place("Base_Pond", (-21.2, -23, 0), 90)
    a.place("Base_Trough", (22.5, -10, 0))
    a.place("Base_Bones", (21.7, -30, 0), 20)
    a.place("Base_Rocks", (1, -32, 0), 0)
    a.solid((1, -32, 1.7), (8, 3, 3.4))
    a.solid((22.5, -10, 1.0), (3, 7, 2))
    for x, y, r, s in ((-22, -12, 20, 1.0), (-12, -32, 140, 0.9), (10.5, -32, 0, 1.0), (23.4, 4.6, 70, 0.85)):
        a.place("Base_Fern", (x, y, 0), r, s)
    for x, y, r, s in ((-23, 5.2, 0, 1.0), (-23.6, -33, 90, 1.1), (23.5, -20.5, 200, 0.9), (-23.6, 29, 120, 0.8), (23.6, 13.4, 10, 0.8), (-14, 33.2, 250, 0.6)):
        a.place("Base_Bush", (x, y, 0), r, s)
    for x, y, r in ((-23.5, 13, 0), (23.4, 30, 100), (-18, 32.6, 200), (18, 32.6, 40), (-18, 4.5, 150), (18, 4.5, 260)):
        a.place("Base_Flowers", (x, y, 0), r)


# ------------------------------------------------------------------ facts and checks
def facts(a):
    a.extra["sign"] = {"centre": [0, 37.2, 15], "width": 17, "height": 3}
    a.extra["pen"] = {"centre": [*FREE[0], 0], "size": list(FREE[1])}
    a.extra["eggPad"] = {"centre": [-PAD_X, PAD_Y, 0], "size": [14, 14], "top": PAD_TOP}
    a.extra["trainingPad"] = {"centre": [PAD_X, PAD_Y, 0], "size": [14, 14], "top": PAD_TOP}


def check(g, a):
    total = sum(g.assets[p["asset"]]["tris"] for p in a.places)
    props = g.assets["IncubatorPedestal"]["tris"] + g.assets["TrainingBoulder"]["tris"]
    for name, info in g.assets.items():
        print(f"  {name}: {info['tris']} triangles x {sum(p['asset'] == name for p in a.places)}")
    print(f"ONE BASE: {total} placed + {props} pedestal and boulder = {total + props}")
    assert total + props <= 12000, "over the triangle limit"
    (cx, cy), (w, h) = FREE
    for p in a.places:
        if p["asset"] == "Base_Ground":
            continue
        info, rot = g.assets[p["asset"]], turn(math.radians(p["rot"]))
        pts = [V(p["pos"]) + rot @ V((x, y, 0)) * p["scale"] for x in (info["low"][0], info["high"][0]) for y in (info["low"][1], info["high"][1])]
        lo = [min(q[i] for q in pts) for i in range(2)]
        hi = [max(q[i] for q in pts) for i in range(2)]
        if lo[0] < cx + w / 2 and hi[0] > cx - w / 2 and lo[1] < cy + h / 2 and hi[1] > cy - h / 2:
            raise AssertionError(f"{p['asset']} at {p['pos']} stands in the free pen floor")


# ------------------------------------------------------------------ previews (nothing below is exported)
def rex(v, a, b, belly, spike, horns=False):
    """Copy of the test piece's dino."""
    skin = lambda i, j, k: b if (j + (k // 3)) % 5 == 0 and k > 8 else a
    v.ellipsoid((0, 0, 9), (4.4, 6.2, 4.4), skin)
    v.ellipsoid((0, 5, 12), (3, 3.2, 3.6), skin)
    for n in range(7):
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
    for n, j in enumerate(range(8, -16, -3)):
        top = max((k for (i, jj, k) in v.cells if i == 0 and jj == j), default=None)
        if top is not None:
            v.box((0, j, top + 1), (0, j + 1, top + (1 if j < -8 else 2)), spike)


def dino(kit, name, a, b, belly, spike, cell=0.5, horns=False):
    v = Vox(5)
    rex(v, a, b, belly, spike, horns)
    m = Mesh(kit, name)
    v.emit(m, cell, (0, 0, cell / 2), tile=cell * 2, floor=0, vary=0.12)
    return m.build()


def previews(g, a, out, only):
    for root in g.roots.values():
        root.location.z = -500
        for child in root.children:
            child.hide_render = False
    for root in g.roots.values():
        for child in root.children:
            child.hide_render = True

    def show(name, pos, rot=0.0, scale=1.0):
        new = copy(g.roots[name], pos, rot, scale)
        for child in new.children:
            child.hide_render = False
        return new

    light_scene()
    kit = Kit("BasesPreview", {
        "rexA": ("leaf", "FF7A2F"), "rexB": ("leaf", "E55A1C"), "rexBelly": ("leaf", "FFE0A0"), "rexSpike": ("stud", "7D2EDB"),
        "triA": ("leaf", "3FB8F2"), "triB": ("leaf", "2495DC"), "triBelly": ("leaf", "D8F6FF"), "triSpike": ("stud", "FFC928"),
        "eggA": ("leaf", "FFF1CF"), "eggB": ("leaf", "4FD06A")})
    egg = Vox(4)
    egg.ellipsoid((0, 0, 4), (3.4, 3.4, 4.4), lambda i, j, k: "eggB" if wobble((i, j, k), 0.42, 8) > 0.17 else "eggA")
    m = Mesh(kit, "Egg")
    egg.emit(m, 0.72, (0, 0, 0.5), vary=0.12)
    egg_ob = m.build()
    egg_ob.location = (0, 0, -500)
    red = dino(kit, "Red", "rexA", "rexB", "rexBelly", "rexSpike", 0.5)
    blue = dino(kit, "Blue", "triA", "triB", "triBelly", "triSpike", 0.42, True)
    red.location, blue.location = (0, 0, -500), (0, 0, -500)

    for n, bx in enumerate((-56, 0, 56)):  # three bases as they stand in the hub
        off = V((bx, 0, 0))
        for p in a.places:
            show(p["asset"], off + V(p["pos"]), math.radians(p["rot"]), p["scale"])
        show("IncubatorPedestal", off + V((-PAD_X, PAD_Y, 0)))
        show("TrainingBoulder", off + V((PAD_X, PAD_Y, 0)))
        copy(egg_ob, off + V((-PAD_X, PAD_Y, 3.0)))
        copy(red, off + V((-6 + n, -16, 0)), math.radians(-35 + n * 30))
        copy(blue, off + V((8, -7 - n * 2, 0)), math.radians(40 - n * 20))
        for y, z in ((37.25, 15),):
            text("Zone Explorer's Base", 2.2, (bx, y, z), "FFF3D0", back=True, width=15.6)
    m = Mesh(kit, "HubFloor")
    lines = [([(-100, 52), (100, 52)], 14)] + [([(bx, 52), (bx, 34)], 11) for bx in (-56, 0, 56)]
    ground(m, -112, 112, -52, 96, path_field(lines), keep=lambda x, y: not (abs(x) < 84 and abs(y) < 36))
    m.build()
    m = Mesh(kit, "Backdrop")
    cliff(m, 56, 4, lambda i, j: 3 + (3 - j) + round(wobble((i // 3, j, 1), 0.9) * 2), pos=(-112, -68, 0))
    m.build()
    trees = []
    for n, (h, c) in enumerate(((30, 13), (24, 11))):
        t = Mesh(kit, f"Tree{n}")
        tree(t, h, c, seed=n + 2)
        trees.append(t.build())
        trees[-1].location = (0, 0, -500)
    for n, x in enumerate((-98, -70, -38, -8, 22, 52, 84, 104)):
        copy(trees[n % 2], (x, -62 - (n % 3) * 2, 14), n * 1.57, 0.9)
    dummy(kit, (3.5, 39, 0), math.pi)
    dummy(kit, (-8, 17, 0), 2.2)
    clouds(kit, [(-160, -300, 110, 2.6), (40, -340, 150, 3), (170, -260, 100, 2.2), (-230, 40, 120, 2.4), (230, -40, 130, 2.4)])

    views = {  # name: (camera, target, field of view)
        "front": ((9, 80, 6.5), (-1, 34, 14), 68),
        "props": ((3, 36, 8), (-9, 22, 2.5), 60),
        "boulder": ((6, 31, 8), (16, 21.5, 3), 60),
        "skull": ((13, 56, 17), (0, 35, 22), 46),
        "below": ((3, 50, 6), (0, 36, 20.5), 56),
        "sign": ((-3, 52, 6), (0, 36, 16), 62),
        "yard": ((3, 32, 9.5), (-1, -6, 1.5), 86),
        "pads": ((0, 40, 13), (0, 20, 2), 80),
        "pen": ((13, 6, 12), (-7, -24, 0), 82),
        "above": ((0, 46, 82), (0, -3, 0), 60),
        "three": ((-58, 98, 44), (4, 4, 2), 74),
    }
    for name, (pos, target, fov) in views.items():
        if not only or name in only:
            shot(os.path.join(out, name + ".png"), pos, target, fov, 1600, 900)
            print("rendered", name)


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    reset()
    g = Group("Bases", {**EXTRA, "amberBone": ("bone", "F5B94A"), "amberGem": ("crystal", "FFA51F")})
    a = g.area("Base")
    build_ground(g)
    build_arch(g)
    build_fences(g)
    build_pads(g)
    build_pedestal(g)
    build_boulder(g)
    build_pond(g)
    build_trough(g)
    build_bones(g)
    build_plants(g)
    place_dressing(a)
    place_fences(a)
    facts(a)
    check(g, a)
    g.save()
    if args:
        os.makedirs(args[0], exist_ok=True)
        previews(g, a, args[0], args[1:])


main()
