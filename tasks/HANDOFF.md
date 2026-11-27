# Handoff

For a session that starts cold on this project, also a scheduled one. Keep this file true: update it at every state
change, together with the README. Last update: 27-11-2026 15:20 (Europe/Brussels, the PC clock).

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
- Art is made in Blender by script, in whole batches, through the review loop of `docs/ART_PIPELINE.md` 4: builder agent,
  then a separate reviewer agent, then Jayme sees the pictures and the verdict. No downloaded assets.
- Never enter credentials. No purchases, downloads from the internet or paid generation without his yes: write the
  question under section 5 and go on with other work. No force pushes.

## 3. State

| | |
| --- | --- |
| Released | v0.4.1 (M4 gate build, prepared run verified), 298 of 298 PlayMode on `main`. M1 to M4 at gate, reviews deferred by Jayme |
| Measured at the M4 gate | GDD 13.14: best blind run 2.7% of the take with everything live; all five alarm probes get away, four with loot; prepared route A played from the day visit to a clean getaway with the full 55,000, guard, cameras, panel and police live (`PreparedRunTests`, #148, PR #151) |
| Open from M4 | Routes B and C not played live from the day visit (TDD 10). #43 CI needs Jayme's secrets. Two rule changes from #148 wait for his sign-off (section 5) |
| Order | M6 Vertical Slice now, then M5 (Jayme, 26-11-2026). L1, the jeweller, is the tutorial level |
| M6 integration branch | `feature/M6-slice`, checked out in `dry-run-wt\m6-slice` (the integrator's worktree: merges, level rebuild, full suite). It holds `main` with v0.4.1's game code, the design and contract (PR #150), the shared hooks (PR #152) and all six wave 1 packages, each measured on the rebuilt level after its merge: ui (PR #155) 328 of 330, the two red are the rebuild order defect; materials (PR #156) 341 of 341; lighting (PR #158) 348 of 351; the lighting integration (PR #159) and the determinism fix (PR #160): 357 of 357 twice at 721ec8f; audio (PR #153) 366 of 366 at 400ffde; feedback (PR #154) 378 of 379 at 2efea3f, one skipped (`FeedbackTests.Capture_Feedback_States`, explicit, run by name); tutorial (PR #157) 392 of 394 at 9ba9870, one red (`AudioTests.Master_Volume_Follows_The_Option` caught the new "Guidance: off" log with `LogAssert.NoUnexpectedReceived` in an empty world), fixed in 4c30269 (Guidance is silent when the scene has no Level): 393 of 394, 0 failed, 1 skipped, guard laps identical to every run since #160. The rebuilt scene is committed with the integration commit 89b1a41 (26-11 14:00). Wave 1 is complete and green. Per-merge results: `dry-run-wt\m6-slice\Builds\integ\summary.txt` and the folder per merge beside it (not in git) |
| M6 design | `docs/ART_BIBLE.md`, `docs/UI_STYLE_GUIDE.md`, `docs/TUTORIAL_L1.md`, GDD 14, TDD 8e (contract: packages, file ownership, hot files, interfaces, merge order), briefs `docs/briefs/M6-*.md`. All on `feature/M6-slice`, not yet on `main` |
| M6 art (Blender) | Branch `feature/M6-art-blender`, worktree `dry-run-wt\art`: pipeline `Tools/blender/`, batch scripts `Art/Blender/<Batch>/`, exports `Art/Export/<Batch>/` (Git LFS), rules and batch list `docs/ART_PIPELINE.md`. Nothing under `Assets/` yet. Review loop (Jayme, 26-11-2026): a builder agent builds a whole batch, a separate reviewer agent that has read the whole art bible judges it from the renders and metrics and writes `docs/art-review/<Batch>.md`, at most two rework rounds, and after every review Jayme is shown the pictures and the verdict in the chat; no batches of single small objects. Batch 01 showroom fit-out (12 models): round 1 rework, round 2 approved at 2f03ad6. Renders: `dry-run-wt\art\Builds\art-review\<Batch>\round<N>\` (not in git). The FBX import into Unity is untested. Jayme, 26-11-2026: the models must cover everything the tutorial heist shows, not only the building. Add to the batch list in `docs/ART_PIPELINE.md` when the next builder starts: tools and gear of GDD 8 (lock pick, crowbar, drill, glass cutter, key cards, loot bag, torch), vehicles of GDD 13.5 (patrol car, police van, getaway van), and characters (night guard, day guard, staff, customers, officers, keyholder), the last together with animation, which he placed later. The alarm devices are already batch 4. The GDD has no weapons; whether he wants any was asked in the chat |
| Art in the level | Batch 01 is in the game: PR #161 (`feature/M6-art-import`) merged into `feature/M6-slice`, scene rebuilt and committed at caf4ef1, 400 PlayMode: 399 passed, 0 failed, 1 explicit skipped; guard laps and NavMesh fingerprint as 89b1a41. New: `Editor/ArtImport.cs`, `Editor/ModelPass.cs` (the table from builder piece to model: later batches add rows), `Editor/ArtSnapshots.cs`, `ArtImportTests`. Seen in the snapshots and open: the Unity veneer material's wavy grain, stainless parts reading black outdoors (nothing to reflect: no sky), white thick brick mortar. Batch 02 doors: round 1 rework (`docs/art-review/Batch02_Doors.md` on the art branch) |
| In flight (26-11 23:05) | Jayme works from an interactive chat session (01QMf1Pad), which holds `Builds\session.lock`. An Opus limit error stopped the doors agent mid-work at about 20:30 on 26-11; the agents started at 23:00 run on the chat's own model; Opus answered again at 23:40. Running: (1) doors-level in `dry-run-wt\m6-doors` (`feature/M6-doors-level`, head b15ff0a pushed, no PR yet): the doors are in the level, 402 of 407 PlayMode, the four red tests are all `PreparedRunTests` (route A no longer fits the corrected one-way doors: "no gap in the sweep of Camera Showroom", "no lap leaves time for the cash box and the back door"); the agent finds the root cause and fixes the route planning or the door handling, never the test. (2) the round 2 review of the tools batch in `dry-run-wt\art-tools` (`feature/M6-art-tools`, head 567f9c6; round 1 rework, review in `docs/art-review/Batch08_ToolsGear.md`). Stopped, waiting for Jayme: the firearms batch in `dry-run-wt\art-weapons` (`feature/M6-art-weapons`, head 6f51389): round 1 rework, round 2 rebuilt only pistol, revolver and shotgun and they still read as blockouts; scripted modelling is judged not good enough for weapons, and he was offered an AI-generated base model (his Higgsfield account, costs credits, needs his yes) or hand modelling. Batch branches `feature/M6-art-tools` and `feature/M6-art-weapons` are not yet merged into `feature/M6-art-blender` |

A worktree with changes, no open PR and nothing working (section 1) means its agent died with its session: start a new
Opus agent on the same worktree from the same brief, telling it to keep what compiles. Agents push work in progress to
their branch, so look at `git log origin/<branch>` first.

The scene `Assets/_Project/Scenes/Jeweller.unity` is tracked and generated. Packages never commit it; the integrator
rebuilds the level after every merge and commits the scene with the integration commit. A checkout that was not
rebuilt after a builder change fails `PreparedRunTests` (seen on 26-11): rebuild before believing a red suite.
The full PlayMode suite takes about 2.5 minutes.

## 4. Next steps

1. Done 26-11 14:00: M6 wave 1 (TDD 8e.1, 8e.9), all six merged into `feature/M6-slice` and green on the rebuilt level
   (393 of 394, 1 explicit skip, at 89b1a41; section 3). Kept for the record and for the next wave's merges:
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
2. Next: M6 wave 2: `docs/briefs/M6-perf.md` (M6.10) on the merged six, branched from `feature/M6-slice` at 89b1a41 or later. Do not change Windows settings for the GPU proxy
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
| Front door (decided 26-11-2026) | Jayme: glazed. A gameplay ticket after the doors package is merged (level data: the front leaf lets sight through per `Sight.ThroughGlassMask`, glass entry by the cutter or by force, guard and police sight lines, `PreparedRunTests` and the blind-run cap re-measured) plus a glazed front leaf model, built with the shopfront glazing in the architecture batch |
| Decisions of 26-11-2026, 23:40 | Firearms: test an AI-generated 3D base model (his Higgsfield account, credits) on one pistol, refitted in Blender to the scripted pistol's dimensions, parts and mounts; he compares it with the scripted one. The 2-hourly scheduled task is not to be recreated: work runs only from the chat. His Opus limit was not exhausted after all (an Opus agent answered at 23:40): new agents run on Opus again as he asked |
| AI pistol test (in flight, 26-11 23:55) | Base mesh generated (Tripo text-to-3D on his Higgsfield account, 12.5 credits; 257.5 left; a second model refused the prompt, no charge): `dry-run-wt\art-weapons\Builds\higgsfield\pistol_tripo.glb` (not in git, 65 MB, one fused mesh of 1.9 M triangles, 4K textures), fitted renders in `Builds\higgsfield\pistol_tripo\`. Shown to Jayme next to the scripted round 2 pistol: far better looking, but not game-ready. An Opus agent now makes it game-ready on `feature/M6-art-weapons` (separate moving parts, mount points, game mesh with baked textures, the round 2 view set in `Builds\art-review\BatchW1_Firearms\round3_ai`); when it reports, an art reviewer judges it and Jayme decides the method for all firearms |
| State 27-11 00:05 (newer than the in-flight row above it in time) | Doors: PR #163 merged into `feature/M6-slice` (`5240237`); the doors agent had 407 total, 406 passed, 1 explicit skip twice on its branch; integration cycle `m10-doors` (rebuild + full suite) is running in `dry-run-wt\m6-slice`, result in `Builds\integ\m10-doors\done.txt`; after green the integrator commits the rebuilt scene and refreshes `dry-run-wt\view`. Findings to ticket: route A has about 4 s slack, office door opens into the corridor (GDD 14.9 #31), recovery probe 3 now ends empty (cause not measured), security leaves read too dark by day. Tools: batch 08 round 3 fixes done (`4a35d82`), shown to Jayme, merged into `feature/M6-art-blender` (`5f7c406`); not yet imported into Unity (new slots `Rubber_Smooth`, `Zip_Coil`, wear alpha no shader reads; `docs/ART_PIPELINE.md` batch 8 row and material table not updated). Loot bag: rebuilt as its own batch `Batch08b_LootBag` by an Opus agent (cloth simulation), worktree `dry-run-wt\art-bag`, branch `feature/M6-art-bag`; a reviewer round follows. Next for the integrator: tools import package into Unity once the cycle has released the lock |
| State 27-11 15:20 (newest) | Tools import: PR #164 merged into `feature/M6-slice`; cycle `m11-tools` had one red (`LightingTests.Exposure_Is_Keyed_Per_Phase`, Day Stairwell 0.1191 under the 0.12 floor: the batch 02 security doors darkened corridor and stairwell); integrator fix in `JewellerBuilder` (corridor fittings 1.75 to 2.0, stairwell 2.6 to 3.1); cycle `m12-stair-light` green, 411 total, 410 passed, 0 failed, 1 explicit skip, laps as `5bdb115`; scene committed, `dry-run-wt\view` refreshed. Jayme (27-11, 14:59): more agents are allowed when it is more efficient. Five Opus agents in flight, each with a progress file in its worktree's `Builds\`: AI pistol (`art-weapons`; Jayme saw the intermediate renders at 14:57 and found dents and melted detail: the agent was told to add a hard-surface clean-up pass, a before and after sheet, and the share of AI surface left); loot bag 08b (`art-bag`); batch 04 security and fittings (`art-b04`, `feature/M6-art-b04-security`, `b04-progress.txt`); batch 05 safe and loot (`art-b05`, `feature/M6-art-b05-safe-loot`, `b05-progress.txt`); gear at runtime (`m6-art-import`, `feature/M6-gear-runtime`, PR to `feature/M6-slice`, `gear-runtime-progress.txt`: drill on the safe, cutter on the pane, bag in the world; visual only). Art batch branches start from `feature/M6-slice` (it holds `feature/M6-art-blender` plus the import's changes to `Tools/blender/drylib`). Queue when a slot frees: batch 03 back of house, batch 06 architecture with the glazed front door, batch 07 exterior. Held for Jayme's decision after the pistol test: vehicles (batch 09) and the other firearms. `ArtSnapshots` `art_*` day views still switch phase in one session (steel may read dark): ticket |
| State 27-11 13:55 (newest; supersedes the rows above where they differ) | Jayme's usage limit ran out shortly after 00:05 and killed the agents. New chat session (01QMf1PaN) holds `Builds\session.lock`. Doors: cycle `m10-doors` green, 407 total, 406 passed, 0 failed, 1 explicit skip; rebuilt scene committed on `feature/M6-slice` at `5bdb115`; `dry-run-wt\view` refreshed to it. Three Opus agents restarted at 13:50, each pushing work in progress and keeping a progress file in its worktree's `Builds\`: (1) AI pistol game-ready in `dry-run-wt\art-weapons` (`feature/M6-art-weapons`, `Builds\ai-pistol-progress.txt`, views to `Builds\art-review\BatchW1_Firearms\round3_ai`, method note `Art/Blender/BatchW1_Firearms/AI_METHOD.md`); (2) loot bag `Batch08b_LootBag` by cloth simulation in `dry-run-wt\art-bag` (`feature/M6-art-bag`, `Builds\bag-progress.txt`); (3) tools import into Unity in `dry-run-wt\m6-art-import` on a new branch `feature/M6-tools-import` (PR to `feature/M6-slice`, `Builds\tools-import-progress.txt`). After (1) and (2): a separate reviewer agent each, then Jayme sees pictures and verdict; after (1) he decides the method for all firearms. After (3): merge, integration cycle, scene commit. Still to ticket from the doors package: route A has about 4 s slack, office door opens into the corridor (GDD 14.9 #31), recovery probe 3 ends empty, security leaves too dark by day |
| Weapons (decided 26-11-2026) | Jayme: add weapons with modifications and plan the whole system in. Milestone M12 Weapons and Force (M7 is L2): GDD 15, TDD 8f, briefs `docs/briefs/M12-*.md`, art batches `docs/briefs/M7-art-batches.md` (W1 to W7), all in PR #162 (`feature/M7-weapons-design` into `feature/M6-slice`, head 2b69034, not merged); roadmap on `main` at 311b498: 22 tickets, 28.25 d, no GitHub issues yet. Decided by Jayme the same day (GDD 15.19 J1 to J10): hostages in, melee and knock-outs in, visible blood in, guards armed from L2 and not in L1; anyone who sees a person lying reacts, a knock-out is temporary, guards are checked on a radio net or a lone-worker device and a missed check is known without a witness. His silence on the rest left the recommendations standing (anyone can be shot and a death fails the night, armed police can kill an armed player, 18 rating). Not started: the integration branch `feature/M12-arms`, any code. The firearms art batch W1 is in flight |
| Level door data (tickets to open, from the batch 02 review) | Hinge roots 10 mm into the opening (a 50 mm leaf on a pivot 20 mm from the jamb cuts 5 mm into the reveal, the front door too); `swingAway` off on doors with stops, direction from the door schedule; `SecurityPass` maglock and contact boxes and the keypad light moved to the art positions; the staff room door clashes with the open back door; GDD 13.3 names the wrong side for the back door keypad. One level package after batch 02 is approved; it changes gameplay data, so `PreparedRunTests` and the fingerprint are re-measured |
| M6 art source (decided, nothing to wait for) | Jayme, 26-11-2026: no downloaded assets, free or paid. The game's own assets are made in Blender (5.2 is installed under `C:\Program Files\Blender Foundation`). Animation and audio assets come later, by his word. The outside-file lists in `docs/briefs/M6-art-parked.md` 2 and `docs/ART_BIBLE.md` 9.1 are rejected. Until the Blender assets exist, art and audio stay in-repo placeholders |
| GDD 13.13 #16 and #17 | Two rules changed in #148 because no prepared route could be played clean without them: the night guard no longer opens an exterior (alarmed) door on his round, only in a chase; every L1 piece is an eighth of a bag, so the full take is one bag. Built on unless he objects |
| GDD 14.9 | Twenty-seven M6 look, UI, audio, tutorial and tech decisions with the rejected alternative, built on unless he objects. Among them: fonts Inter and Roboto Mono copied from the Unity install; the plan board as an architect's print; the awareness bar replaced by directional indicators; Oskar, the fence, speaks the tutorial guidance as text |
| GDD 13.13 #1 to #15 | Fifteen M4 design decisions, built on unless he objects |
| Min spec | The 60 fps gate can only be measured on this PC (RTX 4090, i7-13700K) through proxies. A GTX 1060 class machine, or his word that the proxy is enough |
| CI (#43) | Workflow is on the branch and passes with a notice. Needs UNITY_LICENSE, UNITY_EMAIL, UNITY_PASSWORD as repository secrets; this PC has no `.ulf` at `C:\ProgramData\Unity\Unity_lic.ulf` |
| Projects board | `gh auth refresh -h github.com -s project`, or drop the board |
