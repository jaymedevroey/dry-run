"""Smoke test: build the models, realise them, print triangles and faults (no export, no render)."""
import os, sys, time, traceback
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy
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
import safe
try:
    import loot
except Exception:
    loot = None
builders = {"safe": safe.safe, "stand": safe.tray_stand}
if loot is not None:
    builders.update(loot.BUILDERS)
for n in (names or list(builders)):
    t0 = time.time()
    try:
        t = builders[n]()
        K.C.realize(t, coll, mats)
        tot = sum(K.C.tris([p.obj]) for p in t.parts)
        print(f"MODEL {t.name}: {tot} tris in {time.time()-t0:.1f}s")
        for p in t.parts:
            print(f"   {p.short}: {K.C.tris([p.obj])} tris, open {p.open_edges}, small {p.degenerate_faces}, slots {p.slots}")
            if p.open_edges:
                import bmesh
                bm = bmesh.new(); bm.from_mesh(p.obj.data)
                for e in [e for e in bm.edges if len(e.link_faces) < 2][:12]:
                    c = (e.verts[0].co + e.verts[1].co) / 2
                    print(f"      open edge at {tuple(round(x, 4) for x in c)} len {e.calc_length():.4f}")
                bm.free()
    except Exception:
        traceback.print_exc()
