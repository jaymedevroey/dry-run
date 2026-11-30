"""Batch 24 fittings: wheels, cabin, mirrors, handles, wipers, plates and rails, authored in the model frame."""

import math

from mathutils import Matrix, Vector

import vehicle as VH


def wheel(part, centre, side, w, rim_slot="Aluminium_Cast", tyre_slot="Tyre_Rubber"):
    """Tyre, alloy rim (five double spokes), hub, nuts and brake disc about the axle (local x, outward +)."""
    R, tw, rr = w["R"], w["tw"], w["rim_r"]
    M = Matrix.Translation(Vector(centre))
    if side < 0:
        M = M @ Matrix.Rotation(math.pi, 4, "Z")
    part.model_frame()
    part.push(M)
    h = tw / 2
    mid = (rr + R) / 2
    tyre = [(-h + 0.012, rr), (-h, rr + 0.03), (-h - 0.004, mid), (-h + 0.002, R - 0.035), (-h + 0.012, R - 0.010),
            (-h + 0.03, R), (-0.045, R), (-0.042, R - 0.008), (-0.032, R - 0.008), (-0.029, R), (0.029, R),
            (0.032, R - 0.008), (0.042, R - 0.008), (0.045, R), (h - 0.03, R), (h - 0.012, R - 0.010),
            (h - 0.002, R - 0.035), (h + 0.004, mid), (h, rr + 0.03), (h - 0.012, rr)]
    VH.revolve(part, tyre, tyre_slot, 36, loop=True)
    barrel = [(h - 0.004, rr + 0.012), (h - 0.014, rr + 0.012), (h - 0.016, rr - 0.004), (-h + 0.016, rr - 0.004),
              (-h + 0.012, rr + 0.008), (-h + 0.004, rr + 0.008), (-h + 0.004, rr - 0.018), (h - 0.006, rr - 0.018)]
    VH.revolve(part, barrel, rim_slot, 36, loop=True)
    hub = [(h - 0.075, 0.0), (h - 0.075, 0.085), (h - 0.040, 0.085), (h - 0.030, 0.072), (h - 0.026, 0.040),
           (h - 0.022, 0.0)]
    VH.revolve(part, hub, rim_slot, 20, loop=False)
    for k in range(5):
        base = 2 * math.pi * k / 5
        for sg in (-1, 1):
            t0, t1 = base + sg * 0.10, base + sg * 0.17
            r0, r1 = 0.07, rr - 0.016
            p0 = Vector((h - 0.048, r0 * math.cos(t0), r0 * math.sin(t0)))
            p1 = Vector((h - 0.014, r1 * math.cos(t1), r1 * math.sin(t1)))
            part.bar(p0, p1, 0.024, 0.02, rim_slot, up=(1, 0, 0), bevel=0.003)
        tn = base + math.pi / 5
        c = Vector((0, 0.05 * math.cos(tn), 0.05 * math.sin(tn)))
        part.cyl(c + Vector((h - 0.032, 0, 0)), c + Vector((h - 0.018, 0, 0)), 0.0095, "Stainless_Brushed", segs=6)
    VH.revolve(part, [(-0.035, 0.0), (-0.035, 0.155), (-0.005, 0.155), (-0.005, 0.0)], "Tool_Steel_Dark", 24, loop=False)
    part.pop()
    part.pop()


def seat(part, x, y_front, z_floor, w=0.5, slot="Fabric_Nylon", headrest=True, depth=0.5, lean=13.0):
    part.model_frame()
    part.box((x - w / 2, y_front - depth, z_floor + 0.17), (x + w / 2, y_front, z_floor + 0.31), slot, bevel=0.03, seg=2)
    part.push(Matrix.Translation((x, y_front - depth + 0.08, z_floor + 0.24)) @ Matrix.Rotation(math.radians(lean), 4, "X"))
    part.box((-w / 2, -0.12, 0.0), (w / 2, 0.0, 0.62), slot, bevel=0.03, seg=2)
    if headrest:
        for hx in ((0.0,) if w < 0.7 else (-w / 4, w / 4)):
            part.box((hx - 0.13, -0.10, 0.66), (hx + 0.13, -0.03, 0.84), slot, bevel=0.02, seg=2)
    part.pop()
    part.pop()


def dash(part, body, s0, s1, z0, z1, wi, driver_x):
    part.model_frame()
    y0, y1 = body.y(s0), body.y(s1)
    part.box((-wi, y0, z0), (wi, y1, z1), "Plastic_Dark", bevel=0.02, seg=2)
    part.box((driver_x - 0.17, y0 + 0.02, z1 - 0.005), (driver_x + 0.17, y0 + 0.16, z1 + 0.06), "Plastic_Dark",
             bevel=0.015, seg=2)
    part.box((-0.12, y0 - 0.01, z0 + 0.05), (0.12, y0 + 0.02, z1 - 0.06), "Plastic_Dark", bevel=0.004)
    hub = Vector((driver_x, y0 - 0.30, z1 - 0.02))
    axis = Vector((0, -0.9, 0.42)).normalized()
    F = VH.frame_at(hub, axis)
    ring = [(0.016 * math.cos(2 * math.pi * i / 8), 0.185 + 0.016 * math.sin(2 * math.pi * i / 8)) for i in range(8)]
    VH.revolve(part, ring, "Plastic_Dark", 28, loop=True, frame=F)
    VH.revolve(part, [(-0.03, 0.0), (-0.03, 0.055), (0.02, 0.055), (0.03, 0.04), (0.03, 0.0)], "Plastic_Dark", 16,
               loop=False, frame=F)
    part.push(F)
    for th in (0.0, math.pi, -math.pi / 2):
        part.bar((0, 0.04 * math.cos(th), 0.04 * math.sin(th)), (0, 0.175 * math.cos(th), 0.175 * math.sin(th)),
                 0.035, 0.014, "Plastic_Dark", up=(1, 0, 0))
    part.pop()
    part.cyl(hub - axis * 0.03, hub - axis * 0.30, 0.03, "Plastic_Dark", segs=10)
    part.pop()


def mirror(part, body, s, z, side, housing_slot, big=False):
    p, n = body.side_point(s, z, side)
    sx = 1 if side > 0 else -1
    reach = 0.28 if big else 0.21
    hz = 0.14 if big else 0.07
    part.model_frame()
    x0 = p.x - sx * 0.02
    x1 = p.x + sx * 0.07
    part.box((min(x0, x1), p.y - 0.03, z - 0.03), (max(x0, x1), p.y + 0.05, z + 0.02), housing_slot, bevel=0.008,
             core=False)
    a, b = p.x + sx * 0.05, p.x + sx * reach
    part.box((min(a, b), p.y - 0.035, z - hz), (max(a, b), p.y + 0.08, z + hz), housing_slot, bevel=0.022, seg=2,
             core=False)
    a, b = p.x + sx * 0.065, p.x + sx * (reach - 0.015)
    part.box((min(a, b), p.y - 0.040, z - hz + 0.014), (max(a, b), p.y - 0.034, z + hz - 0.014), "Mirror_Glass",
             core=False)
    part.pop()


def handle(part, body, s, z, side, slot, length=0.15):
    p, n = body.side_point(s, z, side)
    sx = 1 if side > 0 else -1
    part.model_frame()
    a, b = p.x - sx * 0.006, p.x + sx * 0.024
    part.box((min(a, b), p.y - length / 2, z - 0.016), (max(a, b), p.y + length / 2, z + 0.016), slot, bevel=0.007,
             seg=2, core=False)
    part.pop()


def wiper(part, body, s, x_pivot, x_tip, lift=0.014):
    part.model_frame()
    y = body.y(s)
    n = 6
    pts = []
    for i in range(n + 1):
        x = x_pivot + (x_tip - x_pivot) * i / n
        pts.append(Vector((x, y, body.top_z(s, x) + lift)))
    part.bar(pts[0], pts[-1], 0.016, 0.012, "Plastic_Dark", up=(0, 0, 1), bevel=0.002)
    for a, b in zip(pts[1:], pts[2:]):
        part.bar(a - Vector((0, 0, 0.006)), b - Vector((0, 0, 0.006)), 0.012, 0.008, "Rubber_Smooth", up=(0, 0, 1))
    part.cyl(pts[0] - Vector((0, 0, 0.02)), pts[0] + Vector((0, 0, 0.012)), 0.014, "Plastic_Dark", segs=10)
    part.pop()


def plate(part, x, z, y_face, out, slot, w=0.52, h=0.111, t=0.0115):
    """A plate standing on the plane y = y_face, its face `out` (+1 front, -1 rear) metres... proud by t."""
    part.model_frame()
    y0, y1 = sorted((y_face - out * 0.012, y_face + out * t))
    part.box((x - w / 2, y0, z - h / 2), (x + w / 2, y1, z + h / 2), slot, bevel=0.002)
    part.pop()


def panel(part, x0, x1, z0, z1, y_face, out, t, slot, bevel=0.004, core=True):
    part.model_frame()
    y0, y1 = sorted((y_face, y_face + out * t))
    part.box((x0, y0, z0), (x1, y1, z1), slot, bevel=bevel, seg=2 if bevel >= 0.01 else 1, core=core)
    part.pop()