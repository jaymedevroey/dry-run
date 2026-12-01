"""B04, the lock-up shop, since 30-11 part of the jeweller (moved here from Batch30_L1_CafeLockup): the brick front on
Canal Side over a dark timber shopfront, now the jeweller's second window O12 (clear glass, open-backed display, the
showroom seen through it) and the Canal Door O11 (a 1.1 x 2.1 m kit opening with a glazed fanlight; the part-glazed
leaf is its own model on its hinge), a fascia in the jeweller's style with an invented name, the two sashes O13 and
O14 of the office, the slate mono-pitch with the dormer O15, the chimney at the cafe end, the north wall up to the
slates. Outside as the concept and Batch30 drew it; walls on the jeweller's rule (outer face on the JSON line,
masonry J.TW thick, the interior's lining on its inside). Level plan coordinates, pivot on the level origin."""

import math
from contextlib import contextmanager

import bpy
from mathutils import Matrix, Vector

from drylib import kit_l1 as K
from drylib import shapes as SH
import jwlib as J
from jwlib import STONE, DARK, LIGHT, GLASS, IRON

NW, SW = (-1.3, 6.0), (-1.3, 2.2)       # the front seen from Canal Side: north end on the left
GF = 3.30                               # top of the shopfront cornice: the dark timber ground storey
CHIMNEY_TOP = 7.75                      # Batch30: the stack as the concept draws it (JSON 8.4)
SHOP_NAME = "HARGREAVE & SON  JEWELLERS"   # invented
BRASS = "Brass_Aged"
FRAME_Y = (0.02, J.TW)
GLASS_INTO = {}             # "O12", "O11 fanlight" -> the model that takes that glass (a pane the game can break)


def glass_box(m, key, p0, p1):
    """A sheet of glass in the facade frame: into its own pane model when one is given."""
    gm = GLASS_INTO.get(key)
    if gm is None:
        m.box(p0, p1, GLASS)
        return
    with K.at(gm, frame()):
        gm.box(p0, p1, GLASS)


@contextmanager
def no_room():
    keep = K._room
    K._room = lambda *a, **k: None
    try:
        yield
    finally:
        K._room = keep


def frame():
    return K.facade_frame(NW, SW)


def openings(ops):
    return {k: K.opening_from_json(v, NW, SW) for k, v in ops.items() if v.get("building") == "B04"}


def eaves_line(eaves, overhang, pitch, t=0.06):
    return eaves - overhang * math.tan(pitch) - t / math.cos(pitch)


def mono_roof(m, length, run, eaves_z, top_z, overhang=0.18, verge=(0.05, 0.0), t=0.06):
    """As Batch30: the mono-pitch slate slope over u 0..length from the front face (slate top at eaves_z) to y = run
    (top_z), `overhang` past the front, soffit, lead flashing along its top edge. Returns the pitch."""
    p = math.atan2(top_z - eaves_z, run)
    tp, cp = math.tan(p), math.cos(p)
    e_hi = eaves_z - overhang * tp
    tv = t / cp
    outline = [(-overhang, e_hi - tv), (run, top_z - tv), (run, top_z), (-overhang, e_hi)]
    x0, x1 = -verge[0], length + verge[1]
    SH.plate(m, outline, 0.0, x1 - x0, K.SLATE, at=K._yz_frame(x0))
    m.box((x0, -overhang, e_hi - tv - 0.03), (x1, 0.0, e_hi - tv), DARK)
    m.bar((x0, run - 0.16, top_z - 0.16 * tp + 0.004), (x1, run - 0.16, top_z - 0.16 * tp + 0.004), 0.30, 0.012,
          "Lead_Sheet", up=(0, -math.sin(p), math.cos(p)))
    return p


def lettering(m, text, u0, u1, z0, z1, y_face, depth=0.012, slot=BRASS):
    """Raised letters (geometry, ART_PIPELINE 3: larger lettering is geometry) centred in u0..u1, z0..z1 on the face
    y = y_face of the current facade frame, standing `depth` proud of it (towards -y)."""
    cu = bpy.data.curves.new("jw_text", "FONT")
    cu.body = text
    cu.size = 1.0
    cu.extrude = 0.5
    cu.resolution_u = 3
    cu.align_x = "CENTER"
    ob = bpy.data.objects.new("jw_text", cu)
    bpy.context.scene.collection.objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    xs = [v.co.x for v in me.vertices]
    ys = [v.co.y for v in me.vertices]
    bx0, bx1, by0, by1 = min(xs), max(xs), min(ys), max(ys)
    s = min((u1 - u0) / (bx1 - bx0), (z1 - z0) / (by1 - by0))
    cx, cy = (bx0 + bx1) / 2, (by0 + by1) / 2
    uc, zc = (u0 + u1) / 2, (z0 + z1) / 2
    sz = depth / 1.0                       # extrude 0.5 each way: 1.0 total in curve units
    vs = []
    for v in me.vertices:
        tx, ty, tz = v.co
        vs.append(m._vert((uc + (tx - cx) * s, y_face - (tz + 0.5) * sz, zc + (ty - cy) * s), False))
    idx = m.slot(slot)
    for p in me.polygons:
        f = m.bm.faces.new([vs[i] for i in p.vertices])
        f.material_index = idx
    m.parts += 1
    info = {"text": text, "cap_scale": round(s, 4), "width": round((bx1 - bx0) * s, 3),
            "height": round((by1 - by0) * s, 3), "faces": len(me.polygons)}
    bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.curves.remove(cu)
    bpy.data.meshes.remove(me)
    return info


def shopfront(m, win, door):
    """The timber shopfront round O12 and O11 (facade frame): stall riser, the north pilaster, a slim shared post
    between window and door (the JSON's 1.1 m door leaves 0.05 m of wall there), the south pilaster against the
    corner, one fascia over both with the name, the moulded cornice, the window frame (posts, three mullions, transom
    lights, clear glass) inside the masonry's depth."""
    pw = 0.16
    head = win.head
    top = head + 0.50
    u_end = 3.8
    # stall riser under the window
    m.box((win.u, -0.07, 0.0), (win.u1, 0.02, win.sill), DARK, bevel=0.004)
    for i in range(2):
        a = win.u + 0.12 + i * (win.width - 0.12) / 2
        b = a + (win.width - 0.12) / 2 - 0.12
        m.box((a, -0.085, 0.14), (b, -0.06, win.sill - 0.12), DARK, bevel=0.004)
    # north pilaster, shared post, south pilaster: shafts, bases, consoles under the cornice
    for (x0, x1, mid) in ((win.u - pw, win.u, False), (win.u1 - 0.02, door.u + 0.02, True),
                          (door.u1 + 0.005, u_end, False)):
        m.box((x0, -0.10, 0.0), (x1, 0.02, head if mid else top), DARK, bevel=0.005)
        m.box((x0 - 0.02, -0.13, 0.0), (x1 + 0.02 if x1 < u_end else x1, 0.02, 0.25), DARK, bevel=0.005)
        if not mid:                                     # the shared post stops under the fascia (its lettering)
            m.box((x0 + 0.02, -0.20, head - 0.05), (x1 - 0.02, -0.09, top + 0.02), DARK, bevel=0.005)
    # fascia and cornice
    m.box((win.u, -0.12, head), (door.u1 + 0.005, 0.02, top), DARK, bevel=0.005)
    c0, c1 = win.u - pw - 0.08, u_end - 0.08
    m.box((c0, -0.26, top), (c1, 0.02, top + 0.10), DARK, bevel=0.006)
    m.box((c0 - 0.04, -0.32, top + 0.10), (c1, 0.02, top + 0.20), DARK, bevel=0.006)
    m.box((c0 - 0.04, -0.32, top + 0.20), (c1, 0.02, top + 0.212), "Lead_Sheet")
    # gilt lines and letters stand 3 and 4 mm proud, as gilded signwriting on raised letters does (walk 2: at 12 mm
    # their sharp extruded sides caught the wall lamp facet by facet and the fascia's name glittered at night)
    m.box((win.u + 0.04, -0.123, head + 0.05), (door.u1 - 0.035, -0.12, head + 0.062), BRASS)       # gilt lines
    m.box((win.u + 0.04, -0.123, top - 0.062), (door.u1 - 0.035, -0.12, top - 0.05), BRASS)
    li = lettering(m, SHOP_NAME, win.u + 0.14, door.u1 - 0.11, head + 0.12, top - 0.11, -0.12, depth=0.004)
    # window frame in the masonry's depth: sill board, head, posts, mullions, transom, one clear sheet
    y0, y1 = FRAME_Y
    u, w, sill = win.u, win.width, win.sill
    m.box((u, y0 - 0.06, sill), (u + w, y1, sill + 0.08), DARK, bevel=0.004)
    m.box((u, y0, head - 0.07), (u + w, y1, head), DARK)
    m.box((u, y0, sill), (u + 0.08, y1, head), DARK)
    m.box((u + w - 0.08, y0, sill), (u + w, y1, head), DARK)
    zt = head - 0.40
    m.box((u + 0.08, y0 - 0.01, zt - 0.06), (u + w - 0.08, y1, zt), DARK, bevel=0.003)
    pane = (w - 0.16) / 4
    for i in range(3):
        c = u + 0.08 + pane * (i + 1)
        m.box((c - 0.03, y0, sill + 0.08), (c + 0.03, y1, zt - 0.06), DARK, bevel=0.003)
        m.box((c - 0.02, y0, zt), (c + 0.02, y1, head - 0.07), DARK)
    glass_box(m, "O12", (u + 0.07, 0.050, sill + 0.075), (u + w - 0.07, 0.056, head - 0.065))
    return {"lettering": li}


def door_frame(m, d):
    """The Canal Door's dark timber frame in the 1.1 m kit opening (the JSON head 2.1 m): jambs, stops, transom bar,
    a fanlight up to the fascia (2.6 m), the stone threshold to the showroom floor."""
    y0, y1 = FRAME_Y
    top = 2.6
    for x0, x1 in ((d.u, d.u + 0.05), (d.u1 - 0.05, d.u1)):
        m.box((x0, y0, 0.012), (x1, y1, top), DARK, bevel=0.003)
    m.box((d.u + 0.05, y0, 0.012), (d.u + 0.065, 0.03, d.head - 0.005), DARK)
    m.box((d.u1 - 0.065, y0, 0.012), (d.u1 - 0.05, 0.03, d.head - 0.005), DARK)
    m.box((d.u + 0.05, y0, d.head - 0.005), (d.u1 - 0.05, y1, d.head + 0.06), DARK, bevel=0.003)
    m.box((d.u + 0.05, y0 - 0.012, d.head - 0.005), (d.u1 - 0.05, y0, d.head + 0.01), DARK)
    m.box((d.u + 0.05, y0, top - 0.05), (d.u1 - 0.05, y1, top), DARK, bevel=0.003)
    glass_box(m, "O11 fanlight", (d.u + 0.05, 0.050, d.head + 0.06), (d.u1 - 0.05, 0.056, top - 0.05))
    m.box((d.u - 0.03, -0.20, -0.02), (d.u1 + 0.03, J.TW, 0.012), STONE, bevel=0.008)


def leaf(m, d):
    """The Canal Door leaf (facade frame, as placed): the lock-up's part-glazed shop door in the kit width, 45 mm,
    glass above 0.95 m, a raised panel below, a brass pull outside, a thumb turn and lever inside, three butts on the
    south (hinge) stile. Returns (x0, x1) of the leaf."""
    x0, x1 = d.u + 0.053, d.u1 - 0.053
    K._leaf(m, x0, x1, 0.015, d.head - 0.01, 0.03, glass_from=0.95, slot=DARK)
    hx = x0 + 0.06
    m.cyl((hx, -0.025, 0.85), (hx, -0.025, 1.30), 0.012, BRASS, segs=10)                          # pull, outside
    for z in (0.90, 1.25):
        m.cyl((hx, -0.025, z), (hx, 0.03, z), 0.006, BRASS, segs=8)
    m.box((hx - 0.02, 0.075, 0.95), (hx + 0.02, 0.081, 1.12), BRASS, bevel=0.002)                  # inside plate
    m.cyl((hx, 0.081, 1.06), (hx, 0.095, 1.06), 0.008, BRASS, segs=8)                              # lever boss
    m.bar((hx, 0.095, 1.06), (hx + 0.12, 0.095, 1.06), 0.018, 0.012, BRASS)                        # lever
    m.box((hx - 0.012, 0.081, 0.99), (hx + 0.012, 0.092, 1.01), BRASS)                             # thumb turn
    J.hinge_knuckles(m, x1, 0.075, (0.22, 1.02, 1.82), r=0.008, slot=BRASS)
    return x0, x1


def build_b04(m, b, ops):
    """The shell; returns info (openings, pitch, dormer, lettering)."""
    fp = [tuple(p) for p in b["footprint"]]
    assert fp[0] == SW and fp[1] == NW and abs(b["eaves"] - J.B04_EAVES) < 1e-6 and abs(b["ridge"] - J.B04_TOP) < 1e-6
    eaves, top = b["eaves"], b["ridge"]
    flen, run = 3.8, 2.3
    o = openings(ops)
    win, door = o["O12"], o["O11"]
    info = {"openings": {k: {"u": round(v.u, 3), "width": v.width, "sill": v.sill, "head": v.head} for k, v in o.items()}}
    door_cut = K.Opening(door.u, door.width, 0.0, 2.6, "door + fanlight", "O11")
    with K.at(m, frame()):
        K.wall(m, flen, GF, [win, door_cut], DARK, t=J.TW)
        K.wall(m, flen, eaves - GF, [o["O13"], o["O14"]], "brick", z0=GF, t=J.TW)
        info.update(shopfront(m, win, door))
        door_frame(m, door)
        for k in ("O13", "O14"):
            w = o[k]
            J.sash_window(m, w, slot=LIGHT)
            # the kit's stone head and sill (K.stone_head, K.stone_sill), stopped at the masonry's inner face
            m.box((w.u - 0.10, -0.015, w.head - 0.01), (w.u1 + 0.10, J.TW, w.head + 0.22), STONE, bevel=0.008)
            m.box((w.u - 0.07, -0.06, w.sill - 0.09), (w.u1 + 0.07, J.TW, w.sill + 0.012), STONE, bevel=0.01)
        p = mono_roof(m, flen, run, eaves, top, overhang=0.18, verge=(0.05, 0.0))
        info["pitch_deg"] = round(math.degrees(p), 2)
        e_hi = eaves_line(eaves, 0.18, p)
        g = K.gutter(m, -0.05, flen, e_hi - 0.01, proj=0.06)
        K.downpipe(m, flen - 0.06, e_hi - 0.02, 0.0, gutter_y=g["outlet_y"])
        d = o["O15"]
        sb = (d.sill - 0.03 - eaves) / math.sin(p)
        dw = 1.10
        uc = d.u + d.width / 2
        K.dormer(m, uc - dw / 2, 2 * run, eaves, top, width=dw, height=1.20, setback=sb, lit=False,
                 dress=("blind", 0.5))
        info["dormer_setback"] = round(sb, 3)
    # north wall on the cafe's party line (outer face z 6.0), from the ground to the slates' underside
    pts = [(-1.3, 0.0), (1.0, 0.0), (1.0, J.b04_under(1.0) - 0.005), (-1.3, J.b04_under(-1.3) - 0.005)]
    with K.at(m, J.XZ_FRAME @ Matrix.Translation((0.0, 0.0, -6.0))):
        J.prism(m, pts, 0.0, J.TW, "Brick_RedBrown")
    ch = b["roof"]["chimneys"][0]
    K.chimney(m, ch["pos"][0], ch["pos"][1], 6.24, CHIMNEY_TOP, width=ch["size"][0],
              depth=ch["size"][2], pots=ch["pots"])
    return o, info
