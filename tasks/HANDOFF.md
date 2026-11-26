# Handoff

For a session that starts cold on this project, also a scheduled one. Keep this file true: update it at every state
change, together with the README. Last update: 26-11-2026 02:55 (Europe/Brussels).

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
| Released | v0.3.0 (M3 gate build). M1, M2, M3 at gate, reviews deferred by Jayme |
| In progress | M4 Escalation and Failure on `feature/M4-escalation`: design (GDD 13), contract and all five packages merged (#140 to #145). 257 of 263 PlayMode at the last full run |
| In flight | QA wave: Opus agent in `dry-run-wt\qa`, branch `feature/M4-qa`, brief `docs/briefs/M4-qa.md`. It fixes the six failing glass and hiding tests, then M4.09, M4.12, M4.13. Its PR targets `feature/M4-escalation` |
| Order after M4 | M6 Vertical Slice next, then M5 (Jayme, 26-11-2026). L1, the jeweller, is the tutorial level |

If the QA worktree has changes, no PR is open and nothing is working (section 1), the agent died with its session:
start a new Opus agent on the same worktree from the same brief, telling it to keep what compiles.

## 4. Next steps

1. Merge the QA PR into `feature/M4-escalation`. Rebuild the level, run the full suite on the branch. Fix what fails.
2. Read the QA report's measured tables. Blind run over 25% of the take, or a prepared route short of the full take:
   that is a design finding; fix level data or a rule only where GDD 13 is clear, otherwise section 5.
3. M4 gate build v0.4.0: `bundleVersion` 0.4.0; full suite green; `BuildScript.BuildWindows`; `-smoke` capture and
   look at the frames; zip `Builds\Windows` without the `DoNotShip` folder; plan.py (M4 `gate`, note, `LATEST_BUILD`);
   PR to `main`, merge; `gh release create v0.4.0 --prerelease` with the zip; close #53 to #61, #128 to #131, #137,
   #138; comment on gate issue #5; remove worktrees and merged branches. Add to GDD section 11 that L1 is the
   tutorial level, and to TDD section 10 that the plan board's look was rejected as a placeholder.
4. M6 Vertical Slice (README has the tickets; #146 is L1 as the tutorial heist). Same process: an Opus design agent
   writes the art bible, the UI style guide, the contract and the briefs first. Start with what needs nothing from
   outside the repo: UI Toolkit screens replacing IMGUI (M6.08), lighting and post (M6.04), feedback (M6.09),
   performance (M6.10), the tutorial design (#146). Anything that needs assets from outside goes to section 5 first.
5. M5 Meta Loop after the slice.

## 5. Waiting for Jayme (none of these blocks M4)

| Item | What he has to do or decide |
| --- | --- |
| M6 art source | How the slice gets its art: built in-engine from primitives and shaders only, free asset packs he approves for download, or paid packs or generation credits. Nothing is downloaded or bought before he answers |
| GDD 13.13 | Twelve M4 design defaults, built on unless he objects |
| CI (#43) | Workflow is on the branch and passes with a notice. Needs UNITY_LICENSE, UNITY_EMAIL, UNITY_PASSWORD as repository secrets; this PC has no `.ulf` at `C:\ProgramData\Unity\Unity_lic.ulf` |
| Projects board | `gh auth refresh -h github.com -s project`, or drop the board |
