# Handoff

For a session that starts cold on this project, also a scheduled one. Keep this file true: update it at every state
change, together with the README. Last update: 26-11-2026 05:55 (Europe/Brussels).

## 1. Is someone working? Check before touching anything

Another session is working when ANY of these holds. Then stop: do nothing, change nothing.

| Check (PowerShell on the PC) | Working when |
| --- | --- |
| `Get-Process Unity,DryRun -ErrorAction SilentlyContinue` whose path or command line is under `dry-run` or `dry-run-wt`, excluding `dry-run-wt\view` | Any such process |
| Newest write time of files under `C:\Users\jayme\source\repos\dry-run` and `dry-run-wt`, excluding `Library`, `Temp`, `Logs`, `obj`, `.git`, `dry-run-wt\view` | Younger than 30 minutes |
| `C:\Users\jayme\source\repos\dry-run\Builds\session.lock` (one line: ISO time, what is being done) | Younger than 30 minutes |

When you take over, write `Builds\session.lock` first and rewrite it at every state change and before every wait.
`dry-run-wt\view` is a copy Jayme may have open in the Unity editor to look around: never count it, never touch it
while a Unity process has it open; remove the worktree when no process uses it.

## 2. Working agreement (short; CLAUDE.md and tasks/lessons.md have the rest)

- Jayme writes Dutch; answer him in Dutch. Everything in the repo is English.
- Work as a professional game developer. Decide by the fiction (lesson 17), list decisions for him, keep building.
- Work packages run as Opus subagents, each in its own worktree under `dry-run-wt`, from a brief, per
  `Tools/ci/AGENT_PLAYBOOK.md`. Design and contract first, then parallel packages, then a QA wave.
- Unity and built players only through `Tools\ci\unity.ps1` (hidden desktop). He is often using the PC.
- README on `main` is the status board: regenerate (`python Tools/roadmap/build.py`) and push at every state change.
- Do not ask him to test, and no questions about look or feel before the slice is done (lessons 9, 19, 20).
- Never enter credentials. No purchases, downloads from the internet or paid generation without his yes: write the
  question under section 5 and go on with other work. No force pushes.

## 3. State

| | |
| --- | --- |
| Released | v0.4.0 (M4 gate build), 294 of 294 PlayMode. M1 to M4 at gate, reviews deferred by Jayme |
| Measured at the M4 gate | GDD 13.14: best blind run 2.7% of the take with everything live; all five alarm probes get away, three with loot |
| Open from M4 | #148 prepared run with guard and cameras live (never played; lifting the guard's card while he walks may be too hard). #130 stays open until #148 is done. #43 CI needs Jayme's secrets |
| Order | M6 Vertical Slice next, then M5 (Jayme, 26-11-2026). L1, the jeweller, is the tutorial level |
| In flight (26-11 05:55) | Two Opus agents, restarted by the 05:49 scheduled session after the earlier session died with both worktrees untouched: #148 in `dry-run-wt\prepared` (branch `feature/M4.16-prepared-run`, PR to `main`, brief `docs/briefs/M4-prepared.md` in the worktree), and the M6 design in `dry-run-wt\m6-contract` (branch `feature/M6-contract`, PR to `feature/M6-slice`, brief `docs/briefs/M6-design.md` in the worktree). Both push work in progress to their branches. Check `Builds\session.lock` and the open pull requests |

A worktree with changes, no open PR and nothing working (section 1) means its agent died with its session: start a new
Opus agent on the same worktree from the same brief, telling it to keep what compiles.

## 4. Next steps

1. #148: an Opus QA agent builds a bot that plays one prepared route (A or C first) from the day visit through the
   plan board to a clean getaway with the full take, guard and cameras live, using only scouted intel (rota route,
   camera sweeps, codes). If no route can be played clean, that is a design finding for L1 as the tutorial level:
   report the blocker (the card lift, the strong-room camera over the safe) and fix by the fiction where GDD 13 is
   clear. Close #130 and #148 when it passes; tag v0.4.1 if the game changed.
2. M6 Vertical Slice, in parallel with step 1 (README has the tickets; #146 is L1 as the tutorial heist). An Opus
   design agent first: art bible, UI style guide, contract, briefs under `docs/briefs/M6-*.md`. Start with what needs
   nothing from outside the repo: UI Toolkit screens replacing IMGUI (M6.08), lighting and post (M6.04), feedback
   (M6.09), performance (M6.10), the tutorial design (#146). Art that needs files from outside waits for section 5.
3. M5 Meta Loop after the slice.

For a gate build: `bundleVersion`; full suite green on the rebuilt level; `BuildScript.BuildWindows`; `-smoke` capture
and look at the frames; zip `Builds\Windows` without the `DoNotShip` folder; plan.py (status `gate`, note,
`LATEST_BUILD`); PR to `main`, merge; `gh release create vX.Y.Z --prerelease` with the zip; close the milestone's
feature issues, comment on its gate issue; remove worktrees and merged branches.

## 5. Waiting for Jayme (none of these blocks the next steps)

| Item | What he has to do or decide |
| --- | --- |
| M6 art source | Proposed to him on 26-11-2026: CC0 material from Poly Haven, ambientCG, Kenney and Quaternius plus what is built in Unity, nothing paid. Waiting for his yes; nothing is downloaded or bought before it |
| GDD 13.13 | Fifteen M4 design decisions, built on unless he objects |
| CI (#43) | Workflow is on the branch and passes with a notice. Needs UNITY_LICENSE, UNITY_EMAIL, UNITY_PASSWORD as repository secrets; this PC has no `.ulf` at `C:\ProgramData\Unity\Unity_lic.ulf` |
| Projects board | `gh auth refresh -h github.com -s project`, or drop the board |
