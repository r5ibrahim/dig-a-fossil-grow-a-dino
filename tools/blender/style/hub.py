"""The hub: plaza, paths, stalls, stone frames, timber gate, the giant dino on its meteor, cliffs, trees and filling.

  bash tools/blender/style/run.sh tools/blender/style/hub.py [render folder [view ...]]

Without arguments it only exports to assets/rebuild/Hub/. With a folder it also renders previews (base fences, the
stage 1 lane, characters and sign lettering in those are stand-ins and are not exported).
Layout numbers follow docs/map-rebuild/CONTRACT.md. Started from the hub in test_piece.py.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *  # noqa: E402,F403
from area import Group  # noqa: E402
from rocks import rock_ball, thrown_earth  # noqa: E402

EXTRA = {
    # stage 1's golden walls, for the blend beside the gate
    "goldA": ("rock", "D07F35"), "goldB": ("rock", "B0662A"), "goldTop": ("grass", "F0CB3C"), "goldDrip": ("leaf", "F5D24A"),
    # the giant dino
    "rexA": ("leaf", "FF7A2F"), "rexB": ("leaf", "E55A1C"), "rexBelly": ("leaf", "FFE3A3"), "rexSpike": ("stud", "8A35E8"),
    "mouth": ("plain", "8E1F4A"), "tongue": ("cloth", "FF6F8E"), "eye": ("plain", "FFFFFF"), "pupil": ("plain", "231636"),
    # small dino head at the mounts stall
    "blueA": ("leaf", "3FB8F2"), "blueB": ("leaf", "2495DC"),
    # amber that does not glow, eggs, water, leather, tar, hay
    "gemA": ("crystal", "FFB21F"), "gemB": ("crystal", "FF8A12"), "eggA": ("leaf", "FFF1CF"), "eggB": ("leaf", "4FD06A"),
    "water": ("crystal", "39BDF5"), "foam": ("cloth", "D4F4FF"), "leather": ("stud", "C2602C"), "tar": ("plain", "3B2150"),
    "tarShine": ("plain", "8A5BC0"), "hay": ("wood", "F4C74A"),
}
BASES = [(-92, -48, -90), (-92, -104, -90), (-92, -160, -90), (92, -48, 90), (92, -104, 90), (92, -160, 90), (-28, -212, 0), (28, -212, 0)]
HEART = (0, -96)  # centrepiece
SPAWN = (0, -44)
GATE = (0, -24)
STALLS = (("Tools", "red", (-49, -76), -90), ("Trails", "purple", (-49, -132), -90), ("Mounts", "blue", (49, -76), 90), ("Traps", "orange", (49, -132), 90))
FRAMES = (("Index", (-47, -12), -160), ("Rebirth", (47, -12), 160))
FLAGS = ["red", "yellow", "blue", "white", "purple", "teal"]


def turn(deg):
    return Matrix.Rotation(math.radians(deg), 3, "Z")


def spin(rx=0.0, ry=0.0, rz=0.0):
    return (Matrix.Rotation(math.radians(rz), 3, "Z") @ Matrix.Rotation(math.radians(ry), 3, "Y") @ Matrix.Rotation(math.radians(rx), 3, "X"))


def rnd_for(name):
    return random.Random(zlib.crc32(name.encode()))


def emit(v, m, cell, pos=(0, 0, 0), tile=None, floor=None, vary=0.25, rot=None, skip=()):
    """Vox.emit with faces left out in the directions listed in skip (for sides nobody can see).
    Where one pattern square covers 2 x 2 cells of one material, they become a single face."""
    o, has = V(pos), v.cells
    per = max(1, round((tile or cell) / cell))
    rm = rot or Matrix.Identity(3)

    def face(centre, n, a, b, size, mat, tone, rect):
        p = [o + rm @ ((centre + V(a) * s + V(b) * t) * cell) for s, t in ((-size / 2, -size / 2), (size / 2, -size / 2), (size / 2, size / 2), (-size / 2, size / 2))]
        m.quad(p, mat, max(0, min(2, round(tone))), rect)

    for n, a, b in SIDES:
        if n in skip:
            continue
        axis = 0 if n[0] else 1 if n[1] else 2
        u_axis = next(x for x in range(3) if a[x])
        w_axis = next(x for x in range(3) if b[x])
        faces = {}
        for (i, j, k), mat in has.items():
            if (i + n[0], j + n[1], k + n[2]) in has or (floor is not None and n[2] < 0 and k <= floor):
                continue
            front = (i + n[0], j + n[1], k + n[2])
            near = sum((front[0] + a[0] * s + b[0] * t, front[1] + a[1] * s + b[1] * t, front[2] + a[2] * s + b[2] * t) in has
                       for s, t in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            tone = 1 + (0.45 if n[2] > 0 else -0.8 if n[2] < 0 else 0) - near * 0.55 + wobble((i, j, k), 0.31, v.seed + 40) * vary * 3
            u = (i * a[0] + j * a[1] + k * a[2])  # along the face's own axes, so patterns are not mirrored
            w = (i * b[0] + j * b[1] + k * b[2])
            faces[(i, j, k)[axis], u, w] = (i, j, k), mat, tone
        done = set()
        for (plane, u, w), (p, mat, tone) in faces.items():
            if (plane, u, w) in done:
                continue
            if per == 2:
                u0, w0 = u - u % 2, w - w % 2
                four = [(plane, u0 + x, w0 + y) for x in (0, 1) for y in (0, 1)]
                if all(q in faces and faces[q][1] == mat for q in four):
                    done.update(four)
                    centre = sum((V(faces[q][0]) for q in four), V((0, 0, 0))) / 4 + V(n) * 0.5
                    face(centre, n, a, b, 2, mat, sum(faces[q][2] for q in four) / 4, (0, 0, 1, 1))
                    continue
            rect = ((u % per) / per, (w % per) / per, (u % per + 1) / per, (w % per + 1) / per)
            face(V(p) + V(n) * 0.5, n, a, b, 1, mat, tone, rect)


# ------------------------------------------------------------------ ground
def path_lines():
    x, y = HEART
    loop = curve([(x + 33 * math.cos(a) * (1.08 if n % 2 else 0.95), y + 44 * math.sin(a) * (0.96 if n % 2 else 1.02)) for n, a in
                  enumerate(TAU * n / 8 for n in range(8))], closed=True)
    lines = [(loop, 13), (curve([(0, 6), (0, 0), (2, -14), (-1, -30), (0, -53)]), 14), ([SPAWN, (0, -44.1)], 27)]
    for s in (-1, 1):
        lines.append((curve([(s * 27, -62), (s * 41, -50), (s * 52, -48), (s * 62, -48)]), 12))  # base entrances
        lines.append((curve([(s * 33, -100), (s * 44, -104), (s * 62, -104)]), 12))
        lines.append((curve([(s * 24, -129), (s * 37, -153), (s * 50, -160), (s * 62, -160)]), 12))
        lines.append((curve([(s * 13, -138), (s * 26, -153), (s * 28, -166), (s * 28, -182)]), 12))
        for y0 in (-76, -132):  # stall forecourts
            lines.append(([(s * 28, y0), (s * 41, y0)], 11))
            lines.append(([(s * 41, y0 - 4), (s * 41, y0 + 4)], 9))
        lines.append((curve([(s * 6, -40), (s * 25, -39), (s * 40, -32), (s * 45.6, -17)]), 11))  # stone frame pads
    return lines


def paths():
    return path_field(path_lines())


def holes():
    """Rectangles the hub floor leaves out: the eight bases and the ground under the cliffs."""
    out = []
    for bx, by, rot in BASES:
        w, d = (36, 27) if rot else (27, 36)
        out.append((bx - w, bx + w, by - d, by + d))
    for s in (-1, 1):
        out.append((min(s * 60, s * 128), max(s * 60, s * 128), -20, 0))
        out.append((min(s * 56, s * 128), max(s * 56, s * 128), -248, -216))
    return out


def floor_mesh(m, field, x0=-128, x1=128, y0=-248, y1=0):
    """Checker floor in 4-stud squares, 2-stud pieces at the jagged path border, cut exactly along the holes."""
    cut = holes()
    lift = 0.4
    in_hole = lambda x, y: any(a < x < b and c < y < d for a, b, c, d in cut)
    cache = {}

    def kind(x, y):
        key = (math.floor(x / 2), math.floor(y / 2))
        if key not in cache:
            cx, cy = key[0] * 2 + 1, key[1] * 2 + 1
            d = field(cx, cy)
            jag = 1.1 * wobble((cx, cy, 0), 0.37, 5.0)
            cache[key] = "path" if d < jag - 0.4 else "edge" if d < jag + 1.7 else "grass"
        return cache[key]

    for i in range(math.floor(x0 / 4), math.ceil(x1 / 4)):
        for j in range(math.floor(y0 / 4), math.ceil(y1 / 4)):
            x, y = i * 4, j * 4
            c = (i + j) % 2
            xs, ys = {x, x + 4}, {y, y + 4}
            touched = False
            for a, b, lo, hi in cut:
                if a < x + 4 and b > x and lo < y + 4 and hi > y:
                    touched = True
                    xs |= {e for e in (a, b) if x < e < x + 4}
                    ys |= {e for e in (lo, hi) if y < e < y + 4}
            kinds = {kind(x + p, y + q) for p in (1, 3) for q in (1, 3)}
            if len(kinds) > 1 or kinds == {"edge"}:
                xs.add(x + 2)
                ys.add(y + 2)
            xs, ys = sorted(xs), sorted(ys)
            mixed = len(kinds) > 1 or kinds == {"edge"}
            pieces = []
            for ya, yb in zip(ys, ys[1:]):
                row = []
                for xa, xb in zip(xs, xs[1:]):
                    mx, my = (xa + xb) / 2, (ya + yb) / 2
                    if touched and in_hole(mx, my):
                        continue
                    what = kind(mx, my) if mixed else next(iter(kinds))
                    if row and row[-1][4] == what and row[-1][1] == xa:  # one quad for neighbours of one kind
                        row[-1][1] = xb
                    else:
                        row.append([xa, xb, ya, yb, what])
                pieces += row
            for xa, xb, ya, yb, what in pieces:
                mx, my = (xa + xb) / 2, (ya + yb) / 2
                h = lift if what == "edge" else 0
                mat = "edge" if what == "edge" else ("pathA", "pathB")[c] if what == "path" else ("grassA", "grassB")[c]
                shade = 1 if what != "edge" else (0 if wobble((mx, my, 0), 0.8) < 0 else 1)
                rect = ((xa - x) / 4, (ya - y) / 4, (xb - x) / 4, (yb - y) / 4)
                m.quad([(xa, ya, h), (xb, ya, h), (xb, yb, h), (xa, yb, h)], mat, shade, rect)
                if what != "edge":
                    continue
                sides = [((xa, ya), (xb, ya), 0, -1), ((xb, ya), (xb, yb), 1, 0), ((xb, yb), (xa, yb), 0, 1), ((xa, yb), (xa, ya), -1, 0)]
                for p, q, dx, dy in sides:  # the raised border needs sides, also where this floor ends
                    length = abs(q[0] - p[0]) + abs(q[1] - p[1])
                    parts = max(1, round(length / 2))
                    at = lambda t: (p[0] + (q[0] - p[0]) * t / parts, p[1] + (q[1] - p[1]) * t / parts)
                    run = None
                    for n in range(parts + 1):
                        need = False
                        if n < parts:
                            nx, ny = at(n + 0.5)
                            nx, ny = nx + dx * 0.1, ny + dy * 0.1
                            need = not (x0 < nx < x1 and y0 < ny < y1) or in_hole(nx, ny) or kind(nx, ny) != "edge"
                        if need and run is None:
                            run = n
                        elif not need and run is not None:
                            a, b = at(run), at(n)
                            m.quad([(*a, 0), (*b, 0), (*b, lift), (*a, lift)], "edge", 0, (0, 0, min(1, length * (n - run) / parts / 4), 0.15))
                            run = None


# ------------------------------------------------------------------ cliffs
def step(i, j, a):
    return round(wobble((i // 3, j // 3, a), 0.9) * 2.4)


def clamp(x, a, b):
    return max(a, min(b, x))


def cliff_specs():
    """name: (x0, y0, columns, rows, height(i, j) in blocks, hidden face directions, golden(i, j, k))."""
    plain = lambda i, j, k: False
    out = {}
    out["CliffWest"] = (-152, -272, 6, 68, lambda i, j: clamp(5 + (5 - i) // 2 * 2 + step(i, j, 1), 5, 10), ((-1, 0, 0),), plain, lambda i, j: i < 4)
    out["CliffEast"] = (128, -272, 6, 68, lambda i, j: clamp(5 + i // 2 * 2 + step(i, j, 7), 5, 10), ((1, 0, 0),), plain, lambda i, j: i > 1)
    out["CliffBack"] = (-128, -272, 64, 6, lambda i, j: clamp(6 + (5 - j) // 2 * 2 + step(i, j, 3), 5, 10), ((0, -1, 0),), plain, lambda i, j: j < 4)
    for s, name in ((-1, "West"), (1, "East")):
        col = (lambda i: 16 - i) if s < 0 else (lambda i: i)  # columns counted away from the lane

        def gate_h(i, j, s=s, col=col):
            c = col(i)
            return clamp(4 + min((c + 1) // 2, 5) - max(0, 2 - j) + step(i, j, 9 + s), 2, 10)

        def gold(i, j, k, col=col):
            c = col(i)
            return c < 9 and j + wobble((i, j, k * 0.25), 0.45, 3.0) * 1.5 > 1.8 + c * 0.25  # golden at the lane, green further in

        out[f"CliffGate{name}"] = (-128 if s < 0 else 60, -20, 17, 5, gate_h, (), gold, lambda i, j: False)

        def hill_h(i, j, s=s):
            c = i if s > 0 else 17 - i  # 0 at the side nearest the middle
            if c in (8, 9):  # the channel of the waterfall
                return clamp(6 - (j + 1) // 2 * 1 - j // 3, 1, 8)
            return clamp(7 - (j + 1) // 2 - j // 3 + step(i, j, 5 + s) + (c > 11) * (j < 5), 1, 9)

        out[f"Hill{name}"] = (-128 if s < 0 else 56, -248, 18, 8, hill_h, (), plain, lambda i, j: True)
    return out


def cliff_height(specs, x, y):
    """Top of the cliff at a world position, in studs."""
    best = 0
    for x0, y0, nx, ny, h, *_ in specs.values():
        i, j = math.floor((x - x0) / 4), math.floor((y - y0) / 4)
        if 0 <= i < nx and 0 <= j < ny:
            best = max(best, h(i, j) * 4)
    return best


def cliff_mesh(m, spec, fall=None):
    """Stepped checker cliff with grass hanging over every edge that can be seen."""
    x0, y0, nx, ny, height, hidden, gold, far = spec
    hs = {(i, j): height(i, j) for i in range(nx) for j in range(ny)}
    v = Vox(3)
    for (i, j), h in hs.items():
        for k in range(h):
            g = gold(i, j, k)
            if k == h - 1:
                v.cells[i, j, k] = "goldTop" if g else "grassA" if wobble((i, j, 2), 0.45) > -0.12 else "grassB"
            else:
                v.cells[i, j, k] = (("goldA", "goldB") if g else ("dirtA", "dirtB"))[(i + j + k) % 2]
    water = fall or {}
    for (i, j), h in hs.items():
        if i in water:
            v.cells[i, j, h - 1] = "water"
    emit(v, m, 4, (x0 + 2, y0 + 2, 2), floor=0, vary=0.18, skip=hidden + ((0, 0, 1),))
    done = set()
    for (i, j), h in hs.items():  # tops: far from every player, so 2 x 2 blocks share one square there
        if (i, j) in done:
            continue
        mat = v.cells[i, j, h - 1]
        span = 1
        block = [(i, j), (i + 1, j), (i, j + 1), (i + 1, j + 1)]
        if far(i, j) and all(q in hs and q not in done and hs[q] == h and far(*q) and v.cells[q[0], q[1], h - 1] == mat for q in block):
            span, done = 2, done | set(block)
        x, y, w, z = x0 + i * 4, y0 + j * 4, span * 4, h * 4
        m.quad([(x, y, z), (x + w, y, z), (x + w, y + w, z), (x, y + w, z)], mat, 2 if wobble((i, j, h), 0.31, 40) > -0.1 else 1)
    def lip_key(i, j, n):
        """What the grass lip over this edge looks like, or None where there is none."""
        h = hs.get((i, j))
        if h is None or i in water:
            return None
        nb = hs.get((i + n[0], j + n[1]))
        if nb is not None and nb >= h:
            return None
        return h, gold(i, j, h - 1)

    lipped = set()
    for n, a in (((0, 1), (-1, 0)), ((0, -1), (1, 0)), ((1, 0), (0, 1)), ((-1, 0), (0, -1))):
        if (n[0], n[1], 0) in hidden:
            continue
        along = (abs(a[0]), abs(a[1]))
        for (i, j), h in sorted(hs.items()):
            key = lip_key(i, j, n)
            if not key or (i, j, n) in lipped:
                continue
            run = 1
            while run < 3 and lip_key(i + along[0] * run, j + along[1] * run, n) == key:
                run += 1
            lipped |= {(i + along[0] * q, j + along[1] * q, n) for q in range(run)}
            c = V((x0 + i * 4 + 2 + along[0] * (run - 1) * 2, y0 + j * 4 + 2 + along[1] * (run - 1) * 2, h * 4)) + V((*n, 0)) * 2.45
            w = V((*a, 0)) * run * 2
            m.quad([c - w - V((0, 0, 0.8)), c + w - V((0, 0, 0.8)), c + w + V((0, 0, 0.1)), c - w + V((0, 0, 0.1))],
                   "goldDrip" if key[1] else "drip", m.rnd.choice((1, 2)), (0, 0, 1, 0.25))
    for (i, j), h in hs.items():
        for n, a in (((0, 1), (-1, 0)), ((0, -1), (1, 0)), ((1, 0), (0, 1)), ((-1, 0), (0, -1))):
            nb = hs.get((i + n[0], j + n[1]))
            if (n[0], n[1], 0) in hidden or (nb is not None and nb >= h):
                continue
            c = V((x0 + i * 4 + 2, y0 + j * 4 + 2, h * 4))
            nn, aa = V((*n, 0)), V((*a, 0))
            pane = lambda off, w, top, drop, out: [c + nn * (2 + out) + aa * (off - w / 2) + V((0, 0, top - drop)), c + nn * (2 + out) + aa * (off + w / 2) + V((0, 0, top - drop)),
                                                   c + nn * (2 + out) + aa * (off + w / 2) + V((0, 0, top)), c + nn * (2 + out) + aa * (off - w / 2) + V((0, 0, top))]
            # pane: an upright square just in front of the step, facing outwards
            if i in water:  # water pouring over the step
                if n == (0, 1):
                    drop = (h - (nb if nb is not None else 0)) * 4
                    m.quad(pane(0, 4, 0.1, drop, 0.5), "water", 1 + (j % 2))
                    for q in range(3):
                        m.quad(pane(-1.3 + q * 1.3, 0.8, -q * 0.6, m.rnd.uniform(1.5, drop * 0.8), 0.65), "foam", 1)
                    m.box((4.2, 1.4, 0.8), c + V((0, 2.6, -drop + 0.4)), "foam", 2, skip="bklr")
                continue
            drip = "goldDrip" if gold(i, j, h - 1) else "drip"
            m.quad(pane(m.rnd.choice((-1.0, 1.0)), 2, -0.8, m.rnd.choice((0.6, 1.1, 1.7, 2.6)), 0.45), drip, 1, (0, 0, 0.5, 0.5))


# ------------------------------------------------------------------ trees and plants
def tree_mesh(m, height, crown, seed, cell=3.0, leaves=("leafA", "leafB", "leafC"), skip=()):
    """Chunky block tree: stepped trunk with roots and a crown of stacked leaf clumps."""
    rnd = random.Random(seed)
    v = Vox(seed)
    r, top = crown / cell, height / cell
    trunk = 1
    v.box((-trunk, -trunk, 0), (trunk - 1, trunk - 1, int(top * 0.6)), "bark")
    for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        for k in range(2):
            x = (trunk if a > 0 else -trunk - 1) if a else -(b < 0)
            y = (trunk if b > 0 else -trunk - 1) if b else -(a < 0)
            if k == 0:
                v.cells[x, y, 0] = "bark"
    pick = lambda i, j, k: leaves[0 if (w := wobble((i, j, k), 0.36, seed + 9.0)) > 0.10 else 1 if w > -0.16 else 2]
    v.ellipsoid((-0.5, -0.5, top * 0.66), (r, r, r * 0.55), pick, 0.34)
    for layer in (1, 2):
        t = layer / 3
        v.ellipsoid((rnd.uniform(-0.6, 0.6), rnd.uniform(-0.6, 0.6), top * 0.66 + r * 0.6 * layer), (r * (1 - t * 0.66), r * (1 - t * 0.66), r * 0.48), pick, 0.3)
    for n in range(4):
        a = TAU * n / 4 + rnd.uniform(-0.4, 0.4)
        v.ellipsoid((math.cos(a) * r * 0.74, math.sin(a) * r * 0.74, top * 0.6 + rnd.uniform(-0.7, 0.7)), (r * 0.42, r * 0.42, r * 0.34), pick, 0.2)
    for p, mat in list(v.cells.items()):  # light the tops of the clumps
        if mat != "bark" and (p[0], p[1], p[2] + 1) not in v.cells and wobble(p, 0.5, seed + 2.0) > 0.05:
            v.cells[p] = leaves[2]
    emit(v, m, cell, (cell / 2, cell / 2, cell / 2), floor=0, vary=0.22, skip=skip)


def bush(m, seed, size, blooms=()):
    r = rnd_for(f"bush{seed}")
    v = Vox(seed)
    pick = lambda i, j, k: "leafC" if (i + j + k) % 3 == 0 else "leafA" if (i * 2 + k) % 4 else "leafB"
    v.ellipsoid((0, 0, 0.6), (size, size * 0.9, size * 0.85), pick, 0.3)
    v.cut(lambda i, j, k: k < 0)
    emit(v, m, 1.1, (0, 0, 0.55), floor=0)
    top = lambda x, y: max([k for (i, j, k) in v.cells if i == round(x / 1.1) and j == round(y / 1.1)], default=None)
    for n, c in enumerate(blooms):
        x, y = r.uniform(-size, size), r.uniform(-size, size) * 0.9
        k = top(x, y)
        if k is not None:
            m.box((0.75, 0.75, 0.55), (round(x / 1.1) * 1.1, round(y / 1.1) * 1.1, k * 1.1 + 1.3), c, 0.75, skip="b")


def blade(m, p, w, h, mat, rz=0.0, lean=0.0):
    """An upright two-sided square: a stem or a blade of grass."""
    p, a = V(p), turn(rz) @ V((w / 2, 0, 0))
    top = p + turn(rz) @ V((0, lean, h))
    quad = [p - a, p + a, top + a, top - a]
    m.quad(quad, mat, 1)
    m.quad([quad[1], quad[0], quad[3], quad[2]], mat, 1)


def flat(m, x, y, z, w, d, mat):
    m.quad([(x - w / 2, y - d / 2, z), (x + w / 2, y - d / 2, z), (x + w / 2, y + d / 2, z), (x - w / 2, y + d / 2, z)], mat, 2)


def flower(m, p, colour, h, big=False):
    p = V(p)
    blade(m, p, 0.3, h, "leafB", 30)
    s = 1.35 if big else 1.0
    flat(m, p.x, p.y, p.z + h + 0.12, 1.8 * s, 0.7 * s, colour)
    flat(m, p.x, p.y, p.z + h + 0.14, 0.7 * s, 1.8 * s, colour)
    m.box((0.65 * s, 0.65 * s, 0.4), p + V((0, 0, h + 0.3)), "yellow" if colour != "yellow" else "orange", 1, skip="b")


def flowers(m, name, colours):
    r = rnd_for(name)
    spots = []
    for n in range(80):
        x, y = r.uniform(-3.4, 3.4), r.uniform(-2.6, 2.6)
        if all(math.hypot(x - a, y - b) > 2.2 for a, b in spots):
            spots.append((x, y))
        if len(spots) == 5:
            break
    for n, (x, y) in enumerate(spots):
        flower(m, (x, y, 0), colours[n % len(colours)], r.uniform(0.7, 1.5), n == 0)
    for n in range(6):
        x, y = r.uniform(-4, 4), r.uniform(-3, 3)
        blade(m, (x, y, 0), 0.55, r.uniform(0.7, 1.4), "leafC" if n % 2 else "drip", r.uniform(0, 180), r.uniform(-0.3, 0.3))


def tufts(m, name):
    r = rnd_for(name)
    for n in range(4):
        x, y = r.uniform(-3, 3), r.uniform(-3, 3)
        for q in range(3):
            blade(m, (x + q * 0.45 - 0.45, y + (q % 2) * 0.3, 0), 0.5, r.uniform(0.8, 1.8), "drip" if q % 2 else "leafC", q * 60, (q - 1) * 0.3)
    for n in range(2):
        s = r.uniform(0.7, 1.3)
        m.box((s, s * 0.8, s * 0.6), (r.uniform(-3, 3), r.uniform(-3, 3), s * 0.3), "stoneB" if n else "stone", 2, turn(r.uniform(0, 90)), skip="b")


# ------------------------------------------------------------------ dinos
def dino_head(v, a, b):
    """A big friendly-fierce head in cells, facing +Y. Origin at the back of the skull, level with the mouth."""
    for i in range(-6, 7):
        for j in range(0, 9):
            for k in range(0, 10):
                if (abs(i) == 6 and (k in (0, 9) or j == 0)) or (k == 9 and (j in (0, 8) or abs(i) >= 5)) or (j == 0 and k in (0, 9)):
                    continue
                v.cells[i, j, k] = a
    for i in range(-5, 6):  # upper jaw, short so it does not hide the eyes from below
        for j in range(9, 15):
            for k in range(0, 4):
                if (abs(i) == 5 and (j == 14 or k == 3)) or (j == 14 and k == 3 and abs(i) > 3):
                    continue
                v.cells[i, j, k] = a
    v.box((-1, 9, 4), (1, 11, 4), b)
    for s in (-1, 1):  # nostrils
        v.box((s * 2, 13, 4), (s * 3, 14, 4), b)
        v.cells[s * 2, 14, 3] = "pupil"
    v.paint(lambda i, j, k: k == 0 and abs(i) <= 4 and 2 <= j <= 13, "mouth")
    for s in (-1, 1):  # cheeks and jaw hinge
        v.box((s * 5, 0, -6), (s * 4, 4, -1), a)
    v.box((-3, 0, -6), (3, 1, -1), a)
    v.box((-3, 2, -6), (3, 2, -1), "mouth")
    for i in range(-4, 5):  # dropped lower jaw
        for j in range(3, 13):
            for k in range(-7, -4):
                if (abs(i) == 4 and (j == 12 or k == -7)) or (j == 12 and k == -7):
                    continue
                v.cells[i, j, k] = "rexBelly" if k == -7 else a
    v.box((-3, 3, -5), (3, 11, -5), "mouth")
    v.box((-2, 3, -4), (2, 9, -4), "tongue")
    v.box((-1, 10, -4), (1, 10, -4), "tongue")
    v.box((0, 10, -3), (0, 10, -3), "tongue")
    for i in (-4, -2, 0, 2, 4):  # upper teeth
        v.cells[i, 14, -1] = "eye"
    for j in (9, 11, 13):
        v.cells[-5, j, -1] = v.cells[5, j, -1] = "eye"
    for s in (-1, 1):
        v.box((s * 4, 14, -2), (s * 4, 14, -1), "eye")  # fangs
        for j in (5, 7, 9, 11):  # lower teeth
            v.cells[s * 4, j, -4] = "eye"
    for i in (-3, -1, 1, 3):
        v.cells[i, 12, -4] = "eye"
    for s in (-1, 1):
        for x in range(2, 7):  # big shiny eyes, standing out from the face
            for k in range(4, 10):
                if not (x in (2, 6) and k in (4, 9)):
                    v.cells[s * x, 9, k] = "eye"
        for x in (2, 3, 4):
            for k in (5, 6, 7):
                v.cells[s * x, 10, k] = "pupil"
        v.cells[s * 3 + (s < 0), 10, 7] = "eye"  # glint
        for x, k in ((1, 8), (2, 8), (3, 9), (4, 9), (5, 10), (6, 10)):  # slanted brows
            v.box((s * x, 8, k), (s * x, 10, k), "rexSpike")
        v.box((s * 7, 7, 5), (s * 7, 9, 8), a)
        v.box((s * 6, 9, 1), (s * 6, 9, 2), "pink")
        for t, (y, z) in enumerate(((2, 10), (1, 11), (1, 12), (0, 13), (-1, 14), (-2, 14))):  # horns
            v.box((s * 5, y, z), (s * (6 if t < 3 else 5), y + (t < 2), z), "bone" if t < 4 else "boneD")
    v.box((0, 12, 4), (0, 13, 4), "bone")
    v.box((0, 12, 5), (0, 12, 5), "bone")
    for j, hgt in ((1, 2), (4, 3), (7, 1)):
        v.box((0, j, 10), (0, j + 1, 9 + hgt), "rexSpike")


def giant_dino(m, top):
    """Rearing on the meteor: roaring grin, little claws up, tail curling down one side."""
    cell = 0.9
    v = Vox(5)
    skin = lambda i, j, k: "rexB" if (k + abs(i) // 3) % 6 < 2 and j < 2 else "rexA"
    v.ellipsoid((0, -2, 8), (5.6, 5.6, 5), skin)
    v.ellipsoid((0, -0.5, 11.5), (5, 4.8, 5), skin)
    v.ellipsoid((0, 1.2, 14.5), (4.4, 4.2, 4.4), skin)
    v.ellipsoid((0, 2.6, 17.5), (3.6, 3.4, 3.2), skin)
    tail = [(0, -5, 7.6, 3.8), (1.5, -9, 6.4, 3.3), (4, -11.5, 4.4, 2.8), (7.5, -12, 2.2, 2.4), (11, -10, 0.2, 2.0), (13, -6.5, -1.4, 1.6), (13.6, -2.5, -2, 1.3), (13.4, 1, -1.4, 1.0)]
    for (ax, ay, az, ar), (bx, by, bz, br) in zip(tail, tail[1:]):
        for t in range(5):
            f = t / 5
            r = ar + (br - ar) * f
            v.ellipsoid((ax + (bx - ax) * f, ay + (by - ay) * f, az + (bz - az) * f), (r, r, r), skin)
    v.paint(lambda i, j, k: abs(i) <= 3 and 6 <= k <= 19 and j > -1 and (i, j + 1, k) not in v.cells, "rexBelly")
    for p in list(v.cells):  # belly plates
        if v.cells[p] == "rexBelly" and p[2] % 3 == 0:
            v.cells[p] = "boneD"
    for s in (-1, 1):
        v.ellipsoid((s * 5.2, -1, 5.6), (2.3, 3.6, 4), "rexA")
        v.box((s * 5 - 1, -1, 1), (s * 5 + 1, 2, 4), "rexB")
        v.box((s * 5 - 2, -1, 0), (s * 5 + 2, 4, 1), "rexA")
        for t in (-2, 0, 2):
            v.box((s * 5 + t, 5, 0), (s * 5 + t, 6, 0), "bone")
        v.box((min(s * 4, s * 8), 1, 12), (max(s * 4, s * 8), 4, 14), "rexA")  # arms held out and up: rawr
        v.box((min(s * 7, s * 9), 3, 13), (max(s * 7, s * 9), 7, 15), "rexA")
        v.box((min(s * 7, s * 9), 5, 16), (max(s * 7, s * 9), 7, 17), "rexB")
        for x in (7, 9):
            v.box((s * x, 7, 18), (s * x, 7, 19), "bone")
            v.cells[s * x, 8, 19] = "bone"
    for k in range(7, 20, 3):  # back spikes
        back = [j for (i, j, kk) in v.cells if i == 0 and kk == k]
        if back:
            j = min(back)
            v.box((0, j - 2, k), (0, j - 1, k + 1), "rexSpike")
    for x, y, z, r in tail[1:-1]:
        high = [k for (i, j, k) in v.cells if i == round(x) and j == round(y)]
        if high:
            k = max(high)
            v.box((round(x), round(y), k + 1), (round(x), round(y), k + (2 if r > 2 else 1)), "rexSpike")
    yaw = turn(7)
    emit(v, m, cell, (0, -1, top), tile=cell * 2, vary=0.08, rot=yaw)
    h = Vox(8)
    dino_head(h, "rexA", "rexB")
    pivot = V((0, -1, top)) + yaw @ V((0, 0.4, 21.0 * cell))
    emit(h, m, 0.84, pivot, tile=1.68, vary=0.05, rot=turn(7) @ Matrix.Rotation(math.radians(-27), 3, "X"))


# ------------------------------------------------------------------ centrepiece
def crystals(m, at, r, n, size, mats=("gemA", "gemB"), lean=26):
    at = V(at)
    for q in range(n):
        a = TAU * q / n + r.uniform(-0.3, 0.3)
        h = size * (1.0 if q == 0 else r.uniform(0.45, 0.8))
        w = size * (0.34 if q == 0 else 0.25)
        tilt = 0 if q == 0 else lean
        rot = Matrix.Rotation(a, 3, "Z") @ Matrix.Rotation(math.radians(tilt), 3, "Y")
        base = at + V((math.cos(a), math.sin(a), 0)) * (0 if q == 0 else size * 0.3)
        m.box((w, w, h), base + rot @ V((0, 0, h / 2)), mats[q % 2], 2, rot, skip="b")
        m.box((w * 0.55, w * 0.55, w * 0.7), base + rot @ V((0, 0, h + w * 0.3)), mats[0], 2, rot, shade=2, skip="b")


def impact_site(m):
    """Broken stone ring, earth mound and the crashed amber meteor."""
    r = rnd_for("impact")
    for radius, z, mats, seed in ((18.6, 0.6, ("stoneA", "stoneB"), 1), (14.8, 1.7, ("dirtA", "dirtB"), 2)):
        v = Vox(seed)
        n = int(radius / 2) + 1
        for i in range(-n - 1, n + 1):
            for j in range(-n - 1, n + 1):
                d = math.hypot(i * 2 + 1, j * 2 + 1)
                inner = 12.5 if seed == 1 else 8  # covered by what sits on it
                if inner < d <= radius + wobble((i, j, seed), 0.5) * 2.2:
                    v.cells[i, j, 0] = mats[(i + j) % 2]
        emit(v, m, 2, (1, 1, z - 0.4), floor=0, vary=0.1)
    for n in range(22):  # slabs thrown up by the impact
        a = TAU * n / 22 + r.uniform(-0.06, 0.06)
        s = r.uniform(2.2, 3.6)
        rot = Matrix.Rotation(a, 3, "Z") @ Matrix.Rotation(math.radians(r.uniform(14, 40)), 3, "Y")
        m.box((s * 0.75, s, s * 0.9), (math.cos(a) * 15.4, math.sin(a) * 15.4, 1.7 + s * 0.22), ("stoneB", "edge", "stoneA", "dirtB")[n % 4], 2.4, rot)
    cell = 1.25
    v = Vox(9)
    c, rad = (0, 0, 5.4), (11.2, 11.2, 7.6)
    pits = [((7.6, 7.2, 5.9), 2.5), ((-8.6, 5.6, 7.6), 2.1), ((-9.6, -4.8, 5.4), 2.6), ((0.6, -10.8, 6.3), 2.6), ((10.4, -3.6, 6.8), 2.4), ((-3.6, 9.4, 2.3), 1.6), ((2, 8.2, 10.4), 1.7), ((-3.4, 10.0, 4.6), 3.0), ((5.6, 9.2, 2.2), 1.5)]
    rock_ball(v, c, rad, pits, "rockPit", 9)
    # amber seams running out of the craters
    for p, mat in list(v.cells.items()):
        if mat in ("rockA", "rockB") and abs(wobble(p, 0.17, 4.0)) < 0.035:
            v.cells[p] = "gemB"
    for (px, py, pz), size in pits:  # hot heart in every crater
        d = V((px, py, pz)) - V(c)
        heart = V((px, py, pz)) - d.normalized() * (size * 0.95)
        for p in v.cells:
            q = math.dist(p, heart)
            if q <= size * 0.62:
                v.cells[p] = "amber"
            elif q <= size * 1.15 and v.cells[p] == "rockPit" and (p[0] + p[1] + p[2]) % 3 == 0:
                v.cells[p] = "gemB"
    emit(v, m, cell, (0, 0, 2.2), tile=2.5, floor=0, vary=0.3)
    for (px, py, pz), size in pits[:5] + pits[-2:-1]:  # crystals standing in the craters
        d = (V((px, py, pz)) - V(c)).normalized()
        base = (V((px, py, pz)) - d * size * 0.8) * cell + V((0, 0, 2.2))
        axis = (d + V((0, 0, 0.55))).normalized()
        rot = axis.to_track_quat("Z", "Y").to_matrix()
        for q, (off, h) in enumerate(((0, 3.8), (0.9, 2.5), (-0.9, 2.0))):
            side = rot @ V((off, off * 0.4 * (-1) ** q, 0))
            w = 1.0 if q == 0 else 0.7
            m.box((w, w, h * size / 2.4), base + side + axis * (h * size / 4.8), ("gemA", "gemB")[q % 2], 2, rot, skip="b")
    for n in range(8):  # crystal bursts around the foot
        a = TAU * n / 8 + 0.2
        crystals(m, (math.cos(a) * 16.6, math.sin(a) * 16.6, 0.8), r, 3, 2.6 + (n % 3) * 1.0)
    thrown = Mesh(m.kit, "Thrown")
    thrown_earth(thrown, 13.6, ("edge", "rockB"), "impact", 18)
    for key, (verts, uvs) in thrown.parts.items():
        a, b = m.parts.setdefault(key, ([], []))
        a.extend((x, y, z + 1.4) for x, y, z in verts)
        b.extend(uvs)
    for n, a in enumerate((0.55, 2.6, 4.1)):  # bones turned up by the crash
        p = V((math.cos(a) * 17.2, math.sin(a) * 17.2, 1.35))
        rot = turn(math.degrees(a) + 90)
        m.box((3.6, 0.6, 0.6), p, "bone", 2, rot)
        for s in (-1, 1):
            for t in (-1, 1):
                m.box((0.7, 0.7, 0.7), p + rot @ V((s * 1.9, t * 0.4, 0)), "bone", 1)


# ------------------------------------------------------------------ stalls
def counter_frame(m, stripe, icon):
    for x in (-6.4, 6.4):
        m.box((1.2, 1.2, 11.8), (x, -3.6, 5.9), "wood", skip="b")
        m.box((1.2, 1.2, 10), (x, 3.6, 5), "wood", skip="b")
        m.box((1.7, 1.7, 0.8), (x, 3.6, 0.4), "woodD", 2, skip="b")
    m.box((14, 0.8, 9.4), (0, -4, 4.7), "woodL", skip="b")
    m.box((14.2, 1.1, 0.7), (0, -4, 9.6), "woodD", 4)
    m.box((14, 3, 3.6), (0, 3.2, 1.8), "wood", 2, skip="b")
    m.box((15, 4, 0.7), (0, 3.2, 3.9), "woodL", 2)
    m.box((14.1, 0.3, 0.6), (0, 4.75, 3.2), stripe, 2, skip="kt")
    m.box((5.4, 0.3, 2.6), (0, 4.75, 1.5), "cream", 3, skip="kb")  # the shop's picture
    icon(m)
    for n in range(8):  # striped awning stepping down to the front
        x, c = -7.875 + n * 2.25, stripe if n % 2 else "white"
        for t in range(5):
            m.box((2.25, 2.0, 0.7), (x, -4.6 + t * 2, 12.4 - t * 0.45), c, 2.25, skip=("" if t == 0 else "k") + ("" if n in (0, 7) else "lr"))
        m.box((2.25, 0.5, 1.2), (x, 4.6, 9.95), c, 2.25)
        m.box((1.2, 0.5, 0.55), (x, 4.6, 9.1), c, 2.25, skip="t")
    m.box((10, 0.6, 2.8), (0, 4.6, 13.8), "woodD", 2)  # blank sign board, the game writes on it
    m.box((11, 0.4, 3.8), (0, 4.4, 13.8), "wood", 2)
    for x in (-5.6, 5.6):
        m.box((0.8, 0.9, 4.2), (x, 4.5, 13.8), stripe, 1)
    for x in (-4, 4):
        m.box((0.7, 0.7, 2.6), (x, 4.1, 11.3), "woodD")


def icon_tools(m):
    pickaxe(m, (-1.6, 5.05, 0.5), (0.9, 5.05, 2.5))
    shovel(m, (1.6, 5.05, 0.4), (-0.9, 5.05, 2.6))


def icon_trails(m):
    for n, c in enumerate(("red", "orange", "yellow", "leafC", "blue", "purple")):
        m.box((0.75, 0.3, 0.75), (-2 + n * 0.8, 5.0, 0.8 + n * 0.27 + math.sin(n * 1.4) * 0.25), c, 1, skip="k")


def icon_mounts(m):
    for x in (-0.9, 0.9):
        m.box((0.6, 0.3, 1.7), (x, 5.0, 1.45), "blue", 2, skip="k")
        m.box((0.95, 0.35, 0.4), (x * 1.05, 5.02, 0.6), "dark", 1, skip="k")
    m.box((2.4, 0.3, 0.6), (0, 5.0, 2.45), "blue", 2.4, skip="k")


def icon_traps(m):
    for z, w in ((0.7, 3.2), (1.3, 2.4), (1.9, 1.6), (2.5, 0.8)):
        m.box((w, 0.3, 0.6), (0, 5.0, z), "orange", 4, skip="k")
    m.box((0.4, 0.3, 0.9), (0, 5.15, 1.75), "dark", 1, skip="k")
    m.box((0.4, 0.3, 0.35), (0, 5.15, 0.85), "dark", 1, skip="k")


def crate(m, pos, s, mat="woodL", rz=0.0):
    rot = turn(rz)
    p = V(pos) + V((0, 0, s / 2))
    m.box((s, s, s), p, mat, s, rot, skip="b")
    for dx in (-1, 1):
        for dy in (-1, 1):
            m.box((s * 0.16, s * 0.16, s * 1.02), p + rot @ V((dx * s * 0.45, dy * s * 0.45, 0)), "woodD", 2, rot, skip="b")


def barrel(m, pos, rad=1.5, high=3.4, mat="wood"):
    p = V(pos)
    for rz in (0, 45):
        m.box((rad * 1.72, rad * 1.72, high * (1 if rz == 0 else 0.98)), p + V((0, 0, high / 2)), mat, high, turn(rz), skip="b")
    for z in (0.22, 0.78):
        for rz in (0, 45):
            m.box((rad * 1.86, rad * 1.86, 0.35), p + V((0, 0, high * z + (rz > 0) * 0.02)), "metal", 2, turn(rz), skip="tb" if z < 0.5 else "b")


def pickaxe(m, foot, top, head="metal"):
    foot, top = V(foot), V(top)
    m.beam(foot, top, 0.45, "woodL")
    up = (top - foot).normalized()
    side = up.cross(V((0, 1, 0))).normalized()
    m.box((0.9, 0.7, 0.9), top, "woodD", 1)
    for s in (-1, 1):
        a = top + side * s * 0.45
        b = top + side * s * 1.7 - up * 0.35
        c = top + side * s * 2.3 - up * 1.0
        m.beam(a, b, 0.6, head, 2)
        m.beam(b, c, 0.45, head, 2)


def shovel(m, foot, top, blade="metal"):
    foot, top = V(foot), V(top)
    up = (top - foot).normalized()
    m.beam(foot + up * 1.6, top, 0.4, "woodL")
    rot = up.to_track_quat("Z", "Y").to_matrix()
    m.box((1.7, 0.35, 1.8), foot + up * 1.1, blade, 2, rot)
    m.box((1.0, 0.35, 0.5), foot + up * 0.1, blade, 2, rot)
    m.box((1.4, 0.45, 0.45), top, "woodD", 2, rot)


def drill_bit(m, start, axis, length, width):
    """Cone of stacked squares, each turned a bit, so it reads as a spiral."""
    start, axis = V(start), V(axis).normalized()
    rot = axis.to_track_quat("Z", "Y").to_matrix()
    n = 6
    for q in range(n):
        w = width * (1 - q / (n + 0.4))
        m.box((w, w, length / n * 1.05), start + axis * (length * (q + 0.5) / n), "metal" if q % 2 == 0 else "gold", 2,
              rot @ Matrix.Rotation(q * 0.62, 3, "Z"))


def stall_tools(m):
    counter_frame(m, "red", icon_tools)
    for x in (-10.8, -8.2):  # big drill standing on a pallet
        m.box((0.9, 4.4, 0.7), (x, 1.2, 0.35), "woodD", 2, skip="b")
    m.box((3.6, 4.4, 0.4), (-9.5, 1.2, 0.9), "wood", 2)
    drill_bit(m, (-9.5, 1.2, 5.0), (0, 0, -1), 3.9, 2.6)
    m.box((2.2, 2.2, 0.7), (-9.5, 1.2, 5.3), "dark", 2)
    m.box((3.0, 3.0, 2.6), (-9.5, 1.2, 6.9), "yellow", 3)
    m.box((3.2, 3.2, 0.5), (-9.5, 1.2, 6.4), "dark", 2)
    m.box((2.2, 2.2, 1.0), (-9.5, 1.2, 8.7), "red", 2.2)
    for s in (-1, 1):
        m.box((1.3, 0.6, 0.6), (-9.5 + s * 2.1, 1.2, 7.2), "metal", 2)
        m.box((0.7, 0.8, 1.6), (-9.5 + s * 2.7, 1.2, 6.8), "dark", 2)
    for x in (8.2, 12.2):  # rack of picks and shovels
        m.box((0.6, 0.6, 4.6), (x, 0.6, 2.3), "woodD", 4, skip="b")
    m.box((4.8, 0.7, 0.6), (10.2, 0.6, 4.2), "woodD", 4)
    pickaxe(m, (8.8, 2.6, 0.2), (8.8, 0.9, 6.6))
    shovel(m, (10.2, 2.6, 0.1), (10.2, 0.9, 6.4))
    pickaxe(m, (11.6, 2.6, 0.2), (11.6, 0.9, 5.6), "gold")
    # on the counter: hand drill, hard hat, gems
    m.box((2.4, 1.5, 1.4), (-3.9, 3.4, 5.2), "orange", 2)
    m.box((0.8, 1.0, 1.0), (-4.3, 3.4, 4.5), "dark", 1)
    m.box((0.5, 1.6, 1.5), (-5.3, 3.4, 5.2), "dark", 2)
    drill_bit(m, (-2.7, 3.4, 5.2), (1, 0, 0), 2.3, 1.2)
    m.box((2.6, 2.6, 0.35), (1.4, 3.3, 4.45), "yellow", 3, skip="b")
    m.box((2.0, 2.0, 1.0), (1.4, 3.3, 5.1), "yellow", 2, skip="b")
    m.box((0.4, 2.1, 0.3), (1.4, 3.3, 5.75), "white", 2)
    for n, (dx, h) in enumerate(((-0.7, 1.3), (0, 2.1), (0.7, 1.0))):
        m.box((0.65, 0.65, h), (4.8 + dx, 3.3, 4.25 + h / 2), ("gemA", "gemB")[n % 2], 2, skip="b")
    pickaxe(m, (-5.2, -3.3, 2.6), (-1.6, -3.3, 7.2), "gold")  # hung on the back wall
    shovel(m, (5.4, -3.3, 2.4), (1.8, -3.3, 7.2))


def ribbon(m, top, length, width, colour, phase, rz=0.0):
    top, rot = V(top), turn(rz)
    n = 7
    pts = [top + rot @ V((math.sin(q * 1.3 + phase) * 0.45 * q / n, math.cos(q * 1.1 + phase) * 0.35 * q / n, -length * q / n)) for q in range(n + 1)]
    w = rot @ V((width / 2, 0, 0))
    for q, (a, b) in enumerate(zip(pts, pts[1:])):
        quad = [b - w, b + w, a + w, a - w]
        m.quad(quad, colour, 1 + (q % 3 == 0))
        m.quad([quad[1], quad[0], quad[3], quad[2]], colour, 1 + (q % 3 == 0))


RAINBOW = ("red", "orange", "yellow", "leafC", "teal", "blue", "purple", "pink")


def stall_trails(m):
    counter_frame(m, "purple", icon_trails)
    for x in (-12.6, -8.2):  # ribbon rack
        m.box((0.7, 0.7, 9), (x, 2.4, 4.5), "woodD", 4, skip="b")
        m.box((1.8, 1.8, 0.6), (x, 2.4, 0.3), "wood", 2, skip="b")
    m.box((5.4, 0.8, 0.8), (-10.4, 2.4, 9), "woodL", 4)
    for n in range(6):
        ribbon(m, (-12.0 + n * 0.64, 2.4 + (n % 2) * 0.3, 8.6), 6.2 + (n % 3) * 0.7, 0.62, RAINBOW[n], n * 1.7)
    for n in range(8):  # streamers under the awning edge
        ribbon(m, (-7.4 + n * 2.1, 4.95, 9.2), 2.0 + (n % 3) * 0.6, 0.5, RAINBOW[(n + 2) % 8], n)
    # spools on the counter
    for n, c in enumerate(("red", "yellow", "teal", "blue", "pink")):
        x = -5.4 + n * 2.7
        m.box((1.8, 1.8, 0.3), (x, 3.3, 4.4), "woodD", 2, skip="b")
        m.box((1.35, 1.35, 1.5), (x, 3.3, 5.3), c, 2, turn(45 * (n % 2)), skip="tb")
        m.box((1.8, 1.8, 0.3), (x, 3.3, 6.2), "woodD", 2)
    # a rainbow trail swirling up beside the stall
    m.box((3.4, 3.4, 0.8), (10.2, 1.6, 0.4), "stoneB", 3.4, skip="b")
    m.box((0.5, 0.5, 8.4), (10.2, 1.6, 4.8), "metal", 4)
    for q in range(30):
        a = q * 0.5
        rad = 2.3 - q * 0.038
        s = 0.95 - q * 0.008
        m.box((s, s, s * 0.62), (10.2 + math.cos(a) * rad, 1.6 + math.sin(a) * rad, 1.3 + q * 0.275), RAINBOW[(q // 3) % 8], 2, turn(math.degrees(a)))
    m.box((1.3, 1.3, 1.3), (10.2, 1.6, 9.6), "gold", 2, spin(45, 35, 0))
    for n in range(5):  # sample swatches on the back wall
        m.box((1.6, 0.3, 4.6), (-4.8 + n * 2.4, -3.45, 5), RAINBOW[(n * 3) % 8], 2, skip="k")
        m.box((2.0, 0.5, 0.5), (-4.8 + n * 2.4, -3.45, 7.5), "woodD", 2)


def saddle(m, pos, cloth_mat="blue", rz=0.0, s=1.0):
    p, rot = V(pos), turn(rz)

    def box(size, off, mat, tile=2.0):
        m.box(V(size) * s, p + rot @ (V(off) * s), mat, tile, rot)

    box((2.6, 3.6, 0.35), (0, 0, 0.1), cloth_mat)
    for x in (-1, 1):
        box((0.35, 3.6, 1.5), (x * 1.38, 0, -0.55), cloth_mat)
        box((0.4, 3.62, 0.3), (x * 1.45, 0, -1.3), "gold")
        box((0.25, 0.4, 1.9), (x * 1.62, 0.2, -0.6), "dark")
        box((0.5, 0.9, 0.55), (x * 1.72, 0.2, -1.7), "metal")
    box((2.2, 2.9, 0.7), (0, 0, 0.55), "leather")
    box((2.2, 0.75, 1.0), (0, -1.25, 1.2), "leather")
    box((1.6, 0.6, 0.6), (0, 1.3, 1.1), "leather")
    box((0.5, 0.5, 0.9), (0, 1.45, 1.65), "woodD")
    box((0.85, 0.85, 0.4), (0, 1.45, 2.2), "gold")


def stall_mounts(m):
    counter_frame(m, "blue", icon_mounts)
    # saddle on a trestle
    m.box((1.4, 5.4, 1.0), (-10, 1.2, 3.4), "wood", 4)
    for y in (-0.9, 3.3):
        for s in (-1, 1):
            m.beam((-10 + s * 1.6, y, 0), (-10 + s * 0.3, y, 3.2), 0.6, "woodD", 4)
    saddle(m, (-10, 1.2, 4.15), "red", 0, 1.12)
    saddle(m, (-4.1, 3.3, 5.6), "teal", 90, 0.8)
    # a friendly young dino looking over a post
    m.box((1.6, 1.6, 4.4), (12.2, 2.0, 2.2), "woodD", 4, skip="b")
    m.box((3.8, 3.8, 0.6), (12.2, 2.0, 0.3), "wood", 3, skip="b")
    h = Vox(12)
    mini_head(h)
    emit(h, m, 0.68, (12.2, 1.2, 5.8), vary=0.06, rot=turn(14))
    for n, (x, z) in enumerate(((8.6, 0), (12.4, 0), (10.6, 1.5))):  # hay bales
        if n < 2:
            m.box((2.6, 2.0, 1.5), (x, 4.4, z + 0.75), "hay", 2, turn(8 if n else -6), skip="b")
            m.box((0.3, 2.06, 1.54), (x, 4.4, z + 0.77), "leather", 2, turn(8 if n else -6), skip="b")
    # feed bucket and reins on the counter
    barrel(m, (4.4, 3.3, 4.25), 1.1, 1.6)
    for q in range(5):
        m.box((0.6, 0.6, 1.2), (3.9 + q * 0.28, 3.1 + (q % 2) * 0.4, 6.2), "drip", 1, spin(0, -20 + q * 10, 0))
    for x in (-3.5, 0.5, 4.5):  # horseshoes and tack on the back wall
        for dx in (-0.8, 0.8):
            m.box((0.45, 0.3, 1.5), (x + dx, -3.45, 5.6), "metal", 2)
        m.box((2.05, 0.3, 0.45), (x, -3.45, 6.5), "metal", 2)


def mini_head(v):
    """Small cute dino head, cells, facing +Y."""
    for i in range(-3, 4):
        for j in range(0, 5):
            for k in range(0, 6):
                if not ((abs(i) == 3 and (k in (0, 5) or j == 0)) or (k == 5 and j in (0, 4))):
                    v.cells[i, j, k] = "blueA"
    v.box((-2, 5, 0), (2, 8, 2), "blueA")
    v.box((-2, 3, -2), (2, 7, -2), "blueB")
    v.box((-2, 2, -1), (2, 3, -1), "mouth")
    v.box((-1, 4, -1), (1, 6, -1), "tongue")
    for i in (-2, 0, 2):
        v.cells[i, 8, -1] = "eye"
    for s in (-1, 1):
        v.cells[s, 8, 3] = "pupil"
        for x in (1, 2):
            for k in (3, 4, 5):
                v.cells[s * x, 5, k] = "eye"
        v.cells[s, 6, 3] = v.cells[s, 6, 4] = "pupil"
        v.box((s * 2, 1, 6), (s * 2, 2, 7), "bone")
    v.box((0, 0, 6), (0, 3, 6), "yellow")


def bear_trap(m, pos, s=1.0, rz=0.0):
    p, rot = V(pos), turn(rz)

    def box(size, off, mat, extra=None):
        m.box(V(size) * s, p + rot @ (V(off) * s), mat, 2, rot @ (extra or Matrix.Identity(3)))

    box((2.0, 2.0, 0.3), (0, 0, 0.25), "metal")
    box((1.1, 1.1, 0.25), (0, 0, 0.5), "red")
    box((5.6, 0.45, 0.3), (0, 0, 0.2), "dark")
    for side in (-1, 1):  # two open jaws with teeth
        box((1.0, 0.9, 0.9), (side * 2.7, 0, 0.55), "metal")
        for q in range(8):
            a0, a1 = math.pi * q / 8, math.pi * (q + 1) / 8
            r = 2.7
            lift = math.radians(38)
            pa = V((r * math.cos(a0), side * r * math.sin(a0) * math.cos(lift), 0.45 + r * math.sin(a0) * math.sin(lift)))
            pb = V((r * math.cos(a1), side * r * math.sin(a1) * math.cos(lift), 0.45 + r * math.sin(a1) * math.sin(lift)))
            m.beam(p + rot @ (pa * s), p + rot @ (pb * s), 0.5 * s, "metal", 2)
            if 0 < q:
                m.box(V((0.28, 0.28, 0.85)) * s, p + rot @ ((pa + V((0, -side * 0.28, 0.45))) * s), "bone", 2, rot)


def tar_barrel(m, pos, rad=2.2, high=4.6):
    p = V(pos)
    barrel(m, pos, rad, high, "woodD")
    for rz in (0, 45):
        m.box((rad * 1.5, rad * 1.5, 0.5 + (rz > 0) * 0.02), p + V((0, 0, high + 0.2)), "tar", 4, turn(rz), skip="b")
    for x, y, d in ((0.3, 1, 2.6), (-1, 0.3, 1.5), (0.9, -0.5, 1.9)):
        m.box((0.8, 0.45, d), p + V((x * 1.4, y * rad * 0.92 if y > 0 else -rad * 0.92, high - d / 2 + 0.2)), "tar", 2)
    for x, y, w in ((1.6, 2.0, 2.6), (-1.0, 2.6, 1.8), (2.6, 0.4, 1.4)):
        m.box((w, w * 0.8, 0.3), p + V((x, y, 0.15)), "tar", 3, turn(x * 20), skip="b")
    for x, y in ((0.6, 0.4), (-0.7, -0.5)):
        m.box((0.7, 0.7, 0.45), p + V((x, y, high + 0.6)), "tarShine", 1)


def stall_traps(m):
    counter_frame(m, "orange", icon_traps)
    tar_barrel(m, (-10.2, 1.0, 0))
    barrel(m, (-10.6, -3.2, 0), 1.4, 3.0, "woodL")
    bear_trap(m, (10.8, 2.2, 0.1), 1.25, 12)
    for q in range(6):  # chain from the trap to a stake
        m.box((0.75, 0.3, 0.45) if q % 2 else (0.75, 0.45, 0.3), (10.6 + q * 0.12, -0.9 - q * 0.6, 0.3), "metal", 1)
    m.box((0.9, 0.9, 2.2), (11.4, -4.6, 1.1), "woodD", 2, skip="b")
    bear_trap(m, (-3.6, 3.3, 4.25), 0.55, 0)
    for x, c in ((1.0, "tar"), (2.6, "leafC"), (4.2, "orange")):
        m.box((1.2, 1.2, 1.4), (x, 3.3, 4.95), c, 2, skip="b")
        m.box((0.8, 0.8, 0.45), (x, 3.3, 5.85), "woodL", 1, skip="b")
    for n in range(7):  # net on the back wall
        x = -5.4 + n * 1.8
        m.beam((x, -3.45, 2.6), (x, -3.45, 7.6), 0.22, "rope")
    for n in range(4):
        z = 3.0 + n * 1.45
        m.beam((-5.6, -3.4, z), (5.6, -3.4, z), 0.22, "rope")
    m.box((3.0, 0.3, 3.0), (0, -3.2, 5.2), "yellow", 3, spin(0, 45, 0))
    m.box((0.5, 0.25, 1.4), (0, -3.0, 5.55), "dark", 2)
    m.box((0.5, 0.25, 0.5), (0, -3.0, 4.3), "dark", 2)


# ------------------------------------------------------------------ stone frames
def footprint(m, x, y, z, s=1.0, mat="dark", face=1):
    """Carved three-toed print on a face looking along Y."""
    m.box((1.3 * s, 0.22, 1.2 * s), (x, y, z), mat, 2)
    m.box((0.7 * s, 0.22, 0.5 * s), (x, y, z - 0.8 * s), mat, 2)
    for t, dz in ((-0.75, 1.15), (0, 1.45), (0.75, 1.15)):
        m.box((0.45 * s, 0.22, 0.9 * s), (x + t * s, y, z + dz * s), mat, 2)


def crack(m, pts, y, mat="rockPit"):
    for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        m.beam((ax, y, az), (bx, y, bz), 0.18, mat)


def frame_base(m, name):
    r = rnd_for(name)
    m.box((17, 7, 0.7), (0, -5, 0.35), ("stoneB", "stoneA"), 2, skip="b")
    m.box((15.5, 5.4, 0.7), (0, -5.3, 1.0), ("stoneA", "stoneB"), 2, skip="b")
    for s in (-1, 1):
        m.box((4.2, 4.2, 2.6), (s * 6.2, -5, 2.4), "stoneB", 2)
        for n, (w, z, h) in enumerate(((3.2, 5.5, 3.6), (3.0, 9.1, 3.6), (3.2, 12.3, 2.8))):
            m.box((w, w, h), (s * 6.2 + (n == 1) * s * 0.1, -5, z), "stoneA" if n != 1 else "stoneB", 3.4)
        m.box((4.2, 4.2, 1.2), (s * 6.2, -5, 14.2), "stoneB", 2.2)
        m.box((4.6, 4.6, 0.8), (s * 6.2, -5, 15.0), "stoneA", 2.3)
        m.box((3.4, 3.4, 0.7), (s * 6.2, -5, 10.9), "moss", 1.7)
        m.box((1.5, 0.45, 2.4), (s * 6.2 + s * 0.8, -3.35, 9.6), "moss", 1.5)
        m.box((0.8, 0.45, 1.4), (s * 6.2 - s * 0.9, -3.35, 10.0), "moss", 1.4)
        for n in range(3):  # moss and grass creeping up the foot
            w = r.uniform(1.2, 2.0)
            m.box((w, w * 0.6, w * 0.7), (s * (6.2 + r.uniform(-1.6, 1.8)), -2.6 + r.uniform(-0.2, 0.4), 1.4 + w * 0.3), "moss" if n else "leafC", 2)
    m.box((17.4, 4, 3.2), (0, -5, 17.0), ("stoneA", "stoneB"), 3.2)
    for s in (-1, 1):
        m.box((2.4, 4.4, 1.6), (s * 9.2, -5, 17.4), "stoneB", 2.4)
    m.box((17.8, 4.5, 0.7), (0, -5, 18.95), "moss", 2)
    m.box((12, 3.6, 1.6), (0, -5, 20.0), "stoneB", 3)
    for x, d in ((-7.6, 2.8), (-6.2, 1.2), (5.8, 1.6), (7.6, 2.4), (-2.6, 0.5), (3.2, 0.6)):
        m.box((1.3, 0.5, d), (x, -2.8, 18.7 - d / 2), "moss", 1.6)
    # blank tablet, the game writes on it
    m.box((9.8, 0.3, 2.9), (0, -2.9, 17.0), "boneD", 2)
    m.box((9.0, 0.45, 2.2), (0, -2.87, 17.0), "rockPit", 3)
    crack(m, [(-8.4, 18.5), (-7.6, 17.4), (-8.0, 16.6), (-7.2, 15.6)], -2.98)
    crack(m, [(8.2, 15.6), (7.4, 16.6), (8.0, 17.2)], -2.98)
    crack(m, [(-7.3, 8.6), (-6.4, 7.6), (-6.9, 6.8), (-6.0, 5.6)], -3.45)
    crack(m, [(6.6, 6.2), (5.8, 5.2), (6.3, 4.4)], -3.45)
    m.box((8.6, 1.0, 13), (0, -5.9, 8.0), "stoneB", 3.3, skip="k")
    m.box((9.0, 1.4, 0.9), (0, -5.8, 14.9), "stoneA", 3)
    # pad
    m.box((11.4, 11.4, 0.45), (0, 4, 0.22), "stoneB", 2.85, skip="b")
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.box((1.8, 1.8, 0.9), (sx * 5.1, 4 + sy * 5.1, 0.45), "stoneA", 1.8, skip="b")
            m.box((0.9, 0.9, 0.5), (sx * 5.1, 4 + sy * 5.1, 1.1), "padGlow", 1)
    m.box((9, 9, 0.5), (0, 4, 0.45), "padGlow", 3, skip="b")


def relief(m, v, z):
    emit(v, m, 0.6, (0, -5.1, z), vary=0.05, skip=((0, -1, 0),))


def frame_index(m):
    frame_base(m, "index")
    for s in (-1, 1):
        footprint(m, s * 6.2, -3.4, 7.4, 0.95)
        footprint(m, s * 6.2, -3.4, 12.2, 0.75)
    v = Vox(1)  # open book: a footprint on one page, writing on the other
    for i in range(-7, 8):
        lift = (0, 1, 2, 2, 1, 1, 0, 0)[abs(i)]
        for k in range(-5, 5):
            v.cells[i, 0, k + lift] = "leather"
        if 0 < abs(i) < 7:
            for k in range(-4, 4):
                v.cells[i, 1, k + lift] = "bone"
    v.box((0, 0, -6), (0, 1, 4), "woodD")
    for i, k in ((-6, 2), (-5, 3), (-4, 3), (-3, 3), (-2, 3), (-6, 0), (-5, 0), (-4, 0), (-3, 0), (-2, 0), (-5, -2), (-4, -2), (-3, -2)):
        v.cells[i, 1, k] = "boneD"
    for i, k in ((3, -3), (4, -3), (5, -3), (3, -2), (4, -2), (5, -2), (4, -1), (2, 0), (2, 1), (4, 1), (4, 2), (6, 0), (6, 1)):  # footprint
        v.cells[i, 1, k] = "rockPit"
    relief(m, v, 5.8)
    a = Vox(2)  # ammonite above the book
    for i in range(-5, 6):
        for k in range(-4, 5):
            d = math.hypot(i, k)
            if d <= 4.6:
                band = (d - math.atan2(k, i) / TAU * 2.0) % 2.0
                a.cells[i, 0, k] = "bone" if band >= 0.75 else "edge"
                if band >= 0.75 and d > 0.8:
                    a.cells[i, 1, k] = "bone"
    relief(m, a, 11.6)
    m.box((3.8, 1.6, 3.2), (0, -5, 22.2), "stoneA", 3)
    footprint(m, 0, -4.1, 22.0, 0.85)


def inside(p, tri):
    signs = []
    for (ax, ay), (bx, by) in zip(tri, tri[1:] + tri[:1]):
        signs.append((bx - ax) * (p[1] - ay) - (by - ay) * (p[0] - ax))
    return all(c >= -0.01 for c in signs) or all(c <= 0.01 for c in signs)


def frame_rebirth(m):
    frame_base(m, "rebirth")
    for s in (-1, 1):
        for z in (6.4, 11.8):  # little carved eggs
            for w, h, dz in ((0.9, 0.5, -0.9), (1.5, 1.2, -0.15), (1.1, 0.6, 0.7), (0.6, 0.4, 1.15)):
                m.box((w, 0.22, h), (s * 6.2, -3.4, z + dz), "rockPit", 2)
    v = Vox(3)  # egg inside a circling arrow
    for i in range(-4, 5):
        for k in range(-6, 7):
            d = math.hypot(i / 3.6, k / (5.0 if k > 0 else 4.2))
            if d <= 1.02:
                v.cells[i, 0, k] = "eggA"
                v.cells[i, 1, k] = "eggB" if wobble((i, 3, k), 0.5, 8) > 0.17 else "eggA"
    for i in range(-3, 4):  # hatching crack
        v.cells[i, 1, abs((i + 1) % 4 - 2) - 1] = "dark"
    relief(m, v, 8.2)
    a = Vox(4)
    ra, rb = 6.5, 8.6
    on = lambda deg, r=1.0: (math.cos(math.radians(deg)) * ra * r, math.sin(math.radians(deg)) * rb * r)
    heads = [[on(194, 0.55), on(194, 1.45), on(246)], [on(14, 0.55), on(14, 1.45), on(66)]]
    for i in range(-9, 10):
        for k in range(-12, 13):
            d = math.hypot(i / ra, k / rb)
            ang = math.degrees(math.atan2(k, i)) % 360
            ring = 0.88 <= d <= 1.12 and not (18 < ang < 80) and not (198 < ang < 260)
            if ring or any(inside((i, k), t) for t in heads):
                a.cells[i, 0, k] = a.cells[i, 1, k] = "padGlow"
    relief(m, a, 8.2)
    g = Vox(6)
    g.ellipsoid((0, 0, 0), (2.6, 2.2, 3.2), lambda i, j, k: "eggB" if wobble((i, j, k), 0.6, 2) > 0.15 else "eggA")
    emit(g, m, 0.7, (0, -5, 22.8), vary=0.1)


# ------------------------------------------------------------------ timber gate
def gate_mesh(m):
    """Between the hub and the lane. Local +Y faces the lane."""
    for s in (-1, 1):
        x = s * 31.5
        for dx in (-2, 2):
            for dy in (-2, 2):
                m.box((3, 3, 30), (x + dx, dy, 15), "wood", 4, skip="b")
        for z in (6, 15.5, 25):
            m.box((8.2, 8.2, 1.4), (x, 0, z), "woodD", 4)
        m.box((9, 9, 1.8), (x, 0, 0.9), "stoneB", 3, skip="b")
        m.box((8, 8, 1.2), (x, 0, 2.4), "stoneA", 4)
        m.box((10, 10, 1.6), (x, 0, 30.8), "woodD", 4)
        m.beam((x - s * 3, 0, 18), (x - s * 14, 0, 27.4), 2, "wood")
        m.box((3, 3, 3.6), (x, 0, 33.6), "bulb", 3)
        for dx in (-1.5, 1.5):
            for dy in (-1.5, 1.5):
                m.box((0.6, 0.6, 3.6), (x + dx, dy, 33.6), "woodD", 4)
        m.box((4.4, 4.4, 0.8), (x, 0, 35.8), "woodD", 4)
        m.box((2.4, 2.4, 0.8), (x, 0, 36.6), "wood", 3)
        for face in (-1, 1):
            y = face * 3.6
            footprint(m, x, y, 10.6, 1.3, "woodD")
            for n, (vx, d) in enumerate(((-3.2, 4.5), (-2.2, 2.0), (2.6, 3.0), (3.4, 1.4))):  # vines
                m.box((0.9, 0.5, d), (x + vx * s, y * 1.03, 30 - d / 2), "moss" if n % 2 else "drip", 1.5)
    for y in (-2.4, 2.4):
        m.box((74, 2.4, 3), (0, y, 28), "wood", 4)
    for x in (-37.6, 37.6):
        m.box((1.6, 7.6, 3.6), (x, 0, 28), "woodD", 4)
    m.box((55, 1.6, 2.0), (0, 0, 28.2), "woodL", 4)
    for n in range(7):
        m.box((2, 6, 1.6), (-27 + n * 9, 0, 30.2), "woodD", 2)
    for x in (-8.5, 8.5):  # chain links
        m.box((0.9, 0.5, 0.6), (x, 0, 26.95), "metal", 1)
    # blank sign, the game writes on both sides. Kept high: the stage 1 banner must show under it from the spawn.
    m.box((22, 1.4, 5.6), (0, 0, 23), "woodL", 2.8)
    for z in (19.8, 26.2):
        m.box((24, 2, 1), (0, 0, z), "woodD", 4)
    for x in (-11.5, 11.5):
        m.box((1.2, 2, 5.6), (x, 0, 23), "woodD", 4)
        for y in (-1.1, 1.1):
            for z in (21.2, 24.8):
                m.box((0.5, 0.3, 0.5), (x, y, z), "gold", 1)
    v = Vox(2)  # horned skull on top, looking into the hub
    v.ellipsoid((0, 3, 5), (5, 4.4, 4.6), "bone")
    v.box((-2, -5, 1), (2, 0, 4), "bone")
    v.box((-2, -4, -2), (2, 1, -1), "boneD")
    v.box((-1, -4, 0), (1, 0, 0), "dark")
    for x in (-2, 0, 2):
        v.cells[x, -5, 0] = v.cells[x, -4, 0] = "bone"
    for s in (-1, 1):
        v.carve((s * 3, -0.6, 5.4), (1.5, 1.6, 1.7), "dark")
        v.cells[s, -5, 4] = "dark"
        for n, (x, z) in enumerate(((5, 8), (6, 9), (7, 10), (8, 10), (9, 11), (9, 12), (9, 13), (8, 14))):
            v.box((s * x, 2, z), (s * x, 3 - n // 5, z), "bone" if n < 5 else "boneD")
    v.paint(lambda i, j, k: k == 9 or (abs(i) > 3 and k > 6 and abs(i) < 5), "boneD")
    emit(v, m, 1.0, (0, -1.2, 32.4), tile=2, vary=0.06)
    m.box((12, 7, 0.9), (0, 0, 30.1), "woodD", 4)
    for s in (-1, 1):
        lights(m, (s * 27.5, -4.2, 29.4), (0, -4.2, 29.0), 1.4, 8)
        lights(m, (s * 27.5, 4.2, 29.4), (0, 4.2, 29.0), 1.4, 7)
        for y in (-4.2, 4.2):
            m.box((0.5, 2.4, 0.5), (0, y * 0.75, 29.1), "woodD", 2)


# ------------------------------------------------------------------ filling
def lamp(m):
    m.box((2.8, 2.8, 1.0), (0, 0, 0.5), "stoneB", 2.8, skip="b")
    m.box((2.0, 2.0, 0.6), (0, 0, 1.3), "stoneA", 2)
    m.box((1.2, 1.2, 12), (0, 0, 7.4), "wood", 4, skip="b")
    m.box((3.4, 0.8, 0.8), (0, 0, 11.6), "woodD", 4)
    m.box((2.6, 2.6, 0.5), (0, 0, 13.6), "woodD", 3)
    m.box((1.8, 1.8, 2.2), (0, 0, 14.9), "bulb", 2)
    for dx in (-0.95, 0.95):
        for dy in (-0.95, 0.95):
            m.box((0.35, 0.35, 2.3), (dx, dy, 14.95), "dark", 2)
    m.box((3.0, 3.0, 0.6), (0, 0, 16.3), "woodD", 3)
    m.box((1.6, 1.6, 0.7), (0, 0, 16.9), "wood", 2)
    for dx, c in ((-1.45, "red"), (1.45, "yellow")):
        m.box((0.15, 1.1, 2.4), (dx, 0, 10.0), c, 2)


def bench(m):
    """Faces +Y."""
    for x in (-3, 3):
        m.box((0.9, 2.2, 1.6), (x, 0, 0.8), "stoneB", 2, skip="b")
        m.box((0.7, 0.6, 2.6), (x, -1.2, 2.6), "woodD", 4)
    for y in (-0.55, 0.55):
        m.box((8, 1.0, 0.5), (0, y, 1.85), "woodL", 4)
    for z in (2.9, 3.8):
        m.box((8, 0.5, 0.7), (0, -1.2, z), "wood", 4)


def barrels(m):
    barrel(m, (-1.4, 0, 0), 1.6, 3.6)
    barrel(m, (1.9, 0.6, 0), 1.3, 3.0, "woodL")
    barrel(m, (0.6, -2.4, 0), 1.1, 2.4, "woodD")
    for n, (x, y) in enumerate(((1.6, 0.4), (2.2, 0.9), (1.9, 0.2))):
        m.box((0.8, 0.8, 0.8), (x, y, 3.2), ("gemA", "gemB", "gemA")[n], 1, spin(20 * n, 30, 40 * n))


def crates(m):
    crate(m, (-1.6, 0, 0), 3.2, "woodL", 8)
    crate(m, (1.9, -0.4, 0), 2.6, "wood", -12)
    crate(m, (-1.2, 0.2, 3.2), 2.2, "wood", 30)
    for n, (x, y) in enumerate(((1.3, -0.8), (2.4, -0.2), (1.9, 0.3))):
        m.box((0.9, 0.9, 0.9), (x, y, 3.0), ("bone", "met", "bone")[n], 1, spin(20 * n, 30, 40 * n))
    m.beam((0.6, 1.9, 0.2), (3.4, 1.2, 2.6), 0.4, "woodL")


def signpost(m):
    """Blank arrow boards."""
    m.box((2.4, 2.4, 0.8), (0, 0, 0.4), "stone", 2.4, skip="b")
    m.box((0.9, 0.9, 9), (0, 0, 4.5), "woodD", 4, skip="b")
    for z, rz, mat, d in ((8.2, 6, "woodL", 1), (6.5, 168, "wood", 1), (4.8, -24, "woodL", 1)):
        rot = turn(rz)
        m.box((4.6, 0.5, 1.4), rot @ V((2.2, 0, 0)) + V((0, 0, z)), mat, 2, rot)
        m.box((1.0, 0.5, 1.0), rot @ V((4.5, 0, 0)) + V((0, 0, z)), mat, 2, rot @ Matrix.Rotation(math.radians(45), 3, "Y"))
    m.box((1.4, 1.4, 1.2), (0, 0, 9.6), "bone", 2)
    for x in (-0.35, 0.35):
        m.box((0.3, 0.1, 0.35), (x, 0.72, 9.7), "dark", 1)


def chunk(m, seed, radius):
    """A small piece of meteor in its own little pile of earth."""
    r = rnd_for(f"chunk{seed}")
    v = Vox(seed)
    rock_ball(v, (0, 0, radius * 0.6), (radius, radius * 0.95, radius * 0.9), [((radius * 0.7, radius * 0.6, radius), radius * 0.36)], "amber", seed, rough=0.16)
    emit(v, m, 1.1, (0, 0, 0.55), tile=2.2, floor=0, vary=0.3)
    foot = radius * 1.1 + 0.7
    for n in range(8):
        a = TAU * n / 8 + r.uniform(-0.2, 0.2)
        s = r.uniform(0.6, 1.4)
        m.box((s, s, s), (math.cos(a) * foot, math.sin(a) * foot, s * 0.28), "edge" if n % 3 else "rockB", 2, spin(r.uniform(-20, 20), 0, r.uniform(0, 90)))
    crystals(m, (-radius * 0.9, radius * 0.4, 0), r, 3, radius * 0.75)


def fossil_slab(m, v, w, h):
    """Flat fossil for a cliff face: front +Y, origin at the middle of its back."""
    w, h = w * 0.9, h * 0.9
    m.box((w * 1.5, 0.8, h * 2.1), (0, 0.4, 0), "stoneB", 4, skip="k")
    m.box((w * 2.1, 0.78, h * 1.5), (0, 0.39, 0), "stoneB", 4, skip="k")
    for x, z in ((-1, 1), (1.06, -0.9), (-1.02, -0.8), (0.9, 1.04)):
        m.box((2.2, 1.0, 1.8), (x * w * 0.82, 0.5, z * h * 0.84), "stone", 2, skip="k")
    emit(v, m, 0.9, (0, 0.85, 0), tile=1.8, vary=0.12, skip=((0, -1, 0),))


def fossil_skull(m):
    v = Vox(1)
    for i, k0, k1 in ((-7, 0, 2), (-6, -1, 3), (-5, -1, 4), (-4, -1, 5), (-3, -1, 5), (-2, -1, 5), (-1, -1, 4), (0, -1, 4), (1, -1, 3), (2, -1, 2), (3, -1, 2), (4, -1, 2), (5, -1, 1), (6, -1, 1), (7, 0, 0)):
        for k in range(k0, k1 + 1):
            v.cells[i, 1, k] = "bone"
    for i, k in ((-3, 2), (-2, 2), (-3, 3), (-2, 3), (-6, 1), (5, 0)):
        v.cells[i, 1, k] = "dark"
    for i in range(-3, 7):
        v.cells[i, 1, -2] = "bone" if i % 2 == 0 else "dark"
        v.cells[i, 1, -4] = "boneD"
        if i % 2:
            v.cells[i, 1, -3] = "bone"
    v.box((-6, 1, -4), (-4, 1, -2), "boneD")
    fossil_slab(m, v, 9, 6)


def fossil_ammonite(m):
    v = Vox(2)
    for i in range(-6, 7):
        for k in range(-6, 7):
            d = math.hypot(i, k)
            if d <= 6.2:
                band = (d - math.atan2(k, i) / TAU * 2.6) % 2.6
                v.cells[i, 1, k] = ("bone" if d > 1.5 else "gemB") if band >= 0.9 else "edge"
    fossil_slab(m, v, 8, 8)


def fossil_ribs(m):
    v = Vox(3)
    for i in range(-9, 10):
        v.cells[i, 1, 3] = "bone" if i % 3 else "boneD"
    for x in (-6, -3, 0, 3, 6):
        for dx, k in ((0, 2), (0, 1), (0, 0), (-1, -1), (-1, -2), (-2, -3)):
            if abs(x) == 6 and k < -1:
                continue
            v.cells[x + dx, 1, k] = "bone"
        v.cells[x, 1, 4] = "boneD"
    v.box((9, 1, 2), (10, 1, 4), "bone")
    v.cells[10, 1, 3] = "dark"
    fossil_slab(m, v, 12, 6)


def pond(m):
    r = rnd_for("pond")
    v = Vox(1)
    for i in range(-6, 7):
        for j in range(-5, 6):
            d = math.hypot(i / 5.0, j / 3.8) + wobble((i, j, 0), 0.45) * 0.22
            if d <= 1:
                v.cells[i, j, 0] = "water" if d < 0.8 else "stone" if (i + j) % 2 else "stoneB"
    for (i, j, k), mat in v.cells.items():
        h = 0.45 if mat == "water" else 0.9
        x, y = i * 1.4, j * 1.4
        side = [f for f, (dx, dy) in zip("rlfk", ((1, 0), (-1, 0), (0, 1), (0, -1))) if (i + dx, j + dy, 0) not in v.cells or (mat != "water" and v.cells[i + dx, j + dy, 0] == "water")]
        m.box((1.4, 1.4, h), (x, y, h / 2), mat, 1.4 if mat != "water" else 2.8, skip="b" + "".join(f for f in "rlfk" if f not in side), shade=None if mat != "water" else 1)
    for x, y in ((-2.6, 1.4), (2.2, -1.2), (3.2, 1.0)):
        m.box((1.5, 1.5, 0.2), (x, y, 0.55), "leafA", 1.5, turn(x * 30), skip="b")
    flower(m, (-2.6, 1.4, 0.3), "pink", 0.4)
    for x, y in ((-6.6, -2.4), (6.2, 3.0), (5.6, 3.6), (-6.0, -3.2)):
        h = r.uniform(2.0, 3.4)
        m.box((0.3, 0.3, h), (x, y, h / 2), "drip", 2, skip="b")
        m.box((0.55, 0.55, 1.0), (x, y, h + 0.4), "woodD", 1)


def dig_site(m):
    """Roped-off dig with a half uncovered skeleton."""
    r = rnd_for("dig")
    for i in range(-4, 4):
        for j in range(-3, 3):
            m.box((3, 3, 0.3), (i * 3 + 1.5, j * 3 + 1.5, 0.16), ("dirtA", "dirtB")[(i + j) % 2], 3, skip="b")
    v = Vox(2)  # skeleton lying in the pit
    for i in range(-9, 9):
        v.cells[i, 0, 0] = "bone"
    for x in (-5, -3, -1, 1, 3):
        for y in range(1, 5 - (x in (-5, 3))):
            for s in (-1, 1):
                v.cells[x + (y > 2), s * y, 0] = "bone" if y < 3 else "boneD"
    v.box((9, -2, 0), (12, 2, 1), "bone")
    v.box((13, -1, 0), (14, 1, 0), "bone")
    v.cells[10, -1, 1] = v.cells[10, 1, 1] = "dark"
    for i, j in ((-10, 1), (-11, 2), (-12, 2), (-13, 3)):
        v.cells[i, j, 0] = "boneD"
    emit(v, m, 0.72, (-0.6, 0, 0.66), floor=0, vary=0.1)
    posts = [(-13, -10), (0, -10), (13, -10), (13, 0), (13, 10), (0, 10), (-13, 10), (-13, 0)]
    for x, y in posts:
        m.box((0.8, 0.8, 2.4), (x, y, 1.2), "woodD", 3, skip="b")
        m.box((1.1, 1.1, 0.5), (x, y, 2.6), "bone", 1.1)
    for n, (a, b) in enumerate(zip(posts, posts[1:] + posts[:1])):
        if n != 0:  # open on one side so the dig can be walked into
            rope(m, (*a, 2.2), (*b, 2.2), 0.5, "rope", 0.3, 4)
    for x, y, s in ((-10.6, -8, 2.0), (-8.8, -8.6, 1.3), (10.8, 8.2, 2.2), (9.0, 8.8, 1.4), (-10.8, 8.0, 1.6)):
        m.box((s, s, s * 0.8), (x, y, s * 0.4), "dirtB" if s < 1.5 else "stone", 2, turn(x * 13), skip="b")
    crate(m, (9.6, -7.4, 0), 2.6, "woodL", 14)
    shovel(m, (-9.6, 5.0, 0.2), (-11.4, 4.2, 5.2))
    pickaxe(m, (8.0, 6.0, 0.4), (10.6, 6.4, 3.8))
    barrel(m, (11, -4.4, 0), 1.2, 2.6)
    m.box((1.0, 2.6, 0.5), (5.8, -7.4, 0.55), "yellow", 2, turn(30))
    m.box((1.1, 1.0, 0.7), (6.5, -8.4, 0.65), "hay", 1, turn(30))


# ------------------------------------------------------------------ build and place
def build(g):
    """Exports every model and fills the Hub area. Returns (field, signs)."""
    a = g.area("Hub")
    field = paths()
    specs = cliff_specs()

    def make(name, fn, *args, **info):
        full = "Hub_" + name
        m = Mesh(g.kit, full)
        fn(m, *args)
        g.export(full, m, **info)
        return full

    def put(name, pos=(0, 0, 0), rot=0.0, scale=1.0):
        a.place("Hub_" + name, pos, rot, scale)

    def block(origin, rot, centre, size):
        """Solid given in a placed model's own space."""
        p = V((*origin, 0)) + turn(rot) @ V(centre)
        a.solid(p, size, rot)

    make("Ground", floor_mesh, field)
    put("Ground")
    for name, spec in specs.items():
        make(name, cliff_mesh, spec, {8, 9} if name.startswith("Hill") else None)  # hills carry a waterfall
        put(name)
    for s in (-1, 1):
        a.solid((s * 140, -124, 22), (24, 248, 44))
        a.solid((s * 94, -10, 22), (68, 20, 44))
        a.solid((s * 92, -232, 16), (72, 32, 32))
    a.solid((0, -260, 22), (304, 24, 44))

    # centrepiece
    make("ImpactSite", impact_site)
    make("GiantDino", giant_dino, 17.7)
    put("ImpactSite", (*HEART, 0))
    put("GiantDino", (*HEART, 0))
    for rz in (0, 45, 90, 135):
        a.solid((*HEART, 9), (35.2, 14.4, 18), rz)

    make("Gate", gate_mesh)
    put("Gate", (*GATE, 0))
    for s in (-1, 1):
        a.solid((s * 31.5, GATE[1], 16), (9, 9, 32))

    signs = [{"name": "Gate_Hub", "pos": [0, GATE[1] - 0.72, 23], "rot": 180, "size": [21.6, 5.2]},
             {"name": "Gate_Lane", "pos": [0, GATE[1] + 0.72, 23], "rot": 0, "size": [21.6, 5.2]}]

    fns = {"Tools": stall_tools, "Trails": stall_trails, "Mounts": stall_mounts, "Traps": stall_traps}
    for label, _, (x, y), rot in STALLS:
        make("Stall" + label, fns[label])
        put("Stall" + label, (x, y, 0), rot)
        block((x, y), rot, (0, -0.1, 4), (14.6, 9.8, 8))
        left, right = {"Tools": ((-9.5, 1.2, 4), (10.2, 1.4, 3)), "Trails": ((-10.4, 2.4, 4), (10.2, 1.6, 4)),
                       "Mounts": ((-10, 1.2, 3), (12.2, 2.0, 3)), "Traps": ((-10.3, -0.8, 2.5), (10.8, 2.2, 1))}[label]
        block((x, y), rot, left, (4.4, 6.5 if label == "Traps" else 4.4, left[2] * 2))
        block((x, y), rot, right, (4.4, 4.4, right[2] * 2))
        p = V((x, y, 0)) + turn(rot) @ V((0, 4.92, 13.8))
        signs.append({"name": "Stall_" + label, "pos": [round(c, 3) for c in p], "rot": rot, "size": [10, 2.8]})

    for label, (x, y), rot in FRAMES:
        make("Frame" + label, {"Index": frame_index, "Rebirth": frame_rebirth}[label])
        put("Frame" + label, (x, y, 0), rot)
        for s in (-1, 1):
            block((x, y), rot, (s * 6.2, -5, 8), (4.2, 4.2, 16))
        block((x, y), rot, (0, -5.7, 8), (8.4, 1.6, 16))
        p = V((x, y, 0)) + turn(rot) @ V((0, -2.62, 17.0))
        signs.append({"name": "Frame_" + label, "pos": [round(c, 3) for c in p], "rot": rot, "size": [9, 2.2]})
        p = V((x, y, 0)) + turn(rot) @ V((0, 4, 0.7))
        a.extra.setdefault("pads", []).append({"name": label, "pos": [round(c, 3) for c in p], "rot": rot, "size": [9, 9]})
    a.extra["signs"] = signs

    # ---- trees
    behind = ((0, -1, 0),)  # A and B only stand on cliffs, turned to the hub, so their backs are never seen
    make("TreeA", tree_mesh, 34, 13.5, 2, 3.2, ("leafA", "leafB", "leafC"), behind)
    make("TreeB", tree_mesh, 29, 11.5, 3, 3.1, ("leafA", "leafB", "leafC"), behind)
    make("TreeC", tree_mesh, 25, 10.5, 4, 3.0)
    tops = [(-137, -48, "A"), (-138, -124, "B"), (-136, -204, "A"),
            (137, -70, "B"), (138, -150, "A"), (136, -222, "B"),
            (-92, -256, "B"), (-32, -255, "A"), (36, -257, "B"), (98, -255, "A"),
            (-110, -10, "C"), (-75, -7, "C"), (78, -7, "C"), (111, -10, "C")]
    for n, (x, y, k) in enumerate(tops):
        z = min(cliff_height(specs, x + dx, y + dy) for dx in (-2, 2) for dy in (-2, 2)) or cliff_height(specs, x, y)
        # +Y of the model looks into the hub
        rot = (n % 3 - 1) * 14 + (-90 if x < -128 else 90 if x > 128 else 0 if y < -248 else 180)
        put("Tree" + k, (x, y, z - 0.3), rot, 0.9 + (n % 4) * 0.08)
    put("TreeB", (0, -171, 0), 210, 0.6)  # the only tree on the floor: others would hide the base signs
    a.solid((0, -171, 6), (3.6, 3.6, 12))

    # ---- lamps and bunting
    make("Lamp", lamp)
    lamps = [(-18.5, -69), (18.5, -69), (-47, -62), (46, -58.5), (-44, -90), (44, -90), (-19, -119), (19, -119), (-15, -171), (15, -171)]
    for x, y in lamps:
        put("Lamp", (x, y, 0))
        a.solid((x, y, 8), (1.8, 1.8, 16))

    def strings(m):
        top = 16.6
        # no strings across the middle of the hub sides: their flags would cover the middle bases' signs
        for (p, q) in (((-47, -62), (-18.5, -69)), ((46, -58.5), (18.5, -69)), ((-47, -62), (-44, -90)), ((46, -58.5), (44, -90)),
                       ((-19, -119), (-15, -171)), ((19, -119), (15, -171)), ((-15, -171), (15, -171))):
            d = math.hypot(q[0] - p[0], q[1] - p[1])
            bunting(m, (*p, top), (*q, top), 2.2 + d * 0.03, FLAGS, size=1.7, segs=max(5, int(d / 4.6)))
        for s in (-1, 1):  # from the front lamps up to the gate posts
            bunting(m, (s * 18.5, -69, top), (s * 29, -27, 26), 5, FLAGS, size=1.7, segs=9)

    make("Bunting", strings)
    put("Bunting")

    # ---- furniture
    make("Bench", bench)
    make("Barrels", barrels)
    make("Crates", crates)
    make("Signpost", signpost)
    for x, y, rot in ((-23, -84, -90), (23, -108, 90), (-6.5, -123, 0)):
        put("Bench", (x, y, 0), rot)
        block((x, y), rot, (0, -0.2, 2), (8, 2.6, 4))
    for name, size, spots in (("Barrels", (6, 6, 4), ((-51.5, -58.5, 20), (52, -114, 200), (-49, -171, 100))),
                              ("Crates", (7, 4.4, 4.5), ((52, -57.5, -20), (-51.5, -93, 80), (49.5, -171, 190), (-34, -8, 10)))):
        for x, y, rot in spots:
            put(name, (x, y, 0), rot)
            a.solid((x, y, size[2] / 2), size, rot)
    for x, y, rot in ((-25, -31, 20), (-44, -143, 140), (25, -31, 160)):
        put("Signpost", (x, y, 0), rot)
        a.solid((x, y, 5), (1.4, 1.4, 10))

    # ---- ponds, dig site, meteor pieces, fossils
    make("Pond", pond)
    for x, y, rot, s in ((-50, -148.5, 10, 0.65), (92, -205, 0, 1.6), (-92, -205, 180, 1.6)):
        put("Pond", (x, y, 0), rot, s)
    make("DigSite", dig_site)
    put("DigSite", (0, -153, 0), 0, 0.82)

    make("ChunkA", chunk, 3, 2.1)
    make("ChunkB", chunk, 8, 1.6)
    chunks = [("A", -13, -68, 20, 0.95), ("B", 13, -72, 190, 1.0), ("A", 14, -122, 130, 0.9), ("B", -25, -108, 300, 1.1),
              ("A", -52, -27, 0, 1.15), ("B", 56, -23, 90, 1.2), ("A", 50, -36, 240, 0.9), ("B", 44, -143, 40, 1.1)]
    for k, x, y, rot, s in chunks:
        put("Chunk" + k, (x, y, 0), rot, s)
        if k == "A":
            a.solid((x, y, 2 * s), (4.4 * s, 4.4 * s, 4 * s), rot)

    make("FossilSkull", fossil_skull)
    make("FossilAmmonite", fossil_ammonite)
    make("FossilRibs", fossil_ribs)
    for x, y, z, rot, kind in ((-128, -76, 10, -90, "Ammonite"), (-128, -150, 11, -90, "Skull"),
                               (128, -74, 10, 90, "Ribs"), (128, -146, 10, 90, "Ammonite"),
                               (2, -248, 10, 0, "Ribs"), (-84, -20, 8, 180, "Skull"), (86, -20, 8, 180, "Ammonite")):
        put("Fossil" + kind, (x, y, z), rot, 1.15)

    # ---- bushes, flowers, tufts: fill whatever grass is left
    make("BushA", bush, 1, 2.3, ("pink", "white", "pink", "white", "pink"))
    make("BushB", bush, 2, 1.7, ("yellow", "orange", "yellow"))
    make("FlowersA", flowers, "fa", ("pink", "white", "purple"))
    make("FlowersB", flowers, "fb", ("yellow", "red", "orange", "white"))
    make("Tufts", tufts, "tufts")

    low_spots = [(-51, -114), (51, -94)]  # beside the middle bases' arches: bushes only, a tree hides the sign
    for n, (x, y) in enumerate(low_spots):
        put(("BushA", "BushB")[n], (x, y, 0), 90 * n + 30, 1.25)

    taken = [(x, y, 2.0) for x, y in lamps] + [(x, y, 3.0) for x, y in low_spots]
    taken += [(HEART[0], HEART[1], 19.5), (SPAWN[0], SPAWN[1], 12.0), (0, -153, 12.5), (-10, -153, 8), (10, -153, 8)]
    taken += [(x, y, 9.5) for _, _, (x, y), _ in STALLS] + [(x, y + s * 9, 3.5) for _, _, (x, y), _ in STALLS for s in (-1, 1)]
    taken += [(x, y - 1, 10) for _, (x, y), _ in FRAMES] + [(s * 31.5, -24, 6) for s in (-1, 1)]
    for p in a.places:
        kind = p["asset"][4:]
        r = {"Bench": 4, "Barrels": 4, "Crates": 4, "Signpost": 2.5, "Pond": 8, "ChunkA": 4, "ChunkB": 3, "TreeA": 3, "TreeB": 3, "TreeC": 3}.get(kind)
        if r and p["pos"][2] < 1:
            taken.append((p["pos"][0], p["pos"][1], r * p["scale"] if kind == "Pond" else r))
    cut = holes()

    def free(x, y, r):
        if not (-55.5 + r * 0.5 < x < 55.5 - r * 0.5 and -247 < y < -2):
            return False
        if any(a0 - 1 < x < b0 + 1 and c0 - 1 < y < d0 + 1 for a0, b0, c0, d0 in cut):
            return False
        if field(x, y) < r * 0.55 + 1.6:
            return False
        return all(math.hypot(x - px, y - py) > r * 0.7 + pr for px, py, pr in taken)

    r = rnd_for("fill")
    for kinds, radius, want in ((("BushA", "BushB"), 2.6, 22), (("FlowersA", "FlowersB"), 3.6, 30), (("Tufts",), 2.6, 26)):
        made = 0
        for _ in range(20000):
            x, y = r.uniform(-55, 55), r.uniform(-178, -2)
            if not free(x, y, radius):
                continue
            put(kinds[made % len(kinds)], (x, y, 0), r.randrange(0, 360), r.uniform(0.85, 1.15))
            taken.append((x, y, radius * 0.8))
            made += 1
            if made == want:
                break
        print(kinds, made)
    # a few in the strips beside the frames and along the gate walls
    for x, y in ((-57.5, -6), (57.5, -6), (-57.5, -16), (57.5, -16), (-38, -4), (38, -4)):
        put("BushB" if y < -5 else "BushA", (x, y, 0), int(x * 7) % 360, 0.9)
    return field, signs


# ------------------------------------------------------------------ check
def blocked(solids, width=10.0):
    """Solids that come closer than half of width to the middle of a path."""
    found = {}
    for pts, _ in path_lines():
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            n = max(1, int(math.hypot(bx - ax, by - ay) / 1.0))
            for t in range(n + 1):
                x, y = ax + (bx - ax) * t / n, ay + (by - ay) * t / n
                if abs(x) > 55 or y > 0 or y < -176:
                    continue
                for s in solids:
                    p = turn(-s["rot"]) @ V((x - s["pos"][0], y - s["pos"][1], 0))
                    d = math.hypot(max(abs(p.x) - s["size"][0] / 2, 0), max(abs(p.y) - s["size"][1] / 2, 0))
                    if d < width / 2:
                        key = (tuple(s["pos"]), tuple(s["size"]), s["rot"])
                        if d < found.get(key, (99,))[0]:
                            found[key] = (round(d, 2), round(x, 1), round(y, 1))
    return found


# ------------------------------------------------------------------ previews (never exported)
def fence(m, a, b, h=3.6, gap=6.0):
    a, b = V((*a, 0)), V((*b, 0))
    n = max(1, round((b - a).length / gap))
    rot = Matrix.Rotation(math.atan2((b - a).y, (b - a).x), 3, "Z")
    for i in range(n + 1):
        p = a.lerp(b, i / n)
        m.box((1.2, 1.2, h + 0.6), p + V((0, 0, h / 2 + 0.3)), "wood", 4, rot)
    for z in (h * 0.42, h * 0.84):
        m.box(((b - a).length, 0.5, 0.8), (a + b) / 2 + V((0, 0, z)), "woodL", 4, rot)


def stand_ins(g, signs):
    kit = g.kit
    m = Mesh(kit, "PreviewBase")
    ground(m, -27, 27, -36, 36, path_field([([(0, 40), (0, 4)], 8)]))
    e = 26.6
    for p, q in (((-e, 35), (-8, 35)), ((8, 35), (e, 35)), ((-e, 35), (-e, -35)), ((e, 35), (e, -35)), ((-e, -35), (e, -35)), ((-e, 9), (-6, 9)), ((6, 9), (e, 9))):
        fence(m, p, q)
    for s in (-1, 1):
        m.box((3.4, 3.4, 13), (s * 9, 35, 6.5), "stoneA", 3.4)
        m.box((10, 9, 1), (s * 16, 22, 0.5), "stoneB", 3)
    m.box((24, 4, 3), (0, 35, 14.5), "stoneB", 3)
    home = m.build()
    # ground() snaps to 4-stud squares, so a preview floor can overshoot the hub floor by a little: sink it slightly
    for n, (x, y, rot) in enumerate(BASES):
        copy(home, (x, y, -0.03), math.radians(rot))
    home.location = (0, 0, -900)
    lane = Mesh(kit, "PreviewLane")
    ground(lane, -60, 60, 0, 128, path_field([(curve([(0, -2), (10, 18), (-8, 40), (-20, 62), (4, 84), (16, 104), (0, 130)]), 12)]),
           ("goldTop", "goldA"), ("pathA", "pathB"), "goldB")
    lane.build()
    for s in (-1, 1):
        w = Mesh(kit, f"PreviewWall{s}")
        out = lambda i, s=s: i if s > 0 else 5 - i
        cliff(w, 6, 32, lambda i, j: 4 + out(i) // 2 * 2 + (out(i) > 0) + round(wobble((out(i) // 2, j // 3, 11 + s), 0.9) * 3.2),
              ("goldA", "goldB"), "goldTop", "goldDrip", pos=(60 if s > 0 else -84, 0, 0))
        w.build()
    words = {"Gate_Hub": "METEOR FIELDS", "Gate_Lane": "WELCOME BACK"}
    for s in signs:
        kind, label = s["name"].split("_")
        body = words.get(s["name"], label.upper())
        colour = "8CFF9E" if kind == "Frame" else "FFF3D0"
        n = turn(s["rot"]) @ V((0, 0.15, 0))
        text(body, s["size"][1] * 0.72, V(s["pos"]) + n, colour, back=True, width=s["size"][0] * 0.82, rot=math.radians(s["rot"]))
    for x, y, rz in ((4, -52, 3.0), (-13, -60, 2.4), (-40, -78, 1.6), (30, -30, 0.4), (41, -131, -1.6), (-8, -144, 0.2), (-44, -20, 3.4)):
        dummy(kit, (x, y, 0), rz)


VIEWS = {  # name: (camera, target, field of view)
    "spawn": ((1.5, -41, 6.5), (0, -96, 21), 86),
    "gate": ((-5, -64, 8), (1, -10, 16), 78),
    "shops_west": ((-14, -104, 26), (-52, -104, 3), 100),
    "shops_east": ((14, -104, 26), (52, -104, 3), 100),
    "tools": ((-29, -68, 9), (-49, -77, 5.5), 68),
    "trails": ((-29, -124, 9), (-49, -133, 5.5), 68),
    "mounts": ((29, -84, 9), (49, -75, 5.5), 68),
    "traps": ((29, -140, 9), (49, -131, 5.5), 68),
    "index": ((-35, -36, 9), (-46.5, -12, 10), 66),
    "rebirth": ((35, -36, 9), (46.5, -12, 10), 66),
    "high": ((-66, 22, 104), (6, -116, 0), 68),
    "top": ((0, -122, 300), (0, -121.9, 0), 56),
    "behind": ((17, -176, 24), (-2, -100, 16), 82),
    "face": ((4, -62, 24), (0, -92, 36), 50),
    "side": ((-50, -80, 22), (0, -96, 20), 64),
    "seam": ((24, -40, 24), (78, -4, 6), 76),
    "dig": ((-22, -132, 20), (4, -160, 0), 76),
    "corner": ((34, -150, 34), (90, -226, 8), 70),
    "from_stage": ((0, 52, 16), (0, -60, 14), 80),
    "west_up": ((-20, -70, 9), (-120, -130, 16), 84),
}


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    reset()
    light_scene()
    g = Group("Hub", EXTRA)
    field, signs = build(g)
    g.save()

    area = g.areas["Hub"]
    total, count = 0, {}
    for p in area.places:
        count[p["asset"]] = count.get(p["asset"], 0) + 1
        total += g.assets[p["asset"]]["tris"]
    for name, info in g.assets.items():
        print(f"  {name:22s} {info['tris']:6d} tris x {count.get(name, 0):3d} = {info['tris'] * count.get(name, 0):6d}")
    print(f"MODELS {len(g.assets)}  PLACED TRIANGLES {total}  SOLIDS {len(area.solids)}")
    for s in signs:
        print("SIGN", s)
    for key, hit in blocked(area.solids).items():
        print("NEAR PATH", key, "distance, at", hit)

    if not args:
        return
    out, only = args[0], args[1:]
    for p in area.places:
        copy(g.roots[p["asset"]], p["pos"], math.radians(p["rot"]), p["scale"])
    for root in g.roots.values():
        for ob in list(root.children):
            bpy.data.objects.remove(ob)
        bpy.data.objects.remove(root)
    stand_ins(g, signs)
    clouds(g.kit, [(-190, 260, 120, 2.4), (90, 360, 160, 3), (230, 80, 130, 2.2), (-260, -140, 120, 2.4), (-80, -440, 150, 3), (140, -420, 130, 2.4), (270, -200, 140, 2.2)])
    for name, (pos, target, fov) in VIEWS.items():
        if not only or name in only:
            shot(os.path.join(out, name + ".png"), pos, target, fov)
            print("rendered", name)


main()
