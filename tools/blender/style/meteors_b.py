"""METEORS B: the meteors of stages 10 to 17 and the meteor boss. See docs/map-rebuild/CONTRACT.md.

  bash tools/blender/style/run.sh tools/blender/style/meteors_b.py                  build and export everything
  ... meteors_b.py 10 13 boss                                                      only those (exports to scratch)
  ... meteors_b.py --views row,sil,forest,boss                                     also render previews

A full build writes assets/rebuild/MeteorsB. A partial build writes to the scratch folder, so the JSON stays complete.
Shapes are described in studs and turned into blocks by the Blocks class.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *  # noqa: E402,F403
import rocks  # noqa: E402
from area import Group  # noqa: E402

SCRATCH = "C:/Users/Ibrah/AppData/Local/Temp/claude/s/592978864723/scratchpad/rebuild/meteors_b"
CELL = 1.25


# ------------------------------------------------------------------ materials
def rockm(c):
    return ("rock", c)


def glow(c):
    return ("glow", c, "glow")


EXTRA = {
    # 10 Mushroom Marsh
    "m10a": rockm("352E60"), "m10b": rockm("2A244E"), "m10pit": rockm("2A2254"), "m10rim": rockm("8078BC"), "m10earth": rockm("9C6442"),
    "m10cap": ("leaf", "FF4272"), "m10capB": ("leaf", "FF9A2E"), "m10stem": ("bone", "FFEDC9"), "m10glow": glow("5CFFD2"),
    # 11 Sunken Reef
    "m11a": rockm("56284A"), "m11b": rockm("44203C"), "m11pit": rockm("3E1C38"), "m11rim": rockm("A8668C"), "m11earth": rockm("F6DC9A"),
    "m11coral": ("leaf", "FF6E5C"), "m11coralB": ("leaf", "FFC02E"), "m11shell": ("bone", "FFD3E8"), "m11glow": glow("8CFFF2"),
    # 12 Thunder Plateau
    "m12a": rockm("3A355C"), "m12pit": rockm("2A2648"), "m12rim": rockm("736E9C"), "m12earth": rockm("4C4870"), "m12plate": ("metal", "93ADF0"),
    "m12plateB": ("metal", "5C6CB6"), "m12copper": ("metal", "F5983E"), "m12glow": glow("FFEC33"), "m12glowC": glow("58F0FF"),
    # 13 Molten Core
    "m13a": rockm("48193E"), "m13b": rockm("36102F"), "m13pit": rockm("220818"), "m13rim": rockm("A24258"), "m13earth": rockm("8E3424"),
    "m13hot": rockm("E03A18"), "m13hotB": ("crystal", "FF7A14"), "m13glow": glow("FFC11C"),
    # 14 Sky Ruins
    "m14a": rockm("362E90"), "m14b": rockm("2A2472"), "m14pit": rockm("161244"), "m14rim": rockm("8278DC"), "m14earth": rockm("534AA0"),
    "m14marble": ("tile", "FDF8FF"), "m14marbleB": ("tile", "D3CCF2"), "m14gold": ("metal", "FFC32A"), "m14glow": glow("54EEFF"),
    # 15 Void Rift
    "m15a": rockm("20203E"), "m15b": rockm("181830"), "m15pit": rockm("18163A"), "m15rim": rockm("8E82BC"), "m15earth": rockm("322C5C"),
    "m15core": ("crystal", "2A1656"), "m15glow": glow("E646FF"), "m15glowB": glow("63F2FF"),
    # 16 Starfall Expanse
    "m16a": rockm("2A3280"), "m16b": rockm("212768"), "m16pit": rockm("151A4A"), "m16rim": rockm("8494EE"), "m16earth": rockm("3C50B8"),
    "m16star": ("crystal", "FFD232"), "m16trail": ("crystal", "4CC4FF"), "m16white": ("crystal", "E6F7FF"), "m16glow": glow("9CF6FF"),
    "m16glowY": glow("FFF27A"),
    # 17 Cosmic Nebula
    "m17a": rockm("3C1E6C"), "m17b": rockm("2E1458"), "m17pit": rockm("1C0A38"), "m17rim": rockm("9466D8"), "m17earth": rockm("6A30BC"),
    "m17pink": ("cloth", "FF5CCB"), "m17violet": ("cloth", "8652FF"), "m17cyan": ("cloth", "34C8FF"), "m17glow": glow("FFB8F6"),
    # boss
    "bossA": rockm("5C3878"), "bossB": rockm("472864"), "bossRim": rockm("9566AC"), "bossEarth": ("stud", "A8632A"),
    "bossBone": ("bone", "FFF1D0"), "bossBoneD": ("bone", "E0BE88"), "bossHorn": ("stud", "5A2458"), "bossHornB": ("stud", "B8304E"),
    "bossMaw": rockm("4A1236"), "bossFire": glow("FF5C12"), "bossEye": glow("FFE11F"),
}


# ------------------------------------------------------------------ shapes in studs
def two(a, b, seed=0.0, scale=0.17, bias=-0.04):
    return lambda x, y, z: a if wobble((x, y, z), scale, seed) > bias else b


def body(tag, seed=0.0):
    return two(tag + "a", tag + ("b" if tag + "b" in EXTRA else "a"), seed)


def rot(x=0.0, y=0.0, z=0.0):
    """Degrees. Turns about X first, then Y, then Z."""
    return (Matrix.Rotation(math.radians(z), 3, "Z") @ Matrix.Rotation(math.radians(y), 3, "Y")
            @ Matrix.Rotation(math.radians(x), 3, "X"))


def seg(p, a, b):
    """Distance from p to the segment a b, and where along it (0 to 1)."""
    ab = b - a
    t = max(0.0, min(1.0, (p - a).dot(ab) / max(ab.length_squared, 1e-9)))
    return (p - a - ab * t).length, t


def star_radius(u, w, outer, inner, points=5):
    """Radius of a star outline in the direction (u, w); one tip points along +w."""
    half = math.pi / points
    a = abs((math.atan2(u, w) + half) % (2 * half) - half)
    dx, dy = inner * math.cos(half) - outer, inner * math.sin(half)
    return outer * dy / (math.cos(a) * dy - math.sin(a) * dx)


class Blocks:
    """A Vox whose shapes are given in studs. Nothing is made below the ground."""

    def __init__(self, cell=CELL, seed=0):
        self.c = cell
        self.v = Vox(seed)
        self.seed = seed * 3.1

    def pos(self, k):
        return V((k[0] * self.c, k[1] * self.c, (k[2] + 0.5) * self.c))

    def key(self, p):
        return round(p[0] / self.c), round(p[1] / self.c), round(p[2] / self.c - 0.5)

    def fill(self, lo, hi, test, mat):
        c = self.c
        for i in range(math.floor(lo[0] / c), math.ceil(hi[0] / c) + 1):
            for j in range(math.floor(lo[1] / c), math.ceil(hi[1] / c) + 1):
                for k in range(max(0, math.floor(lo[2] / c - 0.5)), math.ceil(hi[2] / c) + 1):
                    p = self.pos((i, j, k))
                    if test(p):
                        self.v.cells[i, j, k] = mat(*p) if callable(mat) else mat

    def ball(self, c, r, mat, rough=0.0):
        r = (r, r, r) if isinstance(r, (int, float)) else r
        c = V(c)
        pad = 1 + rough

        def test(p):
            d = math.sqrt(sum(((p[a] - c[a]) / r[a]) ** 2 for a in range(3)))
            return d <= 1 + (rough * wobble(p, 0.23, self.seed) if rough else 0)
        self.fill([c[a] - r[a] * pad for a in range(3)], [c[a] + r[a] * pad for a in range(3)], test, mat)

    def shape(self, c, turn, bound, test, mat):
        """test and mat get the point in the shape's own turned frame, centred on c. mat may be a name."""
        c, back = V(c), turn.transposed()
        self.fill(c - V((bound,) * 3), c + V((bound,) * 3), lambda p: test(back @ (p - c)),
                  (lambda x, y, z: mat(back @ (V((x, y, z)) - c))) if callable(mat) else mat)

    def box(self, c, half, mat, turn=None, round_=0.0):
        half = V(half)

        def test(q):
            d = V([max(abs(q[a]) - half[a] + round_, 0) for a in range(3)])
            return d.length <= round_ + 0.01
        self.shape(c, turn or Matrix.Identity(3), half.length + 1, test, (lambda q: mat(*(V(c) + q))) if callable(mat) else mat)

    def tube(self, pts, radii, mat):
        pts = [V(p) for p in pts]
        radii = radii if isinstance(radii, (list, tuple)) else [radii] * len(pts)
        for n in range(len(pts) - 1):
            a, b, ra, rb = pts[n], pts[n + 1], radii[n], radii[n + 1]
            big = max(ra, rb)

            def test(p):
                d, t = seg(p, a, b)
                return d <= max(ra + (rb - ra) * t, self.c * 0.55)
            self.fill([min(a[i], b[i]) - big - 1 for i in range(3)], [max(a[i], b[i]) + big + 1 for i in range(3)], test, mat)

    def carve(self, test, lining=None):
        gone = [k for k in self.v.cells if test(self.pos(k))]
        for k in gone:
            del self.v.cells[k]
        if lining:
            for i, j, k in gone:
                for (a, b, d), _, _ in SIDES:
                    q = (i + a, j + b, k + d)
                    if q in self.v.cells:
                        self.v.cells[q] = lining(*self.pos(q)) if callable(lining) else lining

    def hole(self, c, r, lining=None):
        c = V(c)
        self.carve(lambda p: (p - c).length <= r, lining)

    def paint(self, test, mat, only=None):
        for k in self.v.cells:
            p = self.pos(k)
            if (only is None or self.v.cells[k] in only) and test(p):
                self.v.cells[k] = mat(*p) if callable(mat) else mat

    def surface(self, c, d, reach=32.0):
        """The outermost filled point along d from c."""
        c, d = V(c), V(d).normalized()
        t = reach
        while t > 0:
            if self.key(c + d * t) in self.v.cells:
                return c + d * t
            t -= 0.4
        return None

    def crater(self, c, d, size, rim, floor, lift=True):
        """Raised rim round a pit, on the surface seen from c towards d."""
        c = V(c)
        p = self.surface(c, d)
        if p is None:
            return
        p = p + V(d).normalized() * self.c * 0.4
        width = self.c * 1.05
        self.paint(lambda q: (q - p).length <= size + width, rim)
        if lift:
            for k in [k for k in self.v.cells if size < (self.pos(k) - p).length <= size + width]:
                away = self.pos(k) - c
                axis = max(range(3), key=lambda a: abs(away[a]))
                q = list(k)
                q[axis] += 1 if away[axis] >= 0 else -1
                q = tuple(q)
                if q[2] >= 0 and q not in self.v.cells and size < (self.pos(q) - p).length <= size + width + 0.4:
                    self.v.cells[q] = rim
        self.hole(p, size, floor)

    def craters(self, c, spots, tag, floor=None, lift=True):
        """spots: [(direction, size)]."""
        for d, size in spots:
            self.crater(c, d, size * 1.28, tag + "rim", floor or tag + "pit", lift)

    def crack(self, c, dirs, mat, width=0.8):
        """A jagged line over the surface through the directions in dirs, painted with mat."""
        pts = [self.surface(c, d) for d in dirs]
        pts = [p for p in pts if p is not None]
        for a, b in zip(pts, pts[1:]):
            mid = (a + b) / 2
            out = self.surface(c, mid - V(c))
            for u, w in ((a, out), (out, b)):
                if u is not None and w is not None:
                    self.paint(lambda p, u=u, w=w: seg(p, u, w)[0] <= width, mat)

    def emit(self, m, vary=0.35):
        self.v.emit(m, self.c, (0, 0, self.c / 2), floor=0, vary=vary)


def bolt(m, a, b, mat, thick=0.6, jag=1.4, parts=5, seed=1):
    """A zigzag spark."""
    r = random.Random(seed)
    a, b = V(a), V(b)
    pts = [a]
    for n in range(1, parts):
        side = V((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-0.5, 0.5))).normalized()
        pts.append(a.lerp(b, n / parts) + side * jag * (1 if n % 2 else 0.6))
    pts.append(b)
    for p, q in zip(pts, pts[1:]):
        m.beam(p, q, thick, mat)


def bit(m, pos, size, mat, turn=(20, 30, 15)):
    """A loose tilted block."""
    m.box((size, size, size), pos, mat, 2.5, rot(*turn))


def edges(b, tag, chance=0.3, corners=-9.0):
    """Lights the corners of a dark rock, so its broken shape reads from far off."""
    rock = (tag + "a", tag + "b")
    found = []
    for k, mat in b.v.cells.items():
        if mat in rock:
            bare = sum((k[0] + n[0], k[1] + n[1], k[2] + n[2]) not in b.v.cells for n, _, _ in SIDES)
            if bare >= 2 and wobble(b.pos(k), 0.45, b.seed + 5) > (corners if bare >= 3 else chance):
                found.append(k)
    for k in found:
        b.v.cells[k] = tag + "rim"


def shell(b, at, turn, size):
    """A small scallop fan stuck on the rock, ribbed pink and coral."""
    at = V(at)

    def fan(q):
        a = math.atan2(q.x, q.z + size * 0.5)
        return (math.hypot(q.x, q.z + size * 0.5) <= size * (1.25 + 0.18 * abs(math.sin(a * 6))) and abs(a) < 1.0
                and q.z > -size * 0.35 and abs(q.y) <= b.c * 0.75)
    b.shape(at, turn, size * 2.4, fan, lambda q: "m11shell" if math.cos(math.atan2(q.x, q.z + size * 0.5) * 9) > -0.2 else "m11coral")


# ------------------------------------------------------------------ 10 Mushroom Marsh
def toadstool(b, base, top, r, high, cap, spots, turn, gills=True):
    """A mushroom: stem from base to top, then a domed cap with spots and gills, turned by `turn`."""
    base, top = V(base), V(top)
    b.tube([base, top], [r * 0.36, r * 0.28], "m10stem")
    band = b.c * 1.05

    def inside(q):
        if q.z < -band or q.z > high:
            return False
        d = math.hypot(q.x, q.y) / r
        return d * d + (max(q.z, 0) / high) ** 2 <= 1.03 and (q.z >= 0 or d > 0.34)

    def colour(q):
        if q.z < 0:
            if math.hypot(q.x, q.y) > r - b.c * 1.1:
                return cap
            return "m10glow" if gills and int((math.atan2(q.y, q.x) / TAU + 1) * 30) % 5 == 0 else "m10stem"
        n = V((q.x / r, q.y / r, q.z / high)).normalized()
        return "m10stem" if n.length > 0.5 and any(n.angle(V(s).normalized()) < a for s, a in spots) else cap
    b.shape(top, turn, r + 2, inside, colour)


SPOTS = [((0, 0, 1), 0.27), ((0.9, 0.2, 0.55), 0.22), ((-0.75, 0.55, 0.5), 0.24), ((0.1, -0.95, 0.45), 0.2), ((-0.55, -0.6, 0.8), 0.18),
         ((0.4, 0.85, 0.42), 0.19), ((-1, -0.15, 0.25), 0.17)]


def m10_A(name):
    """Big cratered boulder with a toadstool sprouting from its top and another from its flank."""
    b = Blocks(seed=101)
    b.ball((0.6, 0, 7.2), (10.0, 9.4, 9.6), body("m10", 1), 0.11)
    b.ball((4.4, 1, 3), (6.2, 6.6, 5.4), body("m10", 6), 0.14)
    edges(b, "m10")
    b.craters((0, 0, 7), [((1, 0.7, 0.15), 2.5), ((-0.35, 1, -0.2), 2.6), ((0.4, 1, 0.65), 2.0), ((-1, -0.2, 0.2), 2.4), ((0.2, -1, 0.25), 2.7), ((1, -0.5, 0.5), 2.0)], "m10")
    b.crack((0, 0, 7), [(0.25, 1, 0.55), (-0.05, 1, 0.2), (0.35, 1, -0.05), (0.15, 1, -0.4)], "m10glow", 0.65)
    b.crack((0, 0, 7), [(-1, 0.5, 0.45), (-1, 0.35, 0.0), (-1, 0.6, -0.3)], "m10glow", 0.65)
    toadstool(b, (-3.2, 0, 13.5), (-5.8, 0.6, 18.4), 5.4, 3.4, "m10cap", SPOTS, rot(x=-10, y=-22))
    m = Mesh(b.kit, name)
    b.emit(m)
    f = Blocks(0.8, 102)
    toadstool(f, (8.4, 3, 7), (10.4, 4, 10.8), 2.5, 2.1, "m10capB", SPOTS, rot(y=30, x=-18), False)
    f.emit(m)
    return m


def m10_B(name):
    """Hollow meteor, open to the front, with glowing gills inside and three thin toadstools on top."""
    b = Blocks(seed=111)
    b.ball((0, 0, 7), (10.2, 8.6, 8.4), body("m10", 2), 0.1)
    b.craters((0, 0, 7), [((-1, -0.2, 0.3), 2.6), ((1, -0.4, 0.15), 2.4), ((0.2, -1, 0.35), 2.6), ((-0.5, -0.8, -0.4), 2.0)], "m10", "m10b")
    mouth = lambda p: ((p.x - 0.4) / 6.8) ** 2 + ((p.y - 6.6) / 9.2) ** 2 + ((p.z - 7.2) / 6.2) ** 2
    b.carve(lambda p: mouth(p) <= 1, "m10b")
    b.paint(lambda p: 1 < mouth(p) <= 1.55 and p.y > 3.4, "m10rim")  # broken lip round the mouth
    # gills: thin curtains hanging inside, alternately glowing
    for i in range(-5, 6):
        x = i * b.c
        for k in range(0, 14):
            for j in range(-4, 6):
                p = b.pos((i, j, k))
                if mouth(p) <= 1 and p.y < 2.4 and (p.z > 9.2 - 0.04 * x * x or p.y < -0.6):
                    b.v.cells[i, j, k] = "m10glow" if i % 3 == 0 else "m10b" if p.y > 0.6 else "m10pit"
    b.crack((0, 0, 7), [(-1, 0.4, 0.8), (-1, 0.5, 0.2), (-0.8, 0.6, -0.4)], "m10glow")
    # a second, smaller gill mouth at the back
    back = lambda p: ((p.x + 1.6) / 4.4) ** 2 + ((p.y + 8.4) / 5.2) ** 2 + ((p.z - 8.4) / 3.8) ** 2
    b.paint(lambda p: 1 < back(p) <= 1.7 and p.y < -4.5, "m10rim")
    b.carve(lambda p: back(p) <= 1, "m10pit")
    b.paint(lambda p: back(p) <= 1.6 and p.y > -6.5 and round(p.x / b.c) % 2 == 0, "m10glow", only=("m10pit",))
    m = Mesh(b.kit, name)
    b.emit(m)
    f = Blocks(0.9, 112)
    toadstool(f, (-2.5, -1, 13.5), (-7.2, -0.5, 17.6), 4.0, 3.2, "m10capB", SPOTS, rot(y=-26), False)
    toadstool(f, (1, -2, 13.5), (2.2, -2.5, 19.2), 3.4, 2.8, "m10cap", SPOTS, rot(y=8, x=8), False)
    toadstool(f, (4.5, 0, 12.5), (8.6, 0.6, 14.8), 2.8, 2.4, "m10capB", SPOTS, rot(y=34), False)
    f.emit(m)
    return m


def m10_C(name):
    """Tall leaning crag with small shelf fungus climbing its sides."""
    b = Blocks(seed=121)
    b.ball((-1.4, 0, 4.2), (9.4, 8.8, 7.6), body("m10", 3), 0.12)
    b.ball((0.8, 0, 11), (7.0, 6.6, 6.6), body("m10", 4), 0.13)
    b.ball((3.2, -0.3, 17), (5.0, 4.8, 5.2), body("m10", 5), 0.16)
    edges(b, "m10")
    b.craters((0, 0, 5), [((1, 0.2, -0.1), 2.4), ((-0.15, 1, 0.05), 2.6), ((-0.7, -0.8, 0.2), 2.5), ((0.6, -1, 0), 2.0), ((-1, 0.5, -0.2), 1.8)], "m10")
    b.crater((2, 0, 13), (0.15, 1, 0.3), 2.0, "m10rim", "m10pit")
    b.crack((1, 0, 12), [(-0.6, 0.8, 0.5), (-0.2, 1, 0.1), (-0.45, 0.9, -0.3)], "m10glow", 0.65)
    b.crack((1, 0, 12), [(0.5, -1, 0.5), (0.2, -1, 0), (0.5, -0.9, -0.3)], "m10glow", 0.65)
    for centre, r, toward in (((-8.0, 1.6, 8.2), 3.8, (-1, 0.3, 0)), ((5.8, 3.8, 11.6), 3.3, (0.7, 0.7, 0)), ((-3.4, 3.8, 15.4), 2.9, (-0.6, 0.8, 0)),
                              ((7.0, -1, 17), 2.8, (1, -0.2, 0))):
        c = V(centre)
        d = V(toward).normalized()
        flat = lambda p, c=c, r=r: math.hypot(p.x - c.x, p.y - c.y) / r
        b.fill((c.x - r, c.y - r, c.z - 2.2), (c.x + r, c.y + r, c.z + 1.2),
               lambda p, c=c, d=d, flat=flat: V((p.x - c.x, p.y - c.y, 0)).dot(d) > -1.3 and
               ((flat(p) <= 1 and c.z - 0.4 <= p.z <= c.z + 0.8) or (flat(p) <= 0.6 and c.z - 1.6 <= p.z < c.z - 0.4)),
               lambda x, y, z, c=c, r=r: "m10stem" if z < c.z - 0.4 or math.hypot(x - c.x, y - c.y) > r - 1.2 else "m10capB")
    m = Mesh(b.kit, name)
    b.emit(m)
    f = Blocks(0.8, 122)
    toadstool(f, (3.2, -0.5, 20.4), (3.8, -0.8, 21.6), 2.3, 1.8, "m10cap", SPOTS, rot(y=14), False)
    f.emit(m)
    return m


# ------------------------------------------------------------------ 11 Sunken Reef
def coral(b, base, tip, fat, seed, forks=2, mat="m11coral", tipmat="m11coralB", tips="m11glow"):
    """A forking coral branch with bright tips."""
    r = random.Random(seed)
    base, tip = V(base), V(tip)
    mid = base.lerp(tip, 0.55) + V((r.uniform(-0.8, 0.8), r.uniform(-0.8, 0.8), r.uniform(-0.5, 0.5)))
    b.tube([base, mid], [fat, fat * 0.8], mat)
    ends = [tip]
    if forks:
        side = (tip - base).cross(V((r.uniform(-1, 1), r.uniform(-1, 1), 0.3))).normalized()
        length = (tip - mid).length
        ends = [tip + side * length * 0.55, mid + (tip - mid) * 0.75 - side * length * 0.65]
    for n, e in enumerate(ends):
        b.tube([mid, e], [fat * 0.75, fat * 0.55], mat)
        b.ball(e, fat * 0.75, tips if (seed + n) % 2 else tipmat)


def m11_A(name):
    """Standing reef stone with three holes right through it, coral round the rims."""
    b = Blocks(seed=131)
    b.ball((0, 0, 8.4), (10.4, 5.8, 10.6), body("m11", 1), 0.13)
    b.ball((-4, 0, 3), (6, 6.4, 5), body("m11", 2), 0.1)
    edges(b, "m11")
    b.craters((0, 0, 9), [((1, 0.3, -0.45), 2.3), ((-1, 0.2, 0.35), 2.2), ((0.3, 1, 0.85), 1.9), ((-0.5, 1, -0.6), 1.8)], "m11")
    for (x, z, r) in ((1.6, 10.6, 4.3), (-5.4, 5.6, 2.3), (-3.6, 16, 2.0)):
        d = lambda p, x=x, z=z: math.hypot(p.x - x, p.z - z) + 0.7 * wobble(p, 0.3, 7)
        b.paint(lambda p, d=d, r=r: d(p) <= r + 1.2 and wobble(p, 0.35, 3) > -0.1, "m11coral")
        b.carve(lambda p, d=d, r=r: d(p) <= r, "m11pit")
        b.paint(lambda p, d=d, r=r: d(p) <= r + 1.0 and abs(p.y) < 0.6, "m11glow")
    m = Mesh(b.kit, name)
    b.emit(m)
    f = Blocks(0.9, 132)
    coral(f, (6.4, 0, 16), (9, 0.6, 20.4), 1.1, 3)
    coral(f, (0.5, -0.5, 18), (0.2, -1, 21.2), 1.0, 8)
    coral(f, (-7, 0.5, 13.5), (-10.4, 1.4, 16.5), 0.9, 5)
    coral(f, (7, 3.5, 4), (8.6, 5, 9), 0.9, 6)
    f.emit(m)
    return m


def m11_B(name):
    """Leaning rock shard crusted with scallop shells and coral sprigs."""
    b = Blocks(seed=141)
    b.ball((0, 0, 2.8), (9.6, 8.6, 6.2), body("m11", 3), 0.13)
    b.tube([(-2.6, 0, 3), (0.6, 0, 11), (4.6, 0, 17), (7.4, 0, 21.4)], [8.0, 5.8, 3.4, 0.8], body("m11", 4))
    b.tube([(-4, 0, 4), (-8, 1, 13.6)], [4.0, 0.9], body("m11", 5))
    edges(b, "m11")
    b.craters((0, 0, 7), [((1, 0.6, -0.3), 2.3), ((-0.2, 1, 0.15), 2.4), ((-1, 0.3, -0.25), 2.2), ((0.1, -1, 0.3), 2.6), ((-0.7, -0.7, 0.3), 2.0)], "m11")
    b.crack((0, 0, 10), [(0.45, 1, 0.55), (0.05, 1, 0.25), (0.3, 1, -0.15), (0.0, 1, -0.45)], "m11glow", 0.65)
    b.crack((0, 0, 10), [(-0.5, -1, 0.4), (-0.1, -1, 0.1), (-0.3, -1, -0.3)], "m11glow", 0.65)
    for start, toward, turn, size in (((-2, 0, 6), (-0.6, 1, -0.05), rot(z=30, x=-12), 3.6), ((1.5, 0, 13), (0.7, 1, 0.1), rot(y=28, z=-32), 3.0),
                                      ((0, 0, 7), (0.5, -1, 0.1), rot(z=28), 3.0)):
        p = b.surface(start, toward)
        shell(b, p + V(toward).normalized() * 0.5, turn, size)
    m = Mesh(b.kit, name)
    b.emit(m)
    f = Blocks(0.9, 142)
    coral(f, (-7.6, 2, 6), (-10.6, 3, 11), 0.9, 4, tips="m11coralB")
    coral(f, (5.4, 2, 14.4), (9.8, 3.4, 16.6), 0.8, 9, tips="m11coralB")
    coral(f, (7.4, -2, 3), (10, -3, 8), 0.9, 12, tips="m11coralB")
    f.emit(m)
    return m


def m11_C(name):
    """Wide cratered boulder wearing a patch of brain coral on one shoulder."""
    b = Blocks(1.15, 151)
    b.ball((0, 0, 6.8), (10.8, 10.0, 9.0), body("m11", 6), 0.11)
    b.ball((5.6, -1, 3), (5.8, 7.2, 5.4), body("m11", 8), 0.14)
    edges(b, "m11")
    b.craters((0, 0, 6), [((1, 0.55, 0.05), 2.5), ((0.05, 1, -0.05), 2.7), ((-0.85, 0.8, -0.1), 2.3), ((-1, -0.5, 0.2), 2.3), ((0.3, -1, 0.2), 2.6), ((0.8, 0.5, 0.75), 1.9)], "m11")
    b.crack((0, 0, 7), [(0.65, 1, 0.35), (0.45, 1, -0.05), (0.6, 1, -0.3)], "m11glow", 0.65)
    # the coral: one layer over the upper left shoulder, ridged in two colours
    cap = lambda p: p.z - 0.45 * -p.x + 1.3 * wobble(p, 0.22, 9) > 12.2
    b.paint(cap, lambda x, y, z: "m11coralB" if math.sin(wobble((x, y, z), 0.17, 5) * 17) > 0.2 else "m11coral")
    top = [k for k, mat in b.v.cells.items() if mat in ("m11coral", "m11coralB") and (k[0], k[1], k[2] + 1) not in b.v.cells]
    for i, j, k in top:
        if b.v.cells[i, j, k] == "m11coralB":
            b.v.cells[i, j, k + 1] = "m11coralB"
    m = Mesh(b.kit, name)
    b.emit(m)
    f = Blocks(0.8, 152)
    for x, y, h, fat in ((-3.6, -1.5, 19.0, 1.1), (-1.6, -3.2, 17.6, 0.9), (-5.4, 0.6, 17.4, 0.9)):
        f.tube([(x, y, 13), (x * 1.12, y * 1.1, h)], [fat, fat], "m11shell")
        f.ball((x * 1.12, y * 1.1, h + 0.4), fat * 0.75, "m11glow")
    f.emit(m)
    return m


def m11_D(name):
    """Round cratered boulder with coral antlers growing from its crown and flank."""
    b = Blocks(seed=161)
    b.ball((0, 0, 8.2), (9.6, 9.2, 9.6), body("m11", 7), 0.12)
    b.ball((-4.6, 0, 2.6), (6.0, 6.6, 4.8), body("m11", 9), 0.14)
    edges(b, "m11")
    b.craters((0, 0, 8), [((0.75, 1, -0.15), 2.6), ((-0.55, 1, 0.3), 2.3), ((0.1, 1, -0.55), 1.9), ((-1, -0.3, 0.0), 2.4), ((0.2, -1, 0.2), 2.7), ((1, -0.4, 0.3), 2.0)], "m11")
    b.crack((0, 0, 8), [(-0.15, 1, 0.55), (0.1, 1, 0.2), (-0.1, 1, -0.15)], "m11glow", 0.65)
    b.crack((0, 0, 8), [(1, 0.3, 0.35), (1, 0.1, -0.05), (1, 0.3, -0.35)], "m11glow", 0.65)
    m = Mesh(b.kit, name)
    b.emit(m)
    f = Blocks(1.0, 162)
    coral(f, (-3.2, 0, 15), (-8.6, 0.6, 20.6), 1.4, 1)
    coral(f, (1.6, -1, 16), (3.0, -2, 22.0), 1.3, 5)
    coral(f, (6.8, 1.6, 12.6), (11.4, 3, 16.8), 1.2, 2)
    f.emit(m)
    return m


# ------------------------------------------------------------------ 12 Thunder Plateau
def m12_A(name):
    """Tall storm crag with thin copper coils round its peak and a spark at the tip."""
    b = Blocks(seed=171)
    b.ball((0, 0, 3), (9.8, 9.2, 6.6), body("m12", 1), 0.14)
    b.tube([(0, 0, 4), (0.6, 0, 11.5), (-0.2, 0, 19)], [7.4, 4.8, 1.8], body("m12", 8))
    b.ball((-3.4, 1, 8.4), 4.6, body("m12", 9), 0.14)
    edges(b, "m12")
    b.craters((0, 0, 4), [((1, 0.7, 0.15), 2.3), ((-0.3, 1, 0.2), 2.4), ((-1, -0.3, 0.2), 2.3), ((0.2, -1, 0.3), 2.5), ((1, -0.6, 0.25), 2.0)], "m12")
    b.crack((0, 0, 8), [(0.35, 1, 0.75), (0.1, 1, 0.3), (0.4, 1, 0.0), (0.2, 1, -0.3)], "m12glowC", 0.65)
    b.crack((0, 0, 8), [(-1, 0.35, 0.3), (-1, 0.55, -0.05), (-1, 0.3, -0.3)], "m12glow", 0.65)
    for side in (-1, 1):  # two rock spurs to spark against
        b.tube([(side * 6, 0, 4), (side * 8.6, 0, 12.6)], [2.6, 0.7], body("m12", 10))
    b.ball((-0.2, 0, 20.4), 1.3, "m12glow")
    m = Mesh(b.kit, name)
    b.emit(m)
    f = Blocks(0.7, 172)
    for z, x, r in ((12.6, 0.55, 5.0), (16.4, 0.15, 3.5)):
        f.fill((-r - 1.5, -r - 1.5, z - 1), (r + 1.5, r + 1.5, z + 1),
               lambda p, z=z, x=x, r=r: math.hypot(math.hypot(p.x - x, p.y) - r, p.z - z) <= 0.55, "m12copper")
    f.emit(m)
    for side, seed in ((-1, 10), (1, 11)):
        bolt(m, (side * 8.6, 0, 12.8), (-0.2 + side * 0.6, 0, 20.2), "m12glow" if side < 0 else "m12glowC", 0.45, 1.2, 4, seed)
    return m


def m12_B(name):
    """Boulder split in two by a lightning bolt."""
    b = Blocks(seed=181)
    lean = lambda p: p.x + (p.z - 9) * 0.22 + 1.1 * wobble((0, p.y, p.z), 0.35, 4)
    for side in (-1, 1):
        c = V((side * 2.2, 0, 8.4 + side * 0.8))
        r = V((8.4, 8.4, 9.4))
        b.fill(c - r, c + r, lambda p, c=c, r=r, side=side: (lean(p) - side * 0.2) * side > 1.5 and
               sum(((p[a] - c[a]) / r[a]) ** 2 for a in range(3)) <= 1 + 0.12 * wobble(p, 0.25, 6), body("m12", 2))
    b.ball((0, 0, 1.4), (7.6, 7.6, 3.6), body("m12", 3), 0.1)
    edges(b, "m12")
    b.craters((0, 0, 8), [((1, 0.2, -0.45), 2.4), ((1, 0.8, 0.3), 2.0), ((-0.9, 0.7, 0.2), 2.3), ((-1, 0.2, -0.3), 2.0), ((0.45, -1, 0.3), 2.2), ((-0.6, -0.8, -0.3), 2.2)], "m12")
    b.carve(lambda p: abs(lean(p)) < 1.5 and p.z > 3.4, "m12pit")
    b.paint(lambda p: abs(lean(p)) < 3.0 and p.z > 3.4 and abs(p.y - 1.4 * math.sin(p.z * 0.8)) < 0.6, "m12glow")
    b.crack((0, 0, 9), [(-0.8, 0.7, 0.5), (-1, 0.5, 0.1), (-0.75, 0.75, -0.2)], "m12glowC", 0.65)
    b.paint(lambda p: abs(p.z - 13.6 - 0.25 * p.x) < 0.6 and lean(p) > 1.5 and p.y > -1, "m12copper")
    m = Mesh(b.kit, name)
    b.emit(m)
    bolt(m, (0.5, 0.4, 7), (-1.4, 0.6, 21.4), "m12glowC", 0.7, 2.2, 6, 3)
    bolt(m, (0.2, 4, 9), (-4, 7.4, 17.6), "m12glow", 0.4, 1.2, 4, 8)
    for p, s in (((2.5, 2, 20), 1.0), ((-4.2, -1, 20.6), 0.8)):
        bit(m, p, s, "m12rim")
    return m


def m12_C(name):
    """Boulder bristling with rock spikes, sparks jumping between the copper-tipped ones."""
    b = Blocks(seed=191)
    c = V((0, 0, 9.4))
    b.ball(c, (8.0, 7.6, 7.8), body("m12", 4), 0.12)
    b.ball((0, 0, 1.6), (8.8, 8.6, 4.4), body("m12", 5), 0.16)
    spikes = [V(d).normalized() for d in ((0.05, 0.1, 1), (0.8, 0.25, 0.62), (-0.72, 0.2, 0.7), (1, 0.3, -0.08), (-1, 0.35, 0.05),
                                          (0.3, -0.8, 0.6), (-0.45, -0.85, 0.15), (0.72, -0.7, -0.05))]
    for n, d in enumerate(spikes):
        long = 12.6 if n < 5 else 11.0
        b.tube([c + d * 5.5, c + d * long], [2.9, 0.6], body("m12", 6 + n))
    edges(b, "m12")
    b.craters(c, [((0.35, 1, -0.2), 2.6), ((-0.45, 1, 0.3), 2.2), ((-0.15, 1, -0.65), 1.7), ((0.55, 1, 0.55), 1.7), ((0.1, -1, -0.1), 2.6)], "m12")
    b.crack(c, [(-0.15, 1, 0.65), (0.1, 1, 0.2), (-0.2, 1, -0.2), (0.05, 1, -0.45)], "m12glowC", 0.65)
    m = Mesh(b.kit, name)
    b.emit(m)
    tips = [c + d * 12.4 for d in spikes[:3]]
    for p, d in zip(tips, spikes):
        m.box((1.3, 1.3, 1.3), p, "m12copper", 2, rot(20, 30, 15))
    bolt(m, tips[2], tips[0], "m12glow", 0.45, 1.3, 5, 21)
    bolt(m, tips[0], tips[1], "m12glow", 0.45, 1.3, 5, 22)
    bolt(m, tips[1], c + spikes[3] * 12.0, "m12glowC", 0.4, 1.1, 4, 23)
    return m


def m12_D(name):
    """Forked boulder: two rock horns with lightning arcing between them."""
    b = Blocks(seed=201)
    b.ball((0, 0, 3.4), (8.8, 7.2, 6.0), body("m12", 7), 0.18)
    b.tube([(-3, 0, 4), (-7.0, 0, 9.6), (-6.4, 0, 14), (-5.4, 0, 18)], [4.6, 3.4, 2.6, 1.3], body("m12", 11))
    b.tube([(3, 0, 4), (7.2, 0, 10.6), (6.6, 0, 16), (5.0, 0, 21.2)], [4.8, 3.6, 2.8, 1.3], body("m12", 12))
    edges(b, "m12")
    b.craters((0, 0, 3), [((1, 0.6, 0.2), 2.1), ((-1, 0.6, 0.15), 2.2), ((0.15, 1, 0.25), 2.5), ((-0.2, -1, 0.3), 2.4), ((0.8, -0.8, 0.2), 1.8)], "m12")
    b.crack((0, 0, 4), [(-0.3, 1, 0.55), (0.05, 1, 0.1), (-0.15, 1, -0.3)], "m12glowC", 0.65)
    b.paint(lambda p: p.z > 12 and (abs(p.z - 15.4) < 0.6 if p.x < 0 else abs(p.z - 17.6) < 0.6), "m12copper")
    b.ball((-5.4, 0, 18.8), 0.9, "m12glow")
    b.ball((5.0, 0, 21.2), 0.9, "m12glow")
    m = Mesh(b.kit, name)
    b.emit(m)
    bolt(m, (-5.4, 0, 18.8), (5.0, 0, 21.0), "m12glowC", 0.6, 1.7, 7, 31)
    bolt(m, (-5.6, 0.8, 11.6), (5.6, -0.8, 13), "m12glow", 0.45, 1.4, 6, 33)
    return m


# ------------------------------------------------------------------ 13 Molten Core
def lava(seed, scale=0.2):
    return lambda x, y, z: "m13hotB" if wobble((x, y, z), scale, seed) > 0.08 else "m13hot"


def veins(b, mat, seed, width=0.07, scale=0.17, only=None):
    b.paint(lambda p: abs(wobble(p, scale, seed)) < width, mat, only)


def sphere_dirs(n):
    """n directions spread evenly over a sphere."""
    out = []
    for i in range(n):
        z = 1 - 2 * (i + 0.5) / n
        a = i * 2.39996
        out.append(V((math.cos(a) * math.sqrt(1 - z * z), math.sin(a) * math.sqrt(1 - z * z), z)))
    return out


def m13_A(name):
    """Molten ball wrapped in broken crust plates that float off it."""
    b = Blocks(seed=211)
    centre = V((0, 0, 9.6))
    b.ball(centre, 7.0, lava(1))
    veins(b, "m13glow", 4, 0.1, 0.2)
    b.ball((0, 0, 1.6), (6.4, 6.4, 3.8), body("m13", 1), 0.12)
    r = random.Random(13)
    dirs = sphere_dirs(15)
    lift = [r.choice((0.5, 0.9, 1.6, 2.1)) for _ in dirs]
    lift[0], lift[3] = 2.4, 1.9
    for n, d in enumerate(dirs):
        if n in (2, 5) or d.z < -0.75:  # one plate is gone
            continue
        c = centre + d * lift[n]

        def test(p, n=n, c=c, d=d):
            q = p - c
            length = q.length
            if not 7.3 <= length <= 9.4:
                return False
            u = q / length
            own = u.dot(d)
            return all(own - u.dot(o) > 0.12 + 0.05 * wobble(p, 0.4, 3) for i, o in enumerate(dirs) if i != n) and own > 0.8
        b.fill(c - V((10,) * 3), c + V((10,) * 3), test, body("m13", 2 + n))
    b.craters(centre, [((0.9, 0.5, 0.1), 1.9), ((-0.8, 0.5, -0.3), 1.8), ((-0.3, -1, 0.4), 2.0), ((0.1, 0.4, 1), 1.7)], "m13", "m13b", lift=False)
    m = Mesh(b.kit, name)
    b.emit(m)
    for p, s in (((9.6, 3, 16.5), 1.7), ((-8, -5, 18), 1.4), ((5, 8.6, 14), 1.1)):
        bit(m, p, s, "m13rim")
    return m


def m13_B(name):
    """A great dripping drop of molten rock, its tip curling over."""
    b = Blocks(seed=221)
    b.ball((0, 0, 7.6), (8.6, 8.6, 8.2), lava(3, 0.16), 0.04)
    b.tube([(0, 0, 10), (0.2, 0, 14.6), (1.6, 0, 18.4), (4, 0, 20.6), (6.4, 0, 19.6)], [7.0, 4.2, 2.4, 1.6, 0.8], lava(4, 0.2))
    crust = lambda p: wobble(p, 0.15, 9) - (p.z - 7) * 0.035
    b.paint(lambda p: crust(p) > 0.06, body("m13", 3))
    b.paint(lambda p: 0.0 < crust(p) <= 0.06, "m13rim")
    b.crater((0, 0, 8), (0.7, 1, 0.1), 2.2, "m13rim", "m13glow")
    b.crater((0, 0, 8), (-1, 0.3, -0.15), 1.9, "m13rim", "m13glow")
    b.crater((0, 0, 8), (0.2, -1, 0.2), 2.3, "m13rim", "m13glow")
    for a, z0, z1 in ((1.35, 15, 4), (2.5, 13, 6.5), (-0.4, 14, 5), (4.3, 16, 6)):
        pts = [V((math.cos(a) * 12, math.sin(a) * 12, z0 + (z1 - z0) * t / 6)) for t in range(7)]
        surf = [b.surface((0, 0, p.z), (p.x, p.y, 0)) for p in pts]
        surf = [p for p in surf if p is not None]
        for u, w in zip(surf, surf[1:]):
            b.paint(lambda p, u=u, w=w: seg(p, u, w)[0] <= 0.9, "m13glow")
        if surf:
            end = surf[-1]
            b.ball(end + V((math.cos(a), math.sin(a), -0.6)) * 0.7, 1.5, "m13hotB")
    # the pool it is sinking into
    b.fill((-11, -11, 0), (11, 11, 1.2), lambda p: p.z < 1.2 and math.hypot(p.x, p.y) < 9.6 + 1.2 * wobble(p, 0.4, 2),
           lambda x, y, z: "m13glow" if 0.1 < wobble((x, y, 0), 0.35, 8) < 0.28 else "m13hot")
    m = Mesh(b.kit, name)
    b.emit(m)
    bit(m, (7.4, 0.4, 16.4), 1.3, "m13hotB", (10, 40, 0))
    bit(m, (8, 0.2, 14.4), 0.9, "m13glow", (30, 10, 20))
    return m


def m13_C(name):
    """Molten ball bursting up out of a broken shell, its shards flaring like petals."""
    b = Blocks(seed=231)
    centre = V((0, 0, 7.0))
    jag = lambda p: 7.0 + 2.6 * abs((math.atan2(p.y, p.x) / TAU * 7 + 0.3 * wobble(p, 0.2, 1)) % 1 - 0.5) * 2

    def shell(p):
        length = (p - centre).length
        return 6.4 <= length <= 8.8 + 0.6 * wobble(p, 0.3, 5) and p.z <= jag(p)
    b.fill((-11, -11, 0), (11, 11, 14), shell, body("m13", 5))
    b.paint(lambda p: p.z > jag(p) - 1.3, "m13rim")
    b.paint(lambda p: (p - centre).length < 7.6 and p.z <= jag(p), lava(5))
    b.craters(centre, [((1, 0.6, -0.15), 1.9), ((-1, 0.4, -0.2), 1.8), ((-0.1, -1, -0.1), 2.0), ((0.1, 1, -0.35), 1.6)], "m13", "m13b")
    for n in range(6):  # shards of the shell, thrown open
        a = TAU * n / 6 + 0.55
        d = V((math.cos(a), math.sin(a), 0))
        high = (16.6, 12.4, 15.2)[n % 3]
        pts = [d * 6.8 + V((0, 0, 6)), d * 9.6 + V((0, 0, 10)), d * 10.6 + V((0, 0, high))]
        b.tube(pts, [2.4, 1.7, 0.5], body("m13", 8 + n))
        b.paint(lambda p, q=pts[2]: (p - q).length < 2.4, "m13rim")
    b.tube([(0, 0, 3), (0.2, 0, 9), (0.4, 0, 12)], [5.0, 2.6, 2.4], lava(6))
    ball = V((0.4, 0, 16.0))
    b.ball(ball, 5.6, lava(7, 0.22))
    b.paint(lambda p: (p - ball).length < 7 and abs(wobble(p, 0.21, 11)) < 0.07, "m13glow", only=("m13hot", "m13hotB"))
    b.paint(lambda p: (p - ball).length < 6.6 and p.z > 18 and wobble(p, 0.2, 14) > 0.18, "m13b", only=("m13hot", "m13hotB"))
    m = Mesh(b.kit, name)
    b.emit(m)
    for p, s, mat in (((7.6, 3, 20), 1.5, "m13a"), ((-8.4, -1, 19), 1.2, "m13a"), ((3, -5, 21.4), 0.9, "m13glow")):
        bit(m, p, s, mat)
    return m


def m13_D(name):
    """Half cooled into black-red columns, half still running."""
    b = Blocks(seed=241)
    split = lambda p: p.x + 2.2 * wobble((0, p.y, p.z), 0.22, 3) - 0.5
    b.ball((0, 0, 6.4), (10.0, 9.2, 8.2), lambda x, y, z: lava(9, 0.17)(x, y, z), 0.05)
    b.paint(lambda p: split(p) < 0, body("m13", 6))
    b.paint(lambda p: abs(split(p)) < 1.3, "m13glow")
    for x, y, h, half in ((-6.4, 1.8, 17.4, 1.7), (-3.4, -1.6, 21.6, 1.8), (-6, -4, 14.4, 1.5), (-1.8, 3.6, 15.6, 1.4), (-8.6, -1.4, 11.6, 1.3)):
        b.box((x, y, h / 2), (half, half, h / 2), body("m13", 7))
        b.box((x, y, h - 0.4), (half, half, 0.8), "m13rim")
    b.craters((-2, 0, 6), [((-1, 0.6, -0.05), 2.2), ((-0.35, 1, 0.0), 2.3), ((-0.4, -1, 0.1), 2.4)], "m13", "m13b")
    veins(b, "m13glow", 15, 0.04, 0.17, only=("m13hot", "m13hotB"))
    b.fill((0, -10, 0), (11.2, 10, 1.3), lambda p: p.x > 1 and p.z < 1.3 and math.hypot(p.x - 3.4, p.y) < 7 + 1.6 * wobble(p, 0.35, 4), lava(12, 0.3))
    for p in ((8.6, 3, 2), (9, -2.4, 3.4)):
        b.ball(p, 1.7, "m13hotB")
    m = Mesh(b.kit, name)
    b.emit(m)
    for p, s, mat in (((6, 1, 17.2), 1.6, "m13hotB"), ((8.4, -2, 16), 1.0, "m13glow"), ((4.5, -3, 18.6), 0.9, "m13hot")):
        bit(m, p, s, mat)
    return m


# ------------------------------------------------------------------ 14 Sky Ruins
def m14_A(name):
    """Round deep-blue boulder with a slab cleaved off, gold seams showing in the break."""
    b = Blocks(seed=251)
    c = V((0, 0, 10.4))
    b.ball(c, (10.0, 9.6, 10.8), body("m14", 1), 0.1)
    b.ball((-4.6, 1, 3), (6, 6.4, 4.6), body("m14", 2), 0.14)
    edges(b, "m14")
    b.craters(c, [((-1, 0.6, 0.1), 2.6), ((-0.2, 1, -0.45), 2.4), ((1, 0.2, -0.45), 2.2), ((-0.3, -1, 0.15), 2.8), ((1, -0.6, 0.2), 2.2), ((-0.75, 0.3, 0.75), 2.0)], "m14")
    cut = V((0.5, 0.66, 0.56)).normalized()
    across = cut.cross(V((0, 0, 1))).normalized()
    up = cut.cross(across)
    depth = lambda p: (p - c).dot(cut) - 6.0 - 0.8 * wobble(p, 0.3, 4)
    b.carve(lambda p: depth(p) > 0)
    b.paint(lambda p: depth(p) > -1.1, lambda x, y, z: "m14gold" if abs(((V((x, y, z)) - c).dot(up) + 1.6 * wobble((x, y, z), 0.2, 6)) % 7.2 - 3.6) < 0.5 else "m14pit")
    b.paint(lambda p: depth(p) > -1.1 and (p - c - cut * 6).length < 1.3, "m14glow")
    band = V((0.3, -0.1, 1)).normalized()
    b.paint(lambda p: abs((p - c).dot(band) + 2.6) < 0.62 and depth(p) <= -1.1, "m14gold")
    b.crack(c, [(-0.75, 0.8, 0.55), (-0.5, 1, 0.15), (-0.65, 0.85, -0.1)], "m14glow", 0.65)
    m = Mesh(b.kit, name)
    b.emit(m)
    for p, s, mat in (((7.6, 6, 18.4), 1.5, "m14a"), ((9.6, 4, 15.4), 1.0, "m14gold"), ((6, 9, 17), 0.9, "m14marble"), ((-9.4, 2, 17.6), 0.8, "m14marble")):
        bit(m, p, s, mat)
    return m


def m14_B(name):
    """Tall leaning shard of blue rock, wound with gold bands."""
    b = Blocks(seed=261)
    b.ball((0, 0, 2.6), (10.0, 9.2, 6.0), body("m14", 3), 0.14)
    b.tube([(-2.2, 0, 3), (0, 0, 10), (2.6, 0, 16), (4.2, 0, 20.6)], [7.6, 5.6, 3.4, 0.8], body("m14", 4))
    b.tube([(4, -1, 3), (8.4, -2, 12)], [4.0, 0.9], body("m14", 5))
    b.tube([(-4, 1.6, 3), (-8.4, 2.4, 10.4)], [3.4, 0.9], body("m14", 6))
    edges(b, "m14")
    b.craters((0, 0, 6), [((1, 0.7, -0.2), 2.3), ((-0.35, 1, 0.15), 2.4), ((-1, 0.2, -0.2), 2.0), ((0.1, -1, 0.25), 2.6), ((0.55, 1, 0.1), 1.6)], "m14")
    b.paint(lambda p: p.z > 5.4 and (abs(p.z - 8.6 - 0.45 * p.x) < 0.62 or abs(p.z - 14.6 + 0.35 * p.x) < 0.62), "m14gold")
    b.crack((0, 0, 8), [(0.1, 1, 0.55), (-0.15, 1, 0.2), (0.1, 1, -0.15)], "m14glow", 0.65)
    b.crack((0, 0, 8), [(-0.2, -1, 0.5), (0.1, -1, 0.1)], "m14glow", 0.65)
    m = Mesh(b.kit, name)
    b.emit(m)
    for p, s, mat in (((-2.4, 2, 19.4), 1.5, "m14a"), ((8.4, 1, 17.6), 1.2, "m14gold"), ((-5.6, -2, 16), 1.0, "m14b"), ((7.6, 3, 20.4), 0.9, "m14marble")):
        bit(m, p, s, mat)
    return m


def m14_C(name):
    """Broken crater bowl: jagged blue peaks round a small shining heart."""
    b = Blocks(seed=271)
    b.ball((0, 0, 4.6), (10.4, 10.0, 8.2), body("m14", 7), 0.1)
    peaks = ((90, 12.0, 6.4), (162, 19.4, 7.2), (234, 15.0, 6.6), (306, 17.4, 6.8), (18, 22.0, 7.4))  # degrees round, height, reach
    for n, (a, high, reach) in enumerate(peaks):
        d = V((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
        b.tube([d * 5.6 + V((0, 0, 6)), d * reach + V((0, 0, (high + 8) / 2)), d * (reach - 0.6) + V((0, 0, high))], [3.8, 2.3, 0.6], body("m14", 8 + n))
    b.carve(lambda p: (p.x / 5.8) ** 2 + (p.y / 5.8) ** 2 + ((p.z - 13.4) / 6.4) ** 2 < 1, "m14pit")
    edges(b, "m14")
    b.craters((0, 0, 4), [((1, 0.6, 0.0), 2.4), ((-0.8, 0.8, -0.05), 2.3), ((0.1, 1, -0.1), 2.5), ((-1, -0.4, 0.1), 2.2), ((0.3, -1, 0.15), 2.6)], "m14")
    for n, (a, high, reach) in enumerate(peaks):
        d = V((math.cos(math.radians(a)), math.sin(math.radians(a)), 0)) * (reach - 0.6)
        b.paint(lambda p, d=d, high=high: (p - d - V((0, 0, high))).length < 2.0, "m14gold")
    b.paint(lambda p: abs(p.z - 8.8 - 0.7 * wobble(p, 0.25, 2)) < 0.6 and math.hypot(p.x, p.y) > 7.6, "m14gold")
    b.tube([(0, 0, 6), (0, 0, 9.4)], 1.4, "m14gold")
    b.ball((0, 0, 10.8), 1.5, "m14glow")
    b.crack((0, 0, 5), [(-0.35, 1, 0.3), (-0.05, 1, 0.0), (-0.3, 1, -0.3)], "m14glow", 0.65)
    m = Mesh(b.kit, name)
    b.emit(m)
    for p, s, mat in (((-3, 5, 17), 1.2, "m14a"), ((2.6, -2, 20), 0.9, "m14gold"), ((9.6, 3, 13), 0.8, "m14marble")):
        bit(m, p, s, mat)
    return m


# ------------------------------------------------------------------ 15 Void Rift
def m15_A(name):
    """Broken standing ring round a dark violet core."""
    b = Blocks(seed=281)
    centre = V((0, 0, 11.4))
    gaps = ((0.55, 0.32), (-1.55, 0.2), (2.35, 0.14))  # angle from the top, half width

    def gap(a):
        return next((n for n, (g, w) in enumerate(gaps) if abs((a - g + math.pi) % TAU - math.pi) < w), None)

    def ring(p):
        q = p - centre
        a = math.atan2(q.x, q.z)
        r = math.hypot(q.x, q.z)
        return math.hypot(r - 8.4, q.y * 0.9) <= 2.3 + 0.8 * wobble(p, 0.3, 2) and gap(a + 0.12 * wobble(p, 0.5, 1)) is None
    b.fill((-12, -4, 0), (12, 4, 23), ring, body("m15", 1))
    b.ball((0, 0, 1.8), (7.6, 6.4, 4.2), body("m15", 2), 0.2)
    b.tube([(0, 0, 3), (0, 0, 9)], [3.2, 2.0], body("m15", 3))
    edges(b, "m15", 0.55, 0.05)
    b.craters((0, 0, 2), [((1, 0.6, 0.15), 1.8), ((-1, 0.5, 0.2), 1.8), ((0.1, -1, 0.3), 1.9), ((0.1, 1, 0.2), 1.6)], "m15")
    b.paint(lambda p: math.hypot(p.x, p.z - 11.4) < 7.1 and abs(p.y) < 0.6 and p.z > 8, "m15glow", only=("m15a", "m15b", "m15rim"))
    b.ball(centre, 4.6, "m15core")
    b.paint(lambda p: (p - centre).length < 5.4 and abs(wobble(p, 0.27, 5)) < 0.022, "m15glow", only=("m15core",))
    m = Mesh(b.kit, name)
    b.emit(m)
    at = lambda a, r: centre + V((math.sin(a) * r, 0, math.cos(a) * r))
    for n, (p, s) in enumerate(((at(0.42, 10.4), 1.8), (at(0.72, 9.4), 1.3), (at(-1.55, 10.2), 1.5), (at(2.35, 8.8), 1.0))):
        bit(m, p + V((0, (-1) ** n * 0.8, 0)), s, "m15rim", (30 + n * 20, 20, n * 35))
    bit(m, at(0.55, 6.6), 0.8, "m15glowB")
    return m


def m15_B(name):
    """A squared-off boulder tipped on its corner, torn open, pieces drifting off."""
    b = Blocks(seed=291)
    turn = rot(y=40, z=16)
    centre = V((-0.6, 0, 10.2))
    half = 6.4
    torn = (turn.transposed() @ V((0.6, 0.55, 0.6))).normalized()  # the missing corner points up and forward
    reach = half * sum(abs(c) for c in torn)
    tear = lambda q: q.dot(torn) - reach + 1.4 * wobble(q, 0.35, 4)  # how deep into the lost corner

    def colour(q):
        if tear(q) > -5.4:
            return "m15glow" if abs(wobble(q, 0.3, 8)) < 0.035 else "m15core"
        if sum(abs(c) > half - 1.5 for c in q) >= 2:
            return "m15rim"
        return "m15a" if wobble(q, 0.2, 2) > -0.04 else "m15b"
    b.shape(centre, turn, half * 1.75, lambda q: max(abs(c) for c in q) <= half + 0.8 * wobble(q, 0.3, 6)
            and q.length <= half * 1.5 and tear(q) <= -3.8, colour)
    b.craters(centre, [((-0.5, 1, 0.0), 1.9), ((-0.3, -1, 0.2), 2.0), ((0.3, 1, -0.55), 1.6), ((-1, 0.2, 0.3), 1.7)], "m15", lift=False)
    b.ball((0, 0, 0.6), (6.6, 7.0, 2.6), body("m15", 4), 0.3)
    b.crack(centre, [(-0.2, 1, 0.5), (0.05, 1, 0.1), (-0.25, 1, -0.2), (0.0, 1, -0.5)], "m15glow", 0.65)
    m = Mesh(b.kit, name)
    b.emit(m)
    off = V((0.62, 0.2, 0.76)).normalized()
    for n, (d, s, side) in enumerate(((10.6, 3.2, (0, 0, 0)), (13.0, 2.2, (-2.4, 1.4, 0.8)), (12.8, 1.5, (2.0, -1.6, -1.8)), (14.6, 1.2, (-0.6, -0.4, 0)))):
        p = centre + off * d + V(side)
        p.z = min(p.z, 21)
        m.box((s, s, s), p, ("m15a", "m15b", "m15rim", "m15a")[n], 1.25, turn @ rot(n * 14, n * 9, 0))
    bit(m, centre + off * 8.2 + V((1.6, -1.4, 0.4)), 0.9, "m15glowB")
    return m


def m15_C(name):
    """Corkscrew rock, twisted by the void, with a thin crack winding up it."""
    b = Blocks(seed=301)
    b.ball((0, 0, 2.6), (9.4, 9.4, 6.0), body("m15", 5), 0.14)
    steps = 9
    for n in range(steps):  # lumps that climb and turn, getting smaller
        t = n / (steps - 1)
        a = t * TAU * 1.55
        swing = 4.2 - 2.4 * t
        b.ball((math.cos(a) * swing, math.sin(a) * swing, 4.6 + 14.4 * t), (6.6 - 4.2 * t, 6.6 - 4.2 * t, 4.4 - 2.2 * t), body("m15", 6 + n), 0.1)
    edges(b, "m15", 0.55, 0.05)
    b.craters((0, 0, 4), [((1, 0.6, 0.0), 2.1), ((-1, 0.6, -0.05), 2.2), ((0.1, 1, -0.1), 2.0), ((-0.3, -1, 0.05), 2.3), ((1, -0.6, 0.0), 1.8)], "m15")
    b.paint(lambda p: 4.5 < p.z < 18.5 and abs((p.z * 0.105 - math.atan2(p.y, p.x) / TAU) % 1 - 0.5) < 0.026,
            "m15glow", only=("m15a", "m15b", "m15rim"))
    m = Mesh(b.kit, name)
    b.emit(m)
    for n, (p, size) in enumerate((((5.4, -1.6, 17.2), 1.7), ((0.6, 5.0, 20.0), 1.3), ((-4.6, -0.6, 20.6), 1.0))):
        bit(m, p, size, ("m15a", "m15rim", "m15a")[n], (n * 30, 25, n * 50))
    for p, size in (((4.6, -3, 20), 0.7), ((-6.6, 3, 16.6), 0.6)):
        bit(m, p, size, "m15glowB")
    return m


def m15_D(name):
    """A staring eye of stone on a twisted stalk."""
    b = Blocks(seed=311)
    b.ball((0, 0, 1.4), (7.8, 7.2, 4.6), body("m15", 7), 0.2)
    b.tube([(-1.4, 0, 3), (1.2, 0, 6), (0, 0, 9)], [4.0, 2.8, 3.0], body("m15", 8))
    c = V((0, 0, 13))
    R, h = 12.2, 5.6  # the lens is where two circles overlap
    lens = lambda x, z: max(math.hypot(x, z - h), math.hypot(x, z + h))

    def inside(p):
        q = p - c
        d = lens(q.x, q.z)
        return d <= R and abs(q.y) <= 4.6 - max(0, abs(q.x) - 5) * 0.55
    b.fill((-12, -5, 6), (12, 5, 20), inside, body("m15", 3))
    for x, z, dx, dz in ((0, 19.2, 0, 2.8), (-4.6, 18, -1.4, 3.0), (4.6, 18, 1.4, 3.0), (-8.6, 15.4, -2.2, 2.2), (8.6, 15.4, 2.2, 2.2), (10.2, 13, 1.4, 0.2), (-10.2, 13, -1.4, 0.2)):
        b.tube([(x, 0, z - 0.8), (x + dx * 0.7, 0, z + dz * 0.85)], [1.4, 0.45], body("m15", 9))
    edges(b, "m15", 0.55, 0.05)
    b.craters((0, 0, 2), [((1, 0.6, 0.2), 1.8), ((-1, 0.6, 0.2), 1.9), ((0.2, -1, 0.35), 2.0)], "m15")
    for s in (-1, 1):  # the eye on both sides: lilac lids, a dark iris, a thin burning slit
        face = lambda p, s=s: p.y * s > 0.5 and abs(p.z - 13) < 6.6
        b.carve(lambda p: face(p) and abs(p.y) > 3.2 and lens(p.x, p.z - 13) < R - 1.9)
        b.paint(lambda p: face(p) and R - 2.6 < lens(p.x, p.z - 13) <= R - 1.0, "m15rim")
        b.paint(lambda p: face(p) and lens(p.x, p.z - 13) <= R - 2.6, "m15core")
        b.paint(lambda p: face(p) and 3.0 <= math.hypot(p.x, p.z - 13) <= 4.2 and lens(p.x, p.z - 13) <= R - 2.6 and abs(p.x) < 3.3, "m15glow")
        b.paint(lambda p: face(p) and abs(p.x) < 0.7 and abs(p.z - 13) < 2.4, "m15glow")
        b.paint(lambda p: face(p) and math.hypot(p.x - 2.0, p.z - 15) < 1.0, "m15glowB")  # glint
    m = Mesh(b.kit, name)
    b.emit(m)
    for p, s in (((8.6, 2, 7.6), 1.4), ((-9, -1, 8.4), 1.0), ((7.4, -2, 20.6), 0.9)):
        bit(m, p, s, "m15rim")
    return m


# ------------------------------------------------------------------ 16 Starfall Expanse
def star(b, c, turn, outer, inner, deep, mat, core=None):
    """A five point star standing in its own XZ plane, thickest in the middle."""
    def test(q):
        r = math.hypot(q.x, q.z)
        edge = star_radius(q.x, q.z, outer, inner)
        return r <= edge and abs(q.y) <= max(b.c * 0.55, deep * (1 - 0.62 * r / outer))
    b.shape(c, turn, outer + 2, test, mat)


def m16_A(name):
    """A fallen star standing on two points, its light trail still burning."""
    b = Blocks(seed=321)
    c = V((0, 0, 11.0))
    turn = rot(x=6, y=-5)

    def colour(q):
        r = math.hypot(q.x, q.z)
        edge = star_radius(q.x, q.z, 11.4, 4.7)
        if r > edge - 2.3:
            return "m16star"
        if r < 3.4:
            return "m16glow"
        return "m16a" if wobble(q, 0.2, 2) > -0.04 else "m16b"
    star(b, c, turn, 11.4, 4.7, 4.8, colour)
    for side in (-1, 1):  # a rock at each foot, open between them
        b.ball((side * 6.6, -0.4, 0.4), (3.4, 4.4, 2.8), body("m16", 1), 0.25)
    b.craters(c, [((0.75, 1, 0.05), 1.6), ((-0.7, 1, -0.3), 1.5), ((0.25, -1, 0.45), 1.8), ((-0.6, -1, -0.4), 1.6)], "m16", "m16b", lift=False)
    m = Mesh(b.kit, name)
    b.emit(m)
    f = Blocks(1.0, 322)
    for dx, dz, fat, mat in ((0.0, 0.0, 1.9, "m16trail"), (-2.4, -2.0, 1.0, "m16white"), (2.2, -2.8, 0.8, "m16trail")):
        f.tube([(dx, -3, 13 + dz), (dx + 0.6, -8, 16.8 + dz), (dx + 1.2, -12.6, 19.4 + dz)], [fat, fat * 0.7, 0.4], mat)
    f.emit(m)
    for p, s in (((2.4, -14.6, 20.6), 1.2), ((-2.6, -13, 17.2), 0.9), ((4, -11, 18.6), 0.8)):
        bit(m, p, s, "m16glow")
    return m


def m16_B(name):
    """Crescent moon rock cradling a small star."""
    b = Blocks(seed=331)
    c = V((0, 0, 10.6))
    hollow = V((5.0, 0, 3.4))

    def crescent(p):
        q = p - c
        outer = math.hypot(q.x, q.z)
        inner = math.hypot(q.x - hollow.x, q.z - hollow.z)
        if outer > 11 or inner < 8.2:
            return False
        return abs(q.y) <= min(4.4, 1.0 + min(11 - outer, inner - 8.2) * 1.5) + 0.5 * wobble(p, 0.3, 3)
    b.fill((-12, -5, 0), (12, 5, 23), crescent, body("m16", 3))
    inner = lambda p: math.hypot(p.x - hollow.x, p.z - c.z - hollow.z)
    b.paint(lambda p: inner(p) < 9.5, "m16rim")
    b.paint(lambda p: inner(p) < 9.5 and abs(p.y) < 0.7, "m16glow")
    b.craters((-3, 0, 8), [((-1, 0.75, 0.3), 2.0), ((-0.25, 1, -0.6), 1.9), ((-0.9, 0.75, -0.4), 1.5), ((-0.8, -1, 0.1), 2.0), ((0.1, -1, -0.55), 1.9)], "m16", "m16b", lift=False)
    b.ball((0.6, 0, 0.8), (7.2, 6.2, 2.8), body("m16", 4), 0.3)
    m = Mesh(b.kit, name)
    b.emit(m)
    f = Blocks(0.9, 332)
    s = V((4.6, 0, 13.4))
    star(f, s, rot(y=14), 5.0, 2.3, 2.4, lambda q: "m16glowY" if math.hypot(q.x, q.z) < 1.8 else "m16star")
    f.tube([(s.x - 0.4, 0, s.z - 2.6), (1.8, 0, 8.4)], 0.6, "m16trail")
    f.emit(m)
    for p, size, mat in (((8.6, 0.6, 5.4), 1.0, "m16white"), ((10, -0.4, 20), 0.9, "m16glow"), ((1.4, 1, 18), 0.7, "m16glowY")):
        bit(m, p, size, mat)
    return m


def m16_C(name):
    """A comet standing on its tail: streams of light under a heavy rock head."""
    b = Blocks(seed=341)
    head = V((0.6, 0, 15.4))
    b.ball(head, (7.0, 6.8, 6.4), body("m16", 5), 0.12)
    b.craters(head, [((1, 0.7, 0.15), 2.1), ((-0.9, 0.8, 0.3), 2.2), ((-0.4, -1, 0.15), 2.3), ((0.9, -0.6, 0.45), 1.8), ((0, 0.6, 1), 1.6)], "m16", "m16b")
    b.crack(head, [(-0.3, 1, 0.55), (0.05, 1, 0.05), (-0.25, 1, -0.4)], "m16glow")
    b.tube([(-0.5, 0, 0), (0, 0, 5), (0.5, 0, 10)], [3.4, 1.6, 3.0], body("m16", 6))
    n_tails = 6
    for n in range(n_tails):
        a = TAU * n / n_tails + 0.3
        far = 9.6 if n % 2 else 8.2
        mat = ("m16trail", "m16white", "m16trail")[n % 3]
        b.tube([(math.cos(a) * 4.8, math.sin(a) * 4.8, 12.6), (math.cos(a + 0.45) * 4.6, math.sin(a + 0.45) * 4.6, 6.4), (math.cos(a + 0.95) * far, math.sin(a + 0.95) * far, 1)],
               [1.6, 0.9, 0.6], mat)
        b.fill((-11, -11, 0), (11, 11, 1.4), lambda p, e=V((math.cos(a + 0.95) * far, math.sin(a + 0.95) * far, 0.6)): (p - e).length < 1.6, "m16glow" if n % 2 else "m16trail")
    m = Mesh(b.kit, name)
    b.emit(m)
    for p, s, mat in (((-8.8, 1, 17.6), 1.2, "m16white"), ((8.6, -2, 8.6), 1.0, "m16glow"), ((-6.6, -4, 8), 0.8, "m16trail")):
        bit(m, p, s, mat)
    return m


def m16_D(name):
    """A lumpy meteor bristling with small stars."""
    b = Blocks(seed=351)
    b.ball((-1.4, 0, 4.6), (8.4, 7.8, 7.4), body("m16", 7), 0.18)
    b.ball((4.6, 1, 2.8), (5.4, 5.6, 5.0), body("m16", 8), 0.18)
    b.ball((0.6, -1, 10.4), (4.8, 4.8, 4.4), body("m16", 9), 0.2)
    c = V((0, 0, 6))
    b.craters(c, [((1, 0.7, -0.05), 2.2), ((-1, 0.6, 0.0), 2.3), ((0.1, 1, 0.35), 2.1), ((-0.2, -1, 0.2), 2.5), ((-0.6, 0.7, 0.8), 1.7)], "m16", "m16b")
    m = Mesh(b.kit, name)
    b.emit(m)
    f = Blocks(0.8, 352)
    for centre, outer, turn, mat in (((0.6, -0.6, 18.2), 4.4, rot(y=12, z=10), "m16star"), ((-8.2, 2, 11.4), 3.7, rot(y=-38, z=38), "m16trail"),
                                     ((8.2, 1.6, 9.8), 3.4, rot(y=34, z=-40), "m16star"), ((1.6, 8, 6.4), 2.9, rot(y=-10, x=-16), "m16white"),
                                     ((-3, -7.6, 9.6), 3.0, rot(y=20, x=14, z=-20), "m16star")):
        centre = V(centre)
        f.tube([centre.lerp(c, 0.5), centre], 0.8, "m16rim")
        star(f, centre, turn, outer, outer * 0.46, outer * 0.4,
             lambda q, mat=mat, outer=outer: "m16glowY" if math.hypot(q.x, q.z) < outer * 0.34 else mat)
    f.emit(m)
    return m


# ------------------------------------------------------------------ 17 Cosmic Nebula
def swirl(c, seed=0, names=("m17pink", "m17violet", "m17cyan"), wide=2.4):
    c = V(c)

    def paint(x, y, z):
        q = V((x, y, z)) - c
        a = math.atan2(q.y, q.x)
        t = (q.z + 2.6 * math.sin(a * 2 + q.z * 0.3 + seed) + 3.2 * wobble(q, 0.17, seed)) / wide
        return names[int(t + 60) % len(names)]
    return paint


def m17_A(name):
    """A small ringed planet with swirling bands, sunk in a crater."""
    b = Blocks(seed=361)
    c = V((0, 0, 12.0))
    b.ball(c, 7.6, swirl(c, 1))
    b.craters(c, [((0.8, 1, 0.25), 1.9), ((-1, 0.2, -0.3), 1.8), ((-0.2, -1, 0.4), 2.0)], "m17", "m17b", lift=False)
    b.paint(lambda p: (p - c).length > 5.5 and p.z > c.z + 6.0 + wobble(p, 0.4, 2), "m17glow")
    b.ball((0, 0, 1.0), (8.6, 8.6, 3.8), body("m17", 1), 0.18)
    b.tube([(0, 0, 2), (0, 0, 6)], [4.6, 3.6], body("m17", 8))
    b.carve(lambda p: (p - c).length < 8.4 and (p - c).length > 7.7 and p.z < 6.4)
    b.craters((0, 0, 1), [((1, 0.6, 0.35), 2.0), ((-1, 0.7, 0.3), 1.9), ((0.1, 1, 0.3), 1.8), ((-0.3, -1, 0.35), 2.0), ((1, -0.6, 0.35), 1.7)], "m17", "m17b")
    m = Mesh(b.kit, name)
    b.emit(m)
    f = Blocks(1.0, 362)

    def ring(q):
        r = math.hypot(q.x, q.y)
        return 9.6 <= r <= 13 and abs(q.z) <= 0.55

    f.shape(c, rot(x=-12, y=26), 14, ring, lambda q: "m17glow" if 10.8 <= math.hypot(q.x, q.y) < 11.8 else "m17rim" if math.hypot(q.x, q.y) >= 11.8 else "m17cyan")
    f.emit(m)
    for p, s, mat in (((-8.6, 3, 18.6), 1.3, "m17pink"), ((7, -5, 19), 0.9, "m17glow")):
        bit(m, p, s, mat)
    return m


def m17_B(name):
    """A spiral galaxy tipped up in a cradle of rock claws."""
    b = Blocks(seed=371)
    b.ball((0, -1, 1.6), (8.6, 8.4, 4.8), body("m17", 2), 0.18)
    c = V((0, 0, 12.4))
    turn = rot(x=-58, y=-8)  # the face looks forward and up
    b.craters((0, -1, 2), [((1, 0.6, 0.25), 2.0), ((-1, 0.6, 0.25), 2.0), ((0.05, 1, 0.3), 2.0), ((-0.4, -1, 0.35), 2.0)], "m17", "m17b")
    for foot, mid, tip in (((-4.5, -2, 3), (-10, -0.5, 8), (-9.4, 1.4, 13.4)), ((4.5, -2, 3), (10, -0.5, 8), (9.4, 1.4, 13.4)), ((0, -4, 3), (0, -8.6, 9), (0, -7.4, 16))):
        b.tube([foot, mid, tip], [2.6, 1.7, 0.8], body("m17", 3))
        b.ball(tip, 1.2, "m17rim")
    b.tube([(0, -1, 3), (0, -1, 11)], [3.2, 2.0], body("m17", 4))
    m = Mesh(b.kit, name)
    b.emit(m)
    f = Blocks(1.0, 372)

    def arm(q):
        r = math.hypot(q.x, q.y)
        return math.cos(2 * (math.atan2(q.y, q.x) - r * 0.42))

    def disc(q):
        r = math.hypot(q.x, q.y)
        if r > 10.8:
            return False
        if abs(q.z) > max(0.55, 2.9 - r * 0.55):
            return False
        return r < 4.4 or arm(q) > -0.2 + (r - 4.4) * 0.07

    def colour(q):
        r = math.hypot(q.x, q.y)
        if r < 2.7:
            return "m17glow"
        if arm(q) > 0.9 and r < 9:
            return "m17glow"
        return "m17pink" if r < 5.6 else "m17violet" if r < 8.4 else "m17cyan"
    f.shape(c, turn, 12.5, disc, colour)
    f.emit(m)
    for x, y, z, s in ((-10.4, 3, 6.5, 0.9), (8, 5, 18.6, 1.2), (-7, -3, 20, 0.8), (3, 8.4, 9, 0.7)):
        bit(m, (x, y, z), s, "m17glow" if s < 1 else "m17cyan")
    return m


def m17_C(name):
    """A planet with a slice torn out, showing its burning heart."""
    b = Blocks(seed=381)
    c = V((0, 0, 9.4))
    b.ball(c, (9.4, 9.0, 9.4), swirl(c, 4, ("m17violet", "m17pink", "m17violet", "m17cyan"), 2.6), 0.03)
    wedge = lambda p: 0.18 < math.atan2(p.z - c.z, p.x - c.x) < 1.48
    layer = lambda x, y, z: "m17glow" if (V((x, y, z)) - c).length < 4.2 else "m17pink" if (V((x, y, z)) - c).length < 6.0 else "m17violet" if (V((x, y, z)) - c).length < 7.6 else "m17b"
    b.craters(c, [((-1, 0.6, 0.15), 2.3), ((0.5, 1, -0.45), 2.1), ((-0.5, 0.8, 0.75), 1.8), ((-0.2, -1, 0.1), 2.4), ((1, -0.3, -0.4), 1.9)], "m17", "m17b", lift=False)
    b.carve(wedge, layer)
    b.ball(c, 3.6, "m17glow")
    b.ball((0, 0, 0.8), (8.4, 8.4, 3.2), body("m17", 5), 0.3)
    m = Mesh(b.kit, name)
    b.emit(m)
    f = Blocks(1.0, 382)
    at = V((7.4, 1, 18.2))
    f.shape(at, rot(y=24, z=12), 8, lambda q: q.x >= -2.4 and q.z >= -2.4 and V((q.x + 2.4, q.y, q.z + 2.4)).length <= 6.0,
            lambda q: "m17pink" if V((q.x + 2.4, q.y, q.z + 2.4)).length > 4.6 else "m17violet" if V((q.x + 2.4, q.y, q.z + 2.4)).length > 2.4 else "m17glow")
    f.emit(m)
    for x, y, z, s, mat in ((3, 3, 20.4, 1.1, "m17glow"), (9.6, -2, 12.6, 1.4, "m17violet"), (6, -1, 13.8, 0.8, "m17glow")):
        bit(m, (x, y, z), s, mat)
    return m


def m17_D(name):
    """A planet circled by moons on two orbit tracks."""
    b = Blocks(seed=391)
    c = V((0, 0, 11))
    b.ball((0, 0, 1.4), (8.0, 8.0, 4.4), body("m17", 6), 0.2)
    b.craters((0, 0, 2), [((1, 0.6, 0.3), 1.8), ((-1, 0.7, 0.3), 1.8), ((0.1, -1, 0.35), 2.0), ((0.2, 1, 0.3), 1.7)], "m17", "m17b")
    b.tube([(0, 0, 3), (0, 0, 8)], [3.4, 2.2], body("m17", 7))
    b.ball(c, 5.4, swirl(c, 7, ("m17cyan", "m17violet", "m17pink"), 2.0))
    b.paint(lambda p: (p - c).length < 6.5 and abs(p.z - c.z - 1.2 * math.sin(math.atan2(p.y, p.x) * 2)) < 0.7, "m17glow")
    m = Mesh(b.kit, name)
    b.emit(m)
    f = Blocks(0.9, 392)
    tracks = ((rot(y=34, x=12), "m17rim"), (rot(y=-52, x=-14), "m17cyan"))
    for turn, mat in tracks:
        f.shape(c, turn, 12, lambda q: math.hypot(math.hypot(q.x, q.y) - 9.6, q.z) <= 0.75, mat)
    for track, a, r, mat in ((0, 0.35, 3.3, "m17pink"), (0, 3.5, 2.6, "m17cyan"), (1, 2.75, 3.0, "m17violet"), (1, -0.45, 2.0, "m17glow")):
        p = c + tracks[track][0] @ V((math.cos(a) * 9.6, math.sin(a) * 9.6, 0))
        f.ball(p, r, mat)
        if r > 2.1:
            f.hole(p + V((0.4, 1.1, 0.5)) * r * 0.75, r * 0.55, "m17b")
    f.emit(m)
    for x, y, z, s in ((-2, 1, 20.4, 0.9), (3.4, -3, 19, 0.7)):
        bit(m, (x, y, z), s, "m17glow")
    return m


# ------------------------------------------------------------------ rubble
def rubble(tag, name, kit):
    """Four small rocks within 6 studs, each carrying a bit of its stage."""
    m = Mesh(kit, name)
    r = random.Random(zlib.crc32(name.encode()))
    spots = ((-2.6, 1.8, 1.9), (2.8, 2.2, 1.35), (1.4, -2.8, 1.65), (-2.4, -2.6, 1.05))
    for n, (x, y, size) in enumerate(spots):
        v = Vox(n + 2)
        cell = 0.5
        rx = size / cell
        v.ellipsoid((0, 0, 0.4), (rx, rx * r.uniform(0.75, 1.1), 2.9), lambda i, j, k: tag + ("b" if tag + "b" in EXTRA and (i + j * 2 + k) % 5 == 0 else "a"), 0.45)
        v.cut(lambda i, j, k: k < 0 or k > 2)
        v.paint(lambda i, j, k: k == 2 and wobble((i, j, k), 0.5, n) > 0.12, tag + "rim")
        v.emit(m, cell, (x, y, cell / 2), tile=1.0, floor=0)
    return m


def chips(m, items):
    """items: [(x, y, z, size, mat)]"""
    for n, (x, y, z, s, mat) in enumerate(items):
        m.box((s, s, s), (x, y, z), mat, 2, rot(10 + n * 17, n * 23, n * 41))


RUBBLE = {
    10: [(-2.6, 1.8, 1.55, 0.7, "m10stem"), (-2.6, 1.8, 1.7, 0.4, "m10stem"), (1.4, -2.8, 1.15, 0.6, "m10glow"), (4, -0.4, 0.45, 0.9, "m10capB")],
    11: [(-2.6, 1.8, 1.55, 0.7, "m11coral"), (-2.1, 1.6, 1.8, 0.45, "m11coralB"), (1.4, -2.8, 1.35, 0.65, "m11glow"), (4, -0.4, 0.45, 0.9, "m11shell"), (0, 4.2, 0.35, 0.7, "m11coral")],
    12: [(-2.6, 1.8, 1.55, 0.6, "m12copper"), (2.8, 2.2, 1.3, 0.55, "m12glow"), (1.4, -2.8, 1.4, 0.8, "m12copper"), (4, -0.4, 0.4, 0.6, "m12plateB")],
    13: [(-2.6, 1.8, 1.55, 0.7, "m13glow"), (2.8, 2.2, 1.2, 0.8, "m13hotB"), (1.4, -2.8, 1.4, 0.7, "m13hot"), (4, -0.4, 0.4, 0.8, "m13hot")],
    14: [(-2.6, 1.8, 1.55, 0.7, "m14gold"), (2.8, 2.2, 1.25, 0.5, "m14gold"), (1.4, -2.8, 1.35, 0.55, "m14glow"), (4, -0.4, 0.45, 0.8, "m14marble")],
    15: [(-2.6, 1.8, 1.55, 0.7, "m15glow"), (2.8, 2.2, 1.3, 0.8, "m15core"), (1.4, -2.8, 1.45, 0.7, "m15rim"), (4, -0.4, 0.4, 0.8, "m15core")],
    16: [(-2.6, 1.8, 1.6, 0.8, "m16star"), (2.8, 2.2, 1.25, 0.55, "m16glow"), (1.4, -2.8, 1.45, 0.7, "m16trail"), (4, -0.4, 0.4, 0.8, "m16white")],
    17: [(-2.6, 1.8, 1.55, 0.75, "m17pink"), (2.8, 2.2, 1.2, 0.55, "m17glow"), (1.4, -2.8, 1.4, 0.7, "m17cyan"), (4, -0.4, 0.4, 0.8, "m17violet")],
}


# ------------------------------------------------------------------ boss
def boss(kit):
    """A giant meteor with a fierce dino skull breaking out of the front."""
    rockv = Blocks(1.3, 401)
    mid = V((0, -2.5, 11))
    rockv.ball(mid, (12.2, 10.8, 12.4), two("bossA", "bossB", 1, 0.13), 0.09)
    for p, r in (((-8.6, -3, 3.4), 4.4), ((8.8, -2, 3.0), 4.2), ((0, -9, 3.2), 4.4)):
        rockv.ball(p, r, two("bossA", "bossB", 2, 0.15), 0.18)
    for d, size in (((1, 0.1, 0.05), 3.2), ((-1, 0.15, 0.25), 3.4), ((0.55, -1, 0.15), 3.2), ((-0.6, -1, 0.4), 3.0), ((0.05, -1, -0.2), 2.6), ((1, -0.55, 0.6), 2.4), ((-1, -0.6, -0.15), 2.3)):
        rockv.crater(mid, d, size, "bossRim", "bossB")
    for path in (((0.8, 0.6, 0.5), (1, 0.15, 0.3), (1, -0.25, -0.1), (1, -0.5, -0.35)), ((-0.8, 0.6, 0.45), (-1, 0.2, 0.05), (-1, -0.2, 0.0), (-1, -0.4, -0.4)),
                 ((0.55, 0.85, -0.25), (0.8, 0.6, -0.45), (0.75, 0.3, -0.65)), ((-0.55, 0.85, -0.2), (-0.75, 0.6, -0.5), (-0.55, 0.45, -0.7)),
                 ((0.35, 0.1, 1), (0.5, -0.4, 0.8), (0.35, -0.8, 0.5), (0.5, -1, 0.05)), ((-0.3, 0.2, 1), (-0.55, -0.35, 0.75), (-0.4, -0.85, 0.35), (-0.15, -1, -0.1)),
                 ((1, -0.3, 0.45), (0.8, -0.75, 0.35)), ((-1, -0.3, 0.5), (-0.85, -0.7, 0.2))):
        rockv.crack(mid, path, "bossFire", 0.85)
    rockv.carve(lambda p: p.y > 4.5 and (p.x / 8.4) ** 2 + ((p.z - 14) / 8.6) ** 2 < 1, "bossMaw")  # the hole it breaks out of
    body_mesh = Mesh(kit, "Boss_Rock")
    rockv.emit(body_mesh)

    h = Blocks(1.0, 402)
    bone = lambda x, y, z: "bossBoneD" if wobble((x, y, z), 0.2, 5) < -0.16 else "bossBone"
    h.ball((0, 4, 17.6), (7.6, 6.6, 5.4), bone)  # cranium
    h.box((0, 10, 15.4), (4.8, 6.0, 2.4), bone, round_=1.8)  # upper jaw
    h.box((0, 9.4, 17.8), (2.0, 5.6, 1.2), bone, rot(x=-12), 0.8)  # ridge of the snout
    for s in (-1, 1):
        h.ball((s * 6.2, 5.6, 14.4), (2.2, 3.0, 2.4), "bossBoneD")  # cheek
        h.hole((s * 4.7, 9.6, 18.6), 2.7, "bossMaw")  # eye socket
        h.fill((s * 4.5 - 2.4, 7, 16.5), (s * 4.5 + 2.4, 10, 21), lambda p, s=s: 2.0 <= p.x * s <= 6.4 and 7.4 <= p.y <= 9.6
               and 0 <= p.z - (17.2 + (p.x * s - 2) * 0.45) <= 1.7, "bossEye")
        h.tube([(s * 1.6, 11.6, 19.4), (s * 4.8, 10.4, 21.4), (s * 7.8, 7, 22.6)], [1.2, 1.55, 1.1], "bossBoneD")  # angry brow
        h.hole((s * 1.6, 16.0, 16.8), 0.75, "bossMaw")
    for y in (8.0, 10.6, 13.2):  # spines down the snout
        h.tube([(0, y, 18.4), (0, y - 1.2, 20.8 - (y - 8) * 0.12)], [1.0, 0.45], "bossHornB")
    # lower jaw, hanging open
    h.box((0, 8.6, 3.9), (4.4, 5.2, 1.3), "bossBoneD", rot(x=-8), 1.0)
    for s in (-1, 1):
        h.tube([(s * 5.6, 4, 12.8), (s * 4.6, 4.4, 4.6)], [1.8, 1.5], "bossBoneD")
    h.fill((-5, 0, 6), (5, 8, 13), lambda p: (p.x / 4.6) ** 2 + ((p.z - 8.6) / 4.6) ** 2 < 1 and 2.5 < p.y < 6.4, "bossMaw")
    h.fill((-4, 4, 7), (4, 8, 12), lambda p: (p.x / 3.2) ** 2 + ((p.z - 9.0) / 2.8) ** 2 < 1 and 6.0 < p.y < 7.2, "bossFire")
    h.box((0, 9.4, 5.4), (1.6, 3.6, 0.5), "bossHornB", rot(x=-9))  # tongue
    skull_mesh = Mesh(kit, "Boss_Skull")
    h.emit(skull_mesh)
    t = Blocks(0.75, 403)
    for s in (-1, 1):
        for x, y, long, fat in ((4.1, 8.6, 2.4, 1.0), (4.1, 11.2, 2.8, 1.05), (3.8, 14.0, 4.8, 1.3)):  # upper teeth, big fangs in front
            t.tube([(s * x, y, 13.4), (s * x, y + 0.3, 13.4 - long)], [fat, 0.3], "bossBone")
        for x, y, long, fat in ((3.7, 8.4, 2.0, 0.9), (3.7, 10.6, 2.4, 0.95), (3.3, 12.9, 3.6, 1.15)):
            t.tube([(s * x, y, 5.0), (s * x, y + 0.2, 5.0 + long)], [fat, 0.3], "bossBone")
        t.tube([(s * 1.3, 15.3, 13.4), (s * 1.3, 15.5, 11.4)], [0.8, 0.3], "bossBone")
        t.tube([(s * 1.1, 13.4, 4.8), (s * 1.1, 13.6, 6.4)], [0.75, 0.3], "bossBone")
    t.emit(skull_mesh)

    horns = Blocks(1.15, 404)
    band = lambda z0: lambda x, y, z: "bossHornB" if int((z - z0) / 2.3) % 2 else "bossHorn"
    for s in (-1, 1):  # great curved horns
        pts = [(s * 6.4, 3, 20), (s * 11.6, 3.4, 20.6), (s * 14.8, 4.6, 23.6), (s * 14.2, 6, 27), (s * 11.4, 7.4, 29.4)]
        horns.tube(pts, [3.0, 2.5, 1.9, 1.3, 0.55], lambda x, y, z: "bossHornB" if int((abs(x) + z) / 3.1) % 2 else "bossHorn")
        horns.ball((s * 11.0, 7.6, 29.3), 0.85, "bossFire")
        horns.tube([(s * 7.6, 4, 13), (s * 11.6, 6.6, 11.6), (s * 12.4, 10, 12.6)], [1.9, 1.2, 0.4], "bossBoneD")  # jaw tusks
    for root, tip, fat in (((0, -4, 21), (0, -6.4, 29.2), 2.9), ((-4.6, -6, 20), (-7, -9.4, 27), 2.4), ((4.6, -6, 20), (7, -9.4, 27), 2.4),
                           ((-8.6, -4, 17), (-13, -6.4, 22.6), 2.1), ((8.6, -4, 17), (13, -6.4, 22.6), 2.1), ((0, -10, 14), (0, -15.4, 18.6), 2.2),
                           ((-10, -5, 8), (-14.6, -7, 11), 1.7), ((10, -5, 8), (14.6, -7, 11), 1.7), ((0, 0.4, 22), (0, 1.6, 27.4), 1.8)):
        horns.tube([root, V(root).lerp(V(tip), 0.55), tip], [fat, fat * 0.66, 0.5], band(V(root).z))
        horns.ball(tip, 0.75, "bossFire")
    # slabs of crust thrown outwards where the skull broke through
    for n, a in enumerate((-2.55, -1.95, -1.25, 1.25, 1.95, 2.55)):  # angle from the top, seen from the front
        d = V((math.sin(a), 0, math.cos(a)))
        root = V((0, 4.6, 14)) + V((d.x * 8.8, 0, d.z * 9.2))
        tip = root + V((d.x * 3.4, 4.0 + (n % 2), d.z * 2.6))
        horns.tube([root, tip], [2.4, 0.6], two("bossA", "bossRim", 9, 0.3, -0.1))
    horn_mesh = Mesh(kit, "Boss_Horns")
    horns.emit(horn_mesh)
    for n, (p, s) in enumerate((((-13, 9, 19), 1.5), ((13.4, 8, 17.4), 1.2), ((-5, -9, 28), 1.0), ((5.4, -8, 29), 0.9), ((11, 1, 27), 0.8), ((-10, 2, 28.4), 0.9))):
        bit(horn_mesh, p, s, "bossFire" if n % 2 else "bossRim", (n * 31, n * 17, 20))
    return {"Rock": body_mesh, "Skull": skull_mesh, "Horns": horn_mesh}


# ------------------------------------------------------------------ build
STAGES = {
    10: [("A", m10_A), ("B", m10_B), ("C", m10_C)],
    11: [("A", m11_A), ("B", m11_B), ("C", m11_C), ("D", m11_D)],
    12: [("A", m12_A), ("B", m12_B), ("C", m12_C), ("D", m12_D)],
    13: [("A", m13_A), ("B", m13_B), ("C", m13_C), ("D", m13_D)],
    14: [("A", m14_A), ("B", m14_B), ("C", m14_C)],
    15: [("A", m15_A), ("B", m15_B), ("C", m15_C), ("D", m15_D)],
    16: [("A", m16_A), ("B", m16_B), ("C", m16_C), ("D", m16_D)],
    17: [("A", m17_A), ("B", m17_B), ("C", m17_C), ("D", m17_D)],
}


def measure(meshes):
    """(widest reach below 6 studs, reach at the foot, top, share of the surface that glows, triangles)"""
    low = foot = top = lit = total = tris = 0.0
    for m in meshes:
        for key, (verts, _) in m.parts.items():
            tris += len(verts) // 2
            for n in range(0, len(verts), 4):
                a, b, d = V(verts[n]), V(verts[n + 1]), V(verts[n + 3])
                area = (b - a).cross(d - a).length
                total += area
                lit += area if key else 0
            for x, y, z in verts:
                top = max(top, z)
                if z < 6:
                    low = max(low, math.hypot(x, y))
                if z < 2:
                    foot = max(foot, math.hypot(x, y))
    return low, foot, top, lit / total, int(tris)



def shrink(m, f):
    for verts, _ in m.parts.values():
        verts[:] = [(x * f, y * f, z * f) for x, y, z in verts]


def fitted(meshes, radius, height):
    """Shrinks a shape evenly until it is inside its limits. Returns (low, foot, top, glow share)."""
    for _ in range(4):
        low, foot, top, lit, _ = measure(meshes)
        fit = min(radius / low, height / top)
        if fit >= 1:
            break
        for m in meshes:
            shrink(m, fit * 0.999)
    return low, foot, top, lit


# (radius, height) these meteors were first exported with; the game's layout relies on them
KEEP = {"10_A": (11.0, 21.0), "10_B": (11.0, 19.2), "10_C": (10.4, 21.9), "11_A": (11.0, 19.9), "11_B": (11.0, 20.0), "11_C": (11.0, 19.0),
        "11_D": (11.0, 21.7), "12_A": (11.0, 21.2), "12_B": (11.0, 21.4), "12_C": (10.8, 21.9), "12_D": (9.3, 21.9), "14_A": (10.8, 21.9),
        "14_B": (11.0, 20.0), "14_C": (10.9, 21.9), "15_A": (9.4, 21.9), "15_B": (7.8, 21.9), "15_C": (11.0, 20.2), "15_D": (9.4, 21.9)}


def exactly(m, name, radius, height):
    """Stretches the finished shape (a little) so its collision cylinder is radius by height."""
    wide = tall = 1.0
    for _ in range(8):
        low, _, top, _, _ = measure([m])
        x, z = (radius - 0.02) / low, height / top
        if abs(x - 1) < 0.001 and abs(z - 1) < 0.001:
            break
        for verts, _ in m.parts.values():
            verts[:] = [(a * x, b * x, c * z) for a, b, c in verts]
        wide, tall = wide * x, tall * z
    print(f"SCALE {name}: width {wide:.2f} height {tall:.2f}")


def make(g, stage, letter, build, report):
    tag, name = f"m{stage}", f"Meteor_{stage}_{letter}"
    m = build(name)
    if f"{stage}_{letter}" in KEEP:
        exactly(m, name, *KEEP[f"{stage}_{letter}"])
        low, foot, top, lit, _ = measure([m])
    else:
        low, foot, top, lit = fitted([m], 10.95, 21.95)
    radius = round(max(7.5, low + 0.05), 1)
    height = round(min(22.0, max(12.0, top)), 1)
    rocks.thrown_earth(m, max(foot + 0.6, 7.6), (tag + "earth", tag + "a"), name, 15)
    tris = sum(m.tris().values())
    for limit, bad in (("radius", radius > 11.0), ("height", top > 22.6 or top < 12), ("triangles", tris > 6000), ("glow", lit > 0.2 or lit <= 0)):
        if bad:
            print(f"LIMIT {name}: {limit} radius={radius} top={top:.1f} tris={tris} glow={lit:.2f}")
    report.append((name, (build.__doc__ or "").strip(), tris, radius, height, round(top, 1), round(lit * 100)))
    return g.export(name, m, radius=radius, height=height)


def make_boss(g, report):
    parts = boss(g.kit)
    low, foot, top, lit = fitted(list(parts.values()), 14.95, 29.95)
    radius, height = round(low + 0.05, 1), round(min(30.0, top), 1)
    for rim, count, name in ((foot + 0.4, 20, "Boss"), (max(9.0, foot - 2.6), 9, "BossIn")):
        rocks.thrown_earth(parts["Rock"], rim, ("bossEarth", "bossA"), name, count)
    tris = sum(sum(m.tris().values()) for m in parts.values())
    if radius > 15 or top > 30.6 or tris > 14000 or lit > 0.2:
        print(f"LIMIT boss: radius={radius} top={top:.1f} tris={tris} glow={lit:.2f}")
    report.append(("Boss_MeteorFossil", boss.__doc__.strip(), tris, radius, height, round(top, 1), round(lit * 100)))
    return g.export("Boss_MeteorFossil", parts, radius=radius, height=height)


# ------------------------------------------------------------------ previews
FLOORS = {10: ("leaf", "2AB394", "3FCBA2"), 11: ("cloth", "38C6D4", "5ADFD9"), 12: ("metal", "668ACE", "8490BA"),
          13: ("rock", "862658", "AE2C34"), 14: ("grass", "86E05A", "55CC55"), 15: ("rock", "6E22C0", "9026AC"),
          16: ("tile", "3C50C8", "3565CC"), 17: ("stud", "FF72C8", "9C62FF"), 1: ("grass", "F0CB3C", "DDB02F")}


class Preview:
    def __init__(self, out):
        self.out = out
        os.makedirs(out, exist_ok=True)
        self.kit = Kit("Preview", {f"f{n}{s}": (kind, c) for n, (kind, *pair) in FLOORS.items() for s, c in zip("ab", pair)})
        self.made = []

    def clear(self):
        for ob in self.made:
            for child in list(ob.children):
                bpy.data.objects.remove(child)
            bpy.data.objects.remove(ob)
        self.made = []

    def floor(self, stage, x0, x1, y0, y1):
        m = Mesh(self.kit, "PreviewFloor")
        ground(m, x0, x1, y0, y1, lambda x, y: 99, (f"f{stage}a", f"f{stage}b"))
        self.made.append(m.build())

    def put(self, root, pos, turn=math.pi, scale=1.0):
        self.made.append(copy(root, pos, turn, scale))

    def man(self, pos):
        self.made.append(dummy(self.kit, pos, math.pi))


def row_views(p, roots, stages):
    for stage in stages:
        kinds = [roots[n] for n in sorted(roots) if n.startswith(f"Meteor_{stage}_") and not n.endswith("Rubble")]
        p.floor(stage, -140, 140, -80, 120)
        step = 27
        x = -step * len(kinds) / 2
        for n, root in enumerate(kinds):
            p.put(root, (x + n * step + 10, 0, 0))
        p.put(roots[f"Meteor_{stage}_Rubble"], (x - 9, -6, 0), 0)
        p.man((x + step / 2 + 10 - 4, -14, 0))
        width = step * len(kinds) + 26
        dist = width * 0.5 / math.tan(math.radians(25))
        shot(os.path.join(p.out, f"row_{stage}.png"), (-4, -dist * 0.93, dist * 0.36), (-4, 0, 8), 50, 1800, 720)
        p.clear()


def quarter_views(p, roots, stages):
    """The same meteors seen turned, from the player's height."""
    for stage in stages:
        kinds = [roots[n] for n in sorted(roots) if n.startswith(f"Meteor_{stage}_") and not n.endswith("Rubble")]
        p.floor(stage, -140, 140, -80, 120)
        step = 27
        x = -step * (len(kinds) - 1) / 2
        for n, root in enumerate(kinds):
            p.put(root, (x + n * step, 0, 0), math.pi + 2.3)
        dist = (step * len(kinds) + 6) * 0.5 / math.tan(math.radians(27))
        shot(os.path.join(p.out, f"turn_{stage}.png"), (0, -dist, 13), (0, 0, 10), 54, 1800, 620)
        p.clear()


def forest_views(p, roots, stages):
    for stage in stages:
        kinds = [(roots[n], n) for n in sorted(roots) if n.startswith(f"Meteor_{stage}_") and not n.endswith("Rubble")]
        p.floor(stage, -64, 64, -40, 190)
        r = random.Random(stage * 7)
        spots = []
        for _ in range(60000):
            if len(spots) == 16:
                break
            root, name = kinds[len(spots) % len(kinds)]
            rad = RADII[name]
            x = r.uniform(-52 + rad, 52 - rad)
            y = r.uniform(6, 14 + len(spots) * 9.5)
            gaps = [math.hypot(x - a, y - b) - rad - c for a, b, c in spots]
            if (gaps and min(gaps) < 5) or (abs(x) < rad + 5 and y < 40):
                continue
            spots.append((x, y, rad))
            p.put(root, (x, y, 0), r.uniform(0, TAU))
        for x, y in ((-30, 4), (26, 20), (-8, 58), (34, 74)):
            if all(math.hypot(x - a, y - b) > c + 3 for a, b, c in spots):
                p.put(roots[f"Meteor_{stage}_Rubble"], (x, y, 0), x)
        p.man((-4, -6, 0))
        p.man((3, 34, 0))
        shot(os.path.join(p.out, f"forest_{stage}.png"), (2, -34, 9.5), (0, 40, 9), 82, 1600, 800)
        p.clear()


def silhouettes(p, roots, stages):
    black = bpy.data.materials.new("black")
    black.use_nodes = True
    nt = black.node_tree
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs[0].default_value = (0.012, 0.006, 0.02, 1)
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    nt.links.new(em.outputs[0], out.inputs[0])
    swapped = []
    for me in bpy.data.meshes:
        if me.materials:
            swapped.append((me, me.materials[0]))
            me.materials[0] = black
    sc = bpy.context.scene
    old = sc.world
    white = bpy.data.worlds.new("white")
    white.use_nodes = True
    bg = next(n for n in white.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (0.85, 0.88, 0.92, 1)
    sc.world = white
    for row, stage in enumerate(stages):
        kinds = [roots[n] for n in sorted(roots) if n.startswith(f"Meteor_{stage}_") and not n.endswith("Rubble")]
        for n, root in enumerate(kinds):
            p.put(root, (n * 30, 0, -row * 27))
    w, h = 120, len(stages) * 27
    cam = bpy.data.objects.new("ortho", bpy.data.cameras.new("ortho"))
    cam.data.type, cam.data.ortho_scale, cam.data.clip_end = "ORTHO", max(w, h), 3000
    cam.location = (45, -400, -(len(stages) - 1) * 27 / 2 + 10.5)
    cam.rotation_euler = (math.pi / 2, 0, 0)
    sc.collection.objects.link(cam)
    sc.camera = cam
    scale = min(9.0, 1900 / max(w, h))
    sc.render.resolution_x, sc.render.resolution_y = int(w * scale), int(h * scale)
    sc.render.filepath = os.path.join(p.out, "silhouettes.png")
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)
    p.clear()
    for me, mat in swapped:
        me.materials[0] = mat
    sc.world = old


def boss_views(p, roots):
    root = roots["Boss_MeteorFossil"]
    p.floor(1, -200, 200, -200, 200)
    p.put(root, (0, 0, 0))
    p.man((-17, -16, 0))
    shot(os.path.join(p.out, "boss_front.png"), (0, -66, 20), (0, 0, 14), 52, 1100, 900)
    shot(os.path.join(p.out, "boss_quarter.png"), (-46, -50, 16), (0, 0, 14), 52, 1100, 900)
    shot(os.path.join(p.out, "boss_side.png"), (68, 0, 18), (0, 0, 14), 52, 1100, 900)
    shot(os.path.join(p.out, "boss_back.png"), (30, 62, 24), (0, 0, 13), 52, 1100, 900)
    others = [roots[n] for n in sorted(roots) if n.startswith("Meteor_") and not n.endswith("Rubble")]
    for n, (x, y) in enumerate(((-38, -10), (36, 8), (-52, 30), (55, -28))):
        if others:
            p.put(others[(n * 5) % len(others)], (x, y, 0), n)
    p.man((6, -70, 0))
    shot(os.path.join(p.out, "boss_far.png"), (8, -118, 9), (0, 0, 16), 62, 1400, 800)
    p.clear()


RADII = {}


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    views = []
    if "--views" in args:
        at = args.index("--views")
        views, args = args[at + 1].split(","), args[:at] + args[at + 2:]
    stages = [int(a) for a in args if a.isdigit()]
    want_boss = "boss" in args
    full = not args
    if full:
        stages, want_boss = list(STAGES), True
    reset()
    light_scene()
    g = Group("MeteorsB", EXTRA, use=[])
    if not full:
        g.dir = os.path.join(SCRATCH, "partial_export")
        os.makedirs(g.dir, exist_ok=True)
    print("materials", len(g.kit.mats))
    Blocks.kit = g.kit
    report, roots = [], {}
    for stage in stages:
        for letter, build in STAGES[stage]:
            roots[f"Meteor_{stage}_{letter}"] = make(g, stage, letter, build, report)
            RADII[f"Meteor_{stage}_{letter}"] = g.assets[f"Meteor_{stage}_{letter}"]["radius"]
        name = f"Meteor_{stage}_Rubble"
        m = rubble(f"m{stage}", name, g.kit)
        chips(m, RUBBLE[stage])
        roots[name] = g.export(name, m)
        reach = max(math.hypot(x, y) for v, _ in m.parts.values() for x, y, _ in v)
        top = max(z for v, _ in m.parts.values() for _, _, z in v)
        print(f"{name}: tris={sum(m.tris().values())} reach={reach:.1f} top={top:.1f}")
        if reach > 6 or top > 2.2:
            print(f"LIMIT {name}: reach={reach:.1f} top={top:.1f}")
    if want_boss:
        roots["Boss_MeteorFossil"] = make_boss(g, report)
    for row in report:
        print("ROW %s | %s | tris %d | radius %s | height %s | top %s | glow %d%%" % row)
    if full:
        g.save()
    for root in roots.values():
        root.location = (0, 0, -3000)
    if views:
        p = Preview(os.path.join(SCRATCH, "renders"))
        if "row" in views:
            row_views(p, roots, stages)
        if "turn" in views:
            quarter_views(p, roots, stages)
        if "forest" in views:
            forest_views(p, roots, stages)
        if "sil" in views and stages:
            silhouettes(p, roots, stages)
        if "boss" in views and want_boss:
            boss_views(p, roots)


main()
