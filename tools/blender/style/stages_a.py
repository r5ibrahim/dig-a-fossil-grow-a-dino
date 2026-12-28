"""Stages 1 to 6 of the map rebuild (group StagesA).

Run from the project root through run.sh:
  bash tools/blender/style/run.sh tools/blender/style/stages_a.py --export                 # build and write all six
  bash tools/blender/style/run.sh tools/blender/style/stages_a.py 2 --out DIR --views entry inside
  bash tools/blender/style/run.sh tools/blender/style/stages_a.py 1 2 3 --out DIR --views row
Without --export nothing is written to assets/. Previews get stand-in meteors, which are never exported.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *  # noqa: E402,F403
from area import Group  # noqa: E402
from rocks import rock_ball  # noqa: E402
from stagekit import BANNER_Y, POLES_Y  # noqa: E402

USE = ["dark", "wood", "woodD", "woodL", "bone", "boneD", "white", "cream", "bulb", "stoneA", "stoneB", "metal",
       "red", "yellow", "orange", "purple", "blue", "pink"]
EXTRA = {
    # 1 Amber Meadow
    "honeyA": ("grass", "F2CC3A"), "honeyB": ("grass", "DEAE2C"), "honeyDrip": ("leaf", "F7D648"),
    "creamA": ("path", "FFE5AC"), "creamB": ("path", "F7D08C"), "honeyEdge": ("stud", "A8632A"),
    "ambA": ("rock", "D38237"), "ambB": ("rock", "B2672B"), "autA": ("leaf", "FFB02B"), "autB": ("leaf", "F5831C"),
    "autC": ("leaf", "FFD24C"), "amberC": ("crystal", "FFA51F", "glow"), "amberS": ("crystal", "F99A18"),
    # 2 Tar Pits
    "tarGA": ("rock", "83565F"), "tarGB": ("rock", "744B58"), "crack": ("plain", "3C2338"), "tarWA": ("rock", "70465F"),
    "tarWB": ("rock", "5A3552"), "tarWC": ("rock", "A0685C"), "tar": ("crystal", "35204C"), "tarShine": ("crystal", "8A62C4"),
    "tarTop": ("leaf", "C2774A"), "lantern": ("glow", "FF8E1E", "glow"),
    # 3 Fern Valley
    "fernA": ("leaf", "259A45"), "fernB": ("leaf", "38B845"), "fernL": ("leaf", "A4E636"), "slabA": ("tile", "B9CBA4"),
    "slabB": ("tile", "9DB58E"), "jrockA": ("rock", "5F8763"), "jrockB": ("rock", "4C7359"), "water": ("crystal", "35BDF2"),
    "waterD": ("crystal", "1D93DD"),
    # 4 Volcano Ridge
    "basA": ("rock", "7C3348"), "basB": ("rock", "612842"), "basTop": ("tile", "A04A55"), "lavaA": ("tile", "8E2F38"),
    "lavaB": ("tile", "73253A"), "ashA": ("path", "E3BD93"), "ashB": ("path", "D2A67F"), "lava": ("glow", "FF6A12", "glow"),
    "crust": ("rock", "E2512A"), "smokeA": ("leaf", "9C86AE"), "smokeB": ("leaf", "7F6A95"),
    # 5 Glacier Cavern
    "iceA": ("tile", "66BEEC"), "iceB": ("tile", "3C97DC"), "iceW": ("crystal", "A6DCF8"), "iceCap": ("crystal", "94D0F6"),
    "frostA": ("path", "A9CBF2"), "frostB": ("path", "95BAEC"), "iceDeep": ("rock", "2F74C4"), "frozen": ("rock", "4B3670"), "clear": ("crystal", "A4DDFA"),
    "shard": ("crystal", "7FF0FF"), "shardV": ("crystal", "9DA8FF"), "iceGlow": ("glow", "7DF4FF", "glow"),
    # 6 Meteor Crater
    "rustA": ("rock", "DA6F32"), "rustB": ("rock", "BE5A2C"), "slateA": ("rock", "737A9E"), "slateB": ("rock", "575C82"),
    "sandS": ("rock", "EBA95C"), "dustA": ("path", "F2CB86"), "dustB": ("path", "E3B56F"), "iron": ("metal", "565A75"),
    "coreC": ("glow", "2FF3FF", "glow"), "navy": ("cloth", "39427A"),
}

HERE = os.path.dirname(os.path.abspath(__file__))
UP = V((0, 0, 1))


def rz(deg):
    return Matrix.Rotation(math.radians(deg), 3, "Z")


def rx(deg):
    return Matrix.Rotation(math.radians(deg), 3, "X")


def ry(deg):
    return Matrix.Rotation(math.radians(deg), 3, "Y")


def hashed(*p):
    """Stable 0..1 number for a grid point."""
    return (zlib.crc32(",".join(str(int(q)) for q in p).encode()) % 10000) / 10000.0


def face_lane(s):
    """Rotation in degrees that turns a prop's front (+Y) from the wall on side s towards the lane."""
    return 90 if s > 0 else -90


# ================================================================== stage context
class Stage:
    def __init__(self, group, n, export, offset):
        self.g, self.kit, self.n, self.export, self.offset = group, group.kit, n, export, V((0, offset, 0))
        self.tag = f"Stage{n:02d}"
        self.a = group.area(self.tag)
        self.roots, self.tris, self.count = {}, {}, {}

    def mesh(self, thing):
        return Mesh(self.kit, f"{self.tag}_{thing}")

    def model(self, m, place=False, solids=()):
        name = m.name
        tris = sum(len(v) // 2 for v, _ in m.parts.values())
        root = self.g.export(name, m, solids=solids) if self.export else m.build()
        root.location = (0, 0, -3000)  # the original waits out of sight, previews use copies
        self.roots[name], self.tris[name], self.count[name] = root, tris, 0
        if place:
            self.put(name)
        return name

    def block(self, s, y, deep, long, high):
        """Collision for a prop standing against the wall on side s: deep from the wall, long along it."""
        assert deep <= 6, "solids stay in the edge strip"
        self.a.solid((s * (60 - deep / 2), y, high / 2), (deep, long, high))

    def put(self, name, pos=(0, 0, 0), rot=0.0, scale=1.0):
        name = name if name in self.roots else f"{self.tag}_{name}"
        self.a.place(name, pos, rot, scale)
        self.count[name] += 1
        ob = copy(self.roots[name], V(pos) + self.offset, math.radians(rot), scale)
        ob["stage"], ob["asset"] = self.n, name

    def report(self):
        total = sum(self.tris[k] * self.count[k] for k in self.roots)
        print(f"{self.tag}: {len(self.roots)} models, {total} triangles with copies")
        for k in self.roots:
            print(f"   {k}: {self.tris[k]} x {self.count[k]}")
        assert total <= 45000, f"{self.tag} is over 45,000 triangles"
        for k, c in self.count.items():
            assert c > 0, f"{k} is never placed"


# ================================================================== floor
def floor_mesh(m, field, ground_fn, path_fn=None, edge="edge", lift=0.4, edge_w=2.0, jag_amp=1.1):
    """4-stud cells cut into 2-stud pieces along the trail's jagged border. fn(x, y, s) -> (mat, shade, rect)."""
    x0, x1, y0, y1 = -60, 60, -68, 60

    def kind(x, y):
        if not path_fn:
            return "g"
        d = field(x, y)
        jag = jag_amp * wobble((x, y, 0), 0.37, 5.0)
        return "p" if d < jag - 0.4 else "e" if d < jag - 0.4 + edge_w else "g"

    def quad(x, y, s, z, args):
        mat, shade, rect = args
        m.quad([(x, y, z), (x + s, y, z), (x + s, y + s, z), (x, y + s, z)], mat, shade, rect)

    def piece(x, y, s, what):
        if what == "e":
            a, b = (x % 4) / 4, (y % 4) / 4
            quad(x, y, s, lift, (edge, 0 if wobble((x, y, 0), 0.8) < 0 else 1, (a, b, a + s / 4, b + s / 4)))
        else:
            quad(x, y, s, 0, (path_fn if what == "p" else ground_fn)(x, y, s))

    for x in range(x0, x1, 4):
        for y in range(y0, y1, 4):
            kinds = {(a, b): kind(x + a * 2 + 1, y + b * 2 + 1) for a in (0, 1) for b in (0, 1)}
            if len(set(kinds.values())) == 1 and kinds[0, 0] != "e":
                piece(x, y, 4, kinds[0, 0])
                continue
            for (a, b), what in kinds.items():
                px, py = x + a * 2, y + b * 2
                piece(px, py, 2, what)
                if what != "e" or not lift:
                    continue
                for dx, dy, q in ((2, 0, [(2, 0), (2, 2)]), (-2, 0, [(0, 2), (0, 0)]), (0, 2, [(2, 2), (0, 2)]), (0, -2, [(0, 0), (2, 0)])):
                    nx, ny = px + 1 + dx, py + 1 + dy
                    if not (x0 < nx < x1 and y0 < ny < y1) or kind(nx, ny) != "e":
                        (ax, ay), (bx, by) = q
                        m.quad([(px + ax, py + ay, 0), (px + bx, py + by, 0), (px + bx, py + by, lift), (px + ax, py + ay, lift)],
                               edge, 0, (0, 0, 0.5, 0.15))


def uv(x, y, s, px=4, py=4):
    a, b = (x % px) / px, (y % py) / py
    return (a, b, a + s / px, b + s / py)


def checker(a, b, size=4, period=4, shade=1):
    def fn(x, y, s):
        c = (math.floor(x / size) + math.floor(y / size)) % 2
        return (a, b)[c], shade, uv(x, y, s, period, period)
    return fn


def trail_of(points):
    pts = curve(points)
    assert max(abs(x) for x, _ in pts) <= 24.0, f"trail leaves x +-24: {max(abs(x) for x, _ in pts):.1f}"
    return pts, path_field([(pts, 12)])


def along(pts, step):
    """Points and headings (degrees) every `step` studs along a polyline."""
    out, carry = [], step / 2
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        length = math.hypot(bx - ax, by - ay)
        while carry < length:
            t = carry / length
            out.append(((ax + (bx - ax) * t, ay + (by - ay) * t), math.degrees(math.atan2(by - ay, bx - ax))))
            carry += step
        carry -= length
    return out


def flat(m, x, y, w, d, mat, z=0.05, rot=0.0, shade=1):
    """A single flat quad lying on the floor, turned by rot degrees."""
    r = rz(rot)
    pts = [V((x, y, z)) + r @ V((a * w / 2, b * d / 2, 0)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    m.quad(pts, mat, shade, (0, 0, min(1, w / 4), min(1, d / 4)))


def cracks(m, rnd, field, n, mat, width=0.7, segs=(4, 8), z=0.06, under=None, under_w=1.8):
    """Jagged crack lines over the floor, kept off the trail."""
    made = 0
    while made < n:
        p = V((rnd.uniform(-57, 57), rnd.uniform(-66, 56), 0))
        if field(p.x, p.y) < 4:
            continue
        a = rnd.uniform(0, 360)
        made += 1
        count = rnd.randint(*segs)
        for k in range(count):
            a += rnd.uniform(-55, 55)
            q = p + rz(a) @ V((rnd.uniform(2.4, 3.6), 0, 0))
            if field(q.x, q.y) < 2.5 or abs(q.x) > 59 or not -67 < q.y < 59:
                break
            w = width * (1 - 0.5 * k / count)
            mid, length = (p + q) / 2, (q - p).length + w * 0.6
            if under:
                flat(m, mid.x, mid.y, length, w * under_w / width, under, z - 0.04, a)
            flat(m, mid.x, mid.y, length, w, mat, z, a)
            p = q


def scatter(rnd, field, n, clear=3.0, xs=57, ys=(-64, 56)):
    """Random spots on the floor, away from the trail."""
    out = []
    while len(out) < n:
        x, y = rnd.uniform(-xs, xs), rnd.uniform(*ys)
        if field(x, y) > clear and all(math.hypot(x - a, y - b) > 5 for a, b in out):
            out.append((x, y))
    return out


# ================================================================== walls
class Cull:
    """Wraps a Mesh and drops faces nobody can see: those turned away from the lane, and bottoms."""

    box, beam = Mesh.box, Mesh.beam  # same builders, filtered by quad() below

    def __init__(self, m, side):
        self.m, self.away = m, V((side, 0, 0))

    def quad(self, pts, mat, shade=1, rect=(0, 0, 1, 1)):
        n = (V(pts[1]) - V(pts[0])).cross(V(pts[3]) - V(pts[0]))
        if n.length and (n.normalized().dot(self.away) > 0.9 or n.normalized().z < -0.9):
            return
        self.m.quad(pts, mat, shade, rect)


def columns(m, s, height, colour, seed=0, vary=0.2, shell=True):
    """Stepped wall of 4-stud blocks on side s. height(out, j) in blocks, out 0 at the lane; colour(out, j, k, h).
    Returns {(out, j): blocks}."""
    hs = {(o, j): max(1, int(height(o, j))) for o in range(6) for j in range(32)}
    v = Vox(seed + (s > 0))
    for (o, j), h in hs.items():
        i = o if s > 0 else 5 - o
        for k in range(h):
            v.cells[i, j, k] = colour(o, j, k, h)
    v.emit(Cull(m, s) if shell else m, 4, (62 if s > 0 else -82, -66, 2), floor=0, vary=vary)
    return hs


def col_xy(s, o, j):
    """Centre of a wall column."""
    return s * (62 + 4 * o), -66 + 4 * j


def edges_of(s, hs, max_out=4):
    """Visible top edges: (centre of the edge at the block top, outward normal, tangent)."""
    for (o, j), h in hs.items():
        if o > max_out:
            continue
        x, y = col_xy(s, o, j)
        for d_o, d_j in ((-1, 0), (0, -1), (0, 1)):
            nb = hs.get((o + d_o, j + d_j))
            if nb is None and d_o == 0:
                nb = 0 if (j + d_j) in (-1, 32) else None
            if nb is not None and nb >= h:
                continue
            n = V((s * d_o, d_j, 0))
            t = V((0, 1, 0)) if d_o else V((1, 0, 0))
            yield V((x, y, h * 4)) + n * 2, n, t, o, j, h - (nb or 0)


def hang(m, centre, n, t, along_w, length, thick, mat, shade=1, push=0.35, top=0.12):
    """A flap hanging from an edge."""
    size = V((abs(t.x) * along_w + abs(n.x) * thick, abs(t.y) * along_w + abs(n.y) * thick, length))
    skip = "b" if length < 0.6 else ("r" if n.x < -0.5 else "l" if n.x > 0.5 else "f" if n.y < -0.5 else "k")
    m.box(size, centre + n * push + V((0, 0, top - length / 2)), mat, max(2.0, along_w), shade=shade, skip=skip)


def fringe(m, s, hs, rnd, mat, lengths=(1.0, 1.5, 1.5, 2.25, 3.3), max_out=4, chance=1.0):
    """Ragged overhang of grass along the tops."""
    for c, n, t, o, j, drop in edges_of(s, hs, max_out):
        for q in (-1, 1):
            if rnd.random() > chance:
                continue
            hang(m, c + t * q, n, t, 2.0, rnd.choice(lengths), 0.7, mat, rnd.choice((1, 1, 2)))


def wall_top(hs, out, y):
    j = max(0, min(31, int((y + 68) // 4)))
    return hs[out, j] * 4


def wall_solid(st):
    for s in (-1, 1):
        st.a.solid((s * 72, -4, 20), (24, 128, 40))


# ================================================================== banner and poles
def banner(st, colour, trim, emblem, posts, teeth, bar="woodL", stripes=None, flags=None):
    """Cloth across the lane. posts(m, x, y, side) draws one banner pole; teeth(i) gives each bottom tooth's length."""
    m = st.mesh("Banner")
    y = BANNER_Y
    for s in (-1, 1):
        posts(m, s * 34, y, s)
        bunting(m, (s * 34, y, 31), (s * 60, y, 27), 3, flags or [colour, trim], segs=8)
        st.a.solid((s * 34, y, 16), (3, 3, 32))
    m.box((70, 1.4, 1.4), (0, y, 31), bar, 4)
    top, cy = 30.6, y - 0.9
    wave = lambda t: math.sin(t * TAU * 1.5) * 0.35
    for i in range(20):
        a, b = i / 20, (i + 1) / 20
        xa, xb = (a - 0.5) * 60, (b - 0.5) * 60
        rows = ((0, -1.8, stripes[i % 2] if stripes else trim), (-1.8, -5.6, colour), (-5.6, -9.4, colour), (-9.4, -11.2, colour),
                (-11.2, -13, stripes[i % 2] if stripes else trim))
        faces = [([(xa, wave(a), zb), (xb, wave(b), zb), (xb, wave(b), za), (xa, wave(a), za)], mat) for za, zb, mat in rows]
        length = teeth(i)
        if length > 0:
            mid = (xa + xb) / 2
            faces.append(([(mid - 0.12, wave(a), -13 - length), (mid + 0.12, wave(b), -13 - length), (xb, wave(b), -13), (xa, wave(a), -13)], trim))
        for pts, mat in faces:
            p = [V((px, cy + py, top + pz)) for px, py, pz in pts]
            m.quad(p, mat, 1)
            m.quad([p[1], p[0], p[3], p[2]], mat, 1)
    v = Vox(1)
    emblem(v)
    layers = max(j for _, j, _ in v.cells) + 1
    k = min(1.0, 1.275 / (0.95 * layers))  # squeeze a backed icon so it stops in front of the cloth, not through it
    v.emit(m, 0.95, (-22, y - 2.275 + 0.475 * k, 24.4), vary=0, rot=Matrix.Diagonal((1, k, 1)))
    st.model(m, place=True)


def disc(v, r, mat, j=0, c=(0, 0)):
    v.fill((c[0] - r, j, c[1] - r), (c[0] + r, j, c[1] + r), lambda i, _, k: math.hypot(i - c[0], k - c[1]) <= r + 0.2, mat)


def rows_art(v, art, legend, j=0):
    """Pixel art, top row first, 11 wide and 11 high."""
    for r, line in enumerate(art):
        for c, ch in enumerate(line):
            if ch != ".":
                v.cells[c - len(line) // 2, j, len(art) // 2 - r] = legend[ch]


def pole_posts(st, xs=57):
    for s in (-1, 1):
        for y in POLES_Y:
            st.a.solid((s * xs, y, 10), (1.6, 1.6, 20))


def spans():
    for s in (-1, 1):
        for y in POLES_Y[:-1]:
            yield s, y, y + 28


# ================================================================== preview helpers
def trees(st, thing, leaves, bark, height, crown, cell, seed, layers=3):
    m = st.mesh(thing)
    tree(m, height, crown, leaves, bark, cell, seed, layers=layers)
    return st.model(m)


def tufts(m, rnd, spots, blade, tops=(), h=(1.0, 2.2)):
    for n, (x, y) in enumerate(spots):
        for q in range(3):
            tall = rnd.uniform(*h)
            m.box((0.5, 0.5, tall), (x + q * 0.7, y + (q % 2) * 0.8, tall / 2), blade, 2, skip="b")
        if tops and n % 2:
            m.box((1.4, 1.4, 0.7), (x + 0.7, y, h[1] + 0.2), tops[n % len(tops)], 1.4)


def pebbles(m, rnd, spots, mats, size=(0.8, 1.8)):
    for n, (x, y) in enumerate(spots):
        for q in range(2):
            s = rnd.uniform(*size) * (1 - q * 0.4)
            m.box((s, s, s * 0.6), (x + q * s, y - q * 0.7, s * 0.25), mats[n % len(mats)], 2, rz(rnd.uniform(0, 90)), skip="b")


# ================================================================== 1: Amber Meadow
def stage1(st):
    rnd = random.Random(101)
    pts, field = trail_of([(0, -68), (10, -46), (-8, -24), (-20, -2), (4, 20), (16, 40), (0, 60)])
    st.a.extra["trail"] = [[round(x, 1), round(y, 1)] for x, y in pts]
    m = st.mesh("Floor")
    floor_mesh(m, field, checker("honeyA", "honeyB"), checker("creamA", "creamB"), "honeyEdge")
    tufts(m, rnd, scatter(rnd, field, 34), "honeyDrip", ("orange", "white", "red", "yellow"))
    pebbles(m, rnd, scatter(rnd, field, 14), ("ambA", "boneD", "ambB"))
    for x, y in scatter(rnd, field, 5, 6, 40):  # half-buried ribs, low
        a = rnd.uniform(0, 180)
        for k in range(4):
            o = V((x, y, 0)) + rz(a) @ V((k * 1.4 - 2, 0, 0))
            m.box((0.7, 3.6 - abs(k - 1.5) * 0.7, 0.6), o + V((0, 0, 0.25)), "bone", 2, rz(a), skip="b")
    st.model(m, place=True)

    hs = {}
    for s, letter in ((-1, "L"), (1, "R")):
        m = st.mesh("Wall" + letter)
        hs[s] = columns(m, s, lambda o, j, s=s: 4 + o // 2 * 2 + (o > 0) + round(wobble((o // 2, j // 3, 11 + s), 0.9) * 3.2),
                        lambda o, j, k, h, s=s: "honeyA" if k == h - 1 else ("ambA", "ambB")[(o + j + k + (s > 0)) % 2], 3, shell=False)
        fringe(m, s, hs[s], rnd, "honeyDrip")
        r = random.Random(17 + s)
        for n in range(9):  # amber lumps breaking out of the rock
            y, z = -60 + n * 13.5 + r.uniform(-3, 3), r.uniform(3, 12)
            for q in range(3):
                size = (r.uniform(1.4, 2.6), r.uniform(1.4, 2.6), r.uniform(2.4, 4.5))
                turn = rx(math.degrees(r.uniform(-0.5, 0.5))) @ ry(-s * math.degrees(r.uniform(0.2, 0.7)))
                m.box(size, (s * (59.6 + r.uniform(-0.4, 0.8)), y + r.uniform(-2.4, 2.4), z + r.uniform(-1.6, 1.6)),
                      "amberC" if q == 0 else "amberS", 2, turn)
        for n in range(16):  # flowers on the ledges
            y = r.uniform(-64, 56)
            z = wall_top(hs[s], 0, y)
            m.box((2.2, 2.2, 1.0), (s * 61.6, y, z + 0.5), ("orange", "yellow", "white")[n % 3], 2.2, skip="b")
        st.model(m, place=True)
    wall_solid(st)

    def posts(m, x, y, s):
        m.box((2, 2, 33), (x, y, 16.5), "wood", 4)
        m.box((3.4, 3.4, 1.2), (x, y, 33.4), "woodD", 3.4)
        m.box((4.4, 4.4, 2), (x, y, 1), "stoneB", 2.2)
        m.box((2.4, 2.4, 2.4), (x, y, 35.2), "amberS", 2.4, rz(45))
        m.box((1.4, 1.4, 1.6), (x, y, 37.2), "amberC", 2)

    def emblem(v):
        v.fill((-5, 0, -5), (5, 0, 5), lambda i, j, k: math.hypot(i, k) <= 5.2,
               lambda i, j, k: "dark" if math.hypot(i, k) > 4.2 else "amberC" if abs(wobble((i, 1, k), 0.4, 4)) < 0.09 else "boneD" if i + k > 3 else "ambB")

    banner(st, "orange", "cream", emblem, posts, lambda i: 2.4, flags=["orange", "cream", "yellow", "white"])

    m = st.mesh("Poles")
    for s in (-1, 1):
        for y in POLES_Y:
            m.box((1.4, 1.4, 20), (s * 57, y, 10), "wood", 4)
            m.box((5, 1, 1), (s * 56, y, 18.6), "woodD", 4)
            m.box((1.8, 1.8, 2.2), (s * 54, y, 16.8), "bulb", 2)
    pole_posts(st)
    for s, a, b in spans():
        rope(m, (s * 57, a, 19.6), (s * 57, b, 19.6), 2.2)
        bunting(m, (s * 56, a, 18.4), (s * 56, b, 18.4), 3, ["orange", "cream", "red", "yellow"], segs=10)
    st.model(m, place=True)

    # props
    m = st.mesh("AmberCluster")
    for p, size, h, a in (((0, 0), 2.6, 7, 8), ((2.6, 0.6), 1.8, 4.6, -20), ((-2.4, 0.8), 1.9, 5.2, 22), ((0.6, 2.2), 1.2, 2.8, -10)):
        turn = ry(a) @ rz(a * 2)
        m.box((size, size, h), V((*p, h / 2 - 0.2)), "amberS", 2.6, turn)
        m.box((size * 0.6, size * 0.6, size * 0.8), V((*p, h / 2 - 0.2)) + turn @ V((0, 0, h / 2 + size * 0.3)), "amberC", 2, turn)
    pebbles(m, rnd, [(-3.6, 1.6), (2.6, 2.4), (4.2, -0.6)], ("ambA", "ambB"), (1.2, 2.2))
    cluster = st.model(m)
    for s in (-1, 1):
        for n, y in enumerate((-58, -24, 6, 34)):
            st.put(cluster, (s * 57.5, y + s * 4, 0), face_lane(s), 0.85 + (n % 2) * 0.35)
            st.block(s, y + s * 4, 4.5, 6, 5)

    m = st.mesh("Ammonite")  # a giant spiral shell fossil leaning on the wall
    m.box((12, 2.6, 2.2), (0, 0, 1.1), "ambB", 3)
    v = Vox(7)
    disc(v, 7.8, "woodD", 0)
    for k in range(260):  # one coil, growing wider as it turns, with a dark gap between the turns
        t = k / 259
        a, r = t * TAU * 2.0, 1.0 + t * 6.2
        cx, cz, q = math.cos(a) * r, math.sin(a) * r, 0.4 + t * 0.65
        for i in range(math.floor(cx - q), math.ceil(cx + q) + 1):
            for kk in range(math.floor(cz - q), math.ceil(cz + q) + 1):
                if math.hypot(i - cx, kk - cz) <= q and math.hypot(i, kk) <= 7.8:
                    v.cells[i, 1, kk] = "bone" if (k // 14) % 2 else "boneD"
    v.emit(m, 0.9, (0, -0.4, 8.6), tile=1.8, vary=0.05)
    shell = st.model(m)
    st.put(shell, (-59, 20, 0), -90)
    st.put(shell, (59, -34, 0), 90)
    st.block(-1, 20, 2.6, 12, 14)
    st.block(1, -34, 2.6, 12, 14)

    a = trees(st, "AmberTree", ("autA", "autB", "autC"), "woodD", 30, 14, 2.6, 7)
    b = trees(st, "AmberTreeSmall", ("autC", "autA", "autB"), "woodD", 22, 10, 2.4, 9, 2)
    for s in (-1, 1):
        for n, y in enumerate((-56, -28, -4, 24, 46)):
            y += 5 * s
            o = 2 if n % 2 == 0 else 1
            st.put(a if n % 2 == 0 else b, (s * (62 + o * 4), y, wall_top(hs[s], o, y) - 0.5), n * 90 + s * 30, 0.9 + (n % 3) * 0.08)


# ================================================================== 2: Tar Pits
def tar_puddle(m, x, y, r, rnd):
    """A glossy pool made of overlapping slabs, with a violet lip and fat bubbles."""
    parts = ((0, 0, 1.5, 1.1), (0.55, 0.45, 0.9, 0.8), (-0.6, -0.35, 0.8, 0.9), (0.2, -0.6, 0.7, 0.6))
    for k, (dx, dy, w, d) in enumerate(parts):
        flat(m, x + dx * r, y + dy * r, w * r + 1.8, d * r + 1.8, "tarShine", 0.06 + k * 0.03, shade=0)
    for k, (dx, dy, w, d) in enumerate(parts):
        flat(m, x + dx * r, y + dy * r, w * r + 0.5, d * r + 0.5, "tar", 0.19 + k * 0.03, shade=0)
    flat(m, x - r * 0.25, y + r * 0.18, r * 0.6, r * 0.14, "tarShine", 0.34, 20, 2)
    flat(m, x + r * 0.3, y - r * 0.22, r * 0.25, r * 0.1, "tarShine", 0.34, 20, 2)
    for n in range(max(3, int(r / 1.5))):
        q = rnd.uniform(0.8, 2.1)
        p = V((x + rnd.uniform(-0.6, 0.6) * r, y + rnd.uniform(-0.45, 0.45) * r, q * 0.2))
        m.box((q, q, q * 0.5), p, "tar", 2, skip="b")
        m.box((q * 0.66, q * 0.66, q * 0.3), p + V((0, 0, q * 0.4)), "tar", 2, skip="b", shade=2)
        m.box((q * 0.28, q * 0.28, 0.14), p + V((-q * 0.14, q * 0.14, q * 0.58)), "tarShine", 2, skip="b", shade=2)


def tusk(m, base, direction, length, thick, rise=0.9, seg=7, mat="bone"):
    """A curved tapering tusk from `base`, heading `direction` and bending upwards."""
    p = V(base)
    d = V(direction).normalized()
    for k in range(seg):
        t = k / seg
        d2 = (d + UP * rise * t * 1.6).normalized()
        q = p + d2 * (length / seg)
        th = thick * (1 - t * 0.75)
        m.beam(p - d2 * th * 0.25, q + d2 * th * 0.25, th, mat if k else "boneD", 3)
        p = q


def stage2(st):
    rnd = random.Random(202)
    pts, field = trail_of([(0, -68), (-12, -44), (-18, -20), (0, 0), (16, 18), (8, 42), (0, 60)])
    st.a.extra["trail"] = [[round(x, 1), round(y, 1)] for x, y in pts]
    m = st.mesh("Floor")

    def ground_fn(x, y, s):
        big = wobble((x // 4 * 4, y // 4 * 4, 0), 0.07, 2.0)
        return ("tarGA" if big > -0.02 else "tarGB"), (2 if big > 0.3 else 0 if big < -0.32 else 1), uv(x, y, s)

    floor_mesh(m, field, ground_fn)
    cracks(m, rnd, field, 70, "crack", 0.8)
    for x, y, r in ((-38, -52, 9), (34, -38, 11), (-40, -6, 12), (40, 6, 8), (-34, 34, 8), (36, 42, 12), (-2, 30, 6), (20, -60, 6), (8, -28, 7)):
        if field(x, y) > r * 0.45:
            tar_puddle(m, x, y, r, rnd)
    pebbles(m, rnd, scatter(rnd, field, 16), ("tarWC", "boneD", "tarWA"))
    for x, y in scatter(rnd, field, 8, 4):
        a = rnd.uniform(0, 180)
        m.box((4.2, 0.8, 0.6), (x, y, 0.3), "bone", 2, rz(a), skip="b")
        for q in (-2.2, 2.2):
            o = V((x, y, 0.35)) + rz(a) @ V((q, 0, 0))
            m.box((0.9, 1.5, 0.7), o, "bone", 2, rz(a), skip="b")
    st.model(m, place=True)

    # the trail is a plank boardwalk
    m = st.mesh("Boardwalk")
    for n, ((x, y), a) in enumerate(along(pts, 2.6)):
        jitter = (hashed(n, 1) - 0.5) * 6
        w = 11.6 + hashed(n, 2) * 1.6
        m.box((2.3, w, 0.5), (x, y, 0.3 + hashed(n, 3) * 0.12), ("woodL", "wood", "woodL", "woodD")[n % 4], 4, rz(a + jitter), skip="b")
        for side in (-1, 1):
            o = V((x, y, 0.66)) + rz(a + jitter) @ V((0, side * (w / 2 - 0.9), 0))
            m.box((0.45, 0.45, 0.2), o, "dark", 1, rz(a), skip="b")
            if n % 4 == 0:
                o = V((x, y, 0)) + rz(a) @ V((0, side * 7.4, 0))
                m.box((1.1, 1.1, 1.0), o + V((0, 0, 0.5)), "woodD", 2, rz(a), skip="b")
    st.model(m, place=True)

    hs = {}
    for s, letter in ((-1, "L"), (1, "R")):
        m = st.mesh("Wall" + letter)

        def height(o, j, s=s):  # slumped rounded mounds
            hump = max(0.0, math.sin(j * 0.52 + s * 1.3)) ** 0.6
            return 3 + min(o, 3) * 0.7 + hump * (2.2 + min(o, 2) * 0.6) + round(wobble((o, j // 2, 31 + s), 0.7) * 1.4)

        def colour(o, j, k, h):
            if k == h - 1:
                return "tarTop" if wobble((o, j, 3), 0.45) > -0.1 else "tarWC"
            band = k + round(wobble((o, j, 9), 0.18) * 1.2)
            return "tarWC" if band % 4 == 2 else "tarWB" if band % 4 in (0, 3) else "tarWA"

        hs[s] = columns(m, s, height, colour, 5)
        r = random.Random(52 + s)
        for c, n, t, o, j, drop in edges_of(s, hs[s], 3):  # tar oozing over the edges
            flow = wobble((j * 0.9, o * 3.1, s), 0.55, 4.0)
            if flow > 0.02:
                for q in (-1, 1):
                    length = r.uniform(1.2, 3.0) + max(0, flow - 0.1) * 16
                    length = min(length, c.z - 0.3)
                    hang(m, c + t * q, n, t, 2.0, length, 0.9, "tar", 1, 0.4, 0.25)
                    if r.random() < 0.45:  # a wet highlight running down the drip
                        hang(m, c + t * (q - 0.45), n, t, 0.35, length * 0.8, 0.2, "tarShine", 2, 0.95, -0.5)
                    m.box((1.0 + abs(n.x) * 0.2, 1.0 + abs(n.y) * 0.2, 1.1), c + t * q + n * 0.75 + V((0, 0, -length + 0.4)), "tarShine" if r.random() < 0.3 else "tar", 2)
                m.box((3.9, 3.9, 0.5), c - n * 1.9 + V((0, 0, 0.25)), "tar", 4, skip="b")
        for n, y in enumerate((-55, -26, 4, 33)):  # pools of tar at the foot
            tar_puddle(m, s * 57, y + s * 6, 4.2, r)
        for n, y in enumerate((-40, -8, 22, 50)):  # mammoth tusks bursting out of the wall
            y += s * 5
            z = 3 + (n % 2) * 7
            tusk(m, (s * 65, y - 3, z), (-s * 1.0, -0.3, -0.05), 14, 3.2, 0.75)
            if n % 2 == 0:
                tusk(m, (s * 65, y + 3, z), (-s * 1.0, 0.3, -0.05), 14, 3.2, 0.75)
            m.box((2.4, 9, 5), (s * 60.6, y, z), "tar", 4)
        for n in range(8):  # dino bones laid into the rock
            y, z = -58 + n * 15 + r.uniform(-3, 3), r.uniform(7, 13)
            a = r.uniform(-50, 50)
            turn = rx(a)
            m.box((0.9, 7, 1.1), (s * 59.8, y, z), "bone", 2, turn)
            for q in (-3.6, 3.6):
                m.box((1.1, 1.8, 2.2), V((s * 59.8, y, z)) + turn @ V((0, q, 0)), "bone", 2, turn)
        st.model(m, place=True)
    wall_solid(st)

    def posts(m, x, y, s):  # banner held by two giant tusks
        tusk(m, (x + s * 3.0, y, 0.5), (-s * 0.28, 0, 1), 24, 4.6, 0.15, 6)
        m.box((2.2, 2.2, 31), (x, y, 15.5), "woodD", 4)
        tusk(m, (x, y, 31), (s * 0.5, 0, 1), 11, 2.6, 0.2, 5)
        m.box((5.6, 5.6, 1.8), (x + s * 2, y, 0.9), "tar", 4)
        for z in (9, 19):
            m.box((3.2, 3.2, 1.0), (x, y, z), "boneD", 3)
        m.box((0.3, 0.3, 3), (x - s * 2.6, y - 0.6, 29.5), "dark", 1)
        m.box((2.2, 2.2, 0.6), (x - s * 2.6, y - 0.6, 28.2), "woodD", 2)
        m.box((1.6, 1.6, 1.9), (x - s * 2.6, y - 0.6, 27.0), "lantern", 2)
        m.box((2.2, 2.2, 0.5), (x - s * 2.6, y - 0.6, 25.8), "woodD", 2)

    def emblem(v):  # a horned skull
        rows_art(v, ["b.........b", "bb.......bb", ".bb.bbb.bb.", "..bbbbbbb..", "..bkkbkkb..", "..bkkbkkb..", "...bbkbb...", "...bbbbb...", "....bbb....",
                     "....b.b....", "..........."], {"b": "bone", "k": "dark"})
        disc(v, 5.4, "tar", 1)

    banner(st, "purple", "orange", emblem, posts, lambda i: (1.2, 3.4, 2.0, 4.0, 1.6)[i % 5], bar="woodD", flags=["orange", "purple", "bone"])

    m = st.mesh("Poles")  # crooked dark posts with hanging lanterns
    for s in (-1, 1):
        for y in POLES_Y:
            m.beam((s * 57.4, y, 0), (s * 56.6, y, 9), 1.8, "woodD", 4)
            m.beam((s * 56.6, y, 8.6), (s * 57.4, y, 18), 1.5, "woodD", 4)
            m.beam((s * 57.4, y, 17.4), (s * 54, y, 19.4), 1.0, "woodD", 4)
            m.box((0.25, 0.25, 2.6), (s * 54, y, 18.1), "dark", 1)
            m.box((2.4, 2.4, 0.6), (s * 54, y, 16.7), "dark", 2.4)
            m.box((1.8, 1.8, 2.0), (s * 54, y, 15.4), "lantern", 2)
            m.box((2.4, 2.4, 0.5), (s * 54, y, 14.2), "dark", 2.4)
    pole_posts(st)
    for s, a, b in spans():
        bunting(m, (s * 57, a, 17.8), (s * 57, b, 17.8), 3.4, ["purple", "orange"], 2.4, segs=7)
    st.model(m, place=True)

    # on top of the walls
    m = st.mesh("RibCage")
    for k in range(5):
        y = -8 + k * 4
        h = 12 - abs(k - 2) * 1.6
        for side in (-1, 1):
            p = V((side * 6.5, y, 0))
            for q in ((side * 7.5, y, h * 0.45), (side * 5.5, y, h * 0.85), (side * 1.4, y, h)):
                m.beam(p, q, 1.5, "bone", 3)
                p = V(q)
        m.box((3, 2.6, 2), (0, y, h), "boneD", 2)
    ribs = st.model(m)
    m = st.mesh("DeadTree")
    m.box((3.2, 3.2, 12), (0, 0, 6), "woodD", 4)
    for a, z, length in ((0, 9, 8), (130, 11, 7), (250, 7, 6), (60, 12, 9)):
        tip = V((0, 0, z)) + rz(a) @ V((length * 0.7, 0, length * 0.7))
        m.beam((0, 0, z), tip, 1.6, "woodD", 3)
        m.beam(tip, tip + rz(a + 50) @ V((2.6, 0, 2.6)), 0.9, "woodD", 3)
    dead = st.model(m)
    m = st.mesh("MammothSkull")  # half sunk in tar; front +Y, tusks sweeping sideways along the wall
    tar_puddle(m, 0, 0.6, 3.6, rnd)
    v = Vox(21)
    v.ellipsoid((0, 0, 3.4), (3.4, 2.2, 3.6), "bone")
    v.ellipsoid((0, -0.2, 6.2), (2.4, 1.8, 2.0), "bone")
    v.box((-1, 1, 0), (1, 2, 3), "boneD")
    for side in (-1, 1):
        v.carve((side * 2.0, 2.2, 4.4), (1.1, 1.4, 1.1), "dark")
    v.cells = {p: c for p, c in v.cells.items() if p[2] >= 0}
    v.emit(m, 1.0, (0, -0.6, 0.6), tile=2, floor=0, vary=0.1)
    for side in (-1, 1):
        pts = [V((side * 1.6, 1.6, 2.2)), V((side * 4.2, 2.6, 0.9)), V((side * 7.0, 2.8, 1.6)), V((side * 8.6, 2.4, 3.8)), V((side * 8.6, 1.8, 6.4)), V((side * 7.4, 1.4, 8.0))]
        for k, (a, b) in enumerate(zip(pts, pts[1:])):
            m.beam(a, b, 1.7 - k * 0.22, "boneD" if k == 0 else "bone", 3)
    skull = st.model(m)
    for s in (-1, 1):
        for y in ((-46, 16) if s < 0 else (-12, 44)):
            st.put(skull, (s * 57.4, y, 0), face_lane(s), 0.92)
            st.block(s, y, 5, 8, 7)

    for s in (-1, 1):
        for n, y in enumerate((-52, -18, 16, 46)):
            y += s * 7
            z = wall_top(hs[s], 1, y) - 0.5
            if (n + (s > 0)) % 2:
                st.put(ribs, (s * 68, y, z), s * 12, 1.0)
            else:
                st.put(dead, (s * 66, y, z), n * 77 + s * 40, 1.25)


# ================================================================== 3: Fern Valley
def frond(m, base, heading, length, lift, width, mat, seg=4):
    """A fern frond: a stem arching out and down, with a pair of leaflets per step."""
    p = V(base)
    out = rz(heading) @ V((1, 0, 0))
    for k in range(seg):
        t = (k + 1) / seg
        q = V(base) + out * length * t + UP * (lift * 4 * (t * 0.62) * (1 - t * 0.62))
        d = q - p
        w = width * (1 - t * 0.7) + 0.5
        side = d.normalized().cross(UP).normalized()
        turn = d.to_track_quat("X", "Z").to_matrix()
        m.box((d.length * 1.12, 0.6, 0.45), (p + q) / 2, "fernA", 8, turn, skip="bk")
        for sd in (-1, 1):
            m.box((d.length * 0.8, w, 0.35), (p + q) / 2 + side * sd * (w / 2 + 0.15), mat, 4, turn, skip="rl")
        p = q


def giant_fern(st, thing, spec, mats):
    m = st.mesh(thing)
    for n, (heading, length, lift, width) in enumerate(spec):
        frond(m, (0, 0, 0.8), heading, length, lift, width, mats[n % len(mats)])
    m.box((2.4, 2.4, 2.2), (0, 0, 1.0), "jrockB", 2.4)
    return st.model(m)


def stage3(st):
    rnd = random.Random(303)
    pts, field = trail_of([(0, -68), (14, -46), (19, -24), (-2, -6), (-18, 14), (-10, 40), (0, 60)])
    st.a.extra["trail"] = [[round(x, 1), round(y, 1)] for x, y in pts]
    m = st.mesh("Floor")

    def ground_fn(x, y, s):  # soft round patches of deep green and lime instead of a checker
        cx, cy = x // 4 * 4 + 2, y // 4 * 4 + 2
        w = wobble((cx, cy, 0), 0.065, 7.0)
        mat = "fernL" if w > 0.18 else "fernA" if w < -0.16 else "fernB"
        return mat, 1, uv(x, y, s)

    floor_mesh(m, field, ground_fn)
    for n, ((x, y), a) in enumerate(along(pts, 4.6)):  # mossy stepping slabs
        flat(m, x, y, 6.4, 14, "jrockA", 0.04, a)
        parts = ((-3.4, 6.2), (3.4, 6.2)) if n % 2 else ((-4.6, 3.8), (0.2, 5.2), (5, 3.6))
        for off, w in parts:
            o = V((x, y, 0.22)) + rz(a) @ V(((hashed(n, off) - 0.5) * 0.8, off, 0))
            m.box((4.0, w - 0.5, 0.45), o, "slabA" if hashed(n, off, 2) > 0.45 else "slabB", 4, rz(a + (hashed(n, off, 3) - 0.5) * 14), skip="b")
            if hashed(n, off, 5) > 0.7:
                m.box((1.6, 1.4, 0.2), o + V((0.8, 0.6, 0.3)), "fernB", 2, rz(a), skip="b")
    tufts(m, rnd, scatter(rnd, field, 34), "fernL", ("pink", "white", "yellow", "purple"), (0.8, 2.0))
    for x, y in scatter(rnd, field, 14, 5):  # small flat ferns
        for k in range(5):
            a = k * 72 + hashed(x, y) * 60
            o = V((x, y, 0.5)) + rz(a) @ V((1.8, 0, 0))
            m.box((3.4, 1.1, 0.4), o, ("fernL", "fernA")[int(hashed(y, x) * 2)], 2, rz(a) @ ry(-12), skip="b")
    st.model(m, place=True)

    hs = {}
    falls = {-1: (6, 22), 1: (13, 28)}
    for s, letter in ((-1, "L"), (1, "R")):
        m = st.mesh("Wall" + letter)

        def height(o, j, s=s):
            if any(abs(j - f) <= 1 for f in falls[s]):
                return (1 if o == 0 else 7 if o < 3 else 9)  # the waterfall's notch
            return 5 + min(o, 4) + round(wobble((o // 2, j // 2, 71 + s), 0.75) * 3.4) + (o > 0)

        def colour(o, j, k, h):
            if k == h - 1:
                return "fernL" if wobble((o, j, 2), 0.35) > 0.1 else "fernB"
            if wobble((o, j * 0.8, k * 1.3), 0.3, 5.0) > 0.22:
                return "fernA"  # moss patches on the cliff face
            return ("jrockA", "jrockB")[(o + j + k) % 2]

        hs[s] = columns(m, s, height, colour, 8)
        r = random.Random(73 + s)
        fringe(m, s, hs[s], r, "fernB", (0.8, 1.2, 1.8, 2.4), 3, 0.62)
        for c, n, t, o, j, drop in edges_of(s, hs[s], 1):  # hanging vines
            if r.random() > 0.3 or any(abs(j - f) <= 1 for f in falls[s]):
                continue
            q = r.uniform(-1.4, 1.4)
            length = min(r.uniform(5, 15), c.z - 1)
            hang(m, c + t * q, n, t, 0.55, length, 0.45, "fernA", 1, 0.8)
            for k in range(int(length // 2.6)):
                leaf = c + t * (q + (0.55 if k % 2 else -0.55)) + n * 1.0 - V((0, 0, 1.6 + k * 2.6))
                m.box((0.7 + abs(t.x) * 0.8, 0.7 + abs(t.y) * 0.8, 1.0), leaf, ("fernL", "fernB")[k % 2], 2)
        for f in falls[s]:  # water pouring out of the notch into a pool
            y = -66 + 4 * f
            top = 7 * 4
            face = "r" if s > 0 else "l"
            streams = ((-4.4, 2.4, 63.6, "waterD"), (-2.0, 2.6, 63.0, "water"), (0.6, 2.8, 62.5, "water"), (3.0, 2.2, 63.2, "waterD"), (4.9, 1.6, 63.7, "water"))
            for q, (off, w, x, mat) in enumerate(streams):
                m.box((64.2 - x, w, top - 0.8), (s * (x + (64.2 - x) / 2), y + off, (top - 0.8) / 2), mat, 4, skip=face + "b")
                m.box((3.2, w - 0.3, 0.9), (s * (x + 1.3), y + off, top - 0.5 - (q % 2) * 0.4), "water", 4)
                for k in range(3):  # streaks of foam
                    h = r.uniform(2.4, 5.5)
                    m.box((0.25, 0.55, h), (s * (x - 0.1), y + off + r.uniform(-0.7, 0.7), r.uniform(3, top - 4)), "white", 2, skip=face)
                for k in range(2):
                    c = r.uniform(0.7, 1.3)
                    m.box((c, c, c), (s * (x + r.uniform(0.2, 1.4)), y + off + r.uniform(-0.8, 0.8), top - 0.2), "white", 2)
            m.box((7.6, 13, 0.7), (s * 60.4, y, 0.35), "water", 4, skip="b")
            for k in range(11):
                q = r.uniform(1.0, 2.6)
                m.box((q, q, q * 0.8), (s * r.uniform(59.6, 63), y + r.uniform(-5.4, 5.4), q * 0.3 + 0.3), "white", 2.4, rz(r.uniform(0, 90)), skip="b")
            for off in (-7.4, 7.4):
                m.box((5, 3, 2.6), (s * 59.6, y + off, 1.3), "slabB", 3, rz(r.uniform(-12, 12)), skip="b")
                m.box((3.6, 2.4, 0.8), (s * 59.6, y + off, 2.9), "fernB", 2.4, skip="b")
        for k in range(12):  # leaf clumps growing from the cliff face
            y, z = r.uniform(-64, 56), r.uniform(9, 19)
            if any(abs(y - (-66 + 4 * f)) < 8 for f in falls[s]):
                continue
            for q in range(3):
                m.box((2.2, r.uniform(2, 3.6), 1.2), (s * (59.4 - q * 0.2), y + r.uniform(-2, 2), z + q * 1.0), ("fernL", "fernB", "fernA")[q], 2)
        st.model(m, place=True)
    wall_solid(st)

    def posts(m, x, y, s):  # carved totem poles
        for n, (z, h, w, mat) in enumerate(((0, 3, 5.4, "slabB"), (3, 7, 3.4, "woodD"), (10, 7, 4.0, "wood"), (17, 7, 3.4, "woodD"), (24, 7, 4.0, "wood"), (31, 3, 3.4, "woodD"))):
            m.box((w, w, h), (x, y, z + h / 2), mat, 4)
        for z in (13.5, 27.5):  # carved faces
            for dx in (-0.9, 0.9):
                m.box((0.9, 0.4, 1.0), (x + dx, y - 2.1, z + 1), "dark", 2)
                m.box((0.4, 0.2, 0.5), (x + dx, y - 2.4, z + 1), "yellow", 2)
            m.box((2.6, 0.4, 0.8), (x, y - 2.1, z - 1.2), "dark", 2)
            for dx in (-0.8, 0.8):
                m.box((0.5, 0.3, 0.6), (x + dx, y - 2.3, z - 1.1), "bone", 2)
        for side in (-1, 1):
            m.box((2.6, 1.6, 1.4), (x + side * 2.6, y, 29), "fernB", 2)
            m.box((1.8, 1.2, 1.0), (x + side * 4.0, y, 30), "fernL", 2)
        for a in range(5):
            frond(m, (x, y, 33.5), a * 72 + 15, 6, 2.6, 1.7, ("fernL", "fernB")[a % 2], 3)

    def emblem(v):  # a curled fern leaf
        disc(v, 5.4, "cream", 1)
        rows_art(v, [".....g.....", "....lgl....", "..l.lgl.l..", "..llsgsll..", "...llgll...", ".l.llgll.l.", ".llllgllll.", "..llsgsll..", "....lgl....",
                     ".....g.....", ".....g....."], {"g": "fernA", "l": "fernB", "s": "cream"})

    banner(st, "fernA", "fernL", emblem, posts, lambda i: 4.0 if i % 2 else 1.4, flags=["fernL", "pink", "yellow"])

    m = st.mesh("Poles")  # bamboo with leaf garlands and flowers
    for s in (-1, 1):
        for y in POLES_Y:
            for k in range(5):
                m.box((1.3, 1.3, 3.8), (s * 57, y, 2 + k * 4), "fernL" if k % 2 else "woodL", 4)
                m.box((1.7, 1.7, 0.4), (s * 57, y, 4.0 + k * 4), "woodD", 2)
            for a in (0, 120, 240):
                m.box((3.2, 1.3, 0.4), V((s * 57, y, 20.4)) + rz(a) @ V((1.7, 0, 0)), "fernB", 2, rz(a) @ ry(18))
            m.box((1.4, 1.4, 1.2), (s * 57, y, 21), "pink", 1.4)
    pole_posts(st)
    for s, a, b in spans():
        p = rope(m, (s * 57, a, 19), (s * 57, b, 19), 3.4, "fernA", 0.4, segs=8)
        for k, q in enumerate(p[1:-1]):
            m.box((0.5, 1.7, 1.9), q - V((0, 0, 1.0)), ("fernB", "fernL")[k % 2], 2, rx(20 if k % 2 else -20))
            if k % 3 == 1:
                m.box((1.3, 1.3, 1.3), q, ("pink", "yellow", "white")[k // 3 % 3], 1.4)
    st.model(m, place=True)

    # ferns at the feet of the walls, leaning into the edge strip
    fern = giant_fern(st, "GiantFern", ((90, 4.4, 10, 2.8), (35, 7.0, 9, 2.8), (145, 7.0, 9, 2.8), (65, 4.6, 14, 2.2), (115, 4.6, 14, 2.2),
                                        (8, 8.4, 6, 2.4), (172, 8.4, 6, 2.4)), ("fernL", "fernB"))
    for s in (-1, 1):
        for n, y in enumerate((-60, -30, -2, 24, 50)):
            y += s * 5
            if any(abs(y - (-66 + 4 * f)) < 9 for f in falls[s]):
                continue
            st.put(fern, (s * 60.6, y, 0), face_lane(s) + (n % 3 - 1) * 10, 1.12 + (n % 3) * 0.16)

    m = st.mesh("JungleBloom")  # a huge red flower on a stalk
    m.beam((0, 0, 0), (0, 0.6, 6), 1.1, "fernA", 3)
    for a in range(5):
        m.box((3.4, 2.6, 0.7), V((0, 0.8, 6.4)) + rz(a * 72) @ V((2.2, 0, 0)), "red", 3, rz(a * 72) @ ry(-18))
        m.box((0.9, 0.9, 0.3), V((0, 0.8, 7.2)) + rz(a * 72) @ V((2.8, 0, 0)), "white", 1, rz(a * 72) @ ry(-18))
    m.box((2.2, 2.2, 1.6), (0, 0.8, 6.8), "yellow", 2.2)
    for a in (20, 160, 270):
        m.box((4.0, 2.0, 0.4), rz(a) @ V((2.2, 0, 0)) + V((0, 0, 1.4)), "fernB", 3, rz(a) @ ry(-25))
    bloom = st.model(m)
    for x, y, q in ((-57, -46, 1.0), (-57, 12, 0.75), (57, -14, 0.9), (57, 40, 1.0), (57.5, -56, 0.7)):
        st.put(bloom, (x, y, 0), face_lane(1 if x > 0 else -1), q)

    a = trees(st, "JungleTree", ("fernB", "fernA", "fernL"), "woodD", 30, 17, 2.8, 14, 2)
    m = st.mesh("Palm")
    p = V((0, 0, 0))
    for k in range(6):
        q = p + V((0.5 * k, 0, 4.2))
        m.beam(p, q + V((0, 0, 0.5)), 2.8 - k * 0.2, "woodD" if k % 2 else "wood", 3)
        p = q
    for k in range(8):
        frond(m, p, k * 45 + 10, 12, 5.0, 2.6, ("fernL", "fernB")[k % 2], 4)
    for dx, dy in ((1.2, 0), (-0.8, 1), (-0.4, -1.2)):
        m.box((1.6, 1.6, 1.6), p + V((dx, dy, -1.2)), "boneD", 1.6)
    palm = st.model(m)
    for s in (-1, 1):
        for n, y in enumerate((-54, -26, 2, 30, 52)):
            y += s * 3
            o = 2 if n % 2 == 0 else 1
            z = wall_top(hs[s], o, y)
            if z < 20:
                y += 10
                z = wall_top(hs[s], o, y)
            if n % 2 == 0:
                st.put(a, (s * (62 + o * 4), y, z - 6), n * 80 + s * 25, 0.85 + (n % 3) * 0.1)
            else:
                st.put(palm, (s * (62 + o * 4), y, z - 0.5), 180 if s > 0 else 0, 0.95)


# ================================================================== 4: Volcano Ridge
def stage4(st):
    rnd = random.Random(404)
    pts, field = trail_of([(0, -68), (-9, -50), (15, -30), (-15, -8), (15, 14), (-9, 38), (0, 60)])
    st.a.extra["trail"] = [[round(x, 1), round(y, 1)] for x, y in pts]
    m = st.mesh("Floor")

    def ground_fn(x, y, s):  # staggered 8 by 4 basalt slabs
        row = y // 4
        shift = 4 if row % 2 else 0
        i = (x + shift) // 8
        q = hashed(i, row)
        return ("lavaA" if q > 0.45 else "lavaB"), (2 if q > 0.86 else 1), uv(x + shift, y, s, 8, 4)

    floor_mesh(m, field, ground_fn, checker("ashA", "ashB"), "basB", 0.4)
    cracks(m, rnd, field, 22, "lava", 0.5, (4, 9), 0.08, "crust", 1.6)
    for x, y in scatter(rnd, field, 9, 6):  # small lava pools ringed with black rock
        r = rnd.uniform(1.8, 3.2)
        flat(m, x, y, r * 1.6, r * 1.3, "crust", 0.11, 15)
        flat(m, x, y, r * 0.95, r * 0.75, "lava", 0.18, 15)
        for k in range(8):
            a = TAU * k / 8
            m.box((1.4, 1.4, 0.8), (x + math.cos(a) * r, y + math.sin(a) * r * 0.85, 0.35), "basB", 2, rz(k * 31), skip="b")
    pebbles(m, rnd, scatter(rnd, field, 24), ("basA", "basB", "smokeB"), (1.0, 2.0))
    st.model(m, place=True)

    hs = {}
    falls = {-1: (8, 24), 1: (15, 29)}
    peaks = {s: (-40 + s * 9, 2 + s * 9, 42 + s * 9) for s in (-1, 1)}  # where the volcanoes stand
    for s, letter in ((-1, "L"), (1, "R")):
        m = st.mesh("Wall" + letter)
        r = random.Random(41 + s)
        heights = {}
        # organ-pipe basalt: narrow columns in three ranks, each its own height
        for rank, (x0, depth, low, high) in enumerate(((60, 4, 6, 24), (64, 6, 18, 34), (70, 14, 24, 42))):
            width = (3.2, 4.0, 6.4)[rank]
            count = int(128 / width)
            for k in range(count):
                y = -68 + width * (k + 0.5)
                wave = 0.5 + 0.5 * math.sin(k * (0.42, 0.5, 0.8)[rank] + s * 2 + rank * 1.7)
                h = round((low + (high - low) * (wave * 0.65 + r.random() * 0.35)) / 2) * 2
                fall = any(abs(y - (-66 + 4 * f)) < 3.5 for f in falls[s])
                if fall and rank == 0:
                    h = 4
                jut = r.choice((0, 0, 0.5, 1.0)) if rank == 0 and not fall else 0
                x = x0 - jut + (depth + jut) / 2
                if rank == 1 and fall:
                    h = 26
                if rank == 2 and any(abs(y - py) < 13 for py in peaks[s]):
                    h = 18
                if rank == 1 and not fall and any(abs(y - py) < 8 for py in peaks[s]):
                    h = min(h, 22)
                c = Cull(m, s)
                mat = ("basA", "basB")[(k + rank) % 2]
                if (k * 7 + rank * 3) % 11 in (0, 1):
                    mat = "smokeB"  # ash-purple columns break up the red
                prism(c, (s * x, y, 0), (depth + jut, width - 0.12, h), mat, "smokeA" if mat == "smokeB" else "basTop")
                if rank < 2 and not fall and r.random() < 0.14:  # hot fissure down a column
                    zz = r.uniform(3, max(4, h - 8))
                    for q in range(3):
                        c.box((0.25, 0.45, 2.2), (s * (x0 - jut - 0.05), y + (0.45 if q % 2 else -0.1), zz + q * 1.9), "lava", 2)
                heights[rank, k] = (s * x, y, h)
                if rank == 0 and r.random() < 0.3 and not fall:  # broken stumps at the foot
                    hh = r.choice((2, 3, 4.5))
                    prism(c, (s * 58.6, y + r.uniform(-1, 1), 0), (2.6, 2.6, hh), mat, "basTop")
        hs[s] = heights
        for f in falls[s]:  # lava falls in a crusted channel
            y = -66 + 4 * f
            face = "r" if s > 0 else "l"
            m.box((0.6, 4.6, 25), (s * 63.8, y, 16), "crust", 4, skip=face)
            m.box((0.5, 2.0, 25), (s * 63.4, y, 16), "lava", 4, skip=face)
            for k in range(5):
                m.box((0.7, 1.2, 1.8), (s * 63.3, y + (-1.9 if k % 2 else 1.9), 5 + k * 4.6), "lava", 2, skip=face)
            m.box((5, 6, 1.2), (s * 62, y, 26.4), "crust", 3)
            m.box((3.6, 3.4, 0.4), (s * 61.6, y, 27.2), "lava", 4, skip="b")
            m.box((8, 9, 0.6), (s * 60, y, 4.3), "crust", 4, skip="b")
            m.box((5, 6, 0.4), (s * 59.6, y, 4.7), "lava", 4, skip="b")
            prism(Cull(m, s), (s * 60.5, y, 0), (7, 8, 4), "basB", "basTop")
            for off in (-5.2, 5.2):
                m.box((4, 2.4, 2.2), (s * 58.6, y + off, 1.1), "basB", 3, rz(r.uniform(-20, 20)), skip="b")
        st.model(m, place=True)
    wall_solid(st)

    def height_at(s, rank, y):
        width = (3.2, 4.0, 6.4)[rank]
        k = max(0, min(int(128 / width) - 1, int((y + 68) / width)))
        return hs[s][rank, k][2]

    def posts(m, x, y, s):  # stacked basalt pillars with fire bowls
        for z, h, w, mat in ((0, 9, 5.2, "basB"), (9, 9, 4.0, "basA"), (18, 9, 3.4, "basB"), (27, 6, 2.8, "basA")):
            m.box((w, w, h), (x, y, z + h / 2), mat, 4)
            m.box((w + 0.6, w + 0.6, 0.7), (x, y, z + h), "basTop", 4)
        m.box((4.8, 4.8, 1.2), (x, y, 33.8), "dark", 2.4)
        for dx, dy, h, mat in ((0, 0, 4.0, "lava"), (-1.3, 0.6, 2.2, "crust"), (1.2, -0.7, 2.8, "crust")):
            m.box((1.4, 1.4, h), (x + dx, y + dy, 34.4 + h / 2), mat, 2, rz(45))
        for z0, face in ((2.0, 2.6), (11.0, 2.0), (20.0, 1.7)):  # glowing cracks in the pillar faces
            for q, dx in enumerate((-0.2, 0.35, 0.0)):
                m.box((0.45, 0.2, 2.0), (x + dx, y - face - 0.05, z0 + q * 1.8), "lava", 2)

    def emblem(v):  # an erupting volcano
        disc(v, 5.4, "cream", 1)
        rows_art(v, ["..o..y.....", "...o..o.y..", "....yoy....", "....ooo....", "...koooyk..", "...kkokkk..", "..kkkokkkk.", "..kkkookkk.", ".kkkkkokkk.",
                     ".kkkkkkkkk.", "..........."], {"o": "orange", "y": "yellow", "k": "basB"})

    banner(st, "red", "yellow", emblem, posts, lambda i: (4.6, 1.6, 3.0)[i % 3], bar="basB", flags=["red", "orange", "yellow"])

    m = st.mesh("Poles")  # black iron torches joined by chains
    for s in (-1, 1):
        for y in POLES_Y:
            m.box((2.8, 2.8, 2), (s * 57, y, 1), "basB", 2.8, skip="b")
            m.box((1.1, 1.1, 16), (s * 57, y, 10), "dark", 4)
            for z in (5, 13):
                m.box((1.7, 1.7, 0.7), (s * 57, y, z), "metal", 2)
            m.box((2.8, 2.8, 0.8), (s * 57, y, 18.2), "dark", 2.8)
            for dx in (-1.1, 1.1):
                for dy in (-1.1, 1.1):
                    m.box((0.45, 0.45, 1.6), (s * 57 + dx, y + dy, 19.3), "dark", 2)
            m.box((1.4, 1.4, 2.0), (s * 57, y, 19.6), "lava", 2, rz(45))
            m.box((0.8, 0.8, 1.2), (s * 57, y, 21.2), "yellow", 2, rz(45))
    pole_posts(st)
    for s, a, b in spans():
        p = rope(m, (s * 57, a, 17), (s * 57, b, 17), 2.6, "metal", 0.45, segs=8)
        along_y = V((0, 1.3, 0))
        for k, (q0, q1) in enumerate(zip(p, p[1:])):  # swallow-tailed war flags
            if k % 2 == 0:
                continue
            c = (q0 + q1) / 2
            for side in (-1, 1):
                for tail in (-1, 1):
                    m.quad([c - along_y * side, c + V((0, -tail * side * 1.3, -4.2)), c + V((0, -tail * side * 0.2, -2.6)), c + along_y * side],
                           "red" if k % 4 == 1 else "orange", 1)
    st.model(m, place=True)

    m = st.mesh("Volcano")
    v = Vox(44)
    for k in range(15):
        r = 2.6 + (1 - k / 14) ** 1.3 * 5.9
        v.fill((-10, -10, k), (10, 10, k), lambda i, j, kk, r=r: math.hypot(i, j) <= r + wobble((i, j, kk), 0.4, 3) * 1.1,
               lambda i, j, kk: "crust" if kk == 14 else "smokeB" if wobble((i, j, kk), 0.3, 8) > 0.22 else "basB" if (kk // 2) % 2 else "basA")
    v.carve((0, 0, 14.6), (1.9, 1.9, 1.6), "lava")
    for a, start, length in ((-0.3, 14, 11), (1.5, 14, 8), (2.9, 14, 9), (4.4, 14, 13), (5.3, 14, 6)):  # lava running down the sides
        for k in range(start, start - length, -1):
            ring = [p for p in v.cells if p[2] == k]
            if ring:
                tip = max(ring, key=lambda p: (p[0] * math.cos(a) + p[1] * math.sin(a)) - abs(p[1] * math.cos(a) - p[0] * math.sin(a)) * 2)
                v.cells[tip] = "lava" if k > start - 4 else "crust"
    v.emit(m, 1.55, (0, 0, 0.8), tile=3.1, floor=0, vary=0.15)
    volcano = st.model(m)

    m = st.mesh("SmokePuff")
    v = Vox(45)
    for c, r in (((0, 0, 0), (2.6, 2.6, 2.0)), ((1.6, 0.6, 2.4), (3.0, 3.0, 2.4)), ((-0.6, -0.4, 5.6), (3.8, 3.8, 3.0))):
        v.ellipsoid(c, r, lambda i, j, k: "smokeA" if k > 3 or wobble((i, j, k), 0.3) > 0.1 else "smokeB", 0.25)
    v.emit(m, 1.6, (0, 0, 0), vary=0.15)
    smoke = st.model(m)

    for s in (-1, 1):
        for n, y in enumerate(peaks[s]):
            q = 1.0 if n != 1 else 0.82
            st.put(volcano, (s * 72, y, 17.5), n * 70 + s * 20, q)
            if n != 1:
                st.put(smoke, (s * 72, y, 17.5 + 25 * q), n * 40, q * 0.85)

    m = st.mesh("ObsidianShards")
    for x, y, size, h, tx, ty in ((0, 0, 2.4, 9, 6, -10), (2.4, 0.8, 1.6, 6, -8, 22), (-2.2, 0.6, 1.8, 7, -12, -24), (0.8, 2.0, 1.1, 3.6, -26, 10)):
        turn = rx(tx) @ ry(ty)
        m.box((size, size, h), V((x, y, h / 2 - 0.4)), "tar", 3, turn)
        m.box((size * 0.6, size * 0.6, size), V((x, y, h / 2 - 0.4)) + turn @ V((0, 0, h / 2 + size * 0.4)), "dark", 2, turn)
    m.box((1.2, 1.2, 0.5), (-0.6, 3.0, 0.25), "lava", 2, skip="b")
    pebbles(m, rnd, [(-3.6, 1.0), (3.6, 2.2)], ("basA", "crust"), (1.2, 2.0))
    shards = st.model(m)
    for s in (-1, 1):
        for n, y in enumerate((-58, -24, 4, 26, 52)):
            y += s * 5
            if any(abs(y - (-66 + 4 * f)) < 8 for f in falls[s]):
                continue
            st.put(shards, (s * 57, y, 0), face_lane(s), 0.8 + (n % 3) * 0.2)
            st.block(s, y, 5, 6, 6)


def prism(m, base, size, side, top):
    """Upright column: top and four sides, tiled."""
    x, y, z = base
    w, d, h = size
    pts = [(x - w / 2, y - d / 2), (x + w / 2, y - d / 2), (x + w / 2, y + d / 2), (x - w / 2, y + d / 2)]
    for k in range(4):
        (ax, ay), (bx, by) = pts[k], pts[(k + 1) % 4]
        length = math.hypot(bx - ax, by - ay)
        rows = max(1, math.ceil(h / 8))
        for i in range(rows):
            za, zb = z + h * i / rows, z + h * (i + 1) / rows
            m.quad([(ax, ay, za), (bx, by, za), (bx, by, zb), (ax, ay, zb)], side, 1 if k % 2 else 0 if i % 2 else 1,
                   (0, 0, min(1, length / 4), min(1, (zb - za) / 8)))
    m.quad([(*pts[0], z + h), (*pts[1], z + h), (*pts[2], z + h), (*pts[3], z + h)], top, 2 if top else 1, (0, 0, 1, 1))


# ================================================================== 5: Glacier Cavern
def shard(m, base, size, h, mat, tx=0.0, ty=0.0, turn=45):
    """A pointed crystal: a square shaft with a stepped tip."""
    r = rx(tx) @ ry(ty) @ rz(turn)
    b = V(base)
    m.box((size, size, h), b + r @ V((0, 0, h / 2)), mat, 4, r)
    m.box((size * 0.68, size * 0.68, size * 0.9), b + r @ V((0, 0, h + size * 0.45)), mat, 3, r, shade=2)
    m.box((size * 0.34, size * 0.34, size * 0.8), b + r @ V((0, 0, h + size * 1.25)), "iceCap", 2, r)


def icicle(m, c, n, length, width):
    for k, (q, frac) in enumerate(((1.0, 0.45), (0.66, 0.33), (0.34, 0.22))):
        z = c.z - sum((0.45, 0.33, 0.22)[:k]) * length - frac * length / 2
        m.box((width * q, width * q, frac * length), (c.x + n.x * 0.5, c.y + n.y * 0.5, z), "iceW" if k == 2 else "shard", 3, skip="t")


def frozen_art(st, thing, art, cell, glint=True):
    """A creature held in a slab of clear ice. Front faces +Y, back sits against the wall at y 0."""
    m = st.mesh(thing)
    w, h = len(art[0]) * cell + 2.4, len(art) * cell + 2.0
    m.box((w, 1.0, h), (0, 0.5, h / 2 + 0.6), "clear", 4, skip="k", shade=1)
    v = Vox(9)
    for r, line in enumerate(art):
        for c, ch in enumerate(line):
            if ch == ".":
                continue
            v.cells[len(line) // 2 - c, 0, len(art) - 1 - r] = {"f": "frozen", "w": "white", "e": "iceGlow", "d": "iceDeep"}[ch]
    v.emit(m, cell, (-(len(art[0]) % 2 - 1) * cell / 2, 1.4, 1.6 + cell / 2), tile=cell * 2, vary=0.06)
    # a chunky frame of ice blocks around the slab, never over the creature
    rnd = random.Random(zlib.crc32(thing.encode()))
    n = int(w // 3.4)
    for k in range(n + 1):
        x = -w / 2 + k * w / n
        s = rnd.uniform(2.6, 3.6)
        m.box((s, 3.2, s * 0.7), (x, 1.4, h + 0.6 + s * 0.3), ("iceB", "iceW")[k % 2], 4, ry(rnd.uniform(-12, 12)), skip="k")
    n = int(h // 3.2)
    for k in range(n + 1):
        z = 1.2 + k * h / n
        for side in (-1, 1):
            s = rnd.uniform(2.2, 3.2)
            m.box((s, 3.0, s), (side * (w / 2 + s * 0.4), 1.3, z), ("iceB", "iceDeep")[k % 2], 4, ry(rnd.uniform(-9, 9)), skip="k")
    if glint:  # short gleams near the corners read as the surface of the ice
        for x, z, length in ((-w * 0.40, h * 0.82, 4.2), (-w * 0.33, h * 0.86, 2.4), (w * 0.40, h * 0.22, 3.0)):
            m.box((0.4, 0.2, length), (x, 3.0, z), "white", 4, ry(40))
    return st.model(m)


MAMMOTH = [
    ".............ffff.....",
    "......ffff..ffffff....",
    "....ffffffffffffefff..",
    "..fffffffffffffffffff.",
    ".ffffffffffffffffffff.",
    ".ffffffffffffffffffff.",
    "fffffffffffffffwwfffff",
    "f.fffffffffffffffww.ff",
    "f.ffffffffffff..ffwwff",
    "..fffffffffff.....fwff",
    "..ffff....ffff....ww.f",
    "..ffff....ffff..www..f",
    "..ffff....ffff.......f",
    ".fffff...fffff.....fff",
]
RAPTOR = [
    "..........fffffff.",
    ".........ffefffff.",
    ".........ffffffff.",
    ".........ffw.w.w..",
    "f........fffffff..",
    "ff......ffff......",
    ".ff...ffffffff....",
    "..ffffffffff.ff...",
    "...fffffffff..w...",
    "....ffffffff......",
    ".....ffff.fff.....",
    ".....fff...ff.....",
    "....ff....ff......",
    "...wfff..wfff.....",
]


def stage5(st):
    rnd = random.Random(505)
    pts, field = trail_of([(0, -68), (6, -46), (-15, -26), (-19, 0), (-6, 24), (12, 42), (0, 60)])
    st.a.extra["trail"] = [[round(x, 1), round(y, 1)] for x, y in pts]
    m = st.mesh("Floor")

    def ground_fn(x, y, s):  # big 8-stud ice squares
        c = (x // 8 + (y + 4) // 8) % 2
        return ("iceA", "iceW")[c], 1, uv(x, y + 4, s, 8, 8)

    floor_mesh(m, field, ground_fn, checker("frostA", "frostB"), "iceDeep", 0.4)
    cracks(m, rnd, field, 26, "white", 0.35, (3, 6), 0.06)
    for s in (-1, 1):  # low ledges of ice along the walls
        for k in range(26):
            y = -66 + k * 4.9 + rnd.uniform(-1, 1)
            w, d, h = rnd.uniform(3, 6), rnd.uniform(3.6, 6.4), rnd.uniform(0.6, 1.8)
            m.box((w, d, h), (s * (60.5 - w / 2), y, h / 2), "iceCap", 4, rz(rnd.uniform(-12, 12)), skip="b")
    for x, y in scatter(rnd, field, 26, 5):
        shard(m, (x, y, -0.2), rnd.uniform(0.6, 1.0), rnd.uniform(0.4, 1.1), ("shard", "shardV")[int(x) % 2], rnd.uniform(-25, 25), rnd.uniform(-25, 25))
    pebbles(m, rnd, scatter(rnd, field, 18, 4), ("iceCap", "iceB"), (1.0, 2.2))
    st.model(m, place=True)

    niches = {-1: ((-22, "a"), (34, "b")), 1: ((-24, "b"), (30, "a"))}
    tops = {}
    for s, letter in ((-1, "L"), (1, "R")):
        m = st.mesh("Wall" + letter)
        c = Cull(m, s)
        r = random.Random(55 + s)
        face = "r" if s > 0 else "l"
        for rank, (x0, depth) in enumerate(((60, 6), (66, 8), (74, 10))):
            tops[s, rank] = []
            y = -68.0
            while y < 59.9:  # towers of different widths and heights
                w = min(r.choice((12, 16, 16, 20)), 60 - y)
                if 60 - (y + w) < 8:
                    w = 60 - y
                courses = r.randint(*((3, 5), (6, 8), (8, 10))[rank])
                mid = y + w / 2
                if rank == 0 and any(abs(mid - ny) < 20 for ny, _ in niches[s]):
                    courses = 3
                for k in range(courses):  # courses of ice bricks, staggered
                    z = k * 4
                    cuts = [y, y + w / 2, y + w] if k % 2 else [y, y + w / 4, y + 3 * w / 4, y + w]
                    for n, (a, b) in enumerate(zip(cuts, cuts[1:])):
                        jut = r.choice((0, 0, 0, 0.6, -0.4)) if rank == 0 else r.choice((0, 0.8, -0.8))
                        mat = ("iceB", "iceA", "iceA", "iceW")[(n + k * 2 + int(y)) % 4] if k < courses - 1 else "iceW"
                        d = depth - jut
                        prism(c, (s * (x0 + jut + d / 2), (a + b) / 2, z), (d, b - a - 0.14, 3.86), mat, "iceCap" if k == courses - 1 else "iceW")
                top = courses * 4
                tops[s, rank].append((mid, w, top))
                m.box((depth + 0.8, w - 0.2, 1.2), (s * (x0 + depth / 2 - 0.4), mid, top + 0.5), "iceCap", 4, skip="b" + face)
                if rank < 2:
                    for q in range(int(w / 2.6)):
                        iy = y + 1.4 + q * 2.6
                        if r.random() < 0.75 and not (rank == 0 and any(abs(iy - ny) < 16 for ny, _ in niches[s])):
                            icicle(c, V((s * (x0 - 0.2), iy, top)), V((-s, 0, 0)), r.uniform(1.6, 6.5 if q % 3 == 0 else 3.6), r.uniform(1.0, 1.9))
                y += w
        for _ in range(5):  # crystals growing out of the ice
            y, z = r.uniform(-60, 52), r.uniform(1, 9)
            if any(abs(y - ny) < 16 for ny, _ in niches[s]):
                continue
            for q in range(3):
                shard(m, (s * 60.6, y + (q - 1) * 1.6, z), 1.6 - abs(q - 1) * 0.5, 3.4 - abs(q - 1), ("shard", "shardV")[q % 2], (q - 1) * -28, -s * 46)
        st.model(m, place=True)
    wall_solid(st)

    def posts(m, x, y, s):
        m.box((5.4, 5.4, 2.4), (x, y, 1.2), "iceCap", 4, skip="b")
        for k in range(8):
            w = 3.0 if k % 2 else 3.6
            m.box((w, w, 3.9), (x, y, 2 + k * 3.9), ("iceB", "iceW")[k % 2], 4, rz(45 if k % 2 else 0))
        shard(m, (x, y, 32.6), 3.0, 3.0, "shard")
        for side in (-1, 1):
            shard(m, (x + side * 1.6, y, 31.6), 1.4, 2.2, "shardV", 0, side * 40)
            shard(m, (x + side * 2.4, y - 0.6, 1.6), 2.0, 3.6, "shard", 0, side * 24)
        m.box((1.0, 1.0, 1.4), (x, y - 1.9, 34.5), "iceGlow", 2, rz(45))

    def emblem(v):  # a cluster of crystals
        disc(v, 5.4, "iceDeep", 1)
        rows_art(v, [".....w.....", "....wcc....", "....ccc....", ".w..cwc..v.", ".cc.cwc.vv.", ".ccc.wc.vw.", "..cc.wcvvw.", "..ccwcccvv.", "...cwcccv..",
                     "..wwwwwww..", "..........."], {"w": "white", "c": "shard", "v": "shardV"})

    banner(st, "blue", "white", emblem, posts, lambda i: (1.0, 4.4, 2.2, 3.2)[i % 4], bar="iceB", flags=["white", "shard", "blue"])

    m = st.mesh("Poles")  # ice pillars with crystal caps and hanging ice diamonds
    for s in (-1, 1):
        for y in POLES_Y:
            m.box((3.0, 3.0, 1.6), (s * 57, y, 0.8), "iceCap", 3, skip="b")
            for k in range(4):
                w = 1.2 if k % 2 else 1.6
                m.box((w, w, 4.4), (s * 57, y, 3 + k * 4.2), ("iceW", "iceB")[k % 2], 4)
            shard(m, (s * 57, y, 18.6), 1.8, 1.4, "shard")
            m.box((1.1, 1.1, 1.4), (s * 55.6, y, 17.4), "iceGlow", 2, rz(45))
            m.box((2.0, 0.5, 0.5), (s * 56.2, y, 18.4), "metal", 2)
    pole_posts(st)
    for s, a, b in spans():
        p = rope(m, (s * 57, a, 18.4), (s * 57, b, 18.4), 3.0, "white", 0.3, segs=9)
        for k, q in enumerate(p[1:-1]):
            size = 1.5 if k % 2 else 1.0
            m.box((0.3, 0.3, 1.0), q - V((0, 0, 0.5)), "white", 1)
            m.box((size * 0.6, size, size), q - V((0, 0, 1.0 + size * 0.7)), ("shard", "shardV", "iceW")[k % 3], 2, rx(45))
    st.model(m, place=True)

    mammoth = frozen_art(st, "FrozenMammoth", MAMMOTH, 1.15)
    raptor = frozen_art(st, "FrozenRaptor", RAPTOR, 1.15)
    for s in (-1, 1):
        for y, kind in niches[s]:
            st.put(mammoth if kind == "a" else raptor, (s * 60.4, y, 0), face_lane(s))

    m = st.mesh("CrystalSpikes")
    for x, y, size, h, tx, ty in ((0, 0, 4.0, 11, 0, 0), (3.6, 0.8, 2.6, 7, -8, 26), (-3.4, 0.4, 2.8, 8, 4, -22), (1.0, 3.0, 2.0, 5, -28, 8), (-0.8, -2.8, 2.2, 6, 24, -6)):
        shard(m, (x, y, -0.3), size, h, "shard" if size > 2.4 else "shardV", tx, ty)
    m.box((1.2, 1.2, 1.2), (2.2, 2.6, 0.6), "iceGlow", 2, rz(45), skip="b")
    pebbles(m, rnd, [(-3.8, 2.2), (4.4, -0.8)], ("iceCap", "iceB"), (1.6, 2.6))
    spikes = st.model(m)
    for s in (-1, 1):
        for n, (y, w, top) in enumerate(tops[s, 1]):
            if n % 3 == (1 if s > 0 else 0):
                st.put(spikes, (s * 70, y, top + 0.6), n * 55, 0.9)
        for n, (y, w, top) in enumerate(tops[s, 2]):
            if n % 3 == (0 if s > 0 else 2):
                st.put(spikes, (s * 78, y, top + 0.6), n * 40, 1.6)
        for n, y in enumerate((-58, -6, 10, 52)):
            st.put(spikes, (s * 57.6, y + s * 2, 0), face_lane(s), 0.55 + (n % 2) * 0.15)
            st.block(s, y + s * 2, 4.5, 6, 6)


# ================================================================== 6: Meteor Crater
def stage6(st):
    rnd = random.Random(606)
    pts, field = trail_of([(0, -68), (-15, -48), (-6, -24), (17, -10), (19, 16), (2, 37), (0, 60)])
    st.a.extra["trail"] = [[round(x, 1), round(y, 1)] for x, y in pts]
    craters = ((-37, -48, 10), (32, -44, 8), (-30, -8, 13), (42, 2, 7), (-40, 34, 9), (30, 40, 13), (2, 4, 7), (8, -58, 5), (-14, 46, 6), (44, -20, 6), (-48, 12, 5))
    m = st.mesh("Floor")

    def ground_fn(x, y, s):
        cx, cy = x + s / 2, y + s / 2
        for a, b, r in craters:
            d = math.hypot(cx - a, cy - b)
            if d < r * 0.6:
                return "slateB", (0 if d < r * 0.34 else 1), uv(x, y, s)
            if d < r * 0.95:
                return "slateA", 1, uv(x, y, s)
            if d < r * 1.3:
                return "sandS", 1, uv(x, y, s)
        c = (math.floor(x / 4) + math.floor(y / 4)) % 2
        return ("rustA", "rustB")[c if wobble((x, y, 0), 0.05, 1.0) < 0.15 else 0], 1, uv(x, y, s)

    floor_mesh(m, field, ground_fn, checker("dustA", "dustB"), "slateB", 0.4)
    for a, b, r in craters:  # raised ring ridges of broken rock
        n = int(r * 1.7)
        for k in range(n):
            t = TAU * k / n + rnd.uniform(-0.1, 0.1)
            x, y = a + math.cos(t) * r, b + math.sin(t) * r
            if field(x, y) < 2 or abs(x) > 58:
                continue
            q = rnd.uniform(1.3, 2.4)
            h = rnd.uniform(0.5, 1.0)
            m.box((q * 1.4, q, h), (x, y, h / 2), ("sandS", "slateA", "rustB")[k % 3], 2, rz(math.degrees(t) + 90), skip="b")
    cracks(m, rnd, field, 26, "crack", 0.6, (3, 6), 0.06)
    pebbles(m, rnd, scatter(rnd, field, 22), ("slateB", "rustA", "iron"), (0.9, 1.8))
    for x, y in scatter(rnd, field, 9, 4):
        m.box((0.9, 0.9, 0.7), (x, y, 0.3), "coreC" if int(x) % 2 else "lava", 1, rz(x * 13), skip="b")
    st.model(m, place=True)

    camps = {-1: ((-28, 20), (36, 14)), 1: ((-40, 14), (14, 22))}  # (y, width): flat terraces for the dig camp
    hs = {}
    rocks_at = {-1: ((-52, 9), (-2, 13), (20, 8), (52, 11)), 1: ((-60, 8), (-14, 12), (40, 10), (54, 7))}
    for s, letter in ((-1, "L"), (1, "R")):
        m = st.mesh("Wall" + letter)

        def height(o, j, s=s):  # crater rim: sharp peaks and dips, with terraces cut in for the camps
            y = -66 + 4 * j
            if o < 3 and any(abs(y - cy) <= w / 2 for cy, w in camps[s]):
                return 4
            peak = 1 - abs(math.sin(j * math.pi / 11 + s * 0.8))
            return round(3.6 + min(o, 4) * 0.55 + peak ** 1.6 * (3.6 + min(o, 3) * 0.6) + wobble((o, j, 61 + s), 0.6) * 1.1)

        def colour(o, j, k, h):
            band = k + round(j * 0.17 + wobble((0, j, 0), 0.07, 2) * 2)  # tilted rock layers
            return ("slateB", "rustB", "rustA", "sandS", "slateA", "rustA")[band % 6]

        hs[s] = columns(m, s, height, colour, 12, vary=0.12)
        r = random.Random(62 + s)
        for c, n, t, o, j, drop in edges_of(s, hs[s], 2):  # broken rock teeth along the rim
            if r.random() < 0.28 and not any(abs(c.y - cy) <= w / 2 + 2 for cy, w in camps[s]):
                q = r.uniform(1.6, 3.0)
                turn = ry(s * r.uniform(8, 30)) @ rz(r.uniform(0, 90))
                m.box((q, q, q * 1.8), c - n * 0.9 + V((0, 0, q * 0.5)), r.choice(("slateB", "slateA", "rustB")), 3, turn, skip="b")
        for k in range(30):  # scree at the foot
            y = r.uniform(-66, 56)
            q = r.uniform(1.0, 3.2)
            m.box((q, q * 1.2, q * 0.8), (s * r.uniform(58.2, 60), y, q * 0.25), ("rustB", "slateA", "sandS")[k % 3], 3,
                  rz(r.uniform(0, 90)) @ rx(r.uniform(-25, 25)))
        for cy, w in camps[s]:  # plank rail and hazard tape along each terrace
            for k in range(int(w // 4) + 1):
                m.box((0.6, 0.6, 2.6), (s * 60.5, cy - w / 2 + k * w / int(w // 4), 17.2), "woodD", 2, skip="b")
            for k in range(int(w // 2)):
                m.box((0.3, w / int(w // 2), 0.8), (s * 60.4, cy - w / 2 + (k + 0.5) * w / int(w // 2), 17.9), ("yellow", "dark")[k % 2], 2)
        st.model(m, place=True)
    wall_solid(st)

    def iron_meteor(thing, core, seed):
        m = st.mesh(thing)
        v = Vox(seed)
        v.ellipsoid((0, 0, 0), (4.2, 3.2, 4.2), lambda i, j, k: "iron" if wobble((i, j, k), 0.35, seed) > -0.08 else "slateB", 0.2)
        v.cut(lambda i, j, k: j < -1)
        v.carve((0, 3.2, 0), (2.4, 2.6, 2.4), "metal")
        v.fill((-2, 0, -2), (2, 1, 2), lambda i, j, k: i * i + k * k <= 4, core)
        v.emit(m, 1.25, (0, 1.2, 0), vary=0.2)
        for k in range(12):  # shattered rock around the impact
            a = TAU * k / 12
            q = 1.6 + hashed(k, seed) * 1.6
            m.box((q, 1.6, q), (math.cos(a) * 6.2, 0.3, math.sin(a) * 6.2), ("rustB", "slateB")[k % 2], 3, ry(-math.degrees(a)) @ rz(hashed(k, 3) * 30 - 15))
        for a in (25, 160, 275):  # glowing veins running into the wall
            d = V((math.cos(math.radians(a)), 0, math.sin(math.radians(a))))
            m.beam(d * 6 + V((0, 0.5, 0)), d * 9.5 + V((0, 0.2, 0.9)), 0.45, core, 3)
        return st.model(m)

    blue = iron_meteor("IronMeteorBlue", "coreC", 3)
    gold = iron_meteor("IronMeteorOrange", "lava", 8)
    for s in (-1, 1):
        for n, (y, z) in enumerate(rocks_at[s]):
            st.put(blue if (n + (s > 0)) % 2 == 0 else gold, (s * 60.2, y, z), face_lane(s), 0.95 + (n % 3) * 0.12)

    def posts(m, x, y, s):  # steel lattice masts with beacons
        for dx in (-1.6, 1.6):
            for dy in (-1.6, 1.6):
                m.box((0.7, 0.7, 33), (x + dx, y + dy, 16.5), "metal", 4)
        for k in range(6):
            z = 2 + k * 5.4
            for dy in (-1.6, 1.6):
                m.beam((x - 1.6, y + dy, z), (x + 1.6, y + dy, z + 5.4), 0.4, "iron", 4)
            for dx in (-1.6, 1.6):
                m.beam((x + dx, y - 1.6, z + 5.4), (x + dx, y + 1.6, z), 0.4, "iron", 4)
        m.box((4.6, 4.6, 0.7), (x, y, 33.2), "iron", 4)
        for k in range(4):
            m.box((4.4, 4.4, 0.7), (x, y, 0.35 + k * 0.7), ("yellow", "dark")[k % 2], 4.4)
        m.box((0.5, 0.5, 4), (x, y, 35.5), "metal", 4)
        m.box((1.6, 1.6, 1.6), (x, y, 38.2), "coreC" if s < 0 else "lava", 2, rz(45))

    def emblem(v):  # a meteor striking down
        disc(v, 5.4, "cream", 1)
        rows_art(v, ["........yy.", "......yyoy.", "....y.yooy.", "...yyyooy..", "...kkkoy...", "..kkkkkk...", "..kkcckk...", "..kkccck...", "...kkkk....",
                     ".s.......s.", ".sssssssss."], {"y": "yellow", "o": "orange", "k": "iron", "c": "coreC", "s": "rustB"})

    banner(st, "navy", "yellow", emblem, posts, lambda i: 0 if i % 2 else 2.2, bar="metal", stripes=("yellow", "dark"), flags=["yellow", "dark", "orange"])

    m = st.mesh("Poles")  # survey masts: striped steel, floodlamps and square warning pennants
    for s in (-1, 1):
        for n, y in enumerate(POLES_Y):
            m.box((2.6, 2.6, 0.8), (s * 57, y, 0.4), "iron", 2.6, skip="b")
            for k in range(5):
                m.box((0.9, 0.9, 4), (s * 57, y, 2 + k * 4), "white" if k % 2 else "orange", 4)
            for side in (-1, 1):
                m.beam((s * 57, y + side * 2.6, 0.2), (s * 57, y, 7), 0.35, "metal", 4)
            m.box((3.6, 1.4, 1.4), (s * 55.6, y, 19.4), "iron", 2)
            m.box((0.5, 1.6, 1.6), (s * 53.8, y, 19.4), "bulb", 2)
            m.box((1.0, 1.0, 1.0), (s * 57, y, 20.8), "coreC" if n % 2 else "lava", 1, rz(45))
    pole_posts(st)
    for s, a, b in spans():
        p = rope(m, (s * 57, a, 17.4), (s * 57, b, 17.4), 2.0, "dark", 0.25, segs=10)
        for k, (q0, q1) in enumerate(zip(p, p[1:])):
            c, d = (q0 + q1) / 2, (q1 - q0).normalized() * 0.9
            for side in (1, -1):
                drop = V((0, 0, -2.0))
                m.quad([c - d * side + drop, c + d * side + drop, c + d * side, c - d * side], "yellow" if k % 2 else "dark", 1)
    st.model(m, place=True)

    m = st.mesh("Tent")  # research tent, ridge along local X, door facing +Y
    for k in range(7):
        d = 4.6 - k * 0.66
        z = 0.5 + k * 0.85
        for i in range(5):
            m.box((2.0, d * 2, 0.9), (-4 + i * 2, 0, z), "white" if i % 2 else "orange", 2, skip="b")
    m.box((11, 0.7, 0.7), (0, 0, 6.7), "woodD", 4)
    for x in (-5.4, 5.4):
        m.box((0.5, 0.5, 8), (x, 0, 4), "woodD", 4)
    m.box((3, 0.5, 3.6), (0, 4.5, 1.8), "dark", 3)
    m.box((1.6, 0.5, 1.4), (0, 4.0, 4.2), "dark", 2)
    m.box((10.4, 9.8, 0.3), (0, 0, 0.15), "woodL", 4, skip="b")
    tent = st.model(m)

    m = st.mesh("RadarMast")
    m.box((4, 4, 2), (0, 0, 1), "iron", 4, skip="b")
    for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        m.beam((dx * 1.6, dy * 1.6, 1.5), (dx * 0.4, dy * 0.4, 14), 0.45, "metal", 4)
    for z in (5, 9.5):
        w = 3.0 - z * 0.17
        m.box((w, w, 0.35), (0, 0, z), "iron", 3)
    m.box((0.5, 0.5, 7), (0, 0, 17), "metal", 4)
    m.box((0.9, 0.9, 0.9), (0, 0, 20.8), "lava", 1, rz(45))
    tilt = rx(-22)
    centre = V((0, 1.4, 14))
    for i in range(-3, 4):
        for k in range(-3, 4):
            rr = math.hypot(i, k)
            if rr > 3.3:
                continue
            m.box((1.0, 0.6, 1.0), centre + tilt @ V((i, rr * rr * 0.13, k)), "white" if rr > 2.3 or rr < 1 else "stoneB", 1, tilt)
    m.beam(centre, centre + tilt @ V((0, 3.2, 0)), 0.3, "iron", 3)
    m.box((0.8, 0.8, 0.8), centre + tilt @ V((0, 3.3, 0)), "coreC", 1)
    radar = st.model(m)

    for s in (-1, 1):
        for n, (cy, w) in enumerate(camps[s]):
            first = (n + (s > 0)) % 2 == 0
            st.put(tent, (s * 67, cy - (2 if w > 15 else 0), 16), face_lane(s), 1.25)
            st.put(radar, (s * (71 if first else 69), cy + w / 2 - 2, 16), face_lane(s) + s * 25, 1.0)

    m = st.mesh("WarningFlag")
    m.box((0.6, 0.6, 9), (0, 0, 4.5), "metal", 4)
    m.box((2.0, 2.0, 0.7), (0, 0, 0.35), "iron", 2, skip="b")
    for k in range(4):  # a waving yellow flag with a dark mark
        for side in (-1, 1):
            a, b = V((0.3 + k * 1.15, math.sin(k * 1.4) * 0.35, 8.9 - k * 0.45)), V((0.3 + (k + 1) * 1.15, math.sin((k + 1) * 1.4) * 0.35, 8.9 - (k + 1) * 0.45))
            h0, h1 = 3.4 - k * 0.75, 3.4 - (k + 1) * 0.75
            q = [a - V((0, 0, h0)), b - V((0, 0, h1)), b, a]
            m.quad(q if side > 0 else [q[1], q[0], q[3], q[2]], "dark" if k == 1 else "yellow", 1)
    flag = st.model(m)

    m = st.mesh("Supplies")  # crates, a fossil slab and a lamp
    for x, y, z, q, a in ((-2.4, 0, 1.6, 3.2, 8), (1.2, -0.4, 1.3, 2.6, -14), (-2.0, 0.2, 4.2, 2.0, 30)):
        m.box((q, q, q), (x, y, z), "woodL", q, rz(a))
        for dz in (-q / 2 + 0.2, q / 2 - 0.2):
            m.box((q + 0.2, q + 0.2, 0.4), (x, y, z + dz), "woodD", q, rz(a))
    m.box((3.4, 2.2, 1.0), (3.6, 1.6, 0.5), "slateA", 3, rz(20), skip="b")
    for k in range(4):
        m.box((0.4, 1.5 - k * 0.2, 0.25), (2.6 + k * 0.65, 1.3 + k * 0.23, 1.1), "bone", 1, rz(20))
    m.box((0.4, 0.4, 3), (1.6, 2.4, 1.5), "dark", 2)
    m.box((1.1, 1.1, 1.2), (1.6, 2.4, 3.4), "bulb", 2)
    supplies = st.model(m)
    for s in (-1, 1):
        for n, y in enumerate((-60, -20, 6, 46)):
            st.put(flag, (s * 55.5, y + s * 4, 0), 90 + 14 * s, 1.0 + (n % 2) * 0.15)
        for n, y in enumerate((-36, 30)):
            st.put(supplies, (s * 57, y + s * 6, 0), face_lane(s), 1.0)
            st.block(s, y + s * 6, 5, 8, 4)


STAGES = {1: stage1, 2: stage2, 3: stage3, 4: stage4, 5: stage5, 6: stage6}


# ================================================================== previews
def preview(stages, out, views):
    kit = Kit("Preview", {"pit": ("rock", "3A3050"), "speck": ("glow", "FF9A1F", "glow"), "earth": ("stud", "8A5A3A")})
    kinds = []
    for n in range(3):
        v = Vox(n + 1)
        rock_ball(v, (0, 0, 5.4), (7.6, 7.4, 7.0), [((6, 4, 8), 2.6), ((-5, 5, 6), 2.6), ((0, -1, 12), 2.6), ((5, -5, 4), 2.4), ((-6.5, -3, 8), 2.6), ((-1, -7, 8), 2.6)],
                  "pit" if n else "speck", n + 1)
        m = Mesh(kit, f"Stand{n}")
        v.emit(m, 1.25, (0, 0, 0.6), floor=0)
        ob = m.build()
        ob.location = (0, 0, -3000)
        kinds.append(ob)
    for index, st in enumerate(stages):
        field = path_field([(st.a.extra["trail"], 12)])
        r, spots = random.Random(st.n * 7), []
        for _ in range(40000):
            rad = r.uniform(8, 11) if len(spots) < 11 else r.uniform(7.5, 9)
            x, y = r.uniform(-49, 49), r.uniform(-38, 56)
            if abs(x) + rad > 57 or field(x, y) < rad - 2 or any(math.hypot(x - a, y - b) < rad + c + 3.5 for a, b, c in spots):
                continue
            spots.append((x, y, rad))
            copy(kinds[len(spots) % 3], V((x, y, 0)) + st.offset, r.uniform(0, TAU), rad / 10.4)
            if len(spots) == 16:
                break
        print(st.tag, "stand-in meteors", len(spots))
        dummy(kit, V((st.a.extra["trail"][8][0], st.a.extra["trail"][8][1], 0)) + st.offset, 0.3)
        dummy(kit, V((-24, -58, 0)) + st.offset, -0.5)
    far = 128 * (len(stages) - 1)
    clouds(kit, [(-150, 330 + far, 130, 2.4), (60, 420 + far, 160, 3), (190, 240 + far, 140, 2.2), (-240, 80, 150, 2.4), (260, -60, 160, 2.2)])
    for st in stages:
        o = st.offset
        eye = min(st.a.extra["trail"], key=lambda q: abs(q[1] + 30))  # stand on the trail
        cams = {
            "entry": (V((2, -88, 8)) + o, V((0, -40, 18)) + o, 92),
            "inside": (V((eye[0], -30, 13)) + o, V((eye[0] * 0.3, 20, 13)) + o, 100),
            "high": (V((0, -112, 92)) + o, V((0, 4, 0)) + o, 66),
            "left": (V((30, -40, 16)) + o, V((-60, 8, 15)) + o, 92),
            "right": (V((-30, -40, 16)) + o, V((60, 8, 15)) + o, 92),
            "empty": (V((2, -44, 34)) + o, V((0, 30, 0)) + o, 84),
        }
        for name, (pos, target, fov) in cams.items():
            if name in views:
                for ob in bpy.data.objects:  # the wall views leave the meteors out
                    if ob.parent and ob.parent.name.startswith("Stand"):
                        near = name == "inside" and (ob.parent.location - pos).xy.length < 20
                        ob.hide_render = near or name in ("left", "right", "empty")
                shot(os.path.join(out, f"stage{st.n:02d}_{name}.png"), pos, target, fov)
                print("rendered", st.n, name)
    for ob in bpy.data.objects:
        if ob.parent and ob.parent.name.startswith("Stand"):
            ob.hide_render = False
    if "props" in views:  # every prop of every built stage, one row per stage, on a plain floor far away
        base = V((0, -1500, 0))
        floor_m = Mesh(kit, "PropFloor")
        floor_mesh(floor_m, None, checker("stoneA", "stoneB"), lift=0)
        ob = floor_m.build()
        ob.location, ob.scale = base, (2.2, 2.2, 1)
        frame = ("Floor", "Boardwalk", "WallL", "WallR", "Banner", "Poles")
        for row, st in enumerate(stages):
            own = [k for k in st.roots if k.split("_", 1)[1] not in frame]
            for n, k in enumerate(own):
                copy(st.roots[k], base + V(((n - (len(own) - 1) / 2) * 30, (row - (len(stages) - 1) / 2) * -42, 0)), 0.35)
        shot(os.path.join(out, "props.png"), base + V((0, 205, 175)), base + V((0, -8, 0)), 62, 1600, 1200)
    if "row" in views:
        label = "".join(str(st.n) for st in stages)
        shot(os.path.join(out, f"row{label}_high.png"), (0, -150, 150), (0, far * 0.55, 0), 68, 1280, 900)
        shot(os.path.join(out, f"row{label}_lane.png"), (4, -100, 22), (0, far + 40, 10), 74)
        for ob in bpy.data.objects:
            if ob.name.startswith("Cloud"):
                ob.hide_render = True
        shot(os.path.join(out, f"row{label}_side.png"), (-330, far / 2 - 20, 230), (10, far / 2, 0), 56, 1600, 800)


def check_lane(stages):
    """Nothing solid, and nothing but flat decoration, between x -52 and 52, except the banner and its poles."""
    for st in stages:
        for s in st.a.solids:
            x, w = s["pos"][0], s["size"][0]
            assert abs(x) - w / 2 >= 52 or (abs(abs(x) - 34) < 0.1 and abs(s["pos"][1] - BANNER_Y) < 0.1), f"{st.tag}: solid in the lane {s}"
    bpy.context.view_layer.update()
    worst = {}
    for ob in bpy.context.scene.collection.objects:
        if "asset" not in ob.keys() or ob["asset"].endswith("_Banner"):
            continue
        for child in ob.children:
            for v in child.data.vertices:
                p = ob.matrix_world @ v.co
                if abs(p.x) < 51.9 and 3.3 < p.z < 24:
                    worst[ob["asset"]] = min(worst.get(ob["asset"], 99), abs(p.x))
    for name, x in worst.items():
        print(f"IN LANE: {name} reaches |x| {x:.1f}")


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    export = "--export" in args
    out = args[args.index("--out") + 1] if "--out" in args else None
    views = args[args.index("--views") + 1:] if "--views" in args else []
    views = [v for v in views if not v.startswith("--")]
    numbers = []
    for a in args:
        if a.startswith("--"):
            break
        numbers.append(int(a))
    numbers = numbers or list(STAGES)
    assert not export or numbers == list(STAGES), "export builds all six together: they share the sheet and the JSON"
    reset()
    light_scene()
    g = Group("StagesA", EXTRA, USE)
    print("materials", len(g.kit.mats), "of", MAX_MATS)
    stages = []
    for index, n in enumerate(numbers):
        st = Stage(g, n, export, 128 * index)
        STAGES[n](st)
        st.report()
        stages.append(st)
    check_lane(stages)
    if export:
        g.save()
    if out and views:
        preview(stages, out, views)


main()
