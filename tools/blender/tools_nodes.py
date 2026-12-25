"""Builds tools, world nodes, loot, traps and the meteor boss for "Dig a Fossil and Grow a Dino".

Run:  blender --background --factory-startup --python tools/blender/tools_nodes.py

1 unit = 1 stud, Z up, front = +Y. One palette texture, one material per file.
Outputs assets/models/<Name>.glb + .fbx and assets/models/preview_tools_nodes.png
"""
import math
import os
import random
import tempfile

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "assets", "models")

PALETTE = {
    "bone": "F3E2B8", "bone_l": "FFF6DA", "bone_d": "CFA76A", "bone_dd": "9A6F3E",
    "wood": "B8703A", "wood_l": "DD9A55", "wood_d": "7A4424", "rope": "E8C77E",
    "stone": "8D93A5", "stone_l": "B4BACA", "stone_d": "5E6377", "leather": "8A3B24",
    "iron": "9FB4C8", "iron_l": "DCEBF7", "iron_d": "5B6E85", "gun": "343B52",
    "dirt": "A8764A", "dirt_l": "CF9C66", "dirt_d": "74492D", "moss": "6CC04A",
    "amber": "FF9A1F", "amber_l": "FFC93B", "amber_y": "FFE066", "amber_d": "E0650F",
    "black": "1E1426", "socket": "3A2230", "red": "E8413A", "red_d": "A8242F",
    "teal": "19C7B5", "cyan": "3FE8FF", "cyan_l": "C4FAFF", "blue": "2F6BFF",
    "white": "F4F7FF", "white_d": "C3CCE0", "yellow": "FFD62E", "orange": "FF7A1A",
    "purple": "7A35E0", "purple_d": "43208F", "purple_l": "B57BFF", "magenta": "FF4FD8",
    "pink_l": "FFC2F4", "gold": "FFC21F", "gold_d": "D48A0C", "tar": "2A1D3D",
    "tar_d": "170F26", "tar_l": "57407F", "tar_h": "A58BD8", "met": "4A3F5E",
    "met_l": "6D5F87", "met_d": "2E263F", "lava": "FF5A14", "lava_l": "FFB12B",
    "lava_d": "B92A12", "bug": "4A1F12", "bug_l": "7C3A1B", "wing": "FFD98A",
}
GRID, CELL = 8, 8  # 64x64 px palette
NAMES = list(PALETTE)
assert len(NAMES) <= GRID * GRID


# ---------------------------------------------------------------- material
def make_material():
    size = GRID * CELL
    img = bpy.data.images.new("tools_nodes_palette", size, size, alpha=False)
    px = [1.0] * (size * size * 4)
    for i, name in enumerate(NAMES):
        rgb = [int(PALETTE[name][k:k + 2], 16) / 255 for k in (0, 2, 4)]
        cx, cy = i % GRID, i // GRID
        for y in range(cy * CELL, (cy + 1) * CELL):
            for x in range(cx * CELL, (cx + 1) * CELL):
                o = (y * size + x) * 4
                px[o:o + 3] = rgb
    img.pixels = px
    # The FBX embedder needs a file on disk; keep it out of the project.
    img.filepath_raw = os.path.join(tempfile.mkdtemp(), "tools_nodes_palette.png")
    img.file_format = "PNG"
    img.save()
    mat = bpy.data.materials.new("ToolsNodesPalette")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = 0.85
    bsdf.inputs["Metallic"].default_value = 0.0
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.interpolation = "Closest"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def uv_of(name):
    i = NAMES.index(name)
    return ((i % GRID + 0.5) / GRID, (i // GRID + 0.5) / GRID)


# ---------------------------------------------------------------- builder
_ico = {}


def ico(sub):
    if sub not in _ico:
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1)
        bm.verts.ensure_lookup_table()
        _ico[sub] = ([v.co.copy() for v in bm.verts],
                     [tuple(v.index for v in f.verts) for f in bm.faces])
        bm.free()
    return _ico[sub]


def V(*a):
    return Vector(a)


def newell(ps):
    n = Vector()
    for i, p in enumerate(ps):
        n += p.cross(ps[(i + 1) % len(ps)])
    return n


class Build:
    def __init__(self):
        self.v, self.f, self.c = [], [], []
        self.M = Matrix()

    def add(self, vs, fs, col, star=False):
        """col: palette name, or list with one per face, or function(normal, centre)."""
        vs = [self.M @ Vector(p) for p in vs]
        fs = [tuple(f) for f in fs]
        if star:
            c = sum(vs, Vector()) / len(vs)
            fs = [f if newell([vs[i] - c for i in f]).dot(vs[f[0]] - c) >= 0 else f[::-1] for f in fs]
        else:
            vol = sum(vs[f[0]].dot(vs[f[k]].cross(vs[f[k + 1]])) for f in fs for k in range(1, len(f) - 1))
            if vol < 0:
                fs = [f[::-1] for f in fs]
        o = len(self.v)
        self.v += vs
        for k, f in enumerate(fs):
            if callable(col):
                ps = [vs[i] for i in f]
                n = newell(ps)
                cc = col(n.normalized() if n.length > 1e-9 else V(0, 0, 1), sum(ps, Vector()) / len(ps))
            else:
                cc = col if isinstance(col, str) else col[k]
            self.f.append(tuple(i + o for i in f))
            self.c.append(cc)

    # swept n-gon through points; radii are r or (across, up); 0 = pointed end
    def sweep(self, pts, radii, col, n=6, up=(0, 0, 1), square=False, phase=0.0, cap=None):
        pts = [Vector(p) for p in pts]
        rad = [(r, r) if isinstance(r, (int, float)) else r for r in radii]
        k, ph = (math.sqrt(2), math.pi / 4) if square else (1.0, phase)
        if square:
            n = 4
        vs, rings = [], []
        for i, p in enumerate(pts):
            t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            u = Vector(up)
            if abs(t.dot(u.normalized())) > 0.95:
                u = V(0, 1, 0) if abs(t.y) < 0.9 else V(1, 0, 0)
            u = (u - t * u.dot(t)).normalized()
            w = t.cross(u)
            a, b = rad[i]
            if max(a, b) < 1e-5:
                rings.append([len(vs)])
                vs.append(p)
            else:
                rings.append(list(range(len(vs), len(vs) + n)))
                for j in range(n):
                    g = ph + 2 * math.pi * j / n
                    vs.append(p + w * (a * k * math.cos(g)) + u * (b * k * math.sin(g)))
        fs, cs = [], []
        for s in range(len(rings) - 1):
            A, B2 = rings[s], rings[s + 1]
            sc = col if isinstance(col, str) else col[s % len(col)]
            for j in range(n):
                q = (j + 1) % n
                if len(A) == 1:
                    f = (A[0], B2[q], B2[j])
                elif len(B2) == 1:
                    f = (A[j], A[q], B2[0])
                else:
                    f = (A[j], A[q], B2[q], B2[j])
                fs.append(f)
                cs.append(sc)
        first = col if isinstance(col, str) else col[0]
        last = col if isinstance(col, str) else col[(len(rings) - 2) % len(col)]
        if len(rings[0]) > 1:
            fs.append(tuple(rings[0][::-1]))
            cs.append(cap or first)
        if len(rings[-1]) > 1:
            fs.append(tuple(rings[-1]))
            cs.append(cap or last)
        self.add(vs, fs, cs)

    def rod(self, p0, p1, r0, r1, col, n=6, **k):
        self.sweep([p0, p1], [r0, r1], col, n, **k)

    def box(self, c, size, col, rot=(0, 0, 0), top=(1, 1)):
        R = Euler([math.radians(a) for a in rot]).to_matrix()
        x, y, z = [s / 2 for s in size]
        vs = [Vector(c) + R @ V(sx * x * (top[0] if sz > 0 else 1), sy * y * (top[1] if sz > 0 else 1), sz * z)
              for sz in (-1, 1) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        self.add(vs, [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], col, True)

    def ball(self, c, r, col, sub=1, jit=0.0, seed=0, floor=None, shape=None):
        rr = (r, r, r) if isinstance(r, (int, float)) else r
        rnd = random.Random(seed)
        vs, fs = ico(sub)
        out = []
        for p in vs:
            s = 1 + rnd.uniform(-jit, jit)
            q = Vector(c) + V(p.x * rr[0], p.y * rr[1], p.z * rr[2]) * s
            if shape:
                q = shape(q)
            if floor is not None and q.z < floor:
                q.z = floor
            out.append(q)
        self.add(out, fs, col, True)

    def rock(self, c, r, pal="stone", sub=2, jit=0.13, seed=0, floor=0.0, shape=None):
        def col(n, _):
            return pal + "_l" if n.z > 0.62 else pal + "_d" if n.z < 0.05 else pal
        self.ball(c, r, col, sub, jit, seed, floor, shape)

    def crystal(self, base, d, length, r, cols, n=6, phase=0.0):
        """cols: (body, body alternate, tip)"""
        d = Vector(d).normalized()
        b = Vector(base)
        self.sweep([b, b + d * length * 0.66, b + d * length], [r * 0.78, r, 0], [cols[0], cols[2]], n, phase=phase)
        m = len(self.c)  # alternate the long side facets for a cut-gem look
        for j in range(0, n, 2):
            self.c[m - 1 - 2 * n + j] = cols[1]

    def bone(self, p0, p1, r, col="bone", knob=1.55, tip="bone_l", sub=1, n=6):
        p0, p1 = Vector(p0), Vector(p1)
        t = (p1 - p0).normalized()
        ref = V(0, 0, 1) if abs(t.z) < 0.9 else V(1, 0, 0)
        s = (ref - t * ref.dot(t)).normalized()
        self.sweep([p0, p0.lerp(p1, .3), p0.lerp(p1, .7), p1], [r * 1.15, r * .85, r * .85, r * 1.15], col, n)
        for p in (p0, p1):
            for q in (-1, 1):
                self.ball(p + s * (q * r * 0.95), r * knob * 0.82, tip, sub)

    def cone(self, base, tip, r, col="bone_l", n=4):
        self.sweep([base, tip], [r, 0], col, n)

    # thick sheet from a grid of points (rows x cols); offset is a vector
    def sheet(self, grid, offs, front, back, edge):
        R, C = len(grid), len(grid[0])
        vs = [Vector(p) for row in grid for p in row]
        off = offs if callable(offs) else (lambda p: Vector(offs))
        vs += [p + off(p) for p in vs[:]]
        N = R * C
        fs, cs = [], []
        for i in range(R - 1):
            for j in range(C - 1):
                a, b, c, d = i * C + j, i * C + j + 1, (i + 1) * C + j + 1, (i + 1) * C + j
                fs += [(a, b, c, d), (d + N, c + N, b + N, a + N)]
                cs += [front(i, j) if callable(front) else front, back(i, j) if callable(back) else back]
        loop = ([(0, j) for j in range(C)] + [(i, C - 1) for i in range(1, R)]
                + [(R - 1, j) for j in range(C - 2, -1, -1)] + [(i, 0) for i in range(R - 2, 0, -1)])
        for k in range(len(loop)):
            a = loop[k][0] * C + loop[k][1]
            b = loop[(k + 1) % len(loop)][0] * C + loop[(k + 1) % len(loop)][1]
            fs.append((b, a, a + N, b + N))
            cs.append(edge)
        self.add(vs, fs, cs)

    def obj(self, name, mat, loc=(0, 0, 0)):
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(p) for p in self.v], [], self.f)
        me.materials.append(mat)
        uv = me.uv_layers.new(name="UVMap")
        for poly, c in zip(me.polygons, self.c):
            u = uv_of(c)
            for li in poly.loop_indices:
                uv.data[li].uv = u
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        dead = [f for f in bm.faces if f.calc_area() < 1e-6]
        bmesh.ops.delete(bm, geom=dead, context="FACES")
        for f in bm.faces:
            f.smooth = False
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new(name, me)
        o.location = loc
        bpy.context.scene.collection.objects.link(o)
        return o


# ---------------------------------------------------------------- shared: dino skull
def skull(b, M, horns=False, glow=None, jaw=True):
    """~1.9 wide, ~2.6 long, snout toward +Y."""
    keep = b.M
    b.M = keep @ M
    ph = math.pi / 8
    b.sweep([(0, -1.15, .35), (0, -.8, .38), (0, -.2, .42), (0, .35, .24), (0, 1.1, .12), (0, 1.45, .04)],
            [(.4, .32), (.86, .56), (1.0, .64), (.62, .47), (.54, .36), (.36, .22)],
            ["bone_d", "bone", "bone", "bone_l", "bone"], 8, phase=ph)
    for s in (-1, 1):
        d = V(.8 * s, .58, .1).normalized()
        p = V(.76 * s, .08, .42)
        b.rod(p - d * .2, p + d * .08, .44, .37, "bone_l", 7)          # socket rim
        b.rod(p, p + d * .1, .28, .27, "socket", 7)                    # dark socket
        if glow:
            b.rod(p, p + d * .16, .15, .10, glow, 6)
        b.sweep([(.86 * s, -.4, .66), (.82 * s, .12, .86), (.42 * s, .5, .58)],
                [.05, .16, .07], "bone_l", 5)                           # brow
        b.rod((.2 * s, 1.24, .22), (.24 * s, 1.36, .33), .09, .07, "socket", 5)   # nostril
        b.rod((.38 * s, .74, .16), (.585 * s, .76, .17), .19, .17, "socket", 3)  # fenestra
        for i, (x, y) in enumerate(((.5, .45), (.49, .72), (.47, .98), (.36, 1.22))):
            b.cone((x * s, y, -.1), (x * s * 1.02, y + .05, -.56 - .06 * (i % 2)), .13)
        if horns:
            b.sweep([(.6 * s, -.35, .7), (1.12 * s, -.3, 1.15), (1.38 * s, .05, 1.45), (1.36 * s, .5, 1.9)], [.3, .25, .16, 0], ["bone_d", "bone", "bone_l"], 6)
        if jaw:
            b.sweep([(.72 * s, -.75, .1), (.72 * s, -.45, -.62), (.5 * s, .5, -.98), (.14 * s, 1.12, -.98)],
                    [(.14, .3), (.14, .26), (.14, .17), (.2, .15)], ["bone_d", "bone", "bone_l"], 5)
            for x, y in ((.5, .35), (.42, .66), (.24, .98)):
                b.cone((x * s, y, -.9), (x * s, y + .04, -.5), .11)
    b.box((0, -.2, -.35), (1.1, 1.2, .8), "socket")                    # mouth interior
    b.M = keep


def place(loc, rot=(0, 0, 0), s=1.0):
    return Matrix.LocRotScale(Vector(loc), Euler([math.radians(a) for a in rot]), V(s, s, s))


# ---------------------------------------------------------------- handhelds
def wraps(b, z0, z1, count, r, c1, c2=None, n=6):
    h = (z1 - z0) / count
    for i in range(count):
        z = z0 + i * h
        b.rod((0, 0, z), (0, 0, z + h * .8), r, r * .93, c2 if c2 and i % 2 else c1, n)


def wooden_shovel():
    b = Build()
    b.sweep([(0, 0, -.7), (0, 0, .8), (0, 0, 2.05)], [.13, .12, .15], ["wood", "wood_l"], 6)
    b.rod((-.42, 0, -.78), (.42, 0, -.78), .14, .14, "wood_d", 6)
    wraps(b, -.3, .3, 3, .175, "leather")
    rows = [(1.72, .30, .10), (1.95, .62, .02), (2.55, .68, .0), (2.95, .52, .04), (3.22, .20, .12)]
    grid = [[(x * w, y0 + .20 * abs(x) ** 2, z) for x in (-1, -.42, .42, 1)] for z, w, y0 in rows]
    b.sheet(grid, (0, -.16, 0), lambda i, j: "wood_d" if i == 3 else "wood_l" if j == 1 else "wood",
            lambda i, j: "wood_d" if i == 3 else "wood", "wood_d")
    b.box((0, -.02, 1.98), (.26, .42, .62), "wood_l", top=(.6, .8))
    wraps(b, 1.38, 1.72, 2, .2, "rope")
    return b


def pick_head(b, z, half, w, h, cols, droop, tipw=0.0, sec=5):
    """Head along Y, crown at z, tips droop back toward the grip."""
    pts, rad = [], []
    for i in range(sec + 1):
        t = -1 + 2 * i / sec
        pts.append((0, t * half, z - droop * t * t))
        k = 1 - abs(t) ** 1.6
        rad.append((max(w * (0.25 + .75 * k), .01) if abs(t) < .999 else tipw, h * (.3 + .7 * k) if abs(t) < .999 else tipw))
    b.sweep(pts, rad, cols, square=True)


def stone_pick():
    b = Build()
    b.sweep([(0, 0, -.75), (.02, 0, .8), (0, 0, 3.05)], [.15, .125, .15], ["wood", "wood_l"], 6)
    b.rod((0, 0, -.88), (0, 0, -.7), .2, .2, "wood_d", 6)
    wraps(b, -.3, .3, 3, .18, "leather")
    pick_head(b, 2.62, 1.45, .25, .33, ["stone_l", "stone", "stone_l", "stone", "stone_d"], .62)
    b.rock((0, 0, 2.62), (.36, .42, .42), "stone", 1, .06, 3, None)
    b.box((0, .0, 2.62), (.78, .15, .95), "rope", rot=(38, 0, 0))
    b.box((0, .0, 2.62), (.80, .15, .95), "rope", rot=(-38, 0, 0))
    wraps(b, 1.95, 2.25, 2, .2, "rope")
    return b


def iron_pick():
    b = Build()
    b.sweep([(0, 0, -.8), (0, 0, .9), (0, 0, 3.05)], [.14, .125, .15], ["wood_d", "wood"], 8)
    b.rod((0, 0, -.95), (0, 0, -.72), .2, .22, "iron_d", 8)
    wraps(b, -.42, .42, 4, .185, "red", "red_d", 8)
    pick_head(b, 2.7, 1.62, .20, .27, ["iron_l", "iron", "iron_l", "iron_l", "iron", "iron_l"], .72, 0, 6)
    b.box((0, 0, 2.68), (.58, .62, .72), "iron_d", top=(.85, .85))
    b.box((0, 0, 2.68), (.68, .24, .5), "iron")
    b.rod((0, 0, 3.0), (0, 0, 3.18), .2, .13, "gold", 8)
    b.rod((0, 0, 2.1), (0, 0, 2.36), .19, .22, "iron_d", 8)
    for s in (-1, 1):
        b.rod((.3 * s, 0, 2.68), (.4 * s, 0, 2.68), .1, .07, "gold", 6)
    return b


def bone_drill():
    b = Build()
    b.sweep([(0, 0, -.75), (0, 0, 0), (0, 0, .75)], [.2, .15, .2], "bone", 7)
    for s in (-1, 1):
        b.ball((.17 * s, 0, -.85), .24, "bone_l")
    wraps(b, -.35, .35, 3, .21, "leather", None, 7)
    # housing
    b.sweep([(0, 0, .62), (0, 0, .85), (0, 0, 1.5), (0, 0, 1.75)], [.3, .5, .5, .36], ["gun", "teal", "gun"], 8)
    b.rod((0, 0, 1.08), (0, 0, 1.26), .55, .55, "gold", 8)
    for a in range(4):                                              # ribs gripping the motor
        g = math.radians(45 + 90 * a)
        c, s = math.cos(g), math.sin(g)
        b.sweep([(.26 * c, .26 * s, .58), (.62 * c, .62 * s, .95), (.6 * c, .6 * s, 1.45), (.3 * c, .3 * s, 1.85)],
                [.09, .12, .11, .05], "bone_l", 4)
    b.bone((.4, 0, 1.17), (1.0, 0, 1.17), .11)                      # side handle
    # bit
    b.rod((0, 0, 1.7), (0, 0, 1.92), .42, .42, "iron_d", 8)
    b.sweep([(0, 0, 1.9), (0, 0, 2.5), (0, 0, 3.3)], [.36, .25, 0], "bone", 7)
    N = 22
    pts, rad = [], []
    for i in range(N + 1):
        t = i / N
        r = .40 * (1 - t) + .02
        g = t * math.pi * 2 * 3
        pts.append((r * math.cos(g), r * math.sin(g), 1.98 + 1.2 * t))
        rad.append(.095 * (1 - t) + .02)
    b.sweep(pts, rad, "bone_d", 4)
    return b


def laser_excavator():
    b = Build()
    b.box((0, 0, 0), (.3, .38, 1.0), "gun")                         # grip section
    for z in (-.3, 0, .3):
        b.box((0, 0, z), (.36, .44, .14), "iron_d")
    b.sweep([(0, 0, -.95), (0, 0, -.8), (0, 0, -.45)], [.28, .36, .3], ["white_d", "white"], 8)  # butt
    b.rod((0, 0, -1.0), (0, 0, -.9), .2, .2, "cyan", 8)
    b.sweep([(0, 0, .42), (0, 0, .65), (0, 0, 1.55), (0, 0, 1.85)], [(.28, .3), (.44, .5), (.44, .5), (.26, .3)],
            ["white_d", "white", "blue"], 8, up=(0, 1, 0), phase=math.pi / 8)
    for s in (-1, 1):
        b.box((.42 * s, 0, 1.1), (.12, .4, .7), "blue", top=(1, .7))
        b.box((.48 * s, 0, 1.1), (.06, .16, .5), "cyan")
    b.rod((0, -.45, .75), (0, -.45, 1.5), .2, .2, "cyan", 8)        # energy cell
    b.rod((0, -.45, .66), (0, -.45, .8), .25, .25, "gun", 8)
    b.rod((0, -.45, 1.45), (0, -.45, 1.59), .25, .25, "gun", 8)
    b.rod((0, .5, 1.1), (0, .5, 1.55), .12, .1, "yellow", 6)        # front sight pod
    b.box((0, .44, 1.32), (.14, .22, .2), "gun")
    b.sweep([(0, 0, 1.8), (0, 0, 2.55)], [.18, .15], "gun", 8)      # barrel
    for z, r in ((1.95, .32), (2.17, .28), (2.39, .24)):
        b.rod((0, 0, z), (0, 0, z + .1), r, r, "cyan", 8)
    b.rod((0, 0, 2.5), (0, 0, 2.66), .26, .34, "white", 8)
    for a in range(3):                                              # emitter prongs
        g = math.radians(90 + 120 * a)
        c, s = math.cos(g), math.sin(g)
        b.sweep([(.26 * c, .26 * s, 2.58), (.46 * c, .46 * s, 2.85), (.2 * c, .2 * s, 3.22)], [.09, .1, 0], ["blue", "white"], 4)
    b.sweep([(0, 0, 2.6), (0, 0, 2.85), (0, 0, 3.2)], [.1, .2, 0], ["cyan", "cyan_l"], 6)
    return b


def cosmic_jackhammer():
    b = Build()
    b.rod((0, 0, -.6), (0, 0, .7), .15, .17, "gun", 8)
    wraps(b, -.3, .3, 3, .2, "purple_l", None, 8)
    b.rod((-.72, 0, -.68), (.72, 0, -.68), .13, .13, "purple_d", 6)  # T handle
    b.box((0, 0, -.68), (.4, .36, .34), "gold")
    for s in (-1, 1):
        b.rod((.5 * s, 0, -.68), (.86 * s, 0, -.68), .18, .16, "magenta", 6)
    b.sweep([(0, 0, .5), (0, 0, .75), (0, 0, 1.75), (0, 0, 2.05)], [.3, .56, .5, .3],
            ["purple_d", "purple", "purple_d"], 8, phase=math.pi / 8)
    for z, r in ((.72, .61), (1.64, .56)):
        b.rod((0, 0, z), (0, 0, z + .14), r, r, "gold", 8, phase=math.pi / 8)
    for s in (-1, 1):                                               # star badges front/back
        pts = []
        for i in range(10):
            r = .34 if i % 2 == 0 else .15
            g = math.pi / 2 + i * math.pi / 5
            pts.append((r * math.cos(g), 1.25 + r * math.sin(g)))
        vs = [(x, s * .44, z) for x, z in pts] + [(x, s * .56, z) for x, z in pts] + [(0, s * .64, 1.25)]
        fs = [(i, (i + 1) % 10, (i + 1) % 10 + 10, i + 10) for i in range(10)]
        fs += [(i + 10, (i + 1) % 10 + 10, 20) for i in range(10)]
        b.add(vs, fs + [tuple(range(9, -1, -1))], ["gold_d"] * 10 + ["yellow", "gold"] * 5 + ["gold_d"])
        b.sweep([(.5 * s, 0, .95), (.74 * s, 0, 1.2), (.5 * s, 0, 1.5)], [.1, .13, .1], "cyan", 5)  # coolant loops
    for z, r in ((2.0, .3), (2.16, .27), (2.32, .24)):
        b.rod((0, 0, z), (0, 0, z + .1), r, r, "gold", 8)
    b.rod((0, 0, 1.95), (0, 0, 2.5), .17, .17, "gun", 8)
    b.sweep([(0, 0, 2.4), (0, 0, 2.62), (0, 0, 3.3)], [(.18, .18), (.34, .28), (0, 0)], ["magenta", "pink_l"], 6)
    for a in range(3):
        g = math.radians(30 + 120 * a)
        c, s = math.cos(g), math.sin(g)
        b.sweep([(.2 * c, .2 * s, 2.42), (.42 * c, .42 * s, 2.62), (.46 * c, .46 * s, 2.95)], [.08, .1, 0], "cyan", 4)
    return b


def bone_club():
    b = Build()
    b.sweep([(0, 0, -.8), (0, 0, 0), (0, 0, 1.2), (0, 0, 2.2), (0, 0, 2.7)], [.22, .17, .22, .34, .42],
            ["bone_d", "bone", "bone", "bone"], 8)
    for s in (-1, 1):
        b.ball((.16 * s, 0, -.82), .26, "bone_l")
        b.ball((.34 * s, 0, 2.78), .5, lambda n, c: "bone_l" if n.z > -.2 else "bone", 2, .03, 5)
    wraps(b, -.42, .42, 4, .225, "leather", "red_d", 8)
    b.sweep([(.0, .0, 1.45), (0, 0, 1.62)], [.30, .32], "rope", 8)
    for i in range(6):                                              # raptor-tooth studs
        g = math.radians(60 * i + 30)
        z = 2.02 if i % 2 else 2.3
        c, s = math.cos(g), math.sin(g)
        b.cone((.24 * c, .24 * s, z), (.72 * c, .72 * s, z + .16), .13, "iron_l", 5)
    return b


# ---------------------------------------------------------------- nodes
def pebbles(b, items, pal):
    for i, (x, y, r) in enumerate(items):
        b.rock((x, y, r * .45), (r, r * .9, r * .8), pal, 1, .12, 40 + i, 0)


def node_fossil_a():
    b = Build()
    b.rock((0, -.75, 1.3), (2.15, 1.65, 1.85), "dirt", 2, .07, 11, 0)
    b.rock((1.55, -.3, .5), (.95, 1.0, .85), "dirt", 2, .1, 4, 0)
    skull(b, place((-.05, 1.12, 1.6), (4, 0, -6), 1.02))
    b.bone((-1.0, -.4, 2.2), (-1.95, -.2, 3.0), .17)
    pebbles(b, [(-1.9, .95, .5), (1.55, 1.25, .42)], "dirt")
    return b


def node_fossil_b():
    b = Build()
    b.rock((-.3, -.6, .95), (2.1, 1.5, 1.55), "stone", 2, .1, 21, 0)
    b.rock((1.5, .2, .55), (1.0, 1.1, .95), "stone", 2, .12, 8, 0)
    b.rock((-1.7, .5, .4), (.85, .8, .75), "stone", 2, .12, 9, 0)
    # ribcage hugging the boulder: spine along the crest, ribs curving down the front
    def on(x, deg, lift):
        k = math.sqrt(1 - ((x + .3) / 2.2) ** 2) * lift
        g = math.radians(deg)
        return V(x, -.6 + 1.55 * k * math.sin(g), .95 + 1.6 * k * math.cos(g))
    b.sweep([on(x, -4, 1.02) for x in (-1.85, -1.3, -.8, -.3, .2, .7, 1.25)], [.08, .17, .2, .21, .2, .17, .08], "bone", 6)
    for i, x in enumerate((-1.3, -.8, -.3, .2, .7)):
        p = on(x, -6, 1.12)
        b.box(p, (.17, .3, .3), "bone_l", top=(.6, .5))
        b.sweep([on(x, d, l) for d, l in ((0, 1.02), (28, 1.13), (55, 1.15), (80, 1.1), (100, .92))],
                [.1, .13, .14, .12, .05], ["bone", "bone_l", "bone_l", "bone"], 5)
    b.bone((1.35, .5, .9), (2.05, 1.35, 1.75), .17)
    pebbles(b, [(.9, 1.45, .4), (-.6, 1.6, .3)], "stone")
    b.box((-1.3, -.9, 1.95), (.9, .8, .18), "moss", rot=(12, -28, 10), top=(.7, .7))
    return b


AMB = [("amber", "orange", "amber_l"), ("amber_d", "orange", "amber"), ("amber_l", "amber", "amber_y")]


def node_amber_a():
    b = Build()
    b.rock((0, 0, .3), (2.15, 1.95, .75), "dirt", 2, .1, 31, 0)
    spec = [((0, -.1), (.05, .02, 1), 4.0, .72), ((.75, .1), (.45, .1, 1), 2.9, .5), ((-.8, .05), (-.5, .1, 1), 3.1, .52),
            ((.2, .85), (.18, .6, 1), 2.1, .42), ((-.35, -.8), (-.15, -.5, 1), 2.4, .45), ((1.25, .55), (.9, .4, 1), 1.7, .32),
            ((-1.2, .7), (-.7, .6, 1), 1.6, .32), ((.95, -.75), (.6, -.6, 1), 1.9, .36)]
    for i, ((x, y), d, L, r) in enumerate(spec):
        b.crystal((x, y, .25), d, L, r, AMB[i % 3], 6, phase=i * .3)
    pebbles(b, [(-1.6, 1.3, .4), (1.75, 1.2, .35), (.5, 1.75, .3)], "dirt")
    return b


def node_amber_b():
    """Cracked-open geode: rock shell cupping crystals, open toward the front."""
    b = Build()
    c = V(0, .1, 1.15)
    rnd = random.Random(7)
    R, C = 6, 10
    grid = []
    for i in range(R):
        ph = math.radians(-48 + 27 * i)          # elevation, over the back and top
        row = []
        for j in range(C):
            t = -1 + 2 * j / (C - 1)
            th = math.radians(-90 + 118 * t)     # azimuth centred on the back
            rr = 1 + rnd.uniform(-.05, .05) * (1 if i < R - 2 else .3 if i < R - 1 else 0)
            row.append(V(2.3 * rr * math.cos(ph) * math.cos(th), 1.95 * rr * math.cos(ph) * math.sin(th), 1.95 * rr * math.sin(ph)) + c)
        grid.append(row)
    for row in grid:
        for p in row:
            p.z = max(p.z, 0)
    b.sheet(grid, lambda p: (c - p) * .16, lambda i, j: "stone_l" if i >= 3 else "stone_d" if i == 0 else "stone",
            lambda i, j: "amber_d" if (i + j) % 2 else "amber", "white_d")
    b.rock((0, .15, .15), (2.05, 1.65, .5), "stone", 2, .08, 5, 0)
    spec = [((0, -.35), (0, .5, 1), 2.5, .5), ((-.75, -.1), (-.45, .7, 1), 2.0, .42), ((.8, -.1), (.5, .7, 1), 2.1, .42),
            ((.3, .55), (.2, 1.1, 1), 1.7, .36), ((-.45, .6), (-.3, 1.1, 1), 1.5, .33), ((1.2, .55), (.9, .9, 1), 1.3, .28),
            ((-1.25, .5), (-.9, .8, 1), 1.35, .28)]
    for i, ((x, y), d, L, r) in enumerate(spec):
        b.crystal((x, y, .35), d, L, r, AMB[i % 3], 6, phase=i * .4)
    pebbles(b, [(-1.7, 1.5, .4), (1.75, 1.45, .35)], "stone")
    b.crystal((.2, 1.75, .19), (1, .25, .22), .95, .2, AMB[0], 5)
    return b


# ---------------------------------------------------------------- loot
def loot_fossil():
    b = Build()
    b.rock((0, -.1, -.1), (.95, .75, .8), "dirt", 2, .1, 14, None)
    b.bone((-.85, -.05, -.62), (.85, -.05, .72), .17, sub=2)
    # ammonite on the front face
    pts, rad = [], []
    N = 20
    for i in range(N + 1):
        t = i / N
        g = t * math.pi * 2 * 1.75 + .6
        r = .07 + .44 * t ** 1.1
        pts.append((r * math.cos(g), .66 + .05 * (1 - t), -.02 + r * math.sin(g)))
        rad.append((.05 + .12 * t, .06 + .15 * t))
    b.sweep(pts, rad, ["bone_l", "bone_d"], 5, up=(0, 1, 0))
    b.rod((0, .4, -.02), (0, .64, -.02), .6, .52, "dirt_d", 8)
    return b


def loot_amber():
    b = Build()
    F = .52

    def cut(q):
        q.y = max(-F, min(F, q.y))
        return q

    def col(n, c):
        if abs(n.y) > .97:
            return "amber_y"
        return "amber_l" if n.z > .45 else "amber_d" if n.z < -.35 else "amber"
    b.ball((0, 0, 0), (1.12, 1.0, 1.25), col, 2, .05, 3, None, cut)
    for s in (-1, 1):                                               # same bug visible from both faces
        y = F * s
        b.ball((0, y, -.22), (.21, .14, .36), "bug", 1)
        b.ball((0, y, .16), (.17, .13, .17), "bug_l", 1)
        b.ball((0, y, .4), (.13, .11, .12), "bug", 1)
        for q in (-1, 1):
            b.box((.27 * q, y + .05 * s, -.12), (.2, .05, .56), "wing", rot=(0, 32 * -q, 0), top=(.6, 1))
            for z0, z1, z2 in ((.24, .42, .58), (.12, .1, -.04), (.02, -.3, -.58)):
                k = .44 if z0 != .12 else .52
                b.sweep([(.1 * q, y, z0), (k * q, y + .08 * s, z1), ((k + .1) * q, y, z2)], [.04, .04, .025], "bug", 3)
            b.sweep([(.05 * q, y, .46), (.14 * q, y + .06 * s, .68), (.26 * q, y, .76)], [.028, .025, .015], "bug", 3)
    return b


# ---------------------------------------------------------------- traps
def bear_trap(mat):
    HZ, R = .32, 1.55
    base = Build()
    base.box((0, 0, .1), (.55, 3.7, .2), "iron_d")
    base.box((0, 0, .1), (2.3, .5, .2), "iron_d")
    base.rod((0, 0, .15), (0, 0, .34), .72, .66, "red", 8)
    base.rod((0, 0, .3), (0, 0, .39), .42, .38, "yellow", 8)
    for s in (-1, 1):
        base.box((0, 1.72 * s, .32), (.62, .16, .5), "gun")
        base.rod((0, 1.42 * s, HZ), (0, 1.98 * s, HZ), .13, .13, "gold", 6)
        base.sweep([(0, 1.75 * s, .12), (0, 2.1 * s, .5), (0, 1.8 * s, .72)], [(.3, .07), (.34, .07), (.2, .06)], "iron", square=True)
    root = bpy.data.objects.new("BearTrap", None)
    bpy.context.scene.collection.objects.link(root)
    obs = [root, base.obj("Base", mat)]
    # Jaws hinge about the Y axis through the trap centre; modelled in the open pose.
    for name, s in (("JawL", -1), ("JawR", 1)):
        j = Build()
        j.M = Matrix.Rotation(math.radians(-14 * s), 4, "Y")
        pts = [(1.72 * math.sin(g) * s, -R * math.cos(g), 0) for g in [math.pi * i / 8 for i in range(9)]]
        j.sweep(pts, [(.14, .11)] * 9, ["iron", "iron_l"], square=True)
        for i in range(1, 8):
            g = math.pi * i / 8
            x, y = 1.72 * math.sin(g) * s, -R * math.cos(g)
            j.cone((x, y, .06), (x * .93, y * .93, .62), .17, "iron_l", 4)
        obs.append(j.obj(name, mat, (0, 0, HZ)))
    for o in obs[1:]:
        o.parent = root
    return obs


def tar_trap():
    b = Build()
    N = 16

    def ring(r, z, seed, amp):
        rnd = random.Random(seed)
        return [V(r * k * math.cos(2 * math.pi * i / N), .92 * r * k * math.sin(2 * math.pi * i / N), z)
                for i in range(N) for k in [1 + amp * math.sin(3 * 2 * math.pi * i / N + 1) + rnd.uniform(-.06, .06)]]
    r0, r1, r2 = ring(1.98, 0, 2, .09), ring(1.84, .15, 2, .09), ring(1.35, .17, 2, .12)
    vs = r0 + r1 + r2
    fs, cs = [], []
    for i in range(N):
        q = (i + 1) % N
        fs += [(i, q, q + N, i + N), (i + N, q + N, q + 2 * N, i + 2 * N)]
        cs += ["tar_l", "tar_d"]
    b.add(vs, fs + [tuple(range(2 * N, 3 * N)), tuple(range(N - 1, -1, -1))], cs + ["tar", "tar_d"])
    for x, y, r in ((.55, .45, .42), (-.75, .1, .33), (-.15, -.75, .36), (.95, -.5, .22), (-.35, .85, .2), (-1.15, -.6, .17), (1.25, .35, .15)):
        b.ball((x, y, .13), (r, r, r * 1.15), lambda n, c: "tar_l" if n.z > .3 else "purple_d", 2 if r > .3 else 1, 0, 0, .1)
        d = V(.35, .5, .78).normalized()
        b.ball(V(x, y, .13) + d * r * .95, r * .2, "tar_h", 1)      # shiny glint
    pts = [(.33 * math.cos(g) + .2, .33 * math.sin(g) - .12, .19) for g in [2 * math.pi * i / 8 for i in range(9)]]
    b.sweep(pts, [.06] * 9, "tar_l", 4)                             # popped bubble ring
    b.sweep([(-1.1, .72, .1), (-1.22, .8, .55), (-1.3, .85, .8)], [.09, .08, .1], "bone", 6)
    for s in (-1, 1):
        b.ball((-1.31 + .1 * s, .86, .85), .13, "bone_l", 1)
    return b


# ---------------------------------------------------------------- boss
def boss():
    b = Build()
    ctr, rad = V(0, 0, 8.3), V(11.2, 10.0, 9.6)
    rnd = random.Random(1234)
    dirs, faces = ico(3)
    noise = [1 + rnd.uniform(-.035, .035) for _ in dirs]
    seeds = []
    K = 22
    for i in range(K):                                              # fibonacci sphere, jittered
        z = 1 - 2 * (i + .5) / K
        g = i * 2.399963
        r = math.sqrt(1 - z * z)
        seeds.append(V(r * math.cos(g) + rnd.uniform(-.2, .2), r * math.sin(g) + rnd.uniform(-.2, .2), z + rnd.uniform(-.15, .15)).normalized())
    look = V(0, 1, -.08).normalized()

    def pos(d, k):
        return ctr + V(d.x * rad.x, d.y * rad.y, d.z * rad.z) * k
    cells = {}
    for f in faces:
        c = (dirs[f[0]] + dirs[f[1]] + dirs[f[2]]).normalized()
        if c.dot(look) > .80 or c.z < -.97:
            continue
        cells.setdefault(max(range(K), key=lambda i: seeds[i].dot(c)), []).append(f)
    for ci, fl in sorted(cells.items()):
        ids = sorted({i for f in fl for i in f})
        lift = 1 + rnd.uniform(-.03, .06)
        outer = {i: pos(dirs[i], noise[i] * lift) for i in ids}
        mid = sum(outer.values(), Vector()) / len(ids)
        vs, idx = [], {}
        for i in ids:                                               # shrink plate so lava shows in the gaps
            p = outer[i]
            e = mid - p
            p = p + e.normalized() * min(.42, e.length * .4) if e.length > 1e-6 else p
            q = ctr + (p - ctr) * .80
            p.z, q.z = max(p.z, 0), max(q.z, 0)
            idx[i] = len(vs)
            vs += [p, q]
        edges = {}
        for f in fl:
            for a, c in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])):
                edges[(a, c)] = 1
        fs, cs = [], []
        for f in fl:
            fs.append(tuple(idx[i] for i in f))
            n = newell([vs[idx[i]] - ctr for i in f]).normalized()
            cs.append("met_l" if n.z > .55 or rnd.random() < .12 else "met_d" if n.z < -.15 or rnd.random() < .15 else "met")
        for a, c in edges:
            if (c, a) not in edges:
                fs.append((idx[c], idx[a], idx[a] + 1, idx[c] + 1))
                cs.append("lava_d")
        # outer faces are already outward; append unmodified (open underside sits inside the core)
        o = len(b.v)
        b.v += vs
        b.f += [tuple(i + o for i in f) for f in fs]
        b.c += cs
    b.ball(ctr, tuple(rad * .89), lambda n, c: "lava_l" if c.y > 5 or c.z > 13 else "lava", 3, 0, 0, .05)
    skull(b, place((0, 8.6, 7.6), (4, 0, 0), 5.3), horns=True, glow="lava_l")
    # broken crust + bones scattered at the base
    for i, (x, y, r) in enumerate(((-9.6, 6.5, 2.3), (9.8, 5.6, 2.5), (-6.4, 10.6, 1.5), (6.9, 10.4, 1.3), (-10.6, -3.5, 1.7), (10.4, -4.5, 1.9), (3.0, -10.2, 1.8))):
        b.rock((x, y, r * .4), (r, r * .85, r * .9), "met", 2 if r > 2 else 1, .1, 60 + i, 0)
    b.bone((-8.4, 9.6, 1.3), (-3.2, 12.6, 1.35), .6)
    b.bone((-3.6, -2.0, 16.2), (-6.0, -2.6, 20.0), .62)
    for s in (-1, 1):                                               # giant ribs gripping the crust
        for el, L in ((34, 1.0), (4, .95), (-22, .85)):
            pts = []
            for k in range(6):
                az = math.radians(-38 + 98 * L * k / 5)             # from behind the flank toward the skull
                e2 = math.radians(el + 7 * math.sin(math.pi * k / 5))
                d = V(s * math.cos(az) * math.cos(e2), math.sin(az) * math.cos(e2), math.sin(e2))
                pts.append(pos(d, (.93, 1.07, 1.1, 1.1, 1.08, .97)[k]))
            b.sweep(pts, [.45, .75, .8, .7, .5, .1], ["bone_d", "bone", "bone", "bone_l", "bone_l"], 5)
    return b


# ---------------------------------------------------------------- export + preview
SINGLE = [
    ("Tool_WoodenShovel", wooden_shovel), ("Tool_StonePick", stone_pick), ("Tool_IronPick", iron_pick),
    ("Tool_BoneDrill", bone_drill), ("Tool_LaserExcavator", laser_excavator),
    ("Tool_CosmicJackhammer", cosmic_jackhammer), ("BoneClub", bone_club),
    ("Node_Fossil_A", node_fossil_a), ("Node_Fossil_B", node_fossil_b),
    ("Node_Amber_A", node_amber_a), ("Node_Amber_B", node_amber_b),
    ("Loot_Fossil", loot_fossil), ("Loot_Amber", loot_amber),
    ("TarTrap", tar_trap), ("Boss_MeteorFossil", boss),
]


def bounds(obs):
    ps = [o.matrix_world @ v.co for o in obs if o.type == "MESH" for v in o.data.vertices]
    return (Vector([min(p[i] for p in ps) for i in range(3)]), Vector([max(p[i] for p in ps) for i in range(3)]))


def export(name, obs):
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    path = os.path.join(OUT, name)
    bpy.ops.export_scene.gltf(filepath=path + ".glb", export_format="GLB", use_selection=True, export_yup=True,
                              export_animations=False)
    bpy.ops.export_scene.fbx(filepath=path + ".fbx", use_selection=True, object_types={"MESH", "EMPTY"},
                             apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
                             bake_space_transform=True, mesh_smooth_type="FACE", bake_anim=False,
                             path_mode="COPY", embed_textures=True)


def preview(assets):
    sc = bpy.context.scene
    cols = 4
    cell = 5.0
    elev = math.radians(22)
    fwd = V(0, -math.cos(elev), -math.sin(elev))                    # camera sits on the +Y side
    right = V(-1, 0, 0)
    up = right.cross(fwd)
    rows = math.ceil(len(assets) / cols)
    txt = bpy.data.materials.new("Label")
    txt.use_nodes = True
    next(n for n in txt.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (.02, .02, .05, 1)
    for i, (name, obs) in enumerate(assets):
        lo, hi = bounds(obs)
        c = (lo + hi) / 2
        dim = hi - lo
        tool = name.startswith("Tool") or name == "BoneClub"
        s = 4.1 / max(dim.z * 1.02, dim.x * (.75 if tool else 1.12), dim.y * (.8 if tool else 1.0))
        yaw = {"Tool_StonePick": 62, "Tool_IronPick": 62}.get(name, 0 if name in ("Loot_Amber",) else 28)
        at = right * ((i % cols - (cols - 1) / 2) * cell) + up * (((rows - 1) / 2 - i // cols) * cell)
        M = Matrix.Translation(at) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Scale(s, 4) @ Matrix.Translation(-c)
        obs[0].matrix_world = M
        cu = bpy.data.curves.new("t", "FONT")
        cu.body = name
        cu.size = .34
        cu.align_x = "CENTER"
        cu.materials.append(txt)
        t = bpy.data.objects.new("t", cu)
        rot = Matrix((right, up, -fwd)).transposed()
        t.matrix_world = Matrix.Translation(at - up * 2.42 - fwd * 4) @ rot.to_4x4()
        t.visible_shadow = False
        sc.collection.objects.link(t)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = max(cols, rows) * cell
    cam.matrix_world = Matrix.Translation(-fwd * 60) @ Matrix((right, up, -fwd)).transposed().to_4x4()
    sc.collection.objects.link(cam)
    sc.camera = cam
    for e, rot in ((3.4, (-48, 0, -35)), (1.1, (-60, 0, 60))):
        l = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
        l.data.energy = e
        l.rotation_euler = [math.radians(a) for a in rot]
        sc.collection.objects.link(l)
    w = bpy.data.worlds.new("w")
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (.42, .62, .75, 1)
    bg.inputs[1].default_value = .8
    sc.world = w
    ids = [e.identifier for e in sc.render.bl_rna.properties["engine"].enum_items]
    sc.render.engine = next((e for e in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT") if e in ids), sc.render.engine)
    sc.view_settings.view_transform = "Standard"
    sc.render.resolution_x = 1600
    sc.render.resolution_y = int(1600 * rows / cols)
    sc.render.filepath = os.path.join(OUT, "preview_tools_nodes.png")
    sc.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)


def main():
    os.makedirs(OUT, exist_ok=True)
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    mat = make_material()
    assets = [(n, [fn().obj(n, mat)]) for n, fn in SINGLE]
    assets.insert(13, ("BearTrap", bear_trap(mat)))
    bpy.context.view_layer.update()
    for name, obs in assets:
        tris = sum(len(o.data.polygons) for o in obs if o.type == "MESH")
        lo, hi = bounds(obs)
        d = hi - lo
        limit = 3000 if name.startswith("Boss") else 800
        print(f"ASSET {name:24s} tris={tris:5d} dim=({d.x:.2f},{d.y:.2f},{d.z:.2f}) min=({lo.x:.2f},{lo.y:.2f},{lo.z:.2f})"
              + ("" if tris < limit else "  OVER BUDGET"))
        export(name, obs)
    preview(assets)


main()
