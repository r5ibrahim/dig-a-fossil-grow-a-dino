"""Stages 13 to 17, the grand finale: Molten Core, Sky Ruins, Void Rift, Starfall Expanse, Cosmic Nebula.

  bash tools/blender/style/run.sh tools/blender/style/stages_c.py                      all five, exported to assets/rebuild/StagesC
  bash tools/blender/style/run.sh tools/blender/style/stages_c.py 15 --views entry     preview of chosen stages, nothing in assets changes

  --views entry,inside,high,wall,row,lane,end   renders into --out (default: stagesc_renders in the temp folder)
  --export                                      write assets/rebuild/StagesC even with --views (only when all five are built)

Preview meteors, dummies, clouds and lettering are never exported.
"""
import math
import os
import random
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import (SIDES, TAU, V, Kit, Matrix, Mesh, Vox, bunting, clouds, copy, curve, light_scene, math, path_field, reset,  # noqa: E402
                 rope, shot, text, wobble)
from area import Group  # noqa: E402
from rocks import rock_ball  # noqa: E402
from stagekit import BANNER_Y, POLES_Y  # noqa: E402

COMMON_USE = ["gold", "metal", "white", "cream", "bulb", "dark", "bone", "boneD"]

PALETTE = {
    # 13 Molten Core
    "mc_plateA": ("metal", "862658"), "mc_plateB": ("rock", "AE2C34"), "mc_plateC": ("tile", "CC4224"),
    "mc_hot": ("crystal", "FFB61C"), "mc_lava": ("glow", "FF7A0E", "glow"), "mc_lavaY": ("glow", "FFD23A", "glow"),
    "mc_pathA": ("path", "FFCB72"), "mc_pathB": ("path", "F7AC52"), "mc_edge": ("metal", "63224A"),
    "mc_rockA": ("rock", "A93440"), "mc_rockB": ("rock", "83264E"), "mc_iron": ("metal", "8468A4"), "mc_brass": ("metal", "F0902C"),
    "mc_cloth": ("cloth", "E93A2C"),
    # 14 Sky Ruins
    "sk_marbleA": ("tile", "E8E0CA"), "sk_marbleB": ("tile", "BECDED"), "sk_blueA": ("tile", "62C6FF"), "sk_blueB": ("tile", "3FA9F5"),
    "sk_grassA": ("grass", "86E05A"), "sk_grassB": ("leaf", "55CC55"), "sk_rockA": ("rock", "D6BE9C"), "sk_rockB": ("rock", "B89CB4"),
    "sk_pathA": ("path", "FFE7A2"), "sk_pathB": ("path", "FFD672"), "sk_goldB": ("metal", "FFAE1C"), "sk_cloudB": ("plain", "CBE4FF"),
    "sk_cloth": ("cloth", "249CEC"),
    # 15 Void Rift: violet rock, torn open by mint-white rifts
    "vr_floorA": ("rock", "4C2496"), "vr_floorB": ("rock", "5E2CAA"), "vr_floorC": ("stud", "2E1466"), "vr_crack": ("glow", "4FF7DC", "glow"),
    "vr_pathA": ("path", "BEFBE8"), "vr_pathB": ("path", "8FEBD6"), "vr_edge": ("stud", "137C8A"),
    "vr_rockA": ("rock", "55269C"), "vr_rockB": ("rock", "3D1E84"), "vr_rim": ("crystal", "5FE8D2"), "vr_rift": ("crystal", "C6FFF0"),
    "vr_eye": ("glow", "6CFFF0", "glow"), "vr_stair": ("tile", "9FEFE0"), "vr_cloth": ("cloth", "8E2FD0"), "vr_cyan": ("cloth", "40D9C4"),
    # 16 Starfall Expanse
    "sf_blueA": ("tile", "3C50C8"), "sf_blueB": ("tile", "3565CC"), "sf_teal": ("tile", "1FB0BC"), "sf_pathA": ("path", "FFDC70"),
    "sf_pathB": ("path", "F9C44A"), "sf_edge": ("stud", "C27C1E"), "sf_rockA": ("rock", "4152B8"), "sf_rockB": ("rock", "2F74AE"),
    "sf_top": ("grass", "2FD0BC"), "sf_star": ("crystal", "FFC934"), "sf_glow": ("glow", "FFF08A", "glow"), "sf_dome": ("metal", "6CE6E0"),
    "sf_cloth": ("cloth", "2C57D8"),
    # 17 Cosmic Nebula
    "cn_pink": ("stud", "FF72C8"), "cn_violet": ("stud", "9C62FF"), "cn_cyan": ("stud", "45D6F4"), "cn_pathA": ("path", "FFF2BC"),
    "cn_pathB": ("path", "FFE28E"), "cn_edge": ("stud", "6A30BC"), "cn_cloudP": ("leaf", "FF7ACB"), "cn_cloudV": ("leaf", "8E58F4"),
    "cn_cloudC": ("leaf", "4CCBF5"), "cn_cloudL": ("leaf", "FFC0EE"), "cn_planet": ("crystal", "FF9A48"), "cn_ring": ("tile", "C8B2FF"),
    "cn_space": ("plain", "3B22A0"), "cn_galP": ("crystal", "F46BE0"), "cn_galC": ("crystal", "5FD8FF"), "cn_glow": ("glow", "FFF2FF", "glow"),
    "cn_goldL": ("crystal", "FFE46A"), "cn_cloth": ("cloth", "EE40B4"),
}

PREVIEW = {
    "rockA": ("rock", "6F6280"), "rockB": ("rock", "5E5270"), "rockRim": ("rock", "9D8DB0"),
    "skin": ("plain", "FFD23E"), "shirt": ("plain", "2F7DE0"), "pants": ("plain", "3FA64B"), "cloud": ("plain", "FFFFFF"),
    "pit13": ("glow", "FF8412", "glow"), "pit14": ("glow", "FFD23E", "glow"), "pit15": ("glow", "FF5CF0", "glow"),
    "pit16": ("glow", "6CF0FF", "glow"), "pit17": ("glow", "FFF08A", "glow"), "void": ("stud", "8C97B8"),
}

TRAILS = {
    13: [(0, -68), (0, -52), (14, -32), (-12, -8), (10, 16), (-16, 36), (0, 60)],
    14: [(0, -68), (0, -50), (-18, -26), (-8, 0), (18, 18), (10, 40), (0, 60)],
    15: [(0, -68), (2, -52), (-20, -36), (6, -18), (-10, 4), (20, 24), (-6, 44), (0, 60)],
    16: [(0, -68), (-2, -48), (16, -22), (20, 6), (-6, 24), (-18, 42), (0, 60)],
    17: [(0, -68), (0, -50), (18, -30), (0, -8), (-18, 14), (0, 36), (0, 60)],
}


# ------------------------------------------------------------------ general helpers
def quad_up(m, x, y, sx, sy, z, mat, shade=1, rect=(0, 0, 1, 1)):
    m.quad([(x, y, z), (x + sx, y, z), (x + sx, y + sy, z), (x, y + sy, z)], mat, shade, rect)


FLAT = 0.45


def floor_tiles(m, kind, x0=-60, x1=60, y0=-68, y1=60):
    """kind(x, y) -> (material, height, shade) for each 2-stud cell. Equal cells merge into 4-stud tiles; steps get sides.
    Heights are flattened: the game's floor is at 0, so anything much higher would swallow the players' feet."""
    cells = {}
    for i in range(x0 // 2, x1 // 2):
        for j in range(y0 // 2, y1 // 2):
            mat, h, shade = kind(2 * i + 1, 2 * j + 1)
            cells[i, j] = mat, round(h * FLAT, 3), shade
    done = set()
    for (i, j), c in cells.items():
        if (i, j) not in done and i % 2 == 0 and j % 2 == 0 and all(cells.get((i + a, j + b)) == c for a in (0, 1) for b in (0, 1)):
            quad_up(m, 2 * i, 2 * j, 4, 4, c[1], c[0], c[2])
            done.update((i + a, j + b) for a in (0, 1) for b in (0, 1))
    for (i, j), (mat, h, shade) in cells.items():
        x, y = 2 * i, 2 * j
        if (i, j) not in done:
            a, b = i % 2, j % 2
            quad_up(m, x, y, 2, 2, h, mat, shade, (a / 2, b / 2, a / 2 + 0.5, b / 2 + 0.5))
        for di, dj, p, q in ((1, 0, (2, 0), (2, 2)), (-1, 0, (0, 2), (0, 0)), (0, 1, (2, 2), (0, 2)), (0, -1, (0, 0), (2, 0))):
            other = cells.get((i + di, j + dj))
            low = other[1] if other else min(h, 0.0)
            if h - low > 0.03:
                m.quad([(x + p[0], y + p[1], low), (x + q[0], y + q[1], low), (x + q[0], y + q[1], h), (x + p[0], y + p[1], h)],
                       mat, 0, (0, 0, 0.5, 0.15))


def trail_cell(field, x, y, paths, edge, h):
    """The winding trail with its raised jagged border, or None beside it."""
    d, jag = field(x, y), 1.1 * wobble((x, y, 0), 0.37, 5.0)
    if d < jag - 0.4:
        return paths[(math.floor(x / 4) + math.floor(y / 4)) % 2], h, 1
    if d < jag + 2.0:
        return edge, h + 0.35, 0 if wobble((x, y, 0), 0.8) < 0 else 1
    return None


def strip(m, a, b, width, mat, z, shade=1):
    """Flat line on the floor from a to b."""
    ax, ay, bx, by = *a, *b
    d = math.hypot(bx - ax, by - ay) or 1
    nx, ny = -(by - ay) / d * width / 2, (bx - ax) / d * width / 2
    m.quad([(ax - nx, ay - ny, z), (bx - nx, by - ny, z), (bx + nx, by + ny, z), (ax + nx, ay + ny, z)], mat, shade, (0, 0, 1, 0.25))


def vemit(v, m, cell, pos=(0, 0, 0), side=0, vary=0.25, floor=None, tile=None, rot=None):
    """Like Vox.emit. side: -1 or 1 also drops faces that point away from the lane beyond the wall line (nobody sees them)."""
    o, has = V(pos), v.cells
    per = max(1, round((tile or cell) / cell))
    rm = rot or Matrix.Identity(3)
    for (i, j, k), mat in has.items():
        for n, a, b in SIDES:
            if (i + n[0], j + n[1], k + n[2]) in has or (floor is not None and n[2] < 0 and k <= floor):
                continue
            if side and n[0] == side and side * (o.x + (i + 0.5 * side) * cell) > 61:
                continue
            front = (i + n[0], j + n[1], k + n[2])
            near = sum((front[0] + a[0] * s + b[0] * t, front[1] + a[1] * s + b[1] * t, front[2] + a[2] * s + b[2] * t) in has
                       for s, t in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            tone = 1 + (0.45 if n[2] > 0 else -0.8 if n[2] < 0 else 0) - near * 0.55 + wobble((i, j, k), 0.31, v.seed + 40) * vary * 3
            c = V((i, j, k)) + V(n) * 0.5
            p = [o + rm @ ((c + V(a) * s + V(b) * t) * cell) for s, t in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5))]
            u = (i * abs(a[0]) + j * abs(a[1]) + k * abs(a[2])) % per
            w = (i * abs(b[0]) + j * abs(b[1]) + k * abs(b[2])) % per
            m.quad(p, mat, max(0, min(2, round(tone))), (u / per, w / per, (u + 1) / per, (w + 1) / per))


def wall_cells(v, side, cell, test, depth=24, y0=-68, y1=60, height=48):
    """Fills a Vox on a world grid beside the lane. test(out, y, z) gets the block centre (out: studs beyond the wall face)
    and returns a material or None."""
    for n in range(int(depth // cell)):
        x = side * (60 + (n + 0.5) * cell)
        i = math.floor(x / cell)
        for j in range(math.floor(y0 / cell), math.ceil(y1 / cell)):
            y = (j + 0.5) * cell
            if not y0 < y < y1:
                continue
            for k in range(int(height // cell)):
                mat = test((n + 0.5) * cell, y, (k + 0.5) * cell)
                if mat:
                    v.cells[i, j, k] = mat


def emit_wall(v, m, side, cell, vary=0.22):
    vemit(v, m, cell, (cell / 2,) * 3, side=side, vary=vary, floor=0)


def apron(m, side, mat, width=24):
    """Ground just beyond the lane, so no void shows at the wall foot."""
    m.box((width, 128, 1), (side * (60 + width / 2), -4, -0.5), mat, 4, skip="bfkrl")


def chain(m, a, b, sag, mat, size=2.6):
    """Hanging chain of hollow links, turned by turns."""
    a, b = V(a), V(b)
    pts = [a.lerp(b, t / 60) - V((0, 0, sag * 4 * (t / 60) * (1 - t / 60))) for t in range(61)]
    length = sum((q - p).length for p, q in zip(pts, pts[1:]))
    n = max(2, round(length / (size * 0.78)))
    step, walked, want, centres = length / n, 0.0, 0.5 * length / n, []
    for p, q in zip(pts, pts[1:]):
        d = (q - p).length
        while walked + d >= want and len(centres) < n:
            centres.append((p.lerp(q, (want - walked) / d), (q - p).normalized()))
            want += step
        walked += d
    for k, (c, d) in enumerate(centres):
        turn = d.to_track_quat("Z", "Y").to_matrix() @ Matrix.Rotation((k % 2) * math.pi / 2, 3, "Z")
        w, t = size * 0.66, size * 0.2
        for s in (-1, 1):
            m.box((t, t * 1.3, size), c + turn @ V((s * w / 2, 0, 0)), mat, 4, turn)
            m.box((w - t, t * 1.3, t), c + turn @ V((0, 0, s * (size - t) / 2)), mat, 4, turn)


def star_shape(r_out, r_in, points=5):
    """Inside test for a star in a plane."""
    poly = [((r_out if n % 2 == 0 else r_in) * math.sin(math.pi * n / points), (r_out if n % 2 == 0 else r_in) * math.cos(math.pi * n / points))
            for n in range(points * 2)]

    def inside(x, y):
        hit = False
        for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
            if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
                hit = not hit
        return hit
    return inside


def rex(v, a, b, belly, spike, mouth):
    """A chunky two-legged dino in cells, facing +Y (copied from the test piece, in one colour family)."""
    skin = lambda i, j, k: a if wobble((i, j, k), 0.24, 2.0) > -0.1 else b
    v.ellipsoid((0, 0, 9), (4.4, 6.2, 4.4), skin)
    v.ellipsoid((0, 5, 12), (3, 3.2, 3.6), skin)
    for n in range(7):
        v.ellipsoid((0, -5 - n * 1.8, 9 + n * 0.45), (3.4 - n * 0.42, 2, 3.2 - n * 0.4), skin)
    for s in (-1, 1):
        v.ellipsoid((s * 4, -1, 6.4), (1.8, 3, 3.4), skin)
        v.box((s * 4 - 1, -1, 1), (s * 4 + 1, 1, 4), a)
        v.box((s * 4 - 1, -1, 0), (s * 4 + 1, 3, 0), b)
        for t in (-1, 1):
            v.cells[s * 4 + t, 4, 0] = "white"
        v.box((s * 4 + (s < 0), 5, 8), (s * 4 + (s < 0), 7, 8), a)
        v.cells[s * 4 + (s < 0), 8, 8] = "white"
    v.paint(lambda i, j, k: abs(i) <= 2 and j > -4 and k <= 8 and (i, j, k - 1) not in v.cells, belly)
    v.paint(lambda i, j, k: abs(i) <= 2 and (i, j + 1, k) not in v.cells and 5 < k < 13 and j > 2, belly)
    v.box((-3, 5, 14), (3, 11, 18), a)
    v.box((-3, 12, 14), (3, 15, 16), a)
    v.box((-2, 6, 11), (2, 14, 11), belly)
    v.box((-2, 6, 12), (2, 9, 13), mouth)
    for j in range(10, 16, 2):
        for s in (-3, 3):
            v.cells[s, j, 13] = "white"
    v.cells[-1, 15, 13] = v.cells[1, 15, 13] = "white"
    for s in (-3, 3):
        v.box((s, 10, 16), (s, 11, 17), "white")
        v.cells[s, 11, 16] = v.cells[s, 11, 17] = "dark"
        v.box((s, 9, 19), (s, 11, 19), spike)
        v.cells[s // 3, 15, 16] = "dark"
        v.box((s, 6, 19), (s, 7, 20), spike)
    for j in range(8, -16, -3):
        top = max((k for (i, jj, k) in v.cells if i == 0 and jj == j), default=None)
        if top is not None:
            v.box((0, j, top + 1), (0, j + 1, top + (1 if j < -8 else 2)), spike)


# ------------------------------------------------------------------ shared stage frame
class Stage:
    def __init__(self, g, n):
        self.g, self.n, self.tag = g, n, f"Stage{n}"
        self.a = g.area(self.tag)
        self.trail = curve(TRAILS[n])
        self.field = path_field([(self.trail, 12)])
        self.a.extra["trail"] = [[round(x, 1), round(y, 1)] for x, y in self.trail]

    def mesh(self, name):
        return Mesh(self.g.kit, f"{self.tag}_{name}")

    def export(self, m, place=True, solids=()):
        self.g.export(m.name, m, solids=solids)
        if place:
            self.a.place(m.name)
        return m.name

    def put(self, name, pos, rot=0.0, scale=1.0):
        self.a.place(f"{self.tag}_{name}", pos, rot, scale)

    def walls_solid(self):
        for s in (-1, 1):
            self.a.solid((s * 72, -4, 20), (24, 128, 40))


def flag(m, y, colour, trim, teeth):
    """Banner cloth, 60 wide, top at 30.6, with its own bottom edge."""
    depth = {
        "flame": lambda i, u: (0, 2.6, 0.4, 3.6, 0.9, 1.8)[i % 6],
        "scallop": lambda i, u: 2.3 * math.sin(math.pi * (i % 6) / 6),
        "torn": lambda i, u: max(0.0, 1.7 + 2.6 * wobble((i, 3, 1), 0.83, 6.0) + (i % 3 == 0) * 1.4),
        "swallow": lambda i, u: 3.4 * abs((i % 12) / 6 - 1),
        "wave": lambda i, u: 1.6 + 1.5 * math.sin(u * TAU * 3),
    }[teeth]
    cols = 48
    ys = lambda u: y + math.sin(u * TAU * 1.5) * 0.35
    edges = (30.6, 29.0, 24.6, 20.2, 18.6)
    for i in range(cols):
        a, b = i / cols, (i + 1) / cols
        xa, xb = (a - 0.5) * 60, (b - 0.5) * 60
        rows = [(edges[n + 1], edges[n + 1], edges[n], edges[n], trim if n in (0, 3) else colour) for n in range(4)]
        rows.append((18.6 - depth(i, a), 18.6 - depth(i + 1, b), 18.6, 18.6, trim))
        for za, zb, ta, tb, mat in rows:
            p = [(xa, ys(a), za), (xb, ys(b), zb), (xb, ys(b), tb), (xa, ys(a), ta)]
            m.quad(p, mat, 1)
            m.quad([p[1], p[0], p[3], p[2]], mat, 1)


def banner(st, colour, trim, teeth, post, bar, emblem, flags):
    m, y = st.mesh("Banner"), BANNER_Y
    for s in (-1, 1):
        post(m, s * 34, y, s)
        bunting(m, (s * 34, y, 31), (s * 60, y, 27), 3, flags, segs=8)
        st.a.solid((s * 34, y, 16), (3, 3, 32))
    m.box((70, 1.4, 1.4), (0, y, 31), bar, 4)
    flag(m, y - 0.9, colour, trim, teeth)
    v = Vox(1)
    emblem(v)
    vemit(v, m, 0.95, (-22, y - 1.8, 24.4), vary=0)
    st.export(m)


def poles(st, post, flags, wire="dark"):
    m = st.mesh("Poles")
    for s in (-1, 1):
        for n, y in enumerate(POLES_Y):
            post(m, s, y, n)
            st.a.solid((s * 57, y, 10), (1.6, 1.6, 20))
            if n < 3:
                rope(m, (s * 57, y, 19.6), (s * 57, y + 28, 19.6), 2.2, wire, segs=6)
                bunting(m, (s * 56, y, 18.4), (s * 56, y + 28, 18.4), 3, flags, segs=9)
    st.export(m)


def emblem_cells(v, pick):
    """pick(i, k) -> material, (material, raised) or None, for i, k in -5..5."""
    for i in range(-5, 6):
        for k in range(-5, 6):
            got = pick(i, k)
            if not got:
                continue
            mat, up = got if isinstance(got, tuple) else (got, False)
            v.cells[i, 0, k] = mat
            if up:
                v.cells[i, -1, k] = mat


# ------------------------------------------------------------------ 13 Molten Core
def stage13(g):
    st = Stage(g, 13)
    rnd = random.Random(13)

    seeds = [(x + rnd.uniform(-4.5, 4.5), y + rnd.uniform(-4.5, 4.5)) for x in range(-77, 78, 22) for y in range(-88, 89, 22)]
    plate_mats = ("mc_plateA", "mc_plateB", "mc_plateA", "mc_plateC", "mc_plateB")

    def kind(x, y):
        t = trail_cell(st.field, x, y, ("mc_pathA", "mc_pathB"), "mc_edge", 0.6)
        if t:
            return t
        near = sorted((math.hypot(x - a, y - b), n) for n, (a, b) in enumerate(seeds))[:3]
        gap = near[1][0] - near[0][0]
        if near[2][0] - near[0][0] < 2.6:
            return "mc_lava", 0.05, 1
        if gap < 2.8:
            return "mc_hot", 0.05, 2
        n = near[0][1]
        return plate_mats[(n * 7 + n // 9) % 5], 0.6, 2 if gap > 6 else 1

    m = st.mesh("Floor")
    floor_tiles(m, kind)
    st.export(m)

    pillars = (-56, -24, 8, 40)
    falls = {-1: (-40, 24), 1: (-8, 52)}
    gears = {-1: (-8, 48), 1: (-40, 24)}
    for s, letter in ((-1, "L"), (1, "R")):
        m = st.mesh(f"Wall{letter}")
        v = Vox(13 + s)
        near_fall = lambda y, s=s: min(abs(y - f) for f in falls[s])

        def test(out, y, z, s=s):
            f = near_fall(y)
            top = (25 if out < 8 else 31 if out < 16 else 37) + 6.5 * wobble((y, out * 2, s), 0.09, 4.0)
            if z > top:
                return None
            if out < 4 and f >= 10 and wobble((y, z, s), 0.13, 8.0) < -0.05:
                return None
            streak = wobble((y * 1.6, z * 0.22, s * 3), 0.16, 2.0)
            if f < 10 and out < 12:
                return "mc_rockB"
            if streak > 0.27 or (z < 5 and streak > -0.05):
                return "mc_hot"
            return "mc_rockA" if wobble((y, z * 2.4, out), 0.11, 1.0) > -0.02 else "mc_rockB"

        wall_cells(v, s, 4.0, test, height=48)
        emit_wall(v, m, s, 4.0)
        for f in falls[s]:  # lava fall: a broad hot sheet pouring from an iron spout, glowing threads, a pool
            m.box((1.4, 12, 29), (s * 59.7, f, 14.5), "mc_hot", 4)
            for dy, w, lo, up in ((-4.4, 1.0, 0, 29), (0.2, 2.0, 5, 29), (4.2, 0.8, 0, 21), (-1.8, 0.6, 0, 12), (2.6, 0.6, 16, 29)):
                m.box((0.4, w, up - lo), (s * 58.9, f + dy, (up + lo) / 2), "mc_lavaY" if w > 1.5 else "mc_lava", 4)
            for dy in (-7, 7):  # dark rock banks either side of the sheet
                for z, h, d in ((4, 8, 3.0), (13, 10, 2.2), (23, 10, 1.6)):
                    m.box((d, 2.6, h), (s * (60.4 - d / 2), f + dy, z), "mc_plateA", 2.6)
            m.box((7, 18, 3), (s * 62, f, 30.5), "mc_iron", 3)
            m.box((8, 19, 1), (s * 62, f, 32.4), "mc_brass", 4)
            for dy in (-6, -2, 2, 6):
                m.box((1.8, 2, 3.4), (s * 58.6, f + dy, 29.6), "mc_brass", 2)
            m.box((8, 16, 0.8), (s * 59, f, 0.8), "mc_hot", 3)
            m.box((2.6, 8, 0.4), (s * 56.6, f + 0.6, 1.3), "mc_lava", 3)
            for _ in range(9):
                q = rnd.uniform(1.2, 2.6)
                m.box((q, q, q), (s * rnd.uniform(54.6, 58.4), f + rnd.uniform(-9, 9), q * 0.3), rnd.choice(("mc_rockB", "mc_plateA", "mc_hot")), 2,
                      Matrix.Rotation(rnd.uniform(0, 1.5), 3, "Z"))
        for _ in range(9):  # crags of hot crystal along the crest
            y, out = rnd.uniform(-62, 54), rnd.uniform(12, 22)
            h = rnd.uniform(5, 11)
            turn = Matrix.Rotation(rnd.uniform(-0.3, 0.3), 3, "X") @ Matrix.Rotation(-s * rnd.uniform(0.05, 0.4), 3, "Y")
            m.box((3.2, 3.2, h), (s * (60 + out), y, 35 + h / 2), rnd.choice(("mc_rockB", "mc_hot", "mc_plateA")), 4, turn)
        st.export(m)
    st.walls_solid()

    # forge pillar with a rib that curves over the lane (local: wall face at x = 0, lane towards -x)
    m = st.mesh("Pillar")
    m.box((7, 12, 5), (1.4, 0, 2.5), "mc_iron", 4)
    m.box((7.4, 12.4, 1), (1.4, 0, 5.4), "mc_brass", 4)
    m.box((6, 9, 32), (2, 0, 22), "mc_plateA", 4)
    for z in (9.5, 23.5, 34):
        m.box((7, 10.4, 1.6), (2, 0, z), "mc_iron", 4)
        for y in (-3.6, 0, 3.6):
            m.box((0.6, 0.9, 0.9), (-1.7, y, z), "mc_brass", 2)
    m.box((1, 6.6, 9), (-1.3, 0, 16.5), "mc_brass", 3)
    m.box((0.5, 4.4, 6.6), (-1.9, 0, 16.2), "mc_lavaY", 3)
    for y in (-1.5, 0, 1.5):
        m.box((0.5, 0.45, 6.6), (-2.3, y, 16.2), "mc_iron", 4)
    m.box((0.5, 4.4, 0.45), (-2.3, 0, 16.4), "mc_iron", 4)
    for y in (-3, 3):  # pipes
        m.box((1.2, 1.2, 26), (-1.5, y * 1.35, 19), "mc_brass", 4)
    m.box((8, 11, 3), (2, 0, 39.5), "mc_iron", 4)
    m.box((6, 8, 2), (2, 0, 42), "mc_brass", 4)
    pts = [V((1.5 - 19 * (1 - math.cos(a)), 0, 42 + 17 * math.sin(a))) for a in (math.radians(78 * n / 7) for n in range(8))]
    for n, (p, q) in enumerate(zip(pts, pts[1:])):
        d = (q - p).normalized()
        turn = d.to_track_quat("Z", "Y").to_matrix()
        thick = 3.6 - n * 0.28
        m.box((thick, thick, (q - p).length + 0.8), (p + q) / 2, "mc_plateA" if n % 2 else "mc_iron", 4, turn)
        m.box((thick + 0.7, thick + 0.7, 0.9), q, "mc_brass", 4, turn)
    tip = pts[-1]
    m.box((3, 3, 3), tip + V((-1.2, 0, -0.2)), "mc_brass", 3)
    m.box((1.6, 1.6, 2.4), tip + V((-1.2, 0, -2.6)), "mc_lava", 2)
    st.export(m, place=False)
    for s in (-1, 1):
        for y in pillars:
            st.put("Pillar", (s * 60, y, 0), 0 if s > 0 else 180)
            st.a.solid((s * 59.5, y, 8), (6, 12, 16))

    # gear wheel, flat against the wall
    m = st.mesh("Gear")
    v = Vox(4)
    big = 7.4
    for j in range(-10, 11):
        for k in range(-10, 11):
            r, a = math.hypot(j, k), math.atan2(k, j)
            tooth = r <= big + 2 and (a * 12 / TAU) % 1 < 0.5
            spoke = any(abs(j * math.sin(t) - k * math.cos(t)) < 0.9 for t in (0, TAU / 6, TAU / 3))
            if r <= big and r > big - 2.4:
                v.cells[0, j, k] = "mc_brass" if r < big - 1.2 else "mc_iron"
            elif big < r and tooth:
                v.cells[0, j, k] = "mc_iron"
            elif r <= big and (spoke or r <= 3.2):
                v.cells[0, j, k] = "mc_iron" if r > 3.2 else "mc_brass"
                if r <= 2.4:
                    v.cells[-1, j, k] = "mc_plateA"
    for j, k in ((0, 0), (1, 0), (0, 1), (-1, 0), (0, -1)):
        v.cells[-2, j, k] = "mc_lavaY"
    vemit(v, m, 1.45, vary=0.15)
    st.export(m, place=False)
    for s in (-1, 1):
        for n, y in enumerate(gears[s]):
            st.put("Gear", (s * 59.2, y, 21), 0 if s > 0 else 180)
            if n == 0:
                st.put("Gear", (s * 59.6, y + 10.5, 33), 0 if s > 0 else 180, 0.55)

    m = st.mesh("Chain")
    chain(m, (0, -16, 0), (0, 16, 0), 7.5, "mc_iron", 4.0)
    st.export(m, place=False)
    for s in (-1, 1):
        for y in (-40, -8, 24):
            st.put("Chain", (s * 56.8, y, 38.5))

    # planet ring arching over the lane
    m = st.mesh("Ring")
    for rx, rz, thick, mat in ((60.5, 25, 2.2, "mc_iron"), (57, 21.5, 0.9, "mc_brass")):
        pts = [V((rx * math.cos(math.pi * n / 34), 0, 36 + rz * math.sin(math.pi * n / 34))) for n in range(35)]
        for n, (p, q) in enumerate(zip(pts, pts[1:])):
            turn = (q - p).to_track_quat("Z", "Y").to_matrix()
            m.box((thick, thick, (q - p).length + 0.5), (p + q) / 2, mat, 4, turn)
    for n in range(1, 34, 2):
        a = math.pi * n / 34
        p, q = V((60.5 * math.cos(a), 0, 36 + 25 * math.sin(a))), V((57 * math.cos(a), 0, 36 + 21.5 * math.sin(a)))
        m.beam(p, q, 0.7, "mc_iron")
        if n % 4 == 1:
            turn = (p - q).to_track_quat("Z", "Y").to_matrix()
            m.box((3.4, 3.4, 2), p, "mc_brass", 3.4, turn)
            m.box((1.4, 1.4, 1.6), p.lerp(q, -0.45), "mc_lavaY", 2, turn)
    st.export(m, place=False)
    for y in (-14, 30):
        st.put("Ring", (0, y, 0))

    # floating ember blocks
    m = st.mesh("Embers")
    for (x, y, z), size in (((0.5, 4.6, 3), 1.6), ((-0.4, -4.2, -2.6), 1.2)):  # loose crumbs
        m.box((size,) * 3, (x, y, z), "mc_hot", 4, Matrix.Rotation(y, 3, "Z"))
    for (x, y, z), size in (((0, 0, 0), 3.6), ((-0.4, -3.2, 4.2), 1.9)):
        turn = Matrix.Rotation(y * 0.3 + 0.4, 3, "Z") @ Matrix.Rotation(z * 0.2, 3, "X")
        h = size / 2
        m.box((size * 0.72,) * 3, (x, y, z), "mc_lava", 4, turn)
        for a in (-1, 1):
            for b in (-1, 1):
                for axis in range(3):
                    off, dims = [a * h, b * h, b * h], [0.45, 0.45, 0.45]
                    off[axis], dims[axis] = 0, size + 0.45
                    off[(axis + 1) % 3], off[(axis + 2) % 3] = a * h, b * h
                    m.box(dims, V((x, y, z)) + turn @ V(off), "mc_plateA", 4, turn)
    st.export(m, place=False)
    for s in (-1, 1):
        for y, z, k in ((-44, 14, 1.0), (-2, 45, 1.2)):
            st.put("Embers", (s * 55.5, y + s * 4, z), y * 3, k)

    # forge with anvil at the foot of the wall
    m = st.mesh("Forge")
    m.box((5, 10, 2), (0.5, 0, 1), "mc_iron", 4)
    for y in (-3.8, 3.8):
        m.box((4, 2.4, 5), (1, y, 4.5), "mc_plateB", 2.5)
    m.box((4.4, 10, 2.2), (1, 0, 8.1), "mc_plateA", 2.5)
    m.box((3, 4.4, 4), (2, 0, 10.8), "mc_rockB", 2)
    m.box((3.6, 5, 1), (2, 0, 13.3), "mc_brass", 4)
    m.box((1, 5.2, 4.6), (2, 0, 4.3), "mc_hot", 3)
    m.box((0.5, 3.4, 2.6), (1.4, 0, 3.4), "mc_lava", 3)
    m.box((2.6, 2.4, 1.6), (-2.6, 0, 0.8), "mc_rockB", 2)
    m.box((1.4, 1.4, 1.2), (-2.6, 0, 2.2), "mc_iron", 2)
    m.box((2.4, 4.4, 1.2), (-2.6, 0, 3.4), "mc_iron", 2)
    m.box((1.2, 1.4, 0.8), (-2.6, -2.8, 3.6), "mc_iron", 2)
    m.box((1.6, 1.8, 0.5), (-2.6, 0.6, 4.25), "mc_hot", 2)
    st.export(m, place=False)
    for s in (-1, 1):
        for y in gears[s]:
            st.put("Forge", (s * 58, y, 0), 0 if s > 0 else 180)
            st.a.solid((s * 58, y, 5), (6, 10, 10))

    def post13(m, x, y, s):
        m.box((5, 5, 2.4), (x, y, 1.2), "mc_plateA", 2.5)
        m.box((2.4, 2.4, 33), (x, y, 16.5), "mc_iron", 4)
        for z in (4, 12, 20, 28):
            m.box((3, 3, 0.9), (x, y, z), "mc_brass", 3)
        v = Vox(2)
        for i in range(-3, 4):
            for k in range(-3, 4):
                r = math.hypot(i, k)
                if 1.3 < r <= 2.6 or (r <= 3.6 and (i == 0 or k == 0 or abs(i) == abs(k))):
                    v.cells[i, 0, k] = "mc_brass"
        vemit(v, m, 0.9, (x, y, 36), vary=0)
        m.box((1.2, 1.2, 1.2), (x, y, 36), "mc_lavaY", 2)

    def emblem13(v):
        def pick(i, k):
            r, a = math.hypot(i, k), math.atan2(k, i)
            if r > 4.3:
                return ("mc_iron", True) if r <= 5.6 and (a * 8 / TAU) % 1 < 0.5 else None
            return ("mc_iron", True) if r > 3.4 else "mc_plateA" if r > 2.5 else "mc_hot" if r > 1.3 else ("mc_lavaY", True)
        emblem_cells(v, pick)

    banner(st, "mc_cloth", "gold", "flame", post13, "mc_iron", emblem13, ["mc_cloth", "gold", "mc_plateC", "mc_hot"])

    def pole13(m, s, y, n):
        x = s * 57
        m.box((2.4, 2.4, 1.4), (x, y, 0.7), "mc_plateA", 2.4)
        m.box((1.3, 1.3, 20), (x, y, 10), "mc_iron", 4)
        for z in (6, 13):
            m.box((1.8, 1.8, 0.6), (x, y, z), "mc_brass", 2)
        m.box((2.6, 2.6, 0.8), (x, y, 20.2), "mc_brass", 2.6)
        m.box((1.0, 1.0, 1.6), (x, y, 21.4), "mc_hot", 2)
        m.box((5, 0.9, 0.9), (s * 55.5, y, 18.6), "mc_iron", 4)
        m.box((2.4, 2.4, 0.5), (s * 53.6, y, 17.4), "mc_brass", 2.4)
        m.box((1.3, 1.3, 1.9), (s * 53.6, y, 16.2), "mc_lavaY", 2)
        m.box((2.4, 2.4, 0.5), (s * 53.6, y, 15), "mc_brass", 2.4)
        for a in (-1, 1):
            for b in (-1, 1):
                m.box((0.3, 0.3, 2.2), (s * 53.6 + a, y + b, 16.2), "mc_iron", 4)

    poles(st, pole13, ["mc_cloth", "gold", "mc_plateC"], "mc_iron")


# ------------------------------------------------------------------ 14 Sky Ruins
def cloud_mat(i, j, k):
    return "white" if wobble((i, j, k), 0.35, 3.0) > -0.12 else "sk_cloudB"


def stage14(g):
    st = Stage(g, 14)
    rnd = random.Random(14)
    wells = [(-34, -24, 11), (33, 12, 12), (-30, 40, 10), (35, -54, 9), (40, 50, 8)]

    def kind(x, y):
        t = trail_cell(st.field, x, y, ("sk_pathA", "sk_pathB"), "gold", 0.6)
        if t:
            return t
        for wx, wy, r in wells:  # windows down to the clouds, with a golden kerb
            d = math.hypot(x - wx, y - wy)
            if d < r:
                if d > r - 2:
                    return "gold", 1.0, 1
                puff = wobble((x // 4 * 4, y // 4 * 4, 0), 0.19, 7.0)
                return ("white", 0.55, 2) if puff > 0.12 else ("sk_cloudB", 0.35, 1) if puff > -0.18 else ("sk_blueB", 0.1, 1)
        bx, by = x // 4 * 4 + 2, y // 4 * 4 + 2  # cloud edges in whole 4-stud tiles
        if abs(bx) > 54 + 5 * wobble((bx, by, 0), 0.11, 2.0):
            return ("white", 1.3, 2) if wobble((bx, by, 0), 0.23, 9.0) > 0 else ("sk_cloudB", 0.9, 1)
        du, dv = (x + 12) % 24 - 12, (y + 12) % 24 - 12
        d = abs(du) + abs(dv)
        if d < 7:
            return ("gold", 0.45, 1) if d < 3 else (("sk_blueA" if (math.floor(x / 4) + math.floor(y / 4)) % 2 else "sk_blueB"), 0.4, 1)
        if d < 9:
            return "sk_marbleB", 0.55, 2
        return ("sk_marbleA" if (math.floor(x / 4) + math.floor(y / 4)) % 2 else "sk_marbleB"), 0.4, 1

    m = st.mesh("Floor")
    floor_tiles(m, kind)
    st.export(m)

    for s, letter in ((-1, "L"), (1, "R")):
        m = st.mesh(f"Wall{letter}")
        v = Vox(14 + s)
        puffs = []
        y = -64.0
        while y < 60:  # cloud bank along the foot, and a second row further out
            puffs.append((s * rnd.uniform(69, 73), y, rnd.uniform(-1, 2), rnd.uniform(7, 10), rnd.uniform(7, 9), rnd.uniform(5.5, 8)))
            puffs.append((s * rnd.uniform(76, 79), y + 6, rnd.uniform(5, 10), rnd.uniform(5, 8), rnd.uniform(6, 9), rnd.uniform(5, 7)))
            y += rnd.uniform(10, 14)
        for y, z in ((-30 + 6 * s, 15), (28 + 6 * s, 17)):  # two tall cloud towers behind the islands
            puffs += [(s * 79, y, z, 7, 9, 7), (s * 80, y + 3, z + 8, 5.5, 6, 5.5)]
        for x, y, z, rx, ry, rz in puffs:
            v.ellipsoid((x / 3, y / 3, z / 3), (rx / 3, ry / 3, rz / 3), cloud_mat)
        v.cut(lambda i, j, k: k < 0 or not -23 <= j <= 19 or (i + 0.5) * s * 3 < 61)
        vemit(v, m, 3.0, (1.5, 1.5, 1.5), side=s, vary=0.12, floor=0)
        apron(m, s, "sk_cloudB")
        # marble balustrade with a golden rail: the edge of the lane
        for y in range(-64, 61, 8):
            m.box((2.2, 2.2, 5.2), (s * 61.2, y, 2.6), "sk_marbleA", 3)
            m.box((2.8, 2.8, 0.8), (s * 61.2, y, 5.6), "gold", 3)
            m.box((1.2, 1.2, 1.2), (s * 61.2, y, 6.6), "sk_goldB", 2)
            if y < 56:
                for d in (2.7, 5.3):
                    m.box((1, 1, 3), (s * 61.2, y + d, 2.2), "sk_marbleB", 3)
        m.box((1.8, 126, 0.9), (s * 61.2, -5, 4.1), "sk_marbleA", 4)
        m.box((2.2, 126, 0.7), (s * 61.2, -5, 0.6), "sk_blueA", 4)
        st.export(m)
    st.walls_solid()

    def island(name, radius, depth, seed, temple=False):
        m = st.mesh(name)
        v = Vox(seed)
        cell = 2.6
        for k in range(-depth, 1):
            t = -k / depth
            r = radius * (1 - t ** 1.4 * 0.86)
            for i in range(-8, 9):
                for j in range(-8, 9):
                    if math.hypot(i, j) <= r + 1.1 * wobble((i, j, k), 0.35, seed):
                        v.cells[i, j, k] = ("sk_grassA" if wobble((i, j, k), 0.4, 2.0) > 0 else "sk_grassB") if k == 0 else \
                            ("sk_rockA" if (k + (wobble((i, j, k), 0.3, seed) > 0)) % 2 else "sk_rockB")
        for i, j in ((0, 0), (2, -1), (-2, 1)):  # hanging points under the island
            for n in range(1, 3 + (i == 0) * 2):
                v.cells[i, j, -depth - n] = "sk_rockB"
        vemit(v, m, cell, vary=0.2)
        top = cell / 2
        for (i, j, k), mat in list(v.cells.items()):  # grass hanging over the rim
            if k:
                continue
            for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if (i + a, j + b, 0) not in v.cells and rnd.random() < 0.8:
                    d = rnd.choice((1.0, 1.6, 2.4))
                    m.box((0.5 + abs(b) * 1.6, 0.5 + abs(a) * 1.6, d), (i * cell + a * (cell / 2 + 0.2), j * cell + b * (cell / 2 + 0.2), top - d / 2 + 0.1), "sk_grassB", 2)
        if temple:
            m.box((15, 15, 1.4), (0, 0, top + 0.7), "sk_marbleB", 4)
            for a in (-1, 1):
                for b in (-1, 1):
                    m.box((3, 3, 1), (a * 5, b * 5, top + 1.9), "gold", 3)
                    m.box((2.2, 2.2, 10), (a * 5, b * 5, top + 7), "sk_marbleA", 3)
                    m.box((3, 3, 1), (a * 5, b * 5, top + 12.4), "gold", 3)
            m.box((14, 14, 1.6), (0, 0, top + 13.7), "sk_marbleB", 4)
            for n, w in enumerate((13, 9.5, 6, 2.5)):
                m.box((w, 14.6 - n * 0.4, 1.7), (0, 0, top + 15.3 + n * 1.7), "sk_blueA" if n % 2 else "sk_blueB", 3)
            m.box((1.6, 1.6, 2.6), (0, 0, top + 23), "gold", 2)
        else:
            for x, y, h in ((-6, 5, 6), (6.5, 3, 3.6), (4, -7, 2)):
                m.box((2.4, 2.4, 0.9), (x, y, top + 0.4), "sk_marbleB", 3)
                m.box((1.8, 1.8, h), (x, y, top + 0.8 + h / 2), "sk_marbleA", 3)
            for x, y in ((-7, -4), (2, 8)):
                for dx, dy, dz, q in ((0, 0, 1.2, 2.6), (1.4, 0.6, 0.9, 1.8), (-0.4, 1.2, 2.4, 1.6)):
                    m.box((q, q, q), (x + dx, y + dy, top + dz), "sk_grassB", 2)
        st.export(m, place=False)

    island("IsleA", 5.0, 5, 41)
    island("IsleB", 3.8, 4, 42, temple=True)

    # golden long-neck statue on a marble pedestal, looking at the lane (-x)
    m = st.mesh("Statue")
    m.box((13, 13, 1.6), (0, 0, 0.8), "sk_marbleB", 4)
    m.box((10.5, 10.5, 3.4), (0, 0, 3.3), "sk_marbleA", 3.5)
    m.box((11.6, 11.6, 0.9), (0, 0, 5.4), "gold", 4)
    m.box((0.6, 5, 2), (-5.4, 0, 3.3), "sk_blueB", 2)
    v = Vox(7)
    body = lambda i, j, k: "gold" if wobble((i, j, k), 0.3, 1.0) > -0.08 else "sk_goldB"
    v.ellipsoid((1, 0, 6), (4.6, 3.2, 3), body)
    for a in (-2, 3):
        for b in (-2, 2):
            v.box((a, b, 0), (a + 1, b, 4), "sk_goldB")
    for n in range(8):  # neck up and towards the lane, tail back and down
        v.ellipsoid((-2.5 - n * 0.55, 0, 7.5 + n * 1.25), (1.5, 1.4, 1.3), body)
    v.box((-10, -1, 17), (-6, 1, 19), "gold")
    v.box((-11, -1, 17), (-10, 1, 17), "sk_goldB")
    for n in range(9):
        v.ellipsoid((5 + n * 0.9, 0, 6 - n * 0.55), (1.5, max(0.6, 2 - n * 0.18), max(0.6, 1.8 - n * 0.16)), body)
    for b in (-1, 1):
        v.cells[-8, b * 2, 18] = "dark"
    for i in (-1, 1, 3):
        v.box((i, 0, 9), (i, 0, 10), "sk_blueA")
    vemit(v, m, 0.95, (0, 0, 6.3), tile=1.9, vary=0.15)
    st.export(m, place=False)

    # broken fluted column
    m = st.mesh("Column")
    m.box((5.4, 5.4, 1.2), (0, 0, 0.6), "sk_marbleB", 3)
    m.box((4.4, 4.4, 1), (0, 0, 1.7), "gold", 3)
    for z, h in ((2.2, 5), (7.2, 5), (12.2, 4)):
        m.box((3.6, 2.2, h), (0, 0, z + h / 2), "sk_marbleA", 2.5)
        m.box((2.2, 3.6, h), (0, 0, z + h / 2), "sk_marbleA", 2.5)
        m.box((4, 4, 0.35), (0, 0, z + h), "sk_marbleB", 4)
    for x, y, h in ((-0.9, -0.6, 2.8), (0.8, 0.5, 1.4), (0.6, -0.9, 0.7)):
        m.box((1.6, 1.6, h), (x, y, 16.2 + h / 2), "sk_marbleB", 2)
    st.export(m, place=False)

    layout = {-1: [("IsleA", 74, -46, 21), ("IsleB", 75, -12, 21), ("IsleA", 72, 20, 14), ("IsleB", 76, 46, 27)],
              1: [("IsleB", 75, -44, 17), ("IsleA", 72, -12, 14), ("IsleB", 76, 18, 25), ("IsleA", 74, 46, 20)]}
    for s in (-1, 1):
        for n, (name, x, y, z) in enumerate(layout[s]):
            k = 1.2 if name == "IsleA" else 1.15
            st.put(name, (s * x, y, z), n * 90 + 20 * s, k)
            top = z + 1.3 * k
            if name == "IsleA":
                st.put("Statue", (s * (x - 4), y, top), 0 if s > 0 else 180)
                st.put("Column", (s * (x + 5), y + 8, top), n * 40, 0.8)
        for y, z, k in ((14, 42, 0.5),):  # a little island drifting high up
            st.put("IsleA", (s * 66, y + s * 3, z), y * 7, k)
        for y in (-30, 2, 34):
            st.put("Column", (s * 64.5, y + s * 2, 0), y, 1.15 if y == 2 else 0.95)

    # broken grand arch over the lane
    m = st.mesh("Arch")
    for s in (-1, 1):
        m.box((7, 9, 3), (s * 65, 0, 1.5), "sk_marbleB", 4)
        m.box((5, 6.4, 34), (s * 65, 0, 20), "sk_marbleA", 4)
        for z in (4, 36):
            m.box((6.4, 7.8, 1.4), (s * 65, 0, z), "gold", 4)
        m.box((7, 9, 3), (s * 65, 0, 38.6), "sk_marbleB", 4)
        last = None
        for n in range(8):  # half arch, stops before the middle
            a = math.radians(6 + n * 9.6)
            p = V((s * 65 * math.cos(a), 0, 40 + 20 * math.sin(a)))
            if last:
                turn = (p - last).to_track_quat("Z", "Y").to_matrix()
                m.box((3.6, 4.6, (p - last).length + 0.6), (p + last) / 2, "sk_marbleA" if n % 2 else "sk_marbleB", 4, turn)
                m.box((4.2, 5.2, 0.8), p, "gold", 4, turn)
            last = p
        for d, (dx, dz, q) in enumerate(((5, 1, 2.6), (10, -1, 1.7))):
            m.box((q, q, q), (last.x - s * dx, 0, last.z + dz), "sk_marbleB", 2, Matrix.Rotation(0.5 + d, 3, "Y"))
    v = Vox(2)
    for i in range(-3, 4):
        for k in range(-3, 4):
            if abs(i) + abs(k) <= 3:
                v.cells[i, 0, k] = "gold" if abs(i) + abs(k) > 1 else "sk_blueA"
    vemit(v, m, 1.5, (0, 0, 61), vary=0)
    st.export(m, place=False)
    st.put("Arch", (0, 32, 0))

    def post14(m, x, y, s):
        m.box((5.4, 5.4, 2), (x, y, 1), "sk_marbleB", 3)
        m.box((3, 1.8, 31), (x, y, 17), "sk_marbleA", 4)
        m.box((1.8, 3, 31), (x, y, 17), "sk_marbleA", 4)
        for z in (2.6, 31.6):
            m.box((3.8, 3.8, 1.2), (x, y, z), "gold", 4)
        m.box((4.6, 4.6, 1.2), (x, y, 33), "sk_marbleB", 3)
        m.box((2.2, 2.2, 2.2), (x, y, 34.7), "gold", 2.2)
        for side in (-1, 1):  # little wings
            for n in range(3):
                m.box((1.8, 0.8, 1), (x + side * (1.8 + n * 1.4), y, 35 + n * 0.9), "white", 2)

    def emblem14(v):
        def pick(i, k):
            if k >= 2 and abs(i) <= (5 - k) * 2 + 0 and k <= 5:
                return ("gold", True) if k in (2, 5) or abs(i) == (5 - k) * 2 else "sk_marbleA"
            if -3 <= k <= 1 and abs(i) in (0, 3, 4):  # three columns
                return ("sk_marbleA", True) if abs(i) != 4 else "sk_marbleB"
            if -5 <= k <= -4 and abs(i) <= 5:
                return ("gold", True) if k == -4 else "sk_marbleB"
            return "sk_blueB" if -3 <= k <= 1 and abs(i) <= 4 else None
        emblem_cells(v, pick)

    banner(st, "sk_cloth", "gold", "scallop", post14, "gold", emblem14, ["white", "sk_cloth", "gold", "sk_blueA"])

    def pole14(m, s, y, n):
        x = s * 57
        m.box((2.8, 2.8, 1), (x, y, 0.5), "sk_marbleB", 3)
        m.box((1.5, 1.5, 19), (x, y, 10), "sk_marbleA", 4)
        for z in (2, 8, 14):
            m.box((2, 2, 0.5), (x, y, z), "gold", 2)
        m.box((2.6, 2.6, 0.8), (x, y, 20), "gold", 2.6)
        m.box((1.2, 1.2, 1.2), (x, y, 21), "sk_blueA", 2)
        m.box((0.6, 0.6, 1.6), (x, y, 22.2), "gold", 2)
        m.box((5, 0.8, 0.8), (s * 55.5, y, 18.6), "gold", 4)
        m.box((1.8, 1.8, 0.5), (s * 53.8, y, 17.6), "gold", 2)
        m.box((1.4, 1.4, 1.8), (s * 53.8, y, 16.4), "bulb", 2)
        m.box((1.8, 1.8, 0.5), (s * 53.8, y, 15.3), "gold", 2)

    poles(st, pole14, ["white", "sk_cloth", "gold"], "gold")


# ------------------------------------------------------------------ 15 Void Rift
def stage15(g):
    st = Stage(g, 15)
    rnd = random.Random(15)
    tears = []  # jagged tears that start just beside the trail and run out towards the walls
    for y0, side, dy in ((-60, -1, 9), (-44, 1, -8), (-30, -1, -7), (-14, 1, 9), (2, -1, 10), (16, 1, -6), (32, -1, -8), (46, 1, 6)):
        x0 = min(st.trail, key=lambda p: abs(p[1] - y0))[0] + side * 10
        x1 = side * 52
        tears.append([(x0 + (x1 - x0) * t, y0 + dy * t + jag) for t, jag in ((0, 0), (0.22, 4), (0.45, -2.5), (0.7, 3.5), (1, -1))])

    def tear_edge(x, y):
        """Distance outside the nearest floor tear (negative inside). The tears are widest in the middle."""
        best = 1e9
        for pts in tears:
            for n, ((ax, ay), (bx, by)) in enumerate(zip(pts, pts[1:])):
                dx, dy = bx - ax, by - ay
                t = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
                wide = 1.2 + 3.4 * math.sin(math.pi * (n + t) / (len(pts) - 1))
                best = min(best, math.hypot(x - ax - dx * t, y - ay - dy * t) - wide)
        return best

    def kind(x, y):
        t = trail_cell(st.field, x, y, ("vr_pathA", "vr_pathB"), "vr_edge", 0.6)
        if t:
            return t
        e = tear_edge(x, y)
        if e < 0:
            return "vr_rift", 0.15, 2
        if e < 2.0:
            return "vr_floorC", 0.55, 0
        a, b = math.floor((x + y) / 16), math.floor((x - y) / 16)
        if wobble((x // 4 * 4, y // 4 * 4, 0), 0.075, 12.0) > 0.36:
            return "vr_floorC", 0.15, 0
        mat = "vr_floorA" if (a + b) % 2 else "vr_floorB"
        u, w = (x + y) % 16, (x - y) % 16
        return mat, 0.4, 2 if u < 3 or w < 3 else 1

    m = st.mesh("Floor")
    floor_tiles(m, kind)
    for pts in tears:  # a thin line of light down the middle of each tear
        for a, b in zip(pts, pts[1:]):
            if st.field(*a) > 3 and st.field(*b) > 3:
                strip(m, a, b, 0.8, "vr_crack", 0.14)
    for n in range(8):  # jagged glowing cracks
        for _ in range(50):
            x, y = rnd.uniform(-55, 55), rnd.uniform(-64, 54)
            if st.field(x, y) > 6:
                break
        head = rnd.uniform(0, TAU)
        for k in range(rnd.randint(4, 8)):
            turn = head + rnd.uniform(-1.1, 1.1)
            p = (x + math.cos(turn) * 3.2, y + math.sin(turn) * 3.2)
            if st.field(*p) < 3.5 or tear_edge(*p) < 2 or abs(p[0]) > 59 or not -66 < p[1] < 58:
                break
            strip(m, (x, y), p, max(0.3, 0.8 - k * 0.07), "vr_crack", 0.23)
            if k % 3 == 1:
                q = (p[0] + math.cos(turn + 1.7) * 2.6, p[1] + math.sin(turn + 1.7) * 2.6)
                strip(m, p, q, 0.3, "vr_crack", 0.23)
            x, y = p
    st.export(m)

    rifts = {-1: (-26, 30), 1: (-40, 14)}
    heights = {-1: (20, 16, 16, 28, 16, 20, 16, 16, 24, 16, 20), 1: (16, 24, 16, 16, 20, 16, 28, 16, 16, 20, 16)}
    zs = [0, 7, 13, 19, 26, 32, 39, 46, 52]  # the zigzag of a tear: heights, sideways step and half width at each
    lean = [0, 4, -3, 4.5, -3.5, 3, -2.5, 1.5, 0]
    wide = [2.0, 4.2, 4.6, 7.0, 5.6, 6.4, 4.0, 2.6, 0.2]
    for s, letter in ((-1, "L"), (1, "R")):
        m = st.mesh(f"Wall{letter}")

        def test(out, y, z, s=s):
            d = min(abs(y - f) for f in rifts[s])
            if out < 8:  # fallen blocks at the foot
                return ("vr_rockB" if wobble((y, z, s), 0.14, 6.0) > 0 else "vr_rockA") if z < 3 + 8 * max(0, wobble((y // 8 * 8, out, s), 0.12, 9.0) + 0.2) and d > 8 else None
            top = heights[s][min(10, int((y + 68) // 12))] + (8 if out > 16 else 0)
            if z > top:
                return None
            if d < 11:  # deep plum around the tear, so it shines
                return "vr_floorC"
            return "vr_rockA" if int(z // 8) % 2 else "vr_rockB"

        v = Vox(15 + s)
        wall_cells(v, s, 4.0, test, height=40)
        emit_wall(v, m, s, 4.0, 0.15)
        apron(m, s, "vr_floorC")
        for n, top in enumerate(heights[s]):  # a mint edge along every broken block
            y = -68 + 12 * n + 6
            if y < 56 and min(abs(y - f) for f in rifts[s]) > 9:
                m.box((1.2, 12, 1.0), (s * 67.6, y, top + 0.3), "vr_rim", 4)
                if top > 20:
                    m.box((0.6, 4, 4), (s * 67.7, y, top - 6), "vr_rim", 4, Matrix.Rotation(math.radians(45), 3, "X"))
        for f in rifts[s]:  # the tear: plum backing, mint-white inside, thin glowing lips
            pts = [(f + side, z) for side, z in zip(lean, zs)]
            for n, ((ya, za), (yb, zb)) in enumerate(zip(pts, pts[1:])):
                for k in range(2):  # two steps per leg, so the width changes smoothly
                    t = (k + 0.5) / 2
                    y, z = ya + (yb - ya) * t, za + (zb - za) * t
                    half = wide[n] + (wide[n + 1] - wide[n]) * t
                    high = (zb - za) / 2 + 0.4
                    m.box((1.4, 2 * half + 4.4, high), (s * 63.4, y, z), "vr_floorC", 4)
                    m.box((0.8, 2 * half, high), (s * 62.2, y, z), "vr_rift", 4)
                    m.box((0.4, half * 0.55, high), (s * 61.7, y + 0.4, z), "white", 4)
                for edge in (-1, 1):
                    m.beam((s * 61.5, ya + edge * wide[n], za), (s * 61.5, yb + edge * wide[n + 1], zb), 0.8, "vr_crack")
        for _ in range(10):  # square rubble drifting off the wall
            y, z, q = rnd.uniform(-62, 54), rnd.uniform(1, 30), rnd.uniform(1.0, 2.6)
            m.box((q, q, q), (s * rnd.uniform(60.5, 66), y, z), rnd.choice(("vr_rockA", "vr_rockB", "vr_rim")), 3,
                  Matrix.Rotation(rnd.uniform(0, 1.5), 3, "Z") @ Matrix.Rotation(rnd.uniform(-0.5, 0.5), 3, "X"))
        st.export(m)
    st.walls_solid()

    def chunk(name, sx, sy, sz, seed):
        """A square-cut piece torn out of the world, floating: mint edge on top, loose blocks below."""
        m = st.mesh(name)
        r = random.Random(seed)
        m.box((sx, sy, sz), (0, 0, 0), "vr_rockA", 4)
        m.box((sx + 0.8, sy + 0.8, 1.0), (0, 0, sz / 2 + 0.4), "vr_rim", 4)
        m.box((sx * 0.6, sy * 0.6, 2.4), (0, 0, sz / 2 + 2.0), "vr_rockB", 4)
        for side in (-1, 1):  # a tear of light through both faces
            for n, dy in enumerate((-0.8, 0.8, -0.6)):
                m.box((0.4, 1.6, sz / 3 + 0.2), (side * (sx / 2 + 0.2), dy, sz / 3 - n * sz / 3), "vr_rift", 4)
        for n, (w, z) in enumerate(((0.62, -sz / 2 - 2.6), (0.34, -sz / 2 - 6.4))):
            m.box((sx * w, sy * w, sx * w * 0.8), (r.uniform(-1, 1), r.uniform(-1, 1), z), "vr_rockB" if n else "vr_floorC", 4,
                  Matrix.Rotation(r.uniform(0.2, 0.7), 3, "Z"))
        st.export(m, place=False)

    chunk("ChunkA", 10, 17, 6, 51)
    chunk("ChunkB", 7, 8, 17, 57)
    spots = [("ChunkB", 72, -56, 34), ("ChunkA", 70, -10, 32), ("ChunkB", 74, 44, 38), ("ChunkA", 73, 54, 34), ("ChunkB", 72, -2, 42), ("ChunkA", 76, -44, 40)]
    for s in (-1, 1):
        for n, (name, x, y, z) in enumerate(spots):
            st.put(name, (s * x, y + s * 4 - 2, z + (n % 3) * s * 2), (n % 3 - 1) * 14 * s)

    # impossible stairs: flights that go up, turn, and come back upside down
    m = st.mesh("Stairs")
    v = Vox(9)

    def flight(start, along, up, steps, width=(1, 0, 0)):
        for n in range(steps):
            base = [start[a] + along[a] * n + up[a] * n for a in range(3)]
            for w in range(3):
                for t in range(2):
                    q = tuple(base[a] + width[a] * w + along[a] * t for a in range(3))
                    v.cells[q] = "vr_stair" if (n + w) % 2 else "vr_rim"
                v.cells[tuple(base[a] + width[a] * w - up[a] for a in range(3))] = "vr_floorC"

    flight((0, -8, 0), (0, 1, 0), (0, 0, 1), 7)
    flight((0, -1, 7), (-1, 0, 0), (0, 0, 1), 5, width=(0, 1, 0))
    flight((-6, 2, 12), (0, -1, 0), (0, 0, -1), 6)  # upside down
    v.box((-6, -1, 11), (-4, 4, 11), "vr_stair")
    v.box((0, -10, -1), (2, -9, -1), "vr_stair")
    vemit(v, m, 1.6, vary=0.15)
    st.export(m, place=False)
    for s in (-1, 1):
        st.put("Stairs", (s * 64, -30 + s * 6, 27), 0 if s > 0 else 180)
        st.put("Stairs", (s * 66, 30 - s * 8, 40), 180 if s > 0 else 0, 0.8)

    # broken island held by chains
    m = st.mesh("ChainIsle")
    v = Vox(61)
    v.ellipsoid((0, 0, 0), (3.6, 4.2, 2.6), lambda i, j, k: "vr_rockB" if wobble((i, j, k), 0.3, 4.0) > 0 else "vr_rockA", 0.55)
    v.cut(lambda i, j, k: k > 0)
    v.paint(lambda i, j, k: k == 0, "vr_floorB")
    vemit(v, m, 2.0, vary=0.3)
    for x, y, h in ((-1, -2, 7), (1.5, 2.5, 4.6), (2.5, -3, 3)):
        turn = Matrix.Rotation(x * 0.12, 3, "Y") @ Matrix.Rotation(y * 0.06, 3, "X")
        m.box((1.8, 1.8, h), (x, y, 1 + h / 2), "vr_rift", 3, turn)
        m.box((1, 1, 1.4), (x, y, 1.6 + h), "vr_crack", 2, turn)
    for a in (-1, 1):
        chain(m, (2, a * 6.5, 0.5), (12, a * 11, 22), 2.0, "vr_stair", 2.6)
        m.box((3.4, 3.4, 3.4), (12.6, a * 11.3, 23), "vr_rockA", 3.4, Matrix.Rotation(0.6, 3, "X") @ Matrix.Rotation(0.5, 3, "Y"))
        chain(m, (-3, a * 4, -2), (-4, a * 5, -13), 0.4, "vr_stair", 2.2)
    st.export(m, place=False)
    for s in (-1, 1):
        for y, z in ((-10 if s < 0 else 40, 21),):
            st.put("ChainIsle", (s * 61.5, y + s * 4, z), 0 if s > 0 else 180, 0.9)

    # an eye of light in a torn socket, looking at the lane (-x)
    m = st.mesh("Eye")
    v = Vox(8)
    for j in range(-7, 8):
        for k in range(-5, 6):
            d = abs(j) / 7 + abs(k) / 4.4
            if d <= 1.22:
                inner = d <= 0.82
                if not inner:
                    v.cells[-1, j, k] = "vr_rim" if d > 0.99 else "vr_floorC"
                v.cells[0, j, k] = "white" if inner and math.hypot(j, k) > 2.7 else "vr_eye" if inner else "vr_rockA"
                if inner and abs(j) == 0 and abs(k) <= 2:
                    v.cells[0, j, k] = "dark"
    for j in (-1, 0, 1):
        for k in (-3, 3):
            v.cells[-1, j, k] = "vr_rim"
    vemit(v, m, 0.95, vary=0.1)
    back = Vox(18)
    back.ellipsoid((2, 0, 0), (1.6, 3.4, 2.6), "vr_rockB", 0.5)
    vemit(back, m, 2.0, (0, 0, 0), vary=0.3)
    st.export(m, place=False)
    for s in (-1, 1):
        for n, (y, z, k) in enumerate(((-50, 19, 1.25), (-4, 30, 1.0), (22, 15, 1.1), (54, 24, 0.9))):
            st.put("Eye", (s * 60.5, y + s * 3, z + s * 2), 0 if s > 0 else 180, k)

    m = st.mesh("Shards")
    pts = [(-63, 40), (-48, 36), (-36, 45), (-22, 37), (-8, 46), (8, 38), (20, 47), (34, 37), (48, 44), (63, 39)]
    for n, ((xa, za), (xb, zb)) in enumerate(zip(pts, pts[1:])):
        a, b = V((xa, 0, za)), V((xb, 0, zb))
        turn = (b - a).to_track_quat("Z", "Y").to_matrix()
        thick = 2.2 + 2.2 * math.sin(math.pi * (n + 0.5) / 9)
        length = (b - a).length
        m.box((1.2, thick + 1.8, length + 1.6), (a + b) / 2 + V((0, 0.8, 0)), "vr_floorC", 4, turn)
        m.box((0.8, thick, length + 0.8), (a + b) / 2, "vr_rift", 4, turn)
        m.box((0.4, 0.6, length), (a + b) / 2 - V((0, 0.7, 0)), "vr_crack", 4, turn)
    for x, z, q in ((-44, 37, 1.8), (-18, 52, 2.4), (14, 36, 1.4), (30, 52, 2.0), (52, 37, 1.6)):
        m.box((q, q, q), (x, 0, z), "vr_rim", 3, Matrix.Rotation(0.7, 3, "Y") @ Matrix.Rotation(0.6, 3, "Z"))
    st.export(m, place=False)
    for y in (-14, 34):
        st.put("Shards", (0, y, 0))

    def post15(m, x, y, s):
        m.box((5, 5, 2.4), (x, y, 1.2), "vr_rockA", 2.5)
        for n, (z, w) in enumerate(((7, 2.8), (15, 2.4), (23, 2.2), (30, 1.8))):
            m.box((w, w, 9), (x + (0.5 if n % 2 else -0.4) * s, y, z), "vr_rim" if n % 2 else "vr_rockB", 4, Matrix.Rotation(n * 0.55, 3, "Z"))
        m.box((3, 3, 3), (x, y, 36.4), "vr_rift", 3, Matrix.Rotation(math.radians(45), 3, "Y"))
        m.box((1.2, 1.2, 1.2), (x, y, 39.2), "vr_crack", 2, Matrix.Rotation(math.radians(45), 3, "Y"))

    def emblem15(v):
        def pick(i, k):
            d = abs(i) / 5.3 + abs(k) / 3.6
            if d > 1.0:
                return ("vr_rim", True) if (i, k) in ((0, 5), (0, -5), (-3, 4), (3, 4), (-3, -4), (3, -4), (0, 4), (0, -4)) else None
            if d > 0.72:
                return ("vr_pathA", True)
            r = math.hypot(i, k)
            return ("dark", True) if r < 1.2 else ("vr_eye", True) if r < 2.3 else "white"
        emblem_cells(v, pick)

    banner(st, "vr_cloth", "vr_cyan", "torn", post15, "vr_rockA", emblem15, ["vr_cloth", "vr_cyan", "vr_pathA"])

    def pole15(m, s, y, n):
        x = s * 57
        m.box((2.6, 2.6, 1.2), (x, y, 0.6), "vr_rockA", 2.6)
        for k, z in enumerate((4, 10, 16)):
            m.box((1.4, 1.4, 6.8), (x + (0.35 if k % 2 else -0.35), y, z), "vr_rim" if k % 2 else "vr_rockB", 4, Matrix.Rotation(k * 0.7 + n, 3, "Z"))
        m.box((1.6, 1.6, 1.6), (x, y, 21.4), "vr_rift", 2, Matrix.Rotation(math.radians(45), 3, "X"))
        m.box((4, 0.7, 0.7), (s * 55.6, y, 18.6), "vr_stair", 4)
        m.box((1.7, 1.7, 1.7), (s * 53.8, y, 16.2), "vr_crack", 2, Matrix.Rotation(math.radians(45), 3, "Y"))

    poles(st, pole15, ["vr_cloth", "vr_cyan", "vr_pathA"], "vr_stair")


# ------------------------------------------------------------------ 16 Starfall Expanse
def stage16(g):
    st = Stage(g, 16)
    rnd = random.Random(16)

    def kind(x, y):
        t = trail_cell(st.field, x, y, ("sf_pathA", "sf_pathB"), "sf_edge", 0.6)
        if t:
            return t
        du, dv = (x % 24) - 12, (y % 24) - 12
        au, av = abs(du), abs(dv)
        if au + av < 3:
            return "sf_star", 0.55, 2
        if au + av < 8 or (au < 2 and av < 12) or (av < 2 and au < 12):
            return "sf_teal", 0.45, 2 if au + av < 6 else 1
        return ("sf_blueA" if (math.floor(x / 4) + math.floor(y / 4)) % 2 else "sf_blueB"), 0.4, 1

    m = st.mesh("Floor")
    floor_tiles(m, kind)
    for n in range(130):  # little gold stars between the big tile stars
        x, y = rnd.uniform(-57, 57), rnd.uniform(-64, 56)
        if st.field(x, y) < 3.5:
            continue
        a, big = rnd.uniform(0, 1.5), rnd.choice((0.9, 0.9, 1.4))
        for turn in (a, a + math.pi / 2):
            d = (math.cos(turn) * big, math.sin(turn) * big)
            strip(m, (x - d[0], y - d[1]), (x + d[0], y + d[1]), big * 0.38, "sf_glow" if n % 9 == 0 else "sf_star", 0.29 + (turn == a) * 0.01, 2)
    st.export(m)

    for s, letter in ((-1, "L"), (1, "R")):
        m = st.mesh(f"Wall{letter}")
        lift = lambda y, s=s: 4 if int((y + 68 + (16 if s > 0 else 0)) // 32) % 2 else 0

        def test(out, y, z, s=s):
            top = (12 if out < 8 else 20 if out < 16 else 28) + lift(y)
            if z > top:
                return None
            if z > top - 4:
                return "sf_top"
            return "sf_rockA" if int(z // 4) % 2 else "sf_rockB"

        v = Vox(16 + s)
        wall_cells(v, s, 4.0, test, height=36)
        emit_wall(v, m, s, 4.0, 0.12)
        for y0 in range(-68, 60, 16):  # gold cornices and crenels on every terrace
            y = y0 + 8
            for out, top in ((0, 12), (8, 20), (16, 28)):
                z = top + lift(y)
                m.box((1, 16, 1.1), (s * (59.8 + out), y, z - 0.3), "sf_star", 4)
                for d in (-5, 3):
                    m.box((2, 3, 2), (s * (61 + out), y + d, z + 1), "sf_rockA" if out != 8 else "sf_rockB", 3)
                    m.box((2.4, 3.4, 0.6), (s * (61 + out), y + d, z + 2.3), "sf_dome", 3)
            for d in (-4, 4):  # window slits with starlight
                m.box((0.6, 2.2, 3.6), (s * 59.8, y + d, 5.4), "sf_star", 3)
                m.box((0.5, 1.2, 2.4), (s * 59.4, y + d, 5.4), "sf_glow", 3)
        for _ in range(46):  # tiny stars painted on the walls
            y, lvl = rnd.uniform(-62, 54), rnd.choice((0, 1, 1, 2, 2))
            z = rnd.uniform((2, 13, 21)[lvl], (9, 17, 25)[lvl]) + lift(y)
            x = s * (59.7 + lvl * 8)
            m.box((0.4, 1.6, 0.5), (x, y, z), "white", 2)
            m.box((0.4, 0.5, 1.6), (x, y, z), "white", 2)
        st.export(m)
    st.walls_solid()

    def fallen(name, tilt, spin):
        """A five-point star stuck in the wall, facing the lane (-x)."""
        m = st.mesh(name)
        v = Vox(5)
        inside = star_shape(8.4, 3.9)
        for j in range(-9, 10):
            for k in range(-9, 10):
                if inside(j, k):
                    edge = not all(inside(j + a, k + b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))
                    r = math.hypot(j, k)
                    v.cells[0, j, k] = "gold" if edge else "sf_star"
                    if not edge:
                        v.cells[-1, j, k] = "sf_star"
                    if r < 2.2:
                        v.cells[-2, j, k] = "sf_glow"
        turn = Matrix.Rotation(tilt, 3, "X") @ Matrix.Rotation(spin, 3, "Z")
        vemit(v, m, 1.15, rot=turn, vary=0.15)
        for n in range(11):  # broken wall around the impact
            a = TAU * n / 11 + 0.3
            q = rnd.uniform(2, 3.6)
            m.box((q, q, q), turn @ V((1.6, math.cos(a) * 9, math.sin(a) * 8)), "sf_rockA" if n % 2 else "sf_rockB", 3, Matrix.Rotation(a, 3, "X"))
        st.export(m, place=False)

    fallen("StarA", math.radians(18), math.radians(12))
    fallen("StarB", math.radians(-27), math.radians(-14))
    for s in (-1, 1):
        for name, y, z, k in (("StarA", -30, 14, 1.0), ("StarB", 14, 21, 1.15), ("StarA", 52, 13, 0.8), ("StarB", -58, 24, 0.7)):
            st.put(name, (s * 60.5, y + s * 5, z), 0 if s > 0 else 180, k)

    m = st.mesh("Dome")
    m.box((17, 17, 3), (0, 0, 1.5), "sf_rockB", 4)
    m.box((18, 18, 0.9), (0, 0, 3.4), "gold", 4)
    v = Vox(3)
    for i in range(-6, 7):
        for j in range(-6, 7):
            for k in range(0, 7):
                if math.sqrt(i * i + j * j + k * k) <= 6.3 and not (abs(j) <= 1 and i < 1 and k > 1 and math.sqrt(i * i + j * j + k * k) > 3.4):
                    v.cells[i, j, k] = "sf_dome" if (i > 0 or abs(j) > 2) and (math.floor(math.atan2(j, i) / (TAU / 12)) % 2) else "white"
                    if abs(j) <= 2 and i < 1 and k > 1 and math.sqrt(i * i + j * j + k * k) <= 4.4:
                        v.cells[i, j, k] = "sf_rockA"
                    elif abs(j) == 2 and i < 1:
                        v.cells[i, j, k] = "gold"
    vemit(v, m, 1.4, (0, 0, 4.6), vary=0.08)
    d = V((-0.78, 0, 0.62)).normalized()
    turn = d.to_track_quat("Z", "Y").to_matrix()
    for start, length, w, mat in ((3, 7, 2.2, "gold"), (10, 4, 2.8, "sf_star"), (14, 1.2, 3.4, "gold")):
        m.box((w, w, length), V((0, 0, 7)) + d * (start + length / 2), mat, 4, turn)
    m.box((2.2, 2.2, 0.4), V((0, 0, 7)) + d * 15.4, "sf_glow", 4, turn)
    m.box((0.6, 0.6, 3), (0, 0, 14.6), "gold", 3)
    m.box((1.6, 1.6, 1.6), (0, 0, 16.6), "sf_star", 2, Matrix.Rotation(math.radians(45), 3, "Y"))
    st.export(m, place=False)

    m = st.mesh("Scope")
    for a in range(3):
        foot = V((math.cos(TAU * a / 3 + 0.5) * 3.4, math.sin(TAU * a / 3 + 0.5) * 3.4, 0))
        m.beam(foot, (0, 0, 7.5), 0.9, "sf_edge")
    m.box((2.6, 2.6, 2), (0, 0, 8), "gold", 2.6)
    d = V((-0.66, 0.0, 0.75)).normalized()
    turn = d.to_track_quat("Z", "Y").to_matrix()
    for start, length, w, mat in ((-5, 3, 1.6, "gold"), (-2, 7, 2.6, "sf_star"), (5, 6, 3.4, "gold"), (11, 1.4, 4.2, "sf_star")):
        m.box((w, w, length), V((0, 0, 9.2)) + d * (start + length / 2), mat, 4, turn)
    m.box((3, 3, 0.4), V((0, 0, 9.2)) + d * 12.6, "sf_dome", 4, turn)
    st.export(m, place=False)

    for s in (-1, 1):
        lift = lambda y, s=s: 4 if int((y + 68 + (16 if s > 0 else 0)) // 32) % 2 else 0
        for y, k in (((-42, 1.0), (24, 1.0))):
            yy = y - s * 6
            st.put("Dome", (s * 74, yy, 28 + lift(yy)), 0 if s > 0 else 180, k)
        for y in (-8, 48):
            yy = y + s * 4
            st.put("Scope", (s * 68, yy, 20 + lift(yy)), (0 if s > 0 else 180) + (25 if y < 0 else -30))

    # crescent moon on a stem
    m = st.mesh("Moon")
    v = Vox(2)
    for j in range(-9, 10):
        for k in range(-9, 10):
            if math.hypot(j, k) <= 8.6 and math.hypot(j - 4.4, k - 2.4) > 7.2:
                v.cells[0, j, k] = v.cells[1, j, k] = "sf_star" if math.hypot(j, k) < 7.4 else "gold"
    for j, k in ((-5, -2), (-3, -5), (-6, 2)):
        v.cells[-1, j, k] = "sf_glow"
    vemit(v, m, 1.3, (0, 0, 16), vary=0.2)
    m.box((1.2, 1.2, 8), (0.6, -1, 2), "gold", 4)
    st.export(m, place=False)
    st.put("Moon", (-77, -6, 30), 180)
    st.put("Moon", (77, 46, 30), 0, 0.8)

    # garland of star lanterns across the lane
    m = st.mesh("Garland")
    for s in (-1, 1):
        m.box((2, 2, 45), (s * 63, 0, 22.5), "sf_rockA", 4)
        m.box((3.2, 3.2, 1.2), (s * 63, 0, 45.4), "gold", 3.2)
    pts = rope(m, (-63, 0, 45), (63, 0, 45), 5.0, "gold", 0.35, segs=16)
    inside = star_shape(4.3, 2.0)
    for n, p in enumerate(pts[2:-2:2]):
        drop = 3.6 if n % 2 else 1.6
        m.box((0.25, 0.25, drop), p - V((0, 0, drop / 2)), "gold", 4)
        v = Vox(n)
        for i in range(-4, 5):
            for k in range(-4, 5):
                if inside(i, k):
                    v.cells[i, 0, k] = "sf_glow" if math.hypot(i, k) < 1.5 else "sf_star"
        vemit(v, m, 0.65 if n % 2 else 0.8, p - V((0, 0, drop + 2.4)), vary=0)
    st.export(m, place=False)
    for y in (-18, 36):
        st.put("Garland", (0, y, 0))

    def post16(m, x, y, s):
        m.box((5.4, 5.4, 2.4), (x, y, 1.2), "sf_rockB", 2.7)
        m.box((2.4, 2.4, 32), (x, y, 16), "sf_rockA", 4)
        for z in (6, 16, 26):
            m.box((3, 3, 1), (x, y, z), "gold", 3)
        m.box((3.6, 3.6, 1.2), (x, y, 32.6), "sf_dome", 3.6)
        v = Vox(3)
        shape = star_shape(5.0, 2.3)
        for i in range(-5, 6):
            for k in range(-5, 6):
                if shape(i, k):
                    v.cells[i, 0, k] = "sf_glow" if math.hypot(i, k) < 1.5 else "sf_star"
        vemit(v, m, 0.75, (x, y, 36.6), vary=0)

    def emblem16(v):
        inside = star_shape(4.6, 2.1)

        def pick(i, k):
            if inside(i - 1.0, k - 0.8):
                return ("sf_glow", True) if math.hypot(i - 1, k - 0.8) < 1.3 else ("sf_star", True)
            if i < 1 and k < 1:
                diag = i - k
                if diag in (-3, 0, 3) and i + k > -10:
                    return "white" if diag == 0 else "sf_teal"
            return None
        emblem_cells(v, pick)

    banner(st, "sf_cloth", "gold", "swallow", post16, "sf_edge", emblem16, ["gold", "sf_cloth", "sf_dome", "white"])

    def pole16(m, s, y, n):
        x = s * 57
        m.box((2.6, 2.6, 1.2), (x, y, 0.6), "sf_rockB", 2.6)
        m.box((1.3, 1.3, 20), (x, y, 10), "sf_rockA", 4)
        for z in (7, 14):
            m.box((1.8, 1.8, 0.6), (x, y, z), "gold", 2)
        v = Vox(n)
        shape = star_shape(3.4, 1.6)
        for i in range(-4, 5):
            for k in range(-4, 5):
                if shape(i, k):
                    v.cells[i, 0, k] = "sf_star"
        vemit(v, m, 0.6, (x, y, 21.8), vary=0)
        m.box((5, 0.8, 0.8), (s * 55.5, y, 18.6), "gold", 4)
        m.box((1.5, 1.5, 1.5), (s * 53.8, y, 16.4), "sf_glow", 2)
        m.box((2.2, 2.2, 0.5), (s * 53.8, y, 17.5), "gold", 2.2)

    poles(st, pole16, ["gold", "sf_cloth", "sf_dome", "white"], "gold")


# ------------------------------------------------------------------ 17 Cosmic Nebula
def stage17(g):
    st = Stage(g, 17)
    rnd = random.Random(17)
    eyes = [(-34, -44, 1), (34, -18, -1), (-36, 12, -1), (32, 36, 1), (38, -62, 1), (-28, 52, 1)]

    def kind(x, y):
        t = trail_cell(st.field, x, y, ("cn_pathA", "cn_pathB"), "cn_edge", 0.6)
        if t:
            return t
        x2, y2 = x + 4 * wobble((x, y, 0), 0.05, 1.0), y + 4 * wobble((x, y, 0), 0.05, 8.0)
        cx, cy, spin = min(eyes, key=lambda e: math.hypot(x2 - e[0], y2 - e[1]))
        r, a = math.hypot(x2 - cx, y2 - cy), math.atan2(y2 - cy, x2 - cx)
        if r < 3.5:
            return "cn_cloudL", 0.6, 2
        band = math.floor(a * spin * 3 / TAU + r / 9.0) % 3
        return ("cn_pink", "cn_violet", "cn_cyan")[band], (0.5, 0.35, 0.42)[band], 1

    m = st.mesh("Floor")
    floor_tiles(m, kind)
    for n in range(90):
        x, y = rnd.uniform(-57, 57), rnd.uniform(-64, 56)
        if st.field(x, y) < 3.5:
            continue
        big = rnd.choice((0.7, 0.9, 1.5))
        for d in ((big, 0), (0, big)):
            strip(m, (x - d[0], y - d[1]), (x + d[0], y + d[1]), big * 0.4, "cn_glow" if n % 8 == 0 else "white", 0.3 + d[0] * 0.004, 2)
    st.export(m)

    def nebula(v, lumps):
        for x, y, z, rx, ry, rz, mat in lumps:
            v.ellipsoid((x / 3, y / 3, z / 3), (rx / 3, ry / 3, rz / 3), mat, 0.12)

    def crest(v):
        v.paint(lambda i, j, k: (i, j, k + 1) not in v.cells and wobble((i, j, k), 0.3, 5.0) > 0.05, "cn_cloudL")

    for s, letter in ((-1, "L"), (1, "R")):
        m = st.mesh(f"Wall{letter}")
        v = Vox(17 + s)
        lumps = []
        for z, out, mat, step, r in ((3, 7, "cn_cloudV", 15, 9), (14, 12, "cn_cloudP", 19, 9.5), (26, 17, "cn_cloudC", 24, 9)):
            y = -66.0 + rnd.uniform(0, 8) + (out if s > 0 else 0)
            while y < 62:
                lumps.append((s * (60 + out + rnd.uniform(-1.5, 1.5)), y, z + rnd.uniform(-2.5, 4), r * rnd.uniform(0.75, 1.05), r * rnd.uniform(0.9, 1.35), r * rnd.uniform(0.62, 0.85), mat))
                y += step * rnd.uniform(0.75, 1.1)
        nebula(v, [(s * 78, y, 6, 8, 12, 14, "cn_cloudV") for y in range(-62, 63, 16)])
        nebula(v, lumps)
        v.cut(lambda i, j, k: k < 0 or not -22.7 <= j <= 19 or not 61 < (i + 0.5) * 3 * s < 85)
        crest(v)
        vemit(v, m, 3.0, (1.5, 1.5, 1.5), side=s, vary=0.14, floor=0)
        apron(m, s, "cn_cloudV")
        for _ in range(26):  # stars in the clouds
            y, z = rnd.uniform(-62, 54), rnd.uniform(5, 30)
            xs = [(i + 0.5) * 3 for (i, j, k) in v.cells if j == math.floor(y / 3) and k == math.floor(z / 3)]
            if not xs:
                continue
            x = s * min(abs(q) for q in xs) - s * 1.8
            mat = "cn_glow" if rnd.random() < 0.3 else "cn_goldL"
            m.box((0.5, 2.4, 0.7), (x, y, z), mat, 3)
            m.box((0.5, 0.7, 2.4), (x, y, z), mat, 3)
        st.export(m)
    st.walls_solid()

    def planet(name, r, a, b, ring, seed):
        m = st.mesh(name)
        v = Vox(seed)
        v.ellipsoid((0, 0, 0), (r, r, r), lambda i, j, k: a if math.floor((k + 1.4 * wobble((i, j, 0), 0.3, seed)) / 1.7) % 2 else b)
        vemit(v, m, 1.6, vary=0.12)
        tilt = Matrix.Rotation(math.radians(24), 3, "Y") @ Matrix.Rotation(math.radians(14), 3, "X")
        rr = r * 1.6 + 2.6
        for n in range(24):
            t = TAU * n / 24
            for radius, width, mat in ((rr, 1.7, ring), (rr + 1.8, 0.9, "white")):
                p = tilt @ V((math.cos(t) * radius, math.sin(t) * radius, 0))
                q = tilt @ Matrix.Rotation(t, 3, "Z")
                m.box((width, radius * TAU / 24 + 0.2, 0.55), p, mat, 4, q)
        st.export(m, place=False)

    planet("PlanetA", 4.2, "cn_planet", "cn_goldL", "gold", 71)
    planet("PlanetB", 3.0, "cn_cyan", "cn_violet", "cn_ring", 72)
    for s in (-1, 1):
        for name, x, y, z, k in (("PlanetA", 70, -34, 42, 1.0), ("PlanetB", 66, 6, 40, 1.0), ("PlanetA", 76, 34, 46, 0.8), ("PlanetB", 70, -58, 44, 0.8)):
            st.put(name, (s * x, y + s * 7, z + s * 2), y * 5 + s * 30, k)
    st.put("PlanetB", (-32, 6, 58), 40, 0.9)
    st.put("PlanetA", (36, 28, 62), 200, 0.7)

    # ---- the end of the world: clouds behind, a portal with a galaxy, the golden monument
    m = st.mesh("EndWall")
    v = Vox(99)
    lumps = [(x, 82, 6, 11, 4, 14, "cn_cloudV") for x in range(-80, 81, 15)]
    for s in (-1, 1):
        lumps += [(s * 44, 68, 2, 13, 9, 11, "cn_cloudV"), (s * 62, 69, 4, 13, 10, 13, "cn_cloudV"), (s * 78, 68, 6, 11, 10, 15, "cn_cloudV"),
                  (s * 48, 73, 17, 11, 8, 10, "cn_cloudP"), (s * 66, 72, 21, 13, 9, 11, "cn_cloudP"), (s * 81, 74, 28, 9, 9, 10, "cn_cloudP"),
                  (s * 53, 77, 33, 10, 6, 9, "cn_cloudC"), (s * 70, 76, 39, 12, 7, 10, "cn_cloudC"), (s * 80, 79, 50, 9, 5, 9, "cn_cloudC"),
                  (s * 46, 80, 46, 7, 4, 6, "cn_cloudC"), (s * 63, 80, 54, 8, 4, 6, "cn_cloudP")]
    nebula(v, lumps)
    v.cut(lambda i, j, k: k < 0 or not 20 <= j <= 27 or abs((i + 0.5) * 3) > 85)
    crest(v)
    vemit(v, m, 3.0, (1.5, 1.5, 1.5), vary=0.14, floor=0)
    quad_up(m, -84, 60, 24, 24, 0, "cn_cloudV")
    quad_up(m, 60, 60, 24, 24, 0, "cn_cloudV")
    for x in range(-60, 60, 12):
        for y in range(60, 84, 12):
            quad_up(m, x, y, 12, 12, 0.02, "cn_violet")
    for s in (-1, 1):  # two tall golden beacons frame the portal
        x = s * 47
        m.box((9, 9, 5), (x, 66, 2.5), "cn_ring", 4.5)
        m.box((5.4, 5.4, 34), (x, 66, 22), "cn_ring", 4)
        for z in (8, 22, 36):
            m.box((6.6, 6.6, 1.6), (x, 66, z), "gold", 4)
        m.box((8, 8, 3), (x, 66, 40.5), "gold", 4)
        m.box((4.6, 4.6, 7), (x, 66, 47), "cn_goldL", 4, Matrix.Rotation(math.radians(45), 3, "Z"))
        m.box((2.6, 2.6, 3), (x, 66, 52.5), "cn_glow", 3, Matrix.Rotation(math.radians(45), 3, "Z"))
    st.export(m)
    st.a.solid((0, 72, 20), (168, 24, 40))

    centre = 42.0
    m = st.mesh("Portal")
    v = Vox(5)
    cell = 2.6
    for i in range(-15, 16):
        for k in range(-15, 16):
            r, a = math.hypot(i, k) * cell, math.atan2(k, i)
            if 27.5 <= r <= 35.5:
                trim = r < 29.8 or r > 33.6
                for j in ((-1, 0, 1) if not trim else (-1, 0)):
                    v.cells[i, j, k] = "gold" if trim else ("cn_ring" if math.floor(a / (TAU / 24)) % 2 else "cn_violet")
    vemit(v, m, cell, (0, 76, centre), vary=0.12)
    for n in range(12):  # keystones with a star of light
        a = TAU * n / 12 + TAU / 24
        d = V((math.cos(a), 0, math.sin(a)))
        turn = Matrix.Rotation(-a, 3, "Y")
        p = V((0, 76, centre)) + d * 35.6
        if p.z < 4:
            continue
        m.box((5, 6, 5.4), p, "gold", 5, turn)
        m.box((2.2, 0.8, 2.2), p + V((0, -3.2, 0)), "cn_glow", 3, turn)
        m.box((3, 2.4, 2.4), p + d * 3.6, "cn_goldL", 3, turn)
    cell = 1.9
    for i in range(-15, 16):
        for k in range(-15, 16):
            r, a = math.hypot(i, k) * cell, math.atan2(k, i)
            if r > 28.5:
                continue
            swirl = (a / math.pi + r / 15.0 + 0.12 * wobble((i, k, 0), 0.3, 3.0)) % 1.0
            mat = ("cn_galP" if swirl < 0.22 else "cn_cloudL" if swirl < 0.3 else "cn_galC" if 0.52 < swirl < 0.7 else
                   "cn_cloudV" if swirl < 0.42 or 0.7 <= swirl < 0.82 else "cn_space")
            if r > 24 and mat == "cn_space" and wobble((i, k, 2), 0.2, 4.0) > 0.1:
                mat = "cn_cloudV"
            if r < 6:
                mat = "cn_glow" if r < 3.6 else "cn_goldL"
            x, z = i * cell, centre + k * cell
            if z < 0:
                continue
            m.quad([(x - cell / 2, 78, z - cell / 2), (x + cell / 2, 78, z - cell / 2), (x + cell / 2, 78, z + cell / 2), (x - cell / 2, 78, z + cell / 2)], mat, 1)
    for n in range(34):
        r, a = rnd.uniform(7, 27), rnd.uniform(0, TAU)
        x, z = math.cos(a) * r, centre + math.sin(a) * r
        big = rnd.choice((0.8, 1.2, 1.8))
        m.box((big * 1.6, 0.4, big * 0.45), (x, 77.6, z), "cn_glow" if n % 2 else "white", 3)
        m.box((big * 0.45, 0.4, big * 1.6), (x, 77.6, z), "cn_glow" if n % 2 else "white", 3)
    st.export(m)

    m = st.mesh("Monument")
    for n, (w, d, z) in enumerate(((56, 17, 0), (44, 15, 6), (34, 13, 12))):
        m.box((w, d, 6), (0, 69.5 + n, z + 3), "cn_ring" if n % 2 == 0 else "cn_violet", 4)
        m.box((w + 1.4, d + 1.4, 1.2), (0, 69.5 + n, z + 6), "gold", 4)
        for k in range(-int(w // 12), int(w // 12) + 1):
            m.box((2.6, 0.6, 2.6), (k * 6, 69.5 + n - d / 2 - 0.2, z + 2.8), "cn_goldL", 3, Matrix.Rotation(math.radians(45), 3, "Y"))
    v = Vox(5)
    rex(v, "gold", "sk_goldB", "cn_goldL", "cn_cyan", "cn_pink")
    vemit(v, m, 1.3, (5.0, 70, 19.2), tile=2.6, vary=0.1, rot=Matrix.Rotation(math.radians(103), 3, "Z"))
    st.export(m)

    def post17(m, x, y, s):
        m.box((5.4, 5.4, 2.4), (x, y, 1.2), "cn_ring", 2.7)
        m.box((2.4, 2.4, 31), (x, y, 17), "gold", 4)
        for z in (7, 17, 27):
            m.box((3.2, 3.2, 1.2), (x, y, z), "cn_ring", 3.2)
        v = Vox(3)
        v.ellipsoid((0, 0, 0), (2.4, 2.4, 2.4), lambda i, j, k: "cn_planet" if k % 2 else "cn_goldL")
        vemit(v, m, 1.0, (x, y, 35), vary=0.1)
        for n in range(16):
            t = TAU * n / 16
            m.box((0.8, 1.9, 0.5), (x + math.cos(t) * 4.4, y + math.sin(t) * 2.2, 35 + math.cos(t) * 1.6), "cn_ring", 2, Matrix.Rotation(t, 3, "Z"))

    def emblem17(v):
        def pick(i, k):
            r = math.hypot(i, k)
            band = k + i * 0.45
            if abs(band) < 1.0 and abs(i) <= 5 and (k < 0.5 or r > 3.4):
                return ("gold", True)
            if r <= 3.5:
                return "cn_planet" if int(k + 4) % 2 else "cn_goldL"
            return "white" if (i, k) in ((-4, 4), (4, 3), (-3, -5), (5, -3), (2, 5)) else None
        emblem_cells(v, pick)

    banner(st, "cn_cloth", "gold", "wave", post17, "gold", emblem17, ["cn_cloth", "cn_cyan", "gold", "cn_violet"])

    def pole17(m, s, y, n):
        x = s * 57
        m.box((2.6, 2.6, 1.2), (x, y, 0.6), "cn_ring", 2.6)
        m.box((1.3, 1.3, 20), (x, y, 10), "gold", 4)
        for z in (7, 14):
            m.box((1.9, 1.9, 0.6), (x, y, z), "cn_violet", 2)
        m.box((2.2, 2.2, 2.2), (x, y, 21.6), ("cn_planet", "cn_cyan", "cn_pink", "cn_cloudL")[n % 4], 2.2)
        m.box((4.2, 4.2, 0.35), (x, y, 21.6), "white", 4.2, Matrix.Rotation(s * 0.4, 3, "Y"))
        m.box((5, 0.8, 0.8), (s * 55.5, y, 18.6), "gold", 4)
        m.box((1.5, 1.5, 1.5), (s * 53.8, y, 16.4), "bulb", 2, Matrix.Rotation(math.radians(45), 3, "Y"))
        m.box((2.2, 2.2, 0.5), (s * 53.8, y, 17.5), "gold", 2.2)

    poles(st, pole17, ["cn_cloth", "cn_cyan", "gold", "cn_violet"], "gold")


STAGES = {13: (stage13, "Molten Core", 45000), 14: (stage14, "Sky Ruins", 45000), 15: (stage15, "Void Rift", 45000),
          16: (stage16, "Starfall Expanse", 45000), 17: (stage17, "Cosmic Nebula", 55000)}


# ------------------------------------------------------------------ preview only
def offset(n):
    return (n - 13) * 128


def meteor_kinds(kit, n):
    made = []
    for k in range(3):
        v = Vox(k + 1)
        pits = [((5.6, 3.6, 8), 2.4), ((-4, 5.8, 6), 2.4), ((0.5, -1, 12), 2.4), ((4.8, -5.2, 4.6), 2.3), ((-6.4, -2.4, 7), 2.4), ((-1.4, -6.6, 8.4), 2.4)]
        rock_ball(v, (0, 0, 5.2), (7, 7, 6.8), pits[k:] + pits[:k], f"pit{n}", k + 2)
        m = Mesh(kit, f"Meteor{n}_{k}")
        v.emit(m, 1.25, (0, 0, 0.6), floor=0)
        ob = m.build()
        ob.location = (0, 0, -900)
        made.append(ob)
    return made


def preview(g, built):
    kit = Kit("Preview", PREVIEW, use=["dark"])
    for n in built:
        oy = offset(n)
        area = g.areas[f"Stage{n}"]
        for p in area.places:
            x, y, z = p["pos"]
            copy(g.roots[p["asset"]], (x, y + oy, z), math.radians(p["rot"]), p["scale"])
        kinds = meteor_kinds(kit, n)
        r, spots = random.Random(n * 3), []
        field = path_field([(curve(TRAILS[n]), 12)])
        for _ in range(60000):
            size = r.uniform(0.88, 1.16)
            rad = 9.2 * size
            x, y = r.uniform(-52 + rad, 52 - rad), r.uniform(-38, 58 - rad * 0.6)
            eyes = (-26, -6, 28) if n == 17 else (-26,)
            if math.hypot(x, y - 48) < rad + 9 or any(math.hypot(x - trail_x(n, e), y - e) < rad + 8 for e in eyes) or field(x, y) < rad - 3 or any(math.hypot(x - a, y - b) < rad + c + 5 for a, b, c in spots):
                continue
            spots.append((x, y, rad))
            copy(kinds[len(spots) % 3], (x, y + oy, 0), r.uniform(0, TAU), size)
            if len(spots) == 16:
                break
        print("stand-in meteors", n, len(spots))
        for x, y in ((3, -58), (8, -34)):
            man = Mesh(kit, "Dummy")
            man.box((2, 1, 2), (0, 0, 3), "shirt")
            man.box((1.2, 1.2, 1.2), (0, 0, 4.6), "skin")
            for s in (-1, 1):
                man.box((1, 1, 2), (s * 1.5, 0, 3), "skin")
                man.box((1, 1, 2), (s * 0.5, 0, 1), "pants")
            man.build().location = (x, y + oy, 0.27)
        text(f"Zone {n} - {STAGES[n][1]}", 5, (5.5, oy + BANNER_Y - 2.0, 24.3), "FFFFFF", width=42)
    for root in g.roots.values():  # the originals sit at the origin: put them away
        root.location = (0, 0, -900)
    filler = Mesh(kit, "Filler")
    for n in list(range(12, 19)):
        if n not in built and (n + 1 in built or n - 1 in built):
            quad_up(filler, -60, offset(n) - 68, 120, 128, -0.05, "void")
    filler.build()
    clouds(kit, [(-200, 900, 190, 2.4), (90, 820, 170, 3), (230, 240, 130, 2.2), (-90, 860, 180, 3), (200, -160, 130, 2.4)])


def trail_x(n, y):
    pts = curve(TRAILS[n])
    return min(pts, key=lambda p: abs(p[1] - y))[0]


def views(n):
    oy = offset(n)
    return {
        "entry": ((0, oy - 80, 10), (0, oy - 20, 17), 98),
        "inside": ((trail_x(n, -26), oy - 26, 10), (trail_x(n, 30) * 0.3, oy + 40, 17), 94),
        "high": ((-34, oy - 118, 108), (2, oy + 4, 6), 66),
        "wall": ((30, oy - 40, 16), (-66, oy + 14, 22), 88),
    }


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opts, chosen, i = {}, [], 0
    while i < len(args):
        if args[i] in ("--views", "--out"):
            opts[args[i][2:]] = args[i + 1]
            i += 2
            continue
        if args[i] == "--export":
            opts["export"] = True
        else:
            chosen.append(int(args[i]))
        i += 1
    built = sorted(chosen or STAGES)
    wanted = opts.get("views", "").split(",") if opts.get("views") else []
    real = built == sorted(STAGES) and (not wanted or "export" in opts)
    reset()
    light_scene()
    g = Group("StagesC", PALETTE, use=COMMON_USE)
    print("materials", len(g.kit.mats), "of 85")
    if not real:
        g.dir = os.path.join(tempfile.gettempdir(), "stagesc_preview_export")
        os.makedirs(g.dir, exist_ok=True)
    over = []
    for n in built:
        STAGES[n][0](g)
        area = g.areas[f"Stage{n}"]
        own = [a for a in g.assets if a.startswith(f"Stage{n}_")]
        total = sum(g.assets[p["asset"]]["tris"] for p in area.places)
        print(f"Stage{n}: {len(own)} models, {total} triangles with copies (limit {STAGES[n][2]})")
        for a in own:
            count = sum(p["asset"] == a for p in area.places)
            print(f"    {a}: {g.assets[a]['tris']} x {count}")
        if total > STAGES[n][2] or len(own) > 12:
            over.append(n)
    if over:
        print("OVER THE LIMIT:", over)
    if real:
        g.save()
    if wanted:
        out = opts.get("out") or os.path.join(tempfile.gettempdir(), "stagesc_renders")
        os.makedirs(out, exist_ok=True)
        preview(g, built)
        todo = []
        for name in wanted:
            if name == "row":
                todo.append(("row", (-430, 250, 330), (0, 256, -10), 62))
            elif name == "lane":
                todo.append(("lane", (6, -110, 48), (0, 230, 12), 72))
            elif name == "end":
                todo.append(("end", (trail_x(17, -6), offset(17) - 6, 11), (0, offset(17) + 70, 33), 84))
                todo.append(("end_near", (trail_x(17, 28), offset(17) + 28, 9), (0, offset(17) + 72, 34), 90))
            else:
                todo += [(f"S{n}_{name}", *views(n)[name]) for n in built]
        for name, pos, target, fov in todo:
            shot(os.path.join(out, name + ".png"), pos, target, fov)
            print("rendered", name)


if __name__ == "__main__":
    main()
