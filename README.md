# Dry Run

Systemic first-person stealth heist. Recon the target, author the plan, execute it; the simulation decides whether it works. Working title.

**State of the build:** pre-production. The released build is a greybox: placeholder geometry, placeholder IMGUI screens, no art, no audio. The vertical slice (M6) is in production on feature branches and is not on `main` yet.

<!-- plan:start -->
![Status](docs/roadmap/status.svg)

**Latest build:** [v0.4.1](https://github.com/jaymedevroey/dry-run/releases/tag/v0.4.1) M4 Escalation and Failure gate build, prepared run verified · [all releases](https://github.com/jaymedevroey/dry-run/releases)  
**Now:** [M6 Vertical Slice](docs/ROADMAP.md#m6) · In progress

**[Roadmap and status board](docs/ROADMAP.md)** · **[Tickets](https://github.com/jaymedevroey/dry-run/issues)** · **[GDD](docs/GDD.md)** · **[TDD](docs/TDD.md)**

| Pillar | Rule |
| --- | --- |
| **Your plan, not ours** | No scripted solutions. A plan is valid if the simulation allows it. |
| **Information is the resource** | You only know what you observed or paid for. |
| **Failure is a state, not a screen** | A blown plan escalates; it does not reset. |
| **Many ways in, like the real thing** | Every obstacle yields to several kinds of approach: force, finesse, access, timing, preparation. |
| **Unprepared means outmatched** | Without scouting and a plan the building wins; a blind run gets a fraction of the take at best. |
<!-- plan:end -->

## Build and run

| Task | Command (Unity `6000.4.8f1`, editor closed) |
| --- | --- |
| Play in editor | Menu **Dry Run > Play Jeweller** |
| Rebuild level | `Unity -batchmode -quit -projectPath . -executeMethod DryRun.EditorTools.JewellerBuilder.Build` |
| PlayMode tests | `Unity -batchmode -projectPath . -runTests -testPlatform PlayMode -testResults results.xml` |
| Snapshots | `Unity -batchmode -quit -projectPath . -executeMethod DryRun.EditorTools.LevelSnapshot.Capture` |
| Regenerate plan | `python Tools/roadmap/build.py` |

Input: WASD by physical key (ZQSD on AZERTY), mouse look, Shift sprint, Ctrl or C crouch, E interact, Esc release cursor.

## Documents

| Document | Contents |
| --- | --- |
| [docs/ROADMAP.md](docs/ROADMAP.md) | Status board and production plan: milestones, tickets, scope, risks (generated) |
| [docs/GDD.md](docs/GDD.md) | Game design: verbs, systems, tuning tables, metrics |
| [docs/TDD.md](docs/TDD.md) | Technical design: architecture, AI, pipeline, budgets, test strategy |
| [docs/LEVEL_JEWELLER.md](docs/LEVEL_JEWELLER.md) | L1 references, layout, security layers |
| [CLAUDE.md](CLAUDE.md) | Working agreement and repository rules |
| [tasks/lessons.md](tasks/lessons.md) | Post-mortem rules |

## License

Copyright (c) 2026 Jayme Devroey. All rights reserved. The source is public to read; see [LICENSE](LICENSE).
