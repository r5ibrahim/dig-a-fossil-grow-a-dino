"""Builds every dino and egg for "Dig a Fossil and Grow a Dino".

Run headless:
  blender --background --factory-startup --python tools/blender/dinos_eggs.py
Optional, after `--`:
  --inspect DIR   also render large check views into DIR
  --no-export     render only

1 unit = 1 stud, Z up, models face +Y, feet at z=0, left side is -X.
Every part mesh has its origin at its joint; all parts are direct children of
one empty named after the file. Colour comes from one embedded palette PNG.

Dino limbs are split by colour role so the game can recolour each species:
"Body" (main), "Body_dark", "Body_light", "Body_accent" and "Body_accentlight"
are untextured; "Body_detail" (eyes, teeth, claws, belly) keeps the palette.
"""
import bpy
import bmesh
import math
import os
import random
import sys
import tempfile
from mathutils import Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "assets", "models")
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
INSPECT = ARGS[ARGS.index("--inspect") + 1] if "--inspect" in ARGS else None
EXPORT = "--no-export" not in ARGS

X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
PI = math.pi

# --------------------------------------------------------------- palette
PALETTE = {
    "white": "FFFFFF", "black": "1B1A26", "cream": "FFEFC2", "bone": "FFF6DC",
    "mouth": "E0486A", "tongue": "FF7F96", "claw": "4A4358", "gold": "FFC629",
    "gold_d": "E08E12", "gold_l": "FFE680",
    "teal": "1FC7B0", "teal_d": "0E8F92", "teal_l": "7BEBD2",
    "orange": "FF8A24", "orange_d": "DE5B12", "orange_l": "FFB95A",
    "blue": "3C8DFF", "blue_d": "2460D6", "blue_l": "8CC8FF",
    "yellow": "FFD93B", "green": "57CC3F", "green_d": "2E9C3A", "green_l": "A6EC62",
    "red": "F0413E", "red_d": "B0243C", "red_l": "FF7A62",
    "navy": "2F4FA8", "navy_d": "20347A", "navy_l": "5F86E0",
    "pink": "FF6FB5", "pink_d": "D9408F", "pink_l": "FFB3DA",
    "purple": "9A55F2", "purple_d": "6430C4", "purple_l": "CBA0FF",
    "void": "2C1B57", "void_d": "190F38", "void_l": "4B2F8F",
    "cyan": "3FE6FF", "cyan_l": "B8F8FF", "cyan_d": "18A9DC",
    "ice": "BDEBFF", "ice_d": "7CC9F5", "snow": "F2FCFF",
    "stone": "9DA3B0", "stone_d": "747A8A", "stone_l": "C3C8D2",
    "moss": "6FB53A", "moss_d": "4A8A2C", "bark": "8A5A34",
    "amber": "FFA51F", "amber_d": "E0710F", "amber_l": "FFD061",
    "rock": "43303A", "rock_d": "2B1F2A", "lava": "FF5A1F", "lava_l": "FFC93A",
    "obs": "2A2540", "obs_l": "54488A", "obs_d": "171426",
    "pearl": "FBF3FF", "pearl_d": "E2D3FA",
}
NAMES = list(PALETTE)
GRID, PX = 8, 8

# Palette colours the game replaces with a species' own; everything else is detail.
ROLES = {
    "Dino_Raptor": {"main": ["teal"], "dark": ["teal_d"], "accent": ["orange"], "accentlight": ["yellow"]},
    "Dino_Trike": {"main": ["blue"], "dark": ["blue_d"], "accent": ["orange"], "accentlight": ["yellow"]},
    "Dino_Stego": {"main": ["green"], "dark": ["green_d"], "accent": ["orange"], "accentlight": ["yellow"]},
    "Dino_Spino": {"main": ["navy"], "dark": ["navy_d"], "accent": ["red", "red_d"], "accentlight": ["orange"]},
    "Dino_TRex": {"main": ["red"], "dark": ["red_d"], "accent": ["orange"]},
    "Dino_Ptero": {"main": ["pink"], "dark": ["pink_d"], "light": ["purple_l"], "accent": ["orange", "purple"],
                   "accentlight": ["yellow", "orange_l"]},
    "Dino_Titan": {"main": ["purple"], "dark": ["purple_d", "void_l"], "accent": ["cyan", "pink"],
                   "accentlight": ["cyan_l", "pink_l"]},
}
assert len(NAMES) <= GRID * GRID


def make_material():
    size = GRID * PX
    img = bpy.data.images.new("DinoEggPalette", size, size, alpha=False)
    buf = [1.0] * (size * size * 4)
    for y in range(size):
        for x in range(size):
            i = (y // PX) * GRID + x // PX
            h = PALETTE[NAMES[i]] if i < len(NAMES) else "FFFFFF"
            o = (y * size + x) * 4
            for c in range(3):
                buf[o + c] = int(h[c * 2:c * 2 + 2], 16) / 255
    img.pixels[:] = buf
    # The FBX exporter embeds from disk, so the PNG has to exist while we run.
    img.filepath_raw = os.path.join(tempfile.mkdtemp(), "DinoEggPalette.png")
    img.file_format = "PNG"
    img.save()
    mat = bpy.data.materials.new("DinoEggPalette")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image, tex.interpolation = img, "Closest"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.85
    bsdf.inputs["Metallic"].default_value = 0.0
    return mat


def role_material(dino, role):
    """Plain colour, no texture, so the game's own part colour shows."""
    mat = bpy.data.materials.new(f"{dino}_{role}")
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    h = PALETTE[ROLES[dino][role][0]]
    srgb = [int(h[c * 2:c * 2 + 2], 16) / 255 for c in range(3)]
    bsdf.inputs["Base Color"].default_value = (*[c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in srgb], 1)
    bsdf.inputs["Roughness"].default_value = 0.85
    bsdf.inputs["Metallic"].default_value = 0.0
    return mat


# --------------------------------------------------------------- part builder
class Part:
    """Closed low-poly shapes in model space. A colour is a palette name or
    f(centre, normal, ring, segment) -> name."""

    def __init__(self, name, joint=(0, 0, 0)):
        self.name, self.joint = name, Vector(joint)
        self.v, self.f, self.c = [], [], []

    def add(self, verts, faces, col, tags=None):
        o = len(self.v)
        self.v += [Vector(p) for p in verts]
        for n, f in enumerate(faces):
            self.f.append([o + i for i in f])
            self.c.append((col, *(tags[n] if tags else (n, 0))))

    def to_meshes(self, scale, shift, mat, mesh_name, role_mats=None, role_of=None):
        """Returns [(name, mesh)], one per colour role, and the joint position."""
        bm = bmesh.new()
        lay = bm.faces.layers.int.new("swatch")
        vs = [bm.verts.new(p) for p in self.v]
        for n, f in enumerate(self.f):
            bm.faces.new([vs[i] for i in f])[lay] = n
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.normal_update()
        for f in bm.faces:
            col, k, i = self.c[f[lay]]
            if callable(col):
                col = col(f.calc_center_median(), f.normal, k, i)
            f[lay] = NAMES.index(col)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        j = self.joint * scale + shift
        for v in bm.verts:
            v.co = v.co * scale + shift - j
        uv = bm.loops.layers.uv.new("UVMap")
        for f in bm.faces:
            f.smooth = False
            cx, cy = f[lay] % GRID + .5, f[lay] // GRID + .5
            for n, l in enumerate(f.loops):
                a = 2 * PI * n / 3
                l[uv].uv = ((cx + .2 * math.cos(a)) / GRID, (cy + .2 * math.sin(a)) / GRID)
        role_of = role_of or {}
        found = {role_of.get(NAMES[f[lay]], "detail" if role_mats else "main") for f in bm.faces}
        out = []
        for role in sorted(found):
            piece = bm.copy()
            tag = piece.faces.layers.int["swatch"]
            drop = [f for f in piece.faces if role_of.get(NAMES[f[tag]], "detail" if role_mats else "main") != role]
            bmesh.ops.delete(piece, geom=drop, context="FACES")
            piece.faces.layers.int.remove(piece.faces.layers.int["swatch"])
            name = mesh_name if role == "main" else f"{mesh_name}_{role}"
            me = bpy.data.meshes.new(name)
            piece.to_mesh(me)
            piece.free()
            me.materials.append(role_mats[role] if role_mats and role in role_mats else mat)
            out.append((name, me))
        bm.free()
        return out, j


def sgnpow(a, e):
    return math.copysign(abs(a) ** e, a)


def loft(p, pts, col, n=8, sq=2.3, hi=1.0, lo=1.0, cap=(.35, .35), ref=X):
    """Tube through (x, y, z, half width, half height) rings."""
    C = [Vector(q[:3]) for q in pts]
    verts, m = [], len(pts)
    for k, q in enumerate(pts):
        t = (C[min(k + 1, m - 1)] - C[max(k - 1, 0)]).normalized()
        r = ref if abs(ref.dot(t)) < .95 else (Y if ref != Y else X)
        side = (r - t * r.dot(t)).normalized()
        up = side.cross(t)
        for i in range(n):
            a = 2 * PI * (i + .5) / n - PI / 2
            sx, sz = sgnpow(math.cos(a), 2 / sq), sgnpow(math.sin(a), 2 / sq)
            verts.append(C[k] + side * sx * q[3] + up * sz * q[4] * (hi if sz > 0 else lo))
    faces, tags = [], []
    for k in range(m - 1):
        for i in range(n):
            j = (i + 1) % n
            faces.append((k * n + i, k * n + j, k * n + n + j, k * n + n + i))
            tags.append((k, i))
    for end, k, inner in ((0, 0, 1), (1, m - 1, m - 2)):
        d = (C[k] - C[inner]).normalized()
        verts.append(C[k] + d * cap[end] * min(pts[k][3], pts[k][4]))
        for i in range(n):
            faces.append((k * n + i, k * n + (i + 1) % n, len(verts) - 1))
            tags.append((k, i))
    p.add(verts, faces, col, tags)


def horn(p, pts, r, col, n=5, flat=1.0):
    """Tapering spike: rings at every point but the last, which is the tip."""
    C = [Vector(q) for q in pts]
    m = len(C) - 1
    verts, faces, tags = [], [], []
    for k in range(m):
        t = (C[k + 1] - C[max(k - 1, 0)]).normalized()
        ref = X if abs(t.x) < .9 else Y
        side = (ref - t * ref.dot(t)).normalized()
        up = side.cross(t)
        rr = r * (1 - k / m) ** .8
        for i in range(n):
            a = 2 * PI * (i + .5) / n
            verts.append(C[k] + side * math.cos(a) * rr * flat + up * math.sin(a) * rr)
    verts.append(C[-1])
    for k in range(m):
        for i in range(n):
            j = (i + 1) % n
            if k < m - 1:
                faces.append((k * n + i, k * n + j, k * n + n + j, k * n + n + i))
            else:
                faces.append((k * n + i, k * n + j, m * n))
            tags.append((k, i))
    faces.append(tuple(range(n)))
    tags.append((0, 0))
    p.add(verts, faces, col, tags)


def ell(p, c, r, col, seg=8, rings=4, axis=Z):
    """Ellipsoid; r = (across, across, along axis)."""
    q = Vector(axis).to_track_quat("Z", "Y")
    c = Vector(c)
    verts = [c + q @ Vector((0, 0, -r[2]))]
    for k in range(1, rings):
        a = PI * k / rings
        for i in range(seg):
            b = 2 * PI * (i + .5) / seg
            verts.append(c + q @ Vector((r[0] * math.sin(a) * math.cos(b),
                                         r[1] * math.sin(a) * math.sin(b), -r[2] * math.cos(a))))
    verts.append(c + q @ Vector((0, 0, r[2])))
    faces, tags = [], []
    for i in range(seg):
        j = (i + 1) % seg
        faces.append((0, 1 + j, 1 + i))
        tags.append((0, i))
        for k in range(rings - 2):
            a = 1 + k * seg
            faces.append((a + i, a + j, a + seg + j, a + seg + i))
            tags.append((k + 1, i))
        a = 1 + (rings - 2) * seg
        faces.append((a + i, a + j, len(verts) - 1))
        tags.append((rings - 1, i))
    p.add(verts, faces, col, tags)


def fin(p, base, top, thick, col):
    """Upright sheet between two matching polylines, thick along X."""
    d, m = X * thick / 2, len(base)
    B, T = [Vector(q) for q in base], [Vector(q) for q in top]
    verts = [q + d for q in B] + [q + d * .5 for q in T] + [q - d for q in B] + [q - d * .5 for q in T]
    faces, tags = [], []
    for k in range(m - 1):
        a, b, c, e = k, m + k, 2 * m + k, 3 * m + k
        for f in ((a, a + 1, b + 1, b), (c, c + 1, e + 1, e), (b, b + 1, e + 1, e), (a, a + 1, c + 1, c)):
            faces.append(f)
            tags.append((k, 0))
    for k in (0, m - 1):
        faces.append((k, m + k, 3 * m + k, 2 * m + k))
        tags.append((k, 0))
    p.add(verts, faces, col, tags)


def fan(p, apex, rim, thick, col, nrm=Z):
    """Flat sheet of triangles from an apex, with thickness along nrm."""
    d = Vector(nrm) * thick / 2
    pts = [Vector(apex)] + [Vector(q) for q in rim]
    m = len(pts)
    verts = [q + d for q in pts] + [q - d for q in pts]
    faces, tags = [], []
    for k in range(1, m - 1):
        faces += [(0, k, k + 1), (m, m + k + 1, m + k), (k, k + 1, m + k + 1, m + k)]
        tags += [(k, 0), (k, 1), (k, 2)]
    faces += [(0, 1, m + 1, m), (0, m - 1, 2 * m - 1, m)]
    tags += [(1, 2), (m - 2, 2)]
    p.add(verts, faces, col, tags)


def shield(p, c, rx, rz, nrm, col, rim, n=14, thick=.22, dome=.18, start=0, sweep=2 * PI):
    """Dished plate whose face looks along nrm, with a coloured rim."""
    q = Vector(nrm).normalized().to_track_quat("Z", "Y")
    c = Vector(c)
    verts = []
    for s, h in ((1, -thick / 2), (1, thick / 2), (.78, thick / 2 + .05)):
        for i in range(n):
            a = 2 * PI * i / n
            verts.append(c + q @ Vector((rx * s * math.cos(a), rz * s * math.sin(a), h)))
    verts += [c + q @ Vector((0, 0, -thick / 2 - .05)), c + q @ Vector((0, 0, thick / 2 + dome))]
    faces, tags = [], []
    for i in range(n):
        j = (i + 1) % n
        faces += [(i, j, 3 * n), (i, j, n + j, n + i), (n + i, n + j, 2 * n + j, 2 * n + i), (2 * n + i, 2 * n + j, 3 * n + 1)]
        tags += [(0, i), (1, i), (1, i), (2, i)]
    p.add(verts, faces, lambda ce, no, k, i: col if k == 2 else rim, tags)
    return q


def torus(p, c, R, r, col, n=16, m=4, nrm=Z, ry=None, h=None):
    q = Vector(nrm).to_track_quat("Z", "Y")
    ry = ry or R
    h = h or r
    verts, faces, tags = [], [], []
    for i in range(n):
        a = 2 * PI * i / n
        for k in range(m):
            b = 2 * PI * (k + .5) / m
            verts.append(Vector(c) + q @ Vector(((R + r * math.cos(b)) * math.cos(a),
                                                (ry + r * math.cos(b)) * math.sin(a), h * math.sin(b))))
    for i in range(n):
        for k in range(m):
            i2, k2 = (i + 1) % n, (k + 1) % m
            faces.append((i * m + k, i2 * m + k, i2 * m + k2, i * m + k2))
            tags.append((i, k))
    p.add(verts, faces, col, tags)


def star(p, c, nrm, R, thick, col, pts=5, inner=.45):
    q = Vector(nrm).normalized().to_track_quat("Z", "Y")
    n = pts * 2
    verts = []
    for i in range(n):
        a = PI / 2 + PI * i / pts
        rr = R if i % 2 == 0 else R * inner
        verts.append(Vector(c) + q @ Vector((rr * math.cos(a), rr * math.sin(a), 0)))
    verts += [Vector(c) + q @ Vector((0, 0, thick)), Vector(c) - q @ Vector((0, 0, thick))]
    faces = []
    for i in range(n):
        faces += [(i, (i + 1) % n, n), (i, (i + 1) % n, n + 1)]
    p.add(verts, faces, col)


def crystal(p, base, d, h, r, a="cyan", b="cyan_l", n=5):
    d = Vector(d).normalized()
    q = d.to_track_quat("Z", "Y")
    verts = []
    for z, s in ((0, .75), (h * .62, 1)):
        for i in range(n):
            t = 2 * PI * i / n
            verts.append(Vector(base) + q @ Vector((r * s * math.cos(t), r * s * math.sin(t), z)))
    verts.append(Vector(base) + d * h)
    faces, tags = [tuple(range(n))], [(0, 0)]
    for i in range(n):
        j = (i + 1) % n
        faces += [(i, j, n + j, n + i), (n + i, n + j, 2 * n)]
        tags += [(0, i), (1, i)]
    p.add(verts, faces, lambda c, no, k, i: b if (i + k) % 2 else a, tags)


def eye(p, pos, out, r, iris="black", cheap=False):
    pos, out, r = Vector(pos), Vector(out).normalized(), r * 1.14
    sg, a, b = (6, 4, 3) if cheap else (8, 5, 4)
    ell(p, pos, (r, r, r), "white", sg, a, out)
    if iris != "black":
        ell(p, pos + out * r * .62, (r * .76, r * .76, r * .36), iris, sg, b, out)
        ell(p, pos + out * r * .82, (r * .5, r * .5, r * .28), "black", sg, b, out)
    else:
        ell(p, pos + out * r * .70, (r * .68, r * .68, r * .38), "black", sg, b, out)
    up = (Z - out * Z.dot(out)).normalized()
    ell(p, pos + out * r * 1.0 + up * r * .27 + Y * r * .12, (r * .2, r * .2, r * .16), "white", 4, 2, out)


def lid(p, pos, out, r, col, drop=.55, tilt=0.0, seg=8):
    """Upper eyelid that caps the eye; tilt > 0 gives a fierce look."""
    out, r = Vector(out).normalized(), r * 1.14
    ax = Vector((-math.copysign(tilt, out.x), tilt * .6, 1)).normalized()
    ell(p, Vector(pos) + ax * r * drop, (r * 1.12, r * 1.12, r * .5), col, seg, 4, ax)


def skin(base, belly, dark=None, bz=-.38):
    def f(c, n, k, i):
        if n.z < bz:
            return belly
        if dark and n.z > .42 and k % 2:
            return dark
        return base
    return f


def skull(base, dark=None):
    def f(c, n, k, i):
        if n.z < -.75:
            return "mouth"
        return dark if dark and n.z > .8 else base
    return f


def jawskin(belly):
    return lambda c, n, k, i: "tongue" if n.z > .7 else belly


def teeth(p, xs, y0, y1, z, count, h, r, down=True, taper=0.0):
    for s in (-1, 1):
        for i in range(count):
            f = i / max(1, count - 1)
            x, y = s * (xs - taper * f), y0 + (y1 - y0) * f
            e = -h if down else h
            horn(p, [(x, y, z - e * .4), (x, y, z + e)], r, "white", 4)


def biped_leg(p, s, x, y, z, k, col, toe, claw="claw"):
    x *= s
    loft(p, [(x, y, z + .2 * k, .34 * k, .42 * k), (x, y + .08 * k, z - .25 * k, .48 * k, .66 * k),
             (x, y + .22 * k, z * .55, .38 * k, .46 * k), (x, y - .14 * k, z * .3, .26 * k, .28 * k),
             (x, y - .1 * k, .16 * k, .28 * k, .3 * k)], col, 8)
    loft(p, [(x, y - .42 * k, .17 * k, .28 * k, .17 * k), (x, y, .24 * k, .4 * k, .24 * k),
             (x, y + .5 * k, .19 * k, .46 * k, .19 * k), (x, y + .72 * k, .15 * k, .38 * k, .15 * k)], toe, 8, 3)
    for i in (-1, 0, 1):
        horn(p, [(x + i * .28 * k, y + .6 * k, .18 * k), (x + i * .31 * k, y + (1.08 - .08 * abs(i)) * k, .05 * k)], .13 * k, claw, 5)


def quad_leg(p, s, x, y, z, r, col, claw="cream", splay=.1):
    x *= s
    loft(p, [(x - s * splay, y, z, r * .8, r * .85), (x, y, z * .68, r * 1.08, r * 1.15), (x, y, z * .34, r * .86, r * .9),
             (x, y + r * .08, r * .3, r * 1.02, r * 1.1), (x, y + r * .08, 0, r * 1.06, r * 1.16)], col, 8, 2.6, cap=(.3, 0))
    for i in (-1, 0, 1):
        ell(p, (x + i * .55 * r, y + r * (1.12 - .14 * abs(i)), r * .2), (.26 * r, .26 * r, .24 * r), claw, 5, 3)


def arm(p, s, sh, k, col, claw="claw", n=3):
    """Short forward-reaching arm from shoulder sh."""
    x, y, z = s * sh[0], sh[1], sh[2]
    loft(p, [(x - s * .12 * k, y, z + .1 * k, .2 * k, .22 * k), (x + s * .08 * k, y + .05 * k, z - .3 * k, .22 * k, .24 * k),
             (x + s * .1 * k, y + .22 * k, z - .72 * k, .16 * k, .17 * k), (x + s * .04 * k, y + .62 * k, z - .82 * k, .19 * k, .17 * k)], col, 7)
    for i in range(n):
        o = (i - (n - 1) / 2) * .17 * k
        horn(p, [(x + s * .04 * k + o, y + .66 * k, z - .84 * k), (x + s * .02 * k + o * 1.3, y + .98 * k, z - 1.02 * k)], .085 * k, claw, 4)


def leaf(p, a, b, w, col, th=.07, ref=X, bulge=0.0):
    """Flat feather/leaf from a to b, optionally arched upward."""
    a, b = Vector(a), Vector(b)
    m1, m2 = a.lerp(b, .35) + Z * bulge, a.lerp(b, .7) + Z * bulge * .8
    loft(p, [(*a, w * .35, th), (*m1, w, th), (*m2, w * .8, th), (*b, w * .12, th * .4)], col, 4, 2, ref=ref, cap=(0, .5))


# --------------------------------------------------------------- dinos
def raptor():
    S = skin("teal", "cream", "teal_d")
    b = Part("Body", (0, -.1, 2.25))
    loft(b, [(0, -1.1, 2.3, .52, .5), (0, -.6, 2.3, .84, .8), (0, .1, 2.3, .96, .95), (0, .7, 2.55, .82, .82),
             (0, 1.02, 3.0, .58, .6), (0, 1.15, 3.6, .5, .5)], S, 10)
    t = Part("Tail", (0, -.95, 2.3))
    loft(t, [(0, -.7, 2.3, .6, .58), (0, -1.4, 2.34, .5, .47), (0, -2.1, 2.5, .37, .34), (0, -2.8, 2.75, .24, .22), (0, -3.2, 2.95, .13, .12)], S, 9)
    for i, c in ((-1, "orange"), (1, "orange"), (0, "yellow")):
        leaf(t, (i * .05, -2.95, 2.85), (i * .55, -3.8 - .15 * (i == 0), 3.35 + .1 * (i == 0)), .24, c)
    h = Part("Head", (0, 1.12, 3.5))
    loft(h, [(0, .55, 4.05, .5, .5), (0, .95, 4.05, .84, .86), (0, 1.55, 4.0, .86, .86), (0, 2.1, 3.88, .66, .58),
             (0, 2.7, 3.82, .54, .42), (0, 3.05, 3.8, .4, .3)], skull("teal", "teal_d"), 10, 2.5, lo=.5)
    for s in (-1, 1):
        o = (s * .9, .42, .12)
        eye(h, (s * .66, 1.55, 4.28), o, .37, "amber")
        lid(h, (s * .66, 1.55, 4.28), o, .37, "teal_d", .74, .25)
        ell(h, (s * .2, 2.98, 4.02), (.07, .07, .05), "black", 6, 3)
    for i, (y, z, l) in enumerate(((1.3, 4.75, .75), (.95, 4.75, .85), (.62, 4.5, .75))):
        leaf(h, (0, y, z), (0, y - l * .9, z + l * .62 - .12 * i), .2, ("orange", "yellow", "orange")[i], .09)
    teeth(h, .46, 2.15, 2.85, 3.64, 4, .17, .07, True, .1)
    j = Part("Jaw", (0, 1.3, 3.6))
    loft(j, [(0, 1.05, 3.55, .56, .3), (0, 1.7, 3.46, .6, .34), (0, 2.4, 3.36, .48, .28), (0, 2.85, 3.32, .32, .2)], jawskin("cream"), 8, 2.6, hi=.3)
    parts = [b, h, j, t]
    for n, s in (("L", -1), ("R", 1)):
        a = Part("Arm" + n, (s * .72, .75, 2.65))
        arm(a, s, (.78, .75, 2.65), 1.0, "teal")
        leaf(a, (s * .92, .75, 2.35), (s * 1.3, -.05, 1.95), .22, "orange", ref=Y)
        l = Part("Leg" + n, (s * .72, -.15, 2.2))
        biped_leg(l, s, .74, -.15, 2.1, .95, "teal", "teal_d")
        horn(l, [(s * .46, .3, .3), (s * .42, .58, .62), (s * .42, .82, .5)], .13, "bone", 5)
        parts += [a, l]
    return parts, 6


def trike():
    S = skin("blue", "cream", "blue_d")
    b = Part("Body", (0, 0, 1.75))
    loft(b, [(0, -1.75, 1.75, .6, .6), (0, -1.3, 1.8, 1.05, 1.0), (0, -.4, 1.85, 1.25, 1.2), (0, .5, 1.85, 1.2, 1.12), (0, 1.15, 1.95, .92, .9), (0, 1.5, 2.05, .65, .65)], S, 11, 2.5)
    t = Part("Tail", (0, -1.55, 1.8))
    loft(t, [(0, -1.3, 1.8, .72, .66), (0, -1.95, 1.65, .5, .46), (0, -2.5, 1.5, .3, .28), (0, -2.95, 1.5, .13, .12)], S, 9)
    h = Part("Head", (0, 1.35, 2.1))
    n = Vector((0, .82, .42)).normalized()
    c = Vector((0, 1.62, 2.95))
    q = shield(h, c, 1.45, 1.3, n, "yellow", "orange", 14, .24, .2)
    for i in range(9):
        a = PI * (i / 8 * 1.24 - .12)
        d = q @ Vector((math.cos(a), math.sin(a), 0))
        if d.z < 0 and abs(d.x) < .5:
            continue
        e = c + q @ Vector((1.38 * math.cos(a), 1.23 * math.sin(a), 0))
        horn(h, [e, e + d * .42], .24, "bone", 4, .7)
    loft(h, [(0, 1.3, 2.25, .62, .62), (0, 1.8, 2.3, .92, .86), (0, 2.4, 2.25, .88, .8), (0, 2.9, 2.1, .64, .6)], skull("blue", "blue_d"), 10, 2.5, lo=.75)
    loft(h, [(0, 2.75, 2.08, .6, .56), (0, 3.15, 2.0, .44, .46), (0, 3.42, 1.72, .18, .24)], "orange", 8, 2.4, lo=.8)
    for s in (-1, 1):
        o = (s * .86, .5, .12)
        eye(h, (s * .74, 2.35, 2.46), o, .34, "green")
        lid(h, (s * .74, 2.35, 2.46), o, .34, "blue_d", .95, .08)
        horn(h, [(s * .5, 2.2, 2.85), (s * .62, 2.6, 3.35), (s * .64, 3.15, 3.7)], .24, "bone", 6)
        ell(h, (s * .36, 3.12, 2.24), (.08, .08, .06), "black", 6, 3, (s, 0, 0))
    horn(h, [(0, 2.88, 2.5), (0, 3.02, 2.85), (0, 3.2, 3.05)], .2, "bone", 6)
    j = Part("Jaw", (0, 1.9, 1.75))
    loft(j, [(0, 1.7, 1.72, .56, .34), (0, 2.3, 1.62, .62, .36), (0, 2.8, 1.52, .46, .28), (0, 3.15, 1.52, .22, .17)], jawskin("cream"), 8, 2.6, hi=.4)
    parts = [b, h, j, t]
    for nme, s, y in (("FL", -1, .85), ("FR", 1, .85), ("BL", -1, -1.0), ("BR", 1, -1.0)):
        l = Part("Leg" + nme, (s * .85, y, 1.5))
        quad_leg(l, s, .9, y, 1.55, .46, "blue")
        parts.append(l)
    return parts, 6


def plate(p, x, y, z, w, h, col, edge, lean=0.0, tilt=0.0):
    """Stegosaur back plate: a kite with a raised centre."""
    u = Vector((lean, -tilt, 1)).normalized()
    c = Vector((x, y, z))
    f = (Y - u * Y.dot(u)).normalized()
    sd = f.cross(u).normalized()
    rim = [c - f * w * .3, c - f * w * .55 + u * h * .5, c + u * h, c + f * w * .55 + u * h * .5, c + f * w * .3]
    m = c + u * h * .42
    verts = rim + [m + sd * .13, m - sd * .13]
    faces = []
    for i in range(5):
        faces += [(i, (i + 1) % 5, 5), (i, (i + 1) % 5, 6)]
    p.add(verts, faces, lambda ce, no, k, i: edge if k // 2 in (1, 2) else col)


def stego():
    S = skin("green", "cream", None)

    def S2(c, n, k, i):
        v = S(c, n, k, i)
        return "green_d" if v == "green" and n.z > .05 and (k * 3 + i) % 5 == 0 else v
    b = Part("Body", (0, -.2, 1.9))
    loft(b, [(0, -1.75, 1.85, .55, .55), (0, -1.25, 2.0, .98, 1.0), (0, -.4, 2.15, 1.15, 1.25), (0, .4, 2.0, 1.08, 1.1), (0, 1.05, 1.8, .82, .82), (0, 1.55, 1.85, .56, .56)], S2, 11, 2.4)
    t = Part("Tail", (0, -1.5, 1.85))
    loft(t, [(0, -1.2, 1.9, .72, .72), (0, -1.9, 1.78, .5, .48), (0, -2.6, 1.8, .33, .31), (0, -3.25, 2.02, .16, .15)], S2, 9)
    for i, (y, z, w, h) in enumerate(((1.2, 2.5, .7, .62), (.72, 2.82, .92, .92), (.1, 3.12, 1.1, 1.2), (-.55, 3.2, 1.12, 1.25), (-1.15, 2.85, .95, 1.0))):
        s = 1 if i % 2 else -1
        plate(b, s * .2, y, z, w, h + .15, "orange", "yellow", s * .22, .15 - y * .12)
    plate(t, -.12, -1.72, 2.12, .72, .78, "orange", "yellow", -.2, .4)
    plate(t, .1, -2.25, 1.98, .55, .58, "orange", "yellow", .2, .4)
    for s in (-1, 1):
        for y, z in ((-2.75, 1.9), (-3.1, 2.02)):
            horn(t, [(s * .1, y, z), (s * .75, y - .28, z + .42)], .13, "bone", 5)
    h = Part("Head", (0, 1.5, 1.9))
    loft(h, [(0, 1.35, 2.1, .5, .5), (0, 1.75, 2.2, .8, .78), (0, 2.35, 2.18, .8, .74), (0, 2.85, 2.05, .62, .54), (0, 3.2, 1.98, .46, .4)], skull("green", "green_d"), 10, 2.5, lo=.62)
    for s in (-1, 1):
        o = (s * .86, .5, .14)
        eye(h, (s * .62, 2.3, 2.42), o, .36)
        lid(h, (s * .62, 2.3, 2.42), o, .36, "green_d", .97, .06)
        ell(h, (s * .2, 3.24, 2.18), (.07, .07, .05), "black", 6, 3, Y)
        ell(h, (s * .67, 2.68, 2.02), (.15, .15, .06), "pink", 6, 3, (s, .3, 0))
    j = Part("Jaw", (0, 1.8, 1.75))
    loft(j, [(0, 1.6, 1.72, .5, .28), (0, 2.25, 1.66, .6, .32), (0, 2.8, 1.62, .48, .26), (0, 3.12, 1.62, .32, .19)], jawskin("cream"), 8, 2.6, hi=.4)
    parts = [b, h, j, t]
    for nme, s, y, z in (("FL", -1, .85, 1.35), ("FR", 1, .85, 1.35), ("BL", -1, -.95, 1.6), ("BR", 1, -.95, 1.6)):
        l = Part("Leg" + nme, (s * .75, y, z))
        quad_leg(l, s, .82, y, z + .05, .42, "green")
        parts.append(l)
    return parts, 6


def spino():
    S = skin("navy", "cream", "navy_d")
    b = Part("Body", (0, -.1, 2.2))
    loft(b, [(0, -1.25, 2.2, .5, .5), (0, -.7, 2.2, .82, .82), (0, .1, 2.25, .94, .94), (0, .8, 2.45, .78, .78), (0, 1.2, 2.85, .56, .58), (0, 1.4, 3.3, .46, .48)], S, 10)
    ys = [-1.35, -1.05, -.7, -.35, 0, .35, .7, 1.0]
    bz = [2.45, 2.75, 2.8, 2.85, 2.9, 2.9, 2.85, 2.95]
    tz = [2.75, 3.65, 4.4, 4.85, 5.0, 4.8, 4.25, 3.45]
    fin(b, [(0, y, z - .1) for y, z in zip(ys, bz)], [(0, y * 1.12, z) for y, z in zip(ys, tz)], .24, lambda c, n, k, i: "red" if k % 2 else "orange")
    for i in range(1, 7):
        horn(b, [(0, ys[i], bz[i] - .15), (0, ys[i] * 1.07, (bz[i] + tz[i]) / 2), (0, ys[i] * 1.13, tz[i] + .22)], .15, "red_d", 5)
    t = Part("Tail", (0, -1.05, 2.2))
    loft(t, [(0, -.8, 2.2, .62, .6), (0, -1.6, 2.15, .5, .5), (0, -2.4, 2.2, .35, .36), (0, -3.1, 2.4, .2, .22), (0, -3.6, 2.6, .1, .1)], S, 9)
    fin(t, [(0, -1.65, 2.5), (0, -2.2, 2.45), (0, -2.8, 2.5), (0, -3.4, 2.62)], [(0, -1.75, 2.65), (0, -2.45, 3.0), (0, -3.05, 3.05), (0, -3.7, 2.95)], .18, lambda c, n, k, i: "red" if k % 2 else "orange")
    h = Part("Head", (0, 1.38, 3.2))
    loft(h, [(0, .85, 3.65, .48, .46), (0, 1.25, 3.7, .76, .76), (0, 1.8, 3.65, .76, .72), (0, 2.35, 3.5, .5, .44), (0, 3.0, 3.45, .4, .32), (0, 3.4, 3.44, .46, .35), (0, 3.65, 3.42, .34, .26)],
         skull("navy", "navy_d"), 10, 2.5, lo=.55)
    for s in (-1, 1):
        o = (s * .88, .45, .14)
        eye(h, (s * .58, 1.75, 3.9), o, .34, "yellow")
        lid(h, (s * .58, 1.75, 3.9), o, .34, "navy_d", .72, .3)
        ell(h, (s * .22, 3.4, 3.73), (.08, .08, .05), "black", 6, 3)
    fin(h, [(0, 1.1, 4.3), (0, 1.5, 4.35), (0, 2.0, 4.15)], [(0, .85, 4.65), (0, 1.35, 4.85), (0, 1.95, 4.35)], .2, "red")
    teeth(h, .36, 2.45, 3.5, 3.3, 5, .19, .07, True, -.02)
    j = Part("Jaw", (0, 1.55, 3.25))
    loft(j, [(0, 1.3, 3.22, .5, .28), (0, 1.9, 3.1, .54, .32), (0, 2.6, 2.96, .38, .25), (0, 3.2, 2.88, .36, .22), (0, 3.5, 2.88, .26, .17)], jawskin("cream"), 8, 2.6, hi=.3)
    teeth(j, .28, 2.7, 3.3, 2.94, 3, .15, .06, False)
    parts = [b, h, j, t]
    for n, s in (("L", -1), ("R", 1)):
        a = Part("Arm" + n, (s * .7, .85, 2.5))
        arm(a, s, (.76, .85, 2.5), 1.2, "navy")
        l = Part("Leg" + n, (s * .7, -.15, 2.1))
        biped_leg(l, s, .74, -.15, 2.0, .98, "navy", "navy_d")
        parts += [a, l]
    return parts, 6


def trex():
    S = skin("red", "cream", "red_d")
    b = Part("Body", (0, -.2, 3.2))
    loft(b, [(0, -1.7, 3.3, .75, .75), (0, -1.0, 3.25, 1.3, 1.25), (0, 0, 3.25, 1.5, 1.5), (0, 1.0, 3.6, 1.35, 1.35), (0, 1.55, 4.2, 1.0, 1.05), (0, 1.75, 4.9, .85, .85)], S, 11)
    t = Part("Tail", (0, -1.45, 3.3))
    loft(t, [(0, -1.1, 3.3, 1.0, .95), (0, -2.1, 3.25, .82, .78), (0, -3.1, 3.35, .58, .54), (0, -4.1, 3.65, .34, .32), (0, -4.8, 4.0, .14, .14)], S, 9)
    h = Part("Head", (0, 1.7, 4.75))
    loft(h, [(0, .85, 5.6, .8, .85), (0, 1.35, 5.65, 1.32, 1.35), (0, 2.3, 5.55, 1.36, 1.3), (0, 3.1, 5.35, 1.12, .98), (0, 4.0, 5.25, .98, .8), (0, 4.5, 5.2, .74, .58)], skull("red", "red_d"), 11, 2.7, lo=.5)
    for s in (-1, 1):
        o = (s * .88, .48, .1)
        eye(h, (s * 1.05, 2.4, 6.0), o, .52, "yellow")
        lid(h, (s * 1.05, 2.4, 6.0), o, .54, "red_d", .68, .38)
        ell(h, (s * .36, 4.45, 5.62), (.13, .13, .09), "black", 6, 3, (0, .5, 1))
    for y, z, k in ((3.6, 6.12, .8), (2.7, 6.65, 1), (1.8, 6.95, 1), (1.0, 6.75, .9)):
        horn(h, [(0, y, z - .15), (0, y - .28 * k, z + .45 * k)], .27 * k, "orange", 4)
    teeth(h, .92, 2.95, 4.25, 4.92, 5, .3, .13, True, .28)
    for x in (-.28, .28):
        horn(h, [(x, 4.45, 5.02), (x, 4.47, 4.64)], .12, "white", 4)
    j = Part("Jaw", (0, 1.95, 4.9))
    loft(j, [(0, 1.5, 4.8, .95, .5), (0, 2.5, 4.6, 1.02, .58), (0, 3.5, 4.36, .84, .48), (0, 4.15, 4.26, .56, .34)], jawskin("cream"), 9, 2.7, hi=.3)
    teeth(j, .72, 3.1, 3.95, 4.45, 3, .24, .11, False, .16)
    for y, z, k in ((1.05, 4.93, .85), (.35, 4.85, 1), (-.45, 4.72, 1), (-1.15, 4.42, .9)):
        horn(b, [(0, y, z - .22), (0, y - .3 * k, z + .42 * k)], .3 * k, "orange", 4)
    for y, z, k in ((-1.9, 4.02, .85), (-2.7, 3.85, .75), (-3.5, 3.85, .6)):
        horn(t, [(0, y, z - .22), (0, y - .3 * k, z + .42 * k)], .3 * k, "orange", 4)
    parts = [b, h, j, t]
    for n, s in (("L", -1), ("R", 1)):
        a = Part("Arm" + n, (s * 1.1, 1.25, 3.7))
        arm(a, s, (1.2, 1.25, 3.7), 1.15, "red", n=2)
        l = Part("Leg" + n, (s * 1.1, -.25, 3.0))
        biped_leg(l, s, 1.15, -.25, 2.9, 1.5, "red", "red_d")
        parts += [a, l]
    return parts, 9


def ptero():
    S = skin("pink", "cream", "pink_d")
    b = Part("Body", (0, 0, 1.75))
    loft(b, [(0, -.95, 1.35, .4, .4), (0, -.55, 1.5, .68, .68), (0, .05, 1.75, .82, .8), (0, .55, 2.15, .66, .66), (0, .8, 2.65, .46, .48)], S, 10)
    t = Part("Tail", (0, -.8, 1.42))
    loft(t, [(0, -.6, 1.48, .42, .4), (0, -1.2, 1.3, .26, .24), (0, -1.9, 1.32, .13, .12), (0, -2.3, 1.42, .08, .08)], S, 8)
    leaf(t, (0, -2.05, 1.35), (0, -2.85, 1.6), .4, "yellow", .09)
    h = Part("Head", (0, .8, 2.6))
    loft(h, [(0, .4, 3.05, .45, .46), (0, .75, 3.1, .74, .74), (0, 1.25, 3.08, .74, .7), (0, 1.65, 2.98, .5, .46)], skull("pink", "pink_d"), 10, 2.4, lo=.62)
    loft(h, [(0, 1.5, 2.96, .46, .42), (0, 2.1, 2.88, .33, .28), (0, 2.75, 2.8, .18, .16), (0, 3.2, 2.72, .06, .06)], lambda c, n, k, i: "mouth" if n.z < -.75 else "yellow", 8, 2.4, lo=.5)
    horn(h, [(0, .95, 3.55), (0, .15, 4.0), (0, -.7, 4.2), (0, -1.25, 4.18)], .42, lambda c, n, k, i: "yellow" if k == 1 else "orange", 6, .5)
    for s in (-1, 1):
        o = (s * .86, .5, .12)
        eye(h, (s * .56, 1.2, 3.3), o, .34, "cyan")
        lid(h, (s * .56, 1.2, 3.3), o, .34, "pink_d", .95, .08)
    j = Part("Jaw", (0, .95, 2.75))
    loft(j, [(0, .8, 2.72, .44, .24), (0, 1.4, 2.62, .44, .26), (0, 2.1, 2.5, .28, .17), (0, 2.8, 2.44, .1, .08)], lambda c, n, k, i: "tongue" if n.z > .7 else "orange_l", 8, 2.5, hi=.35)
    parts = [b, h, j, t]
    for n, s in (("L", -1), ("R", 1)):
        w = Part("Wing" + n, (s * .55, .3, 2.05))

        def P3(x, y):
            return Vector((s * x, y, 2.0 + .3 * x))
        nr = Vector((-s * .3, 0, 1)).normalized()
        wrist = P3(1.95, .85)
        rim = [P3(.4, .55), P3(.35, -.75), P3(1.05, -.62), P3(1.75, -1.25), P3(2.4, -.8), P3(3.3, -1.0), P3(4.1, -.35)]
        fan(w, wrist, rim, .12, lambda c, no, k, i: "purple" if k in (2, 3, 5) else "purple_l", nr)
        sh = P3(.4, .45)
        loft(w, [(*sh, .24, .24), (*(P3(1.2, .82)), .2, .2), (*wrist, .2, .2)], "pink", 7, ref=Y)
        horn(w, [P3(1.85, .85), P3(3.0, .5), P3(4.2, -.4)], .19, "pink", 6)
        horn(w, [wrist, P3(1.75, -1.32)], .1, "pink_d", 5)
        horn(w, [wrist, P3(3.3, -1.07)], .1, "pink_d", 5)
        for i in (0, 1):
            horn(w, [P3(1.82 + .24 * i, .9), P3(1.84 + .3 * i, 1.25) + Z * .02], .09, "claw", 4)
        l = Part("Leg" + n, (s * .4, -.2, 1.3))
        x = s * .42
        loft(l, [(x, -.2, 1.45, .25, .3), (x, -.12, 1.0, .27, .32), (x, -.2, .55, .17, .18), (x, -.15, .15, .17, .18)], "pink", 7)
        loft(l, [(x, -.35, .12, .18, .12), (x, 0, .16, .27, .16), (x, .32, .12, .28, .12)], "pink_d", 7, 3)
        for i in (-1, 0, 1):
            horn(l, [(x + i * .17, .25, .12), (x + i * .2, .58, .04)], .08, "claw", 4)
        parts += [w, l]
    return parts, 6


def titan():
    def S(c, n, k, i):
        if n.z < -.4:
            return "pearl"
        if n.z > .45:
            return "void_l" if (k + i) % 2 else "purple_d"
        return "purple"
    b = Part("Body", (0, -.6, 3.2))
    loft(b, [(0, -3.0, 3.2, .85, .85), (0, -2.3, 3.3, 1.6, 1.55), (0, -1.0, 3.45, 1.95, 1.85), (0, .5, 3.4, 1.85, 1.75), (0, 1.5, 3.7, 1.45, 1.45),
             (0, 2.1, 4.6, 1.05, 1.1), (0, 2.4, 5.6, .88, .92), (0, 2.6, 6.4, .8, .82)], S, 11, 2.4)
    for x, y, z, d, h, r, c in ((0, .7, 4.95, (0, -.25, 1), 1.5, .42, 0), (-.75, .1, 4.85, (-.45, -.1, 1), 1.25, .36, 1), (.75, .0, 4.85, (.45, -.2, 1), 1.3, .36, 1),
                               (0, -.7, 5.05, (0, -.2, 1), 2.1, .55, 0), (-.8, -1.35, 4.8, (-.5, -.4, 1), 1.45, .4, 0), (.8, -1.45, 4.75, (.5, -.45, 1), 1.35, .4, 0), (0, -2.05, 4.6, (0, -.6, 1), 1.35, .4, 1)):
        crystal(b, (x, y, z - .15), d, h, r, *(("cyan", "cyan_l") if c == 0 else ("pink", "pink_l")))
    # gold collar and chest star
    n = Vector((0, .3, 1)).normalized()
    torus(b, (0, 2.22, 5.0), 1.0, .17, "gold", 12, 4, n, 1.02)
    star(b, (0, 3.16, 4.72), (0, 1, -.25), .52, .16, "gold_l")
    for s in (-1, 1):
        for y, z, r in ((-1.9, 3.8, .3), (-.75, 4.15, .24), (.7, 3.85, .28)):
            star(b, (s * (1.9 if y > -1.5 else 1.72), y, z), (s, 0, .3), r, .1, "gold_l", 4, .35)
    t = Part("Tail", (0, -2.7, 3.2))
    loft(t, [(0, -2.4, 3.2, 1.1, 1.05), (0, -3.4, 2.95, .85, .8), (0, -4.4, 2.8, .6, .56), (0, -5.3, 3.0, .38, .36), (0, -6.0, 3.45, .22, .22)], S, 9)
    torus(t, (0, -5.35, 3.05), .4, .12, "gold", 8, 3, (0, -1, .3))
    crystal(t, (0, -5.85, 3.35), (0, -.7, .8), 1.35, .4)
    for s in (-1, 1):
        crystal(t, (s * .1, -5.85, 3.35), (s * .8, -.6, .5), .85, .24, "pink", "pink_l")
    for y, z in ((-3.2, 3.7), (-4.2, 3.3)):
        crystal(t, (0, y, z), (0, -.4, 1), .85 if y > -4 else .65, .27)
    h = Part("Head", (0, 2.6, 6.3))
    loft(h, [(0, 1.85, 6.9, .8, .85), (0, 2.35, 7.0, 1.3, 1.3), (0, 3.25, 6.95, 1.32, 1.22), (0, 4.0, 6.75, 1.02, .85), (0, 4.6, 6.68, .92, .72), (0, 4.95, 6.62, .7, .52)], skull("purple", "void_l"), 11, 2.5, lo=.6)
    for s in (-1, 1):
        o = (s * .87, .48, .12)
        eye(h, (s * 1.02, 3.2, 7.3), o, .56, "cyan")
        lid(h, (s * 1.02, 3.2, 7.3), o, .56, "void_l", .92, .1)
        ell(h, (s * .3, 4.85, 7.05), (.11, .11, .08), "black", 6, 3, (0, .4, 1))
        horn(h, [(s * .75, 2.4, 7.9), (s * 1.35, 2.0, 8.4), (s * 1.4, 1.55, 9.1)], .34, lambda c, n, k, i: "gold" if k else "gold_d", 6)
        star(h, (s * 1.0, 4.0, 6.75), (s, .25, 0), .22, .08, "gold_l", 4, .35)
    crystal(h, (0, 3.35, 8.0), (0, .25, 1), .85, .32)
    torus(h, (0, 2.5, 9.35), 1.35, .16, "gold_l", 16, 3, (0, .12, 1))
    for a in range(6):
        d = Vector((math.cos(a * PI / 3), math.sin(a * PI / 3), 0))
        star(h, Vector((0, 2.5, 9.35)) + d * 1.5 - Z * d.y * .16, d, .3, .1, "gold", 4, .4)
    j = Part("Jaw", (0, 2.9, 6.4))
    loft(j, [(0, 2.5, 6.2, .85, .45), (0, 3.4, 6.08, .98, .5), (0, 4.25, 5.98, .8, .42), (0, 4.75, 5.98, .54, .3)], jawskin("pearl"), 9, 2.6, hi=.35)
    parts = [b, h, j, t]
    for nme, s, y in (("FL", -1, .85), ("FR", 1, .85), ("BL", -1, -1.85), ("BR", 1, -1.85)):
        l = Part("Leg" + nme, (s * 1.35, y, 2.8))
        quad_leg(l, s, 1.42, y, 3.0, .74, "purple", "gold_l")
        torus(l, (s * 1.42, y + .02, 1.02), .7, .15, "gold", 8, 3, Z, .74)
        parts.append(l)
    return parts, 11


DINOS = [("Dino_Raptor", raptor), ("Dino_Trike", trike), ("Dino_Stego", stego), ("Dino_Spino", spino),
         ("Dino_TRex", trex), ("Dino_Ptero", ptero), ("Dino_Titan", titan)]


# --------------------------------------------------------------- eggs
FRONT = PI / 2


def epos(th, ph):
    """Point on the 4-stud egg: ph 0 = bottom, pi = top."""
    r = 1.45 * math.sin(ph) * (1 + .17 * math.cos(ph))
    return Vector((r * math.cos(th), r * math.sin(th), max(2 - 2 * math.cos(ph), .08) - .08))


def enrm(th, ph):
    e = 1e-3
    a, b = max(ph - e, 1e-4), min(ph + e, PI - 1e-4)
    r = 1.45 * math.sin(ph) * (1 + .17 * math.cos(ph))
    dr = 1.45 * (math.sin(b) * (1 + .17 * math.cos(b)) - math.sin(a) * (1 + .17 * math.cos(a)))
    dz = 2 * (math.cos(a) - math.cos(b))
    if r < 1e-3:
        return Vector((0, 0, 1 if ph > 1 else -1))
    return Vector((math.cos(th) * dz, math.sin(th) * dz, -dr)).normalized()


def shell(p, col, n=12, m=9, jit=0.0, seed=1):
    rnd = random.Random(seed)
    verts = [epos(0, 0)]
    for k in range(1, m):
        for i in range(n):
            th = 2 * PI * (i + .5 * (k % 2)) / n
            verts.append(epos(th, PI * k / m) + enrm(th, PI * k / m) * rnd.uniform(-jit, jit) * (k > 1))
    verts.append(epos(0, PI))
    faces, tags = [], []
    for i in range(n):
        j = (i + 1) % n
        faces.append((0, 1 + i, 1 + j))
        tags.append((0, i))
        for k in range(1, m - 1):
            a, b = 1 + (k - 1) * n, 1 + k * n
            if k % 2:  # lower ring is offset half a step ahead
                fs = ((a + i, b + i, b + j), (a + i, b + j, a + j))
            else:
                fs = ((a + i, b + i, a + j), (a + j, b + i, b + j))
            for f in fs:
                faces.append(f)
                tags.append((k, i))
        faces.append((1 + (m - 2) * n + i, 1 + (m - 2) * n + j, len(verts) - 1))
        tags.append((m - 1, i))
    p.add(verts, faces, col, tags)


def grad(*cols, seed=0, mix=.12):
    """Bottom-to-top colour bands with a little facet noise."""
    rnd = random.Random(seed)

    def f(c, n, k, i):
        t = c.z / 4 + rnd.uniform(-mix, mix)
        return cols[max(0, min(len(cols) - 1, int(t * len(cols))))]
    return f


def spot(p, th, ph, r, col, h=.13, seg=6):
    n = enrm(th, ph)
    ell(p, epos(th, ph), (r, r, h), col, seg, 3, n)


def spike(p, th, ph, h, r, col, n=5, up=0.0, flat=1.0):
    nr = enrm(th, ph)
    b = epos(th, ph) - nr * .12
    d = (nr + Z * up).normalized()
    if up:
        horn(p, [b, b + nr * h * .5, b + nr * h * .5 + d * h * .55], r, col, n, flat)
    else:
        horn(p, [b, b + nr * (h + .12)], r, col, n, flat)


def shard(p, th, ph, h, r, a, b, up=.5, n=5):
    nr = enrm(th, ph)
    crystal(p, epos(th, ph) - nr * .15, nr + Z * up, h, r, a, b, n)


def vein(p, path, w, col, lift=.02):
    pts = [epos(t, a) + enrm(t, a) * lift for t, a in path]
    m = len(pts)
    loft(p, [(*q, w * (1 if 0 < k < m - 1 else .35), w) for k, q in enumerate(pts)], col, 3, 2, cap=(0, 0))


def band(p, ph, r, col, n=12, h=None, m=3):
    c = epos(0, ph)
    torus(p, (0, 0, c.z), Vector((c.x, c.y)).length, r, col, n, m, Z, None, h)


def star_on(p, th, ph, R, col, pts=5, inner=.45):
    star(p, epos(th, ph) + enrm(th, ph) * .03, enrm(th, ph), R, .13, col, pts, inner)


def circ(n, off=0.0):
    return [FRONT + off + 2 * PI * i / n for i in range(n)]


def egg_stone(p):
    shell(p, grad("stone_d", "stone", "stone_l", seed=3, mix=.35), jit=.07, seed=2)
    vein(p, [(FRONT - .5, 2.3), (FRONT - .25, 2.0), (FRONT - .4, 1.75), (FRONT - .05, 1.5), (FRONT - .2, 1.2)], .07, "rock")
    for th, r in ((.5, .34), (1.2, .26), (2.5, .38), (3.6, .3), (5.0, .36)):
        ell(p, (1.12 * math.cos(th), 1.12 * math.sin(th), r * .62), (r, r * .85, r * .65), "stone_d", 6, 4)


def egg_moss(p):
    shell(p, grad("stone_d", "stone", "stone", "stone_l", seed=5, mix=.2), jit=.05, seed=4)
    ell(p, (0, 0, 3.5), (.92, .92, .55), "moss", 10, 5)
    for i, th in enumerate(circ(7)):
        spot(p, th, 2.3 - .22 * (i % 2), .42, "moss_d" if i % 2 else "moss", .17)
    for th in (1.0, 2.6, 4.4):
        spot(p, th, .95, .36, "moss", .14)
    for th, ph in ((FRONT + .35, 2.55), (FRONT - .5, 2.35)):
        c = epos(th, ph) + enrm(th, ph) * .2
        star(p, c, enrm(th, ph), .27, .06, "pink_l", 5, .55)
        ell(p, c + enrm(th, ph) * .05, (.09, .09, .07), "yellow", 5, 3, enrm(th, ph))


def egg_amber(p):
    shell(p, grad("amber_d", "amber", "amber", "amber_l", seed=7, mix=.2), 10, 8)
    for th, ph, h, r in ((.4, .75, 1.1, .28), (1.05, .7, .75, .2), (2.3, .75, 1.0, .27), (3.4, .75, 1.15, .28), (4.6, .72, 1.0, .25), (5.4, .7, .8, .22)):
        shard(p, th, ph, h, r, "amber", "amber_l", 1.7)
    # a little trapped bug on the front
    n = enrm(FRONT, 1.75)
    c = epos(FRONT, 1.75)
    ell(p, c, (.3, .4, .1), "bark", 7, 4, n)
    ell(p, c + Z * .42, (.19, .19, .1), "bark", 6, 4, n)
    for s in (-1, 1):
        for dz in (-.2, .02, .24):
            horn(p, [c + Vector((s * .2, .02, dz)), c + Vector((s * .52, -.05, dz + .14))], .05, "bark", 3)


def egg_fern(p):
    shell(p, grad("green_l", "cream", "cream", "green_l", seed=8, mix=.1))
    for i, th in enumerate(circ(6, PI / 6)):
        # one bent frond per side, hugging the shell and curling out at the tip
        hgt = 2.05 if i % 2 else 1.7
        pts = [epos(th, .5) + enrm(th, .5) * .1, epos(th, 1.1) + enrm(th, 1.1) * .13, epos(th, hgt * .85) + enrm(th, hgt * .85) * .13, epos(th, hgt) + enrm(th, hgt) * .5]
        tang = Vector((-math.sin(th), math.cos(th), 0))
        w = (.3, .52, .42, .08)
        loft(p, [(*q, w[k], .07) for k, q in enumerate(pts)], "green_d" if i % 2 else "green", 4, 2, ref=tang, cap=(0, .4))
    for i, th in enumerate(circ(3)):
        tang = Vector((-math.sin(th), math.cos(th), 0))
        d = Vector((math.cos(th), math.sin(th), 0))
        loft(p, [(*(Z * 3.8), .1, .07), (*(d * .45 + Z * 4.25), .26, .06), (*(d * .95 + Z * 4.05), .05, .04)], "green", 4, 2, ref=tang, cap=(0, .4))
    for th in circ(3, PI / 3):
        spot(p, th, 2.35, .2, "green", .09)


def egg_raptor(p):
    shell(p, lambda c, n, k, i: "cream" if k < 2 else "teal_d" if (k in (4, 6)) and i % 3 else "teal")
    for th in circ(3, 0):
        t0 = epos(th, .55) + enrm(th, .55) * .1
        horn(p, [t0, epos(th, .95) + enrm(th, .95) * .3, epos(th, 1.55) + enrm(th, 1.55) * .28, epos(th, 1.9) + enrm(th, 1.9) * .02], .3, "bone", 6)
    for i, y in enumerate((.25, -.1, -.45)):
        leaf(p, (0, y, 3.8 - .1 * i), (0, y - .85, 4.55 - .28 * i), .24, ("orange", "yellow", "orange")[i], .1)
    for th in circ(3, PI / 3):
        spot(p, th, 1.35, .25, "orange", .1)


def egg_trike(p):
    shell(p, grad("cream", "blue", "blue", "blue", "blue_d", seed=2, mix=.05))
    n = Vector((0, .75, .6)).normalized()
    c = Vector((0, -.35, 3.35))
    q = shield(p, c, 1.25, 1.1, n, "yellow", "orange", 12, .22, .15)
    for i in range(7):
        a = PI * i / 6
        d = q @ Vector((math.cos(a), math.sin(a), 0))
        e = c + q @ Vector((1.18 * math.cos(a), 1.03 * math.sin(a), 0))
        horn(p, [e, e + d * .36], .21, "bone", 4, .7)
    for s in (-1, 1):
        a, ph = FRONT - s * .42, 2.05
        b, nr = epos(a, ph), enrm(a, ph)
        horn(p, [b - nr * .1, b + nr * .55 + Z * .15, b + nr * .9 + Z * .6], .25, "bone", 6)
    b, nr = epos(FRONT, 1.55), enrm(FRONT, 1.55)
    horn(p, [b - nr * .1, b + nr * .35 + Z * .08, b + nr * .55 + Z * .35], .22, "bone", 6)


def egg_stego(p):
    shell(p, lambda c, n, k, i: "cream" if k < 2 else "green_d" if (i * 5 + k * 3) % 7 == 0 else "green")
    for i, ph in enumerate((1.45, 1.9, 2.35, 2.8)):
        for th in (FRONT, -FRONT):
            w, h = .75, (.55, .75, .85, .8)[i]
            b, nr = epos(th, ph), enrm(th, ph)
            f = nr.cross(X)
            rim = [b - f * w * .3 - nr * .1, b - f * w * .55 + nr * h * .45, b + nr * h, b + f * w * .55 + nr * h * .45, b + f * w * .3 - nr * .1]
            m = b + nr * h * .4
            fs = []
            for k in range(5):
                fs += [(k, (k + 1) % 5, 5), (k, (k + 1) % 5, 6)]
            p.add(rim + [m + X * .14, m - X * .14], fs, lambda ce, no, k, i: "yellow" if k // 2 in (1, 2) else "orange")
    for s in (0, PI):
        for ph in (1.15, 1.6):
            spike(p, s, ph, .6, .2, "bone", 5, .3)


def egg_ptero(p):
    shell(p, grad("cream", "pink", "pink", "pink_d", seed=9, mix=.06))
    for s in (-1, 1):
        root = Vector((s * 1.1, .1, 2.2))
        rim = [Vector((s * q[0], q[1], q[2])) for q in ((1.0, .15, 1.1), (1.55, -.05, .8), (1.75, -.2, 1.5), (2.25, -.4, 1.35), (2.2, -.4, 2.1), (2.6, -.55, 2.4), (2.2, -.25, 3.35))]
        fan(p, root, rim, .14, lambda c, n, k, i: "purple" if k % 2 else "purple_l", (s * .3, 1, 0))
        horn(p, [Vector((s * 1.0, .1, 2.0)), Vector((s * 1.6, .0, 3.0)), Vector((s * 2.25, -.25, 3.5))], .18, "pink_d", 5)
    horn(p, [(0, .35, 3.6), (0, -.25, 4.2), (0, -1.0, 4.6)], .38, "yellow", 6, .5)
    for th, ph in ((FRONT, 1.5), (FRONT - .45, 1.95), (FRONT + .45, 1.95)):
        spot(p, th, ph, .24, "yellow", .1)


def egg_spino(p):
    shell(p, lambda c, n, k, i: "orange_l" if k < 2 else "navy_d" if k in (3, 6) and i % 2 else "navy")
    phs = [1.75, 2.05, 2.35, 2.7, PI]
    path = [(FRONT, a) for a in phs] + [(-FRONT, a) for a in phs[-2::-1]]
    hs = [.1, .5, .8, 1.0, 1.05, 1.0, .8, .5, .1]
    fin(p, [epos(t, a) - enrm(t, a) * .1 for t, a in path], [epos(t, a) + enrm(t, a) * h for (t, a), h in zip(path, hs)], .24, lambda c, n, k, i: "red" if k % 2 else "orange")
    for (t, a), h in list(zip(path, hs))[1:-1]:
        horn(p, [epos(t, a) - enrm(t, a) * .1, epos(t, a) + enrm(t, a) * (h + .2)], .15, "red_d", 4)
    for s in (0, PI):
        for i, ph in enumerate((1.0, 1.35, 1.7)):
            spike(p, s, ph, .4, .17, "bone", 4)


def egg_trex(p):
    shell(p, lambda c, n, k, i: "mouth" if k == 4 else "cream" if k < 3 else "red_d" if k in (6,) and i % 2 else "red", 11)
    up, lo = PI * 5 / 9, PI * 4 / 9
    band(p, up, .13, "red_d", 10)
    band(p, lo, .13, "red_d", 10)
    for th in circ(10, PI / 10):
        b = epos(th, up) + enrm(th, up) * .07
        horn(p, [b, b - Z * .42], .15, "white", 4)
    for s in (-1, 1):
        th, ph = FRONT - s * .42, 2.12
        eye(p, epos(th, ph), enrm(th, ph) + Y * .4, .27, cheap=True)
        lid(p, epos(th, ph), enrm(th, ph), .27, "red_d", .72, .35, 6)
    for y, z in ((.05, 3.85), (-.6, 3.6), (-1.05, 3.05)):
        horn(p, [(0, y, z - .1), (0, y - .3, z + .5)], .25, "orange", 4)


def egg_frost(p):
    shell(p, grad("ice_d", "ice_d", "ice", "ice", "snow", seed=6, mix=.12), 11, 9, .03, 5)
    ell(p, (0, 0, 3.42), (1.0, 1.0, .62), "snow", 10, 5)
    for i, th in enumerate(circ(8)):  # snow drips turning to icicles
        b = epos(th, 2.2) + enrm(th, 2.2) * .06
        horn(p, [b + Z * .25, b - Z * (.75 if i % 2 else .45) + enrm(th, 1.7) * .12], .27, "snow", 5)
    for i, th in enumerate(circ(6, .3)):
        shard(p, th, .8, 1.15 if i % 2 else .85, .24, "cyan", "cyan_l", 1.7)
    for x, y, h in ((0, 0, 1.0), (.42, -.1, .7), (-.42, -.1, .7)):
        crystal(p, (x, y, 3.75), (x * .9, y, 1), h, .2, "cyan_d", "cyan_l")


def egg_magma(p):
    shell(p, grad("rock", "rock_d", "rock", "rock", "rock_d", seed=11, mix=.4), 11, 9, .06, 8)
    for o in circ(4, .2):
        vein(p, [(o, .45), (o + .25, .8), (o - .1, 1.15), (o + .22, 1.55), (o - .05, 1.95), (o + .2, 2.35), (o, 2.8)], .09, "lava", .05)
        vein(p, [(o + .22, 1.55), (o + .6, 1.75), (o + .8, 1.45)], .07, "lava_l", .05)
    ell(p, (0, 0, 3.68), (.62, .62, .36), "lava", 7, 3)
    ell(p, (0, 0, 3.9), (.36, .36, .24), "lava_l", 6, 4)
    for s in (-1, 1):
        a = 0 if s > 0 else PI
        b, nr = epos(a, 2.35), enrm(a, 2.35)
        horn(p, [b - nr * .15, b + nr * .6 + Z * .1, b + nr * .8 + Z * .75, b + nr * .55 + Z * 1.25], .32, lambda c, n, k, i: "lava_l" if k == 2 else "lava" if k == 1 else "rock_d", 6)
    for i, th in enumerate(circ(5, .6)):
        horn(p, [epos(th, .8) - enrm(th, .8) * .1, epos(th, .8) + Vector((math.cos(th), math.sin(th), 1.3)) * .62], .3, "rock_d", 5)


def egg_crystal(p):
    f = {0: "cyan", 1: "purple_l", 2: "pink_l", 3: "cyan_l"}
    shell(p, lambda c, n, k, i: f[(i * 2 + k) % 4], 8, 6)
    pal = (("cyan", "cyan_l"), ("pink", "pink_l"), ("purple", "purple_l"))
    for i, th in enumerate(circ(8, .2)):
        shard(p, th, .72, (1.6, 1.0)[i % 2], (.34, .25)[i % 2], *pal[i % 3], 1.9)
    for i, th in enumerate(circ(3, .5)):
        shard(p, th, 2.5, .95, .24, *pal[i], .9)
    crystal(p, (0, 0, 3.7), (0, 0, 1), 1.0, .32, "cyan", "cyan_l", 6)


def egg_obsidian(p):
    shell(p, grad("obs_d", "obs", "obs_l", "obs", "obs_d", seed=14, mix=.3), 9, 7)
    band(p, 1.3, .13, "gold", 12, .12, 4)
    band(p, 2.05, .11, "gold", 12, .1, 4)
    for th in circ(4):
        nr = enrm(th, 1.66)
        crystal(p, epos(th, 1.5) + nr * -.05 - Z * .05, Z, .55, .2, "purple", "purple_l", 4)
    for i, th in enumerate(circ(7, .3)):
        spike(p, th, .85, 1.0 if i % 2 else .7, .27, lambda c, n, k, i: "obs_l" if i % 2 else "obs_d", 4, 2.0)
    for i, th in enumerate(circ(5)):
        spike(p, th, 2.6, .75, .22, lambda c, n, k, i: "obs_l" if i % 2 else "obs", 4, 1.5)
    crystal(p, (0, 0, 3.8), Z, .85, .24, "purple", "purple_l", 5)


def egg_void(p):
    shell(p, grad("void_d", "void", "void_d", "void", "void_l", seed=15, mix=.25), 10, 8)
    n = enrm(FRONT, 1.75)
    c = epos(FRONT, 1.75)
    ell(p, c, (.6, .42, .16), "purple_l", 8, 4, n)
    ell(p, c + n * .08, (.44, .32, .16), "cyan", 8, 3, n)
    ell(p, c + n * .17, (.11, .27, .12), "void_d", 6, 3, n)
    tilt = Vector((.32, .12, 1)).normalized()
    torus(p, (0, 0, 1.75), 2.0, .1, "purple", 14, 3, tilt, None, .1)
    for a in (.45, PI + .1, 5.0):
        q = tilt.to_track_quat("Z", "Y")
        ell(p, Vector((0, 0, 1.75)) + q @ Vector((2 * math.cos(a), 2 * math.sin(a), 0)), (.26, .26, .26), "cyan", 6, 4)
    for i, th in enumerate(circ(2, FRONT)):
        b, nr = epos(th, 2.4), enrm(th, 2.4)
        horn(p, [b - nr * .15, b + nr * .55 + Z * .25, b + nr * .65 + Z * .95, b + nr * .25 + Z * 1.45], .32, lambda c, n, k, i: ("void_l", "purple", "purple_l")[k], 6)
    for th in circ(5, .3):
        spike(p, th, .7, .75, .27, "void_l", 4, 1.9)
    # struts keep the ring visibly attached
    for a in (0, PI):
        horn(p, [epos(a, 1.4) - enrm(a, 1.4) * .1, Vector((2.0 * math.cos(a), 0, 1.75 - .32 * 2 * math.cos(a) * .95))], .16, "purple_d", 4)


def egg_astral(p):
    shell(p, grad("purple_d", "navy", "navy_d", "navy_d", "void", seed=17, mix=.15), 11, 9)
    band(p, .75, .12, "gold", 10, .1)
    for th, ph, r, k in ((FRONT - .75, 1.35, .28, 4), (FRONT + .75, 1.3, .32, 4), (FRONT + .55, 2.2, .24, 4), (FRONT + 1.7, 1.8, .34, 5), (FRONT - 1.7, 1.75, .34, 5), (FRONT + 2.7, 1.4, .3, 4), (FRONT + 2.9, 2.1, .28, 4)):
        star_on(p, th, ph, r, "gold_l", k, .38 if k == 4 else .45)
    # crescent moon on the front
    n = enrm(FRONT, 1.8)
    c = epos(FRONT, 1.8) + n * .02
    sx = Vector((1, 0, 0))
    up = n.cross(sx)
    outer = [c + sx * .62 * math.cos(a) + up * .62 * math.sin(a) for a in [PI * .25 + PI * 1.5 * i / 8 for i in range(9)]]
    inner = [c + sx * (.24 + .46 * math.cos(a)) + up * .46 * math.sin(a) for a in [PI * .32 + PI * 1.36 * i / 8 for i in range(9)]]
    vs = [q + n * .12 for q in outer] + [q + n * .12 for q in inner] + [q - n * .12 for q in outer] + [q - n * .12 for q in inner]
    fs = []
    for k in range(8):
        fs += [(k, k + 1, 10 + k, 9 + k), (18 + k, 19 + k, 28 + k, 27 + k), (k, k + 1, 19 + k, 18 + k), (9 + k, 10 + k, 28 + k, 27 + k)]
    fs += [(0, 9, 27, 18), (8, 17, 35, 26)]
    p.add(vs, fs, "gold")
    tilt = Vector((-.3, .2, 1)).normalized()
    torus(p, (0, 0, 3.0), 1.42, .09, "cyan", 12, 3, tilt)
    q = tilt.to_track_quat("Z", "Y")
    for a, col, r in ((1.0, "pink", .24), (3.3, "cyan_l", .2)):
        ell(p, Vector((0, 0, 3.0)) + q @ Vector((1.42 * math.cos(a), 1.42 * math.sin(a), 0)), (r, r, r), col, 6, 4)
    star(p, (0, 0, 4.25), Y, .5, .18, "gold_l")


def egg_celestial(p):
    shell(p, grad("pearl_d", "pearl", "pearl", "pearl", "pearl_d", seed=19, mix=.12), 10, 8)
    band(p, .95, .12, "gold", 9, .11)
    star_on(p, FRONT, 1.65, .58, "gold")
    ell(p, epos(FRONT, 1.65) + enrm(FRONT, 1.65) * .12, (.2, .2, .14), "cyan", 6, 3, enrm(FRONT, 1.65))
    for s in (-1, 1):
        for i, (l, dz, w) in enumerate(((1.5, 1.3, .3), (1.35, .72, .28), (1.05, .22, .24))):
            a = Vector((s * 1.15, -.25, 2.35 - .28 * i))
            e = a + Vector((s * l, -.35, dz))
            loft(p, [(*a, .12, .09), (*(a.lerp(e, .55) + Z * .14), w * 1.25, .09), (*e, .05, .04)],
                 ("white", "gold_l", "cyan_l")[i], 4, 2, cap=(0, .5), ref=Y)
    for i, th in enumerate(circ(5, PI / 5)):
        shard(p, th, .72, .85, .22, *(("cyan", "cyan_l"), ("pink", "pink_l"))[i % 2], 1.7)
    for th in circ(3, .0):
        b = epos(th, 2.72)
        horn(p, [b - Z * .1, b + Vector((math.cos(th) * .32, math.sin(th) * .32, .95))], .13, "gold_d", 4)
    torus(p, (0, 0, 4.5), .98, .14, "gold", 14, 3)
    crystal(p, (0, 0, 3.75), Z, .75, .22, "cyan", "cyan_l", 5)


EGGS = [egg_stone, egg_moss, egg_amber, egg_fern, egg_raptor, egg_trike, egg_stego, egg_ptero, egg_spino, egg_trex,
        egg_frost, egg_magma, egg_crystal, egg_obsidian, egg_void, egg_astral, egg_celestial]
EGG_LABELS = ["Stone", "Moss", "Amber", "Fern", "Raptor", "Trike", "Stego", "Ptero", "Spino", "T-Rex", "Frost Rex",
              "Magma Rex", "Crystal", "Obsidian", "Void Titan", "Astral", "Celestial Dino"]


# --------------------------------------------------------------- assemble and export
def tris(o):
    return len(o.data.polygons)


def realise(parts, mat, length=None, dino=None):
    lo = Vector((min(v[a] for p in parts for v in p.v) for a in range(3)))
    hi = Vector((max(v[a] for p in parts for v in p.v) for a in range(3)))
    scale = length / (hi.y - lo.y) if length else 1.0
    feet = [v.y for p in parts if p.name.startswith("Leg") for v in p.v if v.z < .3]
    shift = Vector((0, -(min(feet) + max(feet)) / 2 * scale if feet else 0, -lo.z * scale))
    objs = []
    role_mats = {role: role_material(dino, role) for role in ROLES[dino]} if dino else None
    role_of = {c: role for role, cols in ROLES[dino].items() for c in cols} if dino else None
    for p in parts:
        meshes, j = p.to_meshes(scale, shift, mat, p.name, role_mats, role_of)
        for name, me in meshes:
            o = bpy.data.objects.new(name, me)
            o.location = j
            bpy.context.scene.collection.objects.link(o)
            objs.append(o)
    return objs


def export(name, objs):
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    path = os.path.join(OUT, name)
    bpy.ops.export_scene.gltf(filepath=path + ".glb", export_format="GLB", use_selection=True, export_apply=True,
                              export_yup=True, export_animations=False, export_normals=True)
    bpy.ops.export_scene.fbx(filepath=path + ".fbx", use_selection=True, object_types={"EMPTY", "MESH"},
                             apply_scale_options="FBX_SCALE_ALL", bake_space_transform=True, mesh_smooth_type="FACE",
                             add_leaf_bones=False, bake_anim=False, path_mode="COPY", embed_textures=True)


def build_all(mat):
    made = []
    for name, fn in DINOS:
        parts, length = fn()
        objs = realise(parts, mat, length, name)
        root = bpy.data.objects.new(name, None)
        bpy.context.scene.collection.objects.link(root)
        for o in objs:
            o.parent = root
        if EXPORT:
            export(name, [root] + objs)
        total = sum(tris(o) for o in objs)
        assert total < 2500, (name, total)
        dims = [max((o.location + v.co)[a] for o in objs for v in o.data.vertices) - min((o.location + v.co)[a] for o in objs for v in o.data.vertices) for a in range(3)]
        print(f"BUILT {name} tris={total} size={[round(d, 2) for d in dims]} parts={[o.name for o in objs]}")
        for o in objs:  # free the exact names for the next model
            o.name = o.data.name = name + "." + o.name
        made.append((name[5:], root, dims))
    for i, fn in enumerate(EGGS):
        name = f"Egg_{i + 1}"
        p = Part(name)
        fn(p)
        o = realise([p], mat)[0]
        if EXPORT:
            export(name, [o])
        assert tris(o) < 600, (name, tris(o))
        print(f"BUILT {name} {EGG_LABELS[i]} tris={tris(o)} size={[round(d, 2) for d in o.dimensions]}")
        made.append((f"{i + 1} {EGG_LABELS[i]}", o, list(o.dimensions)))
    return made


# --------------------------------------------------------------- preview
def setup_render(w, h):
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "Standard"
    world = bpy.data.worlds.new("Preview")
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (.42, .52, .66, 1)
    bg.inputs["Strength"].default_value = .75
    sc.world = world
    for rot, e in (((math.radians(48), 0, math.radians(-30)), 2.6), ((math.radians(65), 0, math.radians(60)), .7)):
        l = bpy.data.lights.new("Sun", "SUN")
        l.energy = e
        lo = bpy.data.objects.new("Sun", l)
        lo.rotation_euler = rot
        sc.collection.objects.link(lo)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    cam.data.type = "ORTHO"
    cam.data.clip_end = 500
    sc.collection.objects.link(cam)
    sc.camera = cam
    return cam


def sheet(made, cam, path, yaw, rows, w, h, scale, tilt=14, labels=True):
    """Lay the models out on a wall facing the camera, which looks along +Y."""
    bpy.context.scene.render.resolution_x, bpy.context.scene.render.resolution_y = w, h
    temp = []
    tmat = bpy.data.materials.get("Label") or bpy.data.materials.new("Label")
    tmat.diffuse_color = (.02, .02, .05, 1)
    tmat.use_nodes = True
    next(n for n in tmat.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (.01, .01, .03, 1)
    by = {m[1]: m for m in made}
    for _, o, _ in made:
        o.location = (0, -999, 0)
    cr = Matrix.Rotation(math.radians(90 - tilt), 4, "X")
    up, right = cr @ Vector((0, 1, 0)), X
    for objs, z, gap in rows:
        x0 = -gap * (len(objs) - 1) / 2
        for i, o in enumerate(objs):
            o.rotation_mode = "XYZ"
            o.rotation_euler = (0, 0, PI + math.radians(yaw))
            o.location = right * (x0 + gap * i) + up * z
            if labels:
                cu = bpy.data.curves.new("L", "FONT")
                cu.body, cu.size, cu.align_x = by[o][0], .8, "CENTER"
                cu.materials.append(tmat)
                t = bpy.data.objects.new("L", cu)
                t.rotation_euler = cr.to_euler()
                t.visible_shadow = False
                t.location = right * (x0 + gap * i) + up * (z - 2.1) - (cr @ Z) * -8
                bpy.context.scene.collection.objects.link(t)
                temp.append(t)
    cam.rotation_euler = cr.to_euler()
    cam.location = (cr @ Z) * 100
    cam.data.ortho_scale = scale
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    for t in temp:
        bpy.data.objects.remove(t)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    os.makedirs(OUT, exist_ok=True)
    made = build_all(make_material())
    cam = setup_render(1600, 1300)
    D, E = [m[1] for m in made[:7]], [m[1] for m in made[7:]]
    sheet(made, cam, os.path.join(OUT, "preview_dinos_eggs.png"), 40,
          [(D[:4], 13.5, 10.5), (D[4:], 0.5, 14.5), (E[:9], -7.5, 4.9), (E[9:], -15, 5.4)], 1600, 1450, 46)
    if INSPECT:
        for tag, yaw in (("front", 40), ("side", 90), ("back", 215)):
            sheet(made, cam, os.path.join(INSPECT, f"dinos_{tag}.png"), yaw, [(D[:3], 7, 8), (D[3:6], 0, 9.3), (D[6:], -10.5, 1)], 1400, 1300, 28, 14, False)
        for tag, yaw in (("front", 20), ("back", 200)):
            sheet(made, cam, os.path.join(INSPECT, f"eggs_{tag}.png"), yaw, [(E[:6], 5, 5.2), (E[6:12], -1.5, 5.2), (E[12:], -8, 5.8)], 1600, 1050, 32, 14, False)
    print("DONE")


if __name__ == "__main__":
    main()
