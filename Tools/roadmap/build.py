"""Generates docs/roadmap/*.svg, the plan block in README.md and ticket payloads from plan.py.
Run from the repo root:  python Tools/roadmap/build.py
"""
import html
import json
import math
import os
import sys
import textwrap

sys.path.insert(0, os.path.dirname(__file__))
from plan import (DEFINITION_OF_DONE, DEPENDENCIES, DISCIPLINES, FACTS, LOOP, MILESTONES, PILLARS,  # noqa: E402
                  RISKS, SCOPE, STAGES, SYSTEMS)

REPO = "https://github.com/jaymedevroey/dry-run"
OUT = "docs/roadmap"
BG, PANEL, LINE = "#0d1117", "#161b22", "#30363d"
TEXT, MUTED, DIM = "#e6edf3", "#9aa4b0", "#6e7681"
AMBER, GREEN, BLUE = "#e3a008", "#3fb950", "#58a6ff"
STATUS = {"done": (GREEN, "Done"), "next": (AMBER, "Next"), "planned": ("#3d4654", "Planned")}
BY_ID = {m["id"]: m for m in MILESTONES}
ISSUES = {}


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


def production():
    W, H, M = 1640, 470, 40
    n = len(MILESTONES)
    step = (W - 2 * M - 120) / (n - 1)
    xs = [M + 60 + i * step for i in range(n)]
    base = 250
    b = [f'<text x="{M}" y="62" font-size="30" fill="{TEXT}" font-weight="800" letter-spacing="2">DRY RUN'
         f'<tspan dx="14" fill="{AMBER}" font-weight="300">PRODUCTION ROADMAP</tspan></text>',
         text(W - M, 62, "ideal build days per milestone, cumulative below", 13, MUTED, 400, "end")]
    for key, label in STAGES:
        idx = [i for i, m in enumerate(MILESTONES) if m["stage"] == key]
        x0, x1 = xs[idx[0]] - step / 2 + 8, xs[idx[-1]] + step / 2 - 8
        b.append(rect(x0, 100, x1 - x0, 330, PANEL, LINE, 14))
        b.append(text(x0 + 18, 128, label, 12, AMBER, 700, spacing=2))
        total = sum(days(MILESTONES[i]) for i in idx)
        b.append(text(x1 - 18, 128, f"{fmt(total)} d", 12, MUTED, 600, "end"))
    b.append(f'<line x1="{xs[0]:.1f}" y1="{base}" x2="{xs[-1]:.1f}" y2="{base}" stroke="{LINE}" stroke-width="3"/>')
    running = 0.0
    for x, m in zip(xs, MILESTONES):
        color, _ = STATUS[m["status"]]
        dark = m["status"] != "planned"
        if m["gate"]:
            b.append(f'<path d="M{x:.1f},{base - 78} l9,9 l-9,9 l-9,-9 z" fill="{BLUE}"/>')
            b.append(text(x, base - 88, m["gate"], 11, BLUE, 700, "middle", 1.2))
            b.append(f'<line x1="{x:.1f}" y1="{base - 58}" x2="{x:.1f}" y2="{base - 30}" stroke="{BLUE}" stroke-width="1.5" stroke-dasharray="3 3"/>')
        b.append(f'<circle cx="{x:.1f}" cy="{base}" r="25" fill="{color}" stroke="{BG}" stroke-width="4"/>')
        b.append(text(x, base + 5, m["id"], 14, "#0d1117" if dark else TEXT, 800, "middle"))
        for i, line in enumerate(textwrap.wrap(m["name"], 13)[:2]):
            b.append(text(x, base + 54 + i * 18, line, 13.5, TEXT, 600, "middle"))
        d = days(m)
        running += 0 if m["status"] == "done" else d
        b.append(text(x, base + 104, "built" if m["status"] == "done" else f"{fmt(d)} d", 13, MUTED, 400, "middle"))
        b.append(text(x, base + 124, "" if m["status"] == "done" else f"Σ {fmt(running)}", 12, DIM, 400, "middle"))
        b.append(text(x, base + 152, f"{len(m['features'])} features", 11.5, DIM, 400, "middle"))
    return svg(W, H, b)


def effort():
    W, M, left, right, ch = 1640, 40, 210, 90, 46
    cw = (W - 2 * M - left - right) / len(MILESTONES)
    top = 120
    H = top + len(DISCIPLINES) * ch + 90
    names = {"DES": "Design", "ENG": "Engineering", "AI": "AI", "LD": "Level design", "ART": "Art",
             "AUD": "Audio", "UI": "UI", "QA": "QA", "OPS": "Build and release"}
    b = [text(M, 62, "EFFORT BY DISCIPLINE", 30, TEXT, 800, spacing=2),
         text(W - M, 62, "ideal build days; circle area is proportional", 13, MUTED, 400, "end")]
    for c, m in enumerate(MILESTONES):
        color, _ = STATUS[m["status"]]
        x = M + left + c * cw + cw / 2
        b.append(text(x, top - 14, m["id"], 13, color if m["status"] != "planned" else MUTED, 800, "middle"))
        b.append(text(x, top + len(DISCIPLINES) * ch + 30, fmt(days(m)), 13, TEXT, 700, "middle"))
    b.append(text(W - M, top - 14, "TOTAL", 11, MUTED, 700, "end", 1.2))
    grand = 0.0
    for r, disc in enumerate(DISCIPLINES):
        y = top + r * ch
        if r % 2 == 0:
            b.append(rect(M, y, W - 2 * M, ch, PANEL, rx=6))
        b.append(text(M + 14, y + ch / 2 + 5, disc, 11, AMBER, 700, spacing=1))
        b.append(text(M + 58, y + ch / 2 + 5, names[disc], 13.5, TEXT, 600))
        row = 0.0
        for c, m in enumerate(MILESTONES):
            d = sum(f[2] for f in m["features"] if f[0] == disc)
            if not d:
                continue
            row += d
            x = M + left + c * cw + cw / 2
            color = GREEN if m["status"] == "done" else AMBER if m["status"] == "next" else "#4b5a70"
            b.append(f'<circle cx="{x:.1f}" cy="{y + ch / 2:.1f}" r="{10 + 7 * math.sqrt(d):.1f}" fill="{color}" fill-opacity="0.9"/>')
            b.append(text(x, y + ch / 2 + 4, fmt(d).lstrip("0") or "0", 11, "#0d1117" if m["status"] != "planned" else TEXT, 700, "middle"))
        grand += row
        b.append(text(W - M - 14, y + ch / 2 + 5, fmt(row), 13.5, TEXT, 700, "end"))
    b.append(text(M + 14, top + len(DISCIPLINES) * ch + 30, "TOTAL", 11, MUTED, 700, spacing=1.2))
    b.append(text(W - M - 14, top + len(DISCIPLINES) * ch + 30, fmt(grand), 15, AMBER, 800, "end"))
    return svg(W, H, b)


def clip(cx, cy, tx, ty, hw, hh):
    dx, dy = tx - cx, ty - cy
    scale = min(hw / abs(dx) if dx else 1e9, hh / abs(dy) if dy else 1e9)
    return cx + dx * scale, cy + dy * scale


def loop():
    W, H, NW, NH = 1640, 600, 330, 96
    cx, cy, rx, ry = W / 2, 330, 590, 186
    b = [text(40, 62, "CORE LOOP", 30, TEXT, 800, spacing=2),
         text(W - 40, 62, "tag = milestone that delivers the step", 13, MUTED, 400, "end")]
    pts = []
    for i in range(len(LOOP)):
        a = math.radians(180 - i * 60)
        pts.append((cx + rx * math.cos(a), cy - ry * math.sin(a)))
    for i, (px, py) in enumerate(pts):
        qx, qy = pts[(i + 1) % len(pts)]
        x1, y1 = clip(px, py, qx, qy, NW / 2 + 8, NH / 2 + 8)
        x2, y2 = clip(qx, qy, px, py, NW / 2 + 10, NH / 2 + 10)
        b.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{MUTED}" stroke-width="2" '
                 'marker-end="url(#arrow)"/>')
    for (px, py), (name, desc, mids) in zip(pts, LOOP):
        x, y = px - NW / 2, py - NH / 2
        b.append(rect(x, y, NW, NH, PANEL, LINE, 12))
        b.append(text(x + 20, y + 36, name, 17, AMBER, 800, spacing=1.5))
        tx = x + NW - 16
        for mid in reversed(mids.split()):
            b += tag(tx, y + 34, mid)
            tx -= 48
        b.append(text(x + 20, y + 68, desc, 13.5, TEXT))
    return svg(W, H, b)


def systems():
    W, M, G = 1640, 40, 20
    CW = (W - 2 * M - 4 * G) / 5
    b = [text(M, 62, "SYSTEMS", 30, TEXT, 800, spacing=2),
         text(W - M, 62, "tag = milestone that delivers the system", 13, MUTED, 400, "end")]
    top = 96
    rows = max(len(items) for _, items in SYSTEMS)
    for c, (name, items) in enumerate(SYSTEMS):
        x = M + c * (CW + G)
        b.append(rect(x, top, CW, 52 + rows * 40, PANEL, LINE, 12))
        b.append(text(x + 18, top + 32, name, 14, AMBER, 800, spacing=1.5))
        for i, (label, mid) in enumerate(items):
            y = top + 50 + i * 40
            b.append(rect(x + 12, y, CW - 24, 32, "#0d1117", LINE, 7, 1))
            b.append(text(x + 24, y + 21, label, 13.5, TEXT))
            b += tag(x + CW - 20, y + 22, mid)
    y = top + 52 + rows * 40 + 52
    b.append(text(M, y, "DEPENDENCIES", 14, AMBER, 800, spacing=1.5))
    y += 20
    half = (W - 2 * M - G) / 2
    per = (len(DEPENDENCIES) + 1) // 2
    for i, (a, c, sentence) in enumerate(DEPENDENCIES):
        x = M + (i // per) * (half + G)
        ry = y + (i % per) * 52
        b.append(rect(x, ry, half, 44, PANEL, LINE, 10))
        b.append(rect(x + 12, ry + 8, 100, 28, "#0d1117", AMBER, 14, 1.2))
        b.append(text(x + 62, ry + 27, a, 13, TEXT, 700, "middle"))
        b.append(f'<line x1="{x + 118:.1f}" y1="{ry + 22:.1f}" x2="{x + 146:.1f}" y2="{ry + 22:.1f}" stroke="{MUTED}" '
                 'stroke-width="2" marker-end="url(#arrow)"/>')
        b.append(rect(x + 152, ry + 8, 100, 28, "#0d1117", LINE, 14, 1.2))
        b.append(text(x + 202, ry + 27, c, 13, TEXT, 700, "middle"))
        b.append(text(x + 270, ry + 27, sentence, 13.5, TEXT))
    return svg(W, int(y + per * 52 + 20), b)


def features(m):
    return [(f"{m['id']}.{i:02d}",) + f for i, f in enumerate(m["features"], 1)]


def ref(key):
    return f"[#{ISSUES[key]}]({REPO}/issues/{ISSUES[key]})" if key in ISSUES else ""


def markdown():
    todo = [m for m in MILESTONES if m["status"] != "done"]
    count = sum(len(m["features"]) for m in MILESTONES)
    done = sum(len(m["features"]) for m in MILESTONES if m["status"] == "done")
    nxt = next(m for m in MILESTONES if m["status"] == "next")
    out = ["| " + " | ".join(k for k, _ in FACTS) + " |", "|" + " --- |" * len(FACTS),
           "| " + " | ".join(v for _, v in FACTS) + " |", "",
           f"**Status:** pre-production. {done} of {count} features done. Next gate: **{nxt['id']} {nxt['name']}**. "
           f"Remaining: {fmt(sum(days(m) for m in todo))} ideal build days.", "",
           "**Steer by id:** `build M1`, `M2.03: <change>`, `gate M1: <findings>`. A milestone closes on a signed-off gate build, not on merged code.",
           "", "## Pillars", "", "| Pillar | Rule |", "| --- | --- |"]
    out += [f"| **{a}** | {c} |" for a, c in PILLARS]
    out += ["", "## Production roadmap", "", "![Production roadmap](docs/roadmap/production.svg)", "",
            "| ID | Milestone | Gate | Exit criterion | Days | Status | Gate ticket |",
            "| --- | --- | --- | --- | ---: | --- | --- |"]
    for m in MILESTONES:
        anchor = f"#{m['id'].lower()}-{slug(m['name'])}"
        out.append(f"| {m['id']} | [{m['name']}]({anchor}) | {m['gate'].title()} | {m['exit']} | {fmt(days(m))} | "
                   f"{STATUS[m['status']][1]} | {ref(m['id'] + '.gate')} |")
    out += ["", "![Effort by discipline](docs/roadmap/effort.svg)", "",
            "## Feature breakdown", "",
            "One ticket per row. Disciplines: DES design, ENG engineering, AI, LD level design, ART, AUD audio, UI, QA, OPS build and release.", ""]
    for m in MILESTONES:
        out += [f"### {m['id']} {m['name']}", "",
                f"{STATUS[m['status']][1]} · {fmt(days(m))} d · exit: {m['exit']}", "",
                "| ID | Disc | Feature | Days | Acceptance | Ticket |", "| --- | --- | --- | ---: | --- | --- |"]
        for fid, disc, title, d, accept in features(m):
            out.append(f"| {fid} | {disc} | {title} | {fmt(d)} | {accept} | {ref(fid)} |")
        out.append("")
    out += ["## Core loop", "", "![Core loop](docs/roadmap/loop.svg)", "",
            "## Systems", "", "![Systems](docs/roadmap/systems.svg)", "",
            "## Definition of done", "", "| Level | Done means |", "| --- | --- |"]
    out += [f"| {a} | {c} |" for a, c in DEFINITION_OF_DONE]
    out += ["", "## Risk register", "", "| Risk | Likelihood | Impact | Mitigation |", "| --- | :---: | :---: | --- |"]
    out += [f"| {a} | {l} | {i} | {c} |" for a, l, i, c in RISKS]
    out += ["", "## Scope", "", "| | |", "| --- | --- |"]
    out += [f"| **{a}** | {c} |" for a, c in SCOPE]
    out += [""]
    return "\n".join(out)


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
                              closed=m["status"] == "done"))
        gate = [f"Gate review for {milestone}.", "", f"**Exit criterion:** {m['exit']}", "", "## Features", ""]
        gate += [f"- [{'x' if m['status'] == 'done' else ' '}] {fid} {title}" for fid, _, title, _, _ in features(m)]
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
    figures = (("production.svg", production()), ("effort.svg", effort()), ("loop.svg", loop()), ("systems.svg", systems()))
    for name, content in figures:
        with open(os.path.join(OUT, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(content)
    start, end = "<!-- plan:start -->", "<!-- plan:end -->"
    readme = open("README.md", encoding="utf-8").read()
    head, rest = readme.split(start, 1)
    tail = rest.split(end, 1)[1]
    with open("README.md", "w", encoding="utf-8", newline="\n") as f:
        f.write(head + start + "\n" + markdown() + end + tail)
    os.makedirs("Builds/roadmap-issues", exist_ok=True)
    with open("Builds/roadmap-issues/tickets.json", "w", encoding="utf-8") as f:
        json.dump(tickets(), f, indent=1)
    total = sum(days(m) for m in MILESTONES if m["status"] != "done")
    print(f"wrote {len(figures)} figures, README plan, {len(tickets())} tickets; {fmt(total)} d remaining")


if __name__ == "__main__":
    main()
