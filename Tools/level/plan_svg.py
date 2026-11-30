"""Scale drawings of the tutorial level, generated from docs/level/L1_block.json (never drawn by hand).

  docs/level/L1_site.svg             the block inside the playable boundary
  docs/level/L1_jeweller_floors.svg  basement, ground floor, first floor
  docs/level/L1_security.svg         cameras, guard route, alarm, entrances, scouting stands and their sightlines

Every drawing is also written as a JPG preview of the same pixel size to Builds/map-scratch/preview (not committed).
North is up; one canvas pixel is a fixed fraction of a metre, stated on the scale bar.

Usage: python plan_svg.py
"""
import json
import math
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
BLOCK = os.environ.get("L1_BLOCK") or os.path.join(ROOT, "docs", "level", "L1_block.json")
PREVIEW = os.path.join(ROOT, "Builds", "map-scratch", "preview")

INK, PAPER, GREY = "#1c2530", "#f4f1e8", "#8a8f96"
FILL = {"road": "#cfd2d6", "bays": "#c3c7cc", "pavement": "#e6dfcf", "yard": "#ddd5c0", "works": "#c9b89a", "water": "#a9c3cf",
        "public": "#dbe7f3", "staff": "#f0e2c4", "secure": "#f1c9c2", "building": "#b9b3a6", "own": "#d8cfbb", "inferred": "#e7d6ec", "far": "#cfc6dd"}
RED, BLUE, OCHRE, GREEN = "#b3261e", "#1f5fa8", "#a8741a", "#2e7d32"


def rgb(c):
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))


class Canvas:
    """Draws the same primitives to an SVG string and to a PIL image."""

    def __init__(self, width, height):
        self.w, self.h = int(width), int(height)
        self.svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" font-family="Arial, Helvetica, sans-serif">' %
                    (self.w, self.h, self.w, self.h), '<rect width="100%%" height="100%%" fill="%s"/>' % PAPER]
        self.im = Image.new("RGB", (self.w, self.h), rgb(PAPER))
        self.d = ImageDraw.Draw(self.im)
        self.fonts = {}

    def font(self, size, bold):
        key = (size, bold)
        if key not in self.fonts:
            try:
                self.fonts[key] = ImageFont.truetype("arialbd.ttf" if bold else "arial.ttf", size)
            except OSError:
                self.fonts[key] = ImageFont.load_default()
        return self.fonts[key]

    def polygon(self, pts, fill=None, stroke=None, width=1.0, dash=None):
        s = " ".join("%.1f,%.1f" % p for p in pts)
        self.svg.append('<polygon points="%s" fill="%s" stroke="%s" stroke-width="%.1f"%s/>' %
                        (s, fill or "none", stroke or "none", width, ' stroke-dasharray="%s"' % dash if dash else ""))
        if fill:
            self.d.polygon(pts, fill=rgb(fill))
        if stroke:
            self.polyline(list(pts) + [pts[0]], stroke, width, dash, svg=False)

    def polyline(self, pts, stroke=INK, width=1.0, dash=None, svg=True):
        if svg:
            self.svg.append('<polyline points="%s" fill="none" stroke="%s" stroke-width="%.1f"%s/>' %
                            (" ".join("%.1f,%.1f" % p for p in pts), stroke, width, ' stroke-dasharray="%s"' % dash if dash else ""))
        for a, b in zip(pts, pts[1:]):
            if dash:
                on, off = [float(v) for v in dash.split(",")][:2]
                ln = math.dist(a, b)
                t = 0.0
                while t < ln:
                    e = min(ln, t + on)
                    self.d.line([(a[0] + (b[0] - a[0]) * t / ln, a[1] + (b[1] - a[1]) * t / ln),
                                 (a[0] + (b[0] - a[0]) * e / ln, a[1] + (b[1] - a[1]) * e / ln)], fill=rgb(stroke), width=max(1, int(round(width))))
                    t += on + off
            else:
                self.d.line([a, b], fill=rgb(stroke), width=max(1, int(round(width))))

    def circle(self, c, r, fill=None, stroke=INK, width=1.0):
        self.svg.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s" stroke="%s" stroke-width="%.1f"/>' % (c[0], c[1], r, fill or "none", stroke or "none", width))
        self.d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill=rgb(fill) if fill else None, outline=rgb(stroke) if stroke else None, width=max(1, int(round(width))))

    def text(self, p, s, size=11, fill=INK, anchor="start", bold=False, halo=False):
        s = str(s)
        esc = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        extra = ' stroke="%s" stroke-width="3" paint-order="stroke"' % PAPER if halo else ""
        self.svg.append('<text x="%.1f" y="%.1f" font-size="%d" fill="%s" text-anchor="%s"%s%s>%s</text>' %
                        (p[0], p[1], size, fill, anchor, ' font-weight="bold"' if bold else "", extra, esc))
        f = self.font(size, bold)
        w = self.d.textlength(s, font=f)
        x = p[0] - (w if anchor == "end" else w / 2 if anchor == "middle" else 0)
        if halo:
            self.d.rectangle([x - 1, p[1] - size, x + w + 1, p[1] + 2], fill=rgb(PAPER))
        self.d.text((x, p[1] - size), s, fill=rgb(fill), font=f)

    def save(self, name):
        with open(os.path.join(ROOT, "docs", "level", name + ".svg"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write("\n".join(self.svg + ["</svg>"]) + "\n")
        os.makedirs(PREVIEW, exist_ok=True)
        self.im.save(os.path.join(PREVIEW, name + ".jpg"), quality=90)
        return name


class View:
    """World (x east, z north) to canvas pixels inside a frame."""

    def __init__(self, cv, x0, z0, x1, z1, scale, left, top):
        self.cv, self.x0, self.z1, self.s, self.left, self.top = cv, x0, z1, scale, left, top
        self.box = (x0, z0, x1, z1)
        self.w, self.h = (x1 - x0) * scale, (z1 - z0) * scale

    def p(self, pt):
        return (self.left + (pt[0] - self.x0) * self.s, self.top + (self.z1 - pt[1]) * self.s)

    def clip(self, pts):
        """Sutherland-Hodgman clip of a polygon to the view box."""
        x0, z0, x1, z1 = self.box
        out = [tuple(p[:2]) for p in pts]
        for axis, lim, keep_less in ((0, x0, False), (0, x1, True), (1, z0, False), (1, z1, True)):
            src, out = out, []
            for i in range(len(src)):
                a, b = src[i], src[(i + 1) % len(src)]
                ia = a[axis] <= lim if keep_less else a[axis] >= lim
                ib = b[axis] <= lim if keep_less else b[axis] >= lim
                if ia != ib:
                    t = (lim - a[axis]) / (b[axis] - a[axis])
                    cut = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
                if ia and ib:
                    out.append(b)
                elif ia and not ib:
                    out.append(cut)
                elif not ia and ib:
                    out += [cut, b]
            if len(out) < 3:
                return []
        return out

    def clip_seg(self, a, b):
        x0, z0, x1, z1 = self.box
        t0, t1 = 0.0, 1.0
        d = (b[0] - a[0], b[1] - a[1])
        for p, q in ((-d[0], a[0] - x0), (d[0], x1 - a[0]), (-d[1], a[1] - z0), (d[1], z1 - a[1])):
            if p == 0:
                if q < 0:
                    return None
            else:
                t = q / p
                if p < 0:
                    t0 = max(t0, t)
                else:
                    t1 = min(t1, t)
        if t0 > t1:
            return None
        return (a[0] + d[0] * t0, a[1] + d[1] * t0), (a[0] + d[0] * t1, a[1] + d[1] * t1)

    def poly(self, pts, **kw):
        c = self.clip(pts)
        if c:
            self.cv.polygon([self.p(q) for q in c], **kw)

    def line(self, pts, **kw):
        for a, b in zip(pts, pts[1:]):
            c = self.clip_seg(tuple(a[:2]), tuple(b[:2]))
            if c:
                self.cv.polyline([self.p(c[0]), self.p(c[1])], **kw)

    def shown(self, pt):
        return self.box[0] <= pt[0] <= self.box[2] and self.box[1] <= pt[1] <= self.box[3]

    def dot(self, pt, r=3, **kw):
        if self.shown(pt):
            self.cv.circle(self.p(pt), r, **kw)

    def label(self, pt, s, dx=0, dy=0, **kw):
        if not self.shown(pt):
            return
        q = self.p(pt)
        self.cv.text((q[0] + dx, q[1] + dy), s, **kw)

    def box_of(self, pos, size, yaw):
        t = math.radians(yaw)
        c, s = math.cos(t), math.sin(t)
        hx, hz = size[0] / 2, size[2] / 2
        return [(pos[0] + x * c + z * s, pos[2] - x * s + z * c) for x, z in ((-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz))]

    def dim(self, a, b, off, text=None, size=10):
        """Dimension line parallel to ab, offset by off metres to its left."""
        dx, dz = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(dx, dz)
        nx, nz = -dz / ln, dx / ln
        a2, b2 = (a[0] + nx * off, a[1] + nz * off), (b[0] + nx * off, b[1] + nz * off)
        self.line([a2, b2], stroke=GREY, width=1)
        for q in (a2, b2):
            self.line([(q[0] - nx * 0.25, q[1] - nz * 0.25), (q[0] + nx * 0.25, q[1] + nz * 0.25)], stroke=GREY, width=1)
        m = ((a2[0] + b2[0]) / 2, (a2[1] + b2[1]) / 2)
        self.label(m, text or ("%.1f" % ln), dy=-3 if abs(dx) > abs(dz) else 4, dx=0 if abs(dx) > abs(dz) else 4, size=size, fill="#5a6068",
                   anchor="middle" if abs(dx) > abs(dz) else "start", halo=True)

    def furniture(self, north=True, bar=5):
        cv, (x0, z0, x1, z1) = self.cv, self.box
        cv.polygon([(self.left, self.top), (self.left + self.w, self.top), (self.left + self.w, self.top + self.h), (self.left, self.top + self.h)], stroke=GREY, width=1)
        bx, by = self.left + 10, self.top + self.h - 12
        cv.polyline([(bx, by), (bx + bar * self.s, by)], stroke=INK, width=3)
        for i in range(bar + 1):
            cv.polyline([(bx + i * self.s, by - 4), (bx + i * self.s, by + 4)], stroke=INK, width=1)
        cv.text((bx + bar * self.s + 6, by + 4), "%d m  (1 m = %.0f px)" % (bar, self.s), size=10)
        if north:
            nx, ny = self.left + self.w - 22, self.top + 46
            cv.polygon([(nx, ny - 30), (nx - 8, ny), (nx, ny - 7), (nx + 8, ny)], fill=INK, stroke=INK)
            cv.text((nx, ny + 14), "N (+z)", size=10, anchor="middle")


def centroid(poly):
    return (sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly))


def room_poly(r):
    if r.get("polygon"):
        return r["polygon"]
    x0, z0, x1, z1 = r["rect"]
    return [[x0, z0], [x1, z0], [x1, z1], [x0, z1]]


def is_far(e):
    return "view_" in e.get("source", "")


def draw_site(v, L, labels=True, props=True):
    for g in L["ground"]:
        v.poly(g["polygon"], fill=FILL["far"] if is_far(g) and g["kind"] != "water" else FILL.get(g["kind"], "#dddddd"), stroke="#b5b0a4", width=0.6)
        for bay in g.get("bays", []):
            zs = [p[1] for p in g["polygon"]]
            xs = [p[0] for p in g["polygon"]]
            if "x0" in bay:
                v.poly([(bay["x0"], min(zs)), (bay["x1"], min(zs)), (bay["x1"], max(zs)), (bay["x0"], max(zs))], stroke="#ffffff", width=1.5)
            else:
                v.poly([(min(xs), bay["z0"]), (max(xs), bay["z0"]), (max(xs), bay["z1"]), (min(xs), bay["z1"])], stroke="#ffffff", width=1.5)
    for k in L["streets"]["kerbs"]:
        v.line(k["line"], stroke="#7d786c", width=1.5)
    q = L["streets"]["quay"]
    v.line(q["coping_outer"], stroke=INK, width=2.5)
    v.line(q["railing"], stroke=INK, width=1, dash="2,3")
    parts = L["jeweller"]["parts"]
    for b in L["buildings"]:
        own = b["id"] in parts
        v.poly(b["footprint"], fill=FILL["far"] if is_far(b) else FILL["inferred"] if (b["inferred"] and not own) else FILL["own"] if own else FILL["building"],
               stroke=INK, width=2 if own else 1.2)
        for ch in b["roof"].get("chimneys", []):
            c, s = ch["pos"], ch["size"]
            v.poly([(c[0] - s[0] / 2, c[1] - s[2] / 2), (c[0] + s[0] / 2, c[1] - s[2] / 2), (c[0] + s[0] / 2, c[1] + s[2] / 2), (c[0] - s[0] / 2, c[1] + s[2] / 2)], stroke="#6b665c", width=0.8)
        if b["roof"].get("ridge"):
            v.line(b["roof"]["ridge"], stroke="#6b665c", width=0.8, dash="6,3")
        if labels:
            c = centroid(b["footprint"])
            c = (max(v.box[0] + 1.5, min(v.box[2] - 1.5, c[0])), max(v.box[1] + 1.5, min(v.box[3] - 1.5, c[1])))
            v.label(c, b["id"], size=11, bold=True, anchor="middle", halo=True)
    for o in L["openings"]:
        if o["sill"] < 2.4:
            v.line([o["a"], o["b"]], stroke=BLUE if "door" in o["kind"] else "#3aa0c8", width=4)
    if props:
        for p in L["props"]:
            if p["kind"] == "railing post":
                v.dot((p["pos"][0], p["pos"][2]), 1.5, fill=INK, stroke=None)
                continue
            if p["pos"][1] > 2.0 and p["kind"] != "landing":
                continue
            v.poly(v.box_of(p["pos"], p["size"], p["yaw"]), fill="#9fb58f" if p["kind"] == "tree" else "#6f7f8f" if p["kind"] == "narrowboat" else FILL["far"] if is_far(p)
                   else "#8d6e4a" if p["kind"] not in ("trench", "spoil") else "#9c8a6c", stroke=INK, width=0.7)
        for c in L["vehicles"]:
            v.poly(v.box_of(c["pos"], c["size"], c["yaw"]), fill="#7f8a96", stroke=INK, width=1)
            if labels:
                v.label((c["pos"][0], c["pos"][2]), c["id"], size=10, bold=True, anchor="middle", dy=4, fill="#ffffff")


def draw_boundary(v, L, text=True):
    for i, s in enumerate(L["boundary"]["segments"]):
        v.line([s["from"], s["to"]], stroke=RED, width=3, dash=None if s["own_building"] else "9,4")
        if text and not s["own_building"]:
            m = ((s["from"][0] + s["to"][0]) / 2, (s["from"][1] + s["to"][1]) / 2)
            v.label(m, s["boundary_id"], size=10, bold=True, fill=RED, anchor="middle", dy=-5, halo=True)


def site(L):
    cv = Canvas(1600, 1700)
    v = View(cv, -43.0, -48.0, 31.0, 64.0, 14.0, 20, 60)
    cv.text((20, 28), "L1 site plan: the block inside the playable boundary", size=20, bold=True)
    cv.text((20, 46), "Generated from docs/level/L1_block.json by Tools/level/plan_svg.py. Metres; origin at the jeweller's arris (0, 0); x east, z north.", size=11, fill="#5a6068")
    draw_site(v, L)
    draw_boundary(v, L)
    names = {"Quay Road": (4.0, -8.0), "Canal Side": (-5.6, 9.5), "canal, west arm 12.8 m": (-17.6, 22.0), "canal, south arm 11.4 m": (-3.0, -21.5),
             "roadworks (set)": (-5.5, 36.0), "underpass": (22.5, -6.2), "FAR BANK (backdrop, no collision): view C": (-32.5, 40.0),
             "FAR BANK (backdrop, no collision): view B": (-12.0, -45.0), "canal arch, view D": (20.5, -21.0), "towpath": (-25.2, 20.0), "towpath ": (-14.0, -28.3)}
    for n, pt in names.items():
        v.label(pt, n.strip(), size=12, fill="#4a5058", anchor="middle", halo=False)
    for p in L["props"]:
        if p["kind"] in ("lamp post", "bus shelter", "excavator", "narrowboat", "tree") or (p["kind"] == "wall" and p["size"][1] > 1.0):
            v.label((p["pos"][0], p["pos"][2]), p["id"], size=8, fill="#3b2c16", dx=4, dy=-3)
    for g in L["getaway"]:
        c = g["van_centre"]
        v.poly(v.box_of((c[0], 0, c[1]), (2.3, 0, 5.3), g["yaw"]), stroke=OCHRE, width=2, dash="5,3")
        v.label(c, "getaway: %s (%d)" % (g["name"], g["cost"]), size=10, bold=True, fill=OCHRE, anchor="middle", dy=-14, halo=True)
    for k, s in L["starts"].items():
        v.dot((s["pos"][0], s["pos"][2]), 6, fill=GREEN, stroke=INK)
        v.label((s["pos"][0], s["pos"][2]), k + " start", size=10, bold=True, fill=GREEN, dx=8, dy=4, halo=True)
    for s in L["scouting"]:
        v.dot((s["pos"][0], s["pos"][2]), 4, fill=BLUE, stroke=INK)
    # dimensions
    v.dim((-11.2, -15.6), (15.14, -15.6), -1.2)
    v.dim((-11.2, -15.6), (-11.2, 17.5), 1.2)
    v.dim((-11.2, -17.5), (-11.2, -27.0), 6.0, "11.4")
    v.dim((-24.0, 30.0), (-11.2, 30.0), 0.0, "12.8")
    v.dim((0.0, 0.0), (6.0, 0.0), -1.4)
    v.dim((16.9, -2.6), (16.9, -9.6), -3.2, "road arch 7.0")
    v.dim((-38.0, -18.0), (-38.0, 12.0), 1.5)
    v.dim((-14.0, -40.2), (12.8, -40.2), -1.8)
    cam = L["camera"]["pos"]
    a = (-40.5, -44.5)
    d = (cam[0] - a[0], cam[2] - a[1])
    n = math.hypot(*d)
    v.line([a, (a[0] + d[0] / n * 2.2, a[1] + d[1] / n * 2.2)], stroke=INK, width=2)
    v.label(a, "to the image's camera: (%.1f, %.1f) at %.1f m height, %.0f m from here" % (cam[0], cam[2], cam[1], n), size=10, dx=10, dy=-6, halo=True)
    v.furniture()
    # legend and tables
    x, y = 1060, 70
    cv.text((x, y), "Legend", size=14, bold=True)
    rows = [(FILL["own"], "jeweller (enterable)"), (FILL["building"], "other buildings (never entered)"), (FILL["inferred"], "inferred: not in the image"),
            (FILL["far"], "far bank and canal ends from views B, C, D: backdrop volumes, no collision"),
            (FILL["pavement"], "pavement, quay walkway"), (FILL["road"], "carriageway; white: parking bays"), (FILL["water"], "canal"), (FILL["works"], "roadworks ground")]
    for i, (c, t) in enumerate(rows):
        cv.polygon([(x, y + 12 + i * 20), (x + 26, y + 12 + i * 20), (x + 26, y + 26 + i * 20), (x, y + 26 + i * 20)], fill=c, stroke=INK, width=0.8)
        cv.text((x + 34, y + 24 + i * 20), t, size=11)
    y2 = y + 30 + len(rows) * 20
    cv.polyline([(x, y2), (x + 26, y2)], stroke=RED, width=3, dash="9,4")
    cv.text((x + 34, y2 + 4), "playable boundary (solid red: the jeweller's own walls)", size=11)
    cv.polyline([(x, y2 + 20), (x + 26, y2 + 20)], stroke=BLUE, width=4)
    cv.text((x + 34, y2 + 24), "door at street level; lighter blue: window", size=11)
    cv.circle((x + 13, y2 + 40), 4, fill=BLUE)
    cv.text((x + 34, y2 + 44), "scouting stand", size=11)
    y3 = y2 + 80
    cv.text((x, y3), "Boundary, anticlockwise from the quay corner", size=14, bold=True)
    for i, s in enumerate(L["boundary"]["segments"]):
        ln = math.dist(s["from"], s["to"])
        cv.text((x, y3 + 18 + i * 15), "%2d  %-4s %5.1f m  %s" % (i + 1, s["boundary_id"] or "B01", ln, s["barrier"][:62]), size=10)
    y4 = y3 + 30 + len(L["boundary"]["segments"]) * 15
    cv.text((x, y4), "Buildings", size=14, bold=True)
    for i, b in enumerate(L["buildings"]):
        cv.text((x, y4 + 18 + i * 15), "%s  %s, eaves %.1f m%s" % (b["id"], b["name"][:44], b["eaves"], " (inferred)" if b["inferred"] else ""), size=10)
    y5 = y4 + 30 + len(L["buildings"]) * 15
    cv.text((x, y5), "Vehicles and main props", size=14, bold=True)
    main = L["vehicles"] + [p for p in L["props"] if p["kind"] in ("lamp post", "bus shelter", "bin 1100 l", "gate", "stair", "excavator", "narrowboat", "tree") or (p["kind"] == "wall" and p["size"][1] > 1.0)]
    for i, p in enumerate(main):
        cv.text((x, y5 + 18 + i * 15), "%s  %s (%.1f, %.1f)" % (p["id"], p["name"][:40], p["pos"][0], p["pos"][2]), size=10)
    y6 = y5 + 30 + len(main) * 15
    cv.text((x, y6), "Scouting stands", size=14, bold=True)
    for i, s in enumerate(L["scouting"]):
        cv.text((x, y6 + 18 + i * 15), "(%.1f, %.1f)  %s" % (s["pos"][0], s["pos"][2], s["name"]), size=10)
    return cv.save("L1_site")


# Where a room's name goes when its rectangle's centre is a poor place (on furniture, in a corner of an L).
LABEL_AT = {"Showroom": (3.6, 4.55), "Upper Hall": (5.3, 8.6), "Cellar": (5.3, 8.4), "Office": (0.9, 3.6), "Back Hall": (5.4, 8.6),
            "Staff Room": (11.8, 8.45), "Strong Room": (11.8, 8.1)}


def lock_tag(d):
    lock = d["lock"]
    if lock["keyLevel"]:
        return "card %d%s" % (lock["keyLevel"], ", maglock" if "maglock" in d["devices"] else "")
    if lock["tier"]:
        return "lock tier %d%s" % (lock["tier"], ", one-sided" if lock["by_hand_from"] else "")
    return "no lock"


def display_rect(dd, rooms):
    """The bed of a window display: from a to b on the window's line, depth into the room (0.1 m wall half first)."""
    a, b = dd["a"], dd["b"]
    ln = math.dist(a, b)
    n = (-(b[1] - a[1]) / ln, (b[0] - a[0]) / ln)
    mid = ((a[0] + b[0]) / 2 + n[0] * 0.5, (a[1] + b[1]) / 2 + n[1] * 0.5)
    if not any(point_in(mid, room_poly(r)) for r in rooms):
        n = (-n[0], -n[1])
    k0, k1 = 0.1, 0.1 + dd["depth"]
    return [(a[0] + n[0] * k0, a[1] + n[1] * k0), (b[0] + n[0] * k0, b[1] + n[1] * k0), (b[0] + n[0] * k1, b[1] + n[1] * k1), (a[0] + n[0] * k1, a[1] + n[1] * k1)]


def point_in(pt, poly):
    c = False
    for i in range(len(poly)):
        a, b = poly[i], poly[i - 1]
        if (a[1] > pt[1]) != (b[1] > pt[1]) and pt[0] < (b[0] - a[0]) * (pt[1] - a[1]) / (b[1] - a[1]) + a[0]:
            c = not c
    return c


def draw_floor(v, L, f, fittings=True, names=True, ids=True):
    J = L["jeweller"]
    for r in f["rooms"]:
        v.poly(room_poly(r), fill=FILL[r["zone"]], stroke=INK, width=5)
    if f["id"] == "ground":
        for fu in J.get("furniture", []):
            x0, z0, x1, z1 = fu["rect"]
            v.poly([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], fill="#c9c2b2", stroke=INK, width=1)
        for w in f["windows"]:
            if "display" in w:
                v.poly(display_rect(w["display"], f["rooms"]), fill="#c8b48a" if w["display"].get("back", True) else "#e2d5b5", stroke=INK, width=1)
    for st in f["stairs"]:
        if "rect" in st:
            x0, z0, x1, z1 = st["rect"]
            v.poly([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], stroke=GREY, width=1, dash="3,3")
        else:
            a, b, w = st["from"], st["to"], st["width"] / 2
            v.poly([(a[0] - w, a[2]), (a[0] + w, a[2]), (b[0] + w, b[2]), (b[0] - w, b[2])], fill="#e9e4d6", stroke=GREY, width=1)
            n = 8
            for i in range(1, n):
                z = a[2] + (b[2] - a[2]) * i / n
                v.line([(a[0] - w, z), (a[0] + w, z)], stroke=GREY, width=0.8)
            v.line([(a[0], a[2]), (b[0], b[2])], stroke=INK, width=1)
            v.dot((b[0], b[2]), 2.5, fill=INK)
    glass = [o for o in L["openings"] if o["building"] in J["parts"] and "door" not in o["kind"]]
    for o in glass:
        on = (f["id"] == "first" and o["sill"] >= 3.0) or (f["id"] == "ground" and 0.5 <= o["sill"] < 3.0) or (f["id"] == "basement" and o["sill"] < 0.5)
        if on:
            v.line([o["a"], o["b"]], stroke="#3aa0c8", width=5)
            m = ((o["a"][0] + o["b"][0]) / 2, (o["a"][1] + o["b"][1]) / 2)
            if names and ids:
                v.label(m, o["id"], size=9, fill="#1b6f91", anchor="middle", dy=14 if o["a"][1] == o["b"][1] else 3, dx=0 if o["a"][1] == o["b"][1] else -16, halo=True)
    for d in f["doors"]:
        a, b = d["a"], d["b"]
        v.line([a, b], stroke=PAPER, width=7)
        lock = d["lock"]
        col = RED if lock["keyLevel"] == 2 else OCHRE if lock["keyLevel"] == 1 else BLUE if lock["tier"] else GREY
        hinge = a if d["hinge_at"] in ("south", "west", "south end") else b
        other = b if hinge is a else a
        target = None
        for r in f["rooms"]:
            if r["name"] == d["opens_into"]:
                target = centroid(room_poly(r))
        dx, dz = other[0] - hinge[0], other[1] - hinge[1]
        nx, nz = -dz, dx
        if target is None:
            target = (hinge[0] - nx * (1 if d["to"] != "Street" else -1), hinge[1] - nz)
            if d["opens_into"] in ("Fire Escape",):
                target = (hinge[0], hinge[1] - 2.0)
        if (target[0] - hinge[0]) * nx + (target[1] - hinge[1]) * nz < 0:
            nx, nz = -nx, -nz
        arc = [(hinge[0] + dx * math.cos(t) + nx * math.sin(t), hinge[1] + dz * math.cos(t) + nz * math.sin(t)) for t in [i * math.pi / 16 for i in range(9)]]
        v.line(arc, stroke=col, width=1, dash="3,2")
        v.line([hinge, arc[-1]], stroke=col, width=2.5)
        if names:
            m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            # Labels sit in open floor next to their door: (dx, dy) in pixels from the door's middle.
            off = {"Front Door": (-40, 30), "Canal Door": (34, -42), "Side Door": (44, 24), "Staff Door": (-44, 14), "Stair Door": (-42, -6),
                   "Strong Room Door": (22, 46), "Office Door": (-48, -6), "Workshop Door": (0, 22), "Upper Stair Door": (-46, -6),
                   "Staff Room Door": (26, -14), "Fire Exit": (0, 52), "Basement Stair Door": (-50, -6), "Utility Door": (0, -10)}.get(d["name"], (0, -6 if a[1] == b[1] else 3))
            v.label(m, d["name"], size=9, bold=True, fill=col, anchor="middle", dx=off[0], dy=off[1], halo=True)
            v.label(m, lock_tag(d), size=9, fill=col, anchor="middle", dx=off[0], dy=off[1] + 11, halo=True)
    if names:
        for r in f["rooms"]:
            x0, z0, x1, z1 = r["rect"]
            c = LABEL_AT.get(r["name"], ((x0 + x1) / 2, (z0 + z1) / 2))
            cl = r.get("clear") or {"size": [x1 - x0 - 0.2, z1 - z0 - 0.2], "area_m2": (x1 - x0 - 0.2) * (z1 - z0 - 0.2)}
            v.label(c, r["name"], size=12, bold=True, anchor="middle", dy=-4, halo=True)
            v.label(c, "%.1f x %.1f m" % tuple(cl["size"]), size=10, anchor="middle", dy=9, fill="#3d434b", halo=True)
            v.label(c, "%.1f m2 clear" % cl["area_m2"], size=10, anchor="middle", dy=21, fill="#3d434b", halo=True)
    if fittings:
        S = J["security"]
        on = {r["name"] for r in f["rooms"]}
        for c in S["cameras"]:
            if c["room"] in on and f["id"] != "first" and (f["id"] == "ground"):
                v.dot((c["pos"][0], c["pos"][2]), 4, fill=RED, stroke=INK)
        fit = []
        if S["fuse_box"]["room"] in on and f["id"] == "basement":
            fit += [("fuse box", S["fuse_box"]["pos"]), ("alarm panel", S["alarm"]["panel"]["pos"])]
        if f["id"] == "ground":
            fit += [("keypad", S["alarm"]["keypad"]["pos"]), ("safe", S["safe"]["pos"])]
            sp, ss = S["safe"]["pos"], S["safe"]["size"]
            v.poly([(sp[0] - ss[0] / 2, sp[2] - ss[2] / 2), (sp[0] + ss[0] / 2, sp[2] - ss[2] / 2), (sp[0] + ss[0] / 2, sp[2] + ss[2] / 2), (sp[0] - ss[0] / 2, sp[2] + ss[2] / 2)], fill="#4a4f57", stroke=INK)
        if f["id"] == "first":
            fit += [("checklist, rota", S["alarm"]["checklist"]["pos"])] + [(k["name"], k["pos"]) for k in S["key_cards"] if k["pos"]] + [(n["name"], n["pos"]) for n in S["notes"] if n["room"] == "Office"]
        for name, pos in fit:
            v.dot((pos[0], pos[2]), 3, fill=OCHRE, stroke=INK)
            v.label((pos[0], pos[2]), name, size=8, dx=-5, dy=-5, anchor="end", halo=True)
        for lt in J["loot"]:
            if lt["room"] in on and ((f["id"] == "first") == (lt["pos"][1] > 3.0)) and f["id"] != "basement":
                v.dot((lt["pos"][0], lt["pos"][2]), 3, fill="#d4a017", stroke=INK)
        for h in J["hiding"]:
            if h["room"] in on and abs(h["opening"][1] - f["y"]) < 0.1:
                v.dot((h["opening"][0], h["opening"][2]), 3, fill=GREEN, stroke=INK)


def floors(L):
    cv = Canvas(1600, 900)
    cv.text((20, 28), "L1 jeweller: floor plans", size=20, bold=True)
    cv.text((20, 46), "Generated from docs/level/L1_block.json. Walls 0.2 m on the room centre lines; room sizes are clear sizes; doors are 1.1 x 2.1 m kit openings. Interiors are inferred (the image shows none).", size=11, fill="#5a6068")
    J = L["jeweller"]
    fl = {f["id"]: f for f in J["floors"]}
    s = 33.0
    for i, (fid, title) in enumerate((("basement", "Basement, floor -2.6 m"), ("ground", "Ground floor, 0.0 m"), ("first", "First floor, +3.2 m"))):
        v = View(cv, -2.0, -2.2, 13.5, 11.4, s, 20 + i * 524, 80)
        cv.text((v.left, v.top - 8), title, size=14, bold=True)
        for b in L["buildings"]:
            if b["id"] in J["parts"] and (fid != "first" or b["storeys"] > 1):
                v.poly(b["footprint"], stroke=GREY, width=1, dash="4,3")
        draw_floor(v, L, fl[fid])
        if fid == "ground":
            for h in J.get("history", []):
                if h.get("old_showroom"):
                    v.poly(h["old_showroom"], stroke="#7b1fa2", width=2, dash="6,4")
                    v.label((5.9, 0.35), "showroom before %s-%s (dashed)" % (h["date"][8:10], h["date"][5:7]), size=8, fill="#7b1fa2", anchor="end", halo=True)
            for fu in J.get("furniture", []):
                x0, z0, x1, z1 = fu["rect"]
                if fu["name"] in ("Display Island", "Sales Counter"):
                    v.label(((x0 + x1) / 2, (z0 + z1) / 2), fu["name"].split(" ")[-1].lower(), size=8, anchor="middle", dy=3, fill="#3d434b")
            for p in L["props"]:
                if p["kind"] in ("bin 1100 l", "stair", "gate", "fence", "landing"):
                    v.poly(v.box_of(p["pos"], p["size"], p["yaw"]), stroke=GREY, width=1)
            v.dim((0.0, 0.0), (6.0, 0.0), -1.4)
            v.dim((6.0, 0.0), (8.3, 0.0), -1.4)
            v.dim((3.6, 9.4), (12.8, 9.4), 1.7)
            v.dim((12.8, 6.0), (12.8, 9.4), -0.6)
            v.dim((-1.3, 0.0), (-1.3, 6.0), 0.5)
            v.label((10.4, 3.0), "yard (open)", size=10, anchor="middle", fill="#5a6068")
        if fid == "first":
            for p in L["props"]:
                if p["kind"] in ("stair", "landing"):
                    v.poly(v.box_of(p["pos"], p["size"], p["yaw"]), stroke=GREY, width=1)
            v.label((11.7, 4.6), "fire escape", size=9, anchor="middle", fill="#5a6068")
            v.label((7.15, 1.2), "side passage roof, 3.6 m", size=9, anchor="middle", fill="#5a6068")
        v.furniture(north=(i == 2))
    y = 80 + 13.6 * s + 34
    cv.text((20, y), "Doors", size=14, bold=True)
    cv.text((20, y + 16), "name, joins, leaf / frame / ironmongery, lock (tier, card level), opens by hand from, devices", size=10, fill="#5a6068")
    k = 0
    for f in J["floors"]:
        for d in f["doors"]:
            lock = d["lock"]
            cv.text((20, y + 34 + k * 14), "%s: %s > %s | %s / %s / %s | tier %d, card %d | by hand from: %s | opens into %s | %s" %
                    (d["name"], d["from"], d["to"], d["leaf"], d["frame"], d["ironmongery"], lock["tier"], lock["keyLevel"], lock["by_hand_from"] or "-", d["opens_into"], d["devices"]), size=10)
            k += 1
    y2 = y + 48 + k * 14
    cv.text((20, y2), "Colours: blue public, tan staff, red secure. Door colour: grey no lock, blue mechanical, ochre card level 1, red card level 2. Dots: ochre fittings, yellow loot, green hiding spots, red cameras.", size=10)
    cv.text((20, y2 + 30), "Grey boxes: showroom furniture (30-11 fit-out); tan: window display beds (dark: closed back). Purple dashes: the showroom before the 30-11 enlargement.", size=10)
    cv.text((20, y2 + 15), J["floors"][3]["note"], size=10, fill="#5a6068")
    os.makedirs(PREVIEW, exist_ok=True)
    cv.im.save(os.path.join(PREVIEW, "L1_jeweller_floors.png"))
    return cv.save("L1_jeweller_floors")


def cone(v, c, col, room):
    """What the camera can see inside its own room: the swept area (dashed) and the cone at mid sweep (solid), cut at the walls."""
    pos = (c["pos"][0], c["pos"][2])

    def fan(a0, a1, n=60):
        pts = [pos]
        for i in range(n + 1):
            a = math.radians(a0 + (a1 - a0) * i / n)
            d = (math.sin(a), math.cos(a))
            t = c["range"]
            for j in range(len(room)):
                p, q = room[j], room[(j + 1) % len(room)]
                ex, ez = q[0] - p[0], q[1] - p[1]
                den = d[0] * ez - d[1] * ex
                if abs(den) < 1e-9:
                    continue
                s = ((p[0] - pos[0]) * ez - (p[1] - pos[1]) * ex) / den
                u = ((p[0] - pos[0]) * d[1] - (p[1] - pos[1]) * d[0]) / den
                if s > 1e-6 and -1e-9 <= u <= 1 + 1e-9:
                    t = min(t, s)
            pts.append((pos[0] + d[0] * t, pos[1] + d[1] * t))
        return pts + [pos]
    half = c["fov"] / 2
    v.line(fan(c["yaw"] - c["sweep"] - half, c["yaw"] + c["sweep"] + half), stroke=col, width=0.9, dash="4,3")
    v.line(fan(c["yaw"] - half, c["yaw"] + half), stroke=col, width=1.6)


def security(L):
    cv = Canvas(1600, 1360)
    J, S = L["jeweller"], L["jeweller"]["security"]
    cv.text((20, 28), "L1 security: cameras, guard, alarm, entrances, scouting", size=20, bold=True)
    cv.text((20, 46), "Generated from docs/level/L1_block.json. Cameras: fov 55, range 9 m, cut at the walls of their room. Solid: the cone at mid sweep; dashed: everything the sweep reaches.", size=11, fill="#5a6068")
    v = View(cv, -13.0, -17.5, 19.0, 19.5, 21.0, 20, 70)
    draw_site(v, L, labels=False, props=True)
    draw_boundary(v, L, text=False)
    targets = {"Front Door": (-0.6, 1.0), "Shop window": (2.9, 0.0), "Side Door": (7.15, 0.0), "Stair Gate": (12.3, 0.9), "Fire Exit": (11.7, 6.0), "Stair Window": (9.75, 6.0),
               "Basement grille": (3.7, 0.0), "Bell box": (6.35, 0.0), "Whole front": (3.0, 0.0), "Getaway: Side Street": (-8.4, 5.6), "Getaway: Street": (11.8, -4.65)}
    for i, sc in enumerate(L["scouting"]):
        p = (sc["pos"][0], sc["pos"][2])
        for what in sc["sees"]:
            for key, t in targets.items():
                if what.startswith(key) or (key in what and key.startswith("Getaway")):
                    v.line([p, t], stroke=BLUE, width=0.8, dash="2,3")
        v.dot(p, 6, fill=BLUE, stroke=INK)
        v.label(p, "S%d" % (i + 1), size=10, bold=True, fill="#ffffff", anchor="middle", dy=4)
    for i, e in enumerate(L["entries"]):
        p = (e["spawn"][0], e["spawn"][2])
        v.dot(p, 5, fill=OCHRE, stroke=INK)
        v.label(p, "E%d" % (i + 1), size=10, bold=True, fill=OCHRE, dx=7, dy=-5, halo=True)
    for g in L["getaway"]:
        c = g["van_centre"]
        v.poly(v.box_of((c[0], 0, c[1]), (2.3, 0, 5.3), g["yaw"]), stroke=OCHRE, width=2, dash="5,3")
    for post in J["police"]["posts"]:
        p = (post["pos"][0], post["pos"][2])
        a = math.radians(post["yaw"])
        v.line([p, (p[0] + math.sin(a) * 2.0, p[1] + math.cos(a) * 2.0)], stroke="#283593", width=2)
        v.dot(p, 5, fill="#283593", stroke=INK)
    for k, st in L["starts"].items():
        p = (st["pos"][0], st["pos"][2])
        v.dot(p, 7, fill=GREEN, stroke=INK)
        v.label(p, k + " start", size=10, bold=True, fill=GREEN, dx=9, dy=4, halo=True)
    v.furniture()
    fl = {f["id"]: f for f in J["floors"]}
    s = 46.0
    views = {}
    for i, (fid, title) in enumerate((("ground", "Ground floor"), ("first", "First floor"))):
        w = View(cv, -2.2, -1.6, 13.6, 11.0, s, 712, 70 + i * 610)
        views[fid] = w
        cv.text((w.left + 6, w.top + 16), title, size=14, bold=True)
        draw_floor(w, L, fl[fid], fittings=True, names=True, ids=False)
        w.furniture(north=False, bar=2)
    cam_label = {"Showroom": (-9, -8, "end"), "Back Hall": (9, 15, "start"), "Strong Room": (-10, -8, "end")}
    for c in S["cameras"]:
        room = [r for r in fl["ground"]["rooms"] if r["name"] == c["room"]][0]
        cone(views["ground"], c, RED, room_poly(room))
        dx, dy, anc = cam_label[c["name"]]
        views["ground"].label((c["pos"][0], c["pos"][2]), "camera " + c["name"], size=9, bold=True, fill=RED, dx=dx, dy=dy, anchor=anc, halo=True)
    route = J["guard"]["night_route"]
    for i, wpt in enumerate(route):
        nxt = route[(i + 1) % len(route)]
        fa, fb = ("first" if wpt["pos"][1] > 3 else "ground"), ("first" if nxt["pos"][1] > 3 else "ground")
        a, b = (wpt["pos"][0], wpt["pos"][2]), (nxt["pos"][0], nxt["pos"][2])
        if fa == fb:
            views[fa].line([a, b], stroke="#6a1b9a", width=2, dash="7,4")
        views[fa].dot(a, 7, fill="#6a1b9a", stroke=INK)
        views[fa].label(a, str(i + 1), size=10, bold=True, fill="#ffffff", anchor="middle", dy=4)
    for z in S["alarm"]["zones"]:
        if z["pos"]:
            fid = "first" if z["pos"][1] > 3.2 else "ground" if z["pos"][1] >= 0 else None
            if fid:
                views[fid].dot((z["pos"][0], z["pos"][2]), 3.5, fill="#00838f", stroke=INK)
                views[fid].label((z["pos"][0], z["pos"][2]), z["zone"].split(" ")[0], size=8, bold=True, fill="#00838f", dx=5, dy=9, halo=True)
    for t in J["traversals"]:
        fid = "first" if t["start"][1] > 3 else "ground"
        a, b = (t["start"][0], t["start"][2]), (t["end"][0], t["end"][2])
        views[fid].line([a, b], stroke=GREEN, width=2.5)
        views[fid].dot(b, 3, fill=GREEN, stroke=INK)
        dx, dy, anc = {"Basement Window": (10, 16, "start"), "Shop Window (smash)": (-70, 16, "end"), "Stair Gate": (-8, 16, "end"), "Fire Escape": (-8, 2, "end"),
                       "Stair Window": (-8, -10, "end")}.get(t["name"], (5, -4, "start"))
        views[fid].label(a, t["name"], size=9, bold=True, fill=GREEN, dx=dx, dy=dy, anchor=anc, halo=True)
    for post in J["police"]["posts"]:
        p = (post["pos"][0], post["pos"][2])
        if -2.2 < p[0] < 13.6 and -1.6 < p[1] < 11.0:
            views["ground"].dot(p, 5, fill="#283593", stroke=INK)
    y = 70 + 37 * 21 + 26
    cv.text((20, y), "Site key", size=14, bold=True)
    def wrap(t, n=112):
        out = []
        while len(t) > n:
            cut = t.rfind(" ", 0, n)
            out.append(t[:cut])
            t = "      " + t[cut + 1:]
        return out + [t]
    lines = []
    for i, sc in enumerate(L["scouting"]):
        lines += wrap("S%d  %s: %s" % (i + 1, sc["name"], "; ".join(sc["sees"])))
    for i, e in enumerate(L["entries"]):
        lines += wrap("E%d  entry %s: starts at (%.1f, %.1f), %s" % (i + 1, e["name"], e["spawn"][0], e["spawn"][2], e["faces"]))
    for g in L["getaway"]:
        lines += wrap("getaway %s, %d: %s" % (g["name"], g["cost"], g["why"]))
    for p in J["police"]["posts"]:
        lines += wrap("police %s (stage %d): %s" % (p["name"], p["stage"], p["watches"]))
    lines += ["Purple: night guard route, numbered; dashed between stops on one floor. Teal: alarm devices by zone. Green: traversal links.",
              "Red: cameras. Dark blue: police posts with facing. Ochre boxes: getaway spots. Blue dashes: what a scouting stand sees."]
    for i, t in enumerate(lines):
        cv.text((20, y + 18 + i * 14), t, size=10)
    return cv.save("L1_security")


if __name__ == "__main__":
    with open(BLOCK, encoding="utf-8") as fh:
        block = json.load(fh)
    for name in (site(block), floors(block), security(block)):
        print("wrote docs/level/%s.svg and Builds/map-scratch/preview/%s.jpg" % (name, name))
