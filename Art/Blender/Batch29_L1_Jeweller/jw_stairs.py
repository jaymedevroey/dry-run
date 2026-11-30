"""The jeweller's two dog-leg stairs (Int_Stairs), on the JSON's flights and half landings (jeweller.floors[].stairs):
the main stair from the ground floor to the first (painted timber: closed strings, vinyl treads with metal nosings,
risers, soffits, wall handrails on brackets both sides, a balustrade where the first floor meets the void), the
basement stair (concrete, steel nosings, galvanised tube rails), the spine walls between the flights. Steps as the
grey-box draws them (LEVEL_L1 20.1): round(rise / 0.18) steps, step k's top at k x rise over the k-th run of the
plan; the collider is the grey-box's smooth ramp. Level plan coordinates, pivot on the level origin."""

import math

from mathutils import Matrix, Vector

from drylib import kit_l1 as K
import jwlib as J

STEP_RISE = 0.18
MAIN = dict(tread="Floor_Vinyl", nose="Galvanised", riser="Timber_Painted_Light", string="Timber_Painted_Light",
            soffit="Plaster_Int_Staff", rail="Wood_Veneer", bracket="Brass_Aged", landing="Floor_Vinyl")
BASE = dict(tread="Concrete_Slab", nose="Galvanised", riser="Concrete_Slab", string="Concrete_Slab",
            soffit="Concrete_Slab", rail="Galvanised", bracket="Galvanised", landing="Concrete_Slab")
SPINES = [((9.5, 7.3, 9.7, 9.2), 0.0, 6.2, "Plaster_Int_Staff"), ((9.5, 7.3, 9.7, 8.85), -2.6, 0.0, "Brick_RedBrown")]


def frame(low, high):
    """Flight frame: origin on the low end's centre at its floor, X up the flight (plan), Y to its left, Z up."""
    d = Vector((high[0] - low[0], high[2] - low[2])).normalized()
    return Matrix(((d.x, -d.y, 0.0, low[0]), (d.y, d.x, 0.0, low[2]), (0.0, 0.0, 1.0, low[1]), (0, 0, 0, 1)))


def flight(m, f, S, info):
    a, b = f["from"], f["to"]
    low, high = (a, b) if a[1] < b[1] else (b, a)
    rise = high[1] - low[1]
    run = math.hypot(high[0] - low[0], high[2] - low[2])
    n = max(2, round(rise / STEP_RISE))
    r, g = rise / n, run / n
    w = f["width"] / 2
    st = 0.035
    wi = w - st
    with K.at(m, frame(low, high)):
        for k in range(1, n + 1):
            x0, x1 = (k - 1) * g, k * g
            m.box((x0 - 0.03, -wi, k * r - 0.035), (x1, wi, k * r), S["tread"])
            m.box((x0 - 0.03, -wi, k * r - 0.04), (x0 + 0.02, wi, k * r + 0.002), S["nose"])
            m.box((x0, -wi, (k - 1) * r), (x0 + 0.02, wi, k * r - 0.04), S["riser"])
        zn = lambda x: r + x * r / g                    # the nosing line
        top = rise + 0.06
        xb0 = (0.30 - r - 0.06) * g / r                 # where the string's underside meets the floor
        for y0, y1 in ((-w, -wi), (wi, w)):
            pts = [(0.0, 0.0), (xb0, 0.0), (run, rise - 0.24), (run, top), (run - g, top), (0.0, r + 0.06)]
            with K.at(m, J.XZ_FRAME @ Matrix.Translation((0.0, 0.0, -y1))):
                J.prism(m, pts, 0.0, y1 - y0, S["string"])
        zb = lambda x: zn(x) + 0.06 - 0.30
        J.slab(m, [(xb0, -wi, zb(xb0)), (run, -wi, zb(run)), (run, wi, zb(run)), (xb0, wi, zb(xb0))], 0.02,
               S["soffit"])
        for side in (-1, 1):                            # wall handrails both sides, on brackets
            y = side * (w - 0.065)
            xa, xe = 0.12, run - 0.12
            m.cyl((xa, y, zn(xa) + 0.9), (xe, y, zn(xe) + 0.9), 0.022, S["rail"], segs=10)
            nb = max(2, int((xe - xa) / 0.85) + 1)
            for i in range(nb):
                x = xa + 0.1 + (xe - xa - 0.2) * i / (nb - 1)
                zr = zn(x) + 0.9
                m.cyl((x, side * w, zr - 0.06), (x, side * (w - 0.012), zr - 0.06), 0.032, S["bracket"], segs=10)
                m.cyl((x, side * (w - 0.012), zr - 0.06), (x, y, zr - 0.06), 0.008, S["bracket"], segs=8)
                m.cyl((x, y, zr - 0.06), (x, y, zr - 0.02), 0.008, S["bracket"], segs=8)
    info.append({"flight": f["name"], "risers": n, "rise": round(r, 4), "going": round(g, 4),
                 "low": [round(v, 3) for v in low], "high": [round(v, 3) for v in high]})


def landing(m, st, S, info):
    x0, z0, x1, z1 = st["rect"]
    y = st["y"]
    m.box((x0, z0, y - 0.2), (x1, z1, y), S["landing"], faces={"-z": S["soffit"], "-y": S["nose"]})
    m.box((x0, z0 - 0.002, y - 0.04), (x1, z0 + 0.03, y + 0.002), S["nose"])
    info.append({"landing": st["name"], "y": y, "rect": st["rect"]})


def balustrade(m, x0, x1, z, y, rail="Wood_Veneer", post="Timber_Painted_Light"):
    """Guarding on the first floor's edge over the void (grey-box rail: 1.1 m, centred on the slab edge)."""
    zc = z - 0.025
    for xa in (x0, x1 - 0.09):
        m.box((xa, zc - 0.045, y), (xa + 0.09, zc + 0.045, y + 1.15), post, bevel=0.004)
        m.box((xa + 0.015, zc - 0.03, y + 1.15), (xa + 0.075, zc + 0.03, y + 1.19), post, bevel=0.006)
    m.box((x0 + 0.09, zc - 0.035, y + 1.04), (x1 - 0.09, zc + 0.035, y + 1.10), rail, bevel=0.008)
    m.box((x0 + 0.09, zc - 0.03, y), (x1 - 0.09, zc + 0.03, y + 0.06), post)
    nb = int((x1 - x0 - 0.18) / 0.11)
    for i in range(nb):
        x = x0 + 0.09 + (x1 - x0 - 0.18) * (i + 0.5) / nb
        m.box((x - 0.0175, zc - 0.0175, y + 0.06), (x + 0.0175, zc + 0.0175, y + 1.04), post)
    return {"x": [x0, x1], "z": z, "y": y, "height": 1.1, "balusters": nb}


def build(m, data):
    info = {"flights": [], "landings": [], "spines": [], "balustrade": None}
    for f in data["jeweller"]["floors"]:
        S = BASE if f["id"] == "basement" else MAIN
        for st in f["stairs"]:
            if "from" in st:
                flight(m, st, S, info["flights"])
            else:
                landing(m, st, S, info["landings"])
    for (x0, z0, x1, z1), y0, y1, slot in SPINES:
        m.box((x0, z0, y0), (x1, z1, y1), slot)
        info["spines"].append({"rect": [x0, z0, x1, z1], "y": [y0, y1]})
    info["balustrade"] = balustrade(m, 9.7, 10.7, 7.3, 3.2)
    return info
