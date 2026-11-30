"""Batch 24 vehicle specs (docs/level/L1_block.json `vehicles`): V01 panel van, V02 estate, V03 hatchback, V04 small
saloon. Generic present-day European vehicles of this batch's own design: no maker's grille, light signature, badge or
name; plates carry no registration (blank). Sizes are the JSON boxes: width x, height y, length z (Unity)."""

import math

from mathutils import Matrix, Vector

from drylib import rig as RG
import fittings as FT
import vehicle as VH

DARK = "Plastic_Dark"
EMIT = (("lamp_head", "Lamp_Head", "Emit_Car_Head"), ("lamp_tail", "Lamp_Tail", "Emit_Car_Tail"),
        ("lamp_ind", "Lamp_Indicator", "Emit_Car_Indicator"))


def make(sp):
    rig = RG.Rig(sp["model"], sp["model"], sp["role"], kind="prop", front=(0, 1, 0))
    body = VH.Body(sp).build()
    rig.body = body
    rig.spec = sp
    B = rig.part("Body", note="painted shell with shut lines, cabin, fittings (static)")
    body.emit_shell(B, sp["interior"](body))
    G = rig.part("Glass", parent=B, note="tinted glazing (static, transparent in Unity)")
    body.patch(G, "glass", gap=0.006, t=0.005, off=-0.003, slot="Glass_Car_Tint")
    rig.moving = []
    for op, name, slot in EMIT:
        P = rig.part(name, parent=B, note=f"lamp lenses, emitter {slot}, off by default",
                     emitter=dict(slot=slot, state="off by default"))
        body.patch(P, op, gap=0.003, t=0.03, off=0.0, slot=slot)
    w = sp["wheel"]
    for sa, tag in ((sp["axles"][1], "F"), (sp["axles"][0], "R")):
        for side in (1, -1):
            c = (side * (sp["W"] / 2 - 0.03 - w["tw"] / 2), body.y(sa), w["R"])
            P = rig.part(f"Wheel_{tag}{'R' if side > 0 else 'L'}", parent=B, loc=c,
                         note="tyre and rim, pivot on the axle, turns about local x")
            FT.wheel(P, c, side, w)
            rig.moving.append(dict(part=P.name, kind="spin", axis_model=(1, 0, 0), pivot_model=c))
    sp["details"](rig, body, B)
    rig.footprint = ((-sp["W"] / 2, -sp["L"] / 2, 0.0), (sp["W"] / 2, sp["L"] / 2, sp["H"]))
    rig.builder = f"docs/level/L1_block.json vehicles {sp['id']} size"
    return rig


def car_common(rig, body, B, sp, d):
    """Plates, grille, mirrors, handles, wipers and the cabin of a car."""
    Lb = body.Lb
    yf, yr = body.y(Lb), body.y(0.0)
    FT.plate(B, 0.0, d["plate_front_z"], yf, 1, "Plastic_White")
    FT.plate(B, 0.0, d["plate_rear_z"], yr, -1, "Plate_Yellow")
    gx, gz0, gz1 = d["grille"]
    FT.panel(B, -gx, gx, gz0, gz1, yf - 0.03, 1, 0.035, DARK, bevel=0.012)
    ix, iz0, iz1 = d["intake"]
    FT.panel(B, -ix, ix, iz0, iz1, yf - 0.03, 1, 0.035, DARK, bevel=0.012)
    FT.panel(B, -d["diffuser"], d["diffuser"], 0.30, 0.355, yr + 0.03, -1, 0.036, DARK, bevel=0.01)
    for side in (1, -1):
        FT.mirror(B, body, d["mirror_s"], body.zs(d["mirror_s"]) + 0.07, side, sp["paint"])
        for s in d["handles"]:
            FT.handle(B, body, s, body.zs(s) - 0.075, side, sp["paint"])
    s = d["wiper_s"]
    FT.wiper(B, body, s, 0.50, -0.08)
    FT.wiper(B, body, s, -0.10, -0.60)
    if d.get("rear_wiper_s"):
        FT.wiper(B, body, d["rear_wiper_s"], 0.0, -0.36)
    zfl = body.zf(2.0) + 0.016
    s0, s1 = d["dash"]
    zs = body.zs(s1)
    FT.dash(B, body, s0, s1, zs - 0.24, zs + 0.03, sp["W"] / 2 - 0.13, 0.37)
    for x in (0.37, -0.37):
        FT.seat(B, x, body.y(d["front_seat"]), zfl)
    FT.seat(B, 0.0, body.y(d["rear_seat"]), zfl, w=1.30, depth=0.46, lean=18.0)
    B.model_frame()
    B.cyl((-0.48, yr - 0.005, 0.255), (-0.48, yr + 0.30, 0.255), 0.032, "Stainless_Brushed", segs=12)
    B.pop()


def spoiler(B, body, s0, s1, half):
    """A dark roof spoiler over the top of the rear window."""
    B.model_frame()
    z0 = min(body.top_z(s, 0.0) for s in (s0, s1)) - 0.01
    z1 = max(body.top_z(s, half) for s in (s0, s1)) + 0.025
    B.box((-half, body.y(s0), z0), (half, body.y(s1), min(z1, body.sp["H"] - 0.003)), DARK, bevel=0.01, seg=2)
    B.pop()


# ---------------------------------------------------------------- V03 hatchback

def hatch_details(rig, body, B):
    sp = rig.spec
    car_common(rig, body, B, sp, dict(plate_front_z=0.45, plate_rear_z=0.60, grille=(0.36, 0.53, 0.60),
                                      intake=(0.50, 0.31, 0.38), diffuser=0.55, mirror_s=3.02,
                                      handles=(2.30, 1.18), wiper_s=3.25, rear_wiper_s=0.17, dash=(2.86, 3.22),
                                      front_seat=2.62, rear_seat=1.62))
    B.model_frame()
    s = 0.56
    y = body.y(s)
    z0 = body.top_z(s, 0.0) - 0.01
    B.box((-0.024, y - 0.08, z0), (0.024, y + 0.08, min(z0 + 0.06, sp["H"] - 0.004)), DARK, bevel=0.012, seg=2)
    spoiler(B, body, 0.40, 0.52, 0.55)
    B.pop()


HATCH = dict(
    id="V03", model="SM_L1_Vehicles_Hatchback", role="parked five-door hatchback, silver (quay bay east)",
    W=1.80, L=4.35, H=1.50, plate_t=0.012, paint="Paint_Car_Silver", under_slot=DARK, shut_slot=DARK,
    axles=(0.83, 3.50), wheel=dict(R=0.33, tw=0.215, rim_r=0.229), Rp_rear=0.14, Rp_front=0.32, arch_gap=0.03,
    zt=[(0, 0.96), (0.05, 1.03), (0.10, 1.08), (0.25, 1.26), (0.50, 1.44), (0.8, 1.49), (1.6, 1.50), (2.2, 1.49),
        (2.45, 1.45), (2.9, 1.24), (3.35, 0.99), (3.7, 0.93), (4.0, 0.86), (4.2, 0.78), (4.326, 0.64)],
    zs=[(0, 0.88), (0.2, 1.01), (0.5, 1.05), (1.2, 1.035), (3.3, 0.955), (3.7, 0.90), (4.0, 0.83), (4.2, 0.76),
        (4.326, 0.62)],
    ze_off=[(0, 0.03), (0.08, 0.03), (0.30, 0.09), (2.45, 0.09), (3.35, 0.02), (4.326, 0.012)],
    we=[(0, 0.62), (0.3, 0.66), (2.45, 0.66), (3.35, 0.78), (4.326, 0.78)],
    zf=[(0, 0.30), (0.18, 0.21), (0.45, 0.17), (3.95, 0.17), (4.2, 0.24), (4.326, 0.30)],
    zm=0.72, lamp_h=0.12, rb=0.06, tumble=0.045, pillar_w=0.07, bow_front=0.10, bow_rear=0.05,
    rules=[("glass", 2.47, 3.33, 18, 24, "B"), ("glass", 0.10, 0.48, 18, 24, "B"),
           ("glass", 2.14, 3.08, 12, 16, "B"), ("glass", 1.05, 2.04, 12, 16, "B"), ("glass", 0.60, 0.97, 12, 16, "B"),
           ("body", 2.04, 2.14, 11, 17, "B", DARK), ("body", 0.97, 1.05, 11, 17, "B", DARK),
           ("body", 0.60, 3.10, 11, 12, "B", DARK), ("body", 0.60, 3.10, 16, 17, "B", DARK),
           ("lamp_head", 4.05, 4.4, 8, 11, "B"), ("lamp_ind", 4.10, 4.4, 7, 8, "B"), ("lamp_tail", 0.0, 0.24, 7, 11, "B")],
    breaks=[0.10, 0.24, 0.48, 0.60, 0.97, 1.05, 2.04, 2.14, 2.47, 3.08, 3.10, 3.33, 4.05, 4.10],
    seams=[(3.12, 4, 11, "B"), (2.09, 4, 11, "B"), (1.01, 4, 11, "B"), (4.24, 10, 24, "B"), (4.03, 2, 8, "B"),
           (0.16, 2, 8, "B")],
    bands=[(0.0, 0.16, 2, 5, "B", DARK)],
    caps=dict(rear=dict(mx=0.06, mb=0.05, mt=0.03, frame=lambda z: DARK if z < 0.40 else "Paint_Car_Silver", fill="Paint_Car_Silver"),
              front=dict(mx=0.06, mb=0.04, mt=0.03, frame="Paint_Car_Silver", fill="Paint_Car_Silver")),
    interior=lambda body: (lambda c: DARK), details=hatch_details,
)

# ---------------------------------------------------------------- V02 estate

def estate_details(rig, body, B):
    sp = rig.spec
    car_common(rig, body, B, sp, dict(plate_front_z=0.45, plate_rear_z=0.62, grille=(0.38, 0.53, 0.60),
                                      intake=(0.52, 0.31, 0.39), diffuser=0.58, mirror_s=3.32,
                                      handles=(2.55, 1.48), wiper_s=3.55, rear_wiper_s=0.12, dash=(3.15, 3.52),
                                      front_seat=2.92, rear_seat=1.95))
    B.model_frame()
    H = sp["H"]
    for sx in (1, -1):
        x = sx * 0.60
        a, b = body.y(0.50), body.y(2.50)
        B.bar((x, a, H - 0.015), (x, b, H - 0.015), 0.026, 0.03, "Aluminium_Cast", bevel=0.005)
        for s in (0.50, 1.50, 2.50):
            y = body.y(s)
            z0 = body.top_z(s, 0.60) - 0.01
            B.box((x - 0.016, y - 0.05, z0), (x + 0.016, y + 0.05, H - 0.02), DARK, bevel=0.006)
    B.box((-0.78, body.y(0.25), 0.95), (0.78, body.y(1.40), 0.97), DARK, bevel=0.004)
    B.pop()
    spoiler(B, body, 0.24, 0.36, 0.58)


ESTATE = dict(
    id="V02", model="SM_L1_Vehicles_Estate", role="parked estate with roof rails, dark grey (quay bay west; the "
    "tutorial speaker's car, a scouting stand inside it)",
    W=1.85, L=4.80, H=1.48, plate_t=0.012, paint="Paint_Car_DarkGrey", under_slot=DARK, shut_slot=DARK,
    axles=(1.07, 3.83), wheel=dict(R=0.33, tw=0.215, rim_r=0.229), Rp_rear=0.10, Rp_front=0.33, arch_gap=0.03,
    zt=[(0, 0.98), (0.05, 1.06), (0.12, 1.22), (0.26, 1.36), (0.40, 1.41), (0.7, 1.43), (2.4, 1.43), (2.72, 1.38),
        (3.2, 1.17), (3.66, 0.97), (4.0, 0.91), (4.4, 0.83), (4.65, 0.74), (4.776, 0.64)],
    zs=[(0, 0.89), (0.25, 1.0), (1.2, 1.0), (3.6, 0.945), (4.0, 0.88), (4.4, 0.81), (4.65, 0.72), (4.776, 0.62)],
    ze_off=[(0, 0.03), (0.1, 0.03), (0.28, 0.09), (2.72, 0.09), (3.66, 0.02), (4.776, 0.012)],
    we=[(0, 0.66), (0.3, 0.70), (2.72, 0.70), (3.66, 0.80), (4.776, 0.80)],
    zf=[(0, 0.30), (0.2, 0.21), (0.5, 0.17), (4.35, 0.17), (4.62, 0.24), (4.776, 0.30)],
    zm=0.72, lamp_h=0.12, rb=0.06, tumble=0.045, pillar_w=0.07, bow_front=0.10, bow_rear=0.05,
    rules=[("glass", 2.74, 3.64, 18, 24, "B"), ("glass", 0.08, 0.30, 18, 24, "B"),
           ("glass", 2.36, 3.36, 12, 16, "B"), ("glass", 1.30, 2.26, 12, 16, "B"), ("glass", 0.40, 1.22, 12, 16, "B"),
           ("body", 2.26, 2.36, 11, 17, "B", DARK), ("body", 1.22, 1.30, 11, 17, "B", DARK),
           ("body", 0.40, 3.38, 11, 12, "B", DARK), ("body", 0.40, 3.38, 16, 17, "B", DARK),
           ("lamp_head", 4.50, 4.9, 8, 11, "B"), ("lamp_ind", 4.55, 4.9, 7, 8, "B"), ("lamp_tail", 0.0, 0.22, 7, 11, "B")],
    breaks=[0.08, 0.22, 0.30, 0.40, 1.22, 1.30, 2.26, 2.36, 2.74, 3.36, 3.38, 3.64, 4.50, 4.55],
    seams=[(3.40, 4, 11, "B"), (2.31, 4, 11, "B"), (1.26, 4, 11, "B"), (4.69, 10, 24, "B"), (4.47, 2, 8, "B"),
           (0.15, 2, 8, "B")],
    bands=[(0.0, 0.16, 2, 5, "B", DARK)],
    caps=dict(rear=dict(mx=0.06, mb=0.05, mt=0.03, frame=lambda z: DARK if z < 0.40 else "Paint_Car_DarkGrey", fill="Paint_Car_DarkGrey"),
              front=dict(mx=0.06, mb=0.04, mt=0.03, frame="Paint_Car_DarkGrey", fill="Paint_Car_DarkGrey")),
    interior=lambda body: (lambda c: DARK), details=estate_details,
)


# ---------------------------------------------------------------- V04 small saloon

def saloon_details(rig, body, B):
    sp = rig.spec
    car_common(rig, body, B, sp, dict(plate_front_z=0.45, plate_rear_z=0.52, grille=(0.34, 0.53, 0.60),
                                      intake=(0.48, 0.31, 0.38), diffuser=0.52, mirror_s=3.10,
                                      handles=(2.32, 1.30), wiper_s=3.28, dash=(2.94, 3.30),
                                      front_seat=2.66, rear_seat=1.66))
    B.model_frame()
    B.box((-0.74, body.y(0.72), 1.0), (0.74, body.y(1.12), 1.02), DARK, bevel=0.004)
    B.pop()


SALOON = dict(
    id="V04", model="SM_L1_Vehicles_Saloon", role="parked small saloon, dark (Canal Side bay north)",
    W=1.75, L=4.45, H=1.45, plate_t=0.012, paint="Paint_Car_Dark", under_slot=DARK, shut_slot=DARK,
    axles=(0.92, 3.56), wheel=dict(R=0.32, tw=0.205, rim_r=0.216), Rp_rear=0.14, Rp_front=0.32, arch_gap=0.03,
    zt=[(0, 0.92), (0.05, 0.97), (0.15, 1.00), (0.55, 1.02), (0.64, 1.04), (0.95, 1.24), (1.30, 1.40), (1.6, 1.45),
        (2.25, 1.45), (2.52, 1.41), (2.95, 1.20), (3.38, 0.98), (3.75, 0.92), (4.05, 0.85), (4.30, 0.76),
        (4.426, 0.64)],
    zs=[(0, 0.86), (0.2, 0.95), (0.62, 0.97), (1.3, 0.95), (3.35, 0.90), (3.75, 0.87), (4.05, 0.81), (4.30, 0.74),
        (4.426, 0.62)],
    ze_off=[(0, 0.025), (0.62, 0.02), (0.72, 0.03), (1.1, 0.09), (2.52, 0.09), (3.38, 0.02), (4.426, 0.012)],
    we=[(0, 0.62), (0.55, 0.68), (0.66, 0.68), (1.15, 0.62), (2.52, 0.62), (3.38, 0.74), (4.426, 0.74)],
    zf=[(0, 0.30), (0.18, 0.21), (0.45, 0.17), (3.95, 0.17), (4.2, 0.24), (4.426, 0.30)],
    zm=0.70, lamp_h=0.12, rb=0.055, tumble=0.045, pillar_w=0.065, bow_front=0.10, bow_rear=0.06,
    rules=[("glass", 2.54, 3.36, 18, 24, "B"), ("glass", 0.68, 1.28, 18, 24, "B"),
           ("glass", 2.15, 3.14, 12, 16, "B"), ("glass", 1.14, 2.07, 12, 16, "B"),
           ("body", 2.07, 2.15, 11, 17, "B", DARK),
           ("body", 1.14, 3.16, 11, 12, "B", DARK), ("body", 1.14, 3.16, 16, 17, "B", DARK),
           ("lamp_head", 4.14, 4.5, 8, 11, "B"), ("lamp_ind", 4.20, 4.5, 7, 8, "B"), ("lamp_tail", 0.0, 0.30, 7, 11, "B")],
    breaks=[0.30, 0.66, 0.68, 1.14, 1.28, 2.07, 2.15, 2.54, 3.14, 3.16, 3.36, 4.14, 4.20],
    seams=[(3.18, 4, 11, "B"), (2.11, 4, 11, "B"), (1.10, 4, 11, "B"), (4.34, 10, 24, "B"), (0.66, 13, 24, "B"),
           (0.15, 2, 8, "B"), (4.11, 2, 8, "B")],
    bands=[(0.0, 0.16, 2, 4, "B", DARK)],
    caps=dict(rear=dict(mx=0.06, mb=0.05, mt=0.03, frame=lambda z: DARK if z < 0.38 else "Paint_Car_Dark", fill="Paint_Car_Dark"),
              front=dict(mx=0.06, mb=0.04, mt=0.03, frame="Paint_Car_Dark", fill="Paint_Car_Dark")),
    interior=lambda body: (lambda c: DARK), details=saloon_details,
)

# ---------------------------------------------------------------- V01 panel van

VAN_PAINT = "Paint_Car_SilverGrey"
VAN_BULKHEAD_S = 3.0
VAN_FLOOR_Z = 0.56


def van_details(rig, body, B):
    sp = rig.spec
    Lb = body.Lb
    yf, yr = body.y(Lb), body.y(0.0)
    FT.plate(B, 0.0, 0.47, yf, 1, "Plastic_White")
    FT.panel(B, -0.50, 0.50, 0.60, 0.75, yf - 0.03, 1, 0.036, DARK, bevel=0.015)
    for sx in (1, -1):
        FT.panel(B, sx * 0.62 - 0.10, sx * 0.62 + 0.10, 0.38, 0.44, yf - 0.03, 1, 0.035, DARK, bevel=0.01)
    for side in (1, -1):
        FT.mirror(B, body, 4.06, 1.20, side, DARK, big=True)
        FT.handle(B, body, 3.30, 1.03, side, DARK)
    FT.wiper(B, body, 4.17, 0.62, -0.10)
    FT.wiper(B, body, 4.17, -0.05, -0.72)
    # sliding door rail cover, right side, behind the door
    B.model_frame()
    z = body.zs(1.4) - 0.03
    p0, _ = body.side_point(0.92, z, 1)
    p1, _ = body.side_point(1.92, z, 1)
    B.box((p0.x - 0.004, p0.y, z - 0.009), (p0.x + 0.006, p1.y, z + 0.009), DARK, bevel=0.003, core=False)
    # swage line under the load-space panels, both sides (the right one stops at the sliding door)
    for side, s0, s1 in ((1, 0.14, 1.88), (-1, 0.14, 3.02)):
        zz = 1.20
        q0, _ = body.side_point(1.0, zz, side)
        a, b = q0.x - side * 0.004, q0.x + side * 0.005
        B.box((min(a, b), body.y(s0), zz - 0.007), (max(a, b), body.y(s1), zz + 0.007), VAN_PAINT, bevel=0.003,
              core=False)
    # cab floor, seats, dash, bulkhead, load floor
    B.box((-0.86, body.y(VAN_BULKHEAD_S + 0.03), 0.236), (0.86, body.y(4.15), 0.45), DARK, bevel=0.01)
    B.pop()
    FT.dash(B, body, 3.92, 4.22, body.zs(4.2) - 0.26, body.zs(4.2) + 0.02, 0.86, 0.45)
    FT.seat(B, 0.45, body.y(3.74), 0.45, w=0.50)
    FT.seat(B, -0.33, body.y(3.74), 0.45, w=0.80)
    ring = body.ring(VAN_BULKHEAD_S)
    zc = sum(z for x, z in ring) / len(ring)
    poly = [(x * 0.975, zc + (z - zc) * 0.975) for x, z in ring]
    B.model_frame()
    VH.prism(B, poly, body.y(VAN_BULKHEAD_S), body.y(VAN_BULKHEAD_S + 0.03), "Steel_Painted")
    B.box((-0.86, body.y(0.03), 0.36), (0.86, body.y(VAN_BULKHEAD_S), VAN_FLOOR_Z), "Boarding_Ply", bevel=0.004)
    B.pop()

    # sliding door (right side): pivot on the middle rail at the door's rear edge
    s_rear = 1.92
    pz = body.zs(s_rear) - 0.03
    pp, _ = body.side_point(s_rear, pz, 1)
    D = rig.part("Door_Slide", parent=B, loc=(pp.x, pp.y, pz),
                 note="sliding side door, pivot on its middle rail at the rear edge; opens 0.06 m out, then 1.02 m back")
    body.patch(D, "door_slide", gap=0.004, t=0.035, off=0.0)
    FT.handle(D, body, 2.88, 1.03, 1, DARK)
    D.model_frame()
    q0, _ = body.side_point(2.4, 1.20, 1)
    D.box((q0.x - 0.004, body.y(1.95), 1.193), (q0.x + 0.005, body.y(2.95), 1.207), VAN_PAINT, bevel=0.003, core=False)
    D.pop()
    rig.moving.append(dict(part=D.name, kind="slide", pivot_model=tuple(pp.to_tuple()[:2]) + (pz,),
                           open_offset_model=(0.06, -1.02, 0.0), note="out 0.06 m, then back along the rail"))

    # rear doors: the frame's inner ring split at the centre line, hinged on the outer edges
    i, outer, inner = body.cap_rings("rear")
    xs = [v.x for v in inner]
    zs = [v.z for v in inner]
    xi = max(xs)
    zlo, zhi = min(zs), max(zs)
    zc = (zlo + zhi) / 2
    kx, kz = (xi - 0.004) / xi, ((zhi - zlo) / 2 - 0.004) / ((zhi - zlo) / 2)
    half = [(max(v.x * kx, 0.003), zc + (v.z - zc) * kz) for v in inner[:VH.NROW]]
    t = 0.045
    for side, name in ((1, "Door_Rear_R"), (-1, "Door_Rear_L")):
        poly = [(side * x, z) for x, z in half]
        xh = side * (max(x for x, z in half) - 0.015)
        Dp = rig.part(name, parent=B, loc=(xh, yr + 0.02, zlo),
                      note="rear door leaf, pivot on its hinge line (outer edge); swings outward up to 180 degrees")
        Dp.model_frame()
        VH.prism(Dp, poly, yr, yr + t, VAN_PAINT, slots={"a1": "Steel_Painted"})
        Dp.pop()
        rig.moving.append(dict(part=Dp.name, kind="hinge", pivot_model=(xh, yr + 0.02, zlo), axis_model=(0, 0, 1),
                               open_deg=side * 180.0, note="positive about the model up axis opens the right leaf"))
        Dp.model_frame()
        xa, xb = side * 0.05, side * (max(x for x, z in half) - 0.07)
        Dp.box((min(xa, xb), yr - 0.004, 0.80), (max(xa, xb), yr + 0.002, 1.70), VAN_PAINT, bevel=0.005)
        Dp.pop()
        if side < 0:
            FT.plate(Dp, -0.36, 0.67, yr, -1, "Plate_Yellow")
        else:
            Dp.model_frame()
            Dp.box((0.05, yr - 0.024, 1.04), (0.19, yr + 0.004, 1.075), DARK, bevel=0.007, seg=2, core=False)
            Dp.pop()


def _van_frame(z):
    return DARK if z < VAN_FLOOR_Z else VAN_PAINT


def _front_frame(z):
    return DARK if z < 0.58 else VAN_PAINT


VAN = dict(
    id="V01", model="SM_L1_Vehicles_PanelVan", role="parked panel van, silver-grey: the crew's van and the getaway "
    "vehicle (loading bay, north kerb)",
    W=1.97, L=5.0, H=1.97, plate_t=0.012, paint=VAN_PAINT, under_slot=DARK, shut_slot=DARK,
    axles=(1.03, 4.03), wheel=dict(R=0.343, tw=0.215, rim_r=0.203), Rp_rear=0.08, Rp_front=0.34,
    zt=[(0, 1.92), (0.03, 1.955), (0.10, 1.97), (3.40, 1.97), (3.56, 1.94), (3.9, 1.55), (4.26, 1.12), (4.55, 1.04),
        (4.80, 0.95), (4.976, 0.82)],
    zs=[(0, 1.16), (3.0, 1.15), (3.8, 1.13), (4.26, 1.08), (4.55, 1.01), (4.80, 0.92), (4.976, 0.80)],
    ze_off=[(0, 0.06), (3.40, 0.06), (3.56, 0.04), (4.26, 0.02), (4.976, 0.012)],
    we=[(0, 0.88), (3.40, 0.88), (3.56, 0.86), (4.26, 0.88), (4.976, 0.88)],
    zf=[(0, 0.33), (0.25, 0.24), (0.5, 0.22), (4.55, 0.22), (4.80, 0.28), (4.976, 0.34)],
    zm=0.80, lamp_h=0.12, rb=0.07, tumble=0.03, pillar_w=0.08, bow_front=0.07,
    rules=[("glass", 3.58, 4.24, 18, 24, "B"), ("glass", 3.14, 4.10, 12, 16, "B"),
           ("body", 3.12, 4.12, 11, 12, "B", DARK), ("body", 3.12, 4.12, 16, 17, "B", DARK),
           ("door_slide", 1.92, 2.98, 4, 17, "R"),
           ("lamp_head", 4.70, 5.1, 8, 11, "B"), ("lamp_ind", 4.74, 5.1, 7, 8, "B"), ("lamp_tail", 0.0, 0.08, 4, 11, "B")],
    bands=[(0.0, 0.30, 2, 8, "B", DARK), (4.62, 5.1, 2, 7, "B", DARK), (0.0, 5.1, 4, 5, "B", DARK)],
    breaks=[0.08, 0.30, 0.92, 1.92, 2.98, 3.12, 3.14, 3.58, 4.10, 4.12, 4.24, 4.62, 4.70, 4.74],
    seams=[(3.06, 4, 17, "B"), (4.15, 4, 11, "B"), (4.88, 10, 24, "B")],
    caps=dict(rear=dict(mx=0.045, zlo=VAN_FLOOR_Z, mt=0.06, frame=_van_frame, fill=None),
              front=dict(mx=0.06, mb=0.04, mt=0.03, frame=_front_frame, fill=DARK)),
    interior=lambda body: (lambda c: "Boarding_Ply" if c.y < body.y(VAN_BULKHEAD_S) else DARK),
    details=van_details, step=0.1,
)

ALL = (VAN, ESTATE, HATCH, SALOON)