"""Shape helpers for hero props (added for Batch08_ToolsGear; new module, nothing else in drylib changes).

Everything builds into a geo.Model's bmesh in its current frame (model.push / model.pop), as closed solids:

    lathe     a surface of revolution from an (r, z) profile, poles where r = 0, caps where it is not
    plate     a 2D outline extruded between two heights (picks, wrenches, claws, card bodies), optional chamfer
    tube      a closed tube from a function (ring i, segment k) -> point, capped with fans (fabric bodies, bits)
    sweep     2D sections swept along a polyline (hex bars, webbing, lanyards, cords)
    knurl     a diamond-knurled cylinder band (checkerboard of peaks and valleys)
    cap_screw a socket head cap screw head with a real hex socket
    text      raised lettering from Blender's built-in font, lying in the XY plane, depth along +Z
    shell     a fabric sheet with thickness from a grid of points (open edges get a rim)
    label     printed lettering without relief: a plate whose top face is cut into glyphs and ground (round 3)

Frames: `frame(origin, x, y)` gives a Matrix whose z = x cross y.
"""

import math

import bmesh
import bpy
from mathutils import Matrix, Vector


def frame(origin, x, y):
    x = Vector(x).normalized()
    y = Vector(y)
    y = (y - x * y.dot(x)).normalized()
    z = x.cross(y)
    return Matrix(((x.x, y.x, z.x, origin[0]), (x.y, y.y, z.y, origin[1]), (x.z, y.z, z.z, origin[2]), (0, 0, 0, 1)))


def axis_frame(p0, p1, up=None):
    """A frame at p0 whose +z runs to p1 (for lathes along an arbitrary axis)."""
    a = (Vector(p1) - Vector(p0)).normalized()
    helper = Vector(up) if up is not None else (Vector((0, 0, 1)) if abs(a.z) < 0.9 else Vector((1, 0, 0)))
    x = helper.cross(a).normalized()
    y = a.cross(x)
    return frame(p0, x, y)


def _v(m, co, core=True):
    return m._vert(co, core)


def _face(m, verts, slot):
    f = m.bm.faces.new(verts)
    f.material_index = m.slot(slot)
    return f


def lathe(m, profile, slot, segs=16, phase=0.0, slots=None, core=True, at=None):
    """Revolve profile [(r, z), ...] (z rising, solid on the axis side) about the local z axis.
    slots: optional slot per profile segment. at: optional frame (Matrix) pushed for this part."""
    if at is not None:
        m.push(at)
    rings = []
    for r, z in profile:
        if r < 1e-7:
            rings.append([_v(m, (0.0, 0.0, z), core)])
        else:
            ring = []
            for i in range(segs):
                t = phase + 2 * math.pi * i / segs
                ring.append(_v(m, (r * math.cos(t), r * math.sin(t), z), core))
            rings.append(ring)
    for s in range(len(rings) - 1):
        a, b = rings[s], rings[s + 1]
        sl = slots[s] if slots else slot
        if len(a) == 1 and len(b) == 1:
            continue
        for i in range(segs):
            j = (i + 1) % segs
            if len(a) == 1:
                _face(m, (a[0], b[j], b[i]), sl)
            elif len(b) == 1:
                _face(m, (a[i], a[j], b[0]), sl)
            else:
                _face(m, (a[i], a[j], b[j], b[i]), sl)
    if len(rings[0]) > 1:
        _face(m, list(reversed(rings[0])), slots[0] if slots else slot)
    if len(rings[-1]) > 1:
        _face(m, rings[-1], slots[-1] if slots else slot)
    m.parts += 1
    if at is not None:
        m.pop()


def chamfered_cyl(r, z0, z1, c):
    """Profile of a cylinder with a c chamfer on both end edges (for lathe)."""
    c = min(c, r * 0.45, (z1 - z0) * 0.45)
    return [(0.0, z0), (r - c, z0), (r, z0 + c), (r, z1 - c), (r - c, z1), (0.0, z1)]


def plate(m, outline, z0, z1, slot, side=None, chamfer=0.0, seg=1, core=True, at=None):
    """Extrude a 2D outline (counter-clockwise seen from +z) from z0 to z1."""
    if at is not None:
        m.push(at)
    bot = [_v(m, (x, y, z0), core) for x, y in outline]
    top = [_v(m, (x, y, z1), core) for x, y in outline]
    made = [_face(m, list(reversed(bot)), slot), _face(m, top, slot)]
    n = len(outline)
    for i in range(n):
        j = (i + 1) % n
        made.append(_face(m, (bot[i], bot[j], top[j], top[i]), side or slot))
    if chamfer > 0:
        m._bevel(made, chamfer, seg, side or slot)
    m.parts += 1
    if at is not None:
        m.pop()
    return made


def tube(m, point, nu, nv, slot, caps=(True, True), core=True, slot_fn=None, cap_slots=(None, None), apex=(None, None)):
    """Closed tube: point(i, k) for ring i in 0..nv-1 (along) and segment k in 0..nu-1 (around, counter-clockwise
    seen from the end ring nv-1 looking back). End rings are closed with a fan to their centroid."""
    rings = [[_v(m, point(i, k), core) for k in range(nu)] for i in range(nv)]
    for i in range(nv - 1):
        for k in range(nu):
            j = (k + 1) % nu
            _face(m, (rings[i][k], rings[i][j], rings[i + 1][j], rings[i + 1][k]), slot_fn(i, k) if slot_fn else slot)
    for end, ring in ((0, rings[0]), (1, rings[-1])):
        if not caps[end]:
            continue
        c = Vector((0, 0, 0))
        for v in ring:
            c += v.co
        c /= len(ring)
        if apex[end] is not None:
            c = m.stack[-1] @ Vector(apex[end])
        cv = m.bm.verts.new(c)
        cs = cap_slots[end] or slot
        for k in range(nu):
            j = (k + 1) % nu
            if end == 0:
                _face(m, (ring[j], ring[k], cv), cs)
            else:
                _face(m, (ring[k], ring[j], cv), cs)
    m.parts += 1
    return rings


def path_frames(path, up):
    """Rotation-minimising-ish frames along a polyline: (point, x, y, t) with (x, y, t) right handed."""
    pts = [Vector(p) for p in path]
    out = []
    n = len(pts)
    per_point = hasattr(up[0], "__len__")
    ref = None if per_point else Vector(up)
    for i in range(n):
        a = pts[max(i - 1, 0)]
        b = pts[min(i + 1, n - 1)]
        t = (b - a).normalized()
        u = Vector(up[i]) if per_point else ref
        x = u.cross(t)
        if x.length < 1e-6:
            x = Vector((1, 0, 0)).cross(t)
        x.normalize()
        y = t.cross(x)
        out.append((pts[i], x, y, t))
    return out


def sweep(m, path, sections, slot, up=(0, 0, 1), caps=(True, True), core=True, slot_fn=None, cap_slots=(None, None)):
    """Sweep 2D sections (one per path point, or one for all; counter-clockwise in (x, y)) along path.
    x = up cross tangent, y = tangent cross x. up: one vector, or one per point."""
    if not isinstance(sections[0][0], (list, tuple)):
        sections = [sections]
    frames = path_frames(path, up)
    if len(sections) == 1:
        sections = sections * len(frames)

    def point(i, k):
        p, x, y, _ = frames[i]
        a, b = sections[i][k]
        return p + x * a + y * b

    return tube(m, point, len(sections[0]), len(frames), slot, caps=caps, core=core, slot_fn=slot_fn, cap_slots=cap_slots)


def rect(w, h, cx=0.0, cy=0.0):
    return [(cx - w / 2, cy - h / 2), (cx + w / 2, cy - h / 2), (cx + w / 2, cy + h / 2), (cx - w / 2, cy + h / 2)]


def rounded_rect(w, h, r, seg=3, cx=0.0, cy=0.0):
    r = min(r, w / 2 - 1e-5, h / 2 - 1e-5)
    pts = []
    for (sx, sy, a0) in ((1, -1, -90), (1, 1, 0), (-1, 1, 90), (-1, -1, 180)):
        ccx, ccy = cx + sx * (w / 2 - r), cy + sy * (h / 2 - r)
        for s in range(seg + 1):
            a = math.radians(a0 + 90 * s / seg)
            pts.append((ccx + r * math.cos(a), ccy + r * math.sin(a)))
    return pts


def circle(r, n, cx=0.0, cy=0.0, phase=0.0):
    return [(cx + r * math.cos(phase + 2 * math.pi * i / n), cy + r * math.sin(phase + 2 * math.pi * i / n)) for i in range(n)]


def hexagon(af, cx=0.0, cy=0.0, mid=False):
    """Regular hexagon by its width across flats; mid=True adds edge midpoints (12 vertices)."""
    rc = af / math.sqrt(3)
    pts = []
    for i in range(6):
        a = math.radians(30 + 60 * i)
        p = (cx + rc * math.cos(a), cy + rc * math.sin(a))
        pts.append(p)
        if mid:
            b = math.radians(30 + 60 * (i + 1))
            q = (cx + rc * math.cos(b), cy + rc * math.sin(b))
            pts.append(((p[0] + q[0]) / 2, (p[1] + q[1]) / 2))
    return pts


def knurl(m, r, z0, z1, slot, cells=24, depth=0.0004, pitch=None, at=None, core=True):
    """Diamond knurl band on a cylinder of radius r from z0 to z1 (local z): a checkerboard of peaks (r) and valleys
    (r - depth); cells diamonds round the circumference. Ends are closed rings at r - depth / 2."""
    if at is not None:
        m.push(at)
    nu = cells * 2
    pitch = pitch or (2 * math.pi * r / cells)
    rows = max(2, int(round((z1 - z0) / (pitch / 2))))
    nv = rows + 1

    def point(i, k):
        z = z0 + (z1 - z0) * i / rows
        rr = r if (i + k) % 2 == 0 else r - depth
        if i == 0 or i == rows:
            rr = r - depth / 2
        t = 2 * math.pi * k / nu
        return Vector((rr * math.cos(t), rr * math.sin(t), z))

    tube(m, point, nu, nv, slot, core=core)
    if at is not None:
        m.pop()


def cap_screw(m, at, d, slot, socket_slot=None, head=None, socket_af=None, socket_depth=None, segs=16, core=True):
    """ISO 4762 socket head cap screw head seen from +z, standing on z = 0 of `at`: head diameter about 1.5 d,
    height d, hex socket 0.8 d deep... scaled from the nominal d."""
    socket_slot = socket_slot or slot
    hd = head or 1.5 * d
    hh = d
    af = socket_af or {3: 2.5, 4: 3.0, 5: 4.0, 6: 5.0, 8: 6.0}.get(int(round(d * 1000)), 0.8 * d * 1000) / 1000.0
    sd = socket_depth or 0.5 * hh
    m.push(at)
    r = hd / 2
    c = min(0.06 * hd, 0.0006)
    n = 12
    ring = lambda rad, z: [_v(m, (rad * math.cos(2 * math.pi * i / n + math.pi / 6), rad * math.sin(2 * math.pi * i / n + math.pi / 6), z), core) for i in range(n)]
    b = ring(r, 0.0)
    s1 = ring(r, hh - c)
    s2 = ring(r - c, hh)
    hx = [_v(m, (p[0], p[1], hh), core) for p in hexagon(af, mid=True)]
    # hexagon(mid=True) starts at 30 degrees and alternates corner, midpoint every 30 degrees, as the head ring does.
    hb = [_v(m, (p[0], p[1], hh - sd), core) for p in hexagon(af, mid=True)]
    _face(m, list(reversed(b)), slot)
    for i in range(n):
        j = (i + 1) % n
        _face(m, (b[i], b[j], s1[j], s1[i]), slot)
        _face(m, (s1[i], s1[j], s2[j], s2[i]), slot)
        _face(m, (s2[i], s2[j], hx[j], hx[i]), slot)
        _face(m, (hx[i], hx[j], hb[j], hb[i]), socket_slot)
    _face(m, hb, socket_slot)
    m.parts += 1
    m.pop()


def text(m, body, size, slot, depth=0.0002, at=None, align="CENTER", width=None, resolution=3, core=True, weld=2e-6):
    """Raised lettering lying in local XY (reading along +x, up +y), from z = 0 to z = depth."""
    cu = bpy.data.curves.new("txt", "FONT")
    cu.body = body
    cu.size = size
    cu.align_x = align
    cu.align_y = "CENTER"
    cu.extrude = depth / 2
    cu.resolution_u = resolution
    cu.fill_mode = "BOTH"
    ob = bpy.data.objects.new("txt", cu)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = ev.to_mesh()
    xs = [v.co.x for v in mesh.vertices]
    scale = 1.0
    if width is not None and xs and max(xs) - min(xs) > width:
        scale = width / (max(xs) - min(xs))
    if at is not None:
        m.push(at)
    vmap = [_v(m, (v.co.x * scale, v.co.y * scale, v.co.z + depth / 2), core) for v in mesh.vertices]
    for poly in mesh.polygons:
        try:
            _face(m, [vmap[i] for i in poly.vertices], slot)
        except ValueError:
            pass
    bmesh.ops.remove_doubles(m.bm, verts=vmap, dist=weld)
    live = [v for v in vmap if v.is_valid]
    bmesh.ops.dissolve_degenerate(m.bm, edges=list({e for v in live for e in v.link_edges}), dist=weld)
    if at is not None:
        m.pop()
    ev.to_mesh_clear()
    bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.curves.remove(cu)
    m.parts += 1


def shell(m, grid, thickness, slot, closed_u=False, inner_slot=None, rim_slot=None, core=True, slot_fn=None):
    """A sheet of cloth with thickness: grid[i][k] points (i along v, k along u). The outer surface is the grid with
    (du x dv) as its outward side; the inner surface sits `thickness` inside along the vertex normals. Open borders
    get a rim. Returns (outer rings, inner rings) of BMVerts."""
    nv, nu = len(grid), len(grid[0])
    P = [[Vector(p) for p in row] for row in grid]

    def normal(i, k):
        ka, kb = (k - 1) % nu if closed_u else max(k - 1, 0), (k + 1) % nu if closed_u else min(k + 1, nu - 1)
        ia, ib = max(i - 1, 0), min(i + 1, nv - 1)
        du = P[i][kb] - P[i][ka]
        dv = P[ib][k] - P[ia][k]
        n = du.cross(dv)
        return n.normalized() if n.length > 1e-12 else Vector((0, 0, 1))

    outer = [[_v(m, P[i][k], core) for k in range(nu)] for i in range(nv)]
    inner = [[_v(m, P[i][k] - normal(i, k) * thickness, core) for k in range(nu)] for i in range(nv)]
    ins = inner_slot or slot
    rs = rim_slot or slot
    ku = nu if closed_u else nu - 1
    for i in range(nv - 1):
        for k in range(ku):
            j = (k + 1) % nu
            _face(m, (outer[i][k], outer[i][j], outer[i + 1][j], outer[i + 1][k]), slot_fn(i, k) if slot_fn else slot)
            _face(m, (inner[i][k], inner[i + 1][k], inner[i + 1][j], inner[i][j]), ins)
    # rims: v borders
    for i, sgn in ((0, 1), (nv - 1, -1)):
        for k in range(ku):
            j = (k + 1) % nu
            if sgn > 0:
                _face(m, (outer[i][j], outer[i][k], inner[i][k], inner[i][j]), rs)
            else:
                _face(m, (outer[i][k], outer[i][j], inner[i][j], inner[i][k]), rs)
    if not closed_u:
        for k, sgn in ((0, 1), (nu - 1, -1)):
            for i in range(nv - 1):
                if sgn > 0:
                    _face(m, (outer[i][k], outer[i + 1][k], inner[i + 1][k], inner[i][k]), rs)
                else:
                    _face(m, (outer[i + 1][k], outer[i][k], inner[i][k], inner[i + 1][k]), rs)
    m.parts += 1
    return outer, inner


# ---------------------------------------------------------------- round 3 of Batch08 (added)

def label(m, body, size, slot, ink_slot, w, h, t, at=None, resolution=4, width=None, core=True):
    """Printed lettering as geometry without relief: a closed plate w x h in local XY from z = 0 to z = t, whose top
    face is cut into the glyphs (ink_slot) and the ground between them (slot) by a constrained Delaunay triangulation
    of the font outlines. One closed solid, nothing coplanar on top of anything, and half the triangles of raised
    lettering (two per outline segment instead of four). The text reads along +x seen from +z; resolution 4 gives
    16 segments round a closed curve; width: the text is scaled down to fit it. Returns the triangle count."""
    from mathutils.geometry import delaunay_2d_cdt
    cu = bpy.data.curves.new("lbl", "FONT")
    cu.body = body
    cu.size = size
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    cu.resolution_u = resolution
    cu.fill_mode = "NONE"
    ob = bpy.data.objects.new("lbl", cu)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = ev.to_mesh()
    pts = [Vector((v.co.x, v.co.y)) for v in mesh.vertices]
    edges = [tuple(e.vertices) for e in mesh.edges]
    ev.to_mesh_clear()
    bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.curves.remove(cu)
    if not pts or not edges:
        raise ValueError(f"{m.name}: label '{body}' gave no outline")
    x0, x1 = min(p.x for p in pts), max(p.x for p in pts)
    y0, y1 = min(p.y for p in pts), max(p.y for p in pts)
    k = min(1.0, width / (x1 - x0)) if width else 1.0
    c = Vector(((x0 + x1) / 2, (y0 + y1) / 2))
    pts = [(p - c) * k for p in pts]
    if (x1 - x0) * k > w or (y1 - y0) * k > h:
        raise ValueError(f"{m.name}: label '{body}' is larger than its plate")
    n0 = len(pts)
    verts = pts + [Vector((-w / 2, -h / 2)), Vector((w / 2, -h / 2)), Vector((w / 2, h / 2)), Vector((-w / 2, h / 2))]
    cons = edges + [(n0, n0 + 1), (n0 + 1, n0 + 2), (n0 + 2, n0 + 3), (n0 + 3, n0)]
    ov, _, faces, _, _, _ = delaunay_2d_cdt(verts, cons, [], 0, 1e-7)

    def inked(p):                              # even-odd rule against the glyph outlines
        hit = False
        for a, b in edges:
            pa, pb = pts[a], pts[b]
            if (pa.y > p.y) != (pb.y > p.y) and pa.x + (p.y - pa.y) * (pb.x - pa.x) / (pb.y - pa.y) > p.x:
                hit = not hit
        return hit

    if at is not None:
        m.push(at)
    top = [_v(m, (p.x, p.y, t), core) for p in ov]
    directed = set()
    count = 0
    for f in faces:
        f = list(f)
        if len(f) != 3:
            raise ValueError(f"{m.name}: label '{body}': the triangulation gave a face of {len(f)} corners")
        a, b, c3 = f
        if (ov[b] - ov[a]).cross(ov[c3] - ov[a]) < 0:
            b, c3 = c3, b
        _face(m, (top[a], top[b], top[c3]), ink_slot if inked((ov[a] + ov[b] + ov[c3]) / 3) else slot)
        directed.update(((a, b), (b, c3), (c3, a)))
        count += 1
    rim = {i: j for i, j in directed if (j, i) not in directed}      # the plate's outline, counter-clockwise
    bot = {i: _v(m, (ov[i].x, ov[i].y, 0.0), core) for i in rim}
    for i, j in rim.items():
        _face(m, (top[i], bot[i], bot[j], top[j]), slot)
        count += 2
    loop = [next(iter(rim))]
    while rim[loop[-1]] != loop[0]:
        loop.append(rim[loop[-1]])
    _face(m, [bot[i] for i in reversed(loop)], slot)
    count += len(loop) - 2
    if at is not None:
        m.pop()
    m.parts += 1
    return count


# ---------------------------------------------------------------- round 2 of Batch08 (added)

def boolean(m, build_solid, build_cutter, op="DIFFERENCE", weld=4e-5):
    """Build a solid and a cutter in two scratch models (identity frame), apply Blender's exact boolean, and add the
    result to m in its current frame. Faces cut by the cutter take the cutter's slot (that is how a ground slot or a
    stamped mark gets its own material)."""
    from . import geo
    a = geo.Model("tmp_bool_a")
    build_solid(a)
    b = geo.Model("tmp_bool_b")
    build_cutter(b)

    def to_obj(model, tag):
        me = bpy.data.meshes.new(tag)
        model.bm.to_mesh(me)
        for s in model.slots:
            mat = bpy.data.materials.get("__slot__" + s) or bpy.data.materials.new("__slot__" + s)
            me.materials.append(mat)
        ob = bpy.data.objects.new(tag, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob

    oa, ob = to_obj(a, "tmpA"), to_obj(b, "tmpB")
    mod = oa.modifiers.new("Bool", "BOOLEAN")
    mod.operation = op
    mod.object = ob
    mod.solver = "EXACT"
    try:
        mod.material_mode = "TRANSFER"
    except Exception:
        pass
    with bpy.context.temp_override(object=oa, active_object=oa, selected_objects=[oa]):
        bpy.ops.object.modifier_apply(modifier=mod.name)
    names = [mt.name[len("__slot__"):] for mt in oa.data.materials]
    bm2 = bmesh.new()
    bm2.from_mesh(oa.data)
    # exact booleans leave slivers where cut walls meet existing edges: weld and collapse below 40 microns
    bmesh.ops.remove_doubles(bm2, verts=list(bm2.verts), dist=2e-6)
    bmesh.ops.dissolve_degenerate(bm2, edges=list(bm2.edges), dist=weld)
    bmesh.ops.dissolve_degenerate(bm2, edges=list(bm2.edges), dist=weld)
    bm2.verts.ensure_lookup_table()
    bm2.verts.index_update()
    M = m.stack[-1]
    vmap = [m.bm.verts.new(M @ v.co) for v in bm2.verts]
    for f in bm2.faces:
        try:
            nf = m.bm.faces.new([vmap[v.index] for v in f.verts])
        except ValueError:
            continue
        nf.material_index = m.slot(names[f.material_index] if f.material_index < len(names) else names[0])
    bm2.free()
    for o in (oa, ob):
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.meshes.remove(me)
    a.bm.free()
    b.bm.free()
    m.parts += 1


def polar(radius_fn, thetas, centre=(0.0, 0.0)):
    """A star-shaped 2D section from a polar radius function sampled at the given angles (degrees)."""
    return [(centre[0] + radius_fn(t) * math.cos(math.radians(t)), centre[1] + radius_fn(t) * math.sin(math.radians(t)))
            for t in thetas]


def superellipse_r(a, b, e=4.0):
    def r(t):
        c, s = abs(math.cos(math.radians(t))), abs(math.sin(math.radians(t)))
        return 1.0 / ((c / a) ** e + (s / b) ** e) ** (1.0 / e)
    return r


def grid_disc(m, r_out, z0, z1, slot, segs=48, rings=3, edge_slot=None, at=None, core=True):
    """A thin disc built from concentric quad rings (no long fan triangles: flat glass shades clean)."""
    if at is not None:
        m.push(at)
    radii = [r_out * (i + 1) / rings for i in range(rings)]
    tops, bots = [], []
    for z, store in ((z0, bots), (z1, tops)):
        c = _v(m, (0.0, 0.0, z), core)
        store.append([c])
        for r in radii:
            store.append([_v(m, (r * math.cos(2 * math.pi * k / segs), r * math.sin(2 * math.pi * k / segs), z), core)
                          for k in range(segs)])
    for store, up in ((tops, True), (bots, False)):
        c = store[0][0]
        ring = store[1]
        for k in range(segs):
            j = (k + 1) % segs
            _face(m, (c, ring[k], ring[j]) if up else (c, ring[j], ring[k]), slot)
        for i in range(1, rings):
            a, b = store[i], store[i + 1]
            for k in range(segs):
                j = (k + 1) % segs
                _face(m, (a[k], b[k], b[j], a[j]) if up else (a[k], a[j], b[j], b[k]), slot)
    ot, ob = tops[-1], bots[-1]
    for k in range(segs):
        j = (k + 1) % segs
        _face(m, (ob[k], ob[j], ot[j], ot[k]), edge_slot or slot)
    m.parts += 1
    if at is not None:
        m.pop()
