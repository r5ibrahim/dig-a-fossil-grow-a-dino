"""Export and placement for the map rebuild. Read docs/map-rebuild/CONTRACT.md first.

  g = Group("StagesA", EXTRA)                       # your kit, sheet and output folder
  a = g.area("Stage01")                             # a placement area with its own origin
  g.export("Stage01_Floor", mesh)                   # one Mesh, or {"Body": mesh, "Head": mesh} for named parts
  a.place("Stage01_Floor")                          # pos (x, y, z), rot in degrees about Z, scale
  a.solid((0, 0, 5), (4, 4, 10))                    # invisible collision box: centre, size, rot
  g.save()                                          # writes the sheet and <Group>.json
All positions are Blender coordinates in the area's own space. The game gets them converted.
"""
import json
import os

import bpy
from kit import V, Kit

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
OUT = os.path.join(ROOT, "assets", "rebuild")
LIMIT = 20000


class Area:
    def __init__(self, name):
        self.name, self.places, self.solids, self.extra = name, [], [], {}

    def place(self, asset, pos=(0, 0, 0), rot=0.0, scale=1.0):
        self.places.append({"asset": asset, "pos": [round(float(c), 3) for c in pos], "rot": round(float(rot), 2), "scale": round(float(scale), 3)})

    def solid(self, pos, size, rot=0.0):
        self.solids.append({"pos": [round(float(c), 3) for c in pos], "size": [round(float(c), 3) for c in size], "rot": round(float(rot), 2)})


class Group:
    def __init__(self, name, extra=None, use=None):
        self.name = name
        self.kit = Kit(name, extra, use)
        self.assets, self.areas, self.roots = {}, {}, {}
        self.dir = os.path.join(OUT, name)
        os.makedirs(self.dir, exist_ok=True)
        self.plain = bpy.data.materials.new(name + "_Sheet")  # exported without its picture; the sheet is uploaded once

    def area(self, name):
        return self.areas.setdefault(name, Area(name))

    def export(self, name, parts, solids=(), **info):
        """parts: a Mesh, or {part name: Mesh} (dinos). Writes <name>.glb and returns the preview root.
        solids: collision boxes [(centre, size, rot)] that move with every placed copy.
        info: extra facts for the game, such as radius=9, height=16 for meteors."""
        parts = parts if isinstance(parts, dict) else {"": parts}
        root = bpy.data.objects.new(name, None)
        bpy.context.scene.collection.objects.link(root)
        made, glow, tris, lo, hi = [], {}, 0, V((1e9,) * 3), V((-1e9,) * 3)
        for part, mesh in parts.items():
            built = mesh.build()
            for ob in list(built.children):
                key = ob.name.split("_Glow_")[1].split(".")[0] if "_Glow_" in ob.name else ""
                label = (part or "Mesh") + (f"_Glow_{key}" if key else "")
                if key:
                    glow[key] = self.kit.mats[key][1]
                count = len(ob.data.loops) // 2
                assert count <= LIMIT, f"{name}/{label}: {count} triangles, the limit is {LIMIT}"
                tris += count
                for v in ob.data.vertices:
                    lo, hi = V(map(min, lo, v.co)), V(map(max, hi, v.co))
                ob.parent = root
                made.append((ob, label))
            bpy.data.objects.remove(built)
        # names must be exact in the file, and Blender keeps object names unique, so borrow them for the export
        bpy.ops.object.select_all(action="DESELECT")
        root.select_set(True)
        for ob, label in made:
            other = bpy.data.objects.get(label)
            if other:
                other.name = "taken"
            ob.name = label
            ob["shown"] = ob.data.materials[0].name
            ob.data.materials[0] = self.plain
            ob.select_set(True)
        bpy.context.view_layer.update()
        bpy.ops.export_scene.gltf(filepath=os.path.join(self.dir, name + ".glb"), export_format="GLB", use_selection=True, export_yup=True,
                                  export_animations=False, export_apply=True, export_texcoords=True, export_normals=True)
        for ob, label in made:
            ob.data.materials[0] = bpy.data.materials[ob["shown"]]
            ob.name = f"{name}:{label}"
        self.assets[name] = {"tris": tris, "low": [round(c, 3) for c in lo], "high": [round(c, 3) for c in hi], "glow": glow, "parts": [n for _, n in made],
                             "solids": [{"pos": list(p), "size": list(s), "rot": r} for p, s, r in solids], **info}
        self.roots[name] = root
        return root

    def save(self):
        sheet = os.path.join(self.dir, self.name + "_Sheet.png")
        self.kit.image.filepath_raw = sheet
        self.kit.image.save()
        data = {"group": self.name, "sheet": self.name + "_Sheet.png", "assets": self.assets,
                "areas": {a.name: {"places": a.places, "solids": a.solids, **a.extra} for a in self.areas.values()}}
        with open(os.path.join(self.dir, self.name + ".json"), "w") as f:
            json.dump(data, f, indent=1)
        print(f"SAVED {self.name}: {len(self.assets)} assets, {sum(a['tris'] for a in self.assets.values())} triangles")
