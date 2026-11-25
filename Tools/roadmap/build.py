"""Generates docs/roadmap/*.svg and the roadmap section of README.md from phases.py. Run from the repo root:
    python Tools/roadmap/build.py
"""
import html
import math
import os
import sys
import textwrap

sys.path.insert(0, os.path.dirname(__file__))
from phases import DECISIONS, LOOP, PHASES, RULES, STAGES, SYSTEMS  # noqa: E402

OUT = "docs/roadmap"
BG, PANEL, LINE = "#0d1117", "#161b22", "#30363d"
TEXT, MUTED, DIM = "#e6edf3", "#9aa4b0", "#6e7681"
AMBER, GREEN, BLUE = "#e3a008", "#3fb950", "#58a6ff"
STATUS = {"done": (GREEN, "DONE"), "next": (AMBER, "NEXT"), "planned": ("#3d4654", "PLANNED")}
BY_ID = {p["id"]: p for p in PHASES}
ISSUES = {}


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


def tag(x, y, phase_id, anchor_right=True):
    color, _ = STATUS[BY_ID[phase_id]["status"]]
    w = 40
    left = x - w if anchor_right else x
    dark = BY_ID[phase_id]["status"] != "planned"
    return [rect(left, y - 15, w, 21, color, rx=6),
            text(left + w / 2, y, phase_id, 12, "#0d1117" if dark else TEXT, 700, "middle")]


def roadmap():
    W, M, G, CH = 1640, 40, 30, 300
    CW = (W - 2 * M - 2 * G) / 3
    b = [f'<text x="{M}" y="66" font-size="36" fill="{TEXT}" font-weight="800" letter-spacing="2">DRY RUN'
         f'<tspan dx="16" fill="{AMBER}" font-weight="300">ROADMAP</tspan></text>',
         text(M, 96, "Every phase ends in something you can play. Tell Claude a phase id to build it or to report a test.", 15, MUTED)]

    for i, status in enumerate(("done", "next", "planned")):
        color, label = STATUS[status]
        lx = W - M - 300 + i * 100
        b.append(rect(lx, 50, 14, 14, color, rx=4))
        b.append(text(lx + 22, 62, label, 12, MUTED, 600, "start", 1))
    b.append(text(W - M, 92, "◆ decision gate: your go or no-go", 12, BLUE, 600, "end"))

    pos = {}
    y = 132
    for name, sub, ids in STAGES:
        b.append(text(W - M, y + 6, sub, 13, DIM, 400, "end"))
        b.append(text(W - M - len(sub) * 6.4 - 16, y + 6, name, 13, AMBER, 700, "end", 1.5))
        y += 26
        for r in range(0, len(ids), 3):
            for c, pid in enumerate(ids[r:r + 3]):
                pos[pid] = (M + c * (CW + G), y)
            y += CH + 44
        y += 4

    order = [p["id"] for p in PHASES]
    for a, c in zip(order, order[1:]):
        (ax, ay), (cx, cy) = pos[a], pos[c]
        if abs(ay - cy) < 1:
            b.append(f'<line x1="{ax + CW + 4:.1f}" y1="{ay + CH / 2:.1f}" x2="{cx - 4:.1f}" y2="{cy + CH / 2:.1f}" '
                     f'stroke="{MUTED}" stroke-width="2" marker-end="url(#arrow)"/>')
        else:
            mid = ay + CH + 18
            b.append(f'<path d="M{ax + CW / 2:.1f},{ay + CH + 4:.1f} V{mid:.1f} H{cx + CW / 2:.1f} V{cy - 4:.1f}" '
                     f'fill="none" stroke="{MUTED}" stroke-width="2" marker-end="url(#arrow)"/>')

    for p in PHASES:
        x, y = pos[p["id"]]
        color, label = STATUS[p["status"]]
        border = color if p["status"] != "planned" else LINE
        b.append(rect(x, y, CW, CH, PANEL, border, 12, 2.5 if p["status"] == "next" else 1.5))
        dark = p["status"] != "planned"
        b.append(rect(x + 18, y + 16, 52, 28, color, rx=7))
        b.append(text(x + 44, y + 36, p["id"], 15, "#0d1117" if dark else TEXT, 800, "middle"))
        b.append(text(x + 84, y + 37, p["title"], 19, TEXT, 650))
        b.append(text(x + CW - 18, y + 28, label, 11, color if dark else MUTED, 700, "end", 1.2))
        days = "built" if p["status"] == "done" else f"≈ {p['days']} build days"
        b.append(text(x + CW - 18, y + 46, days, 12, MUTED, 400, "end"))
        b.append(f'<line x1="{x + 18:.1f}" y1="{y + 60:.1f}" x2="{x + CW - 18:.1f}" y2="{y + 60:.1f}" stroke="{LINE}"/>')

        b.append(text(x + 18, y + 82, "BUILD", 11, MUTED, 700, spacing=1.5))
        for i, line in enumerate(p["build"]):
            ly = y + 104 + i * 20
            b.append(f'<circle cx="{x + 23:.1f}" cy="{ly - 4.5:.1f}" r="2.2" fill="{DIM}"/>')
            b.append(text(x + 34, ly, line, 13.5, TEXT))

        b.append(text(x + 18, y + 216, "YOU TEST", 11, AMBER, 700, spacing=1.5))
        for i, line in enumerate(textwrap.wrap(p["test"], 68)[:3]):
            b.append(text(x + 18, y + 238 + i * 19, line, 13.5, TEXT))
        if p.get("gate"):
            b.append(text(x + CW - 18, y + 216, "◆ DECISION GATE", 11, BLUE, 700, "end", 1.2))

    total = sum(p["days"] for p in PHASES)
    b.append(text(M, y + CH + 44, f"About {total} build days in total. Build days assume Claude does the building; "
                  "your part is testing each gate and the decisions listed per phase.", 13, MUTED))
    return svg(W, int(y + CH + 70), b)


def clip(cx, cy, tx, ty, hw, hh):
    dx, dy = tx - cx, ty - cy
    scale = min(hw / abs(dx) if dx else 1e9, hh / abs(dy) if dy else 1e9)
    return cx + dx * scale, cy + dy * scale


def loop():
    W, H, NW, NH = 1640, 660, 330, 116
    cx, cy, rx, ry = W / 2, 372, 590, 196
    b = [text(40, 62, "THE LOOP", 30, TEXT, 800, spacing=2),
         text(40, 90, "One heist from start to finish. The tag shows which phase builds that part.", 15, MUTED),
         text(cx, cy - 8, "Every lap: more money, better tools,", 16, MUTED, 400, "middle"),
         text(cx, cy + 16, "a bigger building.", 16, MUTED, 400, "middle")]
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
    for (px, py), (name, desc, phases) in zip(pts, LOOP):
        x, y = px - NW / 2, py - NH / 2
        b.append(rect(x, y, NW, NH, PANEL, LINE, 12))
        b.append(text(x + 20, y + 36, name, 18, AMBER, 800, spacing=1.5))
        tx = x + NW - 16
        for pid in reversed(phases.split()):
            b += tag(tx, y + 34, pid)
            tx -= 46
        for i, line in enumerate(textwrap.wrap(desc, 40)[:2]):
            b.append(text(x + 20, y + 68 + i * 20, line, 14, TEXT))
    return svg(W, H, b)


def systems():
    W, M, G = 1640, 40, 20
    CW = (W - 2 * M - 4 * G) / 5
    b = [text(M, 62, "SYSTEMS", 30, TEXT, 800, spacing=2),
         text(M, 90, "Everything in the full game, grouped by what it belongs to, with the phase that builds it.", 15, MUTED)]
    top = 126
    rows = max(len(items) for _, items in SYSTEMS)
    for c, (name, items) in enumerate(SYSTEMS):
        x = M + c * (CW + G)
        b.append(rect(x, top, CW, 52 + rows * 40, PANEL, LINE, 12))
        b.append(text(x + 18, top + 32, name, 14, AMBER, 800, spacing=1.5))
        for i, (label, pid) in enumerate(items):
            y = top + 50 + i * 40
            b.append(rect(x + 12, y, CW - 24, 32, "#0d1117", LINE, 7, 1))
            b.append(text(x + 24, y + 21, label, 13.5, TEXT))
            b += tag(x + CW - 20, y + 22, pid)

    y = top + 52 + rows * 40 + 56
    b.append(text(M, y, "RULES THAT TIE IT TOGETHER", 14, AMBER, 800, spacing=1.5))
    b.append(text(W - M, y, "Plans come from these rules, never from a scripted solution.", 14, MUTED, 400, "end"))
    y += 22
    half = (W - 2 * M - G) / 2
    per = (len(RULES) + 1) // 2
    for i, (a, c, sentence) in enumerate(RULES):
        x = M + (i // per) * (half + G)
        ry = y + (i % per) * 70
        b.append(rect(x, ry, half, 60, PANEL, LINE, 10))
        b.append(rect(x + 14, ry + 16, 84, 28, "#0d1117", AMBER, 14, 1.2))
        b.append(text(x + 56, ry + 35, a, 13, TEXT, 700, "middle"))
        b.append(f'<line x1="{x + 104:.1f}" y1="{ry + 30:.1f}" x2="{x + 132:.1f}" y2="{ry + 30:.1f}" stroke="{MUTED}" '
                 'stroke-width="2" marker-end="url(#arrow)"/>')
        b.append(rect(x + 138, ry + 16, 104, 28, "#0d1117", LINE, 14, 1.2))
        b.append(text(x + 190, ry + 35, c, 13, TEXT, 700, "middle"))
        lines = textwrap.wrap(sentence, 68)[:2]
        for j, line in enumerate(lines):
            b.append(text(x + 258, ry + (35 if len(lines) == 1 else 26) + j * 19, line, 13.5, TEXT))
    return svg(W, int(y + per * 70 + 24), b)


def markdown():
    icon = {"done": "Done", "next": "Next", "planned": "Planned"}
    total = sum(p["days"] for p in PHASES)
    out = ["## Roadmap", "",
           "The whole game in one place. Every phase ends in a **test gate**: something you can play and judge.",
           "",
           "**How to use it:** tell Claude a phase id. `build P2` starts a phase, `I tested P1: ...` reports a gate,",
           "`change P7: ...` edits the plan. Claude does not move to the next phase until its gate is passed.",
           "",
           "![Roadmap](docs/roadmap/roadmap.svg)", "",
           "## The loop", "", "![The loop](docs/roadmap/loop.svg)", "",
           "## Systems", "", "![Systems](docs/roadmap/systems.svg)", "",
           "## Phases", "",
           "| Phase | Title | Status | Build days | Issue |", "| --- | --- | --- | --- | --- |"]
    for p in PHASES:
        issue = f"#{ISSUES[p['id']]}" if p["id"] in ISSUES else ""
        days = "" if p["status"] == "done" else str(p["days"])
        out.append(f"| {p['id']} | [{p['title']}](#{p['id'].lower()}-{slug(p['title'])}) | {icon[p['status']]} | {days} | {issue} |")
    out += ["", f"About {total} build days in total. Build days assume Claude does the building. Your time is the",
            "test gate of each phase (15 to 60 minutes) plus the decisions listed under **Yours**. Store review and",
            "playtester availability are real waiting time on top of that.", ""]
    for p in PHASES:
        out += [f"### {p['id']} {p['title']}", ""]
        if p.get("gate"):
            out += ["**Decision gate.** Nothing after this phase starts until you say go.", ""]
        out += ["**Build**", ""] + [f"- {line}" for line in p["build"]] + [""]
        out += [f"**You test:** {p['test']}", "", f"**Done when:** {p['done']}", ""]
        if p["you"]:
            out += ["**Yours**", ""] + [f"- {line}" for line in p["you"]] + [""]
    out += ["## Decisions made", "", "| Topic | Decision |", "| --- | --- |"]
    out += [f"| {a} | {c} |" for a, c in DECISIONS]
    out += ["",
            "## Open decisions", "",
            "- **Buildings 2 and 3.** Private bank and auction house are proposals. Confirm or swap them before P7 and P8.",
            "- **Store.** itch.io is free and has no review. Steam costs a 100 USD fee per app, needs a public",
            "  Coming Soon page for at least two weeks before release, and reviews the page and the build first",
            "  (Valve says 1 to 5 days each). Decide in P11; the game does not change.",
            "- **Paid assets.** P6 may need bought asset packs. Nothing is purchased without your approval.",
            "",
            "## Risks", "",
            "- **The look is the biggest unknown.** Systems are quick to build in grey boxes; a grounded, grim look",
            "  that holds up is not. That is why P6 is a decision gate on one building before two more are built.",
            "- **Crew adds scope.** Crew members are paid abilities, not characters who walk around, to keep it buildable.",
            "- **Fun is not testable by a bot.** Automated tests prove the rules work. Only your test gates prove it is a game.",
            "",
            "## Changing the roadmap", "",
            "Edit `Tools/roadmap/phases.py`, then run `python Tools/roadmap/build.py`. Do not edit the figures or the",
            "text between the roadmap markers in this file by hand.",
            ""]
    return "\n".join(out)


def issue_body(p):
    link = f"https://github.com/jaymedevroey/dry-run#{p['id'].lower()}-{slug(p['title'])}"
    box = "x" if p["status"] == "done" else " "
    out = [f"Phase {p['id']} of the [roadmap]({link}).", "", "## Build", ""]
    out += [f"- [{box}] {line}" for line in p["build"]]
    out += ["", "## Test gate", "", f"**You test:** {p['test']}", "", f"**Done when:** {p['done']}", ""]
    if p["you"]:
        out += ["## Yours", ""] + [f"- [ ] {line}" for line in p["you"]] + [""]
    if p.get("gate"):
        out += ["**Decision gate.** Nothing after this phase starts until Jayme says go.", ""]
    return "\n".join(out)


def slug(title):
    keep = "".join(ch if ch.isalnum() or ch in " -" else "" for ch in title.lower())
    return keep.replace(" ", "-")


def main():
    path = os.path.join(os.path.dirname(__file__), "issues.txt")
    if os.path.exists(path):
        for line in open(path, encoding="utf-8"):
            if "=" in line:
                key, value = line.strip().split("=", 1)
                ISSUES[key] = value
    os.makedirs(OUT, exist_ok=True)
    for name, content in (("roadmap.svg", roadmap()), ("loop.svg", loop()), ("systems.svg", systems())):
        with open(os.path.join(OUT, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(content)
    start, end = "<!-- roadmap:start -->", "<!-- roadmap:end -->"
    readme = open("README.md", encoding="utf-8").read()
    head, rest = readme.split(start, 1)
    tail = rest.split(end, 1)[1]
    with open("README.md", "w", encoding="utf-8", newline="\n") as f:
        f.write(head + start + "\n" + markdown() + end + tail)
    os.makedirs("Builds/roadmap-issues", exist_ok=True)
    for p in PHASES:
        with open(f"Builds/roadmap-issues/{p['id']}.md", "w", encoding="utf-8", newline="\n") as f:
            f.write(issue_body(p))
    print("wrote 3 figures and the README roadmap")


if __name__ == "__main__":
    main()
