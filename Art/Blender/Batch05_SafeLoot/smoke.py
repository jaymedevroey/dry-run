"""Smoke test: build named models (loot.registry tags or safe), realise them, print triangles, bounds and faults."""
import os, sys, time, traceback
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy
import bmesh
import common5 as K
from drylib import materials as MAT
names = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
mats = MAT.build_all()
MAT.build_tool_details(mats)
MAT.build_loot_details(mats)
coll = bpy.data.collections.new("M")
bpy.context.scene.collection.children.link(coll)
import safe, loot
fns = {"safe": safe.safe, "stand": safe.tray_stand, "rings": loot.tray_rings, "chains": loot.tray_chains,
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
            far = sorted(vs, key=lambda v: -abs(v.x))[:3]
            print(f"      far x: {[tuple(round(c, 4) for c in v) for v in far]}")
    except Exception:
        traceback.print_exc()
