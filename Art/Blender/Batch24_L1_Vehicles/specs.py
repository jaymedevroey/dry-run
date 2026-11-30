"""Batch 24 vehicle specs (docs/level/L1_block.json `vehicles`): V01 panel van, V02 estate, V03 hatchback, V04 small
saloon. Generic present-day European vehicles of this batch's own design: no maker's grille, light signature, badge or
name; plates carry no registration (blank). Sizes are the JSON boxes (width x, height y, length z, Unity), except the
van's height: the image shows a high-roof van, the JSON's 1.97 m was a grey-box placeholder (2.5 m, integrator ruling)."""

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
        P = rig.part(name, parent=B, note=f"lamp lenses set into the body, emitter {slot}, off by default",
                     emitter=dict(slot=slot, state="off by default"))
        body.patch(P, op, gap=0.004, t=0.03, off=-0.007, slot=slot)
    w = sp["wheel"]
    for sa, tag in ((sp["axles"][1], "F"), (sp["axles"][0], "R")):
        for side in (1, -1):
            c = (side * (sp["W"] / 2 - 0.026 - w["tw"] / 2), body.y(sa), w["R"])
            P = rig.part(f"Wheel_{tag}{'R' if side > 0 else 'L'}", parent=B, loc=c,
                         note="tyre and rim, pivot on the axle, turns about local x")
            FT.wheel(P, c, side, w)
            rig.moving.append(dict(part=P.name, kind="spin", axis_model=(1, 0, 0), pivot_model=c))
    sp["details"](rig, body, B)
    rig.footprint = ((-sp["W"] / 2, -sp["L"] / 2, 0.0), (sp["W"] / 2, sp["L"] / 2, sp["H"]))
    rig.builder = f"docs/level/L1_block.json vehicles {sp['id']} size" + (" (height from the image)" if sp.get("H_note") else "")
    return rig


def car_common(rig, body, B, sp, d):
    """Plates, grille, bumper lines, arch lips, sills, mirrors, handles, wipers and the cabin of a car."""
    Lb = body.Lb
    yf, yr = body.y(Lb), body.y(0.0)
    FT.plate(B, 0.0, 0.40, yf, 1, "Plastic_White")
    FT.plate(B, 0.0, d["plate_rear_z"], yr, -1, "Plate_Yellow")
    gx = d["grille"]
    FT.panel(B, -gx, gx, 0.50, 0.59, yf - 0.03, 1, 0.035, DARK, bevel=0.015)
    FT.panel(B, -0.50, 0.50, 0.30, 0.34, yf - 0.03, 1, 0.035, DARK, bevel=0.012)
    FT.panel(B, -d["diffuser"], d["diffuser"], 0.30, 0.355, yr + 0.03, -1, 0.036, DARK, bevel=0.01)
    ra, fa = body.axles[0], body.axles[1]
    FT.bumper_line(B, body, 0.47, fa["s"] + fa["R"] + 0.01, "front")
    FT.bumper_line(B, body, d["rear_line"], ra["s"] - ra["R"] - 0.01, "rear")
    for side in (1, -1):
        for a in body.axles:
            FT.arch_lip(B, body, a["s"], side, sp["paint"], width=0.035, thick=0.012)
        FT.sill(B, body, ra["s"] + ra["R"] + 0.01, fa["s"] - fa["R"] - 0.01, side, DARK, body.zf(2.0) - 0.005,
                body.zf(2.0) + 0.075, depth=0.04, out=0.022)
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
    FT.dash(B, body, s0, s1, zs - 0.24, zs + 0.03, sp["W"] / 2 - 0.15, 0.37)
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
    z1 = max(body.top_z(s, half) for s in (s0, s1)) + 0.03
    B.box((-half, body.y(s0), z0), (half, body.y(s1), min(z1, body.sp["H"] - 0.003)), DARK, bevel=0.012, seg=2)
    B.pop()


def car_caps(paint):
    return dict(rear=dict(mx=0.06, mb=0.05, mt=0.03, frame=lambda z: DARK if z < 0.40 else paint, fill=paint),
                front=dict(mx=0.06, mb=0.04, mt=0.03, frame=paint, fill=paint))

# ---------------------------------------------------------------- V03 hatchback: the sloping tailgate

def hatch_details(rig, body, B):
    sp = rig.spec
    car_common(rig, body, B, sp, dict(plate_rear_z=0.50, rear_line=0.62, grille=0.36, diffuser=0.55, mirror_s=3.02,
                                      handles=(2.30, 1.18), wiper_s=3.25, rear_wiper_s=0.16, dash=(2.86, 3.22),
                                      front_seat=2.62, rear_seat=1.62))
    B.model_frame()
    s = 1.05
    y = body.y(s)
    z0 = body.top_z(s, 0.0) - 0.01
    B.box((-0.024, y - 0.08, z0), (0.024, y + 0.08, min(z0 + 0.06, sp["H"] - 0.004)), DARK, bevel=0.012, seg=2)
    B.pop()


HATCH = dict(
    id="V03", model="SM_L1_Vehicles_Hatchback", role="parked five-door hatchback, silver (quay bay east)",
    W=1.80, L=4.35, H=1.50, plate_t=0.012, paint="Paint_Car_Silver", under_slot=DARK, shut_slot=DARK,
    axles=(0.83, 3.50), wheel=dict(R=0.33, tw=0.215, rim_r=0.229), Rp_rear=0.14, Rp_front=0.32, arch_gap=0.03,
    zt=[(0, 0.96), (0.05, 1.02), (0.12, 1.08), (0.40, 1.30), (0.75, 1.46), (1.0, 1.495), (1.6, 1.50), (2.2, 1.49),
        (2.45, 1.45), (2.9, 1.24), (3.35, 1.00), (3.7, 0.93), (4.0, 0.86), (4.2, 0.78), (4.326, 0.64)],
    zs=[(0, 0.89), (0.2, 1.02), (0.5, 1.07), (1.2, 1.055), (3.3, 0.975), (3.7, 0.92), (4.0, 0.84), (4.2, 0.76),
        (4.326, 0.62)],
    ze_off=[(0, 0.03), (0.08, 0.04), (0.40, 0.10), (0.8, 0.12), (2.45, 0.12), (3.35, 0.05), (4.326, 0.03)],
    we=[(0, 0.56), (0.4, 0.58), (2.45, 0.58), (3.35, 0.74), (4.326, 0.74)],
    zf=[(0, 0.30), (0.18, 0.21), (0.45, 0.17), (3.95, 0.17), (4.2, 0.24), (4.326, 0.30)],
    zm=0.72, lamp_h=0.12, rb=0.06, tumble=0.06, pillar_w=0.07, bow_front=0.10, bow_rear=0.05, tuck=0.04,
    shoulder=3.0,
    rules=[("glass", 2.47, 3.33, 18, 24, "B"), ("glass", 0.12, 0.72, 18, 24, "B"),
           ("glass", 2.14, 3.08, 12, 16, "B"), ("glass", 1.05, 2.04, 12, 16, "B"), ("glass", 0.76, 0.97, 12, 16, "B"),
           ("body", 2.04, 2.14, 11, 17, "B", DARK), ("body", 0.97, 1.05, 11, 17, "B", DARK),
           ("body", 0.76, 3.10, 11, 12, "B", DARK), ("body", 0.76, 3.10, 16, 17, "B", DARK),
           ("lamp_head", 3.98, 4.4, 7, 11, "B"), ("lamp_ind", 4.10, 4.4, 6, 7, "B"), ("lamp_tail", 0.0, 0.24, 7, 11, "B")],
    breaks=[0.12, 0.24, 0.72, 0.76, 0.97, 1.05, 2.04, 2.14, 2.47, 3.08, 3.10, 3.33, 3.98, 4.10],
    seams=[(3.12, 4, 11, "B"), (2.09, 4, 11, "B"), (1.01, 4, 11, "B"), (4.24, 10, 24, "B")],
    bands=[(0.0, 0.16, 2, 5, "B", DARK)], caps=car_caps("Paint_Car_Silver"),
    interior=lambda body: (lambda c: DARK), details=hatch_details,
)


# ---------------------------------------------------------------- V02 estate: long roof, rails, spoiler

def estate_details(rig, body, B):
    sp = rig.spec
    car_common(rig, body, B, sp, dict(plate_rear_z=0.50, rear_line=0.62, grille=0.38, diffuser=0.58, mirror_s=3.32,
                                      handles=(2.55, 1.48), wiper_s=3.55, rear_wiper_s=0.10, dash=(3.15, 3.52),
                                      front_seat=2.92, rear_seat=1.95))
    B.model_frame()
    H = sp["H"]
    for sx in (1, -1):
        x = sx * 0.55
        a, b = body.y(0.42), body.y(2.55)
        B.bar((x, a, H - 0.016), (x, b, H - 0.016), 0.03, 0.032, "Aluminium_Cast", bevel=0.006)
        for s in (0.42, 1.48, 2.55):
            y = body.y(s)
            z0 = body.top_z(s, 0.55) - 0.01
            B.box((x - 0.018, y - 0.06, z0), (x + 0.018, y + 0.06, H - 0.02), DARK, bevel=0.008, seg=2)
    B.box((-0.76, body.y(0.25), 0.97), (0.76, body.y(1.40), 0.99), DARK, bevel=0.004)
    B.pop()
    spoiler(B, body, 0.16, 0.30, 0.56)


ESTATE = dict(
    id="V02", model="SM_L1_Vehicles_Estate", role="parked estate with roof rails, dark grey (quay bay west; the "
    "tutorial speaker's car, a scouting stand inside it)",
    W=1.85, L=4.80, H=1.48, plate_t=0.012, paint="Paint_Car_DarkGrey", under_slot=DARK, shut_slot=DARK,
    axles=(1.07, 3.83), wheel=dict(R=0.33, tw=0.215, rim_r=0.229), Rp_rear=0.10, Rp_front=0.33, arch_gap=0.03,
    zt=[(0, 0.98), (0.04, 1.10), (0.10, 1.28), (0.18, 1.38), (0.35, 1.43), (2.4, 1.43), (2.72, 1.38), (3.2, 1.17),
        (3.66, 0.98), (4.0, 0.91), (4.4, 0.83), (4.65, 0.74), (4.776, 0.64)],
    zs=[(0, 0.90), (0.25, 1.02), (1.2, 1.02), (3.6, 0.965), (4.0, 0.90), (4.4, 0.82), (4.65, 0.72), (4.776, 0.62)],
    ze_off=[(0, 0.03), (0.08, 0.05), (0.25, 0.11), (2.72, 0.11), (3.66, 0.05), (4.776, 0.03)],
    we=[(0, 0.62), (0.3, 0.62), (2.72, 0.62), (3.66, 0.76), (4.776, 0.76)],
    zf=[(0, 0.30), (0.2, 0.21), (0.5, 0.17), (4.35, 0.17), (4.62, 0.24), (4.776, 0.30)],
    zm=0.72, lamp_h=0.12, rb=0.06, tumble=0.06, pillar_w=0.07, bow_front=0.10, bow_rear=0.04, tuck=0.04,
    shoulder=3.0,
    rules=[("glass", 2.74, 3.64, 18, 24, "B"), ("glass", 0.06, 0.22, 18, 24, "B"),
           ("glass", 2.36, 3.36, 12, 16, "B"), ("glass", 1.30, 2.26, 12, 16, "B"), ("glass", 0.30, 1.22, 12, 16, "B"),
           ("body", 2.26, 2.36, 11, 17, "B", DARK), ("body", 1.22, 1.30, 11, 17, "B", DARK),
           ("body", 0.30, 3.38, 11, 12, "B", DARK), ("body", 0.30, 3.38, 16, 17, "B", DARK),
           ("lamp_head", 4.43, 4.9, 7, 11, "B"), ("lamp_ind", 4.55, 4.9, 6, 7, "B"), ("lamp_tail", 0.0, 0.22, 7, 11, "B")],
    breaks=[0.06, 0.22, 0.30, 1.22, 1.30, 2.26, 2.36, 2.74, 3.36, 3.38, 3.64, 4.43, 4.55],
    seams=[(3.40, 4, 11, "B"), (2.31, 4, 11, "B"), (1.26, 4, 11, "B"), (4.69, 10, 24, "B")],
    bands=[(0.0, 0.16, 2, 5, "B", DARK)], caps=car_caps("Paint_Car_DarkGrey"),
    interior=lambda body: (lambda c: DARK), details=estate_details,
)


# ---------------------------------------------------------------- V04 small saloon: three boxes, boot deck

def saloon_details(rig, body, B):
    sp = rig.spec
    car_common(rig, body, B, sp, dict(plate_rear_z=0.48, rear_line=0.60, grille=0.34, diffuser=0.52, mirror_s=3.10,
                                      handles=(2.32, 1.30), wiper_s=3.28, dash=(2.94, 3.30),
                                      front_seat=2.66, rear_seat=1.66))
    B.model_frame()
    B.box((-0.72, body.y(0.72), 0.99), (0.72, body.y(1.12), 1.01), DARK, bevel=0.004)
    B.pop()


SALOON = dict(
    id="V04", model="SM_L1_Vehicles_Saloon", role="parked small saloon, dark (Canal Side bay north)",
    W=1.75, L=4.45, H=1.45, plate_t=0.012, paint="Paint_Car_Dark", under_slot=DARK, shut_slot=DARK,
    axles=(0.92, 3.56), wheel=dict(R=0.32, tw=0.205, rim_r=0.216), Rp_rear=0.14, Rp_front=0.32, arch_gap=0.03,
    zt=[(0, 0.92), (0.05, 0.98), (0.15, 1.01), (0.55, 1.03), (0.64, 1.05), (0.95, 1.24), (1.30, 1.40), (1.6, 1.45),
        (2.25, 1.45), (2.52, 1.41), (2.95, 1.20), (3.38, 0.99), (3.75, 0.92), (4.05, 0.85), (4.30, 0.76),
        (4.426, 0.64)],
    zs=[(0, 0.88), (0.2, 0.98), (0.62, 1.0), (1.3, 0.985), (3.35, 0.935), (3.75, 0.89), (4.05, 0.82), (4.30, 0.74),
        (4.426, 0.62)],
    ze_off=[(0, 0.02), (0.62, 0.025), (0.72, 0.04), (1.1, 0.11), (2.52, 0.11), (3.38, 0.05), (4.426, 0.03)],
    we=[(0, 0.60), (0.55, 0.66), (0.66, 0.64), (1.15, 0.57), (2.52, 0.57), (3.38, 0.72), (4.426, 0.72)],
    zf=[(0, 0.30), (0.18, 0.21), (0.45, 0.17), (3.95, 0.17), (4.2, 0.24), (4.426, 0.30)],
    zm=0.70, lamp_h=0.12, rb=0.055, tumble=0.06, pillar_w=0.065, bow_front=0.10, bow_rear=0.06, tuck=0.04,
    shoulder=3.0,
    rules=[("glass", 2.54, 3.36, 18, 24, "B"), ("glass", 0.68, 1.28, 18, 24, "B"),
           ("glass", 2.15, 3.14, 12, 16, "B"), ("glass", 1.14, 2.07, 12, 16, "B"),
           ("body", 2.07, 2.15, 11, 17, "B", DARK),
           ("body", 1.14, 3.16, 11, 12, "B", DARK), ("body", 1.14, 3.16, 16, 17, "B", DARK),
           ("lamp_head", 4.07, 4.5, 7, 11, "B"), ("lamp_ind", 4.20, 4.5, 6, 7, "B"), ("lamp_tail", 0.0, 0.30, 7, 11, "B")],
    breaks=[0.30, 0.66, 0.68, 1.14, 1.28, 2.07, 2.15, 2.54, 3.14, 3.16, 3.36, 4.07, 4.20],
    seams=[(3.18, 4, 11, "B"), (2.11, 4, 11, "B"), (1.10, 4, 11, "B"), (4.34, 10, 24, "B"), (0.66, 13, 24, "B")],
    bands=[(0.0, 0.16, 2, 4, "B", DARK)], caps=car_caps("Paint_Car_Dark"),
    interior=lambda body: (lambda c: DARK), details=saloon_details,
)

# ---------------------------------------------------------------- V01 panel van (high roof)

VAN_PAINT = "Paint_Car_SilverGrey"
VAN_BULKHEAD_S = 3.0
VAN_FLOOR_Z = 0.56


def van_front_bumper(B, body):
    Lb = body.Lb
    yf = body.y(Lb)
    right = []
    for s in [st for st in body.S if st >= Lb - 0.40]:
        p, n = body.side_point(s, 0.45, 1)
        right.append(Vector((p.x + 0.012, body.y(s) if s < Lb - 1e-6 else yf + 0.004, 0)))
    outer = right + [Vector((-v.x, v.y, 0)) for v in reversed(right)]
    C = Vector((0, yf - 0.8, 0))
    inner = [v + (C - v).normalized() * 0.07 for v in outer]
    poly = [(v.x, v.y) for v in outer + list(reversed(inner))]
    B.model_frame()
    VH.prism(B, poly, 0.30, 0.58, DARK)
    B.pop()


def van_details(rig, body, B):
    sp = rig.spec
    Lb = body.Lb
    yf, yr = body.y(Lb), body.y(0.0)
    van_front_bumper(B, body)
    FT.plate(B, 0.0, 0.45, yf + 0.004, 1, "Plastic_White", t=0.007)
    FT.panel(B, -0.48, 0.48, 0.62, 0.77, yf - 0.03, 1, 0.035, DARK, bevel=0.015)
    B.model_frame()
    B.box((-0.955, yr - 0.011, 0.28), (0.955, yr + 0.15, 0.55), DARK, bevel=0.02, seg=2)
    B.pop()
    ra, fa = body.axles
    for side in (1, -1):
        for a in body.axles:
            FT.arch_lip(B, body, a["s"], side, DARK, width=0.07, thick=0.026, segs=16, extra=6)
        FT.sill(B, body, 0.30, ra["s"] - ra["R"] - 0.012, side, DARK, 0.25, 0.52, depth=0.04)
        FT.sill(B, body, fa["s"] + fa["R"] + 0.012, Lb - 0.40, side, DARK, 0.30, 0.52, depth=0.04)
        mid = ((ra["s"] + ra["R"] + 0.012, fa["s"] - fa["R"] - 0.012),) if side < 0 else \
            ((ra["s"] + ra["R"] + 0.012, 1.915), (2.985, fa["s"] - fa["R"] - 0.012))
        for s0, s1 in mid:
            FT.sill(B, body, s0, s1, side, DARK, 0.25, 0.52, depth=0.04)
        FT.mirror(B, body, 4.10, 1.22, side, DARK, big=True)
        FT.handle(B, body, 3.32, 1.03, side, DARK, length=0.20)
    FT.wiper(B, body, 4.22, 0.62, -0.10)
    FT.wiper(B, body, 4.22, -0.05, -0.72)
    # load-space pressings: raised frames leave the panels reading as recessed
    FT.side_frame(B, body, 0.18, 1.86, 1.32, 2.22, 1, VAN_PAINT)
    FT.side_frame(B, body, 0.18, 1.55, 1.32, 2.22, -1, VAN_PAINT)
    FT.side_frame(B, body, 1.62, 2.96, 1.32, 2.22, -1, VAN_PAINT)
    FT.side_frame(B, body, 1.48, 2.96, 0.62, 1.08, -1, VAN_PAINT)
    B.model_frame()
    for side, s0, s1 in ((1, 0.14, 1.88), (-1, 0.14, 3.02)):
        zz = 1.22
        q0, _ = body.side_point(1.0, zz, side)
        a, b = q0.x - side * 0.004, q0.x + side * 0.006
        B.box((min(a, b), body.y(s0), zz - 0.008), (max(a, b), body.y(s1), zz + 0.008), VAN_PAINT, bevel=0.003,
              core=False)
    # sliding door rail cover, right side, behind the door
    z = body.zs(1.4) - 0.04
    p0, _ = body.side_point(0.92, z, 1)
    B.box((p0.x - 0.004, body.y(0.92), z - 0.014), (p0.x + 0.012, body.y(1.92), z + 0.014), DARK, bevel=0.005,
          core=False)
    # cab floor
    B.box((-0.86, body.y(VAN_BULKHEAD_S + 0.03), 0.246), (0.86, body.y(4.15), 0.45), DARK, bevel=0.01)
    B.pop()
    FT.dash(B, body, 3.95, 4.24, body.zs(4.2) - 0.26, body.zs(4.2) + 0.02, 0.86, 0.45)
    FT.seat(B, 0.45, body.y(3.74), 0.45, w=0.50)
    FT.seat(B, -0.33, body.y(3.74), 0.45, w=0.80)
    ring = body.ring(VAN_BULKHEAD_S)
    zc = sum(z for x, z in ring) / len(ring)
    poly = [(x * 0.975, zc + (z - zc) * 0.98) for x, z in ring]
    B.model_frame()
    VH.prism(B, poly, body.y(VAN_BULKHEAD_S), body.y(VAN_BULKHEAD_S + 0.03), "Steel_Painted")
    B.box((-0.86, body.y(0.03), 0.37), (0.86, body.y(VAN_BULKHEAD_S), VAN_FLOOR_Z), "Boarding_Ply", bevel=0.004)
    B.pop()

    # sliding door (right side): pivot on the middle rail at the door's rear edge
    s_rear = 1.92
    pz = body.zs(s_rear) - 0.04
    pp, _ = body.side_point(s_rear, pz, 1)
    D = rig.part("Door_Slide", parent=B, loc=(pp.x, pp.y, pz),
                 note="sliding side door, pivot on its middle rail at the rear edge; opens 0.06 m out, then 1.02 m back")
    body.patch(D, "door_slide", gap=0.004, t=0.035, off=0.0)
    FT.handle(D, body, 2.86, 1.05, 1, DARK, length=0.22)
    FT.sill(D, body, 1.935, 2.965, 1, DARK, 0.25, 0.52, depth=0.04)
    FT.side_frame(D, body, 2.02, 2.88, 1.32, 2.22, 1, VAN_PAINT)
    FT.side_frame(D, body, 2.02, 2.88, 0.62, 1.08, 1, VAN_PAINT)
    D.model_frame()
    q0, _ = body.side_point(2.4, 1.22, 1)
    D.box((q0.x - 0.004, body.y(1.95), 1.212), (q0.x + 0.006, body.y(2.95), 1.228), VAN_PAINT, bevel=0.003, core=False)
    D.pop()
    rig.moving.append(dict(part=D.name, kind="slide", pivot_model=(pp.x, pp.y, pz),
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
        xm = max(x for x, z in half)
        xh = side * (xm - 0.015)
        Dp = rig.part(name, parent=B, loc=(xh, yr + 0.02, zlo),
                      note="rear door leaf, pivot on its hinge line (outer edge); swings outward up to 180 degrees")
        Dp.model_frame()
        VH.prism(Dp, poly, yr, yr + t, VAN_PAINT, slots={"a1": "Steel_Painted"})
        for z0, z1 in ((0.66, 1.30), (1.40, 2.22)):
            xa, xb = side * 0.06, side * (xm - 0.08)
            Dp.box((min(xa, xb), yr - 0.005, z0), (max(xa, xb), yr + 0.002, z1), VAN_PAINT, bevel=0.006)
        Dp.pop()
        rig.moving.append(dict(part=Dp.name, kind="hinge", pivot_model=(xh, yr + 0.02, zlo), axis_model=(0, 0, 1),
                               open_deg=side * 180.0, note="positive about the model up axis opens the right leaf"))
        if side < 0:
            FT.plate(Dp, -0.36, 0.62, yr - 0.005, -1, "Plate_Yellow", t=0.006)
        else:
            Dp.model_frame()
            Dp.box((0.05, yr - 0.026, 1.30), (0.21, yr + 0.004, 1.34), DARK, bevel=0.008, seg=2, core=False)
            Dp.pop()


def _van_frame(z):
    return DARK if z < VAN_FLOOR_Z else VAN_PAINT


def _front_frame(z):
    return DARK if z < 0.58 else VAN_PAINT


VAN = dict(
    id="V01", model="SM_L1_Vehicles_PanelVan", role="parked high-roof panel van, silver-grey: the crew's van and the "
    "getaway vehicle (loading bay, north kerb)",
    W=1.97, L=5.0, H=2.50, H_note="JSON 1.97 m was a grey-box placeholder; 2.5 m high roof as the concept image shows",
    plate_t=0.012, paint=VAN_PAINT, under_slot=DARK, shut_slot=DARK,
    axles=(1.03, 4.03), wheel=dict(R=0.343, tw=0.215, rim_r=0.216), Rp_rear=0.08, Rp_front=0.34, arch_gap=0.04,
    zt=[(0, 2.42), (0.03, 2.47), (0.10, 2.50), (3.50, 2.50), (3.60, 2.46), (3.68, 2.22), (3.74, 2.02), (4.30, 1.16),
        (4.55, 1.06), (4.85, 0.94), (4.976, 0.84)],
    zs=[(0, 1.16), (3.0, 1.15), (3.8, 1.13), (4.30, 1.08), (4.55, 1.01), (4.80, 0.92), (4.976, 0.80)],
    ze_off=[(0, 0.06), (3.55, 0.06), (3.70, 0.05), (3.76, 0.04), (4.30, 0.03), (4.976, 0.02)],
    we=[(0, 0.94), (3.55, 0.94), (3.74, 0.88), (4.976, 0.88)],
    zf=[(0, 0.33), (0.25, 0.25), (0.5, 0.23), (4.55, 0.23), (4.80, 0.29), (4.976, 0.34)],
    zm=0.84, lamp_h=0.12, rb=0.07, tumble=0.02, pillar_w=0.10, tuck=0.02,
    rules=[("glass", 3.78, 4.28, 18, 24, "B"), ("glass", 3.14, 4.12, 12, 14, "B"),
           ("body", 3.12, 4.14, 11, 12, "B", DARK),
           ("door_slide", 1.92, 2.98, 4, 17, "R"),
           ("lamp_head", 4.70, 5.1, 8, 11, "B"), ("lamp_ind", 4.74, 5.1, 7, 8, "B"), ("lamp_tail", 0.0, 0.08, 4, 13, "B")],
    bands=[(0.0, 0.30, 2, 8, "B", DARK), (4.62, 5.1, 2, 7, "B", DARK)],
    breaks=[0.08, 0.30, 0.92, 1.92, 2.98, 3.12, 3.14, 3.16, 3.62, 3.70, 3.78, 4.12, 4.14, 4.28, 4.62, 4.70, 4.74],
    seams=[(3.06, 4, 15, "B"), (4.16, 4, 11, "B"), (4.88, 10, 24, "B")],
    caps=dict(rear=dict(mx=0.045, zlo=VAN_FLOOR_Z, mt=0.07, frame=_van_frame, fill=None),
              front=dict(mx=0.06, mb=0.04, mt=0.03, frame=_front_frame, fill=DARK)),
    interior=lambda body: (lambda c: "Boarding_Ply" if c.y < body.y(VAN_BULKHEAD_S) else DARK),
    details=van_details, step=0.1,
)

ALL = (VAN, ESTATE, HATCH, SALOON)