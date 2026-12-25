"""Builds a themed dig node and loot model for every mutation of fossils and amber.

Run:  blender --background --factory-startup --python tools/blender/mutations.py

1 unit = 1 stud, Z up, front = +Y, origin at ground centre. One palette texture, one material per file.
Outputs assets/models/{Node,Loot}_{Fossil,Amber}_<Mutation>.glb + .fbx and assets/models/preview_mutations.png
Set MUTATIONS_PREVIEW to a .png path to render only the sheet, without exporting.
"""
import math
import os
import random
import types

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))


def load_tools():
    """tools_nodes.py exports everything when imported, so load it without its final main() call."""
    path = os.path.join(HERE, "tools_nodes.py")
    with open(path, encoding="utf-8") as f:
        src = f.read().rstrip()
    assert src.endswith("\nmain()"), "tools_nodes.py no longer ends with main()"
    mod = types.ModuleType("tools_nodes")
    mod.__file__ = path
    exec(compile(src[:-len("main()")], path, "exec"), mod.__dict__)
    return mod


T = load_tools()
T.PALETTE.update({
    "gold_l": "FFE873", "gold": "FFC21F", "gold_d": "DB8A0C", "gold_dd": "8E5210",
    "ore": "6E4630", "ore_l": "93623F", "ore_d": "4A2D22",
    "dia": "86E6FF", "dia_l": "E6FCFF", "dia_d": "3DB4F2", "dia_dd": "2470C8",
    "coal": "3B2B36", "coal_l": "5B4653", "coal_d": "211720", "lava_y": "FFE45A",
    "ice": "A5DBFF", "ice_l": "E0F5FF", "ice_d": "68B0F2", "ice_dd": "3B7BD0",
    "snow": "FFFFFF", "snow_l": "FFFFFF", "snow_d": "CFE2F7",
    "void": "3A1A68", "void_l": "6C38B8", "void_d": "1A0A34",
    "lilac": "B78EF2", "lilac_l": "E6D6FF", "lilac_d": "7440C4",
    "rift": "F23CFF", "rift_l": "FFD0FF", "rift_d": "8E1CE0",
    "ast": "5566F5", "ast_l": "9FB0FF", "ast_d": "2D35A6", "ast_dd": "171B5C",
    "moon": "FFEFB5", "moon_l": "FFFCE6", "moon_d": "E9C774", "star": "FFE560",
    "div": "FFF5DE", "div_l": "FFFFFF", "div_d": "EBD5A6",
    "gal": "B93CFF", "gal_l": "FF8DF2", "gal_d": "5520B0", "gal_dd": "21104C", "gal_p": "FF5FC4",
})
T.NAMES[:] = list(T.PALETTE)
T.GRID = math.ceil(math.sqrt(len(T.NAMES)))
V, Build, place, pebbles, AMB = T.V, T.Build, T.place, T.pebbles, T.AMB
SIDES = (-1, 1)
TAU = 2 * math.pi
LAVA = [("lava", "lava_d", "lava_y"), ("lava_l", "lava", "lava_y"), ("amber", "lava", "lava_l")]
DIA = [("dia", "dia_l", "dia_l"), ("dia_d", "dia", "dia_l"), ("dia", "dia_d", "dia_l")]
ICE = [("ice", "ice_l", "snow"), ("ice_d", "ice", "ice_l"), ("ice", "ice_d", "snow")]
VOID = [("void", "void_d", "rift"), ("void_l", "void", "rift_l"), ("void_d", "void", "rift_d")]
AST = [("ast", "ast_l", "moon"), ("ast_d", "ast", "ast_l"), ("ast_l", "ast", "moon_l")]
GAL = [("gal", "gal_l", "cyan"), ("gal_d", "gal", "gal_l"), ("blue", "cyan", "cyan_l")]


# ---------------------------------------------------------------- motifs
def within(b, M, fn, *a, **k):
    keep = b.M
    b.M = keep @ M
    fn(b, *a, **k)
    b.M = keep


def skull(b, M, light, mid, dark, socket="black", **k):
    """The shared dino skull in theme colours."""
    start = len(b.c)
    T.skull(b, M, **k)
    swap = {"bone_l": light, "bone": mid, "bone_d": dark, "bone_dd": dark, "socket": socket}
    b.c[start:] = [swap.get(c, c) for c in b.c[start:]]


def ammonite(b, light, dark, back, turns=1.9, N=26):
    """Spiral shell in the XZ plane facing +Y, radius about 1."""
    pts, rad = [], []
    for i in range(N + 1):
        t = i / N
        g = t * TAU * turns + .6
        r = .08 + .7 * t ** 1.15
        pts.append((r * math.cos(g), .12 * (1 - t), r * math.sin(g)))
        rad.append((.06 + .2 * t, .1 + .22 * t))
    b.sweep(pts, rad, [light, dark], 6, up=(0, 1, 0))
    b.rod((0, -.24, 0), (0, .02, 0), .84, .74, back, 10)


def bone(b, p0, p1, r, light, mid):
    b.bone(p0, p1, r, mid, tip=light, sub=1)


def bug(b, y, s=1.0):
    """Trapped insect on a front face at depth y."""
    b.ball((0, y, -.22 * s), (.24 * s, .12, .38 * s), "bug", 1)
    b.ball((0, y, .22 * s), (.18 * s, .11, .2 * s), "bug_l", 1)
    for q in SIDES:
        b.box((.3 * q * s, y + .02, -.08 * s), (.22 * s, .05, .6 * s), "wing", rot=(0, 34 * -q, 0), top=(.6, 1))
        for z0, z1 in ((.2, .5), (.05, -.05), (-.1, -.6)):
            b.sweep([(.1 * q * s, y, z0 * s), (.55 * q * s, y + .05, z1 * s)], [.045 * s, .03 * s], "bug", 3)


def gem(b, c, r, cols, rot=(0, 0, 0), n=8, flat=1.0):
    """Brilliant cut: table on top, culet below. cols: (light, body, dark)"""
    keep = b.M
    b.M = keep @ place(c, rot, r)
    vs = [(0, 0, -.95 * flat)]
    for rad, z, off in ((1, -.04, 0), (1, .06, 0), (.62, .42, .5)):
        vs += [(rad * math.cos(TAU * (j + off) / n), rad * math.sin(TAU * (j + off) / n), z * flat) for j in range(n)]
    fs, cs = [], []
    L, M, D = cols
    for j in range(n):
        q = (j + 1) % n
        fs += [(0, 1 + q, 1 + j), (1 + j, 1 + q, 1 + n + q, 1 + n + j),
               (1 + n + j, 1 + n + q, 1 + 2 * n + j), (1 + n + q, 1 + 2 * n + q, 1 + 2 * n + j)]
        cs += [D if j % 2 else M, L, M if j % 2 else L, D if j % 3 == 0 else M]
    fs.append(tuple(1 + 2 * n + j for j in range(n)))
    cs.append(L)
    b.add(vs, fs, cs, True)
    b.M = keep


def coin(b, c, r, rot=(0, 0, 0), n=9, face=True):
    keep = b.M
    b.M = keep @ place(c, rot, r)
    b.rod((0, 0, -.14), (0, 0, .14), 1, 1, "gold_d" if face else "gold", n)
    if face:
        b.rod((0, 0, -.19), (0, 0, .19), .76, .76, "gold_l", n)
    b.M = keep


def coins(b, c, r, count, seed=0):
    rnd = random.Random(seed)
    for i in range(count):
        coin(b, (c[0] + rnd.uniform(-.1, .1) * r, c[1] + rnd.uniform(-.1, .1) * r, c[2] + r * (.15 + .33 * i)), r, face=i == count - 1)


def star(b, c, r, col="star", rot=(0, 0, 0), pts=5, inner=.45, thick=.3, alt=None):
    """Puffy star facing +Y."""
    keep = b.M
    b.M = keep @ place(c, rot, r)
    n = pts * 2
    vs = []
    for i in range(n):
        k = 1 if i % 2 == 0 else inner
        g = math.pi / 2 + i * TAU / n
        vs.append((k * math.cos(g), 0, k * math.sin(g)))
    vs += [(0, thick, 0), (0, -thick, 0)]
    fs, cs = [], []
    for i in range(n):
        fs += [(i, (i + 1) % n, n), ((i + 1) % n, i, n + 1)]
        cs += [alt or col if i % 2 else col] * 2
    b.add(vs, fs, cs, True)
    b.M = keep


def crescent(b, c, R, thick, rot=(0, 0, 0), N=14, cols=("moon", "moon_l"), span=250):
    """Moon in the XZ plane, belly toward -Z."""
    keep = b.M
    b.M = keep @ place(c, rot, R)
    pts, rad = [], []
    for i in range(N + 1):
        t = i / N
        g = math.radians(-90 + span * (t - .5))
        w = math.sin(math.pi * t) ** .8 if 0 < i < N else 0
        r = 1 - .34 * w
        pts.append((r * math.cos(g), 0, r * math.sin(g)))
        rad.append((.34 * w, thick * (.25 + .75 * w) if w else 0))
    b.sweep(pts, rad, list(cols), 6, up=(0, 1, 0))
    b.M = keep


def hoop(b, c, R, r, col, rot=(0, 0, 0), N=18, n=4, squash=1.0):
    """Closed ring lying flat; r may be (across, up)."""
    keep = b.M
    b.M = keep @ place(c, rot)
    rad = (r, r) if isinstance(r, (int, float)) else r
    vs = []
    for i in range(N):
        g = TAU * i / N
        for j in range(n):
            h = TAU * (j + .5) / n
            k = R + rad[0] * 1.3 * math.cos(h)
            vs.append((k * math.cos(g), k * math.sin(g) * squash, rad[1] * 1.3 * math.sin(h)))
    fs, cs = [], []
    for i in range(N):
        for j in range(n):
            i2, j2 = (i + 1) % N, (j + 1) % n
            fs.append((i * n + j, i2 * n + j, i2 * n + j2, i * n + j2))
            cs.append(col if isinstance(col, str) else col[i % len(col)])
    b.add(vs, fs, cs)
    b.M = keep


def wing(b, root, s, L, feathers=6, tips="gold_l", arm="gold"):
    """Feathered wing spreading to side s, in the XZ plane, swept slightly back."""
    root = Vector(root)
    for layer, (k, y, cols) in enumerate(((1, 0, ["div_l", "div_l", tips]), (.6, .1, ["gold_l", "div", "div"]))):
        m = feathers - 2 * layer
        for i in range(m):
            t = i / (m - 1)
            g = math.radians(68 - 98 * t)
            ln = L * k * (1 - .5 * t ** 1.3)
            d = V(s * math.cos(g), -.28, math.sin(g))
            p = root + V(s * L * .1 * (1 - t), y * L, L * .16 * (1 - t))
            w = L * .115 * (1 if layer == 0 else .8)
            col = cols if i % 2 == 0 else ["div", "div", cols[2]]
            sag = V(0, 0, -.06 * L)
            b.sweep([p, p + d * ln * .72 + sag * .2, p + d * ln + sag],
                    [(w * .5, .05 * L), (w, .04 * L), (0, 0)], col[1:], 4, up=(0, 1, 0))
    b.sweep([root + V(-s * .1 * L, .1 * L, -.12 * L), root + V(s * .14 * L, .12 * L, .2 * L), root + V(s * .3 * L, .05 * L, .52 * L)],
            [.05 * L, .085 * L, .02 * L], arm, 5)


def scroll(b, c, s, r, rot=(0, 0, 0), col="gold", thick=.08, N=9):
    """Filigree curl in the XZ plane, unrolling toward side s."""
    keep = b.M
    b.M = keep @ place(c, rot, r)
    pts = []
    for i in range(N + 1):
        t = i / N
        g = t * TAU * 1.25
        k = .15 + .85 * t
        pts.append((s * k * math.cos(g), 0, k * math.sin(g)))
    b.sweep(pts, [thick * (.8 + .5 * i / N) for i in range(N)] + [0], col, 3, up=(0, 1, 0))
    b.M = keep


def lens(b, c, w, h, thick, col, seed=0, n=14, jag=.16, rot=(0, 0, 0)):
    """Ragged glowing tear standing in the XZ plane."""
    rnd = random.Random(seed)
    keep = b.M
    b.M = keep @ place(c, rot)
    vs = []
    for i in range(n):
        g = math.pi / 2 + TAU * i / n
        k = 1 if i % (n // 2) == 0 else 1 + rnd.uniform(-jag, jag) + (jag if i % 2 else -jag) * .6
        x = math.cos(g)
        vs.append((w * k * x * (abs(x) ** .35), 0, h * math.sin(g)))
    vs += [(0, thick, 0), (0, -thick, 0)]
    fs = []
    for i in range(n):
        fs += [(i, (i + 1) % n, n), ((i + 1) % n, i, n + 1)]
    b.add(vs, fs, col, True)
    b.M = keep


def rift(b, c, w, h, rot=(0, 0, 0)):
    for k, th, col, sd in ((1, .10, "void_d", 1), (.8, .2, "rift_d", 2), (.58, .3, "rift", 3), (.3, .4, "rift_l", 4)):
        lens(b, c, w * k, h * (.35 + .65 * k), th * w, col, sd, rot=rot)


def shard(b, c, d, L, r, cols, n=5):
    d = Vector(d).normalized()
    c = Vector(c)
    b.sweep([c - d * L * .5, c + d * L * .08, c + d * L * .5], [0, r, 0], [cols[1], cols[0]], n)
    m = len(b.c)
    for j in range(0, n, 2):
        b.c[m - 1 - j] = cols[2]


def orbit(b, c, R, count, tilt, seed, fn, squash=1.0):
    """Calls fn(i, position, outward) around a tilted circle."""
    rnd = random.Random(seed)
    M = place((0, 0, 0), tilt)
    for i in range(count):
        g = TAU * (i + rnd.uniform(-.18, .18)) / count
        d = M @ V(math.cos(g), math.sin(g) * squash, 0)
        fn(i, Vector(c) + d * R * rnd.uniform(.94, 1.06), d)


def planet(b, c, r, cols, rot=(0, 0, 0), n=14):
    keep = b.M
    b.M = keep @ place(c, rot, r)
    m = len(cols)
    b.sweep([(0, 0, -math.cos(math.pi * i / m)) for i in range(m + 1)],
            [math.sin(math.pi * i / m) if 0 < i < m else 0 for i in range(m + 1)], list(cols), n)
    b.M = keep


def swirl(b, c, R, arms, cols, turn=.8, w=.3, h=.12, N=12, rot=(0, 0, 0), rise=0.0):
    """Spiral galaxy arms lying flat."""
    keep = b.M
    b.M = keep @ place(c, rot)
    for a in range(arms):
        pts, rad = [], []
        for i in range(N + 1):
            t = i / N
            g = TAU * (a / arms + turn * t)
            r = R * (.08 + .92 * t)
            pts.append((r * math.cos(g), r * math.sin(g), rise * (1 - t) ** 2))
            rad.append((w * math.sin(math.pi * min(1, .12 + t * .88)) + .01, h * (1 - .6 * t)) if i < N else 0)
        b.sweep(pts, rad, cols[a % len(cols)], 4, phase=math.pi / 4)
    b.M = keep


def cracked(b, ctr, rad, seed=1, K=14, sub=3, gap=.14, skip=None, pal="coal", core=.92, depth=.84):
    """Rock plates split apart over a molten core (same idea as the meteor boss)."""
    ctr, rad = Vector(ctr), Vector(rad)
    rnd = random.Random(seed)
    dirs, faces = T.ico(sub)
    noise = [1 + rnd.uniform(-.05, .05) for _ in dirs]
    seeds = []
    for i in range(K):
        z = 1 - 2 * (i + .5) / K
        g = i * 2.399963
        r = math.sqrt(1 - z * z)
        seeds.append(V(r * math.cos(g) + rnd.uniform(-.25, .25), r * math.sin(g) + rnd.uniform(-.25, .25), z + rnd.uniform(-.2, .2)).normalized())

    def pos(d, k):
        return ctr + V(d.x * rad.x, d.y * rad.y, d.z * rad.z) * k
    cells = {}
    for f in faces:
        c = (dirs[f[0]] + dirs[f[1]] + dirs[f[2]]).normalized()
        if pos(c, 1).z < 0 or (skip and c.dot(skip[0].normalized()) > skip[1]):
            continue
        cells.setdefault(max(range(K), key=lambda i: seeds[i].dot(c)), []).append(f)
    for _, fl in sorted(cells.items()):
        ids = sorted({i for f in fl for i in f})
        lift = 1 + rnd.uniform(-.03, .08)
        outer = {i: pos(dirs[i], noise[i] * lift) for i in ids}
        mid = sum(outer.values(), Vector()) / len(ids)
        vs, idx = [], {}
        for i in ids:
            e = mid - outer[i]
            p = outer[i] + e.normalized() * min(gap, e.length * .4) if e.length > 1e-6 else outer[i]
            q = ctr + (p - ctr) * depth
            p.z, q.z = max(p.z, 0), max(q.z, 0)
            idx[i] = len(vs)
            vs += [p, q]
        edges = {(f[a], f[(a + 1) % 3]) for f in fl for a in range(3)}
        fs, cs = [], []
        for f in fl:
            fs.append(tuple(idx[i] for i in f))
            n = T.newell([vs[idx[i]] - ctr for i in f]).normalized()
            cs.append(pal + "_l" if n.z > .6 or rnd.random() < .1 else pal + "_d" if n.z < -.1 or rnd.random() < .2 else pal)
        for a, c in sorted(edges):
            if (c, a) not in edges:
                fs.append((idx[c], idx[a], idx[a] + 1, idx[c] + 1))
                cs.append("lava_d")
        o = len(b.v)
        b.v += [b.M @ p for p in vs]
        b.f += [tuple(i + o for i in f) for f in fs]
        b.c += cs
    b.ball(ctr, tuple(rad * core), lambda n, c: "lava_y" if n.z > .7 else "lava_l" if n.z > .1 else "lava", 2, 0, 0, 0)


def drips(b, pts, r=.12, cols=("lava_l", "lava")):
    """Lava run following pts, ending in a blob."""
    pts = [Vector(p) for p in pts]
    b.sweep(pts, [r * .7] + [r] * (len(pts) - 2) + [r * 1.2], list(cols), 5)
    b.ball(pts[-1], r * 1.5, cols[0], 1)


def ice_block(b, c, size, seed=0, n=7, cols=("ice", "ice_l", "ice_d")):
    """Chunky faceted block standing on c."""
    rnd = random.Random(seed)
    x, y, z = size[0] / 2, size[1] / 2, size[2]
    rings = ((.92, 0), (1.05, .22), (1.0, .82), (.78, 1.0))
    js = [rnd.uniform(-.1, .1) for _ in range(n)]
    vs = []
    for k, h in rings:
        for j in range(n):
            g = TAU * (j + js[j]) / n + .25
            vs.append((c[0] + x * k * math.cos(g) * 1.08, c[1] + y * k * math.sin(g) * 1.08, c[2] + z * h + (rnd.uniform(-.08, .08) * z if h else 0)))
    fs, cs = [], []
    for i in range(3):
        for j in range(n):
            q = (j + 1) % n
            fs.append((i * n + j, i * n + q, (i + 1) * n + q, (i + 1) * n + j))
            cs.append(cols[1] if i == 2 else cols[(j * 2 + i) % 3])
    m = len(vs)
    vs += [(c[0], c[1], c[2] + z * 1.02), (c[0], c[1], c[2])]
    for j in range(n):
        q = (j + 1) % n
        fs += [(3 * n + j, 3 * n + q, m), (q, j, m + 1)]
        cs += ["ice_l", "ice_d"]
    b.add(vs, fs, cs, True)


def snow(b, c, r, seed=0):
    b.ball(c, r, lambda n, _: "snow" if n.z > .1 else "snow_d", 2, .08, seed)


def icicles(b, items, r=.13):
    for i, (x, y, z, ln) in enumerate(items):
        b.sweep([(x, y, z + .1), (x, y, z - ln * .3), (x, y, z - ln)], [r, r * .75, 0], ["ice_l", "ice" if i % 2 else "ice_d"], 5)


def crown(b, c, r, rot=(0, 0, 0)):
    keep = b.M
    b.M = keep @ place(c, rot, r)
    hoop(b, (0, 0, .12), 1, (.1, .16), "gold_d", N=8)
    for i in range(5):
        g = TAU * i / 5 + math.pi / 2
        x, y = math.cos(g), math.sin(g)
        b.sweep([(x, y, .15), (x * 1.18, y * 1.18, .95)], [.36, 0], "gold", 4)
        b.sweep([(x * 1.18, y * 1.18, .78), (x * 1.18, y * 1.18, .98), (x * 1.18, y * 1.18, 1.18)], [0, .19, 0], "red" if i % 2 == 0 else "cyan", 4)
    b.M = keep


def cloud(b, items):
    for i, (x, y, z, r) in enumerate(items):
        b.ball((x, y, z), (r, r * .9, r * .72), lambda n, _: "div_l" if n.z > -.1 else "div_d", 2, .03, i, 0)


def sunburst(b, c, r0, r1, count, col=("gold", "gold_l"), y=0.0, start=0, span=360):
    for i in range(count):
        g = math.radians(start + span * (i / count if span == 360 else i / (count - 1)))
        d = V(math.cos(g), 0, math.sin(g))
        ln = r1 if i % 2 == 0 else r0 + (r1 - r0) * .62
        p = Vector(c) + V(0, y, 0)
        b.sweep([p + d * r0, p + d * ln], [(.1 * r1, .05 * r1), 0], col[i % 2], 4, up=(0, 1, 0))


# ---------------------------------------------------------------- fossil nodes
def node_fossil_gold():
    b = Build()
    b.rock((0, -.95, 1.0), (2.1, 1.5, 1.45), "ore", 2, .09, 11, 0)
    for i, (x, y, z, r) in enumerate(((-1.55, -.35, 1.55, .5), (1.5, -.5, 1.6, .55), (.75, -1.1, 2.35, .45), (-.6, -1.3, 2.3, .55),
                                      (1.95, .3, .45, .6), (-1.95, .35, .4, .55), (.2, -2.3, .9, .5), (-1.5, -1.6, 1.2, .45))):
        b.rock((x, y, z), (r, r * .85, r * .8), "gold", 1, .12, 70 + i, 0)
    skull(b, place((0, .95, 1.55), (4, 0, -6), 1.0), "gold_l", "gold", "gold_d", "ore_d")
    crown(b, (-.05, .7, 2.38), .52, (-6, 0, -6))
    coins(b, (1.45, 1.5, 0), .42, 4, 1)
    coins(b, (.75, 2.1, 0), .4, 2, 2)
    coins(b, (-1.35, 1.6, 0), .42, 3, 3)
    coin(b, (-.75, 2.2, .38), .4, (62, 0, 20))
    coin(b, (2.0, 1.0, .42), .42, (70, 0, -50))
    return b


def node_fossil_diamond():
    b = Build()
    b.rock((0, -.7, .55), (2.15, 1.6, .85), "stone", 2, .1, 12, 0)
    for i, ((x, y), d, L, r) in enumerate((((0, -1.1), (.05, -.12, 1), 3.4, .62), ((-1.0, -.8), (-.4, -.1, 1), 2.8, .5), ((1.0, -.85), (.42, -.1, 1), 2.9, .5),
                                           ((-1.6, -.2), (-.8, .1, 1), 1.9, .38), ((1.65, -.2), (.85, .1, 1), 1.9, .38), ((.5, -1.7), (.3, -.6, 1), 2.0, .4), ((-.6, -1.7), (-.3, -.6, 1), 2.1, .4))):
        b.crystal((x, y, .45), d, L, r, DIA[i % 3], 6, phase=i * .4)
    skull(b, place((0, 1.0, 1.55), (4, 0, 6), 1.0), "snow", "dia_l", "dia", "dia_dd", glow="cyan")
    gem(b, (0, .75, 2.75), .55, ("dia_l", "dia", "dia_d"))
    gem(b, (1.65, 1.45, .55), .6, ("dia_l", "dia", "dia_dd"), (18, 24, 0))
    gem(b, (-1.65, 1.35, .5), .55, ("dia_l", "dia_d", "dia_dd"), (24, -22, 0))
    gem(b, (-.85, 2.15, .32), .34, ("snow", "dia", "dia_d"), (30, 0, 0))
    gem(b, (.8, 2.25, .28), .3, ("snow", "dia", "dia_d"), (-15, 20, 0))
    return b


def node_fossil_magma():
    b = Build()
    cracked(b, (0, -.7, 1.15), (2.1, 1.65, 1.75), 5, 13, 3, .15, (V(0, 1, .15), .84))
    skull(b, place((0, 1.0, 1.55), (4, 0, -6), 1.0), "coal_l", "coal", "coal_d", "lava_d", horns=True, glow="lava_y")
    b.ball((0, 1.2, .04), (2.2, 1.35, .13), lambda n, c: "lava_l" if abs(c.x) < 1.3 and c.y < 2.0 else "lava", 2, .08, 3, 0)
    for i, (x, y, r) in enumerate(((-1.95, .9, .5), (1.9, 1.05, .45), (.9, 2.25, .3), (-.8, 2.2, .34))):
        b.rock((x, y, r * .5), (r, r * .9, r * .9), "coal", 1, .15, i, 0)
    for i, (x, y, z, r) in enumerate(((-1.3, .1, 3.0, .13), (1.25, -.3, 3.15, .16), (.3, -1.0, 3.4, .12))):
        b.ball((x, y, z), r, "lava_y" if i % 2 else "lava_l", 1)
    return b


def node_fossil_frozen():
    b = Build()
    ice_block(b, (0, -.75, 0), (3.9, 2.9, 2.75), 4, 8)
    skull(b, place((0, 1.0, 1.5), (4, 0, 6), 1.0), "bone_l", "bone", "bone_d", "ice_dd", glow="cyan")
    snow(b, (0, -.65, 2.75), (1.95, 1.45, .42), 2)
    snow(b, (.7, -.8, 3.05), (.9, .8, .35), 3)
    snow(b, (0, .75, 2.42), (.8, .7, .22), 5)
    icicles(b, [(-1.75, .15, 2.6, 1.1), (-1.35, .5, 2.6, .8), (-1.0, .68, 2.55, 1.2), (1.0, .68, 2.55, 1.25), (1.35, .5, 2.6, .75), (1.78, .12, 2.6, 1.15),
                (-1.95, -.7, 2.55, .9), (1.95, -.7, 2.55, .85)], .16)
    for i, ((x, y), d, L, r) in enumerate((((-1.75, .7), (-.35, .45, 1), 1.7, .34), ((1.8, .7), (.4, .4, 1), 1.9, .36), ((-2.0, -.2), (-.6, .1, 1), 1.3, .28), ((1.3, 1.5), (.35, .6, 1), 1.0, .24), ((-1.25, 1.5), (-.3, .6, 1), 1.0, .24))):
        b.crystal((x, y, .05), d, L, r, ICE[i % 3], 6, phase=i)
    snow(b, (0, 1.4, .02), (1.9, 1.15, .2), 8)
    return b


def node_fossil_void():
    b = Build()
    for i in range(9):                                              # broken crater rim
        g = TAU * i / 9 + .3
        b.crystal((1.45 * math.cos(g), 1.4 * math.sin(g), 0), (math.cos(g) * .75, math.sin(g) * .75, 1), .95 + .3 * (i % 3), .4, VOID[i % 3], 5, phase=i)
    b.rock((0, 0, .1), (1.75, 1.7, .4), "void", 2, .1, 3, 0)
    rift(b, (0, -.75, 2.45), 1.65, 2.15)
    skull(b, place((0, .75, 1.6), (6, 0, 0), .88), "lilac_l", "lilac", "lilac_d", "void_d", horns=True, glow="rift")

    def one(i, p, d):
        shard(b, p, d * .5 + V(0, 0, 1), .95 + .3 * (i % 3), .2 + .05 * (i % 2), VOID[i % 3])
    orbit(b, (0, -.1, 2.0), 2.25, 11, (-20, 12, 0), 4, one)
    return b


def node_fossil_astral():
    b = Build()
    b.rock((0, -.1, .3), (2.0, 1.7, .62), "ast", 2, .1, 6, 0)
    b.rock((-1.35, .7, .3), (.7, .7, .55), "ast", 2, .12, 7, 0)
    crescent(b, (0, -.35, 2.15), 1.95, .3, (0, 32, 0), 18)
    within(b, place((.12, .3, 1.95), (0, 0, 0), 1.18), ammonite, "moon_l", "ast_l", "ast_d")
    hoop(b, (.12, .3, 1.95), 1.42, .035, "star", (90, 0, 0), 20)
    at = ((1.75, .1, 3.45, .5), (.75, .1, 3.95, .3), (-.25, .1, 3.6, .24), (2.15, .3, 2.3, .28))
    for i, (x, y, z, r) in enumerate(at):
        star(b, (x, y, z), r, "star", (0, 14 * i, 0), alt="moon_l")
        if i in (1, 2):
            p = at[i - 1]
            b.rod((p[0], p[1], p[2]), (x, y, z), .03, .03, "ast_l", 4)
    b.rod(at[0][:3], at[3][:3], .03, .03, "ast_l", 4)
    star(b, (-1.35, 1.2, .95), .42, "star", (-12, -14, 0), alt="moon_l")
    star(b, (1.35, 1.45, .55), .36, "ast_l", (-12, 20, 0), alt="moon_l")
    for i, ((x, y), d, L, r) in enumerate((((1.45, .5), (.5, .3, 1), 1.25, .28), ((-1.8, .1), (-.6, .1, 1), 1.3, .28), ((.9, 1.2), (.2, .6, 1), .8, .2), ((-.6, 1.4), (-.1, .7, 1), .75, .2))):
        b.crystal((x, y, .3), d, L, r, AST[i % 3], 6, phase=i)
    return b


def node_fossil_divine():
    b = Build()
    cloud(b, ((-1.5, -.1, .38, .9), (1.5, -.1, .38, .9), (-.8, 1.25, .32, .75), (.8, 1.25, .32, .75), (0, -1.15, .4, 1.0)))
    b.rod((0, 0, 0), (0, 0, .75), 1.5, 1.35, "div", 10)
    hoop(b, (0, 0, .75), 1.35, .09, "gold", N=14, n=3)
    b.rod((0, 0, .75), (0, 0, 1.15), 1.05, .95, "div_l", 10)
    hoop(b, (0, 0, 1.15), .96, .07, "gold_l", N=12, n=3)
    skull(b, place((0, .55, 1.95), (6, 0, 0), .92), "div_l", "div", "gold_l", "gold_dd", glow="star")
    for s in SIDES:
        wing(b, (.65 * s, -.35, 2.0), s, 2.15, 6)
        scroll(b, (.62 * s, 1.5, .55), s, .34, (-6, 0, -22 * s))
        b.sweep([(.42 * s, 1.35, 2.38), (.75 * s, .75, 2.75), (.62 * s, .1, 3.0), (.2 * s, -.1, 2.9)], [.03, .08, .08, .03], "gold", 4)
    gem(b, (0, .95, 2.6), .2, ("snow", "cyan", "blue"), (-60, 0, 0), 6)
    hoop(b, (0, .3, 3.55), .82, .095, ("gold_l", "star"), (-14, 0, 0), 18, 3)
    sunburst(b, (0, -.7, 2.6), .9, 1.75, 9, y=0, start=20, span=140)
    return b


def node_fossil_galaxy():
    b = Build()
    b.ball((0, 0, .12), (2.35, 2.35, .24), lambda n, _: "gal_dd", 2, .03, 2, 0)
    swirl(b, (0, 0, .3), 2.5, 3, (["gal_l", "gal_p"], ["cyan", "blue"], ["gal_l", "gal"]), .55, .3, .14, 12)
    bands = ("gal_dd", "gal_d", "gal", "gal_p", "gal_l", "gal", "blue", "cyan", "gal_d", "gal_dd")
    planet(b, (0, -.45, 2.15), 1.4, bands, (-18, 16, 0), 16)
    ring = (-18, 16, 0)
    hoop(b, (0, -.45, 2.15), 1.85, (.17, .035), ("cyan", "cyan_l"), ring, 24)
    hoop(b, (0, -.45, 2.15), 2.28, (.12, .03), ("gal_l", "pink_l"), ring, 24)
    skull(b, place((0, .85, 2.05), (8, 0, 0), .84), "pink_l", "gal_l", "gal", "gal_dd", glow="cyan_l")
    for i, (x, y, z, r) in enumerate(((1.55, .1, 3.75, .42), (-1.5, 0, 3.55, .3), (.1, .1, 3.95, .28), (-2.1, .6, 1.2, .28), (2.1, .9, 1.0, .34), (.9, 1.9, .65, .24), (-1.0, 1.9, .7, .3))):
        star(b, (x, y, z), r, ("star", "cyan_l", "pink_l")[i % 3], (0, 17 * i, 0), 4 if i % 2 else 5, .32 if i % 2 else .45, alt="snow")
    planet(b, (-2.05, -.6, 3.0), .33, ("blue", "cyan", "cyan_l", "cyan", "blue"), n=8)
    planet(b, (2.15, -.3, 2.95), .24, ("amber_d", "amber_l", "amber_y", "amber"), n=8)
    return b


# ---------------------------------------------------------------- amber nodes
def cluster(b, spec, cols, z=.25):
    for i, ((x, y), d, L, r) in enumerate(spec):
        b.crystal((x, y, z), d, L, r, cols[i % len(cols)], 6, phase=i * .35)


CLUSTER = [((0, -.1), (.05, .02, 1), 4.0, .72), ((.75, .1), (.45, .1, 1), 2.9, .5), ((-.8, .05), (-.5, .1, 1), 3.1, .52),
           ((.2, .85), (.18, .6, 1), 2.1, .42), ((-.35, -.8), (-.15, -.5, 1), 2.4, .45), ((1.25, .55), (.9, .4, 1), 1.7, .32),
           ((-1.2, .7), (-.7, .6, 1), 1.6, .32), ((.95, -.75), (.6, -.6, 1), 1.9, .36)]


def node_amber_gold():
    b = Build()
    b.rock((0, 0, .3), (2.1, 1.9, .75), "ore", 2, .1, 31, 0)
    cluster(b, CLUSTER, AMB)
    for z, r in ((1.35, .74), (2.3, .76)):                          # gold bands on the main crystal
        hoop(b, (.05 * z, -.1, z + .15), r, (.06, .13), "gold", (0, 3, 0), 12)
    for i, (x, y, z, r) in enumerate(((-1.6, .55, .55, .55), (1.7, -.1, .6, .6), (.75, 1.35, .5, .5), (-.6, 1.5, .4, .42), (-1.4, -1.0, .6, .5), (.6, -1.5, .6, .55), (.45, .75, .95, .35), (-1.0, .3, 1.0, .35))):
        b.rock((x, y, z), (r, r * .85, r * .8), "gold", 2, .14, 80 + i, 0)
    coins(b, (1.6, 1.35, 0), .42, 4, 4)
    coins(b, (-1.7, 1.45, 0), .42, 2, 5)
    coin(b, (.15, 2.05, .4), .42, (64, 0, 8))
    coin(b, (-.85, 2.05, .2), .4, (12, 6, 0))
    return b


def node_amber_diamond():
    b = Build()
    b.rock((0, 0, .3), (2.1, 1.9, .7), "stone", 2, .1, 33, 0)
    spec = [((math.cos(g) * .9, math.sin(g) * .85), (math.cos(g) * .8, math.sin(g) * .8, 1), 2.0 + .35 * (i % 3), .4) for i, g in enumerate([TAU * i / 9 + .2 for i in range(9)])]
    cluster(b, spec, [AMB[0], DIA[0], AMB[2]])
    b.crystal((0, 0, .3), (0, 0, 1), 2.2, .6, AMB[1], 6)
    gem(b, (0, 0, 3.05), 1.25, ("dia_l", "dia", "dia_d"), (-14, 6, 0), 10)
    for x, y, z, r, rot in ((1.6, 1.3, .5, .5, (20, 22, 0)), (-1.6, 1.3, .45, .45, (22, -20, 0)), (.1, 1.9, .35, .36, (30, 0, 0)), (-1.75, -.9, .5, .45, (0, -25, 0)), (1.7, -.9, .5, .45, (0, 25, 0))):
        gem(b, (x, y, z), r, ("snow", "dia", "dia_dd"), rot)
    return b


def node_amber_magma():
    b = Build()
    rnd = random.Random(5)
    n = 11
    rings = ((2.25, 0), (1.85, .65), (1.35, 1.35), (1.05, 1.85), (.72, 1.7))
    vs = [(r * k * math.cos(TAU * j / n), r * k * math.sin(TAU * j / n), z + (rnd.uniform(-.1, .1) if 0 < z else 0))
          for r, z in rings for j in range(n) for k in [1 + rnd.uniform(-.09, .09)]]
    fs, cs = [], []
    for i in range(4):
        for j in range(n):
            q = (j + 1) % n
            fs.append((i * n + j, i * n + q, (i + 1) * n + q, (i + 1) * n + j))
            cs.append("lava_d" if i == 3 else ("coal", "coal_l", "coal_d", "coal")[(j * 3 + i) % 4])
    fs += [tuple(range(4 * n, 5 * n)), tuple(range(n - 1, -1, -1))]
    b.add(vs, fs, cs + ["lava_y", "coal_d"])
    for i in range(6):                                              # lava runs down the flanks
        g = TAU * i / 6 + .52
        c, s = math.cos(g), math.sin(g)
        w = .12 * (-1) ** i
        drips(b, [(c * .95, s * .95, 1.82), (c * 1.25 - s * w, s * 1.25 + c * w, 1.5), (c * 1.62, s * 1.62, 1.0), (c * 1.98 - s * w, s * 1.98 + c * w, .52), (c * 2.25, s * 2.25, .12)], .13)
        b.ball((c * 2.2, s * 2.2, .02), (.42, .42, .12), "lava", 1, 0, 0, 0)
    cluster(b, [((0, 0), (.03, 0, 1), 2.7, .55), ((.35, .15), (.55, .15, 1), 2.1, .36), ((-.35, .1), (-.6, .15, 1), 2.2, .38), ((.05, .4), (.1, .7, 1), 1.6, .3), ((0, -.35), (-.1, -.6, 1), 1.8, .32)],
            [AMB[2], LAVA[0], LAVA[1]], 1.55)
    for i, (x, y, z, r) in enumerate(((1.35, .5, 3.7, .15), (-1.25, .4, 3.85, .13), (.6, -.8, 4.0, .12), (-1.7, -.3, 2.9, .11), (1.8, .1, 2.75, .12))):
        b.rock((x, y, z), (r, r, r), "lava" if i % 2 else "coal", 1, .1, i, None)
    for i in range(5):
        g = TAU * i / 5 + 1.05
        b.crystal((1.9 * math.cos(g), 1.9 * math.sin(g), 0), (math.cos(g) * .6, math.sin(g) * .6, 1), .95, .28, ("coal", "coal_d", "coal_l"), 5, phase=i)
    return b


def node_amber_frozen():
    b = Build()
    snow(b, (0, .1, .1), (2.35, 2.1, .42), 2)
    ice_block(b, (0, -.35, 0), (2.9, 2.3, 1.75), 9, 7)
    cluster(b, [((0, -.35), (.03, .02, 1), 2.5, .66), ((.65, -.2), (.5, .1, 1), 1.75, .42), ((-.65, -.2), (-.55, .1, 1), 1.85, .44), ((.1, .35), (.1, .75, 1), 1.3, .36)], AMB, 1.35)
    cluster(b, [((math.cos(g) * 1.35, math.sin(g) * 1.25), (math.cos(g) * .75, math.sin(g) * .75, 1), 1.5 + .5 * (i % 3), .33) for i, g in enumerate([TAU * i / 10 for i in range(10)])], ICE, .05)
    snow(b, (.08, -.33, 3.55), (.6, .58, .28), 5)                  # snow resting on the tips
    snow(b, (1.15, -.02, 2.72), (.42, .4, .2), 6)
    snow(b, (-1.2, -.02, 2.78), (.44, .4, .2), 7)
    icicles(b, [(-.42, .1, 3.5, .75), (.0, .22, 3.5, 1.0), (.48, .08, 3.5, .7), (1.3, .25, 2.7, .7), (-1.35, .25, 2.75, .75), (-1.05, .3, 2.75, .5), (1.0, .3, 2.7, .5)], .11)
    snow(b, (1.3, 1.45, .2), (.6, .5, .35), 8)
    snow(b, (-1.35, 1.5, .18), (.55, .5, .3), 9)
    return b


def node_amber_void():
    b = Build()
    b.rock((0, 0, .1), (2.0, 1.8, .42), "void", 2, .12, 13, 0)
    for i in range(8):
        g = TAU * i / 8 + .2
        b.crystal((1.5 * math.cos(g), 1.35 * math.sin(g), 0), (math.cos(g) * .5, math.sin(g) * .5, 1), 1.0 + .35 * (i % 2), .36, VOID[i % 3], 5, phase=i)
    rift(b, (0, -.1, 2.35), 1.05, 2.0, (0, 14, 0))
    # one amber crystal torn apart by the rift
    for s, z, tilt in ((-1, 2.0, -16), (1, 2.6, 16)):
        x = .95 * s
        b.crystal((x, .15, z - .5), (math.sin(math.radians(tilt)), .1, 1), 1.9, .48, AMB[0 if s < 0 else 2], 6, phase=s)
        b.crystal((x, .15, z - .45), (-math.sin(math.radians(tilt)) * 1.2, -.05, -1), .95, .4, AMB[1], 6, phase=s)

    def one(i, p, d):
        shard(b, p, d * .6 + V(0, .2, 1), .8 + .3 * (i % 3), .2, AMB[i % 3] if i % 3 == 0 else VOID[i % 3])
    orbit(b, (0, 0, 2.3), 2.15, 13, (18, -20, 0), 6, one)
    return b


def node_amber_astral():
    b = Build()
    b.rock((0, 0, .25), (2.0, 1.75, .55), "ast", 2, .1, 16, 0)
    crescent(b, (0, 0, 2.0), 2.05, .42, (0, -14, 0), 18)
    cluster(b, [((.1, 0), (.12, .02, 1), 2.75, .55), ((.55, .1), (.55, .1, 1), 1.95, .38), ((-.4, .1), (-.4, .1, 1), 2.05, .4), ((.15, .4), (.1, .75, 1), 1.35, .3)], [AMB[0], AMB[2], AMB[1]], .75)
    cluster(b, [((1.4, .6), (.7, .3, 1), 1.0, .26), ((-1.35, .75), (-.6, .4, 1), 1.1, .27), ((-.5, 1.3), (-.2, .7, 1), .8, .22), ((.7, 1.25), (.3, .7, 1), .85, .22), ((.5, -1.2), (.2, -.6, 1), 1.0, .26)], AST, .3)
    star(b, (.42, 0, 3.95), .55, "star", (0, 8, 0), alt="moon_l")
    pts = [(-1.0, .15, 3.75, .3), (-.35, .15, 3.25, .2), (1.35, .2, 3.45, .26), (1.05, .2, 2.65, .18)]
    for i, (x, y, z, r) in enumerate(pts):
        star(b, (x, y, z), r, "star" if i % 2 else "ast_l", (0, 20 * i, 0), alt="moon_l")
    b.rod(pts[0][:3], pts[1][:3], .03, .03, "ast_l", 4)
    b.rod(pts[2][:3], pts[3][:3], .03, .03, "ast_l", 4)
    star(b, (1.5, 1.35, .5), .36, "star", (-14, 16, 0), alt="moon_l")
    star(b, (-1.55, 1.35, .42), .3, "ast_l", (-14, -12, 0), alt="moon_l")
    hoop(b, (0, 0, 2.0), 2.1, .035, "ast_l", (62, 0, 20), 24)
    return b


def amber_drop(b, c, r, sub=3):
    """Teardrop of amber with its point up."""
    def shape(q):
        k = max(0, (q.z - c[2]) / (r * 1.35))
        q.x, q.y = c[0] + (q.x - c[0]) * (1 - .55 * k * k), c[1] + (q.y - c[1]) * (1 - .55 * k * k)
        return q

    def col(n, p):
        return "amber_y" if n.z > .5 and n.y > -.2 else "amber_l" if n.z > .15 else "amber_d" if n.z < -.45 else "amber"
    b.ball(c, (r, r * .82, r * 1.35), col, sub, .02, 3, None, shape)


def node_amber_divine():
    b = Build()
    cloud(b, ((-1.45, -.05, .36, .85), (1.45, -.05, .36, .85), (-.75, 1.25, .3, .7), (.75, 1.25, .3, .7), (0, -1.15, .38, .95)))
    b.rod((0, 0, 0), (0, 0, .8), 1.4, 1.2, "div", 10)
    hoop(b, (0, 0, .8), 1.2, .09, "gold", N=14, n=3)
    b.sweep([(0, 0, .8), (0, 0, 1.05), (0, 0, 1.4)], [.55, .4, .75], ["gold_d", "gold"], 8)
    amber_drop(b, (0, 0, 2.3), .92, 2)
    within(b, place((0, 0, 2.2)), bug, .76, .8)
    for i in range(6):                                              # filigree cage
        g = TAU * i / 6 + TAU / 12
        c, s = math.cos(g), math.sin(g)
        b.sweep([(c * .72, s * .62, 1.3), (c * 1.02, s * .86, 2.05), (c * .86, s * .72, 2.95), (c * .16, s * .14, 3.6)], [.07, .08, .06, .03], "gold", 4)
    hoop(b, (0, 0, 2.3), .98, .05, "gold_l", N=18, squash=.84)
    b.ball((0, 0, 3.66), .15, "gold_l", 2)
    for s in SIDES:
        wing(b, (.8 * s, -.35, 2.1), s, 2.05, 6)
        scroll(b, (.55 * s, 1.28, .55), s, .32, (-8, 0, -22 * s))
    hoop(b, (0, 0, 4.05), .8, .095, ("gold_l", "star"), (-14, 0, 0), 18, 3)
    return b


def node_amber_galaxy():
    b = Build()
    b.ball((0, 0, .12), (2.3, 2.3, .24), lambda n, _: "gal_dd", 2, .03, 5, 0)
    swirl(b, (0, 0, .3), 2.5, 4, (["gal_l", "gal_p"], ["cyan", "blue"]), .6, .28, .14, 12, rise=.5)
    cluster(b, [((math.cos(g) * .75, math.sin(g) * .75), (math.cos(g) * .9, math.sin(g) * .9, 1), 1.3 + .3 * (i % 2), .27) for i, g in enumerate([TAU * i / 7 + .4 for i in range(7)])], GAL, .3)
    bands = ("amber_d", "orange", "amber", "amber_l", "amber_y", "amber_l", "amber", "gal_p", "gal", "gal_d")
    planet(b, (0, 0, 2.55), 1.2, bands, (-20, 20, 0), 16)
    ring = (-20, 20, 0)
    hoop(b, (0, 0, 2.55), 1.62, (.15, .035), ("cyan", "cyan_l"), ring, 24)
    hoop(b, (0, 0, 2.55), 2.0, (.13, .03), ("gal_l", "pink_l"), ring, 24)
    hoop(b, (0, 0, 2.55), 2.3, (.04, .03), "star", ring, 24)
    b.crystal((.35, -.1, 3.5), (.34, 0, 1), .95, .26, AMB[2], 6)
    b.crystal((.05, .15, 3.6), (-.1, .2, 1), .75, .2, GAL[0], 6)
    for i, (x, y, z, r) in enumerate(((-1.35, .1, 3.95, .42), (1.75, .2, 3.95, .32), (-2.1, .5, 2.0, .26), (2.0, .7, 1.25, .34), (.9, 1.9, .75, .26), (-1.1, 1.8, .8, .32), (-.55, 0, 4.4, .24))):
        star(b, (x, y, z), r, ("star", "cyan_l", "pink_l")[i % 3], (0, 17 * i, 0), 4 if i % 2 else 5, .32 if i % 2 else .45, alt="snow")
    planet(b, (-2.0, -.5, 3.2), .32, ("blue", "cyan", "cyan_l", "cyan", "blue"), n=8)
    planet(b, (2.2, -.3, 2.6), .22, ("gal_d", "gal_l", "pink_l", "gal"), n=8)
    return b


# ---------------------------------------------------------------- fossil loot (authored large, fitted afterwards)
def loot_fossil_gold():
    b = Build()
    skull(b, place((0, 0, 1.5), (4, 0, 0), 1.0), "gold_l", "gold", "gold_d", "ore_d")
    crown(b, (0, -.2, 2.4), .55, (-4, 0, 0))
    b.rock((0, -.5, .3), (1.25, 1.0, .5), "gold", 1, .1, 3, 0)
    coins(b, (-1.05, .7, 0), .4, 2, 1)
    coins(b, (1.05, .6, 0), .4, 3, 2)
    coin(b, (.35, 1.35, .3), .38, (60, 0, -10))
    return b


def loot_fossil_diamond():
    b = Build()
    for i, (x, y, d, L, r) in enumerate(((0, -.45, (0, -.1, 1), 2.75, .42), (-.55, -.35, (-.45, -.08, 1), 2.3, .34), (.55, -.35, (.45, -.08, 1), 2.35, .34),
                                         (-.85, -.1, (-1, .05, 1), 1.75, .28), (.85, -.1, (1, .05, 1), 1.75, .28), (0, -.7, (0, -.7, 1), 1.5, .3))):
        b.crystal((x, y, .1), d, L, r, DIA[i % 3], 6, phase=i)
    within(b, place((0, .15, 1.15), (0, 0, 0), 1.0), ammonite, "snow", "dia", "dia_dd", N=22)
    gem(b, (0, .5, 1.15), .3, ("snow", "dia_l", "dia_d"), (-90, 0, 0), 8)
    gem(b, (-.95, .65, .32), .4, ("dia_l", "dia", "dia_dd"), (22, -20, 0), 8)
    gem(b, (1.0, .65, .3), .36, ("dia_l", "dia_d", "dia_dd"), (22, 22, 0), 8)
    return b


def loot_fossil_magma():
    b = Build()
    cracked(b, (0, -.1, 1.15), (1.2, 1.0, 1.15), 8, 9, 2, .12, (V(0, 1, 0), .82))
    within(b, place((0, .8, 1.15), (0, 0, 0), .8), ammonite, "coal_l", "lava", "lava_y", N=18)
    bone(b, (-1.35, -.1, .45), (1.35, -.1, 1.95), .18, "coal_l", "coal")
    for s, x, z in ((-1, -.55, .5), (1, .6, .45), (1, .15, .25)):
        drips(b, [(x, .78, z + .15), (x * 1.1, .85, z - .1), (x * 1.1, .85, .1)], .09)
    for i, (x, z) in enumerate(((-.7, 2.45), (.55, 2.6), (0, 2.75))):
        b.ball((x, 0, z), .1, "lava_y" if i % 2 else "lava_l", 1)
    return b


def loot_fossil_frozen():
    b = Build()
    ice_block(b, (0, 0, .1), (1.9, 1.6, 1.85), 6, 6)
    bone(b, (-1.45, .1, .55), (1.45, .1, 1.6), .22, "bone_l", "bone")
    within(b, place((0, .8, 1.0), (0, 0, 0), .78), ammonite, "bone_l", "bone_d", "ice_dd", N=18)
    snow(b, (0, 0, 1.98), (1.05, .88, .28), 3)
    snow(b, (-1.45, .1, .82), (.32, .28, .13), 4)
    icicles(b, [(-.75, .5, 1.95, .75), (-.45, .7, 1.95, .5), (.5, .7, 1.95, .55), (.8, .45, 1.95, .85), (1.45, .15, 1.45, .7), (1.25, .15, 1.4, .45)], .1)
    for i, (x, y, d) in enumerate(((-.8, .6, (-.6, .5, 1)), (.85, .55, (.6, .5, 1)), (0, -.8, (0, -.6, 1)))):
        b.crystal((x, y, 0), d, .85, .24, ICE[i], 6, phase=i)
    return b


def loot_fossil_void():
    b = Build()
    rift(b, (0, -.75, 1.95), 1.4, 1.85)
    skull(b, place((0, .1, 1.3), (6, 0, 0), .82), "lilac_l", "lilac", "lilac_d", "void_d", horns=True, glow="rift")

    def one(i, p, d):
        shard(b, p, d * .5 + V(0, 0, 1), .75 + .25 * (i % 3), .17, VOID[i % 3])
    orbit(b, (0, 0, 1.55), 1.75, 9, (-20, 12, 0), 9, one)
    return b


def loot_fossil_astral():
    b = Build()
    crescent(b, (0, -.2, 1.7), 1.6, .3, (0, 32, 0), 16)
    within(b, place((.1, .15, 1.6), (0, 0, 0), .95), ammonite, "moon_l", "ast_l", "ast_d")
    at = ((1.35, .1, 2.75, .42), (.5, .1, 3.05, .26), (1.65, .1, 1.75, .24))
    for i, (x, y, z, r) in enumerate(at):
        star(b, (x, y, z), r, "star", (0, 14 * i, 0), alt="moon_l")
        if i:
            b.rod(at[0][:3], (x, y, z), .03, .03, "ast_l", 4)
    star(b, (-.95, .45, .5), .36, "star", (0, -16, 0), alt="moon_l")
    hoop(b, (.1, .1, 1.6), 1.75, .035, "ast_l", (66, 0, 24), 20)
    return b


def loot_fossil_divine():
    b = Build()
    skull(b, place((0, .1, 1.0), (4, 0, 0), .85), "div_l", "div", "gold_l", "gold_dd", glow="star", jaw=False)
    for s in SIDES:
        wing(b, (.6 * s, -.45, 1.05), s, 1.6, 5)
        b.sweep([(.4 * s, .85, 1.37), (.72 * s, .3, 1.73), (.58 * s, -.3, 1.95)], [.03, .08, .03], "gold", 4)
    gem(b, (0, .42, 1.65), .2, ("snow", "cyan", "blue"), (-60, 0, 0), 6)
    hoop(b, (0, -.05, 2.45), .68, .08, ("gold_l", "star"), (-14, 0, 0), 12, 3)
    cloud(b, ((0, 0, .2, 1.0),))
    return b


def loot_fossil_galaxy():
    b = Build()
    planet(b, (0, -.35, 1.6), 1.0, ("gal_dd", "gal_d", "gal", "gal_p", "gal_l", "blue", "cyan", "gal_d"), (-18, 16, 0), 10)
    hoop(b, (0, -.35, 1.6), 1.45, (.17, .035), ("cyan", "cyan_l"), (-18, 16, 0), 16, 3)
    hoop(b, (0, -.35, 1.6), 1.85, (.1, .03), ("gal_l", "pink_l"), (-18, 16, 0), 16, 3)
    skull(b, place((0, .5, 1.5), (8, 0, 0), .7), "pink_l", "gal_l", "gal", "gal_dd", glow="cyan_l", jaw=False)
    for i, (x, z, r) in enumerate(((1.2, 2.75, .36), (-1.15, 2.65, .26), (-1.5, .7, .24), (1.5, .65, .28))):
        star(b, (x, 0, z), r, ("star", "cyan_l", "pink_l")[i % 3], (0, 17 * i, 0), 4 if i % 2 else 5, .32 if i % 2 else .45, alt="snow")
    swirl(b, (0, -.1, .18), 1.45, 2, (["gal_l", "gal_p"], ["cyan", "blue"]), .75, .2, .12, 6)
    return b


# ---------------------------------------------------------------- amber loot
def loot_amber_gold():
    b = Build()
    amber_drop(b, (0, 0, 1.6), .95, 2)
    within(b, place((0, 0, 1.5)), bug, .78, .9)
    b.sweep([(0, 0, 0), (0, 0, .25), (0, 0, .75)], [.75, .5, .85], ["gold_d", "gold"], 8)
    for i in range(4):                                              # claw setting
        g = TAU * i / 4 + TAU / 8
        c, s = math.cos(g), math.sin(g)
        b.sweep([(c * .75, s * .62, .5), (c * 1.05, s * .86, 1.3), (c * .82, s * .66, 2.15)], [.15, .14, .05], ["gold", "gold_l"], 5)
    crown(b, (0, 0, 2.5), .42)
    coins(b, (1.05, .5, 0), .38, 3, 1)
    coins(b, (-1.1, .45, 0), .38, 1, 2)
    b.rock((-.95, -.3, .25), (.42, .4, .34), "gold", 1, .1, 5, 0)
    return b


def loot_amber_diamond():
    b = Build()
    gem(b, (0, 0, 1.75), 1.3, ("amber_y", "amber_l", "amber"), (-16, 0, 0), 10, 1.15)
    gem(b, (0, .38, 2.42), .55, ("snow", "dia", "dia_d"), (-16, 0, 0), 8)
    for i, (x, y, d, L) in enumerate(((-.5, .15, (-.8, .2, 1), 1.35), (.5, .15, (.8, .2, 1), 1.35), (0, .45, (0, .75, 1), .95), (0, -.4, (0, -.7, 1), 1.2), (-.35, -.3, (-.5, -.4, 1), 1.0), (.35, -.3, (.5, -.4, 1), 1.0))):
        b.crystal((x, y, 0), d, L, .3, DIA[i % 3], 6, phase=i)
    gem(b, (1.15, .55, 1.5), .26, ("snow", "dia", "dia_d"), (0, 25, 0), 6)
    gem(b, (-1.2, .5, 1.7), .22, ("snow", "dia", "dia_d"), (0, -25, 0), 6)
    return b


def loot_amber_magma():
    b = Build()
    amber_drop(b, (0, 0, 1.55), .95, 2)
    cracked(b, (0, 0, 1.05), (1.15, 1.0, 1.05), 12, 8, 2, .13, (V(0, .25, 1), .45), core=.88)
    for i, (x, y, d, L) in enumerate(((.35, .1, (.55, .1, 1), 1.0), (-.35, .1, (-.6, .1, 1), 1.1), (0, -.3, (0, -.5, 1), 1.0), (.05, .4, (.05, .75, 1), .7))):
        b.crystal((x, y, 1.6), d, L, .24, LAVA[i % 3], 5, phase=i)
    for x, y, z in ((-.45, .92, 1.25), (.5, .9, 1.2), (.05, 1.02, 1.1)):
        drips(b, [(x * .9, y * .85, z + .3), (x, y, z), (x * 1.05, y * 1.05, z - .45)], .1)
    for i, (x, z) in enumerate(((-.9, 2.75), (.95, 2.6))):
        b.ball((x, 0, z), .1, "lava_y" if i % 2 else "lava_l", 1)
    return b


def loot_amber_frozen():
    b = Build()
    amber_drop(b, (0, 0, 1.55), .95, 2)
    within(b, place((0, 0, 1.6)), bug, .78, .85)
    cluster(b, [((math.cos(g) * .55, math.sin(g) * .5), (math.cos(g) * .75, math.sin(g) * .75, 1), 1.15 + .4 * (i % 3), .29) for i, g in enumerate([TAU * i / 8 + .2 for i in range(8)])], ICE, 0)
    snow(b, (0, 0, 2.62), (.72, .62, .3), 4)
    snow(b, (.1, 0, 2.86), (.4, .38, .2), 5)
    icicles(b, [(-.5, .3, 2.55, .65), (-.18, .5, 2.55, .85), (.2, .5, 2.55, .55), (.5, .3, 2.55, .8), (-.55, -.25, 2.55, .6), (.55, -.25, 2.55, .6)], .1)
    snow(b, (0, .1, .06), (1.15, .95, .22), 7)
    return b


def loot_amber_void():
    b = Build()
    rift(b, (0, -.05, 1.6), .8, 1.65, (0, 14, 0))
    for s, z, tilt in ((-1, 1.35, -16), (1, 1.85, 16)):
        x = .72 * s
        k = math.sin(math.radians(tilt))
        b.crystal((x, .1, z - .3), (k, .1, 1), 1.45, .4, AMB[0 if s < 0 else 2], 6, phase=s)
        b.crystal((x, .1, z - .26), (-k * 1.2, -.05, -1), .8, .34, AMB[1], 6, phase=s)

    def one(i, p, d):
        shard(b, p, d * .6 + V(0, .2, 1), .6 + .25 * (i % 3), .16, AMB[2] if i % 4 == 0 else VOID[i % 3])
    orbit(b, (0, 0, 1.6), 1.55, 11, (18, -20, 0), 12, one)
    return b


def loot_amber_astral():
    b = Build()
    crescent(b, (0, 0, 1.5), 1.5, .36, (0, -18, 0), 16)
    star(b, (.12, .05, 1.75), 1.05, "amber_l", (0, 6, 0), 5, .5, .42, "amber")
    star(b, (.12, .05, 1.75), .55, "amber_y", (0, 6, 0), 5, .5, .95, "star")
    for i, (x, z, r) in enumerate(((-.75, 2.85, .3), (.95, 2.95, .26), (1.55, 2.25, .2), (-1.45, .55, .26))):
        star(b, (x, .1, z), r, "star" if i % 2 == 0 else "ast_l", (0, 20 * i, 0), alt="moon_l")
    b.rod((.95, .1, 2.95), (1.55, .1, 2.25), .028, .028, "ast_l", 4)
    hoop(b, (0, 0, 1.5), 1.65, .035, "ast_l", (64, 0, 20), 20)
    return b


def loot_amber_divine():
    b = Build()
    amber_drop(b, (0, 0, 1.5), .8, 2)
    for i in range(6):
        g = TAU * i / 6 + TAU / 12
        c, s = math.cos(g), math.sin(g)
        b.sweep([(c * .4, s * .34, .42), (c * .88, s * .74, 1.25), (c * .76, s * .62, 2.05), (c * .12, s * .1, 2.65)], [.06, .07, .055, .03], "gold", 4)
    hoop(b, (0, 0, 1.45), .87, .05, "gold_l", N=16, squash=.84)
    b.sweep([(0, 0, 0), (0, 0, .2), (0, 0, .5)], [.6, .3, .5], ["gold_d", "gold"], 8)
    b.ball((0, 0, 2.68), .13, "gold_l", 1)
    for s in SIDES:
        wing(b, (.68 * s, -.3, 1.4), s, 1.55, 6)
    hoop(b, (0, 0, 3.05), .6, .075, ("gold_l", "star"), (-14, 0, 0), 16)
    return b


def loot_amber_galaxy():
    b = Build()
    planet(b, (0, 0, 1.65), .98, ("amber_d", "orange", "amber", "amber_l", "amber_y", "amber_l", "amber", "gal_p", "gal"), (-20, 20, 0), 14)
    for R, r, c in ((1.35, (.14, .035), ("cyan", "cyan_l")), (1.7, (.11, .03), ("gal_l", "pink_l"))):
        hoop(b, (0, 0, 1.65), R, r, c, (-20, 20, 0), 20)
    swirl(b, (0, 0, .25), 1.5, 3, (["gal_l", "gal_p"], ["cyan", "blue"], ["gal_l", "gal"]), .7, .22, .12, 8, rise=.4)
    b.crystal((.3, 0, 2.4), (.34, 0, 1), .75, .22, AMB[2], 6)
    for i, (x, z, r) in enumerate(((-1.05, 2.75, .34), (1.3, 2.75, .26), (-1.5, .85, .24), (1.45, .75, .28), (-.35, 3.05, .2))):
        star(b, (x, .1, z), r, ("star", "cyan_l", "pink_l")[i % 3], (0, 17 * i, 0), 4 if i % 2 else 5, .32 if i % 2 else .45, alt="snow")
    planet(b, (1.6, -.3, 1.95), .2, ("blue", "cyan", "cyan_l", "blue"), n=7)
    return b


# ---------------------------------------------------------------- output
MUTATIONS = ("Gold", "Diamond", "Magma", "Frozen", "Void", "Astral", "Divine", "Galaxy")
PLAIN = {("Node", "Fossil"): T.node_fossil_a, ("Node", "Amber"): T.node_amber_a,
         ("Loot", "Fossil"): T.loot_fossil, ("Loot", "Amber"): T.loot_amber}
LIMIT = {"Node": 1800, "Loot": 900}


def extents(pts):
    return (Vector([min(p[i] for p in pts) for i in range(3)]), Vector([max(p[i] for p in pts) for i in range(3)]))


def fit(b, prefix, kind, rank):
    """Match the plain model's footprint (the rarest may be a little larger) and stand on the origin."""
    lo, hi = extents(PLAIN[(prefix, kind)]().v)
    want = hi - lo
    lo, hi = extents(b.v)
    d = hi - lo
    grow = 1.02 + .022 * rank
    s = min(grow * max(want.x, want.y) / max(d.x, d.y), grow * 1.05 * want.z / d.z)
    base = V((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z)
    b.v = [(p - base) * s for p in b.v]
    if prefix == "Node":                                            # nodes sit on the ground, so drop their hidden undersides
        keep = [k for k, f in enumerate(b.f) if any(b.v[i].z > 1e-3 for i in f)]
        b.f, b.c = [b.f[k] for k in keep], [b.c[k] for k in keep]


def preview(assets, path):
    sc = bpy.context.scene
    cols, cell = 8, 5.0
    elev = math.radians(18)
    fwd = V(0, -math.cos(elev), -math.sin(elev))                    # camera sits on the +Y side
    right = V(-1, 0, 0)
    up = right.cross(fwd)
    face = Matrix((right, up, -fwd)).transposed().to_4x4()
    rows = math.ceil(len(assets) / cols)
    txt = bpy.data.materials.new("Label")
    txt.use_nodes = True
    next(n for n in txt.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (.01, .01, .03, 1)
    for i, (name, o) in enumerate(assets):
        lo, hi = extents([v.co for v in o.data.vertices])
        dim = hi - lo
        s = 4.0 / max(dim.z * 1.05, dim.x * 1.02, dim.y * .9)
        at = right * ((i % cols - (cols - 1) / 2) * cell) + up * (((rows - 1) / 2 - i // cols) * cell + .2)
        o.matrix_world = Matrix.Translation(at) @ Matrix.Rotation(math.radians(22), 4, "Z") @ Matrix.Scale(s, 4) @ Matrix.Translation(-(lo + hi) / 2)
        cu = bpy.data.curves.new("t", "FONT")
        cu.body = name
        cu.size = .36
        cu.align_x = "CENTER"
        cu.materials.append(txt)
        t = bpy.data.objects.new("t", cu)
        t.matrix_world = Matrix.Translation(at - up * 2.42 - fwd * 4) @ face
        t.visible_shadow = False
        sc.collection.objects.link(t)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = cols * cell
    cam.matrix_world = Matrix.Translation(-fwd * 60) @ face
    sc.collection.objects.link(cam)
    sc.camera = cam
    for e, rot in ((3.0, (-48, 0, -35)), (1.0, (-60, 0, 60))):
        l = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
        l.data.energy = e
        l.rotation_euler = [math.radians(a) for a in rot]
        sc.collection.objects.link(l)
    w = bpy.data.worlds.new("w")
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (.36, .5, .55, 1)
    bg.inputs[1].default_value = .8
    sc.world = w
    ids = [e.identifier for e in sc.render.bl_rna.properties["engine"].enum_items]
    sc.render.engine = next((e for e in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT") if e in ids), sc.render.engine)
    sc.view_settings.view_transform = "Standard"
    sc.render.resolution_x = 3200
    sc.render.resolution_y = int(3200 * rows / cols)
    sc.render.filepath = path
    sc.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)


def material():
    mat = T.make_material()
    mat.name = "MutationsPalette"
    img = next(n for n in mat.node_tree.nodes if n.type == "TEX_IMAGE").image
    img.name = "mutations_palette"
    img.filepath_raw = os.path.join(os.path.dirname(img.filepath_raw), "mutations_palette.png")
    img.save()
    return mat


def main():
    only = os.environ.get("MUTATIONS_PREVIEW")
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    mat = material()
    assets = []
    for prefix, kind in PLAIN:
        for rank, mutation in enumerate(MUTATIONS):
            b = globals()[f"{prefix}_{kind}_{mutation}".lower()]()
            fit(b, prefix, kind, rank)
            name = f"{prefix}_{kind}_{mutation}"
            o = b.obj(name, mat)
            assets.append((name, o))
            lo, hi = extents(b.v)
            d = hi - lo
            tris = len(o.data.polygons)
            print(f"ASSET {name:22s} tris={tris:5d} dim=({d.x:.2f},{d.y:.2f},{d.z:.2f})" + ("" if tris <= LIMIT[prefix] else "  OVER BUDGET"))
    bpy.context.view_layer.update()
    if not only:
        for name, o in assets:
            T.export(name, [o])
    preview(assets, only or os.path.join(T.OUT, "preview_mutations.png"))


main()
