"""Generates docs/roadmap/*.svg, docs/ROADMAP.md (the full plan and status board), the status block in README.md
and ticket payloads from plan.py.
Run from the repo root:  python Tools/roadmap/build.py
"""
import html
import json
import math
import os
import sys
import textwrap

sys.path.insert(0, os.path.dirname(__file__))
from plan import (DEFINITION_OF_DONE, DEPENDENCIES, DISCIPLINES, FACTS, LATEST_BUILD, LOOP, MILESTONES, PILLARS,  # noqa: E402
                  RISKS, SCOPE, STAGES, SYSTEMS)

REPO = "https://github.com/jaymedevroey/dry-run"
OUT = "docs/roadmap"
ROADMAP = "docs/ROADMAP.md"
BG, PANEL, LINE = "#0d1117", "#161b22", "#30363d"
TEXT, MUTED, DIM = "#e6edf3", "#9aa4b0", "#6e7681"
AMBER, GREEN, BLUE = "#e3a008", "#3fb950", "#58a6ff"
STATUS = {"done": (GREEN, "Done"), "gate": (BLUE, "At gate"), "wip": (AMBER, "In progress"), "next": (AMBER, "Next"),
          "planned": ("#3d4654", "Planned")}
BY_ID = {m["id"]: m for m in MILESTONES}
ISSUES = {}


def built(m):
    return m["status"] in ("done", "gate")


def days(m):
    return sum(f[2] for f in m["features"])


def fmt(d):
    return f"{d:g}"


def esc(s):
    return html.escape(str(s), quote=True)


def text(x, y, s, size=14, fill=TEXT, weight=400, anchor="start", spacing=0):
    extra = f' letter-spacing="{spacing}"' if spacing else ""
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" font-weight="{weight}" '
            f'text-anchor="{anchor}"{extra}>{esc(s)}</text>')


def rect(x, y, w, h, fill, stroke=None, rx=10, sw=1.5):
    s = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" fill="{fill}"{s}/>'


def svg(w, h, body):
    head = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
            f'font-family="\'Segoe UI\', \'Helvetica Neue\', Arial, sans-serif">'
            '<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" '
            f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{MUTED}"/></marker></defs>'
            f'<rect width="{w}" height="{h}" fill="{BG}"/>')
    return head + "".join(body) + "</svg>\n"


def tag(x, y, mid):
    color, _ = STATUS[BY_ID[mid]["status"]]
    dark = BY_ID[mid]["status"] != "planned"
    return [rect(x - 42, y - 15, 42, 21, color, rx=6),
            text(x - 21, y, mid, 12, "#0d1117" if dark else TEXT, 700, "middle")]


def tile(m):
    """One clickable roadmap card. These form the roadmap grid in docs/ROADMAP.md."""
    W, H = 300, 172
    color, label = STATUS[m["status"]]
    dark = m["status"] != "planned"
    b = [rect(6, 6, W - 12, H - 12, PANEL, color if dark else LINE, 14, 3 if m["status"] in ("next", "gate", "wip") else 1.5),
         rect(22, 22, 62, 32, color, rx=8),
         text(53, 45, m["id"], 18, "#0d1117" if dark else TEXT, 800, "middle"),
         text(96, 44, label.upper(), 12, color if dark else MUTED, 700, spacing=1.2),
         text(22, 92, m["name"], 21, TEXT, 700),
         text(22, 122, f"{fmt(days(m))} d  ·  {len(m['features'])} features", 15, MUTED)]
    b.append(text(W - 22, 122, m["stage"], 11, DIM, 700, "end", 1.2))
    if m["gate"]:
        b.append(text(W - 22, 44, "◆ " + m["gate"], 11.5, BLUE, 700, "end", 0.8))
    done = len(m["features"]) if built(m) else 0
    b.append(rect(22, 140, W - 44, 6, LINE, rx=3))
    if done:
        b.append(rect(22, 140, (W - 44) * done / len(m["features"]), 6, color, rx=3))
    return svg(W, H, b).replace(f'<rect width="{W}" height="{H}" fill="{BG}"/>', "")


def status():
    W, H = 920, 76
    count = sum(len(m["features"]) for m in MILESTONES)
    done = sum(len(m["features"]) for m in MILESTONES if built(m))
    total = sum(days(m) for m in MILESTONES)
    spent = sum(days(m) for m in MILESTONES if built(m))
    nxt = next(m for m in MILESTONES if m["status"] != "done")
    b = [rect(0, 0, W, H, PANEL, LINE, 12)]
    cells = [("STAGE", "Pre-production"), ("NEXT GATE", f"{nxt['id']} {nxt['name']}"),
             ("FEATURES", f"{done} / {count}"), ("IDEAL DAYS", f"{fmt(spent)} / {fmt(total)}")]
    for i, (k, v) in enumerate(cells):
        x = 24 + i * 224
        b.append(text(x, 28, k, 10.5, MUTED, 700, spacing=1.5))
        b.append(text(x, 52, v, 17, AMBER if i == 1 else TEXT, 700))
    b.append(rect(0, H - 6, W, 6, LINE, rx=3))
    b.append(rect(0, H - 6, W * spent / total, 6, GREEN, rx=3))
    return svg(W, H, b).replace(f'<rect width="{W}" height="{H}" fill="{BG}"/>', "")


def effort():
    W, M, left, right, ch = 920, 16, 150, 56, 40
    cw = (W - 2 * M - left - right) / len(MILESTONES)
    top = 44
    H = top + len(DISCIPLINES) * ch + 44
    names = {"DES": "Design", "ENG": "Engineering", "AI": "AI", "LD": "Level design", "ART": "Art",
             "AUD": "Audio", "UI": "UI", "QA": "QA", "OPS": "Build, release"}
    b = []
    for c, m in enumerate(MILESTONES):
        color, _ = STATUS[m["status"]]
        x = M + left + c * cw + cw / 2
        b.append(text(x, top - 14, m["id"], 12.5, color if m["status"] != "planned" else MUTED, 800, "middle"))
        b.append(text(x, top + len(DISCIPLINES) * ch + 26, fmt(days(m)), 12.5, TEXT, 700, "middle"))
    b.append(text(W - M - 8, top - 14, "DAYS", 10.5, MUTED, 700, "end", 1.2))
    grand = 0.0
    for r, disc in enumerate(DISCIPLINES):
        y = top + r * ch
        if r % 2 == 0:
            b.append(rect(M, y, W - 2 * M, ch, PANEL, rx=6))
        b.append(text(M + 10, y + ch / 2 + 4.5, disc, 10.5, AMBER, 700, spacing=1))
        b.append(text(M + 48, y + ch / 2 + 4.5, names[disc], 13, TEXT, 600))
        row = 0.0
        for c, m in enumerate(MILESTONES):
            d = sum(f[2] for f in m["features"] if f[0] == disc)
            if not d:
                continue
            row += d
            x = M + left + c * cw + cw / 2
            color = "#4b5a70" if m["status"] == "planned" else STATUS[m["status"]][0]
            b.append(f'<circle cx="{x:.1f}" cy="{y + ch / 2:.1f}" r="{8.5 + 4.2 * math.sqrt(d):.1f}" fill="{color}" fill-opacity="0.9"/>')
            b.append(text(x, y + ch / 2 + 4, fmt(d).lstrip("0") or "0", 10.5, "#0d1117" if m["status"] != "planned" else TEXT, 700, "middle"))
        grand += row
        b.append(text(W - M - 8, y + ch / 2 + 4.5, fmt(row), 13, TEXT, 700, "end"))
    b.append(text(W - M - 8, top + len(DISCIPLINES) * ch + 26, fmt(grand), 14, AMBER, 800, "end"))
    return svg(W, H, b)


def clip(cx, cy, tx, ty, hw, hh):
    dx, dy = tx - cx, ty - cy
    scale = min(hw / abs(dx) if dx else 1e9, hh / abs(dy) if dy else 1e9)
    return cx + dx * scale, cy + dy * scale


def loop():
    W, H, NW, NH = 920, 400, 262, 84
    cx, cy, rx, ry = W / 2, 200, 318, 146
    b = []
    pts = []
    for i in range(len(LOOP)):
        a = math.radians(180 - i * 60)
        pts.append((cx + rx * math.cos(a), cy - ry * math.sin(a)))
    for i, (px, py) in enumerate(pts):
        qx, qy = pts[(i + 1) % len(pts)]
        x1, y1 = clip(px, py, qx, qy, NW / 2 + 6, NH / 2 + 6)
        x2, y2 = clip(qx, qy, px, py, NW / 2 + 8, NH / 2 + 8)
        b.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{MUTED}" stroke-width="2" '
                 'marker-end="url(#arrow)"/>')
    for (px, py), (name, desc, mids) in zip(pts, LOOP):
        x, y = px - NW / 2, py - NH / 2
        b.append(rect(x, y, NW, NH, PANEL, LINE, 12))
        b.append(text(x + 16, y + 32, name, 15, AMBER, 800, spacing=1.2))
        tx = x + NW - 12
        for mid in reversed(mids.split()):
            b += tag(tx, y + 31, mid)
            tx -= 46
        b.append(text(x + 16, y + 60, desc, 12.5, TEXT))
    return svg(W, H, b)


def features(m):
    return [(f"{m['id']}.{i:02d}",) + f for i, f in enumerate(m["features"], 1)]


def ref(key):
    return f"[#{ISSUES[key]}]({REPO}/issues/{ISSUES[key]})" if key in ISSUES else ""


def query(q):
    return f"{REPO}/issues?q=" + q.replace(" ", "+").replace(":", "%3A").replace('"', "%22")


# docs/ROADMAP.md: the whole plan. Links are relative to docs/.
def markdown():
    out = ["![Status](roadmap/status.svg)", "",
           "**[Roadmap](#roadmap)** · **[Milestones](#milestones)** · **[Tickets](#tickets)** · "
           "**[Reference](#reference)** · **[GDD](GDD.md)** · **[TDD](TDD.md)** · **[README](../README.md)**", "",
           "## Roadmap", "", "Click a milestone.", ""]
    out[2:2] = [f"**Latest build:** [{LATEST_BUILD[0]}]({REPO}/releases/tag/{LATEST_BUILD[0]}) {LATEST_BUILD[1]} \u00B7 "
                f"[all releases]({REPO}/releases)", ""]
    for r in range(0, len(MILESTONES), 4):
        row = "".join(f'<a href="#{m["id"].lower()}"><img src="roadmap/tile-{m["id"]}.svg" width="25%" alt="{m["id"]} {m["name"]}"></a>'
                      for m in MILESTONES[r:r + 4])
        out.append(f"<p>{row}</p>" if r == 0 else f"<p>{row}</p>")
    out += ["", "Steer by id: `build M1`, `M2.03: <change>`, `gate M1: <findings>`. A milestone closes on a signed-off gate build.",
            "", "## Milestones", ""]
    for m in MILESTONES:
        name = f"{m['id']} {m['name']}"
        opened = " open" if m is next(x for x in MILESTONES if x["status"] != "done") else ""
        gate = f" · gate: {m['gate'].title()}" if m["gate"] else ""
        quoted = 'milestone:"' + name + '"'
        open_link, all_link = query("is:issue is:open " + quoted), query("is:issue " + quoted)
        out += [f'<a name="{m["id"].lower()}"></a>', f"<details{opened}>",
                f"<summary><b>{name}</b> · {STATUS[m['status']][1]} · {fmt(days(m))} d · {len(m['features'])} features{gate}</summary>", "",
                f"**Exit:** {m['exit']}  ", *([f"**Note:** {m['note']}  "] if m.get("note") else []), f"**Tickets:** [open]({open_link}) · [all]({all_link}) · gate {ref(m['id'] + '.gate')}", "",
                "| ID | Disc | Feature | Days | Acceptance | Ticket |", "| --- | --- | --- | ---: | --- | --- |"]
        for fid, disc, title, d, accept in features(m):
            out.append(f"| {fid} | {disc} | {title} | {fmt(d)} | {accept} | {ref(fid)} |")
        out += ["", "</details>", ""]

    names = {"DES": "Design", "ENG": "Engineering", "AI": "AI", "LD": "Level design", "ART": "Art",
             "AUD": "Audio", "UI": "UI", "QA": "QA", "OPS": "Build and release"}
    out += ["## Tickets", "", "| View | Filter |", "| --- | --- |",
            f"| State | [Open]({query('is:issue is:open')}) · [Closed]({query('is:issue is:closed')}) · [Gates]({query('is:issue label:gate')}) |",
            "| Discipline | " + " · ".join(f"[{names[d]}]({query('is:issue is:open label:' + d)})" for d in DISCIPLINES) + " |",
            f"| Milestones | [Progress per milestone]({REPO}/milestones) |", "",
            "## Reference", "",
            "<details>", "<summary><b>Pillars and scope</b></summary>", "", "| Pillar | Rule |", "| --- | --- |"]
    out += [f"| **{a}** | {c} |" for a, c in PILLARS]
    out += ["", "| Scope | |", "| --- | --- |"] + [f"| **{a}** | {c} |" for a, c in SCOPE]
    out += ["", "| " + " | ".join(k for k, _ in FACTS) + " |", "|" + " --- |" * len(FACTS),
            "| " + " | ".join(v for _, v in FACTS) + " |", "", "</details>", "",
            "<details>", "<summary><b>Effort by discipline</b></summary>", "",
            "![Effort by discipline](roadmap/effort.svg)", "", "</details>", "",
            "<details>", "<summary><b>Core loop</b></summary>", "", "![Core loop](roadmap/loop.svg)", "", "</details>", "",
            "<details>", "<summary><b>Systems and dependencies</b></summary>", "",
            "| " + " | ".join(name.title() for name, _ in SYSTEMS) + " |", "|" + " --- |" * len(SYSTEMS)]
    for i in range(max(len(items) for _, items in SYSTEMS)):
        cells = [f"{items[i][0]} `{items[i][1]}`" if i < len(items) else "" for _, items in SYSTEMS]
        out.append("| " + " | ".join(cells) + " |")
    out += ["", "| From | To | Contract |", "| --- | --- | --- |"] + [f"| {a} | {c} | {t} |" for a, c, t in DEPENDENCIES]
    out += ["", "</details>", "", "<details>", "<summary><b>Definition of done</b></summary>", "",
            "| Level | Done means |", "| --- | --- |"] + [f"| {a} | {c} |" for a, c in DEFINITION_OF_DONE]
    out += ["", "</details>", "", "<details>", "<summary><b>Risk register</b></summary>", "",
            "| Risk | Likelihood | Impact | Mitigation |", "| --- | :---: | :---: | --- |"]
    out += [f"| {a} | {l} | {i} | {c} |" for a, l, i, c in RISKS]
    out += ["", "</details>", ""]
    return "\n".join(out)


# The status block of README.md: what the project is at right now, and the way to the full plan.
def summary():
    now = next((m for m in MILESTONES if m["status"] == "wip"), None) or next(m for m in MILESTONES if not built(m))
    out = ["![Status](docs/roadmap/status.svg)", "",
           f"**Latest build:** [{LATEST_BUILD[0]}]({REPO}/releases/tag/{LATEST_BUILD[0]}) {LATEST_BUILD[1]} \u00B7 "
           f"[all releases]({REPO}/releases)  ",
           f"**Now:** [{now['id']} {now['name']}]({ROADMAP}#{now['id'].lower()}) \u00B7 {STATUS[now['status']][1]}", "",
           f"**[Roadmap and status board]({ROADMAP})** \u00B7 **[Tickets]({REPO}/issues)** \u00B7 **[GDD](docs/GDD.md)** \u00B7 "
           "**[TDD](docs/TDD.md)**", "",
           "| Pillar | Rule |", "| --- | --- |"]
    out += [f"| **{a}** | {c} |" for a, c in PILLARS]
    return "\n".join(out) + "\n"


def slug(title):
    keep = "".join(ch if ch.isalnum() or ch in " -" else "" for ch in title.lower())
    return keep.replace(" ", "-")


def tickets():
    items = []
    for m in MILESTONES:
        milestone = f"{m['id']} {m['name']}"
        for fid, disc, title, d, accept in features(m):
            body = (f"| Milestone | Discipline | Estimate |\n| --- | --- | --- |\n| {milestone} | {disc} | {fmt(d)} d |\n\n"
                    f"**Acceptance:** {accept}\n")
            items.append(dict(key=fid, title=f"{fid} {title}", body=body, labels=[disc], milestone=milestone,
                              closed=built(m)))
        gate = [f"Gate review for {milestone}.", "", f"**Exit criterion:** {m['exit']}", "", "## Features", ""]
        gate += [f"- [{'x' if built(m) else ' '}] {fid} {title}" for fid, _, title, _, _ in features(m)]
        gate += ["", "## Sign-off", "", "- [ ] Tagged build released", "- [ ] Played by Jayme", "- [ ] Findings triaged", ""]
        items.append(dict(key=m["id"] + ".gate", title=f"{m['id']} gate: {m['name']}", body="\n".join(gate),
                          labels=["gate"], milestone=milestone, closed=m["status"] == "done"))
    return items


def main():
    path = os.path.join(os.path.dirname(__file__), "issues.txt")
    if os.path.exists(path):
        for line in open(path, encoding="utf-8"):
            if "=" in line:
                key, value = line.strip().split("=", 1)
                ISSUES[key] = value
    os.makedirs(OUT, exist_ok=True)
    figures = [("status.svg", status()), ("effort.svg", effort()), ("loop.svg", loop())]
    figures += [(f"tile-{m['id']}.svg", tile(m)) for m in MILESTONES]
    for name, content in figures:
        with open(os.path.join(OUT, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(content)
    start, end = "<!-- plan:start -->", "<!-- plan:end -->"
    readme = open("README.md", encoding="utf-8").read()
    head, rest = readme.split(start, 1)
    tail = rest.split(end, 1)[1]
    with open("README.md", "w", encoding="utf-8", newline="\n") as f:
        f.write(head + start + "\n" + summary() + end + tail)
    with open(ROADMAP, "w", encoding="utf-8", newline="\n") as f:
        f.write("# Dry Run roadmap\n\nGenerated from `Tools/roadmap/plan.py` by `python Tools/roadmap/build.py`. "
                "Do not edit by hand.\n\n" + markdown())
    os.makedirs("Builds/roadmap-issues", exist_ok=True)
    with open("Builds/roadmap-issues/tickets.json", "w", encoding="utf-8") as f:
        json.dump(tickets(), f, indent=1)
    total = sum(days(m) for m in MILESTONES if not built(m))
    print(f"wrote {len(figures)} figures, {ROADMAP}, README status, {len(tickets())} tickets; {fmt(total)} d remaining")


if __name__ == "__main__":
    main()
