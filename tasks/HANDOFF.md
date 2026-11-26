# Handoff

For a session that starts cold on this project, also a scheduled one. Keep this file true: update it at every state
change, together with the README. Last update: 26-11-2026 13:35 (Europe/Brussels, the PC clock).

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
| Released | v0.4.1 (M4 gate build, prepared run verified), 298 of 298 PlayMode on `main`. M1 to M4 at gate, reviews deferred by Jayme |
| Measured at the M4 gate | GDD 13.14: best blind run 2.7% of the take with everything live; all five alarm probes get away, four with loot; prepared route A played from the day visit to a clean getaway with the full 55,000, guard, cameras, panel and police live (`PreparedRunTests`, #148, PR #151) |
| Open from M4 | Routes B and C not played live from the day visit (TDD 10). #43 CI needs Jayme's secrets. Two rule changes from #148 wait for his sign-off (section 5) |
| Order | M6 Vertical Slice now, then M5 (Jayme, 26-11-2026). L1, the jeweller, is the tutorial level |
| M6 integration branch | `feature/M6-slice`, checked out in `dry-run-wt\m6-slice` (the integrator's worktree: merges, level rebuild, full suite). It holds `main` with v0.4.1's game code, the design and contract (PR #150), the shared hooks (PR #152) and three wave 1 packages, each measured on the rebuilt level after its merge: ui (PR #155) 328 of 330, the two red are the rebuild order defect; materials (PR #156) 341 of 341; lighting (PR #158) 348 of 351; then the lighting integration (PR #159) and the determinism fix (PR #160): 357 of 357 on two consecutive rebuilds at 721ec8f with identical guard laps (26-11 13:30). Green; the rebuilt scene stays uncommitted in the worktree until the six are in. Per-merge results: `dry-run-wt\m6-slice\Builds\integ\summary.txt` and the folder per merge beside it (not in git) |
| M6 design | `docs/ART_BIBLE.md`, `docs/UI_STYLE_GUIDE.md`, `docs/TUTORIAL_L1.md`, GDD 14, TDD 8e (contract: packages, file ownership, hot files, interfaces, merge order), briefs `docs/briefs/M6-*.md`. All on `feature/M6-slice`, not yet on `main` |
| In flight (26-11 13:35) | Jayme stopped scheduled run 01QMf1Pc at 13:30 and works from an interactive chat session, which holds `Builds\session.lock`. One Opus agent started from that chat as integrator in `dry-run-wt\m6-slice`: it merges audio #153, feedback #154 and tutorial #157 in the contract order by the procedure of next steps 1 |

A worktree with changes, no open PR and nothing working (section 1) means its agent died with its session: start a new
Opus agent on the same worktree from the same brief, telling it to keep what compiles. Agents push work in progress to
their branch, so look at `git log origin/<branch>` first.

The scene `Assets/_Project/Scenes/Jeweller.unity` is tracked and generated. Packages never commit it; the integrator
rebuilds the level after every merge and commits the scene with the integration commit. A checkout that was not
rebuilt after a builder change fails `PreparedRunTests` (seen on 26-11): rebuild before believing a red suite.
The full PlayMode suite takes about 2.5 minutes.

## 4. Next steps

1. M6 wave 1 (TDD 8e.1, 8e.9). Merged into `feature/M6-slice`: ui, materials, lighting. Steps a and b are done
   (PR #159, PR #160; 357 of 357 twice on 26-11 13:30): continue at audio #153. The branch must be green
   before the next package goes in (lesson 13), so first:
   a. the lighting integration PR from `feature/M6-lighting-integration`: `LightingTests.Exposure_Is_Keyed_Per_Phase`
      (the lights were keyed on greybox, the art materials are darker) and the beam cone material failing
      `MaterialTests.Art_Materials_Are_Srp_Batcher_Compatible` and `No_Greybox_Material_In_Shot`;
   b. the determinism PR from `feature/M6-determinism`: the guard's lap moves by frames with the scene's file ids
      and the prepared route has no margin, so `PreparedRunTests` is red on about one rebuild in four.
   Then audio #153, feedback #154, tutorial #157, in that order. Per merge: `gh pr merge <n> --merge`, pull in
   `dry-run-wt\m6-slice` (first `git checkout -- Assets/_Project/UI/Fonts`, the font atlas is rewritten by every run),
   `Tools\ci\compile-check.ps1`, rebuild the level, full suite (`Builds\integ\cycle.ps1 -Tag <name>` there does both
   and appends to `Builds\integ\summary.txt`; it is not in git, the playbook has the commands). Fix or send back
   before the next merge. A package whose PR conflicts rebases on `feature/M6-slice` first (send its agent back or
   start a new one on the same worktree). Commit the rebuilt scene on `feature/M6-slice` when the six are in and
   green.
2. M6 wave 2: `docs/briefs/M6-perf.md` (M6.10) on the merged six. Do not change Windows settings for the GPU proxy
   (the per-app graphics preference of TDD 8e.8): use a command line switch if the player honours one, otherwise
   record the GPU side as not measured on min-spec class hardware.
3. M6 wave 3: `docs/briefs/M6-qa.md` (M6.11): slice suite, footage, gate build preparation. Look at snapshots and
   smoke frames yourself before calling anything done (lesson 5). The slice is not at gate while art and audio are
   in-repo placeholders: say so plainly (lesson 2, rule 5).
4. Art: Jayme said no to outside assets on 26-11-2026 (section 5). The game's own assets are made in Blender; the
   pipeline and its packages are designed with him first. Superseded, kept for its acceptance checks:
   `docs/briefs/M6-art-parked.md`.
5. Routes B and C played live from the day visit (TDD 10), then M5 Meta Loop after the slice.

For a gate build: `bundleVersion`; full suite green on the rebuilt level; `BuildScript.BuildWindows`; `-smoke` capture
and look at the frames; zip `Builds\Windows` without the `DoNotShip` folder; plan.py (status `gate`, note,
`LATEST_BUILD`); PR to `main`, merge; `gh release create vX.Y.Z --prerelease` with the zip; close the milestone's
feature issues, comment on its gate issue; remove worktrees and merged branches.

## 5. Waiting for Jayme (none of these blocks the next steps)

| Item | What he has to do or decide |
| --- | --- |
| M6 art source (decided, nothing to wait for) | Jayme, 26-11-2026: no downloaded assets, free or paid. The game's own assets are made in Blender (5.2 is installed under `C:\Program Files\Blender Foundation`). Animation and audio assets come later, by his word. The outside-file lists in `docs/briefs/M6-art-parked.md` 2 and `docs/ART_BIBLE.md` 9.1 are rejected. Until the Blender assets exist, art and audio stay in-repo placeholders |
| GDD 13.13 #16 and #17 | Two rules changed in #148 because no prepared route could be played clean without them: the night guard no longer opens an exterior (alarmed) door on his round, only in a chase; every L1 piece is an eighth of a bag, so the full take is one bag. Built on unless he objects |
| GDD 14.9 | Twenty-seven M6 look, UI, audio, tutorial and tech decisions with the rejected alternative, built on unless he objects. Among them: fonts Inter and Roboto Mono copied from the Unity install; the plan board as an architect's print; the awareness bar replaced by directional indicators; Oskar, the fence, speaks the tutorial guidance as text |
| GDD 13.13 #1 to #15 | Fifteen M4 design decisions, built on unless he objects |
| Min spec | The 60 fps gate can only be measured on this PC (RTX 4090, i7-13700K) through proxies. A GTX 1060 class machine, or his word that the proxy is enough |
| CI (#43) | Workflow is on the branch and passes with a notice. Needs UNITY_LICENSE, UNITY_EMAIL, UNITY_PASSWORD as repository secrets; this PC has no `.ulf` at `C:\ProgramData\Unity\Unity_lic.ulf` |
| Projects board | `gh auth refresh -h github.com -s project`, or drop the board |
