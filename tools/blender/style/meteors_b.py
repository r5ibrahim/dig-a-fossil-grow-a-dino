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
    "m10a": rockm("7A548F"), "m10b": rockm("66447D"), "m10pit": rockm("4A2A68"), "m10rim": rockm("AC8CC2"), "m10earth": rockm("9C6442"),
    "m10cap": ("leaf", "FF4272"), "m10capB": ("leaf", "FF9A2E"), "m10stem": ("bone", "FFEDC9"), "m10glow": glow("5CFFD2"),
    # 11 Sunken Reef
    "m11a": rockm("5670B8"), "m11b": rockm("465AA2"), "m11pit": rockm("2C3A7C"), "m11rim": rockm("93AEE6"), "m11earth": rockm("F6DC9A"),
    "m11coral": ("leaf", "FF6E5C"), "m11coralB": ("leaf", "FFC02E"), "m11shell": ("bone", "FFD3E8"), "m11glow": glow("8CFFF2"),
    # 12 Thunder Plateau
    "m12a": rockm("4E4478"), "m12pit": rockm("2A2250"), "m12rim": rockm("9C92C2"), "m12earth": rockm("7C89B8"), "m12plate": ("metal", "93ADF0"),
    "m12plateB": ("metal", "5C6CB6"), "m12copper": ("metal", "F5983E"), "m12glow": glow("FFEC33"), "m12glowC": glow("58F0FF"),
    # 13 Molten Core
    "m13a": rockm("48193E"), "m13b": rockm("36102F"), "m13pit": rockm("220818"), "m13rim": rockm("A24258"), "m13earth": rockm("8E3424"),
    "m13hot": rockm("E03A18"), "m13hotB": ("crystal", "FF7A14"), "m13glow": glow("FFC11C"),
    # 14 Sky Ruins
    "m14a": rockm("8189D0"), "m14b": rockm("6B72BA"), "m14pit": rockm("4C52A0"), "m14rim": rockm("B4BDF2"), "m14earth": rockm("D6BE9C"),
    "m14marble": ("tile", "FDF8FF"), "m14marbleB": ("tile", "D3CCF2"), "m14gold": ("metal", "FFC32A"), "m14glow": glow("54EEFF"),
    # 15 Void Rift
    "m15a": rockm("3E2670"), "m15b": rockm("2F1B5A"), "m15pit": rockm("1E0F42"), "m15rim": rockm("A58CEC"), "m15earth": rockm("8434C0"),
    "m15core": ("crystal", "3A1C78"), "m15glow": glow("E646FF"), "m15glowB": glow("63F2FF"),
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
            return "m10glow" if gills and int((math.atan2(q.y, q.x) / TAU + 1) * 18) % 3 == 0 else "m10stem"
        n = V((q.x / r, q.y / r, q.z / high)).normalized()
        return "m10stem" if any(n.angle(V(s).normalized()) < a for s, a in spots) else cap
    b.shape(top, turn, r + 2, inside, colour)


SPOTS = [((0, 0, 1), 0.27), ((0.9, 0.2, 0.55), 0.22), ((-0.75, 0.55, 0.5), 0.24), ((0.1, -0.95, 0.45), 0.2), ((-0.55, -0.6, 0.8), 0.18),
         ((0.4, 0.85, 0.42), 0.19), ((-1, -0.15, 0.25), 0.17)]


def m10_A(name):
    """Giant toadstool growing out of a squat crater rock."""
    b = Blocks(seed=101)
    b.ball((0, 0, 2.6), (9.4, 8.8, 6.8), body("m10", 1), 0.14)
    b.craters((0, 0, 3), [((1, 0.6, 0.35), 2.4), ((-0.9, 0.7, 0.1), 2.2), ((0.1, -1, 0.3), 2.5), ((-1, -0.4, 0.55), 2.0), ((0.3, 1, -0.05), 1.7), ((1, -0.6, 0.1), 1.9)], "m10", "m10b")
    b.crack((0, 0, 3), [(0.6, 1, 0.6), (0.2, 1, 0.15), (0.45, 1, -0.2)], "m10glow", 0.8)
    b.crack((0, 0, 3), [(-1, 0.1, 0.7), (-1, -0.2, 0.2), (-1, 0.05, -0.1)], "m10glow", 0.8)
    toadstool(b, (-0.4, 0, 6), (1.2, 0.5, 14.6), 10.4, 6.6, "m10cap", SPOTS, rot(x=-9, y=8))
    m = Mesh(b.kit, name)
    b.emit(m)
    f = Blocks(0.8, 102)
    toadstool(f, (-6, 3.5, 4.5), (-7.6, 4.6, 8.6), 2.6, 2.2, "m10capB", SPOTS, rot(y=-22, x=-14), False)
    toadstool(f, (6.2, 3.6, 4), (7.6, 4.8, 7), 1.9, 1.7, "m10capB", SPOTS, rot(y=26, x=-18), False)
    f.emit(m)
    return m


def m10_B(name):
    """Hollow meteor, open to the front, with glowing gills inside and three thin toadstools on top."""
    b = Blocks(seed=111)
    b.ball((0, 0, 7), (10.2, 8.6, 8.4), body("m10", 2), 0.1)
    b.craters((0, 0, 7), [((-1, -0.2, 0.3), 2.6), ((1, -0.4, 0.15), 2.4), ((0.2, -1, 0.35), 2.6), ((-0.5, -0.8, -0.4), 2.0)], "m10", "m10b")
    mouth = lambda p: ((p.x - 0.4) / 6.8) ** 2 + ((p.y - 6.6) / 9.2) ** 2 + ((p.z - 7.2) / 6.2) ** 2
    b.carve(lambda p: mouth(p) <= 1, "m10b")
    b.paint(lambda p: 1 < mouth(p) <= 1.55 and p.y > 3.4, "m10stem")  # pale lip round the mouth
    # gills: thin curtains hanging inside, alternately glowing
    for i in range(-5, 6):
        x = i * b.c
        for k in range(0, 14):
            for j in range(-4, 6):
                p = b.pos((i, j, k))
                if mouth(p) <= 1 and p.y < 2.4 and (p.z > 9.2 - 0.04 * x * x or p.y < -0.6):
                    b.v.cells[i, j, k] = "m10glow" if i % 2 == 0 else "m10stem" if p.y > 0.6 else "m10pit"
    b.crack((0, 0, 7), [(-1, 0.4, 0.8), (-1, 0.5, 0.2), (-0.8, 0.6, -0.4)], "m10glow")
    # a second, smaller gill mouth at the back
    back = lambda p: ((p.x + 1.6) / 4.4) ** 2 + ((p.y + 8.4) / 5.2) ** 2 + ((p.z - 8.4) / 3.8) ** 2
    b.paint(lambda p: 1 < back(p) <= 1.7 and p.y < -4.5, "m10stem")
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
    """Leaning rock stump with shelf fungus climbing it like steps."""
    b = Blocks(seed=121)
    b.ball((-1.2, 0, 3.4), (8.6, 8.2, 6.4), body("m10", 3), 0.12)
    b.ball((0.6, 0, 10), (5.8, 5.8, 5.6), body("m10", 4), 0.12)
    b.ball((2.6, -0.3, 15.6), (4.4, 4.4, 5.6), body("m10", 5), 0.14)
    b.craters((0, 0, 4), [((1, 0.2, -0.05), 2.4), ((-0.2, 1, 0.1), 2.3), ((-0.7, -0.8, 0.2), 2.4), ((0.6, -1, 0), 1.9)], "m10", "m10b")
    b.crater((2, 0, 14), (0.2, 1, 0.4), 1.7, "m10rim", "m10glow")
    b.crater((2, 0, 14), (-0.1, -1, 0.3), 1.7, "m10rim", "m10glow")
    for centre, r, toward in (((-5.2, 0.4, 7.4), 6.0, (-1, 0, 0)), ((4.4, 3.2, 9.6), 5.0, (0.7, 0.75, 0)), ((-1.6, -3.4, 13), 5.0, (-0.45, -0.9, 0)),
                              ((5.4, -0.6, 15.6), 4.8, (1, -0.2, 0)), ((-0.2, 1.4, 18.2), 4.4, (-0.8, 0.6, 0))):
        c = V(centre)
        d = V(toward).normalized()
        flat = lambda p, c=c, r=r: math.hypot(p.x - c.x, p.y - c.y) / r
        b.fill((c.x - r, c.y - r, c.z - 2.6), (c.x + r, c.y + r, c.z + 1.4),
               lambda p, c=c, d=d, r=r, flat=flat: (V((p.x - c.x, p.y - c.y, 0))).dot(d) > -1.5 and
               ((flat(p) <= 1 and c.z - 0.4 <= p.z <= c.z + 0.9) or (flat(p) <= 0.62 and c.z - 1.7 <= p.z < c.z - 0.4)),
               lambda x, y, z, c=c, r=r: "m10stem" if z < c.z - 0.4 or math.hypot(x - c.x, y - c.y) > r - 1.3 else "m10capB")
        for t in (-0.55, 0.55):  # glowing drops under the lip
            a = math.atan2(d.y, d.x) + t
            m_at = (c.x + math.cos(a) * r * 0.72, c.y + math.sin(a) * r * 0.72, c.z - 1.6)
            b.fill((m_at[0] - 0.7, m_at[1] - 0.7, m_at[2] - 0.7), (m_at[0] + 0.7, m_at[1] + 0.7, m_at[2] + 0.3),
                   lambda p, a=V(m_at): (p - a).length <= 1.0, "m10glow")
    m = Mesh(b.kit, name)
    b.emit(m)
    f = Blocks(0.8, 122)
    toadstool(f, (3, -0.5, 19.6), (3.8, -0.8, 21.2), 2.2, 1.9, "m10cap", SPOTS, rot(y=14), False)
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
    b.ball((0, 0, 8.4), (10.4, 5.6, 10.6), body("m11", 1), 0.12)
    b.ball((-4, 0, 3), (6, 6.4, 5), body("m11", 2), 0.1)
    b.craters((0, 0, 9), [((1, 0.3, -0.45), 2.3), ((-1, 0.2, 0.35), 2.2), ((0.3, -1, 0.85), 1.8), ((-0.5, 1, -0.6), 1.7)], "m11", "m11b")
    for (x, z, r) in ((1.6, 10.6, 4.3), (-5.4, 5.6, 2.3), (-3.6, 16, 2.0)):
        d = lambda p, x=x, z=z: math.hypot(p.x - x, p.z - z) + 0.7 * wobble(p, 0.3, 7)
        b.paint(lambda p, d=d, r=r: d(p) <= r + 1.7, two("m11coral", "m11rim", 3, 0.3, -0.1))
        b.carve(lambda p, d=d, r=r: d(p) <= r, "m11coralB")
        b.paint(lambda p, d=d, r=r: d(p) <= r + 1.2 and abs(p.y) < 1.3, "m11glow")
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
    """Giant clam of meteor rock, gaping, with a glowing pearl."""
    b = Blocks(seed=141)

    def scallop(q):
        a = math.atan2(q.y, q.x)
        return 1 + 0.085 * math.cos(a * 11)

    def ribbed(q):
        a = math.atan2(q.y + 8, q.x)  # ribs run from the hinge
        return "m11rim" if math.cos(a * 15) > 0.35 else "m11a" if wobble(q, 0.2, 3) > -0.05 else "m11b"

    # lower shell: a bowl sunk in the ground
    bowl = lambda q: (q.x / 9.8) ** 2 + (q.y / 9.2) ** 2 + (q.z / 7.6) ** 2
    b.shape((0, 0.4, 7.2), Matrix.Identity(3), 12,
            lambda q: q.z <= 0.6 + 0.9 * math.cos(math.atan2(q.y, q.x) * 11) and bowl(q) <= scallop(q) ** 2,
            lambda q: "m11shell" if bowl(q) > 0.66 and q.z > -0.8 else ribbed(q))
    b.carve(lambda p: ((p.x) / 8) ** 2 + ((p.y - 0.4) / 7.6) ** 2 + ((p.z - 8.4) / 4.6) ** 2 <= 1, "m11coral")
    # upper shell: a scalloped fan standing up from the hinge
    turn = rot(x=72)
    hinge = V((0, -7.0, 6.8))

    def fan(q):
        """q.y runs from the hinge (-8) to the lip (8); the shell opens into six round lobes."""
        along = (q.y + 8) / 16
        a = math.atan2(q.x, q.y + 8)
        lobes = 1 + 0.19 * abs(math.sin(a * 6.0)) ** 0.7
        return math.hypot(q.x, q.y + 8) <= 13.4 * lobes and abs(a) < 0.82 and along >= -0.05

    bulge = lambda q: 2.6 * max(0, 1 - (q.x / 10) ** 2 - ((q.y - 1) / 9.5) ** 2)
    b.shape(hinge + turn @ V((0, 8, 0)), turn, 17,
            lambda q: fan(q) and bulge(q) - 1.4 <= q.z <= bulge(q) + 1.0,
            lambda q: ("m11shell" if math.cos(math.atan2(q.x, q.y + 8) * 17) > -0.1 else "m11coral") if q.z < bulge(q) - 0.2
            else "m11shell" if math.hypot(q.x, q.y + 8) > 13.6 else ribbed(q))
    b.ball((0, -6.6, 6), (5, 3.4, 4.6), body("m11", 4))  # hinge lump
    b.craters((0, 0, 4), [((1, 0.25, -0.1), 2.0), ((-1, 0.1, 0.0), 2.2), ((-0.3, -1, 0.1), 2.3)], "m11", "m11b")
    b.ball((0, 1.8, 7.6), 3.6, "m11glow")
    m = Mesh(b.kit, name)
    b.emit(m)
    f = Blocks(0.9, 142)
    coral(f, (-8.2, -3, 3), (-9.6, -3.6, 9), 1.0, 4, tips="m11coralB")
    coral(f, (8.4, -2, 3), (9.6, -2.4, 8), 0.9, 9, tips="m11coralB")
    coral(f, (-2.6, -5.6, 14), (-5, -8.6, 18.6), 1.1, 11)
    coral(f, (3.2, -6.4, 9), (6.4, -9.4, 13), 1.0, 12, tips="m11coralB")
    f.emit(m)
    return m


def m11_C(name):
    """Wide brain coral dome on a meteor foot, with glowing furrows."""
    b = Blocks(1.15, 151)
    b.ball((0, 0, 2.6), (9.6, 9.2, 6), body("m11", 6), 0.1)
    b.craters((0, 0, 3), [((1, 0.5, 0), 2.1), ((-0.8, 0.9, 0), 2.0), ((-1, -0.5, 0), 2.2), ((0.3, -1, 0), 2.0), ((0.2, 1, -0.1), 1.6)], "m11", "m11b")
    centre = V((0, 0, 7.4))
    b.ball(centre, (10.6, 10.2, 7.8), "m11coral", 0.03)
    b.carve(lambda p: p.z < 5.2 and ((p.x / 9.6) ** 2 + (p.y / 9.2) ** 2 + ((p.z - 2.6) / 6) ** 2) > 1.05)
    # winding furrows: stripes bent by noise
    stripe = lambda p: math.sin(wobble(p, 0.15, 5) * 17)
    top = [k for k in b.v.cells if b.v.cells[k] == "m11coral"]
    exposed = [k for k in top if any((k[0] + n[0], k[1] + n[1], k[2] + n[2]) not in b.v.cells for n, _, _ in SIDES)]
    for k in exposed:
        p = b.pos(k)
        s = stripe(p)
        if s > 0.3:
            b.v.cells[k] = "m11coralB"
        elif s < -0.5:
            under = (k[0] - (1 if p.x > 3 else -1 if p.x < -3 else 0), k[1] - (1 if p.y > 3 else -1 if p.y < -3 else 0), k[2] - 1)
            del b.v.cells[k]
            if under in b.v.cells:
                b.v.cells[under] = "m11glow" if wobble(p, 0.11, 2) > 0.02 else "m11b"
    b.paint(lambda p: abs(p.z - 4.6) < 0.8 + wobble(p, 0.3, 1), "m11rim", only=("m11coral", "m11coralB"))
    m = Mesh(b.kit, name)
    b.emit(m)
    f = Blocks(0.8, 152)
    for x, y, h, fat in ((-3, -1.5, 17.6, 1.2), (-1.2, -3.2, 16.4, 0.9), (-4.6, 0.4, 15.6, 0.9)):
        f.tube([(x, y, 12), (x * 1.12, y * 1.1, h)], [fat, fat], "m11shell")
        f.ball((x * 1.12, y * 1.1, h + 0.4), fat * 0.85, "m11glow")
    f.emit(m)
    return m


def m11_D(name):
    """A crown of branching coral rising out of a low crater rock."""
    b = Blocks(seed=161)
    b.ball((0, 0, 2.6), (8.8, 8.6, 6.2), body("m11", 7), 0.14)
    b.craters((0, 0, 3), [((1, 0.6, 0.25), 2.2), ((-1, 0.6, 0.2), 2.0), ((-0.5, -1, 0.3), 2.4), ((0.9, -0.7, 0.3), 1.9), ((0.05, 1, 0.1), 1.9)], "m11", "m11b")
    b.ball((0, 0, 7.6), 2.6, "m11glow")
    m = Mesh(b.kit, name)
    b.emit(m)
    f = Blocks(1.0, 162)
    coral(f, (-3.5, 0, 6), (-9.4, 1, 16.4), 1.8, 1)
    coral(f, (3.5, 1, 6), (9.2, 3, 14.6), 1.7, 2)
    coral(f, (0.5, -2.5, 7), (2, -5.5, 19), 1.8, 5)
    coral(f, (-1, 2.5, 7), (-3, 6.4, 13.6), 1.4, 6)
    coral(f, (1, 0, 8), (0.6, 0.8, 20), 1.9, 7)
    coral(f, (4, -2, 5), (8.4, -5, 9), 1.1, 4, forks=0)
    f.emit(m)
    return m


# ------------------------------------------------------------------ 12 Thunder Plateau
def plates(a="m12plate", b="m12plateB", size=3.6):
    return lambda x, y, z: a if (math.floor(x / size) + math.floor(y / size) + math.floor(z / size)) % 2 else b


def m12_A(name):
    """Lightning coil tower: copper rings on a mast with a charged ball on top."""
    b = Blocks(seed=171)
    b.ball((0, 0, 2.4), (9.2, 9.2, 6), body("m12", 1), 0.14)
    b.craters((0, 0, 3), [((1, 0.7, 0.2), 2.2), ((-1, 0.5, 0.2), 2.3), ((-0.3, -1, 0.3), 2.4), ((1, -0.6, 0.25), 2.0), ((0, 1, 0.15), 2.0)], "m12", "m12a")
    b.box((0, 0, 7.6), (4.6, 4.6, 1.3), plates(), rot(z=45))
    b.tube([(0, 0, 8), (0, 0, 17.5)], [2.0, 1.5], "m12plateB")
    b.ball((0, 0, 19.6), 2.7, "m12glow")
    m = Mesh(b.kit, name)
    b.emit(m)
    f = Blocks(0.9, 172)
    for z, r in ((10.0, 6.4), (13.7, 5.0), (17.0, 3.7)):
        f.fill((-r - 1, -r - 1, z - 1), (r + 1, r + 1, z + 1),
               lambda p, z=z, r=r: math.hypot(math.hypot(p.x, p.y) - r + 0.8, p.z - z) <= 0.95, "m12copper")
        f.fill((-r, -r, z - 0.6), (r, r, z + 0.6),
               lambda p, z=z, r=r: abs(p.z - z) < 0.55 and math.hypot(p.x, p.y) < r - 0.8 and min(abs(p.x), abs(p.y)) < 0.5, "m12plate")
    f.emit(m)
    for n in range(3):
        a = TAU * n / 3 + 0.5
        foot, tip = V((math.cos(a) * 7, math.sin(a) * 7, 4)), V((math.cos(a) * 8.8, math.sin(a) * 8.8, 14.5))
        m.beam(foot, tip, 1.4, "m12plate", 2)
        m.box((2, 2, 1.6), tip + V((0, 0, 0.6)), "m12copper", 2)
        m.box((1.2, 1.2, 1.2), tip + V((0, 0, 1.9)), "m12glowC", 2)
        bolt(m, tip + V((0, 0, 1.9)), (math.cos(a) * 1.6, math.sin(a) * 1.6, 19.6), "m12glowC", 0.55, 1.4, 5, 10 + n)
    return m


def m12_B(name):
    """Plated ball split in two, lightning standing in the gap."""
    b = Blocks(seed=181)
    lean = lambda p: p.x + (p.z - 9) * 0.22 + 1.1 * wobble((0, p.y, p.z), 0.35, 4)
    for side in (-1, 1):
        c = V((side * 2.2, 0, 8.4 + side * 0.8))
        r = V((8.4, 8.4, 9.4))
        b.fill(c - r, c + r, lambda p, c=c, r=r, side=side: (lean(p) - side * 0.2) * side > 1.5 and
               sum(((p[a] - c[a]) / r[a]) ** 2 for a in range(3)) <= 1 + 0.08 * wobble(p, 0.25, 6), body("m12", 2))
    b.ball((0, 0, 1.4), (7.6, 7.6, 3.6), body("m12", 3), 0.1)
    # armour plates over the outer skin, with rock showing between them
    armour = lambda p: (abs(p.z - 13.6) < 2.1 or abs(p.z - 7) < 1.9) and abs(math.sin(math.atan2(p.y, p.x) * 4)) > 0.28
    b.paint(armour, plates(size=5))
    b.paint(lambda p: abs(p.z - 10.4) < 0.7 and abs(lean(p)) > 3, "m12copper")
    b.craters((0, 0, 8), [((1, 0.2, -0.45), 2.2), ((-1, 0.3, 0.25), 2.2), ((0.45, -1, 0.3), 2.0), ((-0.6, -0.5, -0.6), 2.0)], "m12", "m12a")
    b.carve(lambda p: abs(lean(p)) < 1.5 and p.z > 3.4)
    b.paint(lambda p: abs(lean(p)) < 3.0 and p.z > 3.4 and math.hypot(p.y, p.z - 9) < 4.4, "m12glow")
    b.ball((0, 0, 9), 2.4, "m12glow")
    m = Mesh(b.kit, name)
    b.emit(m)
    bolt(m, (0.5, 0, 10), (-1.2, 0.5, 21.4), "m12glowC", 1.0, 2.2, 5, 3)
    bolt(m, (0.2, 2.5, 8), (-3, 5.5, 18.5), "m12glow", 0.55, 1.3, 4, 8)
    bolt(m, (0, -2, 9), (2.6, -5, 19), "m12glow", 0.55, 1.3, 4, 12)
    for side, seed in ((-1, 40), (1, 41)):  # arcs leaping over each flank, so the sides are not blank
        path = [(side * 4, -3, 17.4), (side * 10.6, 0.5, 13.4), (side * 11, 2, 8), (side * 8.6, 3, 3)]
        for u, w in zip(path, path[1:]):
            bolt(m, u, w, "m12glowC" if side > 0 else "m12glow", 0.55, 0.9, 3, seed)
    for p, s in (((2.5, 2, 20), 1.3), ((-4.2, -1, 20.6), 1.0)):
        bit(m, p, s, "m12glowC")
    return m


def m12_C(name):
    """Toothed iron wheel of stars, rammed into the ground at a lean."""
    b = Blocks(seed=191)
    turn = rot(x=14, z=4)
    centre = V((0, 0, 11.0))

    def inside(q):
        r = math.hypot(q.x, q.z)
        a = (math.atan2(q.x, q.z) / TAU + 1) * 8 + 0.27
        edge = 11.4 if a % 1 < 0.54 else 7.9
        if r > edge or abs(q.y) > (2.4 if r > 6.4 else 1.9 if r > 3.6 else 3.2):
            return False
        for n in range(5):
            h = TAU * (n + 0.5) / 5
            if math.hypot(q.x - math.sin(h) * 5.2, q.z - math.cos(h) * 5.2) < 1.2:
                return False
        return True

    def colour(q):
        r = math.hypot(q.x, q.z)
        if r < 2.6:
            return "m12glowC"
        if r < 4.2:
            return "m12copper"
        if r > 7.9:
            return "m12plate"
        if r > 6.6:
            return "m12copper" if abs(q.y) > 1 else "m12plateB"
        return "m12plate" if abs((math.atan2(q.x, q.z) / TAU * 5) % 1 - 0.0) < 0.12 or abs((math.atan2(q.x, q.z) / TAU * 5) % 1 - 1.0) < 0.12 else "m12plateB"
    b.shape(centre, turn, 13, inside, colour)
    b.ball((-5.2, -0.5, 0.6), (4.0, 5.4, 3.2), body("m12", 4), 0.2)
    b.ball((5.2, 0.5, 0.6), (3.8, 5.0, 3.0), body("m12", 5), 0.2)
    b.ball((0, -3.4, 1.2), (4.6, 4.4, 3.8), body("m12", 6), 0.15)
    b.craters((0, 0, 2), [((1, 0.6, 0.3), 1.8), ((-1, 0.5, 0.35), 1.8), ((0.2, -1, 0.35), 2.0)], "m12", "m12a")
    m = Mesh(b.kit, name)
    b.emit(m)
    at = lambda x, y, z: centre + turn @ V((x, y, z))
    bolt(m, at(-2, 2.6, 2), at(-8, 3, 7.4), "m12glow", 0.55, 1.2, 4, 21)
    bolt(m, at(2, -2.6, -1), at(8.6, -3, 3.6), "m12glow", 0.55, 1.2, 4, 22)
    bolt(m, at(1.5, 2.6, -2), at(5.6, 3.4, -7), "m12glow", 0.55, 1.0, 3, 23)
    return m


def m12_D(name):
    """Iron horseshoe magnet in a rock, sparks arcing between its two horns."""
    b = Blocks(seed=201)

    def inside(q):
        r = math.hypot(q.x, q.z)
        if abs(q.y) > 3:
            return False
        return (5.0 <= r <= 10.2 and q.z <= 0) or (q.z > 0 and 5.0 <= abs(q.x) <= 10.2 and q.z <= (9.2 if q.x > 0 else 7.4))

    def colour(q):
        top = 9.2 if q.x > 0 else 7.4
        if q.z > top - 2.7:
            return "m12copper"
        if q.z > top - 3.9:
            return "m12rim"
        a = q.z if q.z > 0 else math.atan2(q.z, q.x) * 8
        return "m12plate" if int((a + 40) / 3.2) % 2 else "m12plateB"
    turn = rot(y=-7)
    centre = V((0, 0, 11.6))
    b.shape(centre, turn, 16, inside, colour)
    b.ball((0, 0, 1.0), (8.6, 7.4, 3.6), body("m12", 7), 0.2)
    b.craters((0, 0, 2), [((1, 0.5, 0.2), 2.1), ((-1, 0.6, 0.15), 2.2), ((0.15, 1, 0.3), 2.3), ((-0.2, -1, 0.3), 2.3), ((0.8, -0.8, 0.2), 1.7)], "m12", "m12a")
    m = Mesh(b.kit, name)
    b.emit(m)
    at = lambda x, y, z: centre + turn @ V((x, y, z))
    for side, top in ((1, 9.2), (-1, 7.4)):
        for y in (-1.6, 1.6):
            m.box((1.3, 1.3, 1.6), at(side * 7.6, y, top + 1), "m12glow", 2, turn)
    bolt(m, at(-7.6, 0, 8.4), at(7.6, 0, 10.2), "m12glowC", 0.85, 1.6, 7, 31)
    bolt(m, at(-5.4, 0.8, 5), at(5.4, -0.8, 6.6), "m12glow", 0.55, 1.4, 6, 33)
    bolt(m, at(-5.2, -0.6, 1.6), at(5.2, 0.6, 0.4), "m12glow", 0.55, 1.2, 6, 34)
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
def marble(x, y, z):
    return "m14marbleB" if wobble((x, y, z), 0.21, 2) < -0.12 else "m14marble"


def column(b, x, y, z0, z1, r=1.2, cap=True):
    b.tube([(x, y, z0), (x, y, z1)], r, marble)
    b.box((x, y, z0 + 0.6), (r + 0.55, r + 0.55, 0.7), "m14marbleB")
    if cap:
        b.box((x, y, z1), (r + 0.65, r + 0.65, 0.7), "m14gold")


def m14_A(name):
    """Broken temple dome on a meteor, its light showing through the gap."""
    b = Blocks(seed=251)
    b.ball((0, 0, 3), (9.6, 9.6, 7.2), body("m14", 1), 0.12)
    b.carve(lambda p: p.z > 8.6)
    b.craters((0, 0, 3), [((1, 0.6, 0.1), 2.4), ((-1, 0.6, 0.0), 2.2), ((0.15, 1, 0.05), 2.0), ((-0.3, -1, 0.15), 2.5), ((1, -0.6, 0.2), 2.0)], "m14", "m14b")
    b.fill((-9, -9, 7.5), (9, 9, 9.4), lambda p: 7.4 < p.z < 9.4 and math.hypot(p.x, p.y) < 8.2, "m14marbleB")
    m = Mesh(b.kit, name)
    f = Blocks(0.9, 252)
    for n in range(8):
        a = TAU * (n + 0.5) / 8
        x, y = math.cos(a) * 6.2, math.sin(a) * 6.2
        if n == 1:
            column(f, x, y, 9, 11.4, 0.9, False)  # snapped off
        else:
            column(f, x, y, 9, 14.6, 0.9)
    f.fill((-8, -8, 14.8), (8, 8, 16.2), lambda p: 14.6 < p.z < 16.2 and 5.0 < math.hypot(p.x, p.y) < 7.4
           and not (1.0 < math.atan2(p.y, p.x) < 2.0), "m14gold")
    f.ball((0, 0, 11.6), 2.4, "m14glow")
    f.tube([(0, 0, 8.6), (0, 0, 10)], 1.3, "m14gold")
    centre = V((0, 0, 16))
    gap = lambda q: 0.65 < math.atan2(q.y, q.x) + 0.18 * wobble(q, 0.5, 3) < 2.35 and q.z < 4.8 + wobble(q, 0.4, 5) * 2

    def dome(q):
        d = V((q.x, q.y, q.z * 1.18)).length
        return q.z >= -0.2 and 5.3 <= d <= 7.0 and not gap(q)

    def paint(q):
        a = (math.atan2(q.y, q.x) / TAU * 8) % 1
        return "m14gold" if q.z < 1 or abs(a - 0.5) < 0.09 else "m14marble" if int(math.atan2(q.y, q.x) / TAU * 8 + 8) % 2 else "m14marbleB"
    f.shape(centre, Matrix.Identity(3), 9, dome, paint)
    f.tube([(0, 0, 21.4), (0, 0, 21.8)], 1.6, "m14gold")
    # the piece that broke away
    f.shape((9.2, 6.6, 12), rot(x=34, y=28, z=-30), 5,
            lambda q: 4.2 <= (q + V((0, 0, 5.2))).length <= 5.9 and abs(q.x) < 2.8 and abs(q.y) < 2.4,
            lambda q: "m14gold" if abs(q.x) < 0.7 else "m14marble")
    b.emit(m)
    f.emit(m)
    m.box((0.9, 0.9, 1.4), (0, 0, 22.4), "m14glow", 2)
    for p, s in (((7.6, 2, 17.6), 1.3), ((6, 8.6, 17), 0.9), ((10.4, 3, 9.6), 1.0)):
        bit(m, p, s, "m14marble")
    return m


def m14_B(name):
    """Ring of temple columns round a glowing crystal."""
    b = Blocks(seed=261)
    b.ball((0, 0, 1.6), (9.8, 9.8, 5.6), body("m14", 3), 0.14)
    b.craters((0, 0, 2), [((1, 0.6, 0.25), 2.0), ((-1, 0.7, 0.25), 2.0), ((0.1, 1, 0.2), 2.2), ((-0.4, -1, 0.3), 2.2), ((1, -0.55, 0.25), 1.9)], "m14", "m14b")
    b.fill((-9, -9, 5), (9, 9, 7.6), lambda p: 4.8 < p.z < 7.4 and math.hypot(p.x, p.y) < 8.4, "m14marbleB")
    b.paint(lambda p: p.z > 6 and 3.6 < math.hypot(p.x, p.y) < 5.0, "m14gold", only=("m14marbleB",))
    m = Mesh(b.kit, name)
    b.emit(m)
    f = Blocks(1.0, 262)
    heights = (21.0, 19.0, 14.0, 17.0, 17.0, 10.0, 21.0)
    for n, h in enumerate(heights):
        a = TAU * n / 7 + math.pi / 2 + 0.45
        column(f, math.cos(a) * 7.6, math.sin(a) * 7.6, 6.5, h, 1.15, h > 14.5)
    for n0, n1, z in ((6, 0, 21.4), (3, 4, 17.4)):  # lintels still standing
        a, c = (TAU * n / 7 + math.pi / 2 + 0.45 for n in (n0, n1))
        f.tube([(math.cos(a) * 7.6, math.sin(a) * 7.6, z), (math.cos(c) * 7.6, math.sin(c) * 7.6, z)], 1.0, "m14marble")
    f.shape((0, 0, 13.4), rot(z=45), 8, lambda q: (abs(q.x) + abs(q.y)) / 3.4 + abs(q.z) / 5.4 <= 1, "m14glow")
    f.tube([(0, 0, 6), (0, 0, 8.6)], 2.0, "m14gold")
    for z in (13.4,):  # golden band round the crystal
        f.fill((-6, -6, z - 1), (6, 6, z + 1), lambda p, z=z: abs(p.z - z) < 0.55 and 3.9 < abs(p.x) + abs(p.y) < 6.2, "m14gold")
    f.emit(m)
    for p, s, mat in (((3, 2, 20.4), 1.4, "m14marble"), ((-3.4, -3, 19), 1.1, "m14gold"), ((10.2, -1, 13), 1.0, "m14marble")):
        bit(m, p, s, mat)
    return m


def m14_C(name):
    """Marble dino head with a golden crest, breaking out of its meteor."""
    b = Blocks(seed=271)
    b.ball((0, -2, 2.8), (9.2, 8.4, 6.8), body("m14", 4), 0.15)
    b.craters((0, -2, 4), [((1, 0.3, 0.05), 2.4), ((-1, 0.3, 0.1), 2.3), ((-0.3, -1, 0.3), 2.6), ((0.8, -0.8, 0.45), 2.0), ((0.25, 1, -0.15), 1.9)], "m14", "m14b")
    m = Mesh(b.kit, name)
    b.emit(m)
    h = Blocks(0.9, 272)
    turn = rot(z=-66)  # near profile from the front, so the open jaws show
    at = lambda x, y, z: turn @ V((x, y, z + 1.6))

    def block(c, half, mat, tip=0.0, round_=0.8):
        h.box(at(*c), half, mat, turn @ rot(x=tip), round_)

    def limb(pts, radii, mat):
        h.tube([at(*q) for q in pts], radii, mat)
    limb([(0, -3, 5.4), (0, -2.4, 13)], [4.2, 3.4], marble)  # neck
    block((0, -1.4, 16), (4.6, 4.2, 3.6), marble, 0, 2.0)  # skull
    block((0, 5.4, 16.2), (3.0, 5.2, 2.0), marble, 4, 1.0)  # upper jaw
    block((0, 9.6, 17.6), (2.2, 1.4, 1.0), "m14marbleB")  # nose
    block((0, 4.0, 8.4), (2.5, 5.2, 1.0), "m14marbleB", -19, 0.6)  # lower jaw, wide open
    limb([(0, -1.4, 8), (0, -2, 13)], 2.2, "m14marbleB")
    h.shape(at(0, 0.2, 11.8), turn, 4, lambda q: abs(q.x) < 2.0 and abs(q.y) < 1.2 and abs(q.z) < 1.6, "m14glow")
    for s in (-1, 1):
        h.hole(at(s * 4.4, 0.8, 17), 1.8, "m14pit")
        h.ball(at(s * 3.7, 0.8, 17), 1.2, "m14glow")
        limb([(s * 2.2, 2.6, 19.4), (s * 4.6, -1, 19.8)], 1.0, "m14gold")  # brow
        limb([(s * 3.2, -3.4, 19), (s * 5.8, -6, 20.8), (s * 6.0, -7.4, 22.4)], [1.5, 0.9, 0.4], "m14gold")  # horns
        for y, z in ((3.0, 14.4), (5.8, 14.6), (8.8, 14.6)):
            limb([(s * 2.5, y, z), (s * 2.5, y + 0.3, z - 2.6)], [0.75, 0.3], "m14gold")
        for y, z in ((4.8, 8.6), (7.8, 7.6)):
            limb([(s * 2.1, y, z), (s * 2.1, y, z + 2.2)], [0.7, 0.3], "m14gold")
    for y, z in ((2, 20.4), (-0.8, 20.6), (-3.6, 19.8), (-5.6, 17.6)):
        block((0, y, z), (0.7, 0.9, 1.1), "m14gold", 0, 0)
    h.emit(m)
    for p, s, mat in (((-8.4, 3, 14.4), 1.6, "m14marble"), ((8.8, -1, 18), 1.2, "m14marbleB"), ((7.6, 4, 11), 0.9, "m14gold")):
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
        return math.hypot(r - 8.4, q.y * 0.9) <= 2.2 + 0.7 * wobble(p, 0.3, 2) and gap(a + 0.12 * wobble(p, 0.5, 1)) is None
    b.fill((-12, -4, 0), (12, 4, 23), ring, body("m15", 1))
    b.paint(lambda p: math.hypot(p.x, p.z - 11.4) < 7.1 and wobble(p, 0.22, 7) > -0.02, "m15glow", only=("m15a", "m15b"))
    b.ball((0, 0, 1.8), (7.6, 6.4, 4.2), body("m15", 2), 0.2)
    b.tube([(0, 0, 3), (0, 0, 9)], [3.2, 2.0], body("m15", 3))
    b.craters((0, 0, 2), [((1, 0.6, 0.15), 1.8), ((-1, 0.5, 0.2), 1.8), ((0.1, -1, 0.3), 1.9), ((0.1, 1, 0.2), 1.6)], "m15", "m15b")
    b.ball(centre, 4.6, "m15core")
    b.paint(lambda p: (p - centre).length < 5.4 and abs(wobble(p, 0.27, 5)) < 0.09, "m15glow", only=("m15core",))
    m = Mesh(b.kit, name)
    b.emit(m)
    at = lambda a, r: centre + V((math.sin(a) * r, 0, math.cos(a) * r))
    for n, (p, s) in enumerate(((at(0.42, 10.4), 1.8), (at(0.72, 9.4), 1.3), (at(-1.55, 10.2), 1.5), (at(2.35, 8.8), 1.0))):
        bit(m, p + V((0, (-1) ** n * 0.8, 0)), s, "m15rim", (30 + n * 20, 20, n * 35))
    bit(m, at(0.55, 6.6), 0.8, "m15glowB")
    return m


def m15_B(name):
    """A great cube tipped on its corner, torn open, pieces drifting off."""
    b = Blocks(seed=291)
    turn = rot(y=40, z=16)
    centre = V((-0.6, 0, 10.2))
    half = 6.2
    torn = (turn.transposed() @ V((0.6, 0.55, 0.6))).normalized()  # the missing corner points up and forward
    reach = half * sum(abs(c) for c in torn)
    tear = lambda q: q.dot(torn) - reach + 1.4 * wobble(q, 0.35, 4)  # how deep into the lost corner

    def colour(q):
        t = tear(q)
        if t > -5.4:
            return "m15glow" if wobble(q, 0.4, 8) > 0.02 else "m15core"
        edges = sum(abs(c) > half - 1.25 for c in q)
        if edges >= 2:
            return "m15rim"
        if sorted(abs(c) for c in q)[1] < 0.7 and t < -6.5:  # a slot cut across each face
            return "m15glow"
        return "m15a" if wobble(q, 0.2, 2) > -0.04 else "m15b"
    b.shape(centre, turn, half * 1.75, lambda q: max(abs(c) for c in q) <= half and tear(q) <= -3.8, colour)
    b.craters(centre, [((-0.5, 1, 0.0), 1.5), ((-0.3, -1, 0.2), 1.7)], "m15", "m15b", lift=False)
    b.ball((0, 0, 0.6), (6.6, 7.0, 2.6), body("m15", 4), 0.3)
    m = Mesh(b.kit, name)
    b.emit(m)
    off = V((0.62, 0.2, 0.76)).normalized()
    for n, (d, s, side) in enumerate(((10.6, 3.2, (0, 0, 0)), (13.0, 2.2, (-2.4, 1.4, 0.8)), (12.8, 1.5, (2.0, -1.6, -1.8)), (14.6, 1.2, (-0.6, -0.4, 0)))):
        p = centre + off * d + V(side)
        p.z = min(p.z, 21)
        m.box((s, s, s), p, ("m15a", "m15b", "m15rim", "m15a")[n], 1.25, turn @ rot(n * 14, n * 9, 0))
    bit(m, centre + off * 8.2 + V((1.6, -1.4, 0.4)), 1.1, "m15glowB")
    return m


def m15_C(name):
    """Shards spiralling up a thread of void light."""
    b = Blocks(seed=301)
    b.ball((0, 0, 1.8), (8.8, 8.8, 5.4), body("m15", 5), 0.16)
    b.craters((0, 0, 2), [((1, 0.6, 0.35), 2.0), ((-1, 0.6, 0.3), 2.1), ((0.1, 1, 0.3), 2.0), ((-0.3, -1, 0.35), 2.2), ((1, -0.6, 0.3), 1.8)], "m15", "m15b")
    b.tube([(0, 0, 5), (0, 0, 18)], [1.8, 0.8], "m15core")
    b.paint(lambda p: p.z > 6 and abs((p.z * 0.33 - math.atan2(p.y, p.x) / TAU) % 1 - 0.5) < 0.17, "m15glow", only=("m15core",))
    def helix(t):
        """t from 0 to 1: a widening spiral seen from the top down to the ground."""
        a = t * TAU * 2.35
        rad = 9.4 - 6.2 * t
        return V((math.cos(a) * rad, math.sin(a) * rad, 4.4 + 15.2 * t))
    count = 9
    for n in range(count):
        t0, t1 = n / count, (n + 0.78) / count
        big = 2.0 - n * 0.12
        pts = [helix(t0 + (t1 - t0) * i / 4) for i in range(5)]
        b.tube(pts, [0.5, big * 0.8, big, big * 0.8, 0.5], body("m15", 6 + n))
        for i in range(1, 4):  # pale upper edge, so the winding shows
            b.paint(lambda p, q=pts[i], big=big: (p - q).length < big + 0.6 and p.z > q.z + big * 0.35, "m15rim")
    b.ball((0, 0, 19.6), 2.0, "m15glow")
    m = Mesh(b.kit, name)
    b.emit(m)
    for p, s in (((4.6, -3, 19), 1.0), ((-4, 3, 20.8), 0.8)):
        bit(m, p, s, "m15glowB")
    return m


def m15_D(name):
    """A staring eye of stone on a twisted stalk."""
    b = Blocks(seed=311)
    b.ball((0, 0, 1.4), (7.8, 7.2, 4.6), body("m15", 7), 0.2)
    b.tube([(-1.4, 0, 3), (1.2, 0, 6), (0, 0, 9)], [4.0, 2.8, 3.0], body("m15", 8))
    b.craters((0, 0, 2), [((1, 0.6, 0.2), 1.8), ((-1, 0.6, 0.2), 1.9), ((0.2, -1, 0.35), 2.0)], "m15", "m15b")
    c = V((0, 0, 13))
    R, h = 12.2, 5.6  # the lens is where two circles overlap
    lens = lambda x, z: max(math.hypot(x, z - h), math.hypot(x, z + h))

    def inside(p):
        q = p - c
        d = lens(q.x, q.z)
        return d <= R and abs(q.y) <= 4.6 - max(0, abs(q.x) - 5) * 0.55

    def colour(x, y, z):
        d = lens(x, z - 13)
        if d > R - 1.7:
            return "m15a" if wobble((x, y, z), 0.2, 3) > -0.04 else "m15b"
        return "m15rim"
    b.fill((-12, -5, 6), (12, 5, 20), inside, colour)
    for s in (-1, 1):  # iris on both sides
        face = lambda p, s=s: p.y * s > 0.5 and abs(p.z - 13) < 6
        b.carve(lambda p: face(p) and abs(p.y) > 3.2 and lens(p.x, p.z - 13) < R - 1.9)
        b.paint(lambda p: face(p) and math.hypot(p.x, p.z - 13) < 4.6 and lens(p.x, p.z - 13) <= R - 1.7, "m15glow")
        b.paint(lambda p: face(p) and math.hypot(p.x * 2.6, p.z - 13) < 4.0, "m15core")
        b.paint(lambda p: face(p) and math.hypot(p.x - 2.0, p.z - 15) < 1.1, "m15glowB")
    for x, z, dx, dz in ((0, 19.2, 0, 2.8), (-4.6, 18, -1.4, 3.0), (4.6, 18, 1.4, 3.0), (-8.6, 15.4, -2.2, 2.2), (8.6, 15.4, 2.2, 2.2), (10.2, 13, 1.4, 0.2), (-10.2, 13, -1.4, 0.2)):
        b.tube([(x, 0, z - 0.8), (x + dx * 0.7, 0, z + dz * 0.85)], [1.4, 0.45], body("m15", 9))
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
    12: [(-2.6, 1.8, 1.55, 0.9, "m12plate"), (2.8, 2.2, 1.3, 0.55, "m12glow"), (1.4, -2.8, 1.4, 0.8, "m12copper"), (4, -0.4, 0.4, 0.8, "m12plateB")],
    13: [(-2.6, 1.8, 1.55, 0.7, "m13glow"), (2.8, 2.2, 1.2, 0.8, "m13hotB"), (1.4, -2.8, 1.4, 0.7, "m13hot"), (4, -0.4, 0.4, 0.8, "m13hot")],
    14: [(-2.6, 1.8, 1.55, 0.9, "m14marble"), (2.8, 2.2, 1.25, 0.6, "m14gold"), (1.4, -2.8, 1.35, 0.55, "m14glow"), (4, -0.4, 0.5, 1.1, "m14marbleB")],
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


def make(g, stage, letter, build, report):
    tag, name = f"m{stage}", f"Meteor_{stage}_{letter}"
    m = build(name)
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
