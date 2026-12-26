"""METEORS A: the meteors of stages 1 to 9, and their rubble.

  bash tools/blender/style/run.sh tools/blender/style/meteors_a.py [stages ...] [views=rows,sil,forest|none] [out=<dir>]

With no stage numbers all nine are built, exported and saved. With some, only those are built for the previews
and nothing in assets/rebuild is touched.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *  # noqa: E402,F403
import rocks  # noqa: E402
from area import Group  # noqa: E402

CELL = 1.25
SCRATCH = "C:/Users/Ibrah/AppData/Local/Temp/claude/s/592978864723/scratchpad/rebuild/meteors_a"

EXTRA = {
    # 1 Amber Meadow (with the common rockA, rockB, rockRim, rockPit and amber)
    "a1Crys": ("crystal", "FFA51F", "glow"), "a1Amber": ("crystal", "FF9512"), "a1Honey": ("crystal", "FFAB1E"), "a1Earth": ("stud", "A8632A"),
    # 2 Tar Pits
    "t2A": ("rock", "8F5C66"), "t2B": ("rock", "784B5B"), "t2Rim": ("rock", "B98288"), "t2Tar": ("crystal", "31154A"),
    "t2Shine": ("crystal", "9A62C8"), "t2Glow": ("glow", "FF9420", "glow"), "t2Earth": ("rock", "8E5C40"),
    # 3 Fern Valley
    "f3A": ("rock", "7D769C"), "f3B": ("rock", "696387"), "f3Rim": ("rock", "B3AACB"), "f3Pit": ("rock", "493F66"),
    "f3Moss": ("leaf", "66C934"), "f3Fern": ("leaf", "27A84A"), "f3Tip": ("leaf", "A9E845"), "f3Water": ("crystal", "3FC4FA"),
    "f3Glow": ("glow", "C4FF3C", "glow"), "f3Earth": ("rock", "8E5A30"),
    # 4 Volcano Ridge
    "v4A": ("rock", "66455F"), "v4B": ("rock", "523754"), "v4Rim": ("rock", "9C6B7E"), "v4Ash": ("rock", "BC5A48"),
    "v4Lava": ("glow", "FF5410", "glow"), "v4Hot": ("glow", "FFC41E", "glow"), "v4Earth": ("rock", "7C3A34"),
    # 5 Glacier Cavern
    "g5A": ("rock", "5F70AC"), "g5B": ("rock", "4D5C96"), "g5Ice": ("crystal", "A6E6FF"), "g5Deep": ("crystal", "4FA8EE"),
    "g5Frost": ("tile", "EEFAFF"), "g5Glow": ("glow", "46F2FF", "glow"), "g5Dino": ("leaf", "35B36B"), "g5Belly": ("leaf", "D8F27A"),
    # 6 Meteor Crater
    "i6A": ("metal", "6F86A8"), "i6B": ("metal", "556B8E"), "i6Rim": ("metal", "B9CCE4"), "i6Pit": ("rock", "28305C"),
    "i6Steel": ("crystal", "D8E2F6"), "i6SteelB": ("crystal", "8C9AC8"), "i6Glow": ("glow", "2FF3FF", "glow"), "i6Earth": ("rock", "AC4E26"),
    # 7 Crystal Hollow
    "c7A": ("rock", "8E6F9F"), "c7B": ("rock", "775B8E"), "c7Band": ("tile", "DCB6F2"), "c7Pink": ("crystal", "FF66C8"),
    "c7Violet": ("crystal", "A656FF"), "c7Teal": ("crystal", "38DDE8"), "c7Glow": ("glow", "FF9AF2", "glow"), "c7Tip": ("crystal", "F0ADFF"),
    # 8 Obsidian Abyss
    "o8A": ("crystal", "4A2F82"), "o8B": ("crystal", "35276E"), "o8C": ("crystal", "2B478C"), "o8Edge": ("crystal", "A877F2"),
    "o8Rock": ("rock", "5B3F7C"), "o8Glow": ("glow", "EC38FF", "glow"),
    # 9 Bone Desert
    "s9A": ("rock", "EDB86A"), "s9B": ("rock", "D6944B"), "s9C": ("rock", "B2663B"), "s9Rim": ("rock", "FBDC9E"),
    "s9Pit": ("rock", "874632"), "s9Glow": ("glow", "36F0C2", "glow"),
    "i6Rust": ("rock", "D9692B"),
}
USE = ["rockA", "rockB", "rockRim", "rockPit", "amber", "bone", "boneD", "bark"]


# ------------------------------------------------------------------ voxel shapes, measured in studs
def dirv(az, el=0.0):
    """Direction: az 0 is the front (+Y), 90 is +X. Degrees."""
    a, e = math.radians(az), math.radians(el)
    return V((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))


def mix(a, b, c=None, scale=0.17, seed=0.0):
    def pick(p):
        w = wobble(p, scale, seed)
        if c and w > 0.22:
            return c
        return a if w > -0.05 else b
    return pick


class Grid:
    """A Vox whose shapes are given in studs. Cell (i, j, k) has its middle at (i, j, k + 0.5) * cell."""

    def __init__(self, cell=CELL, seed=0, rot=None, pos=(0, 0, 0)):
        self.cell, self.v, self.rot, self.pos = cell, Vox(seed), rot, V(pos)
        self.seed = seed * 7.31

    def at(self, c):
        return V((c[0] * self.cell, c[1] * self.cell, (c[2] + 0.5) * self.cell))

    def add(self, lo, hi, test, mat, ground=True):
        s = self.cell
        k0 = math.floor(lo[2] / s - 0.5)
        if ground and self.rot is None:
            k0 = max(0, k0)
        for i in range(math.floor(lo[0] / s), math.ceil(hi[0] / s) + 1):
            for j in range(math.floor(lo[1] / s), math.ceil(hi[1] / s) + 1):
                for k in range(k0, math.ceil(hi[2] / s) + 1):
                    p = V((i * s, j * s, (k + 0.5) * s))
                    if test(p):
                        self.v.cells[i, j, k] = mat(p) if callable(mat) else mat

    def ball(self, c, r, mat, rough=0.0):
        c, r = V(c), V(r if isinstance(r, (tuple, list)) else (r, r, r))

        def test(p):
            d = math.sqrt(sum(((p[a] - c[a]) / r[a]) ** 2 for a in range(3)))
            return d <= 1 + (rough * wobble(p, 0.22, self.seed) if rough else 0)
        self.add(c - r * (1 + rough), c + r * (1 + rough), test, mat)

    def box(self, lo, hi, mat):
        self.add(lo, hi, lambda p: all(lo[a] - 0.01 <= p[a] <= hi[a] + 0.01 for a in range(3)), mat)

    def cone(self, a, b, r0, r1, mat):
        """Round bar from a to b, r0 thick at a and r1 at b (radii)."""
        a, b = V(a), V(b)
        d = b - a
        big = max(r0, r1)

        def test(p):
            t = max(0.0, min(1.0, (p - a).dot(d) / max(d.length_squared, 1e-6)))
            return (p - a - d * t).length <= r0 + (r1 - r0) * t
        lo = V(map(min, a, b)) - V((big,) * 3)
        hi = V(map(max, a, b)) + V((big,) * 3)
        self.add(lo, hi, test, mat)

    def tube(self, pts, r0, r1, mat):
        n = len(pts) - 1
        for i, (a, b) in enumerate(zip(pts, pts[1:])):
            self.cone(a, b, r0 + (r1 - r0) * i / n, r0 + (r1 - r0) * (i + 1) / n, mat)

    def shard(self, a, b, r, mat, point=0.35, edge=None):
        """A crystal: six-sided bar from a to b that ends in a point."""
        a, b = V(a), V(b)
        d = b - a
        length = d.length
        axis = d / length
        u = axis.orthogonal().normalized()
        w = axis.cross(u)

        def test(p):
            q = p - a
            t = q.dot(axis) / length
            if not 0 <= t <= 1:
                return False
            x, y = q.dot(u), q.dot(w)
            hexd = max(abs(x), abs(x * 0.5 + y * 0.866), abs(x * 0.5 - y * 0.866))
            return hexd <= max(0.45, r * min(1.0, (1 - t) / point))

        def colour(p):
            if edge and (p - a).dot(axis) / length > 1 - point * 0.75:
                return edge
            return mat(p) if callable(mat) else mat
        lo = V(map(min, a, b)) - V((r,) * 3)
        hi = V(map(max, a, b)) + V((r,) * 3)
        self.add(lo, hi, test, colour)

    def remove(self, test):
        self.v.cells = {c: m for c, m in self.v.cells.items() if not test(self.at(c))}

    def paint(self, test, mat, surface=False):
        for c in list(self.v.cells):
            if surface and all((c[0] + n[0], c[1] + n[1], c[2] + n[2]) in self.v.cells for n, _, _ in SIDES):
                continue
            p = self.at(c)
            if test(p):
                self.v.cells[c] = mat(p) if callable(mat) else mat

    def exposed(self, c, n):
        return (c[0] + n[0], c[1] + n[1], c[2] + n[2]) not in self.v.cells

    def cover(self, mat, test):
        """Repaints cells that are open to the sky."""
        for c in list(self.v.cells):
            if self.exposed(c, (0, 0, 1)) and test(self.at(c)):
                self.v.cells[c] = mat

    def has(self, p):
        s = self.cell
        return (round(p[0] / s), round(p[1] / s), math.floor(p[2] / s)) in self.v.cells

    def surf(self, origin, d, far=26.0):
        """The last filled point on the ray from origin."""
        o, d = V(origin), V(d).normalized()
        last, t = o, 0.0
        while t < far:
            p = o + d * t
            if self.has(p):
                last = p
            t += 0.35
        return last

    def crater(self, p, size, rim, floor, origin):
        """A pit with a raised rim, pressed into whatever shape is there."""
        p, o, s = V(p), V(origin), self.cell
        lip = s * 1.15
        near = [c for c in self.v.cells if (self.at(c) - p).length <= size + lip]
        for c in near:
            self.v.cells[c] = rim
        for c in near:  # lift the rim by one block
            q = self.at(c)
            if (q - p).length <= size:
                continue
            out = max(range(3), key=lambda a: abs(q[a] - o[a]))
            n = list(c)
            n[out] += 1 if q[out] >= o[out] else -1
            d = (self.at(n) - p).length
            if tuple(n) not in self.v.cells and size < d <= size + lip + s * 0.25 and n[2] >= 0:
                self.v.cells[tuple(n)] = rim
        gone = [c for c in self.v.cells if (self.at(c) - p).length <= size]
        for c in gone:
            del self.v.cells[c]
        for i, j, k in gone:
            for (a, b, d), _, _ in SIDES:
                q = (i + a, j + b, k + d)
                if q in self.v.cells and (self.at(q) - p).length <= size + s:
                    self.v.cells[q] = floor

    def pits(self, origin, spots, rim, floor):
        """spots: (az, el, size in studs[, floor material])."""
        for az, el, size, *own in spots:
            self.crater(self.surf(origin, dirv(az, el)), size, rim, own[0] if own else floor, origin)


def cells_ball(g, c, r, pits, floor, seed, **kw):
    """The test piece's meteor ball, given in cells."""
    rocks.rock_ball(g.v, c, r, pits, floor, seed, **kw)


# ------------------------------------------------------------------ finishing
def measure(parts):
    """(glow share of the area, highest point, vertices)."""
    total = glow = 0.0
    verts = []
    for key, (vs, _) in parts.items():
        for i in range(0, len(vs), 4):
            a, b, c, d = (V(q) for q in vs[i:i + 4])
            area = (b - a).cross(c - a).length / 2 + (c - a).cross(d - a).length / 2
            total += area
            if key:
                glow += area
        verts.extend(vs)
    return glow / total, max(v[2] for v in verts), verts


class BrightMesh(Mesh):
    def quad(self, pts, mat, shade=1, rect=(0, 0, 1, 1)):
        if mat in ("a1Amber", "a1Honey"):
            shade = 2
        super().quad(pts, mat, shade, rect)


class Builder:
    def __init__(self, group, stage, earth, chunk):
        self.g, self.stage, self.earth, self.chunk = group, stage, earth, chunk
        self.made, self.report = [], []

    def finish(self, letter, grids, radius=None, height=None, ring=None, count=16, extra=None, vary=0.35):
        name = f"Meteor_{self.stage:02d}_{letter}"

        def emit():
            m = BrightMesh(self.g.kit, name)
            for gr in grids:
                if gr.rot is None:
                    gr.v.emit(m, gr.cell, (0, 0, gr.cell / 2), floor=0, vary=vary)
                else:
                    gr.v.emit(m, gr.cell, gr.pos, rot=gr.rot, vary=vary)
            if extra:
                extra(m)
            return m
        m = emit()
        if radius is None:  # the reach of most of the foot, sixteen ways round
            reach = [0.0] * 16
            for x, y, z in measure(m.parts)[2]:
                if 1.5 < z < 8:
                    n = int((math.atan2(y, x) + math.pi) / TAU * 16) % 16
                    reach[n] = max(reach[n], math.hypot(x, y))
            radius = max(7.5, min(11.0, sorted(reach)[13]))
        radius = round(radius, 1)
        for gr in grids:  # nothing sticks out where players walk
            if gr.rot is None:
                gr.remove(lambda p, c=gr.cell: p.z - c / 2 < 6 and math.hypot(p.x, p.y) > radius - c * 0.15)
            else:
                for q in list(gr.v.cells):
                    w = gr.pos + gr.rot @ (V(q) * gr.cell)
                    if w.z - gr.cell / 2 < 6 and math.hypot(w.x, w.y) > radius - gr.cell * 0.15:
                        del gr.v.cells[q]
        m = emit()
        glow, top, verts = measure(m.parts)
        over = max((math.hypot(x, y) for x, y, z in verts if 0.1 < z < 6), default=0) - radius
        own = grids[0]
        rock_top = (max(k for _, _, k in own.v.cells) + 1) * own.cell if own.rot is None else top
        height = round(min(22.0, max(12.0, height or rock_top)), 1)
        rocks.thrown_earth(m, ring or radius + 0.6, (self.earth, self.chunk), name, count)
        tris = sum(m.tris().values())
        flag = ""
        if tris > 6000:
            flag += " TRIANGLES"
        if glow > (0.25 if self.stage == 1 else 0.155):
            flag += " GLOW"
        if not any(k for k in m.parts):
            flag += " NOGLOW"
        if over > 1.0:
            flag += f" OVERHANG {over:.1f}"
        if top > 23:
            flag += f" TALL {top:.1f}"
        print(f"{name}: tris {tris} radius {radius} height {height} top {top:.1f} glow {glow * 100:.1f}%{flag}")
        self.report.append((name, tris, radius, height, glow))
        self.made.append(self.g.export(name, m, radius=radius, height=height))

    def rubble(self, mats, floor_glow, bit=None):
        """Four or five little rocks within 6 studs, under 2 high."""
        name = f"Meteor_{self.stage:02d}_Rubble"
        r = random.Random(zlib.crc32(name.encode()))
        m = Mesh(self.g.kit, name)
        spots = [(0.3, -0.2, 1.7), (-3.4, 1.2, 1.25), (2.6, 3.0, 1.1), (3.2, -2.6, 1.3), (-1.4, -3.6, 0.9)]
        for n, (x, y, s) in enumerate(spots):
            gr = Grid(0.6, self.stage * 10 + n)
            gr.ball((0, 0, 0.5), (s, s * r.uniform(0.8, 1.1), 1.5 if n == 0 else r.uniform(0.9, 1.3)), mix(*mats, scale=0.6, seed=n), 0.25)
            gr.remove(lambda p: p.z > 1.9)
            if n in (0, 3):
                top = max(gr.v.cells, key=lambda c: (c[2], -abs(c[0]) - abs(c[1])))
                gr.v.cells[top] = floor_glow
                gr.v.cells[top[0] + 1, top[1], top[2]] = floor_glow
            gr.v.emit(m, gr.cell, (x, y, gr.cell / 2), floor=0)
        if bit:
            bit(m)
        print(f"{name}: tris {sum(m.tris().values())}")
        self.made.append(self.g.export(name, m))


def chips(spots, mat, tile=1.25):
    """Loose tilted blocks, as an extra for finish(): (x, y, z, size)."""
    def add(m):
        for n, (x, y, z, s) in enumerate(spots):
            turn = Matrix.Rotation(0.5 + n * 0.8, 3, "Z") @ Matrix.Rotation(0.3 + n * 0.37, 3, "X")
            m.box((s, s, s), (x, y, z), mat, tile, turn)
    return add


# ------------------------------------------------------------------ 1 Amber Meadow (the test piece's four)
def near_line(x, z, pts):
    best = 1e9
    for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        dx, dz = bx - ax, bz - az
        t = max(0, min(1, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz)))
        best = min(best, math.hypot(x - ax - dx * t, z - az - dz * t))
    return best


def stage1(b):
    body = ("rockA", "rockB")
    g = Grid(seed=1)  # A: round, cratered, with glowing amber veins across the front
    cells_ball(g, (0, 0, 6), (7.5, 7.5, 7.6), [((6.0, 4.1, 9), 2.9), ((-4.3, 6.2, 7), 2.7), ((0.5, -1, 13.8), 2.7), ((5.2, -5.6, 5), 2.6),
                                             ((-7.1, -2.3, 8), 2.7), ((-1.5, -7.3, 9.5), 2.8), ((2.8, 7.6, 3.6), 1.8, ), ((7.9, -0.6, 3.4), 1.6)],
               "rockPit", 1, body=body, veins="amber")
    veins = (((-10, 12.4), (-6, 9.4), (-3, 11), (0.6, 7.6), (3, 8.6), (5.4, 5.2), (10, 5.8)),
             ((0.6, 7.6), (-1.2, 4.8), (1.2, 2.8), (-0.4, 0)), ((-3, 11), (-4.4, 14.2), (-1.6, 17.6)), ((3, 8.6), (3.4, 12), (6.4, 14.4)))
    g.paint(lambda p: p.y > 1.5 and min(near_line(p.x, p.z, v) for v in veins) < 0.95,
            lambda p: "amber" if wobble(p, 0.35, 4) > -0.05 else "a1Crys", surface=True)
    b.finish("A", [g], ring=10.8)

    halves = []  # B: split open like a book, both amber faces turned to the front
    for side, seed in ((-1, 2), (1, 12)):
        h = Grid(1.25, seed, rot=Matrix.Rotation(math.radians(side * 11), 3, "Y") @ Matrix.Rotation(math.radians(-side * 55), 3, "Z"), pos=(side * 5.0, 0, 8.2 - (side > 0) * 0.6))
        h.add((-9, -9, -10), (9, 9, 10), lambda p, seed=seed, side=side: p.x * side >= -0.4
              and (p.x / 6.4) ** 2 + (p.y / 6.6) ** 2 + (p.z / 8.8) ** 2 <= 1 + 0.14 * wobble(p, 0.22, seed), mix("rockA", "rockB", seed=seed))
        h.pits((side * 2.4, 0, 0), [(side * 90, 22, 2.3), (side * 55, -8, 2.0), (side * 125, -5, 2.1), (side * 80, 62, 1.9)], "rockRim", "rockPit")
        face = lambda p: (p.y / 6.6) ** 2 + (p.z / 8.8) ** 2
        h.paint(lambda p: abs(p.x) < 0.8, "rockRim")
        h.paint(lambda p, f=face, k=seed: abs(p.x) < 0.8 and f(p) < 0.66 + wobble(p, 0.35, k + 9) * 0.3,
                lambda p, k=seed: "a1Honey" if (w := wobble(p, 0.27, k + 3)) < -0.46 else "amber" if w < -0.02 else "a1Crys")
        for c, m in list(h.v.cells.items()):  # a few facets stand proud of the cut
            q = (c[0] - side, c[1], c[2])
            if c[0] == 0 and m in ("a1Crys", "amber") and face(h.at(c)) < 0.34 and wobble(c, 0.5, seed) > 0.16:
                h.v.cells[q] = m
        halves.append(h)
    b.finish("B", halves, radius=11.0, ring=11.6)

    g = Grid(seed=3)  # C: egg-shaped and leaning, with amber crystals bursting out
    cells_ball(g, (0, 0, 7.4), (6.4, 6.4, 9.2), [((5.1, 3.4, 7), 2.6), ((-4.3, 4.5, 11), 2.4), ((-5.5, -2.5, 5), 2.5), ((1.9, -5.5, 12), 2.2), ((2.8, 5.3, 13.4), 1.7)],
               "a1Amber", 6, body=body)
    for c, mat in list(g.v.cells.items()):
        if mat == "a1Amber" and wobble(c, 0.34, 9.0) > -0.24:
            g.v.cells[c] = "amber"
    g.v.cells = {(i + round((k - 4) * 0.24), j, k): c for (i, j, k), c in g.v.cells.items()}
    for (x, y, z), (dx, dy, dz), n in (((-4, 4, 6), (-0.6, 0.45, 0.66), 8), ((5, 0, 12), (0.7, -0.1, 0.7), 6), ((2, -5, 5), (0.2, -0.75, 0.6), 6), ((-2, -2, 12), (-0.55, -0.3, 0.78), 6)):
        for t in range(n):
            w = 1 if t < n - 3 else 0
            p = [round(x + dx * t), round(y + dy * t), round(z + dz * t)]
            g.v.box(p, [q + w for q in p], "a1Honey" if t < 2 else "a1Crys")
    b.finish("C", [g], ring=10)

    g = Grid(seed=4)  # D: low and wide, a bowl heaped with amber under a fossil rib cage
    cells_ball(g, (0, 0, 2.6), (8.5, 8, 6), [((7.6, 3.6, 4), 2.2), ((-6.2, 5.7, 3.6), 2.3), ((-7.4, -3.6, 4), 2.1), ((4.4, -7.1, 3.4), 2.2)], "rockPit", 4, body=body)
    for i, j, k in list(g.v.cells):
        if (i / 5.9) ** 2 + (j / 5.6) ** 2 + ((k - 9) / 5) ** 2 <= 1:
            del g.v.cells[i, j, k]
    gold = lambda c: "a1Honey" if (w := wobble(c, 0.3, 7.0)) < -0.42 else "amber" if w < 0.02 else "a1Crys"
    g.v.fill((-6, -6, 4), (6, 6, 11), lambda i, j, k: (i / 5.6) ** 2 + (j / 5.3) ** 2 + ((k - 6.2) / 4.9) ** 2 <= 1,
             lambda i, j, k: gold((i, j, k)))
    for x, y, top in ((-2, 3, 13), (2, 1, 12), (3, 4, 11)):  # points of amber standing out of the heap
        g.v.box((x, y, 8), (x, y, top), "a1Crys")
        g.v.box((x - 1, y, 8), (x, y, top - 2), "amber")
    for i, top, low in ((-4, 7, 4), (-3, 7, 5), (0, 8, 3), (1, 8, 5), (4, 7, 4)):  # drips over the front
        for k in range(top, low - 1, -1):
            js = [j for a, j, c in g.v.cells if a == i and c == k]
            if js:
                g.v.cells[i, max(js) + 1, k] = "a1Crys" if k > low else "amber"
    for j in (-4, -1, 2, 5):
        for s in (-1, 1):
            for t in range(16):
                a = math.pi * 0.5 * t / 15
                g.v.cells[round(s * 6.4 * math.cos(a)), j, round(5 + 7.4 * math.sin(a))] = "bone" if t % 5 else "boneD"
    g.v.box((0, -6, 12), (0, 6, 13), "bone")
    g.v.box((-1, 6, 11), (1, 9, 13), "bone")
    g.v.cells[-1, 9, 13] = g.v.cells[1, 9, 13] = "rockPit"
    b.finish("D", [g], ring=11.6)
    b.rubble(body, "amber")


# ------------------------------------------------------------------ 2 Tar Pits
def tar_drip(g, origin, az, el, down, wide=False, mat="t2Tar"):
    """Tar running down the outside from the point seen at (az, el): a fat glossy rope with a drop at the end."""
    top = g.surf(origin, dirv(az, el))
    out = dirv(az)
    side = V((out.y, -out.x, 0))
    reach = math.hypot(top.x - origin[0], top.y - origin[1])
    z, last = top.z + 0.6, None
    n = 0
    while z > max(top.z - down, 0.6):
        p = g.surf((origin[0], origin[1], z), out)
        r = math.hypot(p.x - origin[0], p.y - origin[1])
        reach = max(min(r, reach + g.cell), reach - g.cell * 0.55)  # sticky: it leaves the surface slowly
        q = V((origin[0], origin[1], z)) + out * (reach + g.cell * 0.7)
        for off in ((-0.65, 0.65) if wide else (0,)):
            w = q + side * off
            g.box(w - V((0.55,) * 3), w + V((0.55,) * 3), "t2Shine" if (n % 4 == 1 and off <= 0) else mat)
            g.box(w - out * 1.1 - V((0.55,) * 3), w - out * 1.1 + V((0.55,) * 3), mat)
        last, z, n = q, z - g.cell, n + 1
    if last:
        g.ball(last, 1.6 if wide else 1.3, mat)
        tip = last + out * 1.0 + V((0, 0, 0.5))
        g.box(tip - V((0.5,) * 3), tip + V((0.5,) * 3), "t2Shine")


def bubble(g, p, r, mat="t2Tar", glow="t2Glow", cap=False):
    p = V(p)
    g.ball(p, r, mix(mat, mat, "t2Shine", scale=0.4))
    for n in range(10):  # a hot ring where it breaks the surface
        a = TAU * n / 10
        q = p + V((math.cos(a) * r, math.sin(a) * r, -r * 0.25))
        g.box(q - V((0.6,) * 3), q + V((0.6,) * 3), glow)
    if cap:
        g.paint(lambda q: (q - p - V((r * 0.15, r * 0.35, r * 0.85))).length < r * 0.62, glow, surface=True)


def stage2(b):
    body = mix("t2A", "t2B", seed=2)
    g = Grid(seed=21)  # A: a lump with a giant bone stuck in its top
    g.ball((0, 0, 4.5), (9.6, 8.6, 7), body, 0.14)
    g.ball((-4.2, 1.5, 8), (5.2, 5, 4.6), body, 0.1)
    g.ball((4.6, -2, 6.5), (5.4, 5, 5.4), body, 0.1)
    o = (0, 0, 6)
    g.pits(o, [(25, 8, 2.6), (-68, 20, 2.4), (105, 25, 2.3), (170, 30, 2.6), (-140, 10, 2.2)], "t2Rim", "t2Tar")
    g.paint(lambda p: p.z > 8.6 + wobble(p, 0.3, 4) * 2.2 and math.hypot(p.x - 0.5, p.y) < 6.4, "t2Tar", surface=True)
    for az, el, down, wide in ((8, 48, 9, True), (-42, 45, 6, False), (55, 44, 7.5, False), (-100, 50, 8, True), (135, 45, 6, False)):
        tar_drip(g, o, az, el, down, wide)
    g.paint(lambda p: abs(wobble(p, 0.19, 9.3)) < 0.028 and p.z < 9, "t2Glow", surface=True)
    for p in ((-3.2, 2.6, 11.8), (3.8, 1.2, 11.2), (0.4, -3, 11.4)):
        bubble(g, p, 1.35)
    bone = Grid(0.9, 2)
    bone.cone((0, 0, 9), (5.6, 1.0, 19), 1.5, 1.15, mix("bone", "bone", "boneD", scale=0.3))
    for off in ((-1.5, 0, 0.9), (1.5, 0, -0.9)):
        bone.ball(V((6.1, 1.1, 19.9)) + V(off), 1.85, "bone")
    b.finish("A", [g, bone], radius=10.2)

    g = Grid(seed=22)  # B: a bubbling tar cauldron
    g.ball((0, 0, 5.0), (10.8, 10.8, 6.2), body, 0.04)
    g.remove(lambda p: p.z > 9.4)
    g.add((-9, -9, 8.4), (9, 9, 11.4), lambda p: math.hypot(p.x, p.y) < 6.7 and p.z < 11.4, mix("t2B", "t2A", seed=12))
    g.add((-11, -11, 11.2), (11, 11, 13.8), lambda p: 6.2 < math.hypot(p.x, p.y) < 9.4 + wobble(p, 0.3, 5) * 0.6, "t2Rim")
    g.add((-7.5, -7.5, 9), (7.5, 7.5, 13.2), lambda p: math.hypot(p.x, p.y) < 6.6 and 9 < p.z < 13.2, mix("t2Tar", "t2Tar", "t2Shine", scale=0.21, seed=3))
    g.pits((0, 0, 5.0), [(18, -4, 2.5), (-55, 2, 2.0, "t2Tar"), (80, -10, 1.8, "t2Tar"), (150, 0, 2.3), (-130, -5, 2.0, "t2Tar")], "t2Rim", "t2Glow")
    for az, down, wide in ((-24, 10, True), (34, 7, False), (148, 8, True), (-146, 6, False), (178, 9, True)):
        lip = dirv(az) * 8.6
        g.box(lip + V((-1.2, -1.2, 12.0)), lip + V((1.2, 1.2, 13.8)), "t2Tar")
        tar_drip(g, (0, 0, 7), az, 34, down, wide)
    g.box((-3.4, 6.2, 12.4), (1.2, 10.2, 13.8), "t2Tar")  # boiling over the front
    bubble(g, (-1.4, 0.6, 15.6), 4.2, cap=True)
    bubble(g, (4.6, -1.4, 14.6), 2.6, cap=True)
    bubble(g, (2.4, 4.6, 13.6), 1.8, cap=True)
    b.finish("B", [g], radius=10.8, extra=chips([(1.8, 1.4, 21.4, 1.5), (-5.8, -0.6, 20.2, 1.0), (5.8, -1.2, 19.4, 1.1)], "t2Tar", 1.6))

    g = Grid(seed=23)  # C: three sagging lumps stacked and leaning
    g.ball((1.6, 0, 3.6), (9.2, 8.6, 5.6), body, 0.1)
    g.ball((-1.0, 0.5, 10.4), (6.8, 6.4, 4.4), mix("t2B", "t2A", seed=11), 0.1)
    g.ball((-4.6, 0, 16.2), (4.8, 4.6, 4.0), body, 0.08)
    g.remove(lambda p: 7.8 < p.z < 9.4 and math.hypot(p.x - 0.2, p.y - 0.3) > 4.2)
    g.remove(lambda p: 13.4 < p.z < 15.0 and math.hypot(p.x + 3.0, p.y - 0.2) > 2.8)
    g.cover("t2Glow", lambda p: (7 < p.z < 8.2 and math.hypot(p.x - 0.2, p.y - 0.3) > 5.6 and wobble(p, 0.3, 1) > 0))
    g.pits((1.6, 0, 3.6), [(40, 12, 2.4), (-35, 4, 2.0), (120, 15, 2.2), (-120, 20, 2.2), (180, 15, 2.0)], "t2Rim", "t2Tar")
    g.pits((-1, 0.5, 10.4), [(-15, 5, 1.8), (150, 10, 1.7)], "t2Rim", "t2Glow")
    g.paint(lambda p: p.z > 18 + wobble(p, 0.4, 2) * 1.6, "t2Tar", surface=True)
    g.cover("t2Tar", lambda p: p.z > 7 and wobble(p, 0.22, 6) > -0.2)
    for o, az, el, down, wide in (((-4.6, 0, 16), 20, 30, 9, False), ((-4.6, 0, 16), -105, 35, 11, True), ((-1, 0.5, 10.4), -28, 30, 8, True),
                                  ((-1, 0.5, 10.4), 75, 30, 7, False), ((1.6, 0, 3.6), 5, 45, 6, False), ((1.6, 0, 3.6), 95, 42, 6, True), ((-1, 0.5, 10.4), 160, 30, 7, True)):
        tar_drip(g, o, az, el, down, wide)
    for o, az, el in (((1.6, 0, 3.6), 24, 46), ((1.6, 0, 3.6), -62, 40), ((-1, 0.5, 10.4), 48, 40), ((-4.6, 0, 16), -30, 62)):
        p = g.surf(o, dirv(az, el))
        g.box(p - V((1.3, 1.3, 0.7)), p + V((1.3, 1.3, 0.7)), "t2Glow")
    bubble(g, (-4.2, 0.8, 19.8), 1.5)
    b.finish("C", [g], radius=10.4)

    g = Grid(seed=24)  # D: torn in two, with strings of tar between the halves
    g.ball((-6.4, 0, 6.2), (5.4, 7.4, 8.4), body, 0.09)
    g.ball((6.4, 0, 4.6), (5.0, 6.8, 6.2), mix("t2B", "t2A", seed=13), 0.09)
    g.remove(lambda p: -3.4 + (p.z - 6) * 0.14 < p.x < 3.4 + (p.z - 6) * 0.12)
    g.pits((-6, 0, 6.2), [(-25, 12, 2.4), (-90, 30, 2.2), (-150, 5, 2.4), (-40, 62, 1.9)], "t2Rim", "t2Tar")
    g.pits((5.8, 0, 4.6), [(35, 20, 2.2), (95, 15, 2.0), (150, 30, 2.0)], "t2Rim", "t2Glow")
    for side, edge in ((-1, -3.4), (1, 3.4)):  # the hot torn faces
        x = edge + side * 0.6
        g.paint(lambda p: abs(p.x - x - (p.z - 6) * 0.12) < 1.1 and (p.y / 4.2) ** 2 + ((p.z - 5.5) / 3.6) ** 2 < 1, "t2Glow", surface=True)
    g.paint(lambda p: p.z > 11.4 + wobble(p, 0.35, 1) * 2 and p.x < 0, "t2Tar", surface=True)
    for az, el, down in ((-15, 52, 9), (-75, 50, 7), (40, 45, 6)):
        tar_drip(g, (-6, 0, 6.2), az, el, down)
    strings = Grid(0.8, 5)
    for (a, c, sag, r) in (((-4.4, 3.4, 12.0), (4.4, 3.8, 9.2), 3.6, 1.15), ((-4.2, -1.6, 13.6), (4.4, -1, 10.2), 1.4, 1.0),
                           ((-3.8, 5.0, 6.2), (4.0, 4.6, 4.8), 2.8, 0.9), ((-3.8, -4.4, 8), (4, -4, 6), 2.6, 0.9)):
        a, c = V(a), V(c)
        pts = [a.lerp(c, t / 8) - V((0, 0, sag * 4 * (t / 8) * (1 - t / 8))) for t in range(9)]
        strings.tube(pts, r, r, "t2Tar")
        strings.ball(pts[4] - V((0, 0, 1.1)), r + 0.55, "t2Tar")
        strings.paint(lambda p, q=pts[4]: (p - q - V((0.4, 0.9, -0.6))).length < 1.0, "t2Shine")
    b.finish("D", [g, strings], radius=10.8)

    def bit(m):
        m.box((2.6, 0.7, 0.7), (-0.6, 3.2, 0.5), "bone", 1, Matrix.Rotation(0.5, 3, "Z"))
        for x, y, s in ((-4.0, -1.2, 2.2), (1.6, 1.8, 1.6)):
            m.box((s, s, 0.35), (x, y, 0.18), "t2Tar", 1)
    b.rubble(("t2A", "t2B"), "t2Glow", bit)


# ------------------------------------------------------------------ 3 Fern Valley
def frond(g, base, az, length, rise, mat="f3Fern", tip="f3Tip", wide=2.9):
    """An arching fern leaf: one saw-edged blade with a pale rib."""
    base, out = V(base), dirv(az)
    side = V((out.y, -out.x, 0))
    steps = int(length / (g.cell * 0.75))
    h = V((g.cell * 0.52,) * 3)
    for n in range(steps + 1):
        t = n / steps
        p = base + out * (length * t) + V((0, 0, rise * math.sin(t * math.pi * 0.74)))
        w = wide * min(1.0, 0.35 + t * 2.4) * (1 - t * 0.85) * (1.0 if n % 3 else 0.5)
        for k in range(-int(w / g.cell * 1.4) - 1, int(w / g.cell * 1.4) + 2):
            off = k * g.cell * 0.72
            if abs(off) <= w:
                q = p + side * off - V((0, 0, abs(off) * 0.85))
                g.box(q - h, q + h, tip if k == 0 or t > 0.84 else mat)


def stage3(b):
    body = mix("f3A", "f3B", seed=3)
    moss = lambda thr, seed: (lambda p: wobble(p, 0.17, seed) > thr)

    g = Grid(seed=31)  # A: a mossy boulder split down the middle, ferns bursting out of the cleft
    g.ball((0, 0, 5.8), (9.6, 8.2, 8.8), body, 0.09)
    gap = lambda p: abs(p.x - (p.z - 6) * 0.1 - wobble(p, 0.3, 2) * 0.8)
    g.remove(lambda p: gap(p) < max(0.0, (p.z - 3.2) * 0.34))
    g.pits((-4, 0, 6), [(-30, 5, 2.4), (-95, 30, 2.2), (-150, 10, 2.4)], "f3Rim", "f3Pit")
    g.pits((4, 0, 6), [(38, -6, 2.6), (100, 30, 2.0), (140, 5, 2.4)], "f3Rim", "f3Pit")
    g.paint(lambda p: gap(p) < max(0.0, (p.z - 3.2) * 0.34) + 1.1 and p.z < 9.5 and abs(p.y) < 6.4, "f3Glow", surface=True)
    g.cover("f3Moss", lambda p: p.z > 7.5 and wobble(p, 0.19, 5) > -0.32)
    g.paint(lambda p: p.z > 11.5 + wobble(p, 0.4, 8) * 2.5 and abs(p.x) > 3, "f3Moss", surface=True)
    fern = Grid(0.9, 6)
    for base, az, length, rise in (((0, 2.0, 8), -12, 10, 6.5), ((0, 0, 10), 72, 10.5, 8), ((0, -1, 10), -78, 10.5, 9.5), ((0, -2, 9), 168, 8.5, 9),
                                   ((0, 0.5, 9), 38, 6, 11.5), ((0, -0.5, 9), -40, 5.5, 12)):
        frond(fern, base, az, length, rise)
    fern.remove(lambda p: p.z < 6 and math.hypot(p.x, p.y) > 9.4)
    b.finish("A", [g, fern], radius=10.2)

    g = Grid(seed=32)  # B: a hollow meteor with a tree on top, its roots gripping the rock
    o = (0, 0, 6.6)
    g.ball(o, (8.4, 8, 8), body, 0.07)
    g.pits(o, [(-80, 10, 2.5), (85, -5, 2.3), (140, 30, 2.5), (-140, 20, 2.3), (180, -10, 2.0), (62, 28, 1.8)], "f3Rim", "f3Pit")
    mouth = V((0.4, 7.8, 5.6))
    g.paint(lambda p: (p - mouth).length < 6.4 and p.y > 2.5, "f3Rim", surface=True)
    g.remove(lambda p: (p - mouth).length < 4.9)
    g.paint(lambda p: (p - mouth).length < 6.0, "f3Pit", surface=True)
    g.paint(lambda p: abs(wobble(p, 0.19, 17)) < 0.022 and p.y < 2, "f3Glow", surface=True)
    g.cover("f3Moss", lambda p: p.z > 9 and wobble(p, 0.21, 1) > 0.0)
    seed = Grid(0.9, 12)
    seed.ball((0.4, 5.0, 4.8), (2.4, 2.0, 2.9), mix("f3Glow", "f3Glow", "f3Tip", scale=0.4))
    for x in (-2.0, 0.4, 2.8):  # little roots holding the seed
        seed.tube([(x, 6.4, 1.2), (x * 0.7, 6.2, 3.2), (x * 0.35 + 0.2, 6.6, 5.0 - abs(x - 0.4) * 0.6)], 0.6, 0.45, "bark")
    wood = Grid(1.0, 7)
    for az, turn, low in ((28, 18, 0), (-34, -22, 0), (100, 10, -30), (-105, -14, -30), (170, 25, -25), (62, -28, 18)):
        pts = [V((-0.6, -0.8, 15.4))]
        for n in range(1, 7):
            el = 72 - (72 - low + 4) * n / 6
            a = az + turn * math.sin(n / 6 * math.pi)
            p = g.surf(o, dirv(a, el))
            pts.append(p + dirv(a, el) * 0.7)
        wood.tube(pts, 1.25, 0.6, "bark")
    wood.tube([(-0.6, -0.8, 13.5), (-1.4, -1.2, 16), (-0.2, -1.4, 18.6)], 1.9, 1.2, "bark")
    crown = Grid(1.25, 8)
    leaves = mix("f3Fern", "f3Moss", "f3Tip", scale=0.23, seed=9)
    crown.ball((0, -1.4, 19.2), (5.6, 5, 2.9), leaves, 0.3)
    crown.ball((-4.6, -0.6, 17.6), (3.2, 3, 2.3), leaves, 0.3)
    crown.ball((4.4, -2.2, 17.8), (3.4, 3, 2.3), leaves, 0.3)
    b.finish("B", [g, wood, crown, seed], radius=9.8)

    g = Grid(seed=33)  # C: low and terraced, with a waterfall stepping down the front
    tiers = ((0, 4.4, 0.0, 10.2, 9.4), (4.4, 8.2, -1.6, 7.8, 7.0), (8.2, 12.2, -3.0, 5.4, 4.6))
    for z0, z1, y, rx, ry in tiers:
        g.add((-12, y - 11, z0), (12, y + 11, z1),
              lambda p: z0 <= p.z < z1 and (p.x / rx) ** 2 + ((p.y - y) / ry) ** 2 <= 1 + 0.22 * wobble(p, 0.2, z0), body)
    g.pits((0, -1, 2.5), [(58, 2, 2.1), (-62, 0, 2.2), (112, 8, 2.0), (-118, 5, 2.3), (175, 3, 2.1)], "f3Rim", "f3Pit")
    g.pits((0, -2.5, 7), [(70, 5, 1.7), (-75, 8, 1.6), (150, 5, 1.8)], "f3Rim", "f3Pit")
    g.cover("f3Moss", lambda p: wobble(p, 0.2, 12) > -0.12)
    g.remove(lambda p: p.z > 10.6 and math.hypot(p.x, p.y + 3) < 2.9)
    g.paint(lambda p: math.hypot(p.x, p.y + 3) < 3.2 and p.z > 8.4, "f3Glow", surface=True)
    water = Grid(1.25, 9)
    flow = mix("f3Water", "f3Water", "g5Frost", scale=0.45)
    y_edge = []
    for n, (z0, z1, y, rx, ry) in enumerate(reversed(tiers)):
        front = max((g.at(c).y for c in g.v.cells if abs(g.at(c).x) < 2 and z0 < g.at(c).z < z1), default=y + ry)
        y_edge.append((z1, z0, front))
    prev = -3.0
    for z1, z0, front in y_edge:
        top = math.floor(z1 / CELL - 0.5) * CELL + CELL * 0.5
        for c in list(g.v.cells):
            p = g.at(c)
            if abs(p.x) < 2.0 and prev - 0.5 < p.y <= front and abs(p.z - top) < 0.7 and g.exposed(c, (0, 0, 1)):
                g.v.cells[c] = "f3Water"
        water.box((-1.3, front + 1.1, max(0.6, z0 - 0.4)), (1.3, front + 1.4, z1 - 0.6), flow)
        water.box((-2.6, front + 1.1, max(0.6, z0)), (2.6, front + 1.4, max(1.2, z0 + 0.9)), "g5Frost")
        prev = front
    water.add((-5, prev, 0), (5, 11.4, 1.2), lambda p: p.z < 1.2 and (p.x / 4.4) ** 2 + ((p.y - prev - 1) / 3.0) ** 2 <= 1, "f3Water")
    fern = Grid(0.9, 10)
    for base, az, length, rise in (((-4.6, -2, 11.6), -70, 6, 3.6), ((3.6, -4, 11.6), 110, 6, 4), ((-3.0, -5, 11.6), -150, 6, 4.5),
                                   ((7.2, 1, 4.4), 72, 4.5, 3.2), ((-7.8, 2, 4.4), -55, 5, 3.0), ((5.0, -1.5, 8.2), 50, 5, 3.0)):
        frond(fern, base, az, length, rise, wide=1.7)
    b.finish("C", [g, water, fern], radius=10.8, height=14.0)

    def bit(m):
        gr = Grid(0.6, 4)
        frond(gr, (-1.6, 1.4, 0.3), -20, 3.2, 1.0, wide=1.0)
        frond(gr, (-1.6, 1.4, 0.3), 110, 3.0, 0.9, wide=1.0)
        gr.v.emit(m, 0.6, (0, 0, 0.3), floor=0)
    b.rubble(("f3A", "f3B"), "f3Glow", bit)


# ------------------------------------------------------------------ 4 Volcano Ridge
def facets(g, centre, planes, mat, reach=14.0):
    """A sharp many-sided stone: planes are (direction, distance from centre). mat(face number, edge closeness, p)."""
    c = V(centre)
    ps = [(V(n).normalized(), d) for n, d in planes]

    def rank(p):
        q = p - c
        vals = sorted(((q.dot(n) - d, i) for i, (n, d) in enumerate(ps)), reverse=True)
        return vals[0], vals[1]
    g.add(c - V((reach,) * 3), c + V((reach,) * 3), lambda p: rank(p)[0][0] <= 0, lambda p: mat(rank(p)[0][1], rank(p)[0][0] - rank(p)[1][0], p))


def stage4(b):
    body = mix("v4A", "v4B", seed=4)
    crack = lambda seed, thr: (lambda p: abs(wobble(p, 0.17, seed)) < thr)

    g = Grid(seed=41)  # A: jagged basalt split by lava cracks
    rnd = random.Random(41)
    planes = [(dirv(az + rnd.uniform(-14, 14), el + rnd.uniform(-8, 8)), rnd.uniform(6.6, 9.2)) for el, n in ((-10, 6), (32, 5), (68, 3)) for az in range(0, 360, 360 // n)]
    facets(g, (0, 0, 7), planes + [(dirv(0, 90), 9)], lambda f, e, p: ("v4A", "v4B", "v4A", "v4B", "v4Rim")[f % 5] if e > 0.5 else "v4Rim")
    for a, c, r in (((-2, 0, 9), (-12.2, -1, 21.8), 3.3), ((3, -2, 11), (4.4, -4, 19.5), 2.6), ((4, 2, 7), (13.8, 3, 11.4), 2.8), ((-1, 3, 11), (-2.5, 6, 17.5), 2.2)):
        g.shard(a, c, r, body, 0.7, edge="v4Ash")
    g.pits((0, 0, 7), [(20, 12, 2.5), (-80, 5, 2.2, "v4B"), (130, 30, 2.4), (-155, 15, 2.2, "v4B")], "v4Ash", "v4Lava")
    g.paint(crack(6.2, 0.024), "v4Lava", surface=True)
    b.finish("A", [g], radius=10.0)

    g = Grid(1.0, 42)  # B: a bundle of six-sided columns, leaning, with lava between
    r, spots = 2.9, [(0, 0, 21.8), (5.2, 0, 9.5), (-5.2, 0, 17.0), (2.6, 4.5, 7.0), (-2.6, 4.5, 11.5), (2.6, -4.5, 13), (-2.6, -4.5, 9.5),
                     (7.8, 4.5, 4), (-7.8, 4.5, 6.5), (7.8, -4.5, 18.0), (-7.8, -4.5, 5.5), (0, -9, 7)]
    hexd = lambda x, y: max(abs(y), abs(y * 0.5 + x * 0.866), abs(y * 0.5 - x * 0.866))  # a flat side faces the front
    lean = lambda z: z * 0.10 - 0.8
    for n, (x, y, h) in enumerate(spots):
        def inside(p, x=x, y=y, h=h):
            return p.z <= h and hexd(p.x - lean(p.z) - x, p.y - y) <= r - 0.55
        skin = ("v4A", "v4B", "v4A")[n % 3] if n % 4 else "v4B"
        g.add((x - 4, y - 4, 0), (x + 5, y + 4, h), inside, lambda p, h=h, skin=skin: "v4Rim" if p.z > h - 1.0 else skin)
    g.add((-9, -8, 0), (10, 8, 12), lambda p: hexd(p.x - lean(p.z), p.y) <= 5.6 and p.z < 9.5 + wobble(p, 0.3, 1) * 4 and not g.has(p),
          mix("v4Lava", "v4Lava", "v4Hot", scale=0.3))
    for x, y, h in (spots[0], spots[2], spots[4]):  # broken tops still molten
        g.paint(lambda p: abs(p.z - (h - 0.5)) < 0.8 and hexd(p.x - lean(p.z) - x, p.y - y) < 1.3, "v4Hot")
    g.pits((0, 0, 8), [(-112, -8, 2.0), (104, 5, 2.0)], "v4Ash", "v4Lava")
    b.finish("B", [g], radius=10.6, extra=chips([(10.0, 1.5, 9.0, 1.8), (-9.0, -1, 12.5, 1.4)], "v4B"))

    g = Grid(seed=43)  # C: a little volcano
    cone = lambda p: 11.2 - p.z * 0.56 - min(p.z, 4) * 0.28 + wobble(p, 0.24, 8) * 1.3
    g.add((-12, -12, 0), (12, 12, 15), lambda p: p.z < 13.8 + wobble(p, 0.35, 3) * 1.5 and math.hypot(p.x, p.y) < cone(p), body)
    g.add((-7, -7, 11), (7, 7, 15.6), lambda p: 11.5 < p.z < 14.4 + wobble(p, 0.4, 6) * 2.0 and 2.6 < math.hypot(p.x, p.y) < 5.0, mix("v4Ash", "v4B", seed=2))
    g.pits((0, 0, 4), [(30, -2, 2.4, "v4B"), (-58, 8, 2.0, "v4B"), (108, -5, 2.0), (175, 8, 2.3, "v4B"), (-125, -8, 2.0, "v4B")], "v4Rim", "v4Lava")
    g.remove(lambda p: p.z > 10.8 and math.hypot(p.x, p.y) < 3.1)
    g.paint(lambda p: p.z < 10.4 and math.hypot(p.x, p.y) < 2.6 and p.z > 8, mix("v4Hot", "v4Lava", scale=0.35), surface=True)
    for az0, end, seed in ((-14, 0.5, 1.0), (96, 8, 2.0), (-128, 7, 3.0)):
        def river(p, az0=az0, end=end, seed=seed):
            rho = math.hypot(p.x, p.y)
            if p.z < end or rho < 2:
                return False
            az = math.degrees(math.atan2(p.x, p.y))
            d = (az - az0 - wobble((p.z, seed, 0), 0.3, seed) * 30 + 180) % 360 - 180
            return abs(math.radians(d)) * rho < 0.6
        g.paint(river, "v4Lava", surface=True)
    spurt = Grid(0.9, 3)  # a spurt of lava and the rocks it throws
    spurt.cone((0, 0, 9.5), (0.4, 0, 16.6), 1.2, 0.5, mix("v4Lava", "v4Hot", scale=0.4))
    spurt.ball((0.6, 0, 18.0), 1.0, "v4Hot")
    for p, rr in (((-3.2, 1.0, 17.0), 1.5), ((3.4, -0.6, 18.6), 1.15)):
        spurt.ball(p, rr, mix("v4B", "v4Ash", scale=0.5), 0.2)
    b.finish("C", [g, spurt], radius=10.8, height=16.0)

    g = Grid(seed=44)  # D: a cracked egg of stone with a molten core, its lid knocked aside
    o = V((-1.6, 0, 8.4))
    egg = lambda p, grow=0.0: ((p.x - o.x) / (7.4 + grow)) ** 2 + ((p.y - o.y) / (7.4 + grow)) ** 2 + ((p.z - o.z) / (10.2 + grow)) ** 2 <= 1
    zig = lambda p: 12.2 + abs((math.atan2(p.x - o.x, p.y - o.y) / TAU * 7) % 1 - 0.5) * 7 - 1.6
    g.add((-11, -9, 0), (8, 9, 19), lambda p: egg(p) and p.z < zig(p) and not (egg(p, -2.6) and p.z > 7), body)
    g.pits(o, [(30, -12, 2.4, "v4B"), (-70, 0, 2.2), (120, -8, 2.3, "v4B"), (-150, 8, 2.4)], "v4Rim", "v4Lava")
    g.paint(lambda p: abs(p.x - o.x - 1.4 - wobble(p, 0.4, 4) * 2.4) < 0.75 and p.y > 0 and p.z > 4, "v4Hot", surface=True)
    g.paint(lambda p: abs(wobble(p, 0.19, 2.2)) < 0.017, "v4Lava", surface=True)
    g.paint(lambda p: p.z > zig(p) - 1.3 and p.z > 9, "v4Ash", surface=True)
    g.ball((-1.6, 0, 9.6), (5, 5, 5.2), mix("v4Lava", "v4Ash", "v4Hot", scale=0.32, seed=5))
    lid = Grid(1.25, 45, rot=Matrix.Rotation(math.radians(48), 3, "Y"), pos=(5.4, 0, 14.6))
    lid.add((-7, -7, -1), (7, 7, 7), lambda p: (p.x / 6.6) ** 2 + (p.y / 6.6) ** 2 + (p.z / 6.0) ** 2 <= 1 and p.z > 0.2 + abs((math.atan2(p.x, p.y) / TAU * 7) % 1 - 0.5) * 4
            and not (p.x / 4.6) ** 2 + (p.y / 4.6) ** 2 + (p.z / 4.0) ** 2 <= 1, body)
    lid.paint(lambda p: p.z < 2.8, "v4Ash", surface=True)
    b.finish("D", [g, lid], radius=10.2, extra=chips([(6.4, 4.4, 9.2, 1.6), (8.0, -2.6, 7.0, 1.2)], "v4A"))
    b.rubble(("v4A", "v4B"), "v4Lava")


# ------------------------------------------------------------------ 5 Glacier Cavern
def stage5(b):
    body = mix("g5A", "g5B", seed=5)
    ice = mix("g5Ice", "g5Ice", "g5Deep", scale=0.2, seed=2)

    g = Grid(seed=51)  # A: a comet that came in low, its spiked ice tail still in the air
    head = V((4.4, 0.5, 6.0))
    g.ball(head, (6.4, 6.6, 6.4), body, 0.08)
    g.pits(head, [(-4, 5, 2.2), (70, 25, 2.1), (-30, 45, 1.8), (150, 10, 2.1), (100, -15, 1.9)], "g5Frost", "g5Glow")
    shell = lambda p: (p - head).x * -0.75 + (p - head).z * 0.65 + wobble(p, 0.25, 3) * 3.4 > 1.4
    g.paint(shell, ice, surface=True)
    g.cone(head, (-1.6, -0.4, 11.6), 5.6, 2.6, ice)
    for a, c, r in (((1, 0, 9), (-13.8, -2, 21.4), 2.8), ((0, -1, 6), (-15.6, -2.5, 10.0), 2.5), ((2, 0.5, 9), (-3.6, 0, 22.4), 2.3),
                    ((1, 3, 8), (-9.6, 5.6, 14.6), 1.9), ((1, -3, 9), (-9, -6.5, 18.4), 1.9), ((0, 1, 6), (-10, 3.4, 6.6), 1.7)):
        g.shard(a, c, r, ice, 0.7, edge="g5Frost")
    g.tube([(3.0, 5.6, 10), (-2.6, 3.4, 13.6), (-9.0, 0.4, 18.2)], 0.9, 0.7, lambda p: "g5Glow")
    b.finish("A", [g], radius=10.6, ring=11.4)

    g = Grid(seed=52)  # B: a block of ice with a small dino frozen inside, sitting on its cracked rock
    g.ball((0, 0, 0.6), (10, 8.6, 6), body, 0.1)
    g.pits((0, 0, 1), [(48, 22, 2.3), (-52, 20, 2.1), (115, 28, 2.0), (-125, 25, 2.2), (180, 30, 2.3)], "g5Frost", "g5Glow")
    g.paint(lambda p: abs(wobble(p, 0.22, 7)) < 0.03, "g5Glow", surface=True)
    block = Grid(1.25, 53, rot=Matrix.Rotation(math.radians(5), 3, "Y"), pos=(0, 0, 13))
    chamfer = lambda p, hx=7.6, hy=5.2, hz=8.2: (abs(p.x) <= hx and abs(p.y) <= hy and abs(p.z) <= hz
                                                    and abs(p.x) + abs(p.z) <= hx + hz - 2.6 and abs(p.x) + abs(p.y) <= hx + hy - 2.2 and abs(p.y) + abs(p.z) <= hy + hz - 2.2)
    block.add((-8, -6, -9), (8, 6, 9), chamfer, ice)
    block.paint(lambda p: (abs(p.x) > 6.6) + (abs(p.z) > 7.2) + (abs(p.y) > 4.2) >= 2, "g5Frost", surface=True)
    block.remove(lambda p: p.y > 0.4 and abs(p.x) < 6.0 and abs(p.z) < 6.4)
    block.paint(lambda p: p.y > -1.6 and abs(p.x) < 6.9 and abs(p.z) < 7.2 and p.y < 1.0, "g5Deep")
    dino = Grid(0.75, 54, rot=block.rot, pos=block.pos)  # side view, head to +x
    d = lambda pts, r0, r1, m="g5Dino": dino.tube([V((x, 2.0, z)) for x, z in pts], r0, r1, m)
    d([(-0.6, -0.8), (1.0, -0.2)], 2.6, 2.3)
    d([(1.0, 0.6), (2.4, 2.8)], 1.5, 1.3)
    d([(2.2, 3.6), (4.6, 3.4)], 1.7, 1.1)
    d([(-1.4, -1.0), (-4.0, -1.6), (-5.4, 0.2), (-5.0, 2.2)], 1.6, 0.45)
    d([(-1.6, -2.2), (-2.2, -4.2), (-1.0, -5.4), (0.2, -5.4)], 1.1, 0.7)
    d([(0.8, -2.2), (1.6, -3.8), (1.4, -5.4), (2.8, -5.4)], 0.95, 0.65)
    d([(1.8, -0.2), (3.6, -0.8), (4.0, -1.8)], 0.6, 0.5)
    dino.paint(lambda p: p.z < -0.8 and -1.8 < p.x < 2.2 and p.z > -2.8, "g5Belly")
    dino.paint(lambda p: 1.4 < p.x < 3.2 and 0 < p.z < 2.4 and p.z < (p.x - 0.6) * 1.2, "g5Belly")
    for x, z in ((-2.4, 1.8), (-0.8, 2.3), (0.6, 2.8), (1.4, 4.4), (-3.8, 0.4)):
        dino.box((x - 0.4, 1.8, z - 0.4), (x + 0.4, 2.2, z + 0.6), "g5Belly")
    dino.box((3.0, 2.8, 3.8), (3.6, 3.6, 4.4), "g5Frost")
    dino.box((3.6, 3.4, 3.8), (3.8, 3.8, 4.4), "rockPit")
    dino.box((3.4, 2.6, 2.5), (5.4, 3.4, 2.7), "rockPit")

    def glints(m):
        turn = block.rot
        for x, z, length in ((-3.6, 3.6, 5.2), (-2.2, 2.6, 2.6), (4.2, -3.2, 3.0)):
            m.box((0.45, 0.3, length), block.pos + turn @ V((x, 4.6, z)), "g5Frost", 1, turn @ Matrix.Rotation(0.75, 3, "Y"))
    top = Grid(1.0, 55)
    for a, c, r in (((-3.5, -0.5, 19.5), (-6.2, -0.8, 23.2), 2.0), ((1, 0, 20), (1.8, 0.4, 23), 1.6), ((4.4, -1, 19), (7.4, -1.4, 21.6), 1.3)):
        top.shard(a, c, r, "g5Ice", 0.8, edge="g5Frost")
    side = Grid(1.25, 56)
    for az, h, r in ((68, 11, 2.0), (-74, 13, 2.2), (122, 9, 1.8), (-118, 8, 1.7)):
        side.shard(dirv(az) * 8 + V((0, 0, 2)), dirv(az) * 9.6 + V((0, 0, h)), r, ice, 0.6, edge="g5Frost")
    b.finish("B", [g, block, dino, top, side], radius=10.0, height=21.0, extra=glints, vary=0.25)

    g = Grid(seed=57)  # C: a rock wearing a crown of ice spikes
    o = (0, 0, 4.4)
    g.ball(o, (7.8, 7.8, 6.4), body, 0.07)
    g.pits(o, [(12, 6, 2.6), (-72, 8, 2.3), (95, 0, 2.4), (170, 14, 2.4), (-140, 0, 2.0)], "g5Frost", "g5Deep")
    g.paint(lambda p: p.z > 7.8 + wobble(p, 0.3, 4) * 2, "g5Frost", surface=True)
    crown = Grid(1.0, 58)
    for n in range(8):
        az = 360 * n / 8 + 22
        tall = n % 2 == 0
        a = dirv(az) * 4.6 + V((0, 0, 7))
        c = dirv(az) * (10.8 if tall else 9.8) + V((0, 0, 19.5 if tall else 13.5))
        crown.shard(a, c, 2.5 if tall else 1.9, ice, 0.7, edge="g5Frost")
    heart = Grid(1.0, 59)
    heart.shard((0, 0, 8), (0.6, 0, 20.5), 2.3, "g5Glow", 0.4)
    heart.shard((1, 0.6, 8), (3.4, 2.2, 15), 1.3, "g5Glow", 0.4)
    b.finish("C", [g, crown, heart], radius=10.0, height=16.0)

    def bit(m):
        gr = Grid(0.6, 4)
        gr.shard((-2.4, 2.0, 0), (-3.4, 2.6, 1.9), 0.9, "g5Ice", 0.7)
        gr.shard((-1.6, 2.4, 0), (-0.8, 3.4, 1.5), 0.7, "g5Ice", 0.7)
        gr.v.emit(m, 0.6, (0, 0, 0.3), floor=0)
    b.rubble(("g5A", "g5B"), "g5Glow", bit)


# ------------------------------------------------------------------ 6 Meteor Crater
def iron(g, seed):
    """Rust in patches and bright worn edges on the blue iron."""
    for c, mat in list(g.v.cells.items()):
        if mat not in ("i6A", "i6B"):
            continue
        p = g.at(c)
        if wobble(p, 0.2, seed + 21) > 0.31:
            g.v.cells[c] = "i6Rust"
        elif sum(g.exposed(c, n) for n, _, _ in SIDES) >= 2 and wobble(p, 0.3, seed + 5) > -0.05:
            g.v.cells[c] = "i6Rim"


def stage6(b):
    body = mix("i6A", "i6B", seed=6)

    g = Grid(seed=61)  # A: the classic thumb-printed iron, half sunk
    g.ball((0, 0, 1.2), (10.4, 9.6, 10), body, 0.1)
    g.ball((-3.6, 0.5, 6), (5.6, 5.6, 6), body, 0.08)
    g.ball((5, -1.6, 4), (5.6, 5, 5.4), body, 0.08)
    o = (0, 0, 2)
    g.pits(o, [(0, 22, 2.3), (-72, 8, 2.1), (92, 30, 2.1), (140, 15, 2.3), (-160, 45, 2.2), (68, 62, 1.7)], "i6Rust", "i6Pit")
    g.pits(o, [(48, 8, 1.8), (-40, 40, 2.0), (-110, 35, 2.0), (175, 10, 2.0), (-52, 70, 1.5), (125, 55, 1.8)], "i6Rim", "i6Pit")
    for az, el in ((0, 22), (-72, 8), (92, 30), (140, 15), (-40, 40), (48, 8)):
        p = g.surf(o, dirv(az, el))
        g.paint(lambda q, p=p: (q - p).length < 1.7, "i6Glow", surface=True)
    iron(g, 61)
    b.finish("A", [g], radius=10.6, height=13.0)

    g = Grid(1.0, 62)  # B: a long iron slab standing on end, tilted
    mid = lambda z: -4.4 + z * 0.62
    across = lambda p: p.x - mid(p.z)
    end = lambda p: 20.6 - across(p) * 0.5  # the far end is cut square to the slab
    g.add((-10, -4, 0), (14, 4, 23), lambda p: abs(across(p)) <= 4.3 and abs(p.y) <= 2.5 and p.z <= end(p),
          lambda p: "i6A" if wobble(p, 0.11, 4) > -0.2 else "i6B")
    g.paint(lambda p: abs(across(p)) > 3.6 or p.z > end(p) - 0.9, "i6Rim", surface=True)
    g.paint(lambda p: p.z < 13 and wobble(p, 0.24, 31) > 0.22, "i6Rust", surface=True)
    g.remove(lambda p: (p - V((mid(21.5) - 4.4, 0, 22.0))).length < 3.0)  # a corner knocked off
    for centre, m in ((9.0, "i6Steel"), (11.3, "i6SteelB")):
        g.paint(lambda p, c=centre: abs(p.z - c + across(p) * 0.5) < 0.62 and abs(across(p)) <= 4.3, m, surface=True)
    g.paint(lambda p: 11.6 < p.z < 16.6 and abs(across(p) - abs((p.z * 0.34) % 2 - 1) * 2.6 + 1.3) < 0.75, "i6Glow", surface=True)
    for x, z, size, side in ((-1.2, 5.6, 1.7, 1), (0.6, 8.0, 1.6, -1), (7.0, 16.0, 1.5, -1)):
        g.crater((x, side * 2.5, z), size, "i6Rust", "i6Pit", (x, 0, z))
        core = g.surf((x, 0, z), (0, side, 0))
        g.paint(lambda p, c=core, big=(side > 0 and z < 7): (p - c - V((0.5, 0, -0.4)) * big).length < (1.9 if big else 0.9) + wobble(p, 0.6, 12) * big, "i6Glow", surface=True)
    foot = Grid(seed=63)  # earth shoved up where it went in
    foot.ball((-7.6, 0.4, 0.0), (2.8, 4.4, 3.0), mix("i6Earth", "i6B", seed=3), 0.2)
    foot.ball((1.6, -2.4, 0.0), (2.6, 2.8, 2.2), body, 0.15)
    iron(foot, 63)
    b.finish("B", [g, foot], radius=9.0, ring=9.6, count=13, height=21.5)

    halves = []  # C: broken in two: a big half facing up front, a smaller one thrown back and lying over
    for side, seed, size, pos, tilt, yaw in ((-1, 64, 7.9, (-3.4, 1.6, 7.6), -20, 46), (1, 65, 5.6, (6.0, -3.6, 4.6), 52, -24)):
        rot = Matrix.Rotation(math.radians(tilt), 3, "Y") @ Matrix.Rotation(math.radians(yaw), 3, "Z")
        h = Grid(1.25, seed, rot=rot, pos=pos)
        h.add((-10, -10, -10), (10, 10, 10), lambda p: p.x * side >= -0.4 and p.length <= size * (1 + 0.11 * wobble(p, 0.22, seed)), body)
        h.pits((side * 2.0, 0, 0), [(side * 90, 25, 2.2), (side * 45, -5, 1.8), (side * 135, 0, 1.9), (side * 80, 65, 1.7)], "i6Rust", "i6Pit")
        iron(h, seed)
        face = lambda p, r=size: abs(p.x) < 0.8 and math.hypot(p.y, p.z) < r - 1.5
        h.paint(lambda p: abs(p.x) < 0.8, lambda p: "i6Rim" if (w := wobble(p, 0.3, 17)) > 0.2 else "i6Rust" if w < -0.22 else "i6B")
        if side < 0:  # slanting plates of bright and dark metal, and a round core low to one side
            h.paint(face, lambda p: ("i6SteelB", "i6A", "i6Steel", "i6B")[int((p.y + p.z * 1.0) // 1.8) % 4] if wobble(p, 0.25, 3) > -0.28
                    else ("i6SteelB", "i6A")[int((p.y - p.z) // 1.8) % 2])
            h.paint(lambda p: abs(p.x) < 0.8 and math.hypot(p.y - 1.6, p.z + 2.0) < 3.6 + wobble(p, 0.45, 8) * 2.6, "i6Pit")
            h.paint(lambda p: abs(p.x) < 0.8 and math.hypot(p.y - 1.6, p.z + 2.0) < 2.6 + wobble(p, 0.45, 8) * 2.6, "i6Glow")
        else:  # flat layers, and a jagged crack running through
            h.paint(face, lambda p: ("i6Steel", "i6B", "i6SteelB")[int(p.z // 1.4) % 3])
            h.paint(lambda p: abs(p.x) < 0.8 and abs(p.z - p.y * 0.5 - abs((p.y * 0.45) % 2 - 1) * 2.4 + 1.2) < 0.8, "i6Glow")
        halves.append(h)
    scraps = Grid(seed=66)
    scraps.ball((6.6, 4.4, 0.4), (2.4, 2.2, 2.0), mix("i6SteelB", "i6B", scale=0.4), 0.3)
    b.finish("C", halves + [scraps], radius=11.0, height=15.0, ring=11.6)

    g = Grid(1.0, 67)  # D: a ball sitting in the crater wall it threw up
    azim = lambda p: math.atan2(p.x, p.y)
    spike = lambda a: max(0.0, math.sin(a * 9 + 1.3)) ** 2
    wall = lambda p: max(1.4, 4.0 + spike(azim(p)) * 3.6 + wobble(p, 0.3, 6) * 1.2 - 3.4 * max(0.0, math.cos(azim(p))) ** 4)
    rho = lambda p: math.hypot(p.x, p.y)
    g.add((-12, -12, 0), (12, 12, 10), lambda p: p.z < wall(p) and 7.6 + p.z * 0.16 < rho(p) < 11.0 - p.z * 0.1,
          mix("i6Earth", "i6Earth", "i6B", scale=0.21, seed=8))
    g.cover("i6Rust", lambda p: p.z > 3.6)
    g.add((-9, -9, 0), (9, 9, 1.0), lambda p: rho(p) <= 7.8 and p.z < 1.0, "i6Pit")
    g.paint(lambda p: abs(wobble((p.x, p.y, 0), 0.24, 3)) < 0.06 and rho(p) < 7.6 and p.z < 1.0, "i6Glow")
    ball = Grid(seed=68)
    o = V((-0.3, -0.5, 8.6))
    ball.ball(o, (6.0, 6.0, 6.0), body, 0.07)
    ball.pits(o, [(12, 4, 2.2, "i6Glow"), (-60, 30, 1.9), (30, 58, 1.7), (150, 45, 2.0), (-35, -30, 1.6)], "i6Rim", "i6Pit")
    ball.pits(o, [(80, 0, 1.8), (-140, 25, 2.0)], "i6Rust", "i6Pit")
    iron(ball, 68)
    ball.cone((0, 0, 0), (-0.3, -0.5, 4), 2.8, 2.4, "i6Pit")
    b.finish("D", [g, ball], radius=11.0, height=14.6, ring=11.8, count=12)

    def bit(m):
        m.box((2.4, 1.4, 0.7), (-1.6, 3.0, 0.4), "i6Steel", 1, Matrix.Rotation(0.7, 3, "Z"))
        m.box((1.2, 2.0, 0.6), (-4.0, -1.6, 0.32), "i6Rust", 1, Matrix.Rotation(-0.5, 3, "Z"))
    b.rubble(("i6A", "i6B"), "i6Glow", bit)


# ------------------------------------------------------------------ 7 Crystal Hollow
def crystals(g, specs, point=0.4):
    """specs: (from, to, radius, material)."""
    for a, c, r, m in specs:
        g.shard(a, c, r, m, point, edge="c7Tip" if m != "c7Glow" else None)


def stage7(b):
    body = mix("c7A", "c7B", seed=7)

    g = Grid(seed=71)  # A: a round geode cracked wide open
    o = V((0, 0, 7.2))
    g.ball(o, (9.4, 8.6, 8.4), body, 0.07)
    g.pits(o, [(-62, 5, 2.4), (68, 12, 2.3), (135, -5, 2.3), (-130, 30, 2.4), (185, 20, 2.0)], "c7Band", "c7B")
    half = lambda p: (p.z - 1.5) * 0.46
    off = lambda p: abs(p.x + (p.z - 8) * 0.12 - wobble(p, 0.3, 5) * 1.7)
    g.remove(lambda p: off(p) < half(p) and p.y > -2.6)
    g.paint(lambda p: off(p) < half(p) + 1.4 and p.y > -4, "c7Band", surface=True)
    g.paint(lambda p: off(p) < half(p) + 0.2 and p.y > -4.2 and p.y < 2.5, "c7Violet", surface=True)
    cr = Grid(1.0, 72)
    crystals(cr, [((0, -3, 3), (-4.6, 1.8, 21.6), 2.4, "c7Pink"), ((1.6, -2, 2), (4.2, 3.4, 11.4), 1.8, "c7Violet"), ((-1.8, -1, 2), (-4.6, 4.6, 8.6), 1.6, "c7Teal"),
                  ((0, 0, 1), (0.6, 7.2, 8.0), 1.5, "c7Glow"), ((2.6, -2, 4), (12.0, -0.6, 15.6), 2.0, "c7Teal"), ((-2.4, -2, 6), (-6.4, -1, 18.6), 1.8, "c7Violet"),
                  ((0, -2, 6), (0.6, -3.4, 17.4), 1.7, "c7Glow")])
    cr.remove(lambda p: p.z < 6 and math.hypot(p.x, p.y) > 8.6)
    b.finish("A", [g, cr], radius=10.2)

    g = Grid(seed=73)  # B: an open bowl of crystals, its lid stood up behind it
    o = V((0, 2.0, 7.4))
    g.ball(o, (8.6, 7.8, 7.6), body, 0.07)
    
    g.remove(lambda p: p.z > 8.6)
    g.pits(o, [(10, -18, 2.3), (-65, -20, 2.2), (75, -15, 2.1), (135, -25, 1.8), (-135, -20, 2.0)], "c7Band", "c7Violet")
    inner = lambda p, s=0.0: ((p.x - o.x) / (6.6 + s)) ** 2 + ((p.y - o.y) / (5.9 + s)) ** 2 + ((p.z - 9.0) / (5.4 + s)) ** 2 <= 1
    g.remove(lambda p: inner(p))
    g.paint(lambda p: inner(p, 1.3), mix("c7Violet", "c7Pink", scale=0.3), surface=True)
    g.paint(lambda p: p.z > 7.4 and not inner(p, 0.7), "c7Band", surface=True)
    cr = Grid(1.0, 74)
    crystals(cr, [((0, 2, 3), (-0.4, 2.6, 14.8), 2.1, "c7Pink"), ((2, 2, 3), (10.6, 4.0, 16.0), 1.8, "c7Teal"), ((-2, 3, 3), (-5.0, 4.8, 12.4), 1.6, "c7Violet"),
                  ((1, 4, 3), (2.4, 7.4, 10.8), 1.3, "c7Glow"), ((-1, 0, 3), (-3.0, -1.2, 12.8), 1.5, "c7Glow"), ((2, 0, 3), (4.0, -0.4, 10.4), 1.3, "c7Pink")])
    tilt = Matrix.Rotation(math.radians(-38), 3, "Y") @ Matrix.Rotation(math.radians(-8), 3, "X")
    lid = Grid(1.25, 75, rot=tilt, pos=(-4.6, -4.6, 11.6))
    lid.add((-9, -5, -9), (9, 2, 9), lambda p: (p.x / 8.2) ** 2 + (p.z / 8.6) ** 2 + (p.y / 4.8) ** 2 <= 1 and p.y <= 0.3, body)
    lid.paint(lambda p: p.y > -1.6, "c7Band", surface=True)
    lid.remove(lambda p: (p.x / 6.2) ** 2 + (p.z / 6.6) ** 2 + (p.y / 3.6) ** 2 <= 1)
    lid.paint(lambda p: (p.x / 7.2) ** 2 + (p.z / 7.6) ** 2 + (p.y / 4.4) ** 2 <= 1, mix("c7Violet", "c7Teal", "c7Pink", scale=0.26, seed=3), surface=True)
    teeth = Grid(1.0, 76, rot=tilt, pos=lid.pos)
    for x, z in ((0, 0), (-3.4, 2.4), (3.0, -1.6), (2.2, 3.6), (-2.6, -2.6)):
        teeth.shard((x, -3.6, z), (x * 0.9, 0.8, z * 0.9 + 0.5), 1.2, ("c7Pink", "c7Teal", "c7Violet")[int(abs(x + z)) % 3], 0.5, edge="c7Tip")
    b.finish("B", [g, cr, lid, teeth], radius=10.4, height=19.0)

    g = Grid(seed=77)  # C: an upright geode split open like a doorway
    o = V((0, 0, 8.6))
    g.ball(o, (10.2, 6.0, 12.4), body, 0.07)
    door = lambda p, s=0.0: ((p.x - wobble((0, 0, p.z), 0.35, 4) * 1.1) / (4.6 + s)) ** 2 + (max(0.0, p.z - 8) / (9.0 + s)) ** 2 <= 1
    g.remove(lambda p: door(p))
    g.pits((-7, 0, 8), [(-20, -5, 2.0), (-55, 30, 1.8), (-160, 10, 2.1), (-130, -20, 1.7)], "c7Band", "c7Violet")
    g.pits((7, 0, 8), [(24, 18, 2.1), (60, -8, 1.8), (155, 15, 2.1)], "c7Band", "c7Violet")
    g.paint(lambda p: door(p, 2.4), "c7Band", surface=True)
    g.paint(lambda p: door(p, 1.1), mix("c7Violet", "c7Pink", scale=0.3), surface=True)
    cr = Grid(1.0, 78)
    crystals(cr, [((-5, 0, 1), (-1.6, 1, 8.2), 1.7, "c7Pink"), ((5.2, 0, 3), (1.6, 0.6, 9.6), 1.4, "c7Teal"), ((-5, -0.5, 13), (-0.8, 0.4, 10.6), 1.3, "c7Violet"),
                  ((4.6, 0, 14), (1.2, 0.2, 12), 1.2, "c7Glow"), ((0.4, 0, 18.4), (-0.4, 0.8, 12.6), 1.4, "c7Pink"), ((2.6, 0, 0), (2.0, 1.6, 6.2), 1.6, "c7Glow"),
                  ((-1.2, -0.6, 0), (-1.4, -0.6, 4.6), 1.5, "c7Violet"), ((-2, 0, 18.4), (-6.4, 0.4, 21.6), 1.5, "c7Teal"), ((3, -0.5, 18.6), (6.8, -1, 21.6), 1.3, "c7Pink")])
    b.finish("C", [g, cr], radius=10.6)

    g = Grid(seed=79)  # D: a burst of crystals out of a small dark core
    o = V((0, 0, 4.6))
    g.ball(o, (6.2, 6.2, 5.4), body, 0.12)
    g.pits(o, [(8, 0, 2.2), (-95, -8, 1.9, "c7Violet"), (100, 5, 1.9, "c7Violet"), (175, -5, 2.1)], "c7Band", "c7Glow")
    cr = Grid(1.0, 80)
    crystals(cr, [((0, 0, 6), (-0.6, 0.6, 22.0), 2.4, "c7Violet"), ((1, 0, 6), (12.2, 1.0, 15.4), 2.0, "c7Pink"), ((-1, 0, 6), (-12.4, -0.6, 12.6), 1.9, "c7Teal"),
                  ((0, 1, 7), (4.6, 8.4, 15.0), 1.6, "c7Teal"), ((0, -1, 7), (5.6, -8.0, 17.2), 1.6, "c7Violet"), ((0, 0, 8), (-8.6, 4.4, 21.0), 1.6, "c7Pink"),
                  ((0, 0, 8), (8.8, -1.8, 21.6), 1.5, "c7Glow"), ((-1, -1, 6), (-7.2, -8.0, 9.4), 1.4, "c7Pink"), ((-1, 1, 5), (-8.0, 7.4, 8.4), 1.4, "c7Violet"),
                  ((1, 1, 5), (10.4, 4.6, 6.8), 1.4, "c7Teal")], 0.42)
    b.finish("D", [g, cr], radius=9.4, height=16.0)

    def bit(m):
        gr = Grid(0.6, 4)
        for a, c, r, mat in (((-2.6, 1.8, 0), (-4.0, 2.4, 1.4), 0.8, "c7Pink"), ((-2.0, 2.2, 0), (-1.4, 3.4, 1.3), 0.7, "c7Teal"), ((1.8, -1.0, 0), (1.0, -2.4, 1.4), 0.7, "c7Violet")):
            gr.shard(a, c, r, mat, 0.5)
        gr.v.emit(m, 0.6, (0, 0, 0.3), floor=0)
    b.rubble(("c7A", "c7B"), "c7Glow", bit)


# ------------------------------------------------------------------ 8 Obsidian Abyss
def stage8(b):
    glass = ("o8A", "o8B", "o8C")
    face = lambda f, e, p: "o8Edge" if e < 0.55 else glass[(f * 5 + 1) % 3]

    g = Grid(seed=81)  # A: one huge cleaved block, like an arrowhead driven in at a slant
    slant = Matrix.Rotation(math.radians(21), 3, "Y")
    facets(g, (-0.8, 0, 8), [(slant @ V(n), d) for n, d in (((0.25, 1, 0.22), 5.4), ((-0.55, 0.9, -0.1), 6.0), ((0.2, -1, 0.3), 5.6), ((-0.6, -0.8, 0.1), 6.2), ((1, 0.1, 0.42), 7.4),
                          ((1, -0.2, -0.55), 7.2), ((-1, 0.1, 0.05), 7.0), ((-0.72, 0, 0.7), 8.0), ((0.12, 0.15, 1), 12.6), ((0.75, 0, 0.66), 8.2), ((0, 0, -1), 10))], face, 18)
    slot = lambda p: abs(p.z - 9.2 - p.x * 0.85 - wobble(p, 0.3, 3) * 1.2)
    g.remove(lambda p: slot(p) < 1.0 and p.y > 0.5)
    g.paint(lambda p: slot(p) < 1.6 and p.y > -0.5, "o8Glow", surface=True)
    g.pits((0, 0, 8), [(-42, -30, 2.0), (150, 10, 2.2)], "o8Edge", "o8Glow")
    foot = Grid(1.0, 82)
    for az, tip, h, r in ((50, 10.6, 5.5, 1.9), (-62, 10.2, 8, 2.2), (-112, 10, 5, 1.7), (118, 9.6, 6.5, 1.8)):
        foot.shard(dirv(az) * 5.4, dirv(az) * tip + V((0, 0, h)), r, "o8B", 0.7, edge="o8Edge")
    b.finish("A", [g, foot], radius=10.0)

    g = Grid(seed=83)  # B: a fan of glass blades
    g.ball((0, 0, 0.8), (9.4, 6.8, 5.4), mix("o8Rock", "o8B", seed=4), 0.12)
    g.pits((0, 0, 1), [(5, 24, 1.9, "o8Glow"), (-70, 25, 1.9, "o8B"), (75, 30, 2.0, "o8B"), (180, 25, 2.2)], "o8Edge", "o8Glow")
    fan = Grid(0.95, 84)
    pivot = V((0, 0, 1.0))
    for n, (ang, length, y) in enumerate(((0, 21.0, -0.2), (-22, 18.6, 1.3), (22, 19.4, 1.3), (-43, 16.0, -0.4), (43, 16.6, -0.4), (-63, 13.6, 1.0), (63, 12.8, 1.0))):
        a = math.radians(ang)
        along, across = V((math.sin(a), 0, math.cos(a))), V((math.cos(a), 0, -math.sin(a)))

        def width(t):
            return 0.5 + 2.5 * min(1.0, t / 0.62) if t < 0.66 else max(0.35, 3.0 * (1 - t) / 0.34)
        inside = lambda p, along=along, across=across, length=length, y=y: (0 < (p - pivot).dot(along) < length and abs(p.y - y) <= 0.8
                                                                             and abs((p - pivot).dot(across)) <= width((p - pivot).dot(along) / length))
        colour = lambda p, across=across, along=along, length=length, n=n: ("o8Edge" if (p - pivot).dot(across) > width((p - pivot).dot(along) / length) - 0.95
                                                                            else "o8Glow" if n < 3 and abs((p - pivot).dot(across)) < 0.5 and 0.3 < (p - pivot).dot(along) / length < 0.72
                                                                            else glass[n % 3])
        fan.add((-16, y - 2, 0), (16, y + 2, 23), inside, colour)
    b.finish("B", [g, fan], radius=9.8, height=20.0)

    g = Grid(seed=85)  # C: a twisted spire
    def local(p):
        a = -p.z * 0.21
        x, y = p.x - (p.z * 0.14 - 1.4), p.y
        return x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)

    def half(z):
        return max(0.7, 8.0 * (1 - z / 25) + 0.4)

    def thin(z):
        return max(0.7, 3.6 * (1 - z / 27) + 0.3)
    g = Grid(1.0, 85)
    g.add((-12, -12, 0), (12, 12, 22.4), lambda p: abs(local(p)[0]) <= half(p.z) and abs(local(p)[1]) <= thin(p.z) and p.z < 22.2,
          lambda p: glass[0 if abs(local(p)[0]) > abs(local(p)[1]) else 1 if local(p)[1] > 0 else 2])
    corner = lambda p, sx, sy: math.hypot(local(p)[0] - sx * half(p.z), local(p)[1] - sy * thin(p.z))
    for sx, sy in ((1, 1), (-1, -1)):
        g.paint(lambda p, sx=sx, sy=sy: corner(p, sx, sy) < 1.4, "o8Edge", surface=True)
    for sx, sy in ((-1, 1), (1, -1)):
        g.paint(lambda p, sx=sx, sy=sy: corner(p, sx, sy) < (0.95 if sx < 0 else 0.8) and p.z > 1.5 and (sx < 0 or p.z < 12), "o8Glow", surface=True)
    g.pits((-0.8, 0, 3.4), [(20, -5, 1.7), (-100, 0, 1.8, "o8B"), (110, 5, 1.8, "o8B")], "o8Edge", "o8Glow")
    rubble = Grid(1.0, 86)
    for az, h, r in ((35, 3.0, 1.5), (-70, 8.5, 2.0), (140, 2.5, 1.4)):
        rubble.shard(dirv(az) * 4.6, dirv(az) * 10 + V((0, 0, h)), r, mix("o8B", "o8Rock", scale=0.4), 0.6, edge="o8Edge")
    b.finish("C", [g, rubble], radius=9.6)

    g = Grid(seed=87)  # D: a diamond hanging in the air, held by four claws
    g.ball((0, 0, 0.4), (9.6, 9.6, 4.6), mix("o8Rock", "o8B", seed=6), 0.14)
    g.remove(lambda p: (p.x ** 2 + p.y ** 2) / 26 + (p.z - 5.4) ** 2 / 9 <= 1)
    g.paint(lambda p: math.hypot(p.x, p.y) < 4.6 and p.z > 1.4, "o8Glow", surface=True)
    g.pits((0, 0, 0.5), [(18, 14, 2.0), (-90, 20, 1.8), (110, 18, 1.9)], "o8Edge", "o8B")
    claws = Grid(1.0, 88)
    for az in (58, -58, 122, -122):
        pts = [dirv(az) * r + V((0, 0, z)) for r, z in ((7.0, 1.0), (9.8, 6.4), (10.0, 11.4), (8.2, 15.0))]
        claws.tube(pts, 2.0, 1.25, mix("o8B", "o8Rock", scale=0.35))
        claws.shard(pts[-1], dirv(az) * 4.2 + V((0, 0, 16.2)), 1.3, "o8Edge", 0.8)
        claws.shard(pts[1], dirv(az) * 11.6 + V((0, 0, 9.6)), 1.1, "o8A", 0.8, edge="o8Edge")
    gem = Grid(1.0, 89, rot=Matrix.Rotation(math.radians(16), 3, "Z"), pos=(0, 0, 14.2))
    gem.add((-8, -8, -9), (8, 8, 9), lambda p: (abs(p.x) + abs(p.y)) / 6.8 + abs(p.z) / 8.0 <= 1,
            lambda p: "o8Glow" if abs(p.z) < 0.6 else "o8Edge" if min(abs(p.x), abs(p.y)) < 0.55
            else ("o8A", "o8C")[((p.x > 0) + (p.y > 0) + (p.z > 0)) % 2])
    b.finish("D", [g, claws, gem], radius=10.4, height=21.0)

    def bit(m):
        gr = Grid(0.6, 4)
        for a, c, r in (((-2.6, 1.8, 0), (-4.2, 2.6, 1.9), 0.85), ((-1.8, 2.4, 0), (-1.0, 3.8, 1.6), 0.7), ((2.0, -1.2, 0), (2.8, -3.0, 1.8), 0.75)):
            gr.shard(a, c, r, "o8A", 0.8, edge="o8Edge")
        gr.v.emit(m, 0.6, (0, 0, 0.3), floor=0)
    b.rubble(("o8Rock", "o8B"), "o8Glow", bit)


# ------------------------------------------------------------------ 9 Bone Desert
def stage9(b):
    sand = lambda p: "s9C" if (z := p.z + wobble(p, 0.12, 3) * 2.4) % 6.4 < 1.5 else "s9B" if z % 6.4 < 3.4 else "s9A"

    g = Grid(seed=91)  # A: a sandstone ball cut flat where a whole dino fossil shows
    o = V((0, -1, 8.0))
    g.ball(o, (10.4, 8.6, 9.6), sand, 0.06)
    g.remove(lambda p: p.y > 3.2)
    g.pits(o, [(-80, 20, 2.3), (82, 28, 2.4), (140, 0, 2.4), (-140, 30, 2.2), (185, 35, 2.0)], "s9Rim", "s9Pit")
    face = lambda p: (p.x / 9.4) ** 2 + ((p.z - 8.2) / 8.4) ** 2
    g.paint(lambda p: p.y > 2.0 and face(p) < 1, "s9Pit", surface=True)
    g.paint(lambda p: p.y > 2.0 and 1 <= face(p) < 1.5, "s9Rim", surface=True)
    bones = Grid(0.7, 92)
    y = 4.0
    t = lambda pts, r0, r1, m="bone": bones.tube([V((x, y, z)) for x, z in pts], r0, r1, m)
    spine = [(3.4, 2.6), (6.4, 3.4), (7.2, 6.0), (5.6, 8.6), (3.0, 9.8), (0.4, 9.6), (-1.8, 10.2), (-2.8, 12.2)]
    t(spine[:4], 0.4, 0.75)  # curled tail
    t(spine[3:], 0.8, 0.8)  # back and neck
    for x, z, drop in ((2.8, 9.4, 4.4), (1.0, 9.2, 4.6), (-0.8, 9.4, 4.0)):  # ribs, with dark stone between
        t([(x, z), (x - 0.7, z - drop * 0.5), (x - 0.2, z - drop)], 0.42, 0.36)
    for x, z in ((5.0, 10.6), (3.0, 11.4), (1.0, 11.2), (-0.9, 11.4)):
        t([(x, z), (x + 0.3, z + 1.3)], 0.36, 0.36, "boneD")
    t([(5.0, 8.2), (3.4, 5.2), (5.0, 3.6), (2.6, 2.4)], 0.75, 0.45, "boneD")  # hind leg
    t([(-2.4, 8.8), (-4.4, 7.2), (-3.4, 5.2), (-4.8, 4.6)], 0.55, 0.4)  # arm
    bones.box((-6.2, 3.7, 11.8), (-2.2, 4.4, 15.6), "bone")  # skull
    bones.box((-8.8, 3.7, 11.8), (-6.2, 4.4, 14.0), "bone")
    bones.remove(lambda p: (p.x + 4.4) ** 2 + (p.z - 14.0) ** 2 < 1.15 ** 2)
    g.paint(lambda p: p.y > 2.0 and (p.x + 4.4) ** 2 + (p.z - 14.0) ** 2 < 1.6 ** 2, "s9Glow", surface=True)
    t([(-3.0, 11.4), (-5.0, 9.4), (-8.4, 9.4)], 0.6, 0.4, "boneD")  # open jaw
    for x in (-8.4, -7.0, -5.6):
        bones.box((x - 0.3, 3.7, 10.8), (x + 0.3, 4.4, 11.8), "bone")
        bones.box((x + 0.4, 3.7, 9.8), (x + 0.9, 4.4, 10.6), "bone")
    g.paint(lambda p: abs(wobble(p, 0.19, 8)) < 0.028 and p.y < 1, "s9Glow", surface=True)
    plates = Grid(0.9, 90)
    for n, (ang, tall) in enumerate(((-58, 3.2), (-32, 4.4), (-4, 5.4), (24, 4.8), (50, 3.8), (76, 2.8))):
        a = math.radians(ang)
        out = V((math.sin(a), 0, math.cos(a)))
        root = V((out.x * 9.6, -0.6, 8.0 + out.z * 8.8))
        plates.shard(root, root + out * tall, 2.2, "bone" if n % 2 else "boneD", 0.75)
    b.finish("A", [g, bones, plates], radius=10.6)

    g = Grid(seed=93)  # B: a meteor in the shape of a giant horned skull, snout to the side
    skin = mix("s9Rim", "s9A", seed=5)
    g.ball((-2.8, -0.4, 10.0), (7.2, 6.8, 7.2), skin, 0.05)
    g.add((-2, -5, 5.6), (11, 5, 12.6), lambda p: -2 <= p.x <= 10.6 and abs(p.y) <= 4.8 - max(0, p.x - 4) * 0.22 and 5.6 <= p.z <= 12.6 - max(0, p.x - 1) * 0.36, skin)
    g.add((-6, -5, 0), (10, 5, 3.8), lambda p: -5.6 <= p.x <= 9.4 - (p.z < 1.2) * 1.6 and abs(p.y) <= 4.4 - max(0, p.x - 4) * 0.2 and p.z <= 3.8, sand)
    g.add((-8, -4, 2), (-1, 4, 6.4), lambda p: -7.2 <= p.x <= -1.6 and abs(p.y) <= 4.0 and 3.0 <= p.z <= 6.4, "s9B")
    socket = V((-1.6, 6.4, 11.4))
    g.paint(lambda p: (p - socket).length < 5.0, "s9C", surface=True)
    g.remove(lambda p: (p - socket).length < 3.5)
    g.paint(lambda p: (p - socket).length < 4.5 and p.y < 5.6, "s9Pit", surface=True)
    g.paint(lambda p: math.hypot(p.x - socket.x, p.z - socket.z) < 1.9 and (p - socket).length < 4.6 and p.y > 1, "s9Glow", surface=True)
    g.remove(lambda p: (p - V((-1.6, -6.4, 11.4))).length < 2.8)
    g.paint(lambda p: (p - V((-1.6, -6.4, 11.4))).length < 4.0, "s9Pit", surface=True)
    g.paint(lambda p: (p - V((7.4, 2.6, 10.2))).length < 1.7, "s9Pit", surface=True)
    g.pits((-2.8, -0.4, 10), [(-90, 0, 2.2), (-40, 40, 1.7), (-150, 25, 2.0)], "s9Rim", "s9Pit")
    g.paint(lambda p: abs(wobble(p, 0.2, 13)) < 0.022 and p.x < 1 and p.z > 8 and (p - socket).length > 5.2, "s9Glow", surface=True)
    horns = Grid(1.0, 94)
    for s in (-1, 1):
        horns.tube([(-2.4, s * 4.4, 15.2), (0.6, s * 6.0, 18.0), (4.4, s * 6.4, 19.4)], 2.1, 0.9, lambda p: "bone" if p.x > -0.5 else "boneD")
    horns.tube([(-7.4, 0, 14), (-10.4, 0, 16.4), (-11.4, 0, 19)], 1.6, 0.5, "boneD")
    horns.cone((6.6, 0, 10), (8.2, 0, 14.4), 1.5, 0.4, "bone")
    teeth = Grid(0.8, 95)
    for x in (0.8, 3.2, 5.6, 8.0):
        for s in (-1, 1):
            yy = s * (4.6 - max(0, x - 4) * 0.22)
            teeth.cone((x, yy, 6.0), (x, yy, 3.6), 0.9, 0.25, "bone")
            teeth.cone((x + 1.2, yy * 0.96, 3.6), (x + 1.2, yy * 0.96, 5.4), 0.75, 0.25, "boneD")
    b.finish("B", [g, horns, teeth], radius=10.6)

    g = Grid(1.1, 96)  # C: a coiled ammonite standing on its edge
    cz, pitch = 9.8, 3.4

    def coil(p):
        rho = math.hypot(p.x, p.z - cz)
        th = math.atan2(p.x, p.z - cz)
        frac = (th / TAU - 0.12) % 1
        deep = 7.4 + pitch * frac - rho  # how far in from the shell's edge, which steps out once a turn
        return rho, th, deep

    groove = lambda rho, deep: deep > 2.0 and rho > 2.0 and deep % pitch < 1.25
    rib = lambda rho, th, deep: (th / TAU * 15) % 1 < 0.3 and rho > 3.0 and 0.2 < deep % pitch - 1.25 < 1.6

    def shell(p):
        rho, th, deep = coil(p)
        if deep < (-1.6 if (th / TAU * 15) % 1 < 0.3 else 0):
            return False
        thick = 1.8 + 2.6 * min(1, rho / 10) - (1.8 if groove(rho, deep) else 0) + (0.9 if rib(rho, th, deep) else 0)
        return abs(p.y) <= thick

    def colour(p):
        rho, th, deep = coil(p)
        return "s9Pit" if groove(rho, deep) else "s9Rim" if rib(rho, th, deep) else "s9A"
    g.add((-12, -6, 0), (12, 6, 21), shell, colour)
    g.paint(lambda p: math.hypot(p.x, p.z - cz) < 2.1, "s9Glow", surface=True)
    cradle = Grid(1.25, 97)
    cradle.ball((5.4, 0, 0.6), (5.0, 6.8, 4.8), mix("s9B", "s9C", seed=2), 0.15)
    cradle.ball((-5.8, 0.6, 0.4), (4.4, 6.0, 3.8), mix("s9B", "s9C", seed=3), 0.15)
    cradle.pits((5.4, 0, 0.6), [(30, 40, 1.8), (110, 35, 1.6)], "s9Rim", "s9Pit")
    cradle.pits((-5.8, 0.6, 0.4), [(-40, 45, 1.7), (-160, 40, 1.6)], "s9Rim", "s9Pit")
    b.finish("C", [g, cradle], radius=10.6, vary=0.12)

    g = Grid(seed=98)  # D: a tall banded butte clasped by huge ribs
    profile = ((0, 7.6), (3, 6.4), (6, 4.6), (9, 4.4), (11.4, 5.8), (13.6, 4.8), (15.4, 7.8), (19.4, 7.2))

    def radius_at(z):
        for (za, ra), (zb, rb) in zip(profile, profile[1:]):
            if z < zb:
                return ra
        return profile[-1][1]
    strata = lambda p: ("s9C", "s9A", "s9B", "s9C", "s9Rim", "s9B", "s9A", "s9C")[max(i for i, (z, _) in enumerate(profile) if z <= p.z)]
    g.add((-10, -10, 0), (10, 10, 19), lambda p: p.z < 18.8 and math.hypot(p.x, p.y) <= radius_at(p.z) + wobble(p, 0.24, 5) * 1.4, strata)
    g.pits((0, 0, 2), [(8, 0, 2.4), (-105, -5, 2.0), (120, 0, 2.2)], "s9Rim", "s9Pit")
    g.pits((0, 0, 16), [(-20, 5, 2.2, "s9Glow"), (100, 10, 1.9, "s9Glow"), (-140, 5, 2.0)], "s9Rim", "s9Pit")
    g.paint(lambda p: 9.8 < p.z < 11.2 and wobble(p, 0.3, 1) > -0.2, "s9Glow", surface=True)
    ribs = Grid(0.95, 99)
    for az in (74, -74, 112, -112):
        pts = []
        for n in range(11):
            a = math.pi * n / 10
            r = 5.6 + 5.0 * math.sin(a) ** 0.8 if 0 < n < 10 else (6.6 if n == 0 else 7.8)
            pts.append(dirv(az) * r + V((0, 0, 19.4 - 18.4 * n / 10)))
        ribs.tube(pts, 1.15, 0.75, lambda p: "boneD" if p.z < 4 else "bone")
    for n, y_ in enumerate((-6.0, -3.0, 0.0, 3.0)):
        ribs.box((-1.2, y_ - 0.8, 18.6), (1.2, y_ + 0.8, 20.6), "bone")
        ribs.box((-0.5, y_ - 0.6, 20.6), (0.5, y_ + 0.6, 21.8 - (n == 0)), "boneD")
    ribs.box((-2.2, 4.4, 17.8), (2.2, 8.6, 21.0), "bone")  # the skull looks out from the top
    ribs.box((-1.6, 8.6, 17.8), (1.6, 10.2, 19.4), "bone")
    for s in (-1, 1):
        ribs.box((s * 1.4 - 0.5, 8.2, 19.6), (s * 1.4 + 0.5, 9.0, 20.6), "s9Glow")
    b.finish("D", [g, ribs], radius=10.4)

    def bit(m):
        m.box((3.2, 0.6, 0.6), (-1.8, 2.8, 0.45), "bone", 1, Matrix.Rotation(0.4, 3, "Z"))
        for x in (-3.0, -1.9, -0.8):
            m.box((0.5, 1.6, 0.5), (x, 2.4 + x * 0.4 + 1.2, 0.3), "boneD", 1, Matrix.Rotation(0.4, 3, "Z"))
    b.rubble(("s9A", "s9B"), "s9Glow", bit)


# number: (builder, thrown earth, thrown rock, preview floor)
STAGES = {
    1: (stage1, "a1Earth", "rockB", ("F0CB3C", "DDB02F")),
    2: (stage2, "t2Earth", "t2B", ("A98563", "977453")),
    3: (stage3, "f3Earth", "f3B", ("74CF3E", "5CBA30")),
    4: (stage4, "v4Earth", "v4B", ("D3704A", "BC5E3E")),
    5: (stage5, "g5Ice", "g5B", ("E4F6FF", "C4E8FF")),
    6: (stage6, "i6Earth", "i6B", ("DA6F32", "BE5A2C")),
    7: (stage7, "c7B", "c7Violet", ("CDB4F2", "B89BE4")),
    8: (stage8, "o8Rock", "o8B", ("8C78C8", "7864B4")),
    9: (stage9, "s9B", "s9C", ("FBE09C", "EECD80")),
}


# ------------------------------------------------------------------ previews
def preview_kit():
    floors = {f"fl{n}{s}": ("grass", STAGES[n][3][s == "b"]) for n in STAGES for s in "ab"}
    return Kit("MeteorsAPrev", floors, use=["skin", "shirt", "pants"])


def floor_piece(kit, n, x0, x1, y0, y1):
    m = Mesh(kit, f"PrevFloor{n}")
    ground(m, x0, x1, y0, y1, lambda x, y: 99, (f"fl{n}a", f"fl{n}b"))
    return m.build()


def view_row(kit, n, roots, out):
    base = V((n * 600, -900, 0))
    made = [floor_piece(kit, n, base.x - 80, base.x + 80, base.y - 60, base.y + 40)]
    mets = [r for r in roots if not r.name.endswith("Rubble")]
    step = 27
    for i, r in enumerate(mets):
        x = base.x + ((len(mets) - 1) / 2 - i) * step
        made.append(copy(r, (x, base.y, 0)))
    rubble = [r for r in roots if r.name.endswith("Rubble")]
    if rubble:
        made.append(copy(rubble[0], (base.x - len(mets) / 2 * step + 2, base.y + 8, 0)))
    made.append(dummy(kit, (base.x + (len(mets) / 2) * step - 2, base.y + 7, 0), 0.0))
    width = max(3, len(mets)) * step + 12
    dist = width / 2 / math.tan(math.radians(20))
    shot(os.path.join(out, f"row_{n:02d}.png"), base + V((0, dist, dist * 0.17 + 9)), base + V((0, 0, 9)), 40, 1800, 640)


def view_forest(kit, n, roots, out):
    """Sixteen meteors in a lane 104 wide, gaps of 5 to 8, seen by a player."""
    base = V((n * 600, -1800, 0))
    floor_piece(kit, n, base.x - 72, base.x + 72, base.y - 190, base.y + 40)
    mets = [r for r in roots if not r.name.endswith("Rubble")]
    radii = {r.name: r["radius"] for r in mets}
    rnd = random.Random(n * 91)
    order, placed, row, y = [], 0, 0, -16.0
    while placed < 16:
        count = 4 if row % 2 == 0 else 3
        picks = [mets[(placed + i + row) % len(mets)] for i in range(min(count, 16 - placed))]
        gaps = [rnd.uniform(5, 8) for _ in picks[1:]]
        width = sum(2 * radii[p.name] for p in picks) + sum(gaps)
        x = -width / 2 + rnd.uniform(-3, 3)
        for i, p in enumerate(picks):
            rad = radii[p.name]
            order.append((p, x + rad, y + rnd.uniform(-2, 2)))
            x += 2 * rad + (gaps[i] if i < len(gaps) else 0)
        placed += len(picks)
        row += 1
        y -= 24
    for p, x, yy in order:
        copy(p, (base.x + x, base.y + yy, 0), rnd.uniform(-0.6, 0.6))
    for r in roots:
        if r.name.endswith("Rubble"):
            for k in range(6):
                copy(r, (base.x + rnd.uniform(-30, 30), base.y - rnd.uniform(0, 80), 0), rnd.uniform(0, 6))
    dummy(kit, (base.x + 3, base.y + 3, 0), 0.3)
    dummy(kit, (base.x - 4, base.y - 28, 0), 2.0)
    shot(os.path.join(out, f"forest_{n:02d}.png"), base + V((2, 30, 11)), base + V((0, -30, 7)), 72, 1280, 720)


def view_silhouettes(stages, out):
    """Every meteor as a plain dark shape from the front, one stage per line, two blocks of lines."""
    sc = bpy.context.scene
    black = bpy.data.materials.new("sil")
    black.use_nodes = True
    nt = black.node_tree
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs[0].default_value = (0.012, 0.008, 0.02, 1)
    nt.links.new(em.outputs[0], next(x for x in nt.nodes if x.type == "OUTPUT_MATERIAL").inputs[0])
    origin = V((0, 3000, 0))
    keys = sorted(stages)
    per = max(1, (len(keys) + 1) // 2)
    for idx, n in enumerate(keys):
        col, line = idx // per, idx % per
        mets = [r for r in stages[n] if not r.name.endswith("Rubble")]
        for i, r in enumerate(mets):
            x = origin.x - (col * 122 + i * 28)
            z = origin.z - line * 30
            c = copy(r, (x, origin.y, z))
            for ob in c.children:
                ob.material_slots[0].link = "OBJECT"
                ob.material_slots[0].material = black
            text(f"{n}{r.name[-1]}", 2.2, (x + 11, origin.y + 12, z + 21), "3A2E55", outline="FFFFFF", back=True)
    cols = 2 if len(keys) > 1 else 1
    width = 122 * cols + 4
    height = 30 * per + 4
    old = sc.world
    white = bpy.data.worlds.new("white")
    white.use_nodes = True
    bg = next(x for x in white.node_tree.nodes if x.type == "BACKGROUND")
    bg.inputs[0].default_value, bg.inputs[1].default_value = (0.85, 0.87, 0.92, 1), 1.0
    sc.world = white
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.type, cam.data.ortho_scale, cam.data.clip_end = "ORTHO", max(width, height), 3000
    centre = origin + V((-(width - 4) / 2 + 14, 0, -(height - 4) / 2 + 24))
    cam.location = centre + V((0, 500, 0))
    cam.rotation_euler = (math.pi / 2, 0, math.pi)
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = int(width * 8), int(height * 8)
    sc.render.filepath = os.path.join(out, "silhouettes.png")
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)
    sc.world = old


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opts = dict(a.split("=", 1) for a in args if "=" in a)
    picked = [int(a) for a in args if a.isdigit()] or sorted(STAGES)
    views = opts.get("views", "rows,sil,forest").split(",")
    out = opts.get("out", SCRATCH)
    full = picked == sorted(STAGES)
    reset()
    light_scene()
    group = Group("MeteorsA", EXTRA, use=USE)
    print("materials", len(group.kit.mats))
    if not full:  # a trial run: build and look, write no game files
        scratch_dir = os.path.join(out, "trial")
        os.makedirs(scratch_dir, exist_ok=True)
        group.dir = scratch_dir
    stages, report = {}, []
    for n in picked:
        fn, earth, chunk, _ = STAGES[n]
        b = Builder(group, n, earth, chunk)
        fn(b)
        stages[n] = b.made
        for r in b.made:
            info = group.assets[r.name]
            if "radius" in info:
                r["radius"] = info["radius"]
        report += b.report
    if full:
        group.save()
    for r in [x for made in stages.values() for x in made]:  # keep the originals out of the pictures
        for child in r.children:
            child.hide_render = True
    if views != ["none"]:
        kit = preview_kit()
        for n in picked:
            if "rows" in views:
                view_row(kit, n, stages[n], out)
            if "forest" in views:
                view_forest(kit, n, stages[n], out)
        if "sil" in views:
            view_silhouettes(stages, out)
    print("meteors", len(report), "triangles", min(r[1] for r in report), "to", max(r[1] for r in report))


main()
