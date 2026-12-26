"""Stages 7 to 12: Crystal Hollow, Obsidian Abyss, Bone Desert, Mushroom Marsh, Sunken Reef, Thunder Plateau.

  bash tools/blender/style/run.sh tools/blender/style/stages_b.py                      builds and exports all six
  ... stages_b.py --stages 7,8 --render <dir> [--views entrance,inside,high,wall]     preview some stages
  ... stages_b.py --render <dir> --rows                                              the joints, three stages in a row

Only a run with all six stages writes assets/rebuild/StagesB (they share the sheet and the JSON). A run with fewer
stages exports into the render folder instead. Meteors, the dummy, clouds and lettering are preview only.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
from kit import *  # noqa: E402,F403
from area import Group  # noqa: E402
from rocks import rock_ball  # noqa: E402

BANNER_Y = -48
POLES_Y = (-38, -10, 18, 46)
SIDE = ((-1, "L"), (1, "R"))

SHARED = ["white", "cream", "red", "blue", "yellow", "purple", "teal", "orange", "pink", "dark", "bone", "boneD",
          "wood", "woodD", "woodL", "metal", "bulb"]
EXTRA = {
    "magenta": ("cloth", "D838C4"), "lime": ("cloth", "74CF2C"),
    # 7, Crystal Hollow
    "c7fA": ("rock", "A470E6"), "c7fB": ("rock", "D39CF2"), "c7pA": ("path", "E6D4F8"), "c7pB": ("path", "D8C0F3"),
    "c7edge": ("stud", "8650D0"), "c7wA": ("rock", "8157CA"), "c7wB": ("rock", "6B46B2"), "cyan": ("crystal", "3FE0F7"),
    "rose": ("crystal", "FF6FCB"), "violet": ("crystal", "BC6BFF"), "c7lamp": ("glow", "6FF4FF", "glow"),
    # 8, Obsidian Abyss
    "c8fA": ("crystal", "3E3794"), "c8fB": ("crystal", "4E3FA8"), "c8seam": ("glow", "FF3FD2", "glow"), "c8line": ("stud", "C83CC0"),
    "c8pA": ("path", "A193F5"), "c8pB": ("path", "8E7DEA"), "c8wA": ("rock", "463C98"), "c8wB": ("rock", "5E40AE"),
    "c8shard": ("crystal", "6F4BE0"), "c8rift": ("glow", "BE52FF", "glow"), "c8stone": ("tile", "928CDF"),
    # 9, Bone Desert
    "c9sA": ("grass", "FBD366"), "c9sB": ("grass", "F8B47E"), "c9pA": ("path", "E2904A"), "c9pB": ("path", "D38042"),
    "c9edge": ("stud", "A5522B"), "c9r1": ("rock", "C6482E"), "c9r2": ("rock", "EA7836"), "c9r3": ("rock", "F6AA52"),
    "c9cap": ("rock", "FFDA8E"), "cactusA": ("leaf", "4DBB45"), "cactusB": ("leaf", "379A3E"),
    # 10, Mushroom Marsh
    "c10fA": ("leaf", "2AB394"), "c10fB": ("leaf", "3FCBA2"), "c10water": ("crystal", "55D2F2"), "c10mudA": ("rock", "9C6442"),
    "c10mudB": ("rock", "83503B"), "c10moss": ("leaf", "69C536"), "c10pad": ("leaf", "93E44A"), "capR": ("leaf", "F2423D"),
    "capP": ("leaf", "A24CE8"), "capT": ("leaf", "1FC6DA"), "c10gill": ("glow", "CDFF66", "glow"),
    # 11, Sunken Reef
    "c11fA": ("cloth", "38C6D4"), "c11fB": ("cloth", "5ADFD9"), "c11sA": ("path", "FFE3A4"), "c11sB": ("path", "F8D088"),
    "c11rockA": ("rock", "3596C2"), "c11rockB": ("rock", "3E78BA"), "coral": ("leaf", "FF668A"), "tang": ("leaf", "FF9530"),
    "sponge": ("stud", "FFD235"), "weed": ("leaf", "2FC069"), "pearl": ("glow", "FFE6FF", "glow"),
    # 12, Thunder Plateau
    "c12fA": ("metal", "668ACE"), "c12fB": ("metal", "8490BA"), "c12pA": ("metal", "CEDBF6"), "c12mA": ("rock", "5A74B6"),
    "c12mB": ("rock", "4A62A2"), "c12cap": ("rock", "B2C6F0"), "copper": ("metal", "E5813A"), "cloudA": ("cloth", "A3ACEC"),
    "cloudB": ("cloth", "7F86D0"), "volt": ("glow", "FFE51A", "glow"),
}
TITLES = {7: "Crystal Hollow", 8: "Obsidian Abyss", 9: "Bone Desert", 10: "Mushroom Marsh", 11: "Sunken Reef", 12: "Thunder Plateau"}


# ====================================================================== shared pieces
def rng(*seed):
    return random.Random(zlib.crc32(repr(seed).encode()))


def turn_z(a):
    return Matrix.Rotation(a, 3, "Z")


def emit(m, v, cell, pos=(0, 0, 0), skip=None, floor=None, vary=0.25, rot=None, tile=None):
    """Vox.emit with a say in which faces are left out (skip(cell, normal)) because nobody can see them."""
    o, has = V(pos), v.cells
    per = max(1, round((tile or cell) / cell))
    rm = rot or Matrix.Identity(3)
    for (i, j, k), mat in has.items():
        for n, a, b in SIDES:
            front = (i + n[0], j + n[1], k + n[2])
            if front in has or (floor is not None and n[2] < 0 and k <= floor) or (skip and skip((i, j, k), n)):
                continue
            near = sum((front[0] + a[0] * s + b[0] * t, front[1] + a[1] * s + b[1] * t, front[2] + a[2] * s + b[2] * t) in has
                       for s, t in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            tone = 1 + (0.45 if n[2] > 0 else -0.8 if n[2] < 0 else 0) - near * 0.55 + wobble((i, j, k), 0.31, v.seed + 40) * vary * 3
            c = V((i, j, k)) + V(n) * 0.5
            p = [o + rm @ ((c + V(a) * s + V(b) * t) * cell) for s, t in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5))]
            u = (i * abs(a[0]) + j * abs(a[1]) + k * abs(a[2])) % per
            w = (i * abs(b[0]) + j * abs(b[1]) + k * abs(b[2])) % per
            m.quad(p, mat, max(0, min(2, round(tone))), (u / per, w / per, (u + 1) / per, (w + 1) / per))


def crystal(m, base, axis, length, width, mat, tip=0.32, twist=0.0, end=0.05):
    """A square prism with a pointed tip, growing from base along axis."""
    base = V(base)
    q = V(axis).normalized().to_track_quat("Z", "Y").to_matrix() @ turn_z(twist)
    ring = lambda h, z: [base + q @ V((x * h, y * h, z)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    low, mid, top = ring(width * 0.42, 0), ring(width * 0.5, length * (1 - tip)), ring(width * end, length)
    for i in range(4):
        j = (i + 1) % 4
        shade = (2, 1, 0, 1)[i]
        m.quad([low[i], low[j], mid[j], mid[i]], mat, shade)
        m.quad([mid[i], mid[j], top[j], top[i]], mat, min(2, shade + 1))
    m.quad(top, mat, 2)
    m.quad([low[3], low[2], low[1], low[0]], mat, 0)


class Wall:
    """A blocky wall in columns. out counts columns from the lane (0 is at x = +-60), j rows from y = -68."""

    def __init__(self, s, seed, height, mat, cell=4.0, outs=6):
        self.s, self.cell, self.outs = s, cell, outs
        self.rows = int(128 / cell)
        self.v = Vox(seed + s)
        self.h = {}
        for out in range(outs):
            for j in range(self.rows):
                h = self.h[out, j] = max(1, int(height(out, j)))
                for k in range(h):
                    self.set(out, j, k, mat(out, j, k, h))

    def key(self, out, j, k):
        return (out if self.s > 0 else -1 - out, j, k)

    def set(self, out, j, k, mat):
        self.v.cells[self.key(out, j, k)] = mat

    def drop(self, out, j, k):
        self.v.cells.pop(self.key(out, j, k), None)

    def has(self, out, j, k):
        return self.key(out, j, k) in self.v.cells

    def y(self, j):
        return -68 + (j + 0.5) * self.cell

    def j(self, y):
        return max(0, min(self.rows - 1, int((y + 68) // self.cell)))

    def x(self, depth):
        """World x of a point `depth` studs behind the lane edge."""
        return self.s * (60 + depth)

    def face(self, y, z):
        """Depth of the wall's face at (y, z), in studs behind the lane edge."""
        j, k = self.j(y), int(z // self.cell)
        for out in range(-1, self.outs):
            if self.has(out, j, k):
                return out * self.cell
        return self.outs * self.cell

    def top(self, depth, y):
        """Height of the ground on top of the wall there."""
        out, j = max(0, min(self.outs - 1, int(depth // self.cell))), self.j(y)
        k = 0
        while self.has(out, j, k):
            k += 1
        return k * self.cell

    def emit(self, m, vary=0.2):
        back = self.outs - 1 if self.s > 0 else -self.outs
        emit(m, self.v, self.cell, (self.s * 60 + self.cell / 2, -68 + self.cell / 2, self.cell / 2), lambda c, n: n[0] == self.s and c[0] == back, 0, vary)


def stepped(seed, s, base=5, rise=2, rough=2.6, low=4, high=11, every=2, run=3):
    """The usual cliff profile: (out, j) -> height in blocks, climbing away from the lane."""
    def height(out, j):
        h = base + out // every * rise + (out > 0) + round(wobble((out // 2, j / run, seed + s * 7.0), 0.9) * rough)
        return max(low, min(high, h))
    return height


def walls_solid(a):
    for s, _ in SIDE:
        a.solid((s * 72, -4, 20), (24, 128, 40))


def floor(m, trail, colour, path=None, edge=None, width=12, lift=0.4, y0=-68, y1=60, field=None):
    """4-stud squares, cut into 2-stud pieces along the jagged border of the trail.
    colour(x, y) -> (material, shade, pattern size). path(x, y) -> the same, for the trail."""
    field = field or (path_field([(trail, width)]) if path else (lambda x, y: 1e9))

    def kind(x, y):
        d = field(x, y)
        jag = 1.1 * wobble((x, y, 0), 0.37, 5.0)
        return "path" if d < jag - 0.4 else "edge" if d < jag + 2.0 else "floor"

    def piece(x, y, s, what):
        h = lift if what == "edge" else 0
        mat, shade, tile = colour(x, y) if what == "floor" else path(x, y) if what == "path" else edge(x, y)
        u, w = (x % tile) / tile, (y % tile) / tile
        d = s / tile
        m.quad([(x, y, h), (x + s, y, h), (x + s, y + s, h), (x, y + s, h)], mat, shade, (u, w, min(1, u + d), min(1, w + d)))
        return mat

    for x in range(-60, 60, 4):
        for y in range(y0, y1, 4):
            kinds = {(a, b): kind(x + a * 2 + 1, y + b * 2 + 1) for a in (0, 1) for b in (0, 1)}
            if len(set(kinds.values())) == 1 and kinds[0, 0] != "edge":
                piece(x, y, 4, kinds[0, 0])
                continue
            for (a, b), what in kinds.items():
                px, py = x + a * 2, y + b * 2
                mat = piece(px, py, 2, what)
                if what != "edge":
                    continue
                for dx, dy, q in ((2, 0, [(2, 0), (2, 2)]), (-2, 0, [(0, 2), (0, 0)]), (0, 2, [(2, 2), (0, 2)]), (0, -2, [(0, 0), (2, 0)])):
                    nx, ny = px + 1 + dx, py + 1 + dy
                    if not (-60 < nx < 60 and y0 < ny < y1) or kind(nx, ny) != "edge":
                        (ax, ay), (bx, by) = q
                        m.quad([(px + ax, py + ay, 0), (px + bx, py + by, 0), (px + bx, py + by, lift), (px + ax, py + ay, lift)], mat, 0, (0, 0, 0.5, 0.15))


def trail_points(points):
    return curve(points, 8)


def flat(m, x, y, w, d, mat, z=0.06, rot=0.0, shade=1):
    """One flat quad lying on the floor."""
    r = turn_z(rot)
    m.quad([V((x, y, z)) + r @ V((a * w / 2, b * d / 2, 0)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], mat, shade)


def banner(g, a, tag, icon, legend, colour, trim, post, bar, flags, bottom="teeth", extra=None):
    """Cloth banner across the lane with a pixel icon. post(m, x, y) builds one post at x = +-34.
    The game writes the zone name to the right of the icon."""
    m = Mesh(g.kit, tag + "_Banner")
    y = BANNER_Y
    for s in (-1, 1):
        post(m, s * 34, y)
        bunting(m, (s * 34, y, 30), (s * 60, y, 25), 3, flags, segs=8)
        a.solid((s * 34, y, 16), (3, 3, 32))
    m.box((68, 1.4, 1.4), (0, y, 31), bar, 4)
    hanging(m, 60, 13, (0, y - 0.9, 30.6), colour, trim, bottom)
    pixel_icon(m, icon, legend, (-23, y - 1.9, 24.2))
    if extra:
        extra(m, y)
    g.export(tag + "_Banner", m)
    a.place(tag + "_Banner")


def hanging(m, width, height, pos, mat, trim, bottom, cols=20, rows=4, wave=0.35):
    """Banner cloth with a top trim and its own kind of lower edge."""
    o = V(pos)
    yy = lambda t: math.sin(t * TAU * 1.5) * wave
    r = rng(mat, trim, bottom)
    step = width / cols

    def both(p, colour):
        m.quad(p, colour, 1)
        m.quad([p[1], p[0], p[3], p[2]], colour, 1)

    for i in range(cols):
        a, b = i / cols, (i + 1) / cols
        xa, xb = (a - 0.5) * width, (b - 0.5) * width
        q = lambda za, zb, na=xa, nb=xb: [o + V((na, yy(a), za)), o + V((nb, yy(b), za)), o + V((xb, yy(b), zb)), o + V((xa, yy(a), zb))]
        for j in range(rows):
            both(q(-height * (j + 1) / rows, -height * j / rows), trim if j == 0 else mat)
        z = -height
        if bottom == "teeth":
            both(q(z - 2.6, z, (xa + xb) / 2 - 0.1, (xa + xb) / 2 + 0.1), trim)
        elif bottom == "steps":  # blocky scallops
            both(q(z - 1.1, z), trim)
            both(q(z - 2.3, z - 1.1, xa + step * 0.25, xb - step * 0.25), trim)
        elif bottom == "ragged":
            drop = r.uniform(0.8, 3.4)
            both(q(z - drop, z, xa + step * 0.1, xa + step * 0.55), trim)
            both(q(z - drop * 0.45, z, xa + step * 0.55, xb), mat)
        elif bottom == "wave":
            d = 1.4 + math.sin(i / cols * TAU * 4) * 1.0
            both(q(z - d, z), mat)
            both(q(z - d - 0.9, z - d), trim)
        elif bottom == "tabs":
            if i % 2 == 0:
                both(q(z - 2.4, z, xa + 0.2, xb - 0.2), mat)
                both(q(z - 3.2, z - 2.4, xa + 0.2, xb - 0.2), trim)
            both(q(z - 0.6, z), trim)
        elif bottom == "hazard":
            for k in range(2):
                both(q(z - (k + 1) * 1.3, z - k * 1.3), trim if (i + k) % 2 else "dark")


def pixel_icon(m, rows, legend, pos, cell=0.95):
    """rows: strings, top first; '.' is empty. A dark outline is added around the shape."""
    h, w = len(rows), max(len(r) for r in rows)
    on = {(c - (w - 1) / 2, (h - 1) / 2 - n): legend[ch] for n, row in enumerate(rows) for c, ch in enumerate(row) if ch != "."}
    o = V(pos)
    around = {(x + dx, z + dz) for x, z in on for dx in (-1, 0, 1) for dz in (-1, 0, 1)}
    for x, z in around:
        m.box((cell, 0.5, cell), o + V((x * cell, 0.25, z * cell)), "dark", 2, shade=1, skip="k")
    for (x, z), mat in on.items():
        m.box((cell, 0.7, cell), o + V((x * cell, -0.35, z * cell)), mat, 2, shade=1, skip="k")


def pole_line(g, a, tag, post, flags, wire="dark", top=19.6, sag=2.2, flagsag=3.0):
    """Wire poles down both walls. post(m, s, x, y, n) builds one."""
    m = Mesh(g.kit, tag + "_Poles")
    for s in (-1, 1):
        for n, y in enumerate(POLES_Y):
            post(m, s, s * 57, y, n)
            a.solid((s * 57, y, 10), (1.6, 1.6, 20))
            if n < 3:
                rope(m, (s * 57, y, top), (s * 57, y + 28, top), sag, wire)
                bunting(m, (s * 56, y, top - 1.4), (s * 56, y + 28, top - 1.4), flagsag, flags, segs=10)
    g.export(tag + "_Poles", m)
    a.place(tag + "_Poles")


def side_place(a, asset, s, x, y, z=0.0, rot=0.0, scale=1.0):
    """Places a wall-side prop. Props are modelled for the right wall (their lane side is -X)."""
    a.place(asset, (s * x, y, z), (0 if s > 0 else 180) + rot, scale)


def make(g, name, build, solids=(), **info):
    m = Mesh(g.kit, name)
    build(m)
    g.export(name, m, solids=solids, **info)


def vox(seed, fill):
    v = Vox(seed)
    fill(v)
    return v


# ====================================================================== stage 7, Crystal Hollow
CRYSTALS = ("cyan", "rose", "violet")


def crystal_bunch(m, pos, size, colour, seed, lean=(0, 0, 1), count=7):
    """A big crystal with smaller ones around it."""
    r = rng("bunch", seed)
    lean, pos = V(lean).normalized(), V(pos)
    crystal(m, pos - lean * 0.5, lean, size, size * 0.27, colour, twist=r.uniform(0, 1.5))
    for n in range(count - 1):
        a = TAU * n / (count - 1) + r.uniform(-0.3, 0.3)
        side = lean.orthogonal().normalized()
        side.rotate(Matrix.Rotation(a, 3, lean))
        d = (lean + side * r.uniform(0.45, 1.0)).normalized()
        length = size * r.uniform(0.38, 0.68)
        crystal(m, pos + side * size * 0.09, d, length, length * 0.3, colour if n % 3 else CRYSTALS[(CRYSTALS.index(colour) + 1) % 3], twist=r.uniform(0, 1.5))


def stage7(g):
    a, tag = g.area("Stage07"), "Stage07"
    trail = trail_points([(0, -68), (0, -56), (13, -32), (-4, -8), (-18, 16), (2, 40), (0, 60)])
    def base(x, y):  # lilac diamonds set in violet
        d = abs((x // 4) % 6 - 3) + abs((y // 4) % 6 - 3)
        return ("c7fB" if d < 2 or d == 4 else "c7fA"), 0 if wobble((x, y, 0), 0.09, 2) < -0.3 else 1, 4
    path = lambda x, y: (("c7pA", "c7pB")[(x // 4 + y // 4) % 2], 1, 4)
    edge = lambda x, y: ("c7edge", 0 if wobble((x, y, 0), 0.8) < 0 else 1, 4)
    field = path_field([(trail, 12)])

    m = Mesh(g.kit, tag + "_Floor")
    floor(m, trail, base, path, edge)
    r = rng(tag, "floor")
    for n in range(110):  # crystal chips and sparkles pushing through the floor
        x, y = r.uniform(-58, 58), r.uniform(-64, 56)
        if field(x, y) < 3.5:
            continue
        c = CRYSTALS[n % 3]
        if n % 4 == 0:  # sparkle: a small cross
            for w, d in ((2.2, 0.45), (0.45, 2.2)):
                flat(m, x, y, w, d, "white", 0.08 + w * 0.01)
        else:
            for k in range(2 + n % 2):
                crystal(m, (x + k * 0.8 - 0.8, y + (k % 2) * 0.7, 0), (r.uniform(-0.4, 0.4), r.uniform(-0.4, 0.4), 1), r.uniform(0.8, 1.5), 0.6, c)
    g.export(tag + "_Floor", m)
    a.place(tag + "_Floor")
    a.extra["trail"] = [[round(x, 1), round(y, 1)] for x, y in trail]

    # cave walls: bulging lips over hollows, cave mouths framed by crystal arches, stalactites, crystals on every ledge
    arches = ((-1, -24), (1, 4), (-1, 32), (1, -52))
    for s, letter in SIDE:
        def height(out, j, s=s):
            h = 6 + out // 2 * 2 + round(wobble((out // 2, j / 3.2, s * 5.0), 0.9) * 3.2)
            return max(5, min(11, h))
        mat = lambda out, j, k, h: "c7fA" if k == h - 1 and out > 0 else ("c7wA" if (j // 2 + k + out) % 2 else "c7wB")
        w = Wall(s, 70, height, mat)
        r = rng(tag, "wall", s)
        for j in range(w.rows):
            h = w.h[0, j]
            if wobble((j / 2.3, s * 3.0, 0), 1.0) > -0.05:  # an overhanging lip with a hollow under it
                w.set(-1, j, h - 1, "c7fA")
                w.set(-1, j, h - 2, "c7wA")
                for k in range(1, h - 2):
                    w.drop(0, j, k)
                    w.set(1, j, k, "c7wB")
        mouths = [ay for side, ay in arches if side == s]
        for ay in mouths:
            for j in range(w.rows):
                for k in range(6):
                    if (abs(w.y(j) - ay) / 9.5) ** 2 + (k * 4 / 19) ** 2 < 1:
                        for out in (-1, 0, 1):
                            w.drop(out, j, k)
                        w.set(2, j, k, "c7wB")
        m = Mesh(g.kit, f"{tag}_Wall{letter}")
        w.emit(m)
        for ay in mouths:  # light deep inside each cave mouth
            m.box((12, 20, 0.4), (w.x(6), ay, -0.2), "c7wA", 4)
            crystal_bunch(m, (w.x(8), ay, 0), 7, "violet", ("mouth", ay), (-s * 0.3, 0, 1), 6)
            m.box((0.4, 2.2, 2.2), (w.x(7.8), ay + 4.5, 7), "c7lamp", 2.2)
            m.box((0.4, 1.4, 1.4), (w.x(7.8), ay - 3.5, 10), "c7lamp", 2.2)
        for j in range(w.rows):  # stalactites under the lips
            if w.has(-1, j, w.h[0, j] - 2):
                z = (w.h[0, j] - 2) * 4
                for q in range(r.choice((1, 2, 2))):
                    crystal(m, (w.x(-2 + r.uniform(-1, 1)), w.y(j) + r.uniform(-1.5, 1.5), z + 0.3), (0, 0, -1), r.uniform(2.5, 6), r.uniform(1.0, 1.8), "c7wA" if q else CRYSTALS[j % 3], tip=0.75)
        for n in range(26):  # big crystals growing out of the face, towards the lane
            y = -64 + n * 4.9 + r.uniform(-1.5, 1.5)
            z = (2, 13, 7, 21, 4, 16)[n % 6] + r.uniform(-1, 2)
            d = w.face(y, z)
            if any(abs(y - ay) < 11 for ay in mouths) and z < 20:
                continue
            colour = CRYSTALS[(n + (s > 0)) % 3]
            lean = (-s * r.uniform(0.55, 1.0), r.uniform(-0.45, 0.45), r.uniform(0.35, 1.0))
            size = r.uniform(9, 13) if d > 1 else r.uniform(6, 8)
            if n % 9 == 4:
                size = 15 if d > 1 else 9
            crystal_bunch(m, (w.x(d + 0.6), y, z), size, colour, (s, n), lean, 6)
        for n in range(14):  # and along the top
            y = -63 + n * 9.3 + r.uniform(-2, 2)
            depth = r.choice((2, 6, 11, 15))
            crystal_bunch(m, (w.x(depth), y, w.top(depth, y)), r.uniform(8, 15), CRYSTALS[(n + 1) % 3], (s, "top", n), (-s * 0.15, r.uniform(-0.2, 0.2), 1), 6)
        g.export(f"{tag}_Wall{letter}", m)
        a.place(f"{tag}_Wall{letter}")
    walls_solid(a)

    # banner between two mine timbers crowned with crystals
    def post(m, x, y):
        m.box((2.4, 2.4, 32), (x, y, 16), "woodD", 4)
        m.box((4.6, 4.6, 2), (x, y, 1), "c7wB", 2.3)
        for z in (9, 20, 31):
            m.box((3, 3, 0.9), (x, y, z), "metal", 3)
        m.box((3.6, 3.6, 1.4), (x, y, 32.4), "woodL", 3.6)
        crystal_bunch(m, (x, y, 33), 8, "cyan", (x, "post"), (0, 0, 1), 6)
        m.beam((x, y, 25), (x - math.copysign(5, x), y, 31), 1.4, "woodD")

    icon = [".....c.....", "....ccw....", "....ccw....", ".r..ccc....", ".rw.ccc..v.", ".rrwccc.vv.", ".rrrccc.vw.", "..rrcccvvv.", "..rrcccvv..", ".ssssssss..", "ssssssssss."]
    banner(g, a, tag, icon, {"c": "cyan", "r": "rose", "v": "violet", "w": "white", "s": "c7wB"}, "purple", "teal", post, "woodD", ["teal", "pink", "white", "purple"], "teeth")

    # poles: mine timbers with a hanging lantern and a crystal cap
    def pole(m, s, x, y, n):
        m.box((1.5, 1.5, 20), (x, y, 10), "woodD", 4)
        m.box((2.4, 2.4, 1.2), (x, y, 0.6), "c7wB", 2.4)
        m.beam((x, y, 14.5), (x - s * 2.6, y, 18.4), 0.7, "woodD")
        m.box((5.4, 1.1, 1.1), (x - s * 2, y, 19), "wood", 4)
        lx = x - s * 4.2
        m.box((0.25, 0.25, 1.6), (lx, y, 17.8), "dark", 1)
        m.box((2.2, 2.2, 0.5), (lx, y, 16.9), "metal", 2.2)
        m.box((1.4, 1.4, 1.8), (lx, y, 15.7), "c7lamp", 2)
        m.box((2.2, 2.2, 0.5), (lx, y, 14.5), "metal", 2.2)
        for dx in (-0.85, 0.85):
            for dy in (-0.85, 0.85):
                m.box((0.3, 0.3, 2), (lx + dx, y + dy, 15.7), "dark", 1)
        crystal(m, (x, y, 20), (0, 0, 1), 3.6, 1.8, CRYSTALS[n % 3])
    pole_line(g, a, tag, pole, ["teal", "pink", "purple", "white"])

    # crystal arches standing against the walls
    def arch(m):
        r = rng("arch7")
        for n in range(15):
            t = math.pi * n / 14
            p = V((0.6, math.cos(t) * 9, 1 + math.sin(t) * 14))
            d = V((0, -math.sin(t) * 1.0, math.cos(t) * 0.9)) if n < 14 else V((0, 0, -1))
            colour = "violet" if n % 3 == 0 else "rose" if n % 3 == 1 else "cyan"
            crystal(m, p - d.normalized() * 2.4, d, 6.4, 2.7, colour, tip=0.35, twist=0.6)
            if n % 2 == 0:
                out = V((0, math.cos(t), math.sin(t)))
                crystal(m, p, out + V((-0.25, 0, 0)), r.uniform(3, 4.6), 1.4, "cyan" if n % 4 else "rose")
        for s in (-1, 1):
            for k in range(3):
                crystal(m, (0.4 - k * 0.7, s * (9 + k * 1.1), 0), (-0.2 * k, s * 0.25 * k, 1), 5.5 - k * 1.4, 2.2 - k * 0.3, CRYSTALS[k])
            m.box((4, 4, 1.4), (0.5, s * 9, 0.7), "c7wB", 2)
        m.box((1.2, 1.2, 1.6), (0, 0, 12.4), "c7lamp", 2)
        m.box((0.2, 0.2, 2), (0, 0, 14), "dark", 1)

    make(g, tag + "_Arch", arch, solids=[((0.5, 9, 3), (4, 4, 6), 0), ((0.5, -9, 3), (4, 4, 6), 0)])
    for s, y in arches:
        side_place(a, tag + "_Arch", s, 58, y)

    # mine rails along both sides, and carts full of crystals
    def rails(m):
        for n in range(42):
            m.box((4.6, 1.3, 0.3), (0, -62.5 + n * 3, 0.15), "woodD", 4)
        for x in (-1.5, 1.5):
            m.box((0.45, 126, 0.45), (x, -4, 0.52), "metal", 4)

    make(g, tag + "_Rails", rails)
    for s in (-1, 1):
        a.place(tag + "_Rails", (s * 55, 0, 0))

    def cart(m):
        for x in (-1.6, 1.6):
            for y in (-1.8, 1.8):
                m.box((0.6, 1.6, 1.6), (x, y, 1.55), "dark", 2)
                m.box((0.8, 0.6, 0.6), (x, y, 1.55), "metal", 2)
        m.box((3.6, 5.4, 0.6), (0, 0, 2.2), "woodD", 3)
        for s in (-1, 1):
            m.box((0.5, 6, 2.6), (s * 2.1, 0, 3.8), "wood", 3)
            m.box((4.7, 0.5, 2.6), (0, s * 2.9, 3.8), "wood", 3)
            m.box((0.7, 6.3, 0.5), (s * 2.1, 0, 5.2), "metal", 3)
            m.box((4.9, 0.7, 0.5), (0, s * 2.9, 5.2), "metal", 3)
        r = rng("cart")
        for n in range(11):
            crystal(m, (r.uniform(-1.3, 1.3), r.uniform(-2, 2), 3.4), (r.uniform(-0.5, 0.5), r.uniform(-0.5, 0.5), 1), r.uniform(2.6, 4.8), r.uniform(1, 1.5), CRYSTALS[n % 3])

    make(g, tag + "_Cart", cart, solids=[((0, 0, 3), (5, 6.4, 6), 0)])
    for s, y in ((1, -31), (-1, 7), (1, 36)):
        a.place(tag + "_Cart", (s * 55, y, 0.3))

    # split geodes lying at the foot of the walls
    def geode(m):
        v = Vox(77)
        v.ellipsoid((0, 0, 2.4), (3.6, 4.2, 3.8), lambda i, j, k: "c7wA" if (i + j + k) % 2 else "c7wB", 0.2)
        v.cut(lambda i, j, k: k < 0 or i < -1)
        v.carve((-2, 0, 2.4), (3.2, 3, 2.8), "violet")
        v.emit(m, 1.0, (0.4, 0, 0.5), floor=0)
        r = rng("geode")
        for n in range(16):
            crystal(m, (0.8 + r.uniform(-0.5, 0.5), r.uniform(-2.2, 2.2), r.uniform(0.8, 4)), (-1, r.uniform(-0.6, 0.6), r.uniform(-0.2, 0.9)), r.uniform(2, 3.8), r.uniform(0.8, 1.4), ("cyan", "rose", "white")[n % 3])

    make(g, tag + "_Geode", geode, solids=[((1, 0, 3), (5, 8, 6), 0)])
    for s, y in ((-1, -54), (1, -12), (-1, 18), (1, 52)):
        side_place(a, tag + "_Geode", s, 57, y)

    # a floor lantern cluster: standing crystals beside the trail edge of the lane
    def cluster(colour):
        def build(m):
            m.box((3.6, 3.6, 0.9), (0, 0, 0.45), "c7wA", 1.8)
            crystal_bunch(m, (0, 0, 0.6), 9, colour, ("floor", colour), (0, 0, 1), 8)
        return build

    for colour, name in (("cyan", "ClusterCyan"), ("rose", "ClusterRose")):
        make(g, f"{tag}_{name}", cluster(colour), solids=[((0, 0, 3), (4, 4, 6), 0)])
    for n, (s, y) in enumerate(((-1, -60), (1, -38), (-1, -8), (1, -20), (-1, 46), (1, 20))):
        side_place(a, f"{tag}_Cluster{('Cyan', 'Rose')[n % 2]}", s, 57, y, 0, n * 37)

    return base


# ====================================================================== stage 8, Obsidian Abyss
def stage8(g):
    a, tag = g.area("Stage08"), "Stage08"
    trail = trail_points([(0, -68), (0, -56), (-14, -34), (2, -12), (19, 12), (-2, 38), (0, 60)])
    field = path_field([(trail, 12)])

    def base(x, y):  # big glassy slabs, laid like bricks
        row = math.floor(y / 8)
        col = math.floor((x + 4 * (row % 2)) / 8)
        return ("c8fA" if rng(row, col).random() < 0.55 else "c8fB"), 1, 8

    path = lambda x, y: (("c8pA", "c8pB")[(x // 4 + y // 4) % 2], 1, 4)
    edge = lambda x, y: ("c8line", 0 if wobble((x, y, 0), 0.8) < 0 else 1, 4)

    m = Mesh(g.kit, tag + "_Floor")
    floor(m, trail, base, path, edge)
    r = rng(tag, "seams")
    for row in range(-9, 8):  # thin magenta seams between the slabs, some of them alight
        y = row * 8
        for x in range(-60, 60, 4):
            if y > -68 and field(x + 2, y) > 2.6:
                flat(m, x + 2, y, 4, 0.34, "c8seam" if wobble((x, y, 0), 0.09, 3) > 0.22 else "c8line", 0.05)
        for x in range(-60 - 4 * (row % 2), 61, 8):
            if -60 < x < 60:
                for yy in range(y, y + 8, 4):
                    if -68 <= yy < 60 and field(x, yy + 2) > 2.6:
                        flat(m, x, yy + 2, 0.34, 4, "c8seam" if wobble((x, yy, 0), 0.09, 3) > 0.22 else "c8line", 0.06)
    for n in range(46):  # chips of obsidian near the walls
        x, y = r.choice((-1, 1)) * r.uniform(36, 58), r.uniform(-64, 56)
        for k in range(3):
            crystal(m, (x + r.uniform(-1.2, 1.2), y + r.uniform(-1.2, 1.2), 0), (r.uniform(-0.6, 0.6), r.uniform(-0.6, 0.6), 1), r.uniform(0.7, 1.5), 0.7, ("c8shard", "violet", "c8wB")[k])
    g.export(tag + "_Floor", m)
    a.place(tag + "_Floor")
    a.extra["trail"] = [[round(x, 1), round(y, 1)] for x, y in trail]

    # walls: a low jagged base bristling with tall shards, split by glowing rifts
    rifts = {-1: (-36, 6, 40), 1: (-52, -16, 24, 50)}
    for s, letter in SIDE:
        def height(out, j, s=s):
            if out == 0:  # a broken, toothy front
                return max(1, min(7, 3 + round(wobble((j / 1.35, s * 9.0, 0), 1.0) * 6)))
            h = 3 + out // 2 + round(wobble((out / 1.6, j / 1.7, s * 4.0), 0.9) * 2.6) + (out > 0)
            return max(4 if out < 2 else 3, min(8, h))
        w = Wall(s, 80, height, lambda out, j, k, h: "c8wB" if wobble((out, j, k), 0.37, 8) > 0.12 else "c8wA")
        m = Mesh(g.kit, f"{tag}_Wall{letter}")
        w.emit(m)
        r = rng(tag, "wall", s)
        for n in range(30):  # the tall crown of shards: the silhouette of the stage
            y = -65 + n * 4.25 + r.uniform(-1.5, 1.5)
            depth = r.uniform(3, 20)
            z = w.top(depth, y) - 3
            big = n % 3 == 0
            length = r.uniform(22, 30) if big else r.uniform(11, 20)
            mat = ("c8shard", "c8wB", "violet", "c8wA", "c8shard")[n % 5]
            lean = (-s * r.uniform(-0.12, 0.3), r.uniform(-0.3, 0.3), 1)
            crystal(m, (w.x(depth), y, z), lean, length, length * (0.2 if big else 0.24), mat, tip=r.uniform(0.45, 0.7), twist=r.uniform(0, 1.5))
            for q in range(2):
                crystal(m, (w.x(depth + r.uniform(-2, 2)), y + r.uniform(-3, 3), z), (-s * r.uniform(-0.2, 0.55), r.uniform(-0.6, 0.6), 1), length * r.uniform(0.35, 0.6), length * 0.12,
                        ("c8shard", "violet", "c8wB")[(n + q) % 3], tip=0.6, twist=r.uniform(0, 1.5))
        for n in range(24):  # smaller spikes jutting from the face
            y = -64 + n * 5.3 + r.uniform(-2, 2)
            if any(abs(y - ry) < 5 for ry in rifts[s]):
                continue
            z = (2, 11, 6, 15)[n % 4] + r.uniform(-1, 1)
            d = w.face(y, z)
            for q in range(3):
                crystal(m, (w.x(d + 0.6), y + r.uniform(-1.5, 1.5), z + r.uniform(-1, 1)), (-s * r.uniform(0.4, 0.9), r.uniform(-0.6, 0.6), r.uniform(0.4, 1.2)),
                        r.uniform(4, 8.5) * (1 if d > 1 else 0.7), r.uniform(1.6, 2.6), ("c8shard", "c8wB", "magenta" if n % 3 == 0 else "violet")[q], tip=0.6)
        for ry in rifts[s]:  # zigzag rifts glowing from inside
            prev, z = ry, 0.2
            top = 22
            while z < top:
                nz = z + r.uniform(2.4, 3.8)
                ny = ry + r.uniform(-2.6, 2.6)
                d = min(w.face(prev, (z + nz) / 2), w.face(ny, (z + nz) / 2))
                if d >= w.outs * 4:
                    break
                p, q = V((w.x(d - 0.35), prev, z)), V((w.x(d - 0.35), ny, nz))
                width = 1.5 * (1 - z / (top + 6))
                m.beam(p + V((s * 0.3, 0, 0)), q + V((s * 0.3, 0, 0)), width + 0.7, "dark")
                back = V((s * (width * 0.5 + 0.25), 0, 0))
                m.beam(p - back, q - back, max(0.6, width * 0.75), "c8rift")
                prev, z = ny, nz
            px, py = s * 60.0, ry  # the crack runs on into the floor
            for k in range(4):
                nx, ny = px - s * 2.1, ry + (1.6 if k % 2 == 0 else -1.2)
                m.beam((px, py, 0.02), (nx, ny, 0.02), 0.75 - k * 0.12, "c8rift")
                px, py = nx, ny
        g.export(f"{tag}_Wall{letter}", m)
        a.place(f"{tag}_Wall{letter}")
    walls_solid(a)

    def post(m, x, y):
        s = math.copysign(1, x)
        crystal(m, (x, y, 0), (0, 0, 1), 37, 3.6, "c8shard", tip=0.25, twist=0.7)
        for k, (dx, dy, h) in enumerate(((2.2, 0.6, 14), (-1.9, 0.9, 9), (0.4, -2.0, 7), (s * 3.2, -0.6, 8))):
            crystal(m, (x + dx, y + dy, 0), (dx * 0.09, dy * 0.09, 1), h, 2.0, "c8wB" if k % 2 else "violet", tip=0.45)
        for z in (12, 24):
            m.box((3.8, 3.8, 0.8), (x, y, z), "c8seam", 4)

    icon = [".....m.....", "..v..m..v..", "..v.mmm.v..", "..vvmwmvv..", "v..mwwwm..v", "vv.mwdwm.vv", ".vvmwwwmvv.", "..vvmwmvv..", "...vmmmv...", "....vmv....", ".....v....."]
    banner(g, a, tag, icon, {"m": "c8seam", "v": "violet", "w": "white", "d": "dark"}, "magenta", "purple", post, "c8wB", ["magenta", "purple", "teal", "white"], "ragged")

    # poles: obsidian obelisks with a gem hovering over each
    def pole(m, s, x, y, n):
        m.box((3.4, 3.4, 1.4), (x, y, 0.7), "c8stone", 3.4)
        for k, (size, z, h) in enumerate(((2.2, 1.4, 7), (1.8, 8.4, 7), (1.4, 15.4, 4.6))):
            m.box((size, size, h), (x, y, z + h / 2), "c8wB" if k % 2 else "c8wA", 4)
            m.box((size + 0.6, size + 0.6, 0.6), (x, y, z + h), "c8stone", 3)
        m.box((1.2, 1.2, 1.2), (x, y, 20.9), "c8rift", 2)
        crystal(m, (x, y, 23.6), (0, 0, 1), 2.6, 2.2, "magenta", tip=0.9, twist=0.78)
        crystal(m, (x, y, 23.6), (0, 0, -1), 1.8, 2.2, "magenta", tip=0.9, twist=0.78)
    pole_line(g, a, tag, pole, ["magenta", "purple", "teal", "magenta"])

    # broken pillars of something ancient
    def shaft(m, x, y, z, height, lean=0.0):
        k = 0
        while k * 3 < height - 0.1:
            h = min(3, height - k * 3)
            turn = turn_z(0.12 * ((k % 3) - 1))
            c = V((x + lean * k * 3, y, z + k * 3 + h / 2))
            m.box((3.4, 3.4, h - 0.18), c, "c8stone", 3.4, turn)
            for dx, dy in ((1.8, 0), (-1.8, 0), (0, 1.8), (0, -1.8)):
                m.box((1.0 if dy else 0.5, 1.0 if dx else 0.5, h - 0.18), c + turn @ V((dx, dy, 0)), "c8wB", 4, turn)
            k += 1

    def pillar(m):
        m.box((5.6, 5.6, 1.6), (0, 0, 0.8), "c8wB", 2.8)
        m.box((4.6, 4.6, 0.8), (0, 0, 2), "c8stone", 2.3)
        shaft(m, 0, 0, 2.4, 16)
        m.box((4.6, 4.6, 0.6), (0, 0, 12), "c8rift", 2.3)
        r = rng("pillar")
        for n in range(8):  # the snapped top
            h = r.uniform(0.6, 3.6)
            m.box((1.3, 1.3, h), ((n % 3 - 1) * 1.2, (n // 3 - 1) * 1.2, 18.4 + h / 2), "c8stone", 2)

    make(g, tag + "_Pillar", pillar, solids=[((0, 0, 9), (5.6, 5.6, 18), 0)])

    def stump(m):
        m.box((5.6, 5.6, 1.6), (0, 0, 0.8), "c8wB", 2.8)
        shaft(m, 0, 0, 1.6, 7)
        m.box((4.4, 4.4, 0.5), (0, 0, 6), "c8rift", 2.2)
        for k, (yy, rot) in enumerate(((6.0, 0.25), (9.6, -0.2))):  # fallen drums
            turn = turn_z(rot) @ Matrix.Rotation(math.pi / 2, 3, "X")
            m.box((3.4, 3.4, 3), (0.4 * k, yy, 1.7), "c8stone", 3.4, turn)
            m.box((4, 4, 0.7), (0.4 * k, yy, 1.7), "c8wB", 4, turn)
        for n in range(3):
            m.box((1.4, 1.2, 1), (-1.5 + n, -4 - n * 0.6, 0.5), "c8stone", 2, turn_z(n * 0.8))

    make(g, tag + "_Stump", stump, solids=[((0, 0, 4), (5.6, 5.6, 8), 0), ((0.2, 7.8, 1.7), (3.8, 7, 3.4), 0)])
    for s, y in ((-1, -54), (1, -30), (-1, 22), (1, 40)):
        side_place(a, tag + "_Pillar", s, 56.5, y)
    for s, y in ((1, -4), (-1, -20), (1, -62)):
        side_place(a, tag + "_Stump", s, 56.5, y, 0, 0 if y != -62 else 8)

    def cluster(m):
        r = rng("cluster8")
        m.box((3.6, 5, 0.8), (0.6, 0, 0.4), "c8wB", 2.5)
        for n in range(11):
            p = (r.uniform(-0.6, 2), r.uniform(-2.4, 2.4), 0)
            crystal(m, p, (r.uniform(-0.25, 0.3), p[1] * 0.14, 1), r.uniform(3, 11 if n < 4 else 6), r.uniform(1.2, 2.2), ("c8shard", "violet", "c8wB", "magenta")[n % 4], tip=0.5, twist=n)
        m.box((0.3, 3.6, 0.3), (-1.3, 0, 0.82), "c8rift", 4)

    make(g, tag + "_Spikes", cluster, solids=[((0.8, 0, 3), (3.6, 5, 6), 0)])
    for n, (s, y) in enumerate(((-1, -62), (-1, -2), (1, 14), (-1, 46), (1, 54), (-1, -36))):
        side_place(a, tag + "_Spikes", s, 57, y, 0, (n % 3 - 1) * 12)

    # shards adrift above the walls
    def floater(m):
        crystal(m, (0, 0, 0), (0, 0, 1), 10, 5.4, "violet", tip=0.75, twist=0.3)
        crystal(m, (0, 0, 0), (0, 0, -1), 6, 5.4, "c8shard", tip=0.8, twist=0.3)
        m.box((6.2, 6.2, 0.8), (0, 0, 0), "c8seam", 4, turn_z(0.3))
        r = rng("floater")
        for n in range(8):
            t = TAU * n / 8
            size = r.uniform(0.8, 1.8)
            m.box((size, size, size), (math.cos(t) * 6.4, math.sin(t) * 6.4, r.uniform(-2.5, 2.5)), "c8wB" if n % 3 else "magenta", 2, turn_z(t) @ Matrix.Rotation(0.5, 3, "X"))

    make(g, tag + "_Floater", floater)
    for n, (s, x, y, z, k) in enumerate(((-1, 68, -40, 40, 1.1), (1, 70, -12, 46, 1.25), (-1, 72, 22, 47, 0.9), (1, 68, 40, 40, 0.85), (-1, 66, 56, 37, 0.7))):
        a.place(tag + "_Floater", (s * x, y, z), n * 33, k)
    return base


# ====================================================================== stage 9, Bone Desert
def niche(w, m, ay, half, height, depth, back, under, dome=True):
    """A hollow in a wall, arched or square, depth columns deep, with its own floor and back."""
    hit = []
    for j in range(w.rows):
        dy = abs(w.y(j) - ay) / half
        if dy >= 1:
            continue
        hit.append(j)
        for k in range(int(height // w.cell) + 1):
            if not dome or dy ** 2 + (k * w.cell / height) ** 2 < 1:
                for out in range(-1, depth):
                    w.drop(out, j, k)
                if w.has(depth, j, k):
                    w.set(depth, j, k, back)
    m.box((depth * w.cell, len(hit) * w.cell, 0.4), (w.x(depth * w.cell / 2), (w.y(hit[0]) + w.y(hit[-1])) / 2, -0.2), under, 4)


def stage9(g):
    a, tag = g.area("Stage09"), "Stage09"
    trail = trail_points([(0, -68), (0, -56), (10, -36), (21, -14), (4, 10), (-16, 32), (0, 60)])
    field = path_field([(trail, 12)])

    def phase(x, y):
        return (y + 9 * math.sin(x / 19) + 3 * wobble((x, y, 0), 0.05, 7)) / 5.6

    def base(x, y):  # rolling dunes: wavy bands of sand
        v = math.sin(phase(x + 2, y + 2))
        return ("c9sA" if v > -0.1 else "c9sB"), 2 if v > 0.82 else 0 if v < -0.86 else 1, 4

    path = lambda x, y: (("c9pA", "c9pB")[(x // 4 + y // 4) % 2], 1, 4)
    edge = lambda x, y: ("c9edge", 0 if wobble((x, y, 0), 0.8) < 0 else 1, 4)

    m = Mesh(g.kit, tag + "_Floor")
    floor(m, trail, base, path, edge)
    r = rng(tag, "floor")
    for x in range(-58, 60, 4):  # low ridges along the dune crests
        for n in range(-6, 6):
            y = -68.0
            while y < 60 and not (phase(x, y) < n * TAU + 2.2 <= phase(x, y + 1)):
                y += 1
            if y < 59 and field(x, y) > 4.5:
                m.box((4, 1.3, 0.45), (x, y, 0.2), "c9cap", 4, skip="b")
    for n in range(46):  # old bones and dry grass
        x, y = r.uniform(-57, 57), r.uniform(-64, 56)
        if field(x, y) < 4:
            continue
        turn = turn_z(r.uniform(0, 3.1))
        if n % 3 == 0:
            m.box((3, 0.55, 0.5), (x, y, 0.3), "bone", 3, turn)
            for e in (-1.6, 1.6):
                m.box((0.7, 1.1, 0.6), V((x, y, 0.3)) + turn @ V((e, 0, 0)), "bone", 1.1, turn)
        elif n % 3 == 1:
            for k in range(5):
                crystal(m, (x + r.uniform(-0.8, 0.8), y + r.uniform(-0.8, 0.8), 0), (r.uniform(-0.5, 0.5), r.uniform(-0.5, 0.5), 1), r.uniform(1, 2), 0.45, "c9r3" if k % 2 else "c9edge", tip=0.9)
        else:
            for k in range(3):
                q = r.uniform(0.6, 1.4)
                m.box((q, q, q * 0.6), (x + k * 1.2, y + r.uniform(-1, 1), q * 0.3), "c9r2" if k else "c9r1", 2, turn)
    g.export(tag + "_Floor", m)
    a.place(tag + "_Floor")
    a.extra["trail"] = [[round(x, 1), round(y, 1)] for x, y in trail]

    # walls: flat-topped sandstone mesas banded red and orange
    strata = ["c9r1", "c9r1", "c9r2", "c9r3", "c9r1", "c9r2", "c9r2", "c9r3", "c9r1", "c9r2", "c9r3", "c9r3"]
    ribs_at = ((1, -24), (1, 6), (1, 36))
    for s, letter in SIDE:
        def height(out, j, s=s):
            h = 6 + out // 2 * 2 + round(wobble((out / 4, j / 7.5, s * 3.3), 1.0) * 4)
            if out == 0:
                h = 3 + max(0, round(wobble((j / 2.6, s, 0.4), 1.0) * 5))
            return max(3, min(11, h))
        w = Wall(s, 90, height, lambda out, j, k, h: "c9cap" if k == h - 1 else strata[k % 12])
        m = Mesh(g.kit, f"{tag}_Wall{letter}")
        if s < 0:  # the dig: a long cut holding the skeleton
            niche(w, m, 4, 39, 30, 2, "c9edge", "c9sA", dome=False)
        else:
            for side, ay in ribs_at:
                niche(w, m, ay, 10, 22, 2, "c9edge", "c9sA")
        w.emit(m, vary=0.12)
        r = rng(tag, "wall", s)
        for j in range(w.rows):  # thin pale and dark seams between the rock layers
            for k in (1, 3, 5, 7):
                z = k * 4
                d = w.face(w.y(j), z - 2)
                if 0 <= d <= 4 and w.has(int(d // 4), j, k):
                    m.box((0.9, 4, 0.7), (w.x(d - 0.2), w.y(j), z), "c9cap" if k % 4 == 1 else "c9edge", 4)
        for n in range(26):  # rubble fallen at the foot
            y = -64 + n * 4.8 + r.uniform(-2, 2)
            if s < 0 and -35 < y < 43:
                continue
            d = max(0, w.face(y, 1))
            q = r.uniform(1.2, 3)
            m.box((q, q * r.uniform(0.8, 1.4), q * 0.7), (w.x(d - q * 0.3), y, q * 0.3), ("c9r1", "c9r2", "c9r3")[n % 3], 3, turn_z(r.uniform(0, 1.5)))
        for n in range(30):  # fossils showing in the rock
            y, z = r.uniform(-62, 54), r.uniform(5, 23)
            d = w.face(y, z)
            if not 0 <= d <= 8 or (s < 0 and -36 < y < 44):
                continue
            x = w.x(d - 0.3)
            if n % 3 == 0:  # a curled shell
                for i, (dy, dz) in enumerate(((0, 0), (0.8, 0), (0.8, 0.8), (0, 0.8), (-0.8, 0.8), (-0.8, 0), (-0.8, -0.8), (0, -0.8), (0.8, -0.8), (1.6, -0.8), (1.6, 0), (1.6, 0.8))):
                    m.box((0.6, 0.75, 0.75), (x, y + dy, z + dz), "c9cap" if i % 2 else "bone", 2)
            else:
                t = r.uniform(-0.5, 0.5)
                m.beam((x, y - 1.8, z - t * 2), (x, y + 1.8, z + t * 2), 0.6, "bone")
                for e in (-1.8, 1.8):
                    m.box((0.7, 1, 1), (x, y + e, z + t * 2 * (1 if e > 0 else -1)), "boneD", 2)
        g.export(f"{tag}_Wall{letter}", m)
        a.place(f"{tag}_Wall{letter}")
    walls_solid(a)

    # the giant skeleton. Local: the wall's lane edge is x = 0, the lane is -X
    def skeleton(m):
        spine = [(5, -34, 4), (5, -27, 9), (4, -18, 17), (3, -8, 21), (3, 4, 21.5), (3, 14, 20), (3, 21, 21), (3, 26, 25)]
        for (p, q), n in zip(zip(spine, spine[1:]), range(9)):
            p, q = V(p), V(q)
            count = max(2, int((q - p).length / 2.6))
            for k in range(count):
                c = p.lerp(q, k / count)
                size = 1.3 if n == 0 else 2.0 if n == 1 else 2.7
                m.box((size, size * 0.85, size), c, "bone", size)
                m.box((0.8, 0.8, size * 0.9), c + V((0, 0, size * 0.8)), "boneD", 2)
        for n in range(8):  # ribs curving out over the dig
            y = -12 + n * 4.1
            drop = 1.0 - abs(n - 3.5) * 0.07
            pts = [V((3, y, 20.5)), V((0, y + 0.3, 19.5)), V((-2.4, y + 0.8, 15.5)), V((-3.2, y + 1.2, 10)), V((-2.4, y + 1.2, 21 - 17 * drop))]
            for k, (p, q) in enumerate(zip(pts, pts[1:])):
                m.beam(p, q, 1.55 - k * 0.2, "bone" if n % 2 else "boneD")
        for y, z in ((-13, 17), (18, 18)):  # legs
            for knee, ankle, foot in (((-1, y + 4, 10), (-1, y - 1, 2.6), (-2.5, y + 2.6, 0.7)),):
                m.beam((2, y, z), knee, 2.6, "bone")
                m.box((3, 3, 3), knee, "boneD", 3)
                m.beam(knee, ankle, 1.9, "bone")
                m.box((2.2, 2.2, 2.2), ankle, "boneD", 2.2)
                for t in (-1.3, 0, 1.3):
                    m.beam(ankle, (foot[0] + abs(t) * 0.3, foot[1] + t + 1, foot[2]), 0.9, "bone")
                    m.box((0.6, 0.6, 0.6), (foot[0] + abs(t) * 0.3, foot[1] + t + 1.5, 0.35), "dark", 1)
        # the skull in side view, facing +Y
        side = ["....BBBBBB..........",
                "..BBBBBBBBBB........",
                ".BBBDDBBBBBBBBBB....",
                "BBBDDDDBBDBBBBBBBBB.",
                "BBBDDDDBBDDBBBBBDBBB",
                "BBBBDDBBBBBBBBBBBBBB",
                "BBBBBBBBBBBBBBBBBBB.",
                ".BBBBDDWDWDWDWDWDW..",
                ".BBBDDDDDDDDDDDD....",
                ".BBBBDWDWDWDWDWD....",
                "..bbbbbbbbbbbbbbb...",
                "...bbbbbbbbbbbb....."]
        v = Vox(3)
        for row, line in enumerate(side):
            for col, ch in enumerate(line):
                if ch == ".":
                    continue
                for i in range(4):
                    if ch == "D":  # a hole right through the near side, dark at the back
                        if i >= 2:
                            v.cells[i, col, -row] = "dark" if i == 2 else "boneD"
                        continue
                    if ch == "W" and i not in (0, 3):
                        continue
                    edged = ch == "b" or row >= 6 or (row == 5 and col > 6)
                    v.cells[i, col, -row] = "white" if ch == "W" else "boneD" if edged else "bone"
        v.emit(m, 1.05, (-1.4, 25.5, 30.4), vary=0.12)

    make(g, tag + "_Skeleton", skeleton)
    a.place(tag + "_Skeleton", (-60, 4, 0), 180)

    # pairs of great ribs arching over hollows in the other wall
    def rib_arch(m):
        for k, off in enumerate((0.0, 3.2)):
            for s in (-1, 1):
                pts = [V((off - 1.5, s * (9 - k * 1.2), 0)), V((off - 2, s * (10.2 - k * 1.2), 6)), V((off - 2, s * (9 - k), 12)), V((off - 1.5, s * (5.6 - k), 17)), V((off - 1, s * 1.0, 19.5 - k * 2))]
                for n, (p, q) in enumerate(zip(pts, pts[1:])):
                    m.beam(p, q, 2.3 - n * 0.38 - k * 0.3, "bone" if k == 0 else "boneD")
                    m.box((2.6 - n * 0.4,) * 3, p, "boneD", 3)
        m.box((3, 3.4, 2.4), (-0.6, 0, 19.6), "bone", 3)
        for n in range(5):  # a small skull hanging in the arch
            pass
        m.box((2, 4, 3), (-0.6, 0, 16.4), "bone", 2)
        for s in (-1, 1):
            m.box((0.5, 1.1, 1.1), (-1.7, s * 1.0, 16.8), "dark", 1)
            m.beam((-0.6, s * 1.8, 17.4), (-1.4, s * 4, 19), 0.8, "boneD")
        m.box((0.5, 2.2, 0.7), (-1.7, 0, 15.3), "dark", 1)
        m.box((0.3, 0.3, 2), (-0.6, 0, 18.6), "dark", 1)

    make(g, tag + "_RibArch", rib_arch, solids=[((0, 8.6, 3), (5, 3.4, 6), 0), ((0, -8.6, 3), (5, 3.4, 6), 0)])
    for s, y in ribs_at:
        side_place(a, tag + "_RibArch", s, 60, y)

    def cactus(m):
        v = Vox(12)
        col = lambda i, j, k: "cactusA" if (i + j) % 2 else "cactusB"
        v.box((-1, -1, 0), (0, 0, 10), col)
        for s, base_k, top_k in ((-1, 3, 8), (1, 5, 9)):
            lo, hi = sorted((s * 1 - (s < 0), s * 3 - (s < 0)))
            v.box((lo, -1, base_k), (hi, 0, base_k + 1), col)
            far = sorted((s * 2 - (s < 0), s * 3 - (s < 0)))
            v.box((far[0], -1, base_k), (far[1], 0, top_k), col)
        v.emit(m, 1.25, (0.6, 0.6, 0.6), floor=0, vary=0.2)
        m.box((1.8, 1.8, 0.8), (0, 0, 14.2), "pink", 1.8)
        m.box((0.7, 0.7, 0.5), (0, 0, 14.8), "yellow", 1)
        for k in range(1, 11, 2):
            for dx, dy in ((1.3, 0.3), (-1.3, -0.3), (0.3, -1.3), (-0.3, 1.3)):
                m.box((0.22, 0.22, 0.22) if dx else (0.2, 0.2, 0.2), (dx, dy, k * 1.25), "cream", 1)

    make(g, tag + "_Cactus", cactus, solids=[((0, 0, 7), (3, 3, 14), 0)])
    for s, y, z_depth, k in ((-1, -56, 9, 1.0), (-1, 50, 12, 1.2), (1, -52, 6, 1.1), (1, -10, 11, 0.9), (1, 22, 14, 1.25), (1, 56, 6, 0.9), (-1, -44, 17, 1.3), (-1, 18, 14, 1.0), (-1, -12, 15, 0.8)):
        # on the wall tops
        def top_of(s=s, y=y, depth=z_depth):
            h = 6 + min(5, int(depth // 4)) // 2 * 2 + round(wobble((min(5, int(depth // 4)) / 4, int((y + 68) // 4) / 7.5, s * 3.3), 1.0) * 4)
            return max(3, min(11, h)) * 4
        a.place(tag + "_Cactus", (s * (60 + z_depth // 4 * 4 + 2), y, top_of()), y * 7, k)
    for s, y, k in ((-1, -61, 0.8), (1, -62, 0.65), (1, 48, 0.75), (-1, 55, 0.6)):
        a.place(tag + "_Cactus", (s * 55.5, y, 0), y * 11, k)

    def skull(m):
        v = Vox(14)
        v.ellipsoid((0, 0, 3), (3, 2.6, 2.6), "bone")
        v.box((-6, -1, 1), (-2, 1, 3), "bone")
        v.box((-6, -1, 0), (-2, 1, 0), "boneD")
        v.ellipsoid((2.5, 0, 4), (1.4, 4, 3.2), "boneD")
        for s in (-1, 1):
            v.cells[0, s * 3, 4] = v.cells[-1, s * 3, 4] = "dark"
            for n, (i, k) in enumerate(((0, 6), (-1, 7), (-2, 8), (-3, 8))):
                v.cells[i, s * 2, k] = "bone" if n < 2 else "cream"
        for k, i in enumerate((-7, -7)):
            v.cells[i, 0, 1 + k] = "boneD"
        v.emit(m, 0.7, (0.4, 0, 0.35), floor=0, vary=0.15)

    make(g, tag + "_Skull", skull, solids=[((-0.4, 0, 2), (6.2, 4, 4), 0)])
    for s, y, rot in ((1, -40, 20), (-1, -24, -25), (-1, 28, 30), (1, 20, -15), (1, -58, 35)):
        side_place(a, tag + "_Skull", s, 57, y, 0, rot)

    def scaffold(m):
        for x in (-3, 3):
            for y in (-7, 0, 7):
                m.box((0.8, 0.8, 17), (x, y, 8.5), "woodD", 4)
        for z, mat in ((6.5, "wood"), (12.5, "woodL")):
            m.box((7.4, 15.4, 0.6), (0, 0, z), mat, 3.8)
            for x in (-3.4, 3.4):
                m.box((0.4, 15.4, 0.4), (x, 0, z + 2.6), "wood", 4)
        for y in (-7, 7):
            m.beam((-3.4, y, 0.4), (-3.4, y * 0.05, 6.4), 0.5, "wood")
            m.beam((-3.4, y * 0.05, 6.6), (-3.4, y, 12.4), 0.5, "wood")
        for y in (2.2, 4.6):  # ladder
            m.beam((-4.3, y, 0), (-3.6, y, 13.6), 0.45, "woodL")
        for k in range(8):
            m.box((0.3, 2.4, 0.3), (-4.2 + k * 0.085, 3.4, 1.2 + k * 1.6), "woodL", 3)
        for n, (x, y, z, q) in enumerate(((1, -4.5, 7, 2.6), (1.4, -1.8, 7, 1.8), (1, -4.5, 9.6, 1.8), (0.5, 4, 0, 3), (0, -4, 0, 2.4))):
            m.box((q, q, q), (x, y, z + q / 2), "woodL" if n % 2 else "wood", q)
            m.box((q + 0.2, q + 0.2, 0.35), (x, y, z + q * 0.9), "woodD", 3)
        m.box((1.6, 1.6, 1.8), (-1.5, 2, 13.7), "metal", 2)  # bucket
        m.box((0.4, 3.4, 0.4), (0.5, -2.5, 13.1), "wood", 3)  # pick
        m.box((0.5, 0.6, 2), (0.5, -4.2, 13.1), "metal", 2)
        m.box((2, 3, 1.1), (1, 4, 13.4), "bone", 2)  # a find
        for y in (-7, 0, 7):
            m.box((0.5, 0.5, 2.4), (-3, y, 18.2), "woodD", 3)
        for n in range(6):  # striped shade cloth
            m.box((8, 2.6, 0.35), (-0.4, -6.5 + n * 2.6, 19.6 - (n % 2) * 0.01), "teal" if n % 2 else "cream", 3, Matrix.Rotation(-0.14, 3, "Y"))
            m.box((0.3, 2.6, 1), (-4.4, -6.5 + n * 2.6, 18.6), "teal" if n % 2 else "cream", 3)

    make(g, tag + "_Scaffold", scaffold, solids=[((0, 0, 7), (7.6, 15.4, 14), 0)])
    side_place(a, tag + "_Scaffold", -1, 56, -46)
    side_place(a, tag + "_Scaffold", 1, 56, 52.5)

    def post(m, x, y):
        s = math.copysign(1, x)
        for k in range(8):
            w = 2.4 - k * 0.06
            m.box((w, w, 3.6), (x, y, 2 + k * 4), "bone", 4)
            m.box((w + 1, w + 1, 1), (x, y, 4 + k * 4), "boneD", 4)
        m.box((4.6, 4.6, 2), (x, y, 1), "c9r2", 2.3)
        for side in (-1.6, 1.6):  # tusks curling over the top
            pts = [V((x + side, y, 30)), V((x + s * 2.6 + side * 0.4, y, 35)), V((x + s * 0.6, y, 39)), V((x - s * 3.4, y, 40))]
            for n, (p, q) in enumerate(zip(pts, pts[1:])):
                m.beam(p, q, 1.5 - n * 0.35, "bone")

    icon = ["..wwwwwww..", ".wwwwwwwww.", "wwwwwwwwwww", "wwddwwwddww", "wwddwwwddww", ".wwwwdwwww.", "..wwdwdww..", "...wwwww...", "...wdwdw...", "...wwwww..."]
    banner(g, a, tag, icon, {"w": "bone", "d": "dark"}, "orange", "cream", post, "woodD", ["orange", "teal", "cream", "red"], "tabs")

    def pole(m, s, x, y, n):
        m.box((1.5, 1.5, 18), (x, y, 9), "wood", 4)
        for z in (2, 9, 15.5):
            m.box((2, 2, 0.9), (x, y, z), "cream", 2)
        m.box((5.6, 1.1, 1.1), (x - s * 1.8, y, 18.6), "bone", 4)
        for e in (-4.8, 1.2):
            m.box((1.3, 1.7, 1.7), (x + s * e, y, 18.6), "boneD", 2)
        m.box((2.6, 2.6, 2.2), (x, y, 20.6), "bone", 2.6)
        for e in (-0.6, 0.6):
            m.box((0.3, 0.7, 0.7), (x - s * 1.35, y + e, 20.9), "dark", 1)
            m.beam((x, y + e * 2, 21.4), (x, y + e * 4.4, 22.8), 0.55, "boneD")
        lx = x - s * 3.6
        m.box((0.25, 0.25, 1.6), (lx, y, 17.3), "dark", 1)
        m.box((1.8, 1.8, 0.4), (lx, y, 16.4), "woodD", 2)
        m.box((1.3, 1.3, 1.6), (lx, y, 15.4), "bulb", 2)
        m.box((1.8, 1.8, 0.4), (lx, y, 14.4), "woodD", 2)
    pole_line(g, a, tag, pole, ["orange", "teal", "cream", "red"])
    return base


# ====================================================================== stage 10, Mushroom Marsh
def disc(m, x, y, radius, mat, z, cell=1.0, notch=None, shade=1, squash=1.0):
    """A flat blocky disc of quads, for pads, puddles and the like."""
    n = int(radius / cell) + 1
    for i in range(-n, n):
        for j in range(-n, n):
            cx, cy = (i + 0.5) * cell, (j + 0.5) * cell
            if math.hypot(cx, cy / squash) > radius + 0.2 * cell:
                continue
            if notch is not None and cx * math.cos(notch) + cy * math.sin(notch) > 0 and abs(-cx * math.sin(notch) + cy * math.cos(notch)) < cell * 0.7:
                continue
            flat(m, x + cx, y + cy, cell, cell, mat, z, shade=shade)


def mushroom(m, height, radius, cap, shape="dome", cell=2.0, stem=2.2, lean=0.0, spots="white", seed=0):
    """A giant toadstool: stepped stem, blocky cap with spots and glowing gills."""
    r = rng("mush", cap, height, radius, seed)
    for k in range(int(height // 3)):
        z = k * 3 + 1.5
        w = stem * (1.45 if k == 0 else 1.15 if k == 1 else 1.0)
        m.box((w * 2, w * 2, 3.02), (lean * z, 0, z), "cream" if k % 2 else "white", 3)
    m.box((stem * 2.8, stem * 2.8, 1), (lean * height * 0.62, 0, height * 0.62), "cream", 3)  # the ring
    v = Vox(seed)
    n = radius / cell
    if shape == "dome":
        rings = [n, n, n * 0.92, n * 0.74, n * 0.46]
    elif shape == "cone":
        rings = [n, n * 0.86, n * 0.70, n * 0.56, n * 0.44, n * 0.30, n * 0.17]
    else:  # flat, with a turned-up rim
        rings = [n * 0.82, n, n * 0.7]
    for k, q in enumerate(rings):
        v.fill((-q, -q, k), (q, q, k), lambda i, j, kk, q=q: math.hypot(i, j) <= q + 0.35, cap)
    for _ in range(int(radius * 0.9)):  # spots
        a, t = r.uniform(0, TAU), r.uniform(0.15, 1.0)
        p = (math.cos(a) * n * t, math.sin(a) * n * t)
        size = r.choice((0.7, 1.1, 1.5))
        for q in [q for q in v.cells if math.hypot(q[0] - p[0], q[1] - p[1]) < size and ((q[0], q[1], q[2] + 1) not in v.cells or (shape != "flat" and q[2] < 3 and t > 0.8))]:
            v.cells[q] = spots
    under = {p for p in v.cells if p[2] == 0}
    for i, j, k in under:  # gills seen from below
        d = math.hypot(i, j)
        if d < n * 0.62:
            v.cells[i, j, k] = "c10gill" if abs(d - n * 0.45) < 0.6 else "cream" if (i + j) % 2 else "white"
    v.emit(m, cell, (lean * height, 0, height + cell / 2), vary=0.2)


def stage10(g):
    a, tag = g.area("Stage10"), "Stage10"
    trail = trail_points([(0, -68), (0, -56), (-12, -32), (-19, -8), (0, 14), (16, 36), (0, 60)])
    field = path_field([(trail, 12)])
    r = rng(tag, "floor")

    def base(x, y):  # swampy patches
        w = wobble((x, y, 0), 0.055, 21)
        if wobble((x, y, 0), 0.07, 33) < -0.34:
            return "c10water", 0, 4
        return ("c10fA" if w > 0 else "c10fB"), 0 if w < -0.34 else 2 if w > 0.36 else 1, 4

    edge = lambda x, y: ("c10mudB", 0 if wobble((x, y, 0), 0.8) < 0 else 1, 4)
    path = lambda x, y: ("c10mudA", 0, 4)

    m = Mesh(g.kit, tag + "_Floor")
    floor(m, trail, base, path, edge, lift=0.25)
    puddles = []
    for n in range(400):  # round puddles with lily pads
        x, y, q = r.uniform(-52, 52), r.uniform(-62, 54), r.uniform(4, 8)
        if field(x, y) < q + 1.5 or any(math.hypot(x - px, y - py) < q + pq + 4 for px, py, pq in puddles) or (abs(abs(x) - 34) < q and abs(y - BANNER_Y) < q):
            continue
        puddles.append((x, y, q))
        if len(puddles) == 13:
            break
    for n, (x, y, q) in enumerate(puddles):
        disc(m, x, y, q + 1.1, "c10moss", 0.05 + n * 0.001, 1.6, squash=0.8, shade=0)
        disc(m, x, y, q, "c10water", 0.1 + n * 0.001, 1.6, squash=0.8)
        for k in range(3):
            px, py = x + r.uniform(-q, q) * 0.55, y + r.uniform(-q, q) * 0.4
            disc(m, px, py, r.uniform(1.5, 2.4), "c10pad", 0.2 + k * 0.02, 0.8, notch=r.uniform(0, TAU), shade=1 + k % 2)
            if k == 0 and n % 2 == 0:  # a water lily
                m.box((1.5, 1.5, 0.35), (px, py, 0.4), "pink", 2)
                m.box((0.9, 0.9, 0.4), (px, py, 0.65), "white", 1, turn_z(0.78))
                m.box((0.5, 0.5, 0.3), (px, py, 0.9), "yellow", 1)
    for n in range(90):  # grass tufts and little toadstools
        x, y = r.uniform(-58, 58), r.uniform(-64, 56)
        if field(x, y) < 3.5:
            continue
        if n % 6 == 0:
            m.box((0.45, 0.45, 0.9), (x, y, 0.45), "cream", 2)
            m.box((1.4, 1.4, 0.55), (x, y, 1.1), ("capR", "capP", "capT")[n // 6 % 3], 1.4)
        else:
            for k in range(4):
                m.box((0.35, 0.35, r.uniform(0.8, 1.8)), (x + r.uniform(-0.8, 0.8), y + r.uniform(-0.8, 0.8), 0.6), "c10moss" if k % 2 else "c10pad", 2)
    # the trail is a boardwalk
    lengths = [0.0]
    for (ax, ay), (bx, by) in zip(trail, trail[1:]):
        lengths.append(lengths[-1] + math.hypot(bx - ax, by - ay))
    d, i, n = 1.2, 0, 0
    while d < lengths[-1]:
        while lengths[i + 1] < d:
            i += 1
        (ax, ay), (bx, by) = trail[i], trail[i + 1]
        t = (d - lengths[i]) / (lengths[i + 1] - lengths[i])
        x, y = ax + (bx - ax) * t, ay + (by - ay) * t
        turn = turn_z(math.atan2(by - ay, bx - ax) - math.pi / 2 + r.uniform(-0.05, 0.05))
        width = r.uniform(10.6, 11.8)
        m.box((width, 2.05, 0.5), (x, y, 0.42 + (n % 3) * 0.03), ("wood", "woodL", "wood", "woodL", "woodD")[n % 5], 3, turn, skip="b")
        if n % 5 == 0:
            for s in (-1, 1):
                m.box((1.1, 1.1, 1.5), V((x, y, 0.75)) + turn @ V((s * 6.3, 0, 0)), "woodD", 2, turn)
        d += 2.35
        n += 1
    g.export(tag + "_Floor", m)
    a.place(tag + "_Floor")
    a.extra["trail"] = [[round(x, 1), round(y, 1)] for x, y in trail]

    # walls: rounded mud banks capped with moss that hangs over the edges
    for s, letter in SIDE:
        def height(out, j, s=s):
            h = 2 + out + round(wobble((out / 2.0, j / 3.0, s * 6.0), 0.9) * 2.6)
            if out == 0:
                h = 2 + round(wobble((j / 2.2, s * 5.0, 0.3), 1.0) * 2.4)
            return max(1, min(7, h))
        w = Wall(s, 100, height, lambda out, j, k, h: "c10moss" if k == h - 1 else "c10mudA" if wobble((out, j, k), 0.45, 4) > 0 else "c10mudB")
        m = Mesh(g.kit, f"{tag}_Wall{letter}")
        w.emit(m)
        r = rng(tag, "wall", s)
        for out in range(5):  # moss dripping over every step
            for j in range(w.rows):
                h = w.h[out, j]
                if out and w.h[out - 1, j] >= h:
                    continue
                for off in (-1, 1):
                    drop = r.choice((1.0, 1.6, 2.4, 3.6))
                    m.box((0.7, 2.02, drop), (w.x(out * 4 - 0.3), w.y(j) + off, h * 4 + 0.1 - drop / 2), "c10moss" if r.random() < 0.7 else "c10pad", 2)
        for n in range(22):  # roots and shelf fungus on the banks
            y = -63 + n * 5.6 + r.uniform(-2, 2)
            z = r.uniform(3, 9)
            d = w.face(y, z)
            if not 0 <= d <= 12:
                continue
            if n % 2:
                top = w.top(d + 1, y)
                pts = [V((w.x(d + 0.3), y, top - 1)), V((w.x(d - 0.8), y + r.uniform(-2, 2), top * 0.55)), V((w.x(d - 0.4), y + r.uniform(-3, 3), 0.2))]
                for p, q in zip(pts, pts[1:]):
                    m.beam(p, q, 0.85, "woodD")
            else:
                for k in range(3):
                    cap = ("capP", "capT", "capR")[(n // 2) % 3]
                    m.box((2.2 - k * 0.3, 3.4 - k * 0.5, 0.8), (w.x(d - 0.9), y + (k - 1) * 2.4, z + k * 1.5), cap, 2)
                    m.box((1.6 - k * 0.3, 2.8 - k * 0.5, 0.35), (w.x(d - 0.8), y + (k - 1) * 2.4, z + k * 1.5 - 0.55), "cream", 2)
        for y0 in ((-20,) if s < 0 else (30,)):  # a little spill of water over the bank
            for k in range(3):
                d = max(0, w.face(y0, k * 4 + 2))
                for off in (-3, -1, 1, 3):
                    m.box((0.5, 2, 4.2), (w.x(d - 0.3), y0 + off, k * 4 + 2), "c10water" if (off + k) % 4 == 1 else "teal", 4)
            top = w.top(max(0, w.face(y0, 10)) + 1, y0)
            disc(m, s * 56.5, y0, 5.5, "c10water", 0.14, 1.4, squash=1.2)
            for off in range(-4, 5, 2):
                m.box((1.2, 1.4, 0.8), (s * 59.2, y0 + off, 0.4), "white", 2)
        g.export(f"{tag}_Wall{letter}", m)
        a.place(f"{tag}_Wall{letter}")
    walls_solid(a)

    make(g, tag + "_MushRed", lambda m: mushroom(m, 24, 12, "capR", "dome", 2.2, 2.4, 0.03, seed=1))
    make(g, tag + "_MushPurple", lambda m: mushroom(m, 27, 9, "capP", "cone", 2.0, 1.8, -0.06, "pink", seed=2))

    def turq(m):
        mushroom(m, 30, 11, "capT", "flat", 2.2, 1.9, 0.02, seed=3)
        for dx, dy, h in ((6, 3, 15), (-5, -4, 10)):
            m.at = Matrix.Translation(V((dx, dy, 0)))
            mushroom(m, h, 6, "capT", "flat", 1.5, 1.0, dx * 0.012, seed=h)
            m.at = Matrix.Identity(4)

    make(g, tag + "_MushTurq", turq)
    # on the banks, behind the lane edge
    spots = [(-1, "Red", 69, -52, 1.0), (-1, "Turq", 74, -30, 1.0), (-1, "Purple", 66, -10, 1.0), (-1, "Red", 72, 10, 1.2), (-1, "Purple", 70, 34, 1.15), (-1, "Turq", 68, 52, 0.9),
             (1, "Purple", 68, -54, 1.1), (1, "Red", 71, -32, 1.15), (1, "Turq", 68, -8, 1.05), (1, "Purple", 75, 12, 1.2), (1, "Red", 68, 44, 1.1), (1, "Turq", 77, 56, 1.1)]
    for n, (s, kind, x, y, k) in enumerate(spots):
        a.place(f"{tag}_Mush{kind}", (s * x, y, 6 if x > 70 else 3), n * 47, k)

    def small(m):
        for n, (x, y, h, q, cap) in enumerate(((0.5, 0, 7, 3.4, "capR"), (-1.2, 3.6, 4.2, 2.2, "capP"), (-1.4, -3.2, 3.2, 1.9, "capT"), (1.4, -5.2, 5, 2.4, "capP"), (1.8, 4.8, 2.6, 1.6, "capR"))):
            m.at = Matrix.Translation(V((x, y, 0)))
            mushroom(m, max(3, h), q, cap, "dome", q / 3.2, q * 0.28, 0.0, seed=n)
        m.at = Matrix.Identity(4)

    make(g, tag + "_Toadstools", small, solids=[((0.3, 0, 3), (4, 10, 6), 0)])
    for n, (s, y) in enumerate(((-1, -58), (1, -44), (-1, 0), (1, 8), (-1, 44), (1, 52))):
        side_place(a, tag + "_Toadstools", s, 57, y, 0, (n % 3 - 1) * 15)

    def reeds(m):
        r = rng("reeds")
        disc(m, 0, 0, 4, "c10water", 0.13, 1.0, squash=1.4)
        for n in range(20):
            x, y = r.uniform(-2.4, 2.8), r.uniform(-4.6, 4.6)
            h = r.uniform(2.5, 8)
            m.box((0.35, 0.35, h), (x, y, h / 2), "c10moss" if n % 2 else "c10pad", 3)
            if n % 3 == 0:
                m.box((0.85, 0.85, 2), (x, y, h + 0.6), "woodD", 2)
                m.box((0.25, 0.25, 0.9), (x, y, h + 2), "c10pad", 1)

    make(g, tag + "_Reeds", reeds)
    for n, (s, y) in enumerate(((-1, -46), (1, -60), (1, -20), (-1, 12), (1, 40), (-1, 56), (-1, -34))):
        side_place(a, tag + "_Reeds", s, 56.5, y, 0, (n % 3 - 1) * 8)

    def stilts(m):
        for x in (-3.2, 3.2):
            for y in (-6, 6):
                for k in range(4):
                    m.box((1.1, 1.1, 3.6), (x + (k % 2) * 0.25, y, 1.8 + k * 3.5), "woodD", 4)
        for y in (-6, 6):
            m.beam((-3.2, y, 1), (3.2, y, 9), 0.6, "wood")
            m.beam((3.2, y, 1), (-3.2, y, 9), 0.6, "wood")
        for n in range(7):
            m.box((8.6, 2.1, 0.6), (0, -6.6 + n * 2.2, 13.4 + (n % 2) * 0.06), "woodL" if n % 2 else "wood", 3)
        for y in (-7, -2.4, 2.4, 7):
            m.box((0.5, 0.5, 3), (-4, y, 15), "woodD", 3)
        m.box((0.35, 14.4, 0.35), (-4, 0, 16.3), "wood", 4)
        m.box((6, 7, 5.6), (1, 2.4, 16.5), "wood", 3.5)  # the hut
        m.box((0.3, 2.2, 3.6), (-2.1, 2.4, 15.6), "dark", 3)
        m.box((0.4, 1.4, 1.4), (-2.15, -0.2, 17.6), "bulb", 2)
        for k, (w, h) in enumerate(((9.4, 1.4), (7.2, 1.4), (4.8, 1.4), (2.2, 1.2))):
            m.box((w - 0.4, w + 0.2, h), (1, 2.4, 20 + k * 1.3), "capR", 2.4)
        for dx, dy in ((-2.6, -1), (-1, 3.4), (1.4, -2), (2.4, 2.4)):
            m.box((1.2, 1.2, 0.4), (1 + dx, 2.4 + dy, 20.8 + (2.6 - abs(dx)) * 0.7), "white", 2)
        for y in (-5.2, -3.4):  # ladder
            m.beam((-5.4, y, 0), (-4.4, y, 13.4), 0.5, "woodL")
        for k in range(8):
            m.box((0.35, 2.2, 0.35), (-5.3 + k * 0.12, -4.3, 1.2 + k * 1.6), "woodL", 3)
        m.box((0.3, 0.3, 1.8), (-4, -7, 18), "dark", 1)
        m.box((1.2, 1.2, 1.5), (-4, -7, 16.6), "c10gill", 2)

    make(g, tag + "_StiltHut", stilts, solids=[((-0.4, 0, 7), (9, 14, 14), 0)])
    side_place(a, tag + "_StiltHut", -1, 57.5, 22)
    side_place(a, tag + "_StiltHut", 1, 57.5, -22)

    def spores(m):
        r = rng("spores")
        for n in range(16):
            q = r.choice((0.45, 0.6, 0.85))
            m.box((q, q, q), (r.uniform(-6, 6), r.uniform(-9, 9), r.uniform(-5, 5)), "c10gill", 2, turn_z(r.uniform(0, 1.5)))

    make(g, tag + "_Spores", spores)
    for n, (s, x, y, z) in enumerate(((-1, 60, -40, 17), (1, 62, -46, 24), (-1, 62, -4, 25), (1, 61, 4, 15), (-1, 60, 42, 18), (1, 62, 34, 26), (-1, 66, 20, 34), (1, 66, -20, 36))):
        a.place(tag + "_Spores", (s * x, y, z), n * 29)

    def post(m, x, y):
        s = math.copysign(1, x)
        for k, (dx, dy) in enumerate(((-0.8, 0), (0.8, 0.4), (0, -0.7))):
            m.box((1.5, 1.5, 32 - k), (x + dx, y + dy, (32 - k) / 2), "woodD" if k else "wood", 4)
        for z in (7, 18, 29):
            m.box((3.6, 3.4, 1), (x, y, z), "cream", 3)
        m.box((4.4, 4.4, 2), (x, y, 1), "c10moss", 2.2)
        m.at = Matrix.Translation(V((x, y, 32)))
        mushroom(m, 3, 4.6, "capR", "dome", 1.15, 1.0, 0.0, seed=int(s) + 2)
        m.at = Matrix.Identity(4)

    icon = ["...rrrrr...", ".rrwwrrrrr.", "rrrwwrrrwwr", "rrrrrrrrwwr", "rwwrrrrrrrr", ".rrrrrrrrr.", "....ccc....", "....ccc....", "...ccccc...", "...ccccc..."]
    banner(g, a, tag, icon, {"r": "capR", "w": "white", "c": "cream"}, "lime", "cream", post, "woodD", ["pink", "yellow", "red", "white"], "steps")

    def pole(m, s, x, y, n):
        mid = V((x + s * 0.7, y + (0.4 if n % 2 else -0.4), 10.5))
        m.beam((x, y, 0), mid, 1.5, "woodD")
        m.beam(mid, (x, y, 20), 1.3, "woodD")
        m.box((2.4, 2.4, 1), (x, y, 0.5), "c10moss", 2.4)
        m.box((2.1, 2.1, 0.8), mid, "cream", 2)
        cap = ("capR", "capP", "capT")[(n + (s > 0)) % 3]
        m.beam((x, y, 18.8), (x - s * 3, y, 20.8), 0.8, "woodD")
        lx = x - s * 3.6
        m.box((0.3, 0.3, 1.8), (lx, y, 19.6), "dark", 1)
        m.box((3.8, 3.8, 0.9), (lx, y, 18.6), cap, 2)
        m.box((2.6, 2.6, 0.8), (lx, y, 19.4), cap, 2)
        m.box((1.6, 1.6, 1.2), (lx, y, 17.5), "c10gill", 2)
        for dx in (-1, 1):
            m.box((0.8, 0.8, 0.2), (lx + dx * 0.7, y - dx * 0.5, 19.9), "white", 1)
        m.box((2.6, 2.6, 0.8), (x, y, 20.4), cap, 2)
    pole_line(g, a, tag, pole, ["pink", "yellow", "red", "lime"])
    return base


# ====================================================================== preview only
def stand_ins(pk):
    """Four rough meteors so a stage is judged as players will see it."""
    made = []
    for n, radius in enumerate((8.2, 9.2, 10, 11)):
        rc = radius / 1.25
        v = Vox(n + 1)
        pits = [((rc * 0.8 * math.cos(q * 2.4 + n), rc * 0.8 * math.sin(q * 2.4 + n), rc * (0.5 + 0.25 * (q % 3))), rc * 0.33) for q in range(6)]
        rock_ball(v, (0, 0, rc * 0.8), (rc, rc, rc * 0.95), pits, "rockPit", n + 3)
        m = Mesh(pk, f"Standin{n}")
        v.emit(m, 1.25, (0, 0, 0.6), floor=0)
        ob = m.build()
        ob.location = (0, -5000, 0)
        made.append((ob, radius))
    return made


def scatter(kinds, trail, offset, seed, count=16):
    field = path_field([(trail, 12)])
    r, spots, made = random.Random(seed), [], []
    for _ in range(40000):
        kind = len(spots) % 4
        ob, radius = kinds[kind]
        size = 1.0 if len(spots) < 10 else r.choice((0.85, 0.9))
        x, y, rad = r.uniform(-49, 49), r.uniform(-36, 58), radius * size
        if abs(x) + rad > 52 or field(x, y) < rad - 2 or any(math.hypot(x - p, y - q) < rad + c + 3 for p, q, c in spots):
            continue
        spots.append((x, y, rad))
        made.append(copy(ob, (x, y + offset, 0), r.uniform(0, TAU), size))
        if len(spots) == count:
            break
    return made


def place_area(g, name, offset):
    for p in g.areas[name].places:
        x, y, z = p["pos"]
        copy(g.roots[p["asset"]], (x, y + offset, z), math.radians(p["rot"]), p["scale"])


def stats(g, name):
    a = g.areas[name]
    tris = sum(g.assets[p["asset"]]["tris"] for p in a.places)
    models = sorted({p["asset"] for p in a.places})
    print(f"STATS {name}: {tris} triangles placed, {len(models)} models, {len(a.places)} copies, {len(a.solids)} solids")
    for m in models:
        n = sum(p["asset"] == m for p in a.places)
        print(f"   {m}: {g.assets[m]['tris']} x {n}")
    if tris > 45000:
        print(f"OVER BUDGET {name}: {tris}")
    # nothing solid between x -52 and 52 but the banner posts
    boxes = [(s["pos"], s["size"], s["rot"], "area") for s in a.solids]
    for p in a.places:
        c, s = math.cos(math.radians(p["rot"])), math.sin(math.radians(p["rot"]))
        for b in g.assets[p["asset"]]["solids"]:
            bx, by, bz = (v * p["scale"] for v in b["pos"])
            boxes.append(((p["pos"][0] + c * bx - s * by, p["pos"][1] + s * bx + c * by, bz), [v * p["scale"] for v in b["size"]], p["rot"] + b["rot"], p["asset"]))
    for pos, size, rot, who in boxes:
        half = (abs(math.cos(math.radians(rot))) * size[0] + abs(math.sin(math.radians(rot))) * size[1]) / 2
        if abs(pos[0]) - half < 51.99 and not (abs(abs(pos[0]) - 34) < 0.1 and abs(pos[1] - BANNER_Y) < 0.1):
            print(f"SOLID IN THE LANE {name}: {who} at {pos} size {size}")
    # shallow props: what reaches into the lane below head height
    for p in a.places:
        info = g.assets[p["asset"]]
        if p["asset"].endswith(("_Floor", "_Banner")):
            continue
        low, high = info["low"], info["high"]
        c, s = math.cos(math.radians(p["rot"])), math.sin(math.radians(p["rot"]))
        xs = [p["pos"][0] + p["scale"] * (c * x - s * y) for x in (low[0], high[0]) for y in (low[1], high[1])]
        inner = 0 if min(xs) < 0 < max(xs) else min(abs(x) for x in xs)
        if inner < 51 and not p["asset"].endswith(("_WallL", "_WallR", "_Poles", "_Rails")):
            print(f"REACHES INTO LANE {name}: {p['asset']} at {p['pos']} to |x| {inner:.1f}")


def sheet_of(paths, out, cols=2):
    """Puts several renders on one picture."""
    pics = []
    for p in paths:
        img = bpy.data.images.load(p, check_existing=False)
        w, h = img.size
        buf = np.empty(w * h * 4, dtype=np.float32)
        img.pixels.foreach_get(buf)
        pics.append(buf.reshape(h, w, 4))
        bpy.data.images.remove(img)
    h, w = pics[0].shape[:2]
    rows = (len(pics) + cols - 1) // cols
    big = np.ones((rows * h, cols * w, 4), dtype=np.float32)
    for n, pic in enumerate(pics):
        r, c = n // cols, n % cols
        big[(rows - 1 - r) * h:(rows - r) * h, c * w:(c + 1) * w] = pic
    img = bpy.data.images.new("contact", cols * w, rows * h, alpha=True)
    img.pixels.foreach_set(big.ravel())
    img.filepath_raw, img.file_format = out, "PNG"
    img.save()
    bpy.data.images.remove(img)


VIEWS = {  # name: (camera, target, field of view); "inside" follows the trail
    "entrance": ((3, -82, 8), (0, -20, 21), 94),
    "inside": ((3, -36, 11), (-2, 40, 8), 88),
    "high": ((0, -140, 96), (0, -8, 0), 60),
    "wall": ((-22, -40, 14), (60, 14, 12), 84),
    "wallL": ((24, -36, 14), (-60, 16, 12), 84),
    "close": ((28, -16, 9), (60, 6, 8), 80),
}

BUILDERS = {7: stage7, 8: stage8, 9: stage9, 10: stage10}


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opt = {argv[i]: (argv[i + 1] if i + 1 < len(argv) and not argv[i + 1].startswith("--") else "") for i in range(len(argv)) if argv[i].startswith("--")}
    wanted = [int(n) for n in opt["--stages"].split(",")] if opt.get("--stages") else sorted(BUILDERS)
    render = opt.get("--render")
    full = wanted == [7, 8, 9, 10, 11, 12]
    reset()
    light_scene()
    g = Group("StagesB", EXTRA, use=SHARED)
    if not full:
        g.dir = os.path.join(render or os.path.dirname(g.dir), "export")
        os.makedirs(g.dir, exist_ok=True)
        print("partial run: exporting to", g.dir)
    floors = {n: BUILDERS[n](g) for n in wanted}
    for n in wanted:
        stats(g, f"Stage{n:02d}")
    g.save()
    print(f"materials {len(g.kit.mats)} of {MAX_MATS}")
    if render is None:
        return
    for root in g.roots.values():
        root.location = (0, 0, -3000)
    pk = Kit("Preview")
    kinds = stand_ins(pk)
    rows = "--rows" in opt
    views = (opt.get("--views") or "entrance,inside,high,wall").split(",")
    groups = [wanted[i:i + 3] for i in range(0, len(wanted), 3)] if rows else [[n] for n in wanted]
    for group in groups:
        before, meteors = set(bpy.data.objects), []
        for slot, n in enumerate(group):
            offset = slot * 128
            place_area(g, f"Stage{n:02d}", offset)
            trail = g.areas[f"Stage{n:02d}"].extra["trail"]
            meteors += scatter(kinds, trail, offset, n * 11)
            if slot == 0:  # stand-in ground in front of the entrance
                m = Mesh(g.kit, f"Before{n}")
                floor(m, None, floors[n], y0=-132, y1=-68)
                m.build()
            y = BANNER_Y + offset
            text(f"Zone {n} - {TITLES[n]}", 5, (5.5, y - 1.9, 24.3), "FFFFFF", width=42)
            dummy(pk, (trail[len(trail) // 3][0], trail[len(trail) // 3][1] + offset, 0), 0.4)
            dummy(pk, (4, -60 + offset, 0), 0.2)
        clouds(pk, [(-190, 320, 120, 2.4), (90, 430, 150, 3), (230, 200, 130, 2.2), (-240, 20, 130, 2.2), (60, 600, 150, 3)], seed=group[0])
        tag = "row_" + "-".join(map(str, group)) if rows else f"s{group[0]:02d}"
        if rows:
            shots = {"high": ((150, -150, 190), (-6, 130, 0), 58), "walk": ((2, 34, 16), (0, 200, 10), 86), "joint": ((-30, 90, 40), (20, 160, 0), 80)}
        else:
            shots = {v: VIEWS[v] for v in views}
        paths = []
        if not rows:  # stand on the trail, so no meteor is in the way
            trail = g.areas[f"Stage{group[0]:02d}"].extra["trail"]
            at = lambda y: min(trail, key=lambda p: abs(p[1] - y))
            if "inside" in shots:
                shots["inside"] = ((at(-34)[0], -34, 11), (at(20)[0] * 0.5, 20, 9), 90)
        for name, (pos, target, fov) in shots.items():
            path = os.path.join(render, f"{tag}_{name}.png")
            for root in meteors:  # out of the way when looking at a wall
                for ob in root.children:
                    ob.hide_render = name.startswith(("wall", "close"))
            shot(path, pos, target, fov, 960, 540)
            paths.append(path)
            print("rendered", path)
        if len(paths) > 1:
            sheet_of(paths, os.path.join(render, f"{tag}_all.png"))
        for ob in set(bpy.data.objects) - before:
            bpy.data.objects.remove(ob)


main()
