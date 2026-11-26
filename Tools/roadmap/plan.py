"""Production plan for Dry Run. Single source of truth: edit here, then run build.py.

Milestone status: done (gate signed off), gate (built, awaiting sign-off), wip (in progress), next, planned.

Feature tuple: (discipline, title, ideal days, acceptance criterion)
Disciplines: DES design, ENG gameplay/engine code, AI, LD level design, ART, AUD audio, UI, QA, OPS build/release
"""

STAGES = [("PRE", "PRE-PRODUCTION"), ("PROD", "PRODUCTION"), ("POST", "POST-PRODUCTION")]
DISCIPLINES = ["DES", "ENG", "AI", "LD", "ART", "AUD", "UI", "QA", "OPS"]

MILESTONES = [
    dict(id="M0", name="Tech Prototype", stage="PRE", status="done", gate="",
         exit="12/12 PlayMode green; every room reachable through all 4 entrances",
         features=[
             ("ENG", "Project scaffold: Unity 6000.4 URP, asmdefs, Git LFS", 0.5, "Clean batch-mode import"),
             ("ENG", "First-person controller: CharacterController, crouch, input abstraction", 0.5, "Speed, crouch-clearance, look-clamp tests"),
             ("ENG", "Interaction: camera raycast interactor, IInteractable", 0.25, "Prompt and use through InputFrame"),
             ("ENG", "Doors and traversal links: ladder, hatch, window", 0.5, "Both directions; no close on occupant"),
             ("LD", "L1 Jeweller blockout: data-driven builder, NavMesh bake, layout audit", 1.0, "Audit empty; 12 rooms on mesh"),
             ("QA", "PlayMode harness: input-driven bot, reachability suite", 0.75, "4 entrance tours assert door state"),
             ("OPS", "Batch commands: build level, run tests, capture snapshots", 0.25, "Headless, exit code 0"),
         ]),
    dict(id="M1", name="First Playable", stage="PRE", status="gate", gate="FIRST PLAYABLE",
         note="Gate deferred by Jayme on 25-11-2026; reviewed together with the M2 gate.",
         exit="Core loop completable 2+ ways on L1; every failure attributable to player error",
         features=[
             ("AI", "Perception: view cone, LOS raycasts, suspicion accumulator", 0.5, "Detect in cone; blocked by occluders"),
             ("AI", "Hearing: noise events with occlusion attenuation", 0.25, "Sprint draws guard; crouch silent"),
             ("AI", "Guard FSM: Patrol, Investigate, RestorePower, Chase on NavMeshAgent; door use", 1.0, "Full patrol lap; doors closed behind"),
             ("ENG", "Security cameras: sweep, cone, shared perception model", 0.25, "Alarm inside cone only"),
             ("ENG", "Heist state machine: Stealth, Alarm, Ended; police timer", 0.25, "Timer expiry fails the run"),
             ("DES", "Objectives: loot pickups with value, extraction zone", 0.25, "Take sums; extraction ends run"),
             ("ENG", "Power grid v0: fuse box disables cameras, spawns AI repair task", 0.25, "Cameras blind; guard restores"),
             ("LD", "L1 encounter pass: patrol route, camera coverage, loot placement", 0.25, "Route on mesh; no unavoidable cone"),
             ("ART", "Greybox night lighting: shadowed spot cones, readable silhouettes", 0.25, "Cone equals visible beam"),
             ("UI", "Debug HUD: awareness meter, alarm timer, take, end screen", 0.25, "All states visible"),
             ("QA", "AI and heist PlayMode suite", 0.5, "Perception, hearing, power, win, lose"),
             ("OPS", "Gate build: tagged Windows player as a GitHub release", 0.25, "v0.1.0 runs on a clean machine"),
         ]),
    dict(id="M2", name="Infiltration Toolkit", stage="PRE", status="gate", gate="",
         note="Gate build v0.2.0: 85 of 85 PlayMode, route solver clean, three solver routes played end to end. Open: M2.12 CI needs the Unity licence as repository secrets. Gate review pending.",
         exit="Every locked target solvable 2+ ways; no dominant tool",
         features=[
             ("DES", "Lock tiers and tool matrix: time, noise, slot cost per tool per tier", 0.25, "Table in GDD; no strictly dominated row"),
             ("ENG", "Lock component: tier, state, keyed access", 0.5, "Blocks the player by lock type: mechanical from outside, card from both sides; guards carry keys"),
             ("ENG", "Tools: lock pick, crowbar, drill, glass cutter as timed interactions", 1.0, "Each emits its noise profile"),
             ("ENG", "Inventory and loadout: slot budget, equip, use input", 0.5, "Over-budget loadout rejected"),
             ("ENG", "Carryables: loot bags, encumbrance to speed and noise", 0.5, "Speed curve matches GDD"),
             ("ENG", "Keys and key cards: placed, carried by NPC, access levels", 0.25, "Card opens tier <= its level"),
             ("ENG", "Safe: drill progress or code entry; code discoverable in level", 0.5, "Both paths open it"),
             ("AI", "World-state awareness: open doors, missing items, forced locks", 0.5, "Triggers Investigate"),
             ("LD", "L1 lock pass: tier per door, key placement, alternate routes", 0.25, "Solver finds 2+ routes per target"),
             ("UI", "Interaction progress, loadout HUD", 0.25, "Cancelable; shows how far the tool is heard"),
             ("QA", "Route solver: enumerates entry x tool sets against lock graph", 0.5, "CI fails on single-solution target"),
             ("OPS", "CI: GameCI build and PlayMode tests on pull request", 0.5, "Red PR cannot merge"),
         ]),
    dict(id="M3", name="Recon and Planning", stage="PRE", status="gate", gate="",
         note="Gate build v0.3.0: 181 of 181 PlayMode; one test plays day scouting, the plan board and the night start from the plan end to end. Not verified: the plan board under a real mouse, balance by play. Gate review pending.",
         exit="Day intel matches night state; plan parameters drive the mission",
         features=[
             ("DES", "Recon ruleset: civilian cover, restricted zones, suspicion", 0.25, "Spec in GDD"),
             ("ENG", "Day and night level states: lighting, schedules, security state", 0.75, "One scene, two states, deterministic"),
             ("AI", "Staff and customers: routines, restricted-zone response", 1.0, "Trespass escalates by tier"),
             ("ENG", "Intel model: observed cameras, guards, doors, lock tiers", 0.75, "Unobserved entities absent from data"),
             ("UI", "Plan board: blueprint from intel, markers, route drawing", 1.5, "Renders only known intel"),
             ("ENG", "Plan to mission parameters: entry, loadout, getaway position", 0.5, "Night run spawns from plan"),
             ("DES", "Planning budget (pre-economy stub)", 0.25, "Cap enforced"),
             ("LD", "L1 day pass: staff posts, customer flow, recon sightlines", 0.5, "Every security asset observable legitimately or by trespass"),
             ("QA", "Intel consistency: day observation equals night state", 0.25, "Zero mismatches"),
             ("ENG", "Day preparations carry into the night: unlatched hatch and window, read code", 0.5, "A lock unlatched by day is open at night unless checked at closing"),
         ]),
    dict(id="M4", name="Escalation and Failure", stage="PRE", status="gate", gate="",
         note="Gate build v0.4.1: 298 of 298 PlayMode. Measured live: best blind run 2.7% of the take (cap 25%); all five alarm probes get away; prepared route A played from the day visit to a clean getaway with the full take, guard, cameras, panel and police live (#148). Two rule changes from that run wait for sign-off (GDD 13.13 #16 and #17). Routes B and C not played live. Gate review pending.",
         exit="Every alarm probe is escapable and what is in the bag gets out; no blind run takes over 25%; a prepared run takes it all",
         features=[
             ("DES", "Alert ladder: Unaware, Suspicious, Search, Alarm, Lockdown, Police 1-3", 0.25, "State chart in GDD"),
             ("AI", "Search: last known position, room sweep, give-up timer", 0.75, "Returns to patrol; no omniscience"),
             ("ENG", "Alarm system: silent and loud, panic buttons, sensor inputs", 0.5, "Silent alarm has no player cue"),
             ("ENG", "Lockdown: shutters, magnetic locks, power dependency", 0.5, "Unpowered maglock fails open"),
             ("AI", "Police response: staged arrival, perimeter, arrest", 1.0, "Stages on schedule; exits contested"),
             ("ENG", "Hiding spots and LOS break", 0.5, "Search passes a hidden player"),
             ("DES", "Outcome model: partial payout, heat", 0.25, "Table in GDD"),
             ("LD", "L1 escape pass: exits valid under lockdown", 0.25, "2+ exits per lockdown state"),
             ("QA", "Recovery suite: bot escapes from 5 alarm probe points", 0.5, "All escapable"),
             ("ENG", "Perimeter alarm: door contacts and glass-break sensors on a panel; code or power cut disarms", 0.75, "Forcing an armed entry raises the alarm; a disarmed one does not"),
             ("LD", "L1 security pass: armed entries, panel, smash-and-grab loot, sensor intel by day", 0.25, "No silent entry without a scouted fact"),
             ("QA", "Blind-run suite: naive runs without intel on every affordable loadout", 0.5, "Best blind run under 25% of the take; prepared routes take it all"),
             ("QA", "Route solver: approach classes (force, finesse, access, preparation, bypass)", 0.5, "3+ classes per target; no quiet full take without scouted knowledge"),
             ("DES", "Day theft: key cards taken by day, noticed at closing, heat", 0.25, "A missing card raises heat and changes the night"),
             ("AI", "Guards and cameras see through glass", 0.25, "Seen through the shop window from the street"),
             ("QA", "Prepared run, everything live: a bot using only scouted intel takes it all clean", 0.75, "One route from the day visit to a clean getaway with guard and cameras on"),
         ]),
    dict(id="M6", name="Vertical Slice", stage="PRE", status="wip", gate="GREENLIGHT",
         note="L1, the jeweller, is the tutorial level (Jayme, 26-11-2026). On feature/M6-slice: design and contract (art bible, UI style guide, tutorial design, GDD 14, TDD 8e, briefs; PR #150) and the shared hooks (PR #152). Wave 1 is merged: UI Toolkit screens (PR #155), procedural materials (#156), lighting and post (#158), synthesised audio (#153), feedback (#154) and tutorial guidance (#157), with the lights re-keyed on the art materials (#159), a reproducible level rebuild (#160) and one integration fix (guidance log). The integration branch is green on the rebuilt level: 393 of 394 PlayMode, 0 failed, 1 explicit capture test skipped. Jayme said no to downloaded assets (26-11-2026): the game's own assets are made in Blender by script, in batches, each judged by a separate reviewer agent before he sees the pictures and the verdict; animation and audio assets later. Batch 01, the showroom fit-out (12 models), is approved and in the level (PR #161 merged, 399 of 400 PlayMode, gameplay unchanged). Batch 02, the doors, was sent back in round 1 and is being reworked. More batches follow for the rest of the building and for tools, vehicles and characters. Jayme decided to add weapons with modifications (26-11-2026): the system is being designed as its own milestone. Performance (M6.10) waits until the models are in the level, then QA (M6.11).",
         exit="L1, the tutorial heist, at ship quality (art, audio, UI) at 60 fps on min spec; production approved",
         features=[
             ("ART", "Art bible: references, palette, material and lighting keys, metrics", 0.5, "Signed off before asset work"),
             ("ART", "Environment kit: modular architecture, props, trim sheets", 2.0, "Snaps to 0.1 m grid; LODs"),
             ("ART", "L1 art pass: set dressing, materials, decals", 1.5, "No greybox material in shot"),
             ("ART", "Lighting: night and day, APV, volumetrics, post stack", 1.0, "No light leaks; exposure keyed"),
             ("ART", "Characters: guard and civilian, rig, locomotion blend tree", 1.5, "No foot slide at patrol speed"),
             ("ART", "First-person arms and tool animation set", 1.0, "Every tool has in, loop, out"),
             ("AUD", "Audio: mixer, surface footsteps, foley, alarm, ambience, barks", 1.5, "Noise events audible 1:1"),
             ("UI", "UI: style guide, HUD, plan board, day and end screens final", 1.5, "No IMGUI left"),
             ("ENG", "VFX and feedback: detection indicators, interaction feedback", 0.5, "Readable without HUD text"),
             ("ENG", "Performance pass to budget", 0.5, "16.6 ms on min spec"),
             ("QA", "Slice regression; capture footage", 0.5, "All suites green"),
             ("DES", "L1 as the tutorial heist: guided first visit, plan and night", 0.75, "A first-time player completes the loop on L1 without outside help"),
         ]),
    dict(id="M5", name="Meta Loop", stage="PROD", status="planned", gate="",
         note="Moved behind M6 on 26-11-2026: the slice comes first, so the hub, shop and crew screens are built in the slice style.",
         exit="20-run economy sim shows no dominant purchase; save and load round-trip",
         features=[
             ("DES", "Economy model: loot values, fence rate, prices, crew cuts", 0.5, "Tuning table in GDD"),
             ("ENG", "Persistence: versioned JSON profile, save and load", 0.5, "Round-trip equality; migration test"),
             ("UI", "Hideout hub: mission select, shop, crew, stash (UI Toolkit, slice style)", 1.5, "Controller-free mouse flow"),
             ("ENG", "Shop and unlocks: tools, bought intel", 0.5, "Purchases persist"),
             ("ENG", "Crew abilities: Driver, Hacker, Lookout, Inside Man", 1.0, "Each modifies exactly one system"),
             ("DES", "Heat: outcome-driven modifiers on later missions", 0.25, "Spec in GDD"),
             ("QA", "Economy simulation: scripted 20-run progressions", 0.5, "No purchase in >80% of optimal paths"),
         ]),
    dict(id="M7", name="L2 Private Bank", stage="PROD", status="planned", gate="",
         exit="L2 solvable 3+ ways; regression green",
         features=[
             ("LD", "Paper design: references, floor plans, security layers, beat chart", 0.5, "3+ intended routes on paper"),
             ("LD", "Blockout, metrics validation, NavMesh", 1.0, "Audit empty"),
             ("ENG", "Motion sensors, lasers, time-lock vault, vents", 1.5, "Each wired to alarm and power"),
             ("AI", "Security room operator on camera feeds", 0.5, "Blind while operator absent"),
             ("AI", "Multi-guard coordination: radio check-ins", 0.75, "Missed check-in escalates"),
             ("LD", "Encounter, loot and day-night pass", 1.0, "Solver finds 3+ routes"),
             ("ART", "Art pass with slice kit plus bank set", 2.0, "Matches art bible"),
             ("AUD", "Level audio pass", 0.5, "Zones and occlusion set"),
             ("QA", "Solvability and regression", 0.5, "Green"),
         ]),
    dict(id="M8", name="L3 Auction House", stage="PROD", status="planned", gate="",
         exit="Full run hideout to debrief on L3; regression green",
         features=[
             ("LD", "Paper design: references, floor plans, event schedule, beat chart", 0.5, "3+ intended routes on paper"),
             ("LD", "Blockout, metrics validation, NavMesh", 1.25, "Audit empty"),
             ("ENG", "Event schedule: timeline-driven guard and NPC states", 1.0, "Deterministic per seed"),
             ("DES", "Multi-stage objective: primary lot plus optional", 0.5, "Partial completion pays out"),
             ("LD", "Encounter, escape routes, day-night pass", 1.25, "Solver finds 3+ routes"),
             ("ART", "Art pass with slice kit plus auction set", 2.5, "Matches art bible"),
             ("AUD", "Level audio pass", 0.5, "Zones and occlusion set"),
             ("QA", "Solvability and regression", 0.5, "Green"),
         ]),
    dict(id="M9", name="Alpha", stage="PROD", status="planned", gate="ALPHA",
         exit="Feature complete: every flow reachable from the front end; no placeholder UI",
         features=[
             ("UI", "Front end: main menu, save slots, settings, input rebinding", 1.5, "Rebinds persist"),
             ("DES", "FTUE: tutorialised L1 intro, contextual hints", 1.0, "First-time player finishes unaided"),
             ("ENG", "Mission flow: hideout, recon, plan, heist, debrief for 3 levels", 0.75, "No dead ends"),
             ("DES", "Debrief and scoring: ghost, time, take", 0.5, "Scores reproducible"),
             ("ENG", "Replay variation: seeded patrol offsets, loot, safe, code positions", 0.75, "Same seed, same run"),
             ("DES", "Difficulty presets", 0.25, "Tuning table in GDD"),
             ("ENG", "Accessibility: subtitles, hold or toggle, FOV, colour-safe cues", 0.5, "Options persist"),
             ("OPS", "Versioning, changelog, crash reporting", 0.5, "Crash produces a report"),
             ("QA", "Full-playthrough regression; backlog triage", 0.5, "Zero S1"),
         ]),
    dict(id="M10", name="Beta", stage="POST", status="planned", gate="BETA",
         exit="Content complete: zero S1/S2; 60 fps on min spec; FTUE passes unaided",
         features=[
             ("QA", "External playtests: 5 to 10 players, observation protocol, survey", 1.0, "Report per session"),
             ("QA", "Bug triage and burn-down", 2.0, "Zero S1/S2"),
             ("DES", "Balance: detection curves, economy, crew", 1.0, "Sim and playtest agree"),
             ("ENG", "Performance and memory: frame time, load time, leaks", 1.0, "Budget met on min spec"),
             ("ENG", "String table, localisation-ready (EN shipped)", 0.5, "No hard-coded player text"),
             ("OPS", "Release hardening: IL2CPP, stripping, logs", 0.5, "Release config build green"),
         ]),
    dict(id="M11", name="Release", stage="POST", status="planned", gate="GOLD",
         exit="Gold build live on the store; RC smoke passed on a clean machine",
         features=[
             ("OPS", "Store presence: page, capsule art, screenshots", 0.5, "Store checklist complete"),
             ("ART", "Trailer, 60 to 90 s", 1.0, "Gameplay capture only"),
             ("OPS", "Compliance: AI disclosure, rating questionnaire, licences, credits", 0.5, "Asset licence audit clean"),
             ("OPS", "Release candidate, gold build, upload", 0.5, "Depot matches tag"),
             ("QA", "RC smoke on a clean machine", 0.25, "Install, play L1, quit"),
             ("OPS", "Launch, feedback channel, day-one patch window", 0.25, "Patch pipeline rehearsed"),
         ]),
]

LATEST_BUILD = ("v0.4.1", "M4 Escalation and Failure gate build, prepared run verified")

PILLARS = [
    ("Your plan, not ours", "No scripted solutions. A plan is valid if the simulation allows it."),
    ("Information is the resource", "You only know what you observed or paid for."),
    ("Failure is a state, not a screen", "A blown plan escalates; it does not reset."),
    ("Many ways in, like the real thing", "Every obstacle yields to several kinds of approach: force, finesse, access, timing, preparation."),
    ("Unprepared means outmatched", "Without scouting and a plan the building wins; a blind run gets a fraction of the take at best."),
]

FACTS = [
    ("Genre", "Systemic stealth heist"), ("Camera", "First person"), ("Players", "1"),
    ("Engine", "Unity 6000.4 URP"), ("Platform", "Windows x64"), ("Scope", "3 levels: the jeweller as tutorial, a bank, an auction house; meta loop"),
    ("Release", "Free demo, itch.io or Steam"),
]

LOOP = [
    ("HIDEOUT", "Spend. Buy tools and intel. Hire crew.", "M5"),
    ("RECON", "Day visit. Observe security.", "M3"),
    ("PLAN", "Blueprint, entry, loadout, getaway.", "M3"),
    ("INFILTRATE", "Night. Stealth, locks, tools, loot.", "M1 M2"),
    ("EXFILTRATE", "Clean exit or escalation.", "M1 M4"),
    ("DEBRIEF", "Fence loot. Payout, heat.", "M5"),
]

SYSTEMS = [
    ("PLAYER", [("Locomotion, crouch", "M0"), ("Noise emission", "M1"), ("Inventory, loadout", "M2"),
                ("Carryables, encumbrance", "M2"), ("Hiding, LOS break", "M4")]),
    ("WORLD", [("Doors, traversal links", "M0"), ("Power grid", "M1"), ("Locks, keys", "M2"),
               ("Safe, vault", "M2"), ("Lockdown", "M4"), ("Sensors, vents", "M7")]),
    ("AI", [("Perception, hearing", "M1"), ("Guard FSM", "M1"), ("World-state awareness", "M2"),
            ("Civilians, staff", "M3"), ("Search, police", "M4"), ("Operator, radio", "M7")]),
    ("MISSION", [("Heist state, objectives", "M1"), ("Day and night states", "M3"), ("Intel model", "M3"),
                 ("Plan board", "M3"), ("Alert ladder", "M4"), ("Event schedule", "M8")]),
    ("META", [("Economy", "M5"), ("Persistence", "M5"), ("Shop, unlocks", "M5"),
              ("Crew abilities", "M5"), ("Scoring, seeds", "M9"), ("Front end, FTUE", "M9")]),
]

DEPENDENCIES = [
    ("Noise", "AI", "Emitters publish events; hearing attenuates by occlusion"),
    ("Perception", "Alert", "Suspicion accumulator drives the alert ladder"),
    ("Power", "Security", "Cameras, sensors and maglocks read the grid"),
    ("Tools", "Locks", "Time and noise per tool per tier"),
    ("Intel", "Plan", "Plan board renders observed entities only"),
    ("Alert", "Police", "Staged response on timers"),
    ("Crew", "Systems", "One system modifier each, paid by cut"),
    ("Load", "Player", "Encumbrance scales speed and noise"),
]

DEFINITION_OF_DONE = [
    ("Feature", "Acceptance criterion met; PlayMode test; no new warnings; merged by pull request with CI green"),
    ("Level", "Paper design, blockout audit empty, route solver 2+ (L1) or 3+ (L2, L3), encounter pass, art pass"),
    ("Milestone", "All features done; exit criterion met; tagged build released; gate signed off by Jayme"),
    ("Bug severity", "S1 crash or blocker, S2 major, S3 minor, S4 polish. Alpha: zero S1. Beta: zero S1 and S2"),
]

RISKS = [
    ("Art quality bar vs. team size", "H", "H", "Greenlight gate at M6 on one level before L2 and L3"),
    ("Systemic stealth is not fun", "M", "H", "First Playable gate at M1 before any further system"),
    ("AI reads as unfair", "M", "H", "Single perception model; cone equals visible beam; telemetry on detections"),
    ("Scope: 3 levels plus meta", "M", "M", "Cut line: L3, then crew, then day recon NPCs"),
    ("Planning UI cost", "M", "M", "Greybox in M3, final only in M6"),
    ("Asset licences and AI disclosure", "L", "M", "Licence audit per asset; credits file from M6"),
    ("Unity licence and CI", "L", "L", "Local batch pipeline remains the fallback"),
]

SCOPE = [
    ("In", "Stealth, locks and tools, recon, planning, escalation, economy, crew abilities, 3 levels"),
    ("Out", "Combat, takedowns, co-op, open world, procedural levels, controller support, localisation beyond EN"),
    ("Cut line", "L3 Auction House, then crew abilities, then daytime NPC routines"),
]
