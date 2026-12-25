"""Unique models for the rarest dinos and the four mounts.

Run headless:
  blender --background --factory-startup --python tools/blender/species_b.py
Optional, after `--`:
  --inspect DIR   also render large check views into DIR
  --only A,B      build only these ids (no preview sheet is written)
  --no-export     render only

Reuses the part builder, assembly, export and sheet code in dinos_eggs.py; this
file adds its own palette (still one small embedded image per model), surface
decoration helpers and the twelve species. Same contract: 1 unit = 1 stud,
faces +Y, feet at z=0, left is -X, every limb has its origin at its joint.

On mounts the saddle seat is the highest point of "Body", because the game seats
the rider at the top of that part. Necks and tall spikes go in Head and Tail.
"""
import bpy
import math
import os
import random
import re
import sys
import types
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))


def load_kit():
    """Load dinos_eggs.py as a private module without its trailing main() call,
    which would rebuild and re-export every base dino and egg."""
    path = os.path.join(HERE, "dinos_eggs.py")
    with open(path, encoding="utf-8") as fh:
        src = re.sub(r"(?m)^main\(\)\s*$", "", fh.read())
    kit = types.ModuleType("dino_kit")
    kit.__file__ = path
    exec(compile(src, path, "exec"), kit.__dict__)
    return kit


K = load_kit()
X, Y, Z, PI = K.X, K.Y, K.Z, K.PI
Part, loft, horn, ell, leaf, crystal, torus, star = K.Part, K.loft, K.horn, K.ell, K.leaf, K.crystal, K.torus, K.star
fan, fin, lid, teeth, biped_leg, quad_leg, arm, shield = K.fan, K.fin, K.lid, K.teeth, K.biped_leg, K.quad_leg, K.arm, K.shield
ARGS, OUT = K.ARGS, K.OUT
INSPECT = ARGS[ARGS.index("--inspect") + 1] if "--inspect" in ARGS else None
ONLY = ARGS[ARGS.index("--only") + 1].split(",") if "--only" in ARGS else None
EXPORT = "--no-export" not in ARGS
LIMIT = 5000

# --------------------------------------------------------------- palette
# Only this script's private copy of the kit is extended; the shared file is untouched.
K.PALETTE.update({
    "fr": "B4E6FF", "fr_b": "7FBEF2", "fr_d": "468CE6", "fr_dd": "2A55A8",
    "char": "46232A", "char_d": "2A1519", "char_l": "66383A", "ember": "FF3A0C", "fire": "FF6414", "hot": "FFF1A8",
    "cs": "6E5AD2", "cs_d": "46349E", "cs_l": "9C8CF0", "aqua": "5AFFE6", "aqua_l": "CFFFF7", "aqua_d": "1CC4C0",
    "gl": "28233A", "gl_d": "15121F", "gl_l": "57506F", "vio": "B450FF", "vio_l": "E0B0FF", "vio_d": "7420C8",
    "ab": "321460", "ab_d": "170A30", "ab_l": "56309A", "mag": "C83CFF", "mag_l": "F2B4FF", "mag_d": "8618C0",
    "as": "4650C8", "as_d": "2B3296", "as_dd": "181C58", "neb": "7E5CF2", "sky": "A0E6FF",
    "met": "5A3C5A", "met_d": "382338", "met_l": "82607E", "burn": "FF6EBE", "burn_l": "FFD0EA", "burn_d": "D62C8C",
    "cel": "F0F5FF", "cel_d": "C6D2F6", "cel_dd": "93A6E4", "au": "FFD75A", "au_d": "D99A1E", "au_l": "FFF0B0",
    "rg": "50BE5A", "rg_d": "2A8A4A", "rg_l": "A8E87C", "sun": "FFC83C",
    "tb": "5A82E6", "tb_d": "3A58B4", "tb_l": "9CB8FA", "ivory": "FFEBC8",
    "po": "FF8C46", "po_d": "D4562A", "po_l": "FFC08A", "pc": "6ED2FF", "pc_d": "2E93D6",
    "lea": "9A5630", "lea_d": "5E2F1C", "strap": "3B2418", "cloth": "D8324A", "steel": "8A90A4", "steel_d": "4E5366",
})
K.NAMES[:] = list(K.PALETTE)
K.GRID = 12
assert len(K.NAMES) <= K.GRID ** 2, len(K.NAMES)


# --------------------------------------------------------------- helpers
def V(*a):
    return Vector(a)


def rocky(*cols, seed=0, belly=None, bz=-.5):
    """Stable random facet colours."""
    def f(c, n, k, i):
        if belly and n.z < bz:
            return belly
        return random.Random(k * 1009 + i * 37 + seed * 7).choice(cols)
    return f


def shade(base, dark, belly, bz=-.4, tz=.45):
    def f(c, n, k, i):
        if n.z < bz:
            return belly
        return dark if n.z > tz else base
    return f


def skullc(base, dark, mouth="mouth"):
    return lambda c, n, k, i: mouth if n.z < -.75 else dark if n.z > .72 else base


def bands(*cols):
    """Colour a horn or loft ring by ring, holding the last colour."""
    return lambda c, n, k, i: cols[min(k, len(cols) - 1)]


class Skin:
    """A loft that remembers its surface so extras can sit exactly on it.
    at(u, deg): u counts rings; 0 = +X side, 90 = top (or back of an upright neck), 180 = -X."""

    def __init__(self, p, pts, col, n=10, sq=2.3, hi=1.0, lo=1.0, cap=(.35, .35), ref=X):
        loft(p, pts, col, n, sq, hi, lo, cap, ref)
        self.p, self.n, self.m = p, n, len(pts)
        C = [Vector(q[:3]) for q in pts]
        self.C, self.flip = C, (C[-1] - C[0]).y < -.3
        self.R = []
        for k, q in enumerate(pts):
            t = (C[min(k + 1, self.m - 1)] - C[max(k - 1, 0)]).normalized()
            side = (ref - t * ref.dot(t)).normalized()
            up = side.cross(t)
            ring = []
            for i in range(n):
                a = 2 * PI * (i + .5) / n - PI / 2
                sx, sz = K.sgnpow(math.cos(a), 2 / sq), K.sgnpow(math.sin(a), 2 / sq)
                ring.append(C[k] + side * sx * q[3] + up * sz * q[4] * (hi if sz > 0 else lo))
            self.R.append(ring)

    def pos(self, u, deg):
        a = math.radians(-deg if self.flip else deg)
        w = ((a + PI / 2) / (2 * PI) * self.n - .5) % self.n
        i, f = int(w) % self.n, w - int(w)
        k = max(0, min(self.m - 2, int(u)))
        g = u - k
        j = (i + 1) % self.n
        return self.R[k][i].lerp(self.R[k][j], f).lerp(self.R[k + 1][i].lerp(self.R[k + 1][j], f), g)

    def at(self, u, deg):
        p = self.pos(u, deg)
        nr = (self.pos(u, deg + 9) - self.pos(u, deg - 9)).cross(self.pos(min(u + .15, self.m - 1), deg) - self.pos(max(u - .15, 0), deg)).normalized()
        k = max(0, min(self.m - 2, int(u)))
        mid = self.C[k].lerp(self.C[k + 1], u - k)
        return p, nr if nr.dot(p - mid) > 0 else -nr

    # decorations ------------------------------------------------------------
    def seam(self, path, w, col, lift=.045):
        """Glowing crack along (u, deg) points."""
        pts = []
        for (u0, a0), (u1, a1) in zip(path, path[1:]):
            c = max(1, round(max(abs(u1 - u0) / .34, abs(a1 - a0) / 24)))
            pts += [(u0 + (u1 - u0) * s / c, a0 + (a1 - a0) * s / c) for s in range(c)]
        pts.append(path[-1])
        q = [self.at(*t) for t in pts]
        m = len(q) - 1
        loft(self.p, [(*(a + b * lift), w * (1 if 0 < k < m else .4), w) for k, (a, b) in enumerate(q)], col, 3, 2, cap=(0, 0))

    def spike(self, u, deg, h, r, col, lean=(0, 0, 0), n=5, flat=1.0, bend=0.0):
        a, nr = self.at(u, deg)
        d = (nr + Vector(lean)).normalized()
        pts = [a - nr * r * .5, a + d * h]
        if bend:
            pts.insert(1, a + (nr * .7 + d * .3) * h * .5)
            pts[2] = pts[1] + (d - Y * bend).normalized() * h * .6
        horn(self.p, pts, r, col, n, flat)

    def gem(self, u, deg, h, r, a="cyan", b="cyan_l", lean=(0, 0, 0), n=5):
        q, nr = self.at(u, deg)
        crystal(self.p, q - nr * r * .7, nr + Vector(lean), h + r * .7, r, a, b, n)

    def star(self, u, deg, R, col, pts=4, inner=.35, th=.09):
        q, nr = self.at(u, deg)
        star(self.p, q + nr * .02, nr, R, th, col, pts, inner)

    def bump(self, u, deg, r, h, col, seg=6, rings=3):
        q, nr = self.at(u, deg)
        ell(self.p, q, (r, r, h), col, seg, rings, nr)

    def crater(self, u, deg, r, rim, hole):
        q, nr = self.at(u, deg)
        torus(self.p, q + nr * .02, r, r * .32, rim, 7, 3, nr)
        ell(self.p, q, (r * .85, r * .85, .08), hole, 7, 2, nr)

    def drape(self, u0, u1, a0, a1, lift, col, edge=None, nu=2, na=6):
        """Armour plate, blanket or strap: a closed shell that hugs the surface."""
        verts, faces, tags = [], [], []
        for h in (lift, -.06):
            for i in range(nu + 1):
                for j in range(na + 1):
                    q, nr = self.at(u0 + (u1 - u0) * i / nu, a0 + (a1 - a0) * j / na)
                    verts.append(q + nr * h)
        W, H = na + 1, (nu + 1) * (na + 1)
        for i in range(nu):
            for j in range(na):
                a = i * W + j
                rim = i in (0, nu - 1) or j in (0, na - 1)
                faces += [(a, a + 1, a + W + 1, a + W), (H + a, H + a + 1, H + a + W + 1, H + a + W)]
                tags += [(1 if rim and nu > 2 else 0, j)] * 2
        for i in range(nu):
            for a in (i * W, i * W + na):
                faces.append((a, a + W, H + a + W, H + a))
                tags.append((1, 0))
        for j in range(na):
            for a in (j, nu * W + j):
                faces.append((a, a + 1, H + a + 1, H + a))
                tags.append((1, 0))
        self.p.add(verts, faces, (lambda c, n, k, i: edge if k else (col(c, n, k, i) if callable(col) else col)) if edge else col, tags)


def flame(p, base, d, h, w, cols=("lava_l", "fire", "ember"), sway=(0, 0, 0), n=4, flat=.5):
    """Tongue of fire with an S bend."""
    b, d, s = Vector(base), Vector(d).normalized(), Vector(sway)
    horn(p, [b - d * w * .4, b + d * h * .35 + s * h * .16, b + d * h * .7 - s * h * .1, b + d * h + s * h * .12], w, bands(*cols), n, flat)


def shard(p, c, d, L, w, col, edge=None, nrm=None, th=.3):
    """Flat razor blade from c along d, with a raised ridge and optional bright edge."""
    c, d = Vector(c), Vector(d).normalized()
    nr = Vector(nrm) if nrm else (X if abs(d.x) < .8 else Y)
    nr = (nr - d * nr.dot(d)).normalized()
    sd = nr.cross(d)
    if edge:
        g = 1.0
        rim = [c - sd * w * .75, c + d * L * .36 - sd * w * 1.32, c + d * L * 1.1, c + d * L * .36 + sd * w * 1.32, c + sd * w * .75]
        m = c + d * L * .4
        fs = [f for i in range(5) for f in ((i, (i + 1) % 5, 5), (i, (i + 1) % 5, 6))]
        p.add(rim + [m + nr * w * th * .45, m - nr * w * th * .45], fs, edge)
    rim = [c - sd * w * .55, c + d * L * .36 - sd * w, c + d * L, c + d * L * .36 + sd * w, c + sd * w * .55]
    m = c + d * L * .4
    fs = [f for i in range(5) for f in ((i, (i + 1) % 5, 5), (i, (i + 1) % 5, 6))]
    a, b = col if isinstance(col, tuple) else (col, col)
    p.add(rim + [m + nr * w * th, m - nr * w * th], fs, lambda ce, no, k, i: a if (k // 2) in (0, 1) else b)


def arc(p, c, R, nrm, a0, a1, r, col, steps=8, ref=X, taper=.25, ry=None):
    """Piece of a ring; angles in degrees around nrm starting at ref."""
    nr = Vector(nrm).normalized()
    u = (Vector(ref) - nr * nr.dot(Vector(ref))).normalized()
    w = nr.cross(u)
    w = w if w.z >= 0 else -w  # angles always climb upwards from ref
    pts = []
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        e = taper if i in (0, steps) else 1
        pts.append((*(Vector(c) + u * R * math.cos(a) + w * (ry or R) * math.sin(a)), r * e, r * e))
    loft(p, pts, col, 4, 2, cap=(.5, .5), ref=nr)


def orbit(c, R, nrm, deg, ref=X, ry=None):
    nr = Vector(nrm).normalized()
    u = (Vector(ref) - nr * nr.dot(Vector(ref))).normalized()
    w = nr.cross(u)
    w = w if w.z >= 0 else -w
    a = math.radians(deg)
    return Vector(c) + u * R * math.cos(a) + w * (ry or R) * math.sin(a)


def crescent(p, c, nrm, opening, R, th, col, edge=None):
    """Moon sickle facing nrm, horns pointing towards `opening`."""
    n = Vector(nrm).normalized()
    sx = Vector(opening)
    sx = (sx - n * sx.dot(n)).normalized()
    up = n.cross(sx)
    c = Vector(c)
    M = 10
    out = [c + (sx * math.cos(a) + up * math.sin(a)) * R for a in [PI * .2 + PI * 1.6 * i / M for i in range(M + 1)]]
    inn = [c + sx * R * (.36 + .76 * math.cos(a)) + up * R * .76 * math.sin(a) for a in [PI * .27 + PI * 1.46 * i / M for i in range(M + 1)]]
    W = M + 1
    # ridge down the middle makes it read as solid from every side
    mid = [a.lerp(b, .5) for a, b in zip(out, inn)]
    vs = out + inn + [q + n * th for q in mid] + [q - n * th for q in mid]
    fs, tg = [], []
    for k in range(M):
        for a, b in ((0, 2 * W), (2 * W, W), (W, 3 * W), (3 * W, 0)):
            fs.append((a + k, a + k + 1, b + k + 1, b + k))
            tg.append((0 if a in (0, 3 * W) else 1, k))
    for k in (0, M):
        fs.append((k, 2 * W + k, W + k, 3 * W + k))
        tg.append((0, k))
    p.add(vs, fs, lambda ce, no, k, i: (edge or col) if k else col, tg)


def glare(p, pos, out, r, iris, core="hot", socket="black", brow=None, drop=.62, tilt=.4, slit=True):
    """Fierce glowing eye: dark socket, bright iris, slit pupil, slanted brow."""
    pos, out = Vector(pos), Vector(out).normalized()
    ell(p, pos, (r * 1.16, r * 1.16, r * .95), socket, 8, 5, out)
    ell(p, pos + out * r * .5, (r * .92, r * .92, r * .6), iris, 8, 4, out)
    up = (Z - out * Z.dot(out)).normalized()
    side = up.cross(out)
    if slit:
        q = pos + out * r * 1.0
        v = [q + up * r * .72, q - up * r * .72, q + side * r * .22, q - side * r * .22, q + out * r * .2, q - out * r * .3]
        p.add(v, [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (0, 2, 5), (2, 1, 5), (1, 3, 5), (3, 0, 5)], "black")
        ell(p, pos + out * r * 1.0 + up * r * .36 + Y * r * .26, (r * .17, r * .17, r * .14), "white", 4, 2, out)
    else:
        ell(p, pos + out * r * .92, (r * .46, r * .46, r * .25), core, 6, 3, out)
    if brow:
        lid(p, pos, out, r, brow, drop, tilt)


def planet(p, c, r, col, ring=None, tilt=(.3, .2, 1), cols=None):
    ell(p, c, (r, r, r), bands(*cols) if cols else col, 6, 5, Vector(tilt))
    if ring:
        torus(p, c, r * 1.65, r * .17, ring, 9, 3, Vector(tilt), None, r * .08)


def pair():
    return (("L", -1), ("R", 1))


def quads(front, back):
    return (("FL", -1, *front), ("FR", 1, *front), ("BL", -1, *back), ("BR", 1, *back))


def saddle(b, y, z, w, L, seat="lea", trim="lea_d", metal="au"):
    """Seat whose flat top is at height z, plus pommel, cantle and stirrups."""
    loft(b, [(0, y - L * .5, z - .2, w * .92, .2), (0, y - L * .25, z - .22, w, .22), (0, y + L * .25, z - .22, w * .92, .22), (0, y + L * .5, z - .2, w * .6, .2)], seat, 8, 3.4, cap=(.1, .1))
    loft(b, [(-w * .86, y - L * .52, z - .22, .12, .17), (0, y - L * .58, z - .18, .13, .18), (w * .86, y - L * .52, z - .22, .12, .17)], trim, 6, 2.4, ref=Y, cap=(.6, .6))
    ell(b, (0, y + L * .52, z - .17), (.15, .15, .17), metal, 6, 4)
    for s in (-1, 1):
        ell(b, (s * w * .94, y, z - .28), (.1, .1, .06), metal, 6, 3, X * s)


def stirrup(b, s, x, y, z0, z1, strap="strap", metal="au"):
    loft(b, [(s * x, y, z0, .09, .035), (s * (x + .05), y, (z0 + z1) / 2, .09, .035), (s * (x + .03), y, z1 + .16, .09, .035)], strap, 4, 3, ref=Y, cap=(0, 0))
    torus(b, (s * (x + .06), y, z1), .17, .05, metal, 7, 3, X)


def rein(p, pts, r=.045, col="strap"):
    loft(p, [(*q, r, r) for q in pts], col, 3, 2, cap=(0, 0))


# --------------------------------------------------------------- Legendary
def frost_rex():
    """Hunched glacier beast: low head, mountain of ice on the shoulders, frozen beard."""
    S = shade("fr", "fr_b", "snow")
    b = Part("Body", (0, -.2, 3.2))
    sf = Skin(b, [(0, -1.8, 3.0, .75, .72), (0, -1.1, 3.15, 1.3, 1.2), (0, -.1, 3.6, 1.6, 1.55), (0, .9, 4.15, 1.72, 1.6), (0, 1.7, 4.45, 1.35, 1.3), (0, 2.2, 4.6, .95, 1.0)], S, 11)
    sf.drape(2.1, 4.5, -8, 188, .2, rocky("snow", "white", "snow", "ice"), None, 3, 8)
    for i in range(6):
        for a in (-6, 186):
            q, nr = sf.at(2.15 + i * .46, a)
            h = (.95, .55, 1.15, .7, .9, .5)[i]
            horn(b, [q + nr * .06 + Z * .15, q + nr * .12 - Z * h], .2, bands("snow"), 4)
    for u, a, h, r, c in ((2.1, 90, 1.5, .36, 0), (2.8, 90, 2.7, .5, 1), (3.5, 90, 2.1, .42, 0), (1.45, 90, 1.1, .3, 1), (.8, 90, .8, .24, 0),
                          (2.4, 58, 1.7, .36, 1), (2.4, 122, 1.8, .36, 0), (3.1, 50, 1.9, .38, 0), (3.1, 130, 1.65, .36, 1), (3.7, 62, 1.1, .28, 1), (3.7, 118, 1.2, .28, 0),
                          (1.7, 60, .95, .26, 0), (1.7, 120, 1.0, .26, 1)):
        sf.gem(u, a, h, r, *(("fr_d", "cyan_l") if c else ("cyan", "ice")), lean=(0, -.55, .25))
    t = Part("Tail", (0, -1.55, 3.05))
    ts = Skin(t, [(0, -1.2, 3.05, 1.0, .95), (0, -2.2, 2.8, .8, .74), (0, -3.2, 2.75, .56, .52), (0, -4.0, 3.0, .4, .38), (0, -4.5, 3.3, .34, .34)], S, 9)
    for u, h in ((.8, .8), (1.6, .7), (2.4, .6)):
        ts.gem(u, 90, h, .22, "fr_d", "cyan_l", lean=(0, -.5, 0))
    c = V(0, -4.7, 3.4)  # ice-star mace
    ell(t, c, (.5, .5, .5), rocky("cyan", "ice", "fr_d", seed=3), 7, 4)
    for d, h in (((0, -1, .3), 1.2), ((0, -.3, 1), 1.0), ((.9, -.5, .3), 1.0), ((-.9, -.5, .3), 1.0), ((.6, -.4, -.8), .8), ((-.6, -.4, -.8), .8)):
        crystal(t, c, d, h, .24, "cyan", "cyan_l")
    h = Part("Head", (0, 2.1, 4.7))
    hs = Skin(h, [(0, 1.6, 4.95, .8, .8), (0, 2.1, 5.1, 1.24, 1.2), (0, 3.0, 5.0, 1.3, 1.15), (0, 3.8, 4.75, 1.08, .88), (0, 4.6, 4.6, 1.0, .76), (0, 5.05, 4.5, .78, .56)], skullc("fr", "fr_b", "fr_dd"), 11, 2.8, lo=.5)
    hs.drape(1.0, 2.7, 35, 145, .12, rocky("snow", "white"), None, 2, 5)
    for s in (-1, 1):
        glare(h, (s * 1.08, 3.1, 5.35), (s * .85, .55, .08), .46, "cyan", brow="snow", drop=.66, tilt=.45, socket="fr_dd")
        # great curved ice horns
        horn(h, [(s * .85, 2.3, 5.75), (s * 1.65, 2.2, 6.25), (s * 2.05, 2.8, 6.7), (s * 1.95, 3.6, 7.0)], .36, bands("fr_d", "cyan", "cyan_l"), 6)
        ell(h, (s * .34, 5.02, 4.92), (.12, .12, .08), "fr_dd", 6, 3, (0, .5, 1))
        for y, l in ((3.75, .3), (4.15, .55), (4.55, .35), (4.9, .5)):
            horn(h, [(s * (1.0 - .16 * (y - 3.6)), y, 4.5), (s * (.98 - .16 * (y - 3.6)), y, 4.28 - l)], .13, "ice", 4)
    for i, (y, z, l) in enumerate(((3.9, 5.5, .6), (3.2, 6.05, .95), (2.45, 6.15, 1.2))):
        crystal(h, (0, y, z - .1), (0, -.45, 1), l, .24, *(("cyan", "ice"), ("fr_d", "cyan_l"))[i % 2])
    j = Part("Jaw", (0, 2.4, 4.4))
    loft(j, [(0, 2.0, 4.3, .9, .46), (0, 3.0, 4.05, 1.02, .55), (0, 4.0, 3.82, .86, .48), (0, 4.7, 3.75, .62, .36)], K.jawskin("fr_b"), 9, 2.7, hi=.3)
    teeth(j, .74, 3.55, 4.45, 3.95, 3, .26, .11, False, .16)
    for i, (x, y, l) in enumerate(((0, 4.7, 1.5), (-.32, 4.55, 1.15), (.32, 4.55, 1.2), (-.58, 4.2, .85), (.58, 4.2, .75), (0, 4.2, 1.15), (-.75, 3.7, .6), (.75, 3.7, .65), (-.3, 3.8, .8), (.3, 3.75, .7))):
        horn(j, [(x, y, 3.68), (x * 1.05, y + .06, 3.5 - l * .5), (x * .95, y - .06, 3.5 - l)], .2, bands("snow", "cyan_l") if i % 2 else bands("ice", "cyan"), 5)
    parts = [b, h, j, t]
    for n, s in pair():
        a = Part("Arm" + n, (s * 1.35, 1.5, 3.7))
        arm(a, s, (1.45, 1.5, 3.7), 1.5, "fr", "cyan", 3)
        crystal(a, (s * 1.55, 1.45, 3.7), (s * 1, -.2, .7), .8, .24, "cyan", "ice")
        l = Part("Leg" + n, (s * 1.1, -.35, 2.9))
        biped_leg(l, s, 1.18, -.35, 2.8, 1.5, "fr", "fr_d", "cyan_l")
        ell(l, (s * 1.18, -.45, .95), (.66, .7, .3), "snow", 8, 4)
        for q in range(5):
            a0 = 2 * PI * q / 5 + .3
            horn(l, [(s * 1.18 + .56 * math.cos(a0), -.45 + .6 * math.sin(a0), .95), (s * 1.18 + .62 * math.cos(a0), -.45 + .66 * math.sin(a0), .45)], .15, "snow", 4)
        crystal(l, (s * 1.75, -.15, 2.1), (s * .8, -.3, .8), .9, .24, "fr_d", "cyan_l")
        parts += [a, l]
    return parts, 9.5


def lava_drip(p, path, w):
    loft(p, [(*q, w * (1.25 if k == len(path) - 1 else 1), w * .6) for k, q in enumerate(path)], bands("lava_l", "fire", "ember"), 5, 2.2, cap=(.2, .6))


def magma_rex():
    """Walking volcano: crater on the back, bull horns, tail of cooling boulders."""
    R = rocky("char", "char_d", "char_l", "char", seed=4)
    b = Part("Body", (0, -.3, 3.1))
    sf = Skin(b, [(0, -1.8, 3.2, .85, .85), (0, -1.1, 3.25, 1.5, 1.4), (0, 0, 3.35, 1.78, 1.65), (0, 1.0, 3.75, 1.6, 1.5), (0, 1.6, 4.3, 1.2, 1.15), (0, 1.85, 4.9, 1.0, 1.0)],
              lambda c, n, k, i: "fire" if n.y > .62 and n.z < .35 and abs(c.x) < .7 else R(c, n, k, i), 9, 2.7)
    # volcano
    c = V(0, -.75, 4.5)
    axis = V(0, -.28, 1).normalized()
    pts = [(*(c + axis * h), r, r) for h, r in ((0, 1.5), (.6, 1.12), (1.15, .86), (1.5, .84))]
    loft(b, pts, rocky("char_d", "char", "char_l", seed=9), 9, 2, cap=(0, -.2))
    top = c + axis * 1.5
    torus(b, top, .7, .2, rocky("char_l", "char", seed=2), 9, 4, axis)
    ell(b, top + axis * .02, (.62, .62, .2), "lava_l", 8, 3, axis)
    for d, h in (((.05, -.45, 1), 2.3), ((-.5, -.2, 1), 1.6), ((.55, -.1, 1), 1.5), ((0, .35, 1), 1.2)):
        flame(b, top + V(d[0] * .5, d[1] * .5, 0), d, h, .38, ("lava_l", "fire", "ember"), (.6, 0, 0), 5, .8)
    for a in (.35, 1.9, 2.8, 4.1, 5.3):
        q = axis.to_track_quat("Z", "Y")

        def cone(h, r):
            return c + axis * h + q @ V(r * math.cos(a), r * math.sin(a), 0)
        lava_drip(b, [cone(1.6, .72), cone(1.2, .92), cone(.65, 1.16), cone(.3 if a > 3 else .1, 1.42)], .16)
    for s in (0, 1):
        f = (lambda a: 180 - a) if s else (lambda a: a)
        sf.seam([(1.0, f(55)), (1.4, f(25)), (1.2, f(-5)), (1.7, f(-30))], .085, "fire")
        sf.seam([(1.4, f(25)), (2.0, f(10)), (2.4, f(28)), (2.9, f(5)), (2.6, f(-22))], .085, "lava")
        sf.seam([(2.4, f(28)), (2.8, f(55)), (3.4, f(48))], .07, "lava_l")
        sf.seam([(2.9, f(5)), (3.5, f(15)), (4.2, f(-5))], .075, "fire")
        for u, a, h, r in ((3.2, 60, .8, .42), (3.8, 40, .7, .36), (2.6, 48, .6, .36)):
            sf.spike(u, f(a), h, r, bands("char_l", "fire"), (0, -.6, .2), 5)
    t = Part("Tail", (0, -1.6, 3.2))
    loft(t, [(0, -1.2, 3.2, .75, .72), (0, -2.6, 3.05, .55, .52), (0, -4.2, 3.35, .32, .3), (0, -5.0, 3.8, .12, .12)], bands("lava_l", "fire", "ember"), 6)
    for i, (y, z, r) in enumerate(((-1.75, 3.15, 1.0), (-2.65, 3.05, .8), (-3.4, 3.12, .64), (-4.05, 3.32, .5), (-4.55, 3.6, .36))):
        loft(t, [(0, y + r * .42, z, r * .86, r * .84), (0, y, z, r, r), (0, y - r * .36, z + .03, r * .82, r * .8)], rocky("char", "char_d", "char_l", seed=i), 7, 2.4, cap=(.1, .1))
        horn(t, [(0, y, z + r * .8), (0, y - .3 * r, z + r * 1.6)], .34 * r, bands("char_d"), 4)
    flame(t, (0, -4.85, 3.7), (0, -.8, .8), 1.4, .32, sway=(.5, 0, 0), n=5, flat=.8)
    h = Part("Head", (0, 1.8, 4.75))
    hs = Skin(h, [(0, 1.0, 5.4, .85, .8), (0, 1.5, 5.5, 1.4, 1.25), (0, 2.5, 5.45, 1.5, 1.2), (0, 3.3, 5.25, 1.3, .95), (0, 4.0, 5.15, 1.22, .82), (0, 4.4, 5.05, .95, .6)],
              lambda c, n, k, i: "ember" if n.z < -.75 else R(c, n, k, i), 10, 3.2, lo=.5)
    for s in (-1, 1):
        glare(h, (s * 1.24, 2.7, 5.75), (s * .85, .55, .08), .44, "lava_l", brow="char_d", drop=.58, tilt=.5, socket="ember")
        horn(h, [(s * 1.0, 1.9, 6.15), (s * 2.0, 1.8, 6.35), (s * 2.6, 2.35, 6.75), (s * 2.65, 3.1, 7.45)], .5, bands("char_d", "ember", "lava_l"), 7)
        torus(h, (s * 1.35, 1.87, 6.25), .47, .09, "fire", 7, 3, (s, -.1, .2))
        ell(h, (s * .42, 4.35, 5.4), (.15, .15, .1), "fire", 6, 3, (0, .5, 1))
        a = 0 if s > 0 else 180
        f = (lambda q: 180 - q) if s < 0 else (lambda q: q)
        hs.seam([(2.7, f(75)), (3.1, f(50)), (3.5, f(62)), (4.2, f(40))], .07, "fire")
    for y, z, k in ((3.5, 6.0, .7), (2.7, 6.5, 1), (1.9, 6.65, 1.1)):
        horn(h, [(0, y, z - .1), (0, y - .3 * k, z + .6 * k)], .34 * k, bands("char_l"), 4)
    teeth(h, 1.12, 3.1, 4.1, 4.86, 4, .28, .15, True, .26)
    j = Part("Jaw", (0, 1.9, 4.75))
    js = Skin(j, [(0, 1.5, 4.65, 1.05, .55), (0, 2.5, 4.4, 1.3, .68), (0, 3.6, 4.15, 1.24, .62), (0, 4.45, 4.15, 1.0, .48)], lambda c, n, k, i: "lava_l" if n.z > .7 else R(c, n, k, i), 9, 3, hi=.3)
    for s in (-1, 1):  # underbite tusks and molten drool
        horn(j, [(s * .88, 4.3, 4.2), (s * .98, 4.5, 4.75), (s * .9, 4.45, 5.35)], .24, bands("bone"), 5)
        for y in (3.2, 3.75):
            horn(j, [(s * 1.12, y, 4.25), (s * 1.14, y, 4.68)], .14, "bone", 4)
        lava_drip(j, [(s * .5, 4.62, 4.3), (s * .52, 4.78, 4.05), (s * .5, 4.72, 3.5 - .2 * s)], .13)
    parts = [b, h, j, t]
    for n, s in pair():
        a = Part("Arm" + n, (s * 1.3, 1.3, 3.7))
        arm(a, s, (1.42, 1.3, 3.7), 1.4, rocky("char", "char_d", "char_l", seed=5), "lava_l", 3)
        l = Part("Leg" + n, (s * 1.2, -.4, 2.8))
        biped_leg(l, s, 1.28, -.4, 2.8, 1.65, rocky("char", "char_l", "char_d", seed=6), "char_d", "lava_l")
        torus(l, (s * 1.28, -.58, .85), .44, .12, "fire", 8, 3, Z)
        ell(l, (s * 1.85, .0, 2.2), (.42, .34, .2), "char_l", 6, 3, (s, .2, .2))
        torus(l, (s * 1.8, .0, 2.2), .36, .08, "lava", 6, 3, (s, .2, .2))
        parts += [a, l]
    return parts, 9.5


def crystal_spino():
    """Low, long river dragon whose sail is a fan of standing crystal shards."""
    S = shade("cs", "cs_d", "aqua_l", -.45, .5)
    b = Part("Body", (0, -.2, 2.0))
    sf = Skin(b, [(0, -1.5, 1.95, .5, .48), (0, -.9, 2.0, .82, .78), (0, 0, 2.05, .95, .9), (0, .9, 2.2, .85, .8), (0, 1.5, 2.55, .6, .6), (0, 1.8, 3.0, .46, .48)], S, 9, 2.2)
    pal = (("aqua", "aqua_l"), ("cs_l", "vio_l"), ("aqua_d", "aqua"), ("pink", "pink_l"))
    hs = (.9, 1.6, 2.25, 2.75, 3.0, 2.85, 2.35, 1.7, 1.0)
    for i, l in enumerate(hs):
        f = i / 8
        q, nr = sf.at(.55 + f * 3.3, 90)
        lean = -.75 + 1.05 * f
        crystal(b, q - Z * .25, (0, lean, 1), l, .21 + .035 * l, *pal[i % 4], 5)
    for i in range(7):  # smaller shards fill the gaps on both sides
        for s in (-1, 1):
            q, nr = sf.at(.9 + i * .42, 90 - s * 26)
            crystal(b, q - nr * .15, (s * .5, -.65 + .16 * i, 1), .75 + .3 * math.sin(PI * i / 6), .15, *pal[(i + s) % 4], 4)
    for a, u in ((8, 1.3), (-5, 2.1), (12, 2.9), (172, 1.3), (185, 2.1), (168, 2.9)):
        sf.gem(u, a, .3, .15, *pal[(int(u * 2)) % 4])
    t = Part("Tail", (0, -1.3, 1.95))
    ts = Skin(t, [(0, -1.1, 1.95, .6, .58), (0, -1.9, 1.85, .48, .46), (0, -2.8, 1.85, .34, .33), (0, -3.6, 2.1, .2, .2), (0, -4.1, 2.4, .1, .1)], S, 8)
    for i in range(6):
        ts.gem(.6 + i * .52, 90, .85 - .05 * i, .16, *pal[i % 4], lean=(0, -.8, 0), n=4)
    for i, (d, l) in enumerate((((0, -1, .7), 1.5), ((0, -.5, 1), 1.1), ((0, -1, 0), 1.1), ((.5, -1, .5), .8), ((-.5, -1, .5), .8))):
        crystal(t, (0, -4.0, 2.35), d, l, .2, *pal[i % 4], 5)
    h = Part("Head", (0, 1.75, 2.9))
    hsk = Skin(h, [(0, 1.3, 3.35, .46, .44), (0, 1.7, 3.45, .74, .7), (0, 2.25, 3.42, .74, .64), (0, 2.8, 3.25, .48, .4), (0, 3.6, 3.18, .36, .28), (0, 4.2, 3.2, .44, .34), (0, 4.5, 3.18, .32, .24)], skullc("cs", "cs_d", "vio_d"), 10, 2.5, lo=.5)
    for s in (-1, 1):
        glare(h, (s * .6, 2.3, 3.66), (s * .88, .5, .12), .32, "aqua", brow="cs_d", drop=.66, tilt=.4, socket="cs_d")
        ell(h, (s * .2, 4.32, 3.46), (.07, .07, .05), "black", 6, 3)
        for i, (d, l, r) in enumerate((((s * .55, -1, .75), 1.5, .19), ((s * .95, -1, .35), 1.15, .16), ((s * 1.1, -.8, -.1), .75, .13))):
            crystal(h, (s * .5, 1.75, 3.7 - .15 * i), d, l, r, *pal[i % 4])
    crystal(h, (0, 2.0, 3.95), (0, -.8, 1), 1.25, .22, "pink", "pink_l")
    crystal(h, (0, 2.45, 3.9), (0, -.5, 1), .7, .17, "aqua", "aqua_l")
    crystal(h, (0, 4.25, 3.45), (0, .25, 1), .5, .13, "aqua", "aqua_l")
    for s in (-1, 1):
        for i in range(6):
            y = 2.95 + i * .27
            horn(h, [(s * .34, y, 3.1), (s * .35, y, 2.8)], .06, "white", 4)
    j = Part("Jaw", (0, 2.0, 3.0))
    loft(j, [(0, 1.8, 2.98, .5, .26), (0, 2.5, 2.84, .5, .3), (0, 3.3, 2.72, .32, .22), (0, 4.0, 2.68, .34, .2), (0, 4.3, 2.7, .24, .15)], K.jawskin("aqua_l"), 8, 2.6, hi=.3)
    teeth(j, .27, 3.2, 4.05, 2.76, 4, .16, .055, False)
    crystal(j, (0, 4.05, 2.6), (0, .3, -1), .5, .12, "aqua", "aqua_l")
    parts = [b, h, j, t]
    for n, s in pair():
        a = Part("Arm" + n, (s * .75, 1.05, 2.15))
        arm(a, s, (.82, 1.05, 2.15), 1.25, "cs", "aqua")
        crystal(a, (s * .95, .95, 2.0), (s * .8, -.7, .6), .75, .16, "aqua", "aqua_l")
        l = Part("Leg" + n, (s * .75, -.3, 1.9))
        biped_leg(l, s, .8, -.3, 1.85, .95, "cs", "cs_d", "aqua")
        for i, d in enumerate(((s, -.4, .7), (s, -.9, .1))):
            crystal(l, (s * 1.12, -.25, 1.45), d, .6, .14, *pal[i], 4)
        parts += [a, l]
    return parts, 7


# --------------------------------------------------------------- Mythic
def obsidian_trike():
    """Wide, crouched war machine of volcanic glass with a frill of razors."""
    G = rocky("gl", "gl_d", "gl_l", "gl", "gl_d", seed=3)
    glass = ("gl", "gl_l")
    b = Part("Body", (0, -.1, 1.6))
    sf = Skin(b, [(0, -1.9, 1.6, .6, .55), (0, -1.35, 1.7, 1.2, .95), (0, -.4, 1.8, 1.5, 1.15), (0, .6, 1.85, 1.45, 1.1), (0, 1.25, 1.95, 1.05, .9), (0, 1.6, 2.05, .7, .66)], G, 8, 2.0)
    for i, (u, l) in enumerate(((.7, .8), (1.3, 1.25), (1.95, 1.6), (2.6, 1.5), (3.2, 1.1))):
        q, nr = sf.at(u, 90)
        shard(b, q - Z * .15, (0, -.55, 1), l, .3, glass, "vio", X)
        for s in (-1, 1):
            q, nr = sf.at(u, 90 - 38 * s)
            shard(b, q - nr * .12, (s * .8, -.6, .8), l * .75, .23, glass, "vio_d", (s * -.6, 0, .8))
    for s in (0, 1):
        f = (lambda a: 180 - a) if s else (lambda a: a)
        sf.seam([(.8, f(20)), (1.3, f(-8)), (1.8, f(12)), (2.3, f(-14)), (2.9, f(6)), (3.6, f(-15))], .06, "vio")
        sf.seam([(1.8, f(12)), (2.0, f(35))], .05, "vio_l")
        sf.seam([(2.3, f(-14)), (2.1, f(-40))], .05, "vio_l")
    t = Part("Tail", (0, -1.7, 1.6))
    ts = Skin(t, [(0, -1.4, 1.6, .7, .62), (0, -2.1, 1.5, .5, .44), (0, -2.8, 1.5, .32, .3), (0, -3.4, 1.75, .16, .16)], G, 7, 2)
    for u, l in ((.6, .75), (1.3, .65), (2.0, .5)):
        q, nr = ts.at(u, 90)
        shard(t, q - Z * .1, (0, -.8, 1), l, .17, glass, "vio", X)
    for d, l in (((0, -1, .55), 1.3), ((.75, -1, .3), 1.05), ((-.75, -1, .3), 1.05)):
        shard(t, (0, -3.2, 1.68), d, l, .22, glass, "vio", (d[0] and .1, .3, 1))
    h = Part("Head", (0, 1.4, 2.0))
    n = V(0, .86, .38).normalized()
    q = n.to_track_quat("Z", "Y")
    c = V(0, 1.7, 2.55)
    for i in range(11):
        a = math.radians(-22 + 224 * i / 10)
        d = q @ V(math.cos(a), math.sin(a), 0)
        L = 1.75 + .55 * math.sin(max(0, a)) + (.35 if i % 2 == 0 else 0)
        shard(h, c + d * .45 - n * (.1 if i % 2 else 0), d - n * .12, L, .36, glass, "vio", n, .32)
    shield(h, c + n * .04, 1.05, .98, n, "vio_d", "gl_l", 10, .24, .2)
    hs = Skin(h, [(0, 1.45, 2.1, .7, .62), (0, 1.95, 2.15, 1.0, .84), (0, 2.6, 2.05, .94, .76), (0, 3.1, 1.85, .66, .56), (0, 3.45, 1.7, .42, .42), (0, 3.72, 1.42, .14, .2)],
              lambda ce, no, k, i: "vio_d" if no.z < -.75 else "gl_l" if k > 2 and (i + k) % 2 else G(ce, no, k, i), 8, 2.2, lo=.7)
    for s in (-1, 1):
        glare(h, (s * .82, 2.5, 2.28), (s * .86, .52, .1), .33, "vio", "vio_l", socket="gl_d", brow="gl_l", drop=.6, tilt=.5)
        # swept blade horns, purple tipped
        horn(h, [(s * .5, 2.35, 2.65), (s * .85, 2.75, 3.15), (s * .95, 3.6, 3.55), (s * .8, 4.55, 3.7)], .3, bands("gl_d", "gl_l", "vio"), 4, .8)
        shard(h, (s * .85, 1.95, 1.95), (s, -.1, -.35), 1.0, .24, glass, "vio", (0, 1, 0))
        ell(h, (s * .3, 3.42, 1.95), (.07, .07, .05), "vio", 6, 3, (s, .3, .3))
    horn(h, [(0, 3.0, 2.3), (0, 3.35, 2.85), (0, 3.85, 3.2)], .26, bands("gl_l", "vio"), 4, .7)
    hs.seam([(1.1, 90), (1.6, 78), (2.0, 98), (2.6, 85)], .05, "vio_l")
    j = Part("Jaw", (0, 1.9, 1.6))
    loft(j, [(0, 1.7, 1.58, .62, .34), (0, 2.4, 1.42, .68, .36), (0, 2.95, 1.28, .48, .28), (0, 3.35, 1.25, .2, .16)], lambda ce, no, k, i: "vio" if no.z > .7 else G(ce, no, k, i), 7, 2.3, hi=.4)
    shard(j, (0, 2.95, 1.15), (0, .4, -1), .55, .14, glass, "vio", X)
    parts = [b, h, j, t]
    for nme, s, y in quads((.95,), (-1.1,)):
        l = Part("Leg" + nme, (s * 1.05, y, 1.45))
        quad_leg(l, s, 1.18, y, 1.5, .5, rocky("gl", "gl_d", "gl_l", seed=len(nme) + s), "vio")
        shard(l, (s * 1.5, y, 1.1), (s * .8, -.35, .8), .95, .2, glass, "vio", (0, 1, 0))
        torus(l, (s * 1.18, y, .52), .46, .06, "vio", 8, 3, Z)
        parts.append(l)
    return parts, 7


def tentacle(p, pts, r0, r1, col, tip, n=6, suck=None):
    m = len(pts) - 1
    loft(p, [(*q, r0 + (r1 - r0) * k / m, r0 + (r1 - r0) * k / m) for k, q in enumerate(pts)], lambda c, nn, k, i: tip if k >= m - 1 else suck if suck and nn.z < -.35 else col, n, 2)


def void_titan():
    """A cyclops torn out of space: one huge eye, shattered portal, tentacle tail."""
    D = rocky("ab_d", "ab", "ab_d", "ab", "ab_l", seed=8)
    b = Part("Body", (0, -.5, 3.4))
    sf = Skin(b, [(0, -2.9, 3.1, .8, .75), (0, -2.2, 3.4, 1.4, 1.3), (0, -1.0, 3.8, 1.75, 1.6), (0, .4, 3.9, 1.95, 1.75), (0, 1.5, 4.2, 1.6, 1.55), (0, 2.1, 4.9, 1.15, 1.15), (0, 2.45, 5.6, .95, .95)], D, 9, 2.1)
    # torn hem: ragged strips that hang below the body
    for i in range(9):
        for a in (-28, 208):
            q, nr = sf.at(.5 + i * .5, a)
            L = (1.0, 1.7, 1.2, .8, 1.5, 1.0, 1.6, .9, 1.1)[i]
            shard(b, q + Z * .3 - nr * .1, (nr.x * .35, -.12 * (i % 3), -1), L, .32, ("ab_d", "ab"), "mag_d" if i % 2 else None, (1, 0, .2), .25)
    for s in (0, 1):  # glowing fractures
        f = (lambda a: 180 - a) if s else (lambda a: a)
        sf.seam([(.9, f(40)), (1.5, f(12)), (2.1, f(30)), (2.7, f(2)), (3.3, f(22)), (4.0, f(0)), (4.8, f(20))], .085, "mag")
        sf.seam([(2.1, f(30)), (2.4, f(58))], .07, "mag_l")
        sf.seam([(2.7, f(2)), (2.4, f(-22))], .07, "mag_l")
        sf.star(1.4, f(-2), .24, "mag_l")
        sf.star(2.35, f(12), .18, "cyan_l")
        sf.star(3.6, f(45), .22, "mag_l")
    for i, (u, h) in enumerate(((.9, 1.0), (1.6, 1.5), (2.3, 1.9), (3.0, 1.7), (3.7, 1.35), (4.5, 1.0))):
        q, nr = sf.at(u, 90)
        horn(b, [q - nr * .2, q + nr * h * .5, q + nr * h * .8 + V(0, -.75 * h, .1)], .36, bands("ab_l", "mag"), 5, .55)
    # shattered portal ring standing behind the shoulders, broken into arcs
    pc, pn = V(0, -1.35, 5.3), V(0, 1, .22)
    for a0, a1, r in ((-28, 22, .17), (32, 78, .2), (90, 128, .19), (138, 172, .17), (180, 206, .15)):
        arc(b, pc, 3.15, pn, a0, a1, r, "mag", 6)
        arc(b, pc, 2.82, pn, a0 + 3, a1 - 5, r * .5, "cyan", 5)
    for i, (a, R, L) in enumerate(((27, 3.5, .8), (84, 3.6, 1.0), (133, 3.55, .85), (176, 3.4, .7), (58, 3.75, .55), (112, 3.8, .55), (5, 3.65, .55), (156, 3.75, .5))):
        q = orbit(pc, R, pn, a)
        d = (q - pc).normalized()
        shard(b, q - d * L * .4, d, L, .24, ("ab_l", "mag"), "mag_l", pn, .7)
    t = Part("Tail", (0, -2.6, 3.2))
    ts = Skin(t, [(0, -2.3, 3.15, 1.0, .92), (0, -3.1, 2.75, .82, .76), (0, -3.9, 2.35, .62, .56), (0, -4.6, 2.2, .46, .42)], D, 8, 2.1)
    for i, pts in enumerate((((0, -4.4, 2.2), (.1, -5.3, 2.2), (.25, -6.1, 2.7), (.1, -6.5, 3.5), (-.25, -6.2, 4.2), (-.45, -5.6, 4.2), (-.4, -5.4, 3.8)),
                             ((.2, -4.4, 2.2), (.8, -5.1, 1.8), (1.6, -5.6, 1.6), (2.2, -5.6, 2.1), (2.2, -5.2, 2.6), (1.8, -5.0, 2.6)),
                             ((-.2, -4.4, 2.2), (-.8, -5.0, 1.6), (-1.7, -5.3, 1.2), (-2.4, -5.0, 1.5), (-2.5, -4.6, 2.0), (-2.1, -4.4, 2.1)),
                             ((0, -4.4, 2.0), (.1, -5.2, 1.3), (-.2, -6.0, .8), (-.5, -6.6, 1.1), (-.4, -6.8, 1.6), (-.1, -6.6, 1.8)))):
        tentacle(t, pts, .34, .07, "ab" if i % 2 else "ab_l", "mag", 6, "mag_d")
    ts.seam([(.3, 60), (.9, 85), (1.6, 65), (2.6, 95)], .07, "mag")
    ts.star(1.0, 15, .2, "mag_l")
    ts.star(1.0, 165, .2, "mag_l")
    h = Part("Head", (0, 2.55, 5.9))
    hs = Skin(h, [(0, 1.7, 6.3, .8, .8), (0, 2.2, 6.55, 1.45, 1.35), (0, 3.0, 6.6, 1.65, 1.5), (0, 3.7, 6.5, 1.5, 1.3), (0, 4.15, 6.4, 1.15, .95)], lambda c, n, k, i: "mag_d" if n.z < -.75 else D(c, n, k, i), 10, 2.3, lo=.62)
    e, o = V(0, 3.85, 6.95), V(0, 1, .16).normalized()  # the eye
    ell(h, e, (1.1, 1.02, .8), "ab_d", 12, 5, o)
    ell(h, e + o * .3, (.96, .88, .72), "mag_l", 12, 5, o)
    ell(h, e + o * .62, (.72, .72, .5), "mag", 12, 4, o)
    ell(h, e + o * .88, (.5, .5, .32), "cyan", 10, 4, o)
    q = e + o * 1.17
    up = (Z - o * o.z).normalized()
    h.add([q + up * .46, q - up * .46, q + X * .14, q - X * .14, q + o * .12, q - o * .25], [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (0, 2, 5), (2, 1, 5), (1, 3, 5), (3, 0, 5)], "black")
    ell(h, e + o * 1.08 + up * .34 + X * .3, (.13, .13, .09), "white", 5, 3, o)
    for s in (-1, 1):  # torn eyelids and crown of horns
        shard(h, (s * .1, 4.3, 7.75), (s * 1, -.1, -.22), 1.45, .3, ("ab_l", "ab"), None, (0, 1, .5), .6)
        shard(h, (s * .15, 4.35, 6.0), (s * 1, -.15, .35), 1.25, .22, ("ab", "ab_l"), None, (0, 1, -.3), .6)
        horn(h, [(s * .95, 2.5, 7.5), (s * 1.9, 2.1, 8.0), (s * 2.25, 2.0, 9.0), (s * 1.7, 2.3, 9.9)], .45, bands("ab_l", "mag_d", "mag"), 6)
        horn(h, [(s * 1.35, 2.5, 6.9), (s * 2.3, 1.9, 6.9), (s * 2.8, 1.4, 7.4)], .3, bands("ab_l", "mag"), 5)
        horn(h, [(s * .45, 2.4, 7.95), (s * .6, 1.9, 8.7), (s * .5, 1.8, 9.4)], .28, bands("ab_l", "mag"), 5)
        glare(h, (s * 1.52, 3.3, 6.35), (s, .5, 0), .17, "cyan", slit=False, socket="ab_d")
    j = Part("Jaw", (0, 2.7, 5.75))
    loft(j, [(0, 2.2, 5.65, .9, .48), (0, 3.1, 5.4, 1.15, .6), (0, 3.9, 5.2, 1.05, .52), (0, 4.4, 5.2, .75, .36)], lambda c, n, k, i: "mag" if n.z > .7 else D(c, n, k, i), 9, 2.4, hi=.3)
    for i in range(7):  # jagged grin
        a = PI * (i + .5) / 7
        x, y = .92 * math.cos(a), 3.45 + .95 * math.sin(a)
        horn(j, [(x, y, 5.2), (x, y + .04, 5.78 + .12 * (i % 2))], .15, "mag_l", 4)
    for x, y, l in ((0, 4.2, 1.1), (-.45, 4.0, .8), (.45, 4.0, .85), (-.75, 3.5, .6), (.75, 3.5, .55)):
        tentacle(j, [(x, y, 4.95), (x * 1.2, y + .15, 4.95 - l * .6), (x * 1.1, y - .05, 4.95 - l), (x * .8, y + .2, 4.85 - l * 1.25)], .17, .05, "ab_l", "mag", 5)
    parts = [b, h, j, t]
    for nme, s, y, z in quads((.95, 3.4), (-1.75, 3.1)):
        l = Part("Leg" + nme, (s * 1.35, y, z))
        x = s * 1.5
        ls = Skin(l, [(s * 1.35, y, z + .1, .62, .7), (x, y + .05, z * .7, .74, .82), (x, y, z * .47, .5, .54)], D, 7, 2.1, cap=(.3, .5))
        # the shin has broken away: a bright core shows through the gap
        loft(l, [(x, y, z * .5, .22, .22), (x, y, .9, .22, .22)], "mag_l", 5, 2)
        loft(l, [(x, y, 1.12, .46, .5), (x, y + .04, .6, .52, .58), (x, y + .08, .12, .66, .74), (x, y + .08, 0, .6, .68)], rocky("ab_d", "ab", "ab_l", seed=3), 7, 2.2, cap=(.4, 0))
        for i in (-1, 0, 1):
            horn(l, [(x + i * .36, y + .5, .24), (x + i * .44, y + 1.0, .2), (x + i * .46, y + 1.22, .02)], .2, bands("mag_d", "mag"), 5)
        for a in (.4, 2.0, 3.6, 5.2):
            d = V(math.cos(a), math.sin(a), 0)
            shard(l, V(x, y, z * .47) + d * .42, d * .25 - Z, .5, .2, ("ab_d", "ab_l"), None, d, .4)
        shard(l, (s * 1.95, y, z * .8), (s * .8, -.3, .9), .95, .24, ("ab_l", "ab"), "mag", (0, 1, 0), .4)
        parts.append(l)
    return parts, 11.5


# --------------------------------------------------------------- Secret
def astral_ptero():
    """The night sky on wings: moon crest, constellations, comet tail."""
    S = shade("as", "as_d", "sky", -.5, .4)
    b = Part("Body", (0, 0, 1.9))
    sf = Skin(b, [(0, -1.1, 1.45, .4, .4), (0, -.6, 1.6, .7, .68), (0, .05, 1.9, .84, .8), (0, .6, 2.35, .68, .66), (0, .85, 2.9, .48, .48), (0, .95, 3.3, .42, .42)], S, 10)
    for i, (u, a, R) in enumerate(((1.2, 60, .15), (1.8, 95, .2), (2.5, 75, .13), (2.9, 105, .17), (1.3, 122, .13), (3.5, 90, .14), (1.6, 15, .14), (1.6, 165, .14), (2.3, 32, .11), (2.3, 148, .11))):
        sf.star(u, a, R, "white" if i % 3 else "au", 4, .35, .06)
    torus(b, (0, .82, 2.8), .56, .09, "au", 10, 4, (0, .3, 1))
    crescent(b, (0, 1.2, 2.32), (0, 1, -.2), Z, .3, .1, "au", "au_l")
    t = Part("Tail", (0, -.95, 1.5))
    ts = Skin(t, [(0, -.75, 1.55, .42, .4), (0, -1.5, 1.35, .28, .26), (0, -2.3, 1.45, .17, .16), (0, -2.9, 1.75, .11, .11)], S, 8)
    star(t, (0, -3.1, 1.88), (0, -.35, 1), .62, .2, "au", 5, .45)
    ell(t, (0, -3.1, 1.88), (.2, .2, .27), "au_l", 6, 4, (0, -.35, 1))
    for i, (x, dz, L, c) in enumerate(((0, .5, 2.1, "sky"), (-.28, .3, 1.6, "neb"), (.28, .3, 1.6, "neb"), (-.12, .85, 1.35, "cyan"), (.12, .1, 1.35, "cyan"))):
        leaf(t, (x * .6, -3.0, 1.85), (x * 3.4, -3.0 - L, 1.85 + dz * L * .9), .27, bands(c, c, "white"), .05, bulge=.12)
    for y, z, r in ((-1.5, 1.42, .32), (-2.25, 1.5, .23)):
        torus(t, (0, y, z), r, .05, "au", 8, 3, (0, -1, .1))
    h = Part("Head", (0, .92, 3.15))
    loft(h, [(0, .55, 3.6, .46, .46), (0, .9, 3.68, .74, .72), (0, 1.4, 3.65, .72, .66), (0, 1.8, 3.52, .5, .44)], skullc("as", "as_d", "as_dd"), 10, 2.4, lo=.6)
    loft(h, [(0, 1.65, 3.5, .46, .4), (0, 2.3, 3.4, .32, .27), (0, 3.0, 3.3, .17, .16), (0, 3.55, 3.16, .05, .05)], lambda c, n, k, i: "as_dd" if n.z < -.75 else ("neb", "sky", "white")[min(k, 2)], 8, 2.4, lo=.5)
    # crescent moon crest carried on a swept fin
    horn(h, [(0, 1.15, 4.15), (0, .45, 4.7), (0, -.2, 4.95)], .4, bands("as_d", "neb"), 6, .45)
    crescent(h, (0, .1, 5.35), X, (0, .45, 1), .95, .2, "au", "au_l")
    star(h, (0, .38, 5.72), X, .38, .14, "white", 4, .35)
    for s in (-1, 1):
        glare(h, (s * .56, 1.35, 3.9), (s * .86, .52, .12), .32, "sky", brow="as_dd", drop=.72, tilt=.25, socket="as_dd")
        star(h, (s * .66, 1.55, 3.42), (s, .3, 0), .13, .06, "au", 4, .35)
        horn(h, [(s * .5, .95, 4.0), (s * .85, .3, 4.3), (s * .8, -.3, 4.75)], .17, bands("neb", "sky"), 5, .6)
    j = Part("Jaw", (0, 1.1, 3.3))
    loft(j, [(0, .95, 3.28, .44, .24), (0, 1.6, 3.14, .42, .25), (0, 2.3, 2.98, .26, .16), (0, 3.05, 2.88, .08, .07)], lambda c, n, k, i: "neb" if n.z > .7 else "sky", 8, 2.5, hi=.35)
    parts = [b, h, j, t]
    for n, s in pair():
        w = Part("Wing" + n, (s * .55, .35, 2.2))

        def P(x, y, lift=0.0):
            return V(s * x, y, 2.05 + .52 * x - .012 * x * x + lift)
        nr = V(-s * .46, 0, 1).normalized()
        wrist = P(2.2, 1.25)
        rim = [P(.4, .6), P(.4, -.95), P(1.0, -.95), P(1.55, -1.85), P(2.2, -1.15), P(2.95, -2.1), P(3.5, -1.05), P(4.45, -1.6), P(4.7, -.6), P(5.6, -.45)]
        cols = ("as", "as_d", "as_dd", "as_dd", "as_d", "as_dd", "as_d", "neb", "neb")
        fan(w, wrist, rim, .09, lambda c, no, k, i: "sky" if i == 2 else cols[k - 1], nr)
        for tip, r in ((rim[3], .1), (rim[5], .1), (rim[7], .09)):
            horn(w, [wrist, wrist.lerp(tip, .5), tip + (tip - wrist).normalized() * .18], r, bands("neb", "sky"), 4)
        loft(w, [(*P(.35, .5), .25, .25), (*P(1.3, 1.1), .2, .2), (*wrist, .22, .22)], "as", 7, ref=Y)
        horn(w, [P(2.1, 1.25), P(3.6, .95), P(4.8, .3), P(5.9, -.55)], .2, bands("as", "neb", "sky"), 6)
        torus(w, P(2.05, 1.23), .27, .08, "au", 8, 3, (s, 0, .3))
        ell(w, wrist + nr * .16, (.17, .17, .14), "cyan", 6, 4, nr)
        for i in (0, 1):
            horn(w, [P(2.1 + .22 * i, 1.35), P(2.15 + .3 * i, 1.8, .03)], .09, "au", 4)
        con = [P(.8, -.25), P(1.35, .3), P(1.75, -.45), P(2.45, -.35), P(3.0, .35), P(3.55, -.25), P(4.3, -.35), P(4.75, .0)]
        for (i, a), c in zip(enumerate(con), con[1:]):
            loft(w, [(*a, .035, .075), (*c, .035, .075)], "sky", 4, 2, ref=Y, cap=(0, 0))
        for i, a in enumerate(con):
            star(w, a, nr, (.2, .27, .17, .3, .2, .25, .18, .22)[i], .15, "au" if i in (1, 3, 5) else "white", 4, .35)
        for x, y in ((.75, .3), (1.2, -.8), (1.75, .5), (2.8, -.95), (2.55, .55), (3.75, .4), (4.0, -.75)):
            ell(w, P(x, y), (.055, .055, .1), "sky", 4, 2, nr)
        l = Part("Leg" + n, (s * .4, -.25, 1.35))
        x = s * .44
        loft(l, [(x, -.25, 1.5, .25, .3), (x, -.15, 1.0, .27, .32), (x, -.22, .55, .16, .18), (x, -.17, .15, .17, .18)], "as", 7)
        torus(l, (x, -.22, .5), .2, .06, "au", 7, 3)
        loft(l, [(x, -.37, .12, .18, .12), (x, 0, .16, .27, .16), (x, .32, .12, .28, .12)], "as_d", 7, 3)
        for i in (-1, 0, 1):
            horn(l, [(x + i * .17, .25, .12), (x + i * .2, .6, .04)], .085, "au", 4)
        parts += [w, l]
    planet(b, V(-1.0, -1.35, 3.3), .34, "burn", "au", (.4, .2, 1))
    planet(b, V(.95, -1.1, 2.75), .24, None, None, (.3, .2, 1), ("pc_d", "cyan", "white", "cyan", "pc_d"))
    return parts, 7.5


def meteor_rex():
    """Falling star with teeth: cratered hide wrapped in pink fire, debris in its wake."""
    R = rocky("met", "met_d", "met", "met_l", seed=12)
    fire = ("burn_l", "burn", "burn_d")
    fire2 = ("lava_l", "lava", "burn")
    b = Part("Body", (0, -.2, 3.3))
    sf = Skin(b, [(0, -1.7, 3.3, .8, .8), (0, -1.0, 3.4, 1.45, 1.35), (0, 0, 3.6, 1.8, 1.7), (0, 1.0, 4.0, 1.7, 1.55), (0, 1.6, 4.55, 1.2, 1.2), (0, 1.8, 5.15, .95, .95)], R, 9, 2.2)
    for u, a, r in ((2.0, 20, .42), (1.4, 48, .28), (2.8, -8, .3), (2.9, 42, .34), (2.0, 160, .42), (1.4, 132, .28), (2.8, 188, .3), (2.9, 138, .34), (1.2, 0, .24), (1.2, 180, .24)):
        sf.crater(u, a, r, "met_l", "burn" if r > .3 else "lava")
    for s in (0, 1):
        f = (lambda a: 180 - a) if s else (lambda a: a)
        sf.seam([(1.3, f(20)), (1.65, f(0)), (2.3, f(-12)), (2.6, f(8)), (3.3, f(18)), (4.2, f(0))], .08, "burn")
        sf.seam([(2.3, f(-12)), (2.1, f(-38))], .07, "lava")
    for i, (u, h) in enumerate(((.7, 1.1), (1.2, 1.5), (1.7, 1.9), (2.25, 2.2), (2.8, 2.1), (3.35, 1.8), (3.95, 1.4))):
        for s in (-1, 0, 1):
            q, nr = sf.at(u, 90 + 26 * s)
            flame(b, q, nr + V(0, -.95, .15), h * (1.2 if s == 0 else .85), .36, fire if (i + s) % 2 else fire2, (.5 * (-1) ** i, 0, 0), 5, .6)
    # hot belly plates
    sf.drape(1.6, 4.4, -118, -62, .07, bands("lava"), "burn", 3, 2)
    t = Part("Tail", (0, -1.5, 3.3))
    ts = Skin(t, [(0, -1.15, 3.3, 1.0, .95), (0, -2.1, 3.3, .8, .76), (0, -3.0, 3.5, .56, .54), (0, -3.8, 3.9, .38, .36)], R, 8, 2.2)
    for u, a, r in ((.8, 25, .26), (.8, 155, .26), (1.7, 5, .2), (1.7, 175, .2)):
        ts.crater(u, a, r, "met_l", "burn")
    for i, u in enumerate((.35, .9, 1.45, 2.0)):
        q, nr = ts.at(u, 90)
        flame(t, q, nr + V(0, -.9, .1), 1.3 - .12 * i, .27, fire if i % 2 else fire2, (.5 * (-1) ** i, 0, 0), 5, .6)
    m = V(0, -4.35, 4.3)  # the meteor itself on the tail tip
    ell(t, m, (.85, .85, .85), rocky("met", "met_l", "met_d", "lava", seed=5), 8, 6)
    for d, r in (((1, .2, .3), .3), ((-1, .2, .3), .3), ((.3, .3, 1), .28), ((-.4, -.1, -1), .26)):
        d = V(*d).normalized()
        torus(t, m + d * .8, r, .09, "met_l", 7, 4, d)
        ell(t, m + d * .76, (r * .85, r * .85, .08), "burn", 7, 3, d)
    back = V(0, -1, .62).normalized()
    for i, (x, z, L) in enumerate(((0, .1, 2.6), (.42, .3, 1.9), (-.42, .3, 2.0), (.3, -.35, 1.6), (-.3, -.35, 1.5), (0, .65, 1.7))):
        flame(t, m + V(x, -.35, z), back + V(x * .35, 0, z * .3), L, .42, fire if i % 2 else fire2, (.4 * (-1) ** i, 0, .2), 5, .8)
    for i, (x, y, z, r) in enumerate(((1.2, -5.0, 5.7, .44), (-1.35, -5.3, 5.1, .5), (.55, -6.0, 6.5, .34), (-.6, -6.3, 7.0, .28), (1.55, -5.9, 4.9, .3))):  # trailing chunks
        ell(t, (x, y, z), (r, r * .85, r * 1.1), rocky("met", "met_l", "met_d", seed=i), 6, 4, (.3, 1, .2))
        flame(t, V(x, y, z) + back * r * .6, back, r * 3.2, r * .75, fire, (.3, 0, 0), 4, .9)
    h = Part("Head", (0, 1.75, 5.0))
    hs = Skin(h, [(0, .9, 5.85, .8, .85), (0, 1.4, 5.95, 1.38, 1.35), (0, 2.4, 5.85, 1.42, 1.28), (0, 3.2, 5.6, 1.2, .98), (0, 4.1, 5.5, 1.05, .82), (0, 4.6, 5.42, .8, .58)], lambda c, n, k, i: "burn_d" if n.z < -.75 else R(c, n, k, i), 10, 2.5, lo=.5)
    for u, a, r in ((3.4, 60, .2), (3.0, 118, .24), (1.4, 12, .26), (1.4, 168, .26)):
        hs.crater(u, a, r, "met_l", "burn")
    for s in (-1, 1):
        glare(h, (s * 1.12, 2.55, 6.25), (s * .86, .52, .08), .5, "burn", "hot", socket="met_d", brow="met_l", drop=.6, tilt=.5)
        ell(h, (s * .38, 4.55, 5.85), (.13, .13, .09), "lava_l", 6, 3, (0, .5, 1))
        horn(h, [(s * 1.0, 2.0, 6.85), (s * 1.6, 1.35, 7.35), (s * 1.75, .5, 7.6), (s * 1.45, -.2, 8.2)], .4, bands("met_l", "burn_d", "burn"), 6)
        horn(h, [(s * 1.25, 2.0, 5.9), (s * 1.85, 1.3, 6.0), (s * 2.0, .7, 6.35)], .28, bands("met_l", "burn"), 5)
        f = (lambda q: 180 - q) if s < 0 else (lambda q: q)
        hs.seam([(2.5, f(80)), (3.0, f(55)), (3.7, f(68)), (4.4, f(45))], .065, "burn")
    for i, (y, z, L) in enumerate(((2.95, 6.75, .9), (2.4, 7.0, 1.5), (1.85, 7.15, 2.1), (1.3, 7.1, 2.2), (.9, 6.6, 1.7))):
        for x in ((0,) if i in (0, 4) else (-.38, 0, .38)):
            flame(h, (x, y, z - .1 - abs(x) * .3), (x * .4, -.8, 1), L * (1.2 if x == 0 else .85), .36, fire if (i + (x == 0)) % 2 else fire2, (.5 * (-1) ** i, 0, 0), 5, .6)
    teeth(h, 1.0, 3.05, 4.35, 5.18, 5, .32, .14, True, .3)
    j = Part("Jaw", (0, 2.0, 5.1))
    loft(j, [(0, 1.55, 5.0, 1.0, .52), (0, 2.55, 4.78, 1.1, .6), (0, 3.6, 4.52, .92, .5), (0, 4.3, 4.42, .62, .36)], lambda c, n, k, i: "hot" if n.z > .7 else R(c, n, k, i), 9, 2.7, hi=.3)
    teeth(j, .8, 3.15, 4.1, 4.62, 4, .26, .12, False, .2)
    for x, y in ((0, 4.3), (-.4, 4.0), (.4, 4.0)):
        horn(j, [(x, y, 4.2), (x, y + .1, 3.65)], .2, bands("met_l"), 5)
    parts = [b, h, j, t]
    for n, s in pair():
        a = Part("Arm" + n, (s * 1.35, 1.35, 3.9))
        arm(a, s, (1.45, 1.35, 3.9), 1.35, R, "burn", 3)
        flame(a, (s * 1.65, 1.3, 3.85), (s * .8, -.9, .7), .95, .24, fire, (0, 0, .3), 5, .7)
        l = Part("Leg" + n, (s * 1.15, -.3, 3.0))
        biped_leg(l, s, 1.22, -.3, 2.9, 1.55, rocky("met", "met_d", "met_l", seed=8), "met_d", "burn")
        torus(l, (s * 1.8, -.1, 2.3), .27, .09, "met_l", 7, 4, (s, 0, .2))
        ell(l, (s * 1.77, -.1, 2.3), (.24, .24, .1), "lava", 7, 3, (s, 0, .2))
        for i, y in enumerate((-.75, -.55, -.3)):
            flame(l, (s * (1.5 + .1 * i), y, .75), (s * .4, -.8, .8), .8, .2, fire if i % 2 else fire2, (.3, 0, 0), 4, .7)
        parts += [a, l]
    return parts, 10


# --------------------------------------------------------------- Celestial
def feather(p, a, d, L, w, nrm, cols):
    """Flat ridged feather lying in the plane of nrm; three colours give a barred one."""
    a, d = Vector(a), Vector(d).normalized()
    nr = Vector(nrm).normalized()
    sd = nr.cross(d).normalized()
    long = len(cols) > 2
    verts = [a - sd * w * .4, a + sd * w * .4]
    for f, g in ((.35, 1), (.75, .86)) if long else ((.5, 1),):
        q = a + d * L * f
        verts += [q - sd * w * g, q + sd * w * g, q + nr * .07, q - nr * .07]
    verts.append(a + d * L)
    T, faces, tags = len(verts) - 1, [], []
    for ridge in (4, 5):
        faces += [(0, ridge, 2), (0, 1, ridge), (1, 3, ridge)]
        tags += [(0, 0)] * 3
        if long:
            faces += [(2, ridge, ridge + 4, 6), (ridge, 3, 7, ridge + 4)]
            tags += [(1, 0)] * 2
        e = 4 if long else 0
        faces += [(2 + e, ridge + e, T), (ridge + e, 3 + e, T)]
        tags += [(2 if long else 1, 0)] * 2
    p.add(verts, faces, bands(*cols), tags)


def angel_wing(p, s):
    root, elbow, hand = V(s * 1.0, -.35, 5.0), V(s * 2.5, -1.0, 7.0), V(s * 3.9, -1.5, 7.9)
    n = (elbow - root).cross(hand - root).normalized()
    out = V(s, -.38, 0).normalized()

    def dirn(deg):
        a = math.radians(deg)
        v = out * math.cos(a) + Z * math.sin(a)
        return (v - n * v.dot(n)).normalized()
    m = n if n.y > 0 else -n
    for i in range(8):  # long flight feathers, tipped with gold
        f = i / 7
        a = hand.lerp(elbow, f / .6) if f < .6 else elbow.lerp(root, (f - .6) / .4 * .8)
        feather(p, a - m * .07, dirn(62 - 108 * f), 3.5 - 1.5 * f, .36, n, ("white", "cel", "au"))
    for i in range(7):
        f = i / 6
        a = hand.lerp(elbow, f / .55) if f < .55 else elbow.lerp(root, (f - .55) / .45 * .85)
        feather(p, a + m * .05, dirn(50 - 105 * f), 2.0 - .7 * f, .31, n, ("cel_d", "sky"))
    for i in range(6):
        f = i / 5
        a = hand.lerp(elbow, f / .5) if f < .5 else elbow.lerp(root, (f - .5) / .5 * .85)
        feather(p, a + m * .15, dirn(35 - 95 * f), 1.1 - .3 * f, .27, n, ("au", "au_l"))
    loft(p, [(*(root - out * .3), .34, .34), (*root.lerp(elbow, .5), .3, .3), (*elbow, .27, .27), (*hand, .2, .2), (*(hand + dirn(50) * .5), .08, .08)], "white", 6, ref=Y)
    ell(p, elbow + m * .2, (.27, .27, .2), "au", 7, 4, m)
    crystal(p, elbow + m * .25, m, .35, .15, "cyan", "cyan_l")


def celestial_titan():
    """The rarest: pearl titan in gold plate, sun halo, angel wings, its own planets."""
    S = shade("cel", "white", "cel_d", -.45, .5)
    b = Part("Body", (0, -.5, 3.4))
    sf = Skin(b, [(0, -2.9, 3.2, .8, .78), (0, -2.2, 3.4, 1.4, 1.35), (0, -1.0, 3.6, 1.72, 1.62), (0, .3, 3.65, 1.72, 1.65), (0, 1.3, 4.0, 1.42, 1.4), (0, 1.95, 4.9, 1.0, 1.05), (0, 2.3, 6.0, .76, .8), (0, 2.5, 6.9, .68, .7)], S, 12, 2.3)
    # gold plate: chest, flanks, spine, neck rings
    sf.drape(3.2, 4.9, -150, -30, .12, "au", "au_l", 3, 5)
    sf.drape(1.0, 1.55, -30, 210, .1, "au", None, 1, 9)
    sf.drape(2.75, 3.15, -40, 220, .1, "au", None, 1, 9)
    for u in (5.3, 5.75, 6.2):
        k = int(u)
        c = sf.C[k].lerp(sf.C[k + 1], u - k)
        torus(b, c, (1.0, .9, .82)[int((u - 5.3) / .44)], .12, "au" if u != 5.75 else "au_l", 11, 3, sf.C[k + 1] - sf.C[k])
    q, nr = sf.at(4.15, -90)
    star(b, q + nr * .16, nr, .85, .2, "au_l", 8, .5)
    crystal(b, q + nr * .2, nr, .45, .36, "cyan", "cyan_l", 6)
    for i, (u, L) in enumerate(((.5, .9), (1.1, 1.15), (1.75, 1.35), (2.4, 1.35), (3.05, 1.2), (3.7, 1.05), (4.4, .85))):
        q, nr = sf.at(u, 90)
        shard(b, q - nr * .15, nr + V(0, -.7, .1), L, .32, ("au", "au_l"), None, X, .5)
        if i % 2:
            crystal(b, q + nr * .05 + V(.0, .22, 0), nr + V(0, -.3, 0), .5, .15, "cyan", "cyan_l")
    for u, a, R in ((1.95, 12, .3), (2.3, 38, .2), (.7, 20, .2), (3.7, 20, .22)):
        sf.star(u, a, R, "au")
        sf.star(u, 180 - a, R, "au")
    for s in (-1, 1):
        angel_wing(b, s)
    t = Part("Tail", (0, -2.6, 3.2))
    ts = Skin(t, [(0, -2.35, 3.2, 1.0, .95), (0, -3.3, 2.8, .78, .74), (0, -4.2, 2.65, .54, .52), (0, -5.0, 2.95, .34, .34), (0, -5.5, 3.45, .22, .22)], S, 9)
    for u, w in ((.7, .28), (1.7, .24), (2.7, .2)):
        ts.drape(u, u + w, 0, 360, .08, "au", None, 1, 9)
    for u in (.35, 1.3, 2.25):
        q, nr = ts.at(u, 90)
        shard(t, q - nr * .1, nr + V(0, -.8, 0), .8, .22, ("au", "au_l"), None, X, .5)
    tip = V(0, -5.55, 3.5)
    for i, a in enumerate((-64, -40, -20, 0, 20, 40, 64)):  # peacock fan of star feathers
        r = math.radians(a)
        d = V(math.sin(r), -.62 * math.cos(r), .8 * math.cos(r) + .1).normalized()
        L = 2.5 - .012 * abs(a) - (.0 if i % 2 else .25)
        nn = V(0, .8, .62)
        feather(t, tip, d, L, .27, nn, ("cel", "sky" if i % 2 else "cel_d", "au"))
        e = tip + d * L
        star(t, e, nn, .34, .13, "au_l" if i % 2 else "au", 4, .38)
    ell(t, tip, (.32, .32, .32), "au", 8, 5)
    h = Part("Head", (0, 2.55, 6.9))
    hs = Skin(h, [(0, 1.95, 7.35, .7, .72), (0, 2.35, 7.5, 1.1, 1.1), (0, 3.1, 7.45, 1.12, 1.02), (0, 3.8, 7.25, .86, .72), (0, 4.4, 7.15, .74, .58), (0, 4.75, 7.1, .54, .42)], skullc("cel", "white", "cel_dd"), 11, 2.5, lo=.6)
    hs.drape(1.7, 4.6, 62, 118, .1, "au", None, 3, 2)  # gold face guard
    hs.gem(2.0, 90, .5, .24, "cyan", "cyan_l", n=6)
    for s in (-1, 1):
        glare(h, (s * .9, 3.05, 7.75), (s * .87, .5, .1), .44, "cyan", brow="au", drop=.82, tilt=.25, socket="cel_dd")
        ell(h, (s * .24, 4.68, 7.42), (.08, .08, .06), "cel_dd", 6, 3, (0, .4, 1))
        horn(h, [(s * .65, 2.4, 8.25), (s * 1.25, 1.9, 8.8), (s * 1.45, 1.75, 9.6), (s * 1.05, 2.1, 10.4)], .3, bands("au_d", "au", "au_l"), 6)
        horn(h, [(s * 1.25, 1.9, 8.8), (s * 1.9, 1.95, 9.15), (s * 2.1, 2.15, 9.75)], .19, bands("au", "au_l"), 5)
        for i, (d, L) in enumerate((((s, -.55, .35), 1.05), ((s, -.7, -.05), .85), ((s * .8, -.8, -.4), .65))):  # ear feathers
            feather(h, (s * .95, 2.45, 7.55 - .16 * i), d, L, .2, (0, 1, .3), ("cel_d", "white", "au"))
    # sun halo with rays, standing behind the head
    c, n = V(0, 1.75, 8.3), V(0, 1, .12).normalized()
    torus(h, c, 1.75, .15, "au", 20, 4, n)
    torus(h, c, 1.42, .07, "au_l", 16, 3, n)
    for i in range(16):
        d = (orbit(c, 1, n, i * 22.5) - c)
        if d.z < -.72:
            continue
        shard(h, c + d * 1.82, d, 1.05 if i % 2 == 0 else .6, .19, ("au_l", "au"), None, n, .55)
    # orbit track with planets and stars
    on = V(.38, .8, .62).normalized()
    torus(h, c, 3.3, .055, "au_l", 24, 3, on)
    for a, r, cols, ring in ((20, .42, ("po_d", "po", "ivory", "po", "po_d"), "au_l"), (152, .34, ("tb_d", "cyan", "white", "cyan", "tb_d"), None), (262, .24, ("burn_d", "burn", "burn_l", "burn", "burn_d"), None), (88, .28, ("neb", "vio_l", "neb", "vio_l", "neb"), "sky")):
        planet(h, orbit(c, 3.3, on, a), r, None, ring, (.35, .3, 1), cols)
    for i, a in enumerate((-18, 54, 122, 186, 222, 300)):
        q = orbit(c, 3.3, on, a)
        star(h, q, V(0, 1, .2), .32 if i % 2 else .42, .15, "au" if i % 2 else "white", 5, .45)
    j = Part("Jaw", (0, 2.75, 6.95))
    loft(j, [(0, 2.4, 6.85, .74, .38), (0, 3.2, 6.7, .8, .42), (0, 4.0, 6.6, .6, .33), (0, 4.5, 6.6, .4, .24)], K.jawskin("cel_d"), 9, 2.6, hi=.35)
    for x, y, L in ((0, 4.25, 1.25), (-.24, 4.0, .9), (.24, 4.0, .9)):  # golden beard
        horn(j, [(x, y, 6.42), (x * 1.3, y + .12, 6.4 - L * .55), (x * .8, y + .3, 6.4 - L)], .18, bands("au", "au_l"), 5, .8)
    parts = [b, h, j, t]
    for nme, s, y, z in quads((.95, 3.2), (-1.75, 3.1)):
        l = Part("Leg" + nme, (s * 1.2, y, z - .1))
        x = s * 1.28
        quad_leg(l, s, 1.28, y, z, .66, "cel", "au")
        loft(l, [(x, y + .02, 1.18, .66, .7), (x, y + .02, .72, .68, .74), (x, y + .05, .36, .76, .82)], bands("au", "au_d"), 8, 2.6, cap=(0, 0))
        torus(l, (x, y + .02, 1.2), .66, .1, "au_l", 8, 3, Z, .7)
        shard(l, (x + s * .6, y, 1.15), (s * .55, -.35, 1), .95, .24, ("au", "au_l"), None, (0, 1, 0), .5)
        star(l, (x + s * .72, y, 2.15), (s, 0, .15), .27, .1, "au", 4, .35)
        crystal(l, (x, y + .7, .88), (0, 1, .1), .24, .17, "cyan", "cyan_l")
        parts.append(l)
    return parts, 12


# --------------------------------------------------------------- mounts
def mount_raptor():
    """Lean racing raptor in full gallop pose, war paint and feather mane."""
    S = shade("rg", "rg_d", "ivory", -.4, .5)
    b = Part("Body", (0, -.1, 2.5))
    sf = Skin(b, [(0, -1.35, 2.45, .5, .48), (0, -.8, 2.45, .82, .76), (0, .1, 2.45, .92, .85), (0, 1.0, 2.5, .8, .76), (0, 1.5, 2.6, .55, .55)], S, 10, 2.5)
    sf.drape(.75, 2.75, 0, 180, .07, "cloth", "sun", 3, 6)
    sf.drape(1.9, 2.1, -180, 180, .1, "strap", None, 1, 10)
    saddle(b, .2, 3.6, .56, 1.45)
    for s in (-1, 1):
        stirrup(b, s, .98, .3, 2.75, 1.75)
        for u in (1.0, 1.4):
            sf.spike(u, 12 if s > 0 else 168, .06, .16, "sun", n=6)
    t = Part("Tail", (0, -1.2, 2.45))
    ts = Skin(t, [(0, -1.0, 2.45, .56, .54), (0, -1.9, 2.4, .42, .4), (0, -2.8, 2.5, .27, .25), (0, -3.5, 2.75, .13, .13)], S, 9)
    for u in (.7, 1.3, 1.9):
        ts.drape(u, u + .22, 10, 170, .03, "sun", None, 1, 4)
    for i, x in enumerate((-.7, -.35, 0, .35, .7)):
        leaf(t, (x * .1, -3.25, 2.66), (x, -4.45 + abs(x) * .5, 3.15 - abs(x) * .2), .2, bands("rg_l" if i % 2 else "sun", "sun" if i % 2 else "cloth"), .08)
    h = Part("Head", (0, 1.4, 2.7))
    loft(h, [(0, 1.2, 2.6, .55, .55), (0, 1.6, 3.0, .46, .5), (0, 1.85, 3.6, .4, .44), (0, 2.05, 4.05, .4, .42)], S, 9)
    loft(h, [(0, 1.6, 4.25, .42, .42), (0, 1.95, 4.3, .66, .64), (0, 2.5, 4.25, .66, .6), (0, 3.1, 4.08, .46, .4), (0, 3.7, 3.98, .36, .28), (0, 4.0, 3.94, .26, .2)], skullc("rg", "rg_d"), 10, 2.5, lo=.5)
    for s in (-1, 1):
        glare(h, (s * .54, 2.55, 4.46), (s * .88, .46, .1), .28, "sun", brow="rg_d", drop=.66, tilt=.4, socket="rg_d")
        ell(h, (s * .15, 3.92, 4.13), (.05, .05, .04), "black", 5, 3)
        loft(h, [(s * .5, 2.75, 4.0, .05, .13), (s * .34, 3.5, 3.9, .05, .1)], "sun", 4, 2.4)
        rein(h, [(s * .42, 3.3, 3.85), (s * .72, 2.5, 3.75), (s * .66, 1.8, 3.55), (s * .3, 1.0, 3.62)])
        torus(h, (s * .43, 3.3, 3.85), .09, .035, "au", 7, 3, X)
    torus(h, (0, 3.3, 4.03), .43, .05, "lea_d", 10, 3, Y, .37)
    for i, (y, z, L) in enumerate(((2.3, 4.8, .95), (1.95, 4.82, 1.05), (1.65, 4.6, 1.0), (1.5, 4.15, .85), (1.3, 3.65, .7))):
        leaf(h, (0, y, z - .1), (0, y - L * .85, z + L * .55 - .12 * i), .19, bands(("cloth", "sun", "rg_l", "sun", "cloth")[i], "sun" if i % 2 == 0 else "cloth"), .1)
    teeth(h, .37, 2.95, 3.75, 3.86, 5, .15, .055, True, .1)
    j = Part("Jaw", (0, 2.1, 4.0))
    loft(j, [(0, 1.9, 3.95, .44, .22), (0, 2.6, 3.82, .46, .25), (0, 3.3, 3.7, .34, .2), (0, 3.8, 3.68, .22, .14)], K.jawskin("ivory"), 8, 2.6, hi=.3)
    teeth(j, .28, 3.1, 3.65, 3.72, 3, .12, .05, False, .06)
    parts = [b, h, j, t]
    for n, s in pair():
        a = Part("Arm" + n, (s * .68, 1.15, 2.4))
        arm(a, s, (.74, 1.15, 2.4), .95, "rg")
        for i in range(3):
            leaf(a, (s * .85, 1.12 - .05 * i, 2.15 - .12 * i), (s * (1.3 - .1 * i), .45, 1.9 - .28 * i), .15, ("sun", "rg_l", "cloth")[i], ref=Y)
        l = Part("Leg" + n, (s * .7, -.2, 2.3))
        biped_leg(l, s, .78, -.2, 2.3, .95, "rg", "rg_d")
        torus(l, (s * .78, -.32, .72), .29, .07, "sun", 8, 3)
        horn(l, [(s * .5, .25, .3), (s * .46, .55, .72), (s * .46, .85, .55)], .14, "bone", 5)
        parts += [a, l]
    return parts, 7.5


def mount_trike():
    """Armoured cavalry trike: gold-capped horns, painted frill, saddlebags."""
    S = shade("tb", "tb_d", "ivory", -.45, .5)
    b = Part("Body", (0, 0, 1.9))
    sf = Skin(b, [(0, -1.8, 1.85, .65, .62), (0, -1.3, 1.95, 1.1, 1.0), (0, -.4, 2.0, 1.32, 1.12), (0, .5, 2.0, 1.28, 1.1), (0, 1.15, 2.0, 1.0, .92), (0, 1.5, 2.05, .7, .68)], S, 11, 2.7)
    sf.drape(1.05, 3.6, -5, 185, .08, "cloth", "ivory", 6, 8)
    sf.drape(2.35, 2.6, -180, 180, .13, "strap", None, 1, 11)
    saddle(b, .1, 3.5, .72, 1.7)
    for s in (-1, 1):
        stirrup(b, s, 1.42, .45, 2.9, 1.7)
        loft(b, [(s * 1.45, -1.15, 2.1, .2, .34), (s * 1.5, -.75, 2.1, .26, .4), (s * 1.45, -.35, 2.1, .2, .34)], "lea", 7, 3.5)
        loft(b, [(s * 1.5, -1.1, 2.36, .22, .14), (s * 1.55, -.75, 2.38, .27, .15), (s * 1.5, -.4, 2.36, .22, .14)], "lea_d", 6, 3)
        ell(b, (s * 1.8, -.75, 2.25), (.08, .08, .06), "au", 6, 3, X)
    loft(b, [(-1.0, -1.3, 3.05, .2, .2), (1.0, -1.3, 3.05, .2, .2)], bands("ivory"), 7, 2, ref=Y)  # bedroll
    for x in (-.55, .55):
        torus(b, (x, -1.3, 3.05), .21, .04, "strap", 8, 3, X)
    t = Part("Tail", (0, -1.6, 1.9))
    ts = Skin(t, [(0, -1.35, 1.9, .74, .68), (0, -2.0, 1.75, .52, .48), (0, -2.6, 1.6, .32, .3), (0, -3.05, 1.6, .14, .13)], S, 9)
    ts.drape(1.6, 1.95, 0, 360, .06, "au", None, 1, 8)
    for u in (.5, 1.1):
        ts.spike(u, 90, .4, .16, "ivory", (0, -.6, 0))
    h = Part("Head", (0, 1.4, 2.1))
    n = V(0, .88, .34).normalized()
    c = V(0, 1.7, 3.0)
    q = shield(h, c, 1.6, 1.4, n, "ivory", "tb_d", 14, .24, .2)
    for i in range(9):
        a = PI * (i / 8 * 1.24 - .12)
        d = q @ V(math.cos(a), math.sin(a), 0)
        e = c + q @ V(1.5 * math.cos(a), 1.3 * math.sin(a), 0)
        horn(h, [e, e + d * .5], .25, bands("au" if i % 2 == 0 else "ivory"), 4, .7)
    for i, a in enumerate((25, 57, 90, 123, 155)):  # painted sunburst on the frill
        d = q @ V(math.cos(math.radians(a)), math.sin(math.radians(a)), 0)
        shard(h, c + d * .3 + n * .33, d - n * .17, .95, .17, ("cloth", "cloth"), None, n, .4)
    loft(h, [(0, 1.35, 2.2, .66, .64), (0, 1.85, 2.25, .96, .88), (0, 2.5, 2.2, .92, .8), (0, 3.0, 2.05, .66, .6)], skullc("tb", "tb_d"), 10, 2.5, lo=.75)
    loft(h, [(0, 2.85, 2.03, .62, .56), (0, 3.25, 1.95, .46, .46), (0, 3.55, 1.66, .18, .24)], "ivory", 8, 2.4, lo=.8)
    for s in (-1, 1):
        o = (s * .86, .5, .12)
        K.eye(h, (s * .78, 2.45, 2.42), o, .33, "gold")
        lid(h, (s * .78, 2.45, 2.42), o, .33, "tb_d", .78, .28)
        horn(h, [(s * .5, 2.3, 2.8), (s * .75, 2.75, 3.3), (s * .85, 3.45, 3.65), (s * .72, 4.15, 4.15)], .27, bands("ivory", "ivory", "au"), 6)
        torus(h, (s * .72, 2.72, 3.25), .24, .06, "au", 7, 3, (s * .2, .7, .6))
        rein(h, [(s * .62, 3.05, 1.95), (s * 1.12, 2.5, 1.9), (s * 1.25, 1.7, 2.6), (s * .5, .95, 3.4)])
        torus(h, (s * .63, 3.05, 1.95), .11, .04, "au", 7, 3, X)
    torus(h, (0, 3.02, 2.05), .68, .06, "lea_d", 10, 3, (0, 1, -.1), .62)
    horn(h, [(0, 2.95, 2.45), (0, 3.15, 2.9), (0, 3.4, 3.2)], .22, bands("ivory", "au"), 6)
    j = Part("Jaw", (0, 1.95, 1.7))
    loft(j, [(0, 1.75, 1.66, .6, .34), (0, 2.4, 1.56, .66, .36), (0, 2.9, 1.46, .48, .28), (0, 3.25, 1.46, .24, .17)], K.jawskin("ivory"), 8, 2.6, hi=.4)
    parts = [b, h, j, t]
    for nme, s, y in quads((.9,), (-1.05,)):
        l = Part("Leg" + nme, (s * .92, y, 1.6))
        quad_leg(l, s, .98, y, 1.65, .5, "tb", "ivory")
        loft(l, [(s * .98, y + .02, .72, .5, .54), (s * .98, y + .03, .42, .52, .58)], "au", 8, 2.6, cap=(0, 0))
        parts.append(l)
    return parts, 7


def mount_ptero():
    """Level-backed glider: long blade crest, sky-striped wings, flying saddle."""
    S = shade("po", "po_d", "ivory", -.4, .5)
    b = Part("Body", (0, 0, 2.1))
    sf = Skin(b, [(0, -1.35, 1.95, .42, .4), (0, -.85, 2.0, .72, .62), (0, 0, 2.05, .88, .72), (0, .85, 2.15, .76, .66), (0, 1.3, 2.3, .5, .5)], S, 10, 2.6)
    sf.drape(.75, 2.8, 5, 175, .07, "pc_d", "ivory", 3, 6)
    sf.drape(1.8, 2.0, -180, 180, .1, "strap", None, 1, 10)
    saddle(b, .02, 3.05, .55, 1.4, "lea", "lea_d")
    for s in (-1, 1):
        loft(b, [(s * .72, -.95, 2.2, .16, .16), (s * .74, -.35, 2.2, .16, .16)], "ivory", 6, 2)  # flight packs
    t = Part("Tail", (0, -1.2, 1.95))
    ts = Skin(t, [(0, -1.0, 1.95, .44, .42), (0, -1.7, 1.9, .28, .26), (0, -2.5, 2.0, .15, .14), (0, -3.0, 2.12, .09, .09)], S, 8)
    fan(t, (0, -2.6, 2.02), [(-.15, -2.7, 2.04), (-.85, -3.5, 2.3), (-.3, -3.5, 2.2), (0, -4.1, 2.35), (.3, -3.5, 2.2), (.85, -3.5, 2.3), (.15, -2.7, 2.04)], .1, lambda c, n, k, i: "pc" if k in (2, 3, 4, 5) else "pc_d", (0, .2, 1))
    h = Part("Head", (0, 1.25, 2.3))
    loft(h, [(0, 1.05, 2.25, .48, .46), (0, 1.5, 2.5, .38, .4), (0, 1.85, 2.95, .34, .38), (0, 2.05, 3.3, .36, .36)], S, 9)
    loft(h, [(0, 1.65, 3.5, .42, .42), (0, 2.0, 3.55, .66, .62), (0, 2.5, 3.5, .64, .56), (0, 2.9, 3.38, .44, .38)], skullc("po", "po_d"), 10, 2.4, lo=.6)
    loft(h, [(0, 2.75, 3.38, .42, .36), (0, 3.4, 3.28, .3, .25), (0, 4.1, 3.18, .16, .14), (0, 4.6, 3.05, .05, .05)], lambda c, n, k, i: "mouth" if n.z < -.75 else ("po_l", "ivory", "pc")[min(k, 2)], 8, 2.4, lo=.5)
    fin(h, [(0, 2.45, 3.95), (0, 2.0, 4.0), (0, 1.6, 3.8)], [(0, 2.0, 4.7), (0, 1.0, 5.1), (0, -.05, 5.0)], .3, lambda c, n, k, i: "pc" if k else "po_d")
    horn(h, [(0, 2.55, 3.85), (0, 2.0, 4.72), (0, 1.0, 5.15), (0, -.2, 5.08)], .17, bands("po_d", "pc_d", "ivory"), 5)
    for s in (-1, 1):
        glare(h, (s * .52, 2.45, 3.72), (s * .86, .5, .12), .28, "pc", brow="po_d", drop=.72, tilt=.32, socket="po_d")
        rein(h, [(s * .36, 3.05, 3.25), (s * .66, 2.4, 3.2), (s * .55, 1.7, 3.05), (s * .28, .8, 3.05)])
        torus(h, (s * .37, 3.05, 3.25), .09, .035, "au", 7, 3, X)
    torus(h, (0, 3.05, 3.33), .4, .05, "lea_d", 9, 3, Y, .34)
    j = Part("Jaw", (0, 2.1, 3.2))
    loft(j, [(0, 1.95, 3.15, .42, .22), (0, 2.6, 3.04, .4, .24), (0, 3.3, 2.94, .25, .16), (0, 4.0, 2.88, .08, .07)], K.jawskin("ivory"), 8, 2.5, hi=.35)
    parts = [b, h, j, t]
    for n, s in pair():
        w = Part("Wing" + n, (s * .6, .6, 2.3))

        def P(x, y, lift=0.0):
            return V(s * x, y, 2.2 + .26 * x - .03 * x * x + lift)
        nr = V(-s * .14, 0, 1).normalized()
        wrist = P(2.0, 1.45)
        rim = [P(.45, .85), P(.45, -.95), P(1.15, -.75), P(1.8, -1.35), P(2.4, -.8), P(3.2, -1.15), P(3.7, -.4), P(4.7, -.55)]
        fan(w, wrist, rim, .1, lambda c, no, k, i: "ivory" if i == 2 else ("po_l", "pc", "pc_d", "pc", "po_l", "pc", "pc_d")[k - 1], nr)
        loft(w, [(*P(.35, .7), .25, .25), (*P(1.2, 1.2), .2, .2), (*wrist, .2, .2)], "po", 7, ref=Y)
        horn(w, [P(1.9, 1.45), P(3.3, .95), P(4.9, -.7)], .19, bands("po", "po_d"), 6)
        for tip in (rim[3], rim[5]):
            horn(w, [wrist, tip + (tip - wrist).normalized() * .12], .1, "po_d", 5)
        torus(w, P(1.3, 1.23), .25, .07, "au", 8, 3, (s, .4, .2))
        for i in (0, 1):
            horn(w, [P(1.9 + .22 * i, 1.5), P(1.95 + .28 * i, 1.95)], .09, "claw", 4)
        l = Part("Leg" + n, (s * .45, -.4, 1.75))
        x = s * .5
        loft(l, [(x, -.4, 1.9, .28, .34), (x, -.25, 1.3, .3, .36), (x, -.4, .7, .18, .2), (x, -.32, .18, .19, .2)], "po", 7)
        loft(l, [(x, -.55, .14, .2, .13), (x, -.12, .18, .3, .17), (x, .25, .13, .3, .13)], "po_d", 7, 3)
        torus(l, (x, -.38, .6), .22, .06, "pc", 7, 3)
        for i in (-1, 0, 1):
            horn(l, [(x + i * .18, .18, .13), (x + i * .22, .58, .04)], .09, "claw", 4)
        parts += [w, l]
    return parts, 7


def mount_infernal():
    """Demon warhorse: horn crown, fire mane, lava cracks, spiked black armour."""
    R = rocky("char", "char_d", "char", "char_l", seed=21)
    A = ("steel_d", "steel")
    b = Part("Body", (0, -.2, 3.2))
    sf = Skin(b, [(0, -1.8, 3.15, .8, .75), (0, -1.1, 3.2, 1.4, 1.2), (0, 0, 3.2, 1.62, 1.35), (0, 1.1, 3.3, 1.5, 1.25), (0, 1.8, 3.5, 1.05, .95)], R, 11, 2.6)
    sf.drape(.95, 2.75, 10, 170, .1, "steel_d", "ember", 3, 6)
    sf.drape(3.0, 3.85, -20, 200, .12, "steel_d", "steel", 3, 8)
    sf.drape(1.95, 2.15, -180, 180, .14, "strap", None, 1, 11)
    saddle(b, .2, 4.85, .78, 1.9, "cloth", "steel_d", "lava_l")
    for s in (0, 1):
        f = (lambda a: 180 - a) if s else (lambda a: a)
        g = -1 if s else 1
        sf.seam([(.5, f(25)), (1.0, f(2)), (1.5, f(-18)), (2.0, f(-2)), (2.5, f(-22)), (3.0, f(-6)), (3.5, f(-26))], .085, "fire")
        sf.seam([(1.5, f(-18)), (1.3, f(-45))], .07, "lava_l")
        sf.seam([(2.5, f(-22)), (2.7, f(-48))], .07, "lava_l")
        # shoulder pauldrons with blades, all kept below the seat
        ell(b, (g * 1.5, 1.05, 3.75), (.62, .7, .42), "steel_d", 8, 4, (g, .1, .7))
        torus(b, (g * 1.55, 1.05, 3.72), .62, .08, "ember", 9, 3, (g, .1, .7), .7)
        for d, L in (((g, .35, .32), 1.3), ((g, -.25, .4), 1.05), ((g * .8, .9, .15), .95)):
            horn(b, [V(g * 1.65, 1.05, 3.72), V(g * 1.65, 1.05, 3.72) + V(*d).normalized() * L], .22, bands("steel"), 5)
        stirrup(b, g, 1.72, .5, 3.9, 2.45, "strap", "steel")
        for u, L in ((.75, .8), (1.3, .95)):
            q, nr = sf.at(u, f(35))
            horn(b, [q - nr * .1, q + (nr + V(0, -.8, 0)).normalized() * L * .8], .22, bands("steel_d"), 4)
    t = Part("Tail", (0, -1.55, 3.15))
    ts = Skin(t, [(0, -1.2, 3.15, .95, .88), (0, -2.2, 3.05, .76, .7), (0, -3.2, 3.15, .54, .5), (0, -4.1, 3.5, .34, .32), (0, -4.7, 3.9, .18, .18)], R, 9, 2.3)
    for i, u in enumerate((.3, .75, 1.2, 1.7, 2.2, 2.7, 3.2)):
        q, nr = ts.at(u, 90)
        flame(t, q, nr + V(0, -.75, .1), 1.45 - .1 * i, .3, ("hot", "fire", "ember") if i % 2 else ("lava_l", "ember", "ember"), (.5 * (-1) ** i, 0, 0), 5, .6)
    for u, w in ((1.0, .22), (2.0, .2)):
        ts.drape(u, u + w, 0, 360, .08, "steel_d", None, 1, 9)
        for a in (0, 180):
            ts.spike(u + .1, a, .5, .16, "steel")
    for a in ((10, -6, 12), (170, 186, 168)):
        ts.seam([(.35, a[0]), (.65, a[1]), (.92, a[0])], .07, "fire")
        ts.seam([(1.32, a[1]), (1.6, a[2]), (1.92, a[1])], .07, "lava_l")
        ts.seam([(2.3, a[2]), (2.7, a[1]), (3.2, a[0])], .06, "fire")
    for d, L in (((0, -.8, .8), 1.7), ((.5, -.8, .5), 1.2), ((-.5, -.8, .5), 1.2)):
        flame(t, (0, -4.6, 3.8), d, L, .34, ("hot", "fire", "ember"), (.4, 0, 0), 5, .8)
    h = Part("Head", (0, 1.8, 3.8))
    nk = Skin(h, [(0, 1.45, 3.65, .98, .9), (0, 1.95, 4.3, .92, .95), (0, 2.25, 5.1, .84, .9), (0, 2.45, 5.7, .8, .84)], R, 9)
    hs = Skin(h, [(0, 1.75, 6.0, .8, .8), (0, 2.25, 6.1, 1.25, 1.2), (0, 3.1, 6.0, 1.3, 1.12), (0, 3.9, 5.75, 1.05, .86), (0, 4.8, 5.6, .92, .72), (0, 5.25, 5.5, .7, .5)], lambda c, n, k, i: "ember" if n.z < -.75 else R(c, n, k, i), 10, 2.7, lo=.5)
    hs.drape(1.9, 4.7, 60, 120, .1, "steel_d", "steel", 3, 2)
    for s in (-1, 1):
        f = (lambda q: 180 - q) if s < 0 else (lambda q: q)
        glare(h, (s * 1.04, 3.2, 6.35), (s * .86, .52, .06), .44, "lava_l", socket="ember", brow="steel_d", drop=.56, tilt=.55)
        # crown: great ram-forward horns, back horns, cheek spikes
        horn(h, [(s * .9, 2.5, 6.8), (s * 1.8, 2.1, 7.3), (s * 2.4, 2.7, 8.0), (s * 2.15, 3.7, 8.7)], .46, bands("char_d", "ember", "lava_l"), 7)
        horn(h, [(s * .6, 2.1, 7.05), (s * .95, 1.4, 7.9), (s * .85, 1.1, 8.9)], .34, bands("char_l", "ember"), 6)
        horn(h, [(s * 1.15, 2.4, 5.8), (s * 1.8, 1.9, 5.7), (s * 2.1, 1.7, 6.1)], .27, bands("char_l", "fire"), 5)
        ell(h, (s * .34, 5.2, 5.86), (.12, .12, .09), "lava_l", 6, 3, (0, .5, 1))
        hs.seam([(2.9, f(38)), (3.4, f(20)), (4.0, f(34)), (4.6, f(18))], .06, "fire")
        nk.seam([(.4, f(5)), (.9, f(-15)), (1.5, f(8)), (2.2, f(-8))], .075, "fire")
        rein(h, [(s * .92, 4.3, 5.3), (s * 1.35, 3.2, 5.0), (s * 1.15, 2.2, 4.7), (s * .4, 1.2, 4.95)], .06, "ember")
        torus(h, (s * .96, 4.3, 5.3), .15, .055, "steel", 7, 3, X)
    torus(h, (0, 4.3, 5.62), .98, .07, "steel", 11, 3, (0, 1, -.15), .82)
    for i, (u, L) in enumerate(((.35, 1.2), (.85, 1.5), (1.4, 1.75), (2.0, 1.9), (2.6, 1.9))):
        for x in (-24, 0, 24):
            q, nr = nk.at(u, 90 + x)
            flame(h, q, nr + V(0, 0, .85), L * (1 if x == 0 else .75), .32, ("hot", "fire", "ember") if (i + (x == 0)) % 2 else ("lava_l", "ember", "ember"), (.5 * (-1) ** i, 0, 0), 5, .6)
    for i, (y, L) in enumerate(((2.75, 1.2), (2.3, 1.7), (1.95, 1.7))):
        flame(h, (0, y, 7.0), (0, -.7, 1), L, .36, ("hot", "fire", "ember"), (.4 * (-1) ** i, 0, 0), 5, .6)
    teeth(h, .94, 3.7, 5.0, 5.28, 5, .34, .14, True, .3)
    j = Part("Jaw", (0, 2.4, 5.3))
    loft(j, [(0, 2.05, 5.2, .9, .48), (0, 3.0, 4.98, 1.0, .56), (0, 4.1, 4.72, .84, .48), (0, 4.9, 4.66, .58, .35)], lambda c, n, k, i: "lava_l" if n.z > .7 else R(c, n, k, i), 9, 2.7, hi=.3)
    teeth(j, .74, 3.7, 4.7, 4.84, 4, .28, .12, False, .2)
    for x, y, L in ((0, 4.85, .75), (-.38, 4.6, .55), (.38, 4.6, .55)):
        horn(j, [(x, y, 4.45), (x, y + .15, 4.4 - L)], .19, bands("steel_d"), 5)
    parts = [b, h, j, t]
    for n, s in pair():
        a = Part("Arm" + n, (s * 1.15, 1.6, 3.0))
        arm(a, s, (1.2, 1.6, 3.0), 1.35, R, "lava_l", 3)
        torus(a, (s * 1.32, 1.9, 2.2), .26, .09, "steel", 7, 3, (0, .5, -.7))
        l = Part("Leg" + n, (s * 1.15, -.35, 2.9))
        biped_leg(l, s, 1.25, -.35, 2.9, 1.6, rocky("char", "char_l", "char_d", seed=8), "char_d", "lava_l")
        ell(l, (s * 1.86, -.1, 2.45), (.5, .42, .2), "steel_d", 7, 3, (s, .15, .25))
        horn(l, [(s * 1.95, -.1, 2.5), (s * 2.55, -.25, 2.8)], .18, "steel", 5)
        for i in range(5):  # burning hooves
            a0 = PI * (.95 + 1.1 * i / 4)
            q = V(s * 1.25 + .5 * math.cos(a0), -.5 + .55 * math.sin(a0), .55)
            flame(l, q, (math.cos(a0) * .6, -.5, 1), .95, .22, ("hot", "fire", "ember") if i % 2 else ("lava_l", "ember", "ember"), (.3, 0, 0), 4, .8)
        parts += [a, l]
    return parts, 10


SPECIES = [("FrostRex", frost_rex), ("MagmaRex", magma_rex), ("CrystalSpino", crystal_spino), ("ObsidianTrike", obsidian_trike),
           ("VoidTitan", void_titan), ("AstralPtero", astral_ptero), ("MeteorRex", meteor_rex), ("CelestialTitan", celestial_titan),
           ("Mount_Raptor", mount_raptor), ("Mount_Triceratops", mount_trike), ("Mount_Pterodactyl", mount_ptero), ("Mount_InfernalRex", mount_infernal)]
BIPED = {"Body", "Head", "Jaw", "Tail", "LegL", "LegR", "ArmL", "ArmR"}
QUAD = {"Body", "Head", "Jaw", "Tail", "LegFL", "LegFR", "LegBL", "LegBR"}
FLYER = {"Body", "Head", "Jaw", "Tail", "LegL", "LegR", "WingL", "WingR"}


# --------------------------------------------------------------- build
def build(mat):
    made = []
    for sid, fn in SPECIES:
        if ONLY and sid not in ONLY:
            continue
        name = "Dino_" + sid
        parts, length = fn()
        objs = K.realise(parts, mat, length)
        assert {o.name for o in objs} in (BIPED, QUAD, FLYER), (name, [o.name for o in objs])
        root = bpy.data.objects.new(name, None)
        bpy.context.scene.collection.objects.link(root)
        for o in objs:
            o.parent = root
        if EXPORT:
            K.export(name, [root] + objs)
        total = sum(K.tris(o) for o in objs)
        pts = [o.location + v.co for o in objs for v in o.data.vertices]
        dims = [max(p[a] for p in pts) - min(p[a] for p in pts) for a in range(3)]
        print(f"BUILT {name} tris={total} size={[round(d, 2) for d in dims]} " + " ".join(f"{o.name}:{K.tris(o)}" for o in objs))
        if sid.startswith("Mount_"):
            body = next(o for o in objs if o.name == "Body")
            top = max((body.location + v.co for v in body.data.vertices), key=lambda p: p.z)
            seat = [body.location + v.co for v in body.data.vertices if (body.location + v.co).z > top.z - .12]
            print(f"  seat top z={top.z:.2f} spans y {min(p.y for p in seat):.2f}..{max(p.y for p in seat):.2f}")
        assert total <= LIMIT or not EXPORT, (name, total)
        for o in objs:  # free the exact names for the next model
            o.name = o.data.name = name + "." + o.name
        made.append((sid.replace("Mount_", "Mount "), root, dims))
    return made


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    os.makedirs(OUT, exist_ok=True)
    mat = K.make_material()
    made = build(mat)
    cam = K.setup_render(1600, 1300)
    R = [m[1] for m in made]
    if not ONLY:
        K.sheet(made, cam, os.path.join(OUT, "preview_species_b.png"), 38,
                [(R[:4], 13.5, 13), (R[4:8], 0, 13), (R[8:], -13, 13)], 1800, 1500, 53)
    if INSPECT:
        for i in range(0, len(R), 2):
            two = R[i:i + 2]
            K.sheet(made, cam, os.path.join(INSPECT, f"look_{made[i][0].replace(' ', '_')}.png"), 38, [(two, -3.5, 14)], 1500, 800, 27, 14, False)
            K.sheet(made, cam, os.path.join(INSPECT, f"back_{made[i][0].replace(' ', '_')}.png"), 215, [(two, -3.5, 14)], 1500, 800, 27, 14, False)
    print("DONE")


main()
