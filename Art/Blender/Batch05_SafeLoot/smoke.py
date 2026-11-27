"""Smoke test: build named models (loot.registry tags or safe), realise them, print triangles, bounds and faults."""
import os, sys, time, traceback
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy
import bmesh
import common5 as K
from drylib import materials as MAT
names = [a for a in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []) if not a.startswith("--")]
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
mats = MAT.build_all()
MAT.build_tool_details(mats)
MAT.build_loot_details(mats)
coll = bpy.data.collections.new("M")
bpy.context.scene.collection.children.link(coll)
import safe, loot
fns = {"safe": safe.safe, "rings": loot.tray_rings, "chains": loot.tray_chains,
       "earrings": loot.tray_earrings, "watch": loot.display_watch, "cuff": loot.watch_stand, "watchbox": loot.watch_box,
       "gold": loot.gold_case, "cash": loot.cash_box}
for n in (names or list(fns)):
    try:
        t = fns[n]()
        K.C.realize(t, coll, mats)
        tot = sum(K.C.tris([p.obj]) for p in t.parts)
        print(f"MODEL {t.name}: {tot} tris")
        for p in t.parts:
            vs = [p.obj.matrix_world @ v.co for v in p.obj.data.vertices]
            mn = [round(min(v[i] for v in vs), 4) for i in range(3)]
            mx = [round(max(v[i] for v in vs), 4) for i in range(3)]
            print(f"   {p.short}: {K.C.tris([p.obj])} tris, open {p.open_edges}, bounds {mn} {mx}")
            if p.open_edges and "--open" in sys.argv:
                me = p.obj.data
                bm = bmesh.new()
                bm.from_mesh(me)
                by = {}
                for e in bm.edges:
                    if len(e.link_faces) == 1:
                        k_ = me.materials[e.link_faces[0].material_index].name if me.materials else "?"
                        by[k_] = by.get(k_, 0) + 1
                print(f"      open edges by material: {by}")
                bm.free()
            far = sorted(vs, key=lambda v: -abs(v.x))[:3]
            print(f"      far x: {[tuple(round(c, 4) for c in v) for v in far]}")
    except Exception:
        traceback.print_exc()
