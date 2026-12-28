"""Run: bash tools/blender/style/run.sh tools/checks/joint/joint.py tools/checks/joint/v0.json (after dump.luau).
Pictures go to build/joint. Loads the exported files as the game places them (hub, 8 bases, stages, real meteors) and takes pictures."""
import sys,json,math,os,glob
ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))); sys.path.insert(0,ROOT+"/tools/blender/style")
import bpy
from kit import *
job=json.load(open(sys.argv[-1])); RB=ROOT+"/assets/rebuild/"; HERE=ROOT+"/build/joint"
reset(); light_scene(); k=Kit("Joint")
info,group,mats,lib={},{},{},{}
areas={}
for p in glob.glob(RB+"*/*.json"):
    d=json.load(open(p)); 
    for n,a in d["assets"].items(): info[n]=a; group[n]=d["group"]
    areas.update(d["areas"])
def lin(c): return c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4
def mat(g,hexc=None):
    key=(g,hexc)
    if key in mats: return mats[key]
    m=bpy.data.materials.new(str(key)); m.use_nodes=True; nt=m.node_tree
    b=next(n for n in nt.nodes if n.type=="BSDF_PRINCIPLED"); b.inputs["Roughness"].default_value=1
    if hexc:
        rgb=[lin(int(hexc[i:i+2],16)/255) for i in(0,2,4)]
        o=next(n for n in nt.nodes if n.type=="OUTPUT_MATERIAL"); e=nt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value=(*rgb,1); nt.links.new(e.outputs[0],o.inputs[0])
    else:
        t=nt.nodes.new("ShaderNodeTexImage"); t.image=bpy.data.images.load(f"{RB}{g}/{g}_Sheet.png",check_existing=True); nt.links.new(t.outputs[0],b.inputs["Base Color"])
        b.inputs["Specular IOR Level"].default_value=0.1
    mats[key]=m; return m
def load(n):
    if n not in lib:
        old=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f"{RB}{group[n]}/{n}.glb"); new=[o for o in bpy.data.objects if o not in old]
        parts=[]
        for o in new:
            if o.type=="MESH":
                nm=o.name.split(".")[0]; g=nm.split("_Glow_")[1] if "_Glow_" in nm else None
                o.data.materials.clear(); o.data.materials.append(mat(group[n],info[n]["glow"][g] if g else None)); parts.append((o.data,o.matrix_world.copy()))
        for o in new: bpy.data.objects.remove(o)
        lib[n]=parts
    return lib[n]
from mathutils import Matrix
def put(n,x,y,z,rot,s,base=Matrix()):
    M=base@Matrix.Translation((x,y,z))@Matrix.Rotation(math.radians(rot),4,"Z")@Matrix.Scale(s,4)
    for d,mw in load(n):
        o=bpy.data.objects.new(n,d); o.matrix_world=M@mw; bpy.context.scene.collection.objects.link(o)
def area(name,base): 
    for p in areas[name]["places"]: put(p["asset"],*p["pos"],p["rot"],p["scale"],base)
stages=json.load(open(HERE+"/layout.json"))
for n in job["stages"]:
    s=stages[n-1]; base=Matrix.Translation((0,-s["z"],0)); area(f"Stage{n:02d}",base)
    for m in s["meteors"]: put(f"Meteor_{n:02d}_{m['variant']}",m["x"],-m["z"],0,m["yaw"],m["scale"],base)
if job.get("hub"):
    area("Hub",Matrix())
    for x,z,yaw in job["slots"]: area("Base",Matrix.Translation((x,-z,0))@Matrix.Rotation(math.radians(yaw),4,"Z"))
for d in job.get("dummies",[]): dummy(k,d)
for path,pos,target,fov in job["shots"]: shot(HERE+"/"+path,pos,target,fov); print("SHOT",path)
