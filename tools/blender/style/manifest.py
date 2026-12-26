"""Turns assets/rebuild/*/*.json into the Luau data the game reads. Run: python tools/blender/style/manifest.py"""
import glob
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


def num(x):
    return f"{x:.3f}".rstrip("0").rstrip(".").replace("-0", "-0") if x else "0"


def vec(p):  # Blender (x, y, z) to game (x, z, -y)
    return f"Vector3.new({num(p[0])}, {num(p[2])}, {num(-p[1])})"


def size(p):
    return f"Vector3.new({num(p[0])}, {num(p[2])}, {num(p[1])})"


def solids(items):
    return "{ " + ", ".join(f"{{ pos = {vec(s['pos'])}, size = {size(s['size'])}, rot = {num(s['rot'])} }}" for s in items) + " }" if items else "{}"


def main():
    groups = [json.load(open(p)) for p in sorted(glob.glob(os.path.join(ROOT, "assets", "rebuild", "*", "*.json")))]
    assets, areas = {}, {}
    for g in groups:
        assets.update(g["assets"])
        for name, a in g["areas"].items():
            into = areas.setdefault(name, {"places": [], "solids": [], "trail": []})
            into["places"] += a["places"]
            into["solids"] += a["solids"]
            into["trail"] = a.get("trail") or into["trail"]
    out = ["--!strict", "-- Written by tools/blender/style/manifest.py from the Blender exports. Do not edit by hand.",
           "-- Positions are in each area's own space: hub = world, base = plot slot, stages = zone centre. rot is degrees about Y.",
           "export type Solid = { pos: Vector3, size: Vector3, rot: number }",
           "export type Place = { asset: string, pos: Vector3, rot: number, scale: number }",
           "export type Area = { places: { Place }, solids: { Solid }, trail: { Vector3 } }", "",
           "local MapData = {}", "", "MapData.Areas = {"]
    for name, a in sorted(areas.items()):
        out.append(f"\t{name} = {{\n\t\tplaces = {{")
        out += [f"\t\t\t{{ asset = \"{p['asset']}\", pos = {vec(p['pos'])}, rot = {num(p['rot'])}, scale = {num(p['scale'])} }}," for p in a["places"]]
        out.append("\t\t},\n\t\tsolids = {")
        out += [f"\t\t\t{{ pos = {vec(s['pos'])}, size = {size(s['size'])}, rot = {num(s['rot'])} }}," for s in a["solids"]]
        out.append("\t\t},\n\t\ttrail = { " + ", ".join(vec((*p, 0)) for p in a["trail"]) + " },\n\t},")
    out += ["} :: { [string]: Area }", "", "-- Collision that moves with every placed copy of an asset.", "MapData.Solids = {"]
    out += [f"\t{n} = {solids(a['solids'])}," for n, a in sorted(assets.items()) if a["solids"]]
    out += ["} :: { [string]: { Solid } }", "", "return MapData", ""]
    open(os.path.join(ROOT, "src", "server", "world", "MapData.luau"), "w", newline="\n").write("\n".join(out))

    shapes = {}
    for n, a in sorted(assets.items()):
        bits = n.split("_")
        if bits[0] == "Meteor" and len(bits) == 3 and bits[1].isdigit() and "radius" in a:
            shapes.setdefault(int(bits[1]), []).append((bits[2], a["radius"], a["height"]))
    out = ["--!strict", "-- Written by tools/blender/style/manifest.py from the Blender exports. Do not edit by hand.",
           "-- Collision size of every meteor shape at scale 1, by zone. Falls back to Default when a zone has none yet.",
           "export type Shape = { variant: string, radius: number, height: number }", "", "local MeteorShapes = {}", "",
           'MeteorShapes.Default = { { variant = "A", radius = 9, height = 16 } } :: { Shape }', "", "MeteorShapes.Zones = {"]
    for zone, items in sorted(shapes.items()):
        out.append(f"\t[{zone}] = {{")
        out += [f'\t\t{{ variant = "{v}", radius = {num(r)}, height = {num(h)} }},' for v, r, h in items]
        out.append("\t},")
    out += ["} :: { [number]: { Shape } }", "", "function MeteorShapes.get(zoneId: number): { Shape }", "\treturn MeteorShapes.Zones[zoneId] or MeteorShapes.Default", "end", "",
            "return MeteorShapes", ""]
    open(os.path.join(ROOT, "src", "shared", "MeteorShapes.luau"), "w", newline="\n").write("\n".join(out))
    print(len(groups), "groups,", len(assets), "assets,", sum(a["tris"] for a in assets.values()), "triangles,", len(areas), "areas")


main()
