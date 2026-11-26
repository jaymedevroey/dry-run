# M12 brief: ballistics (hits, penetration, glass, wounds, evidence)

Read `Tools/ci/AGENT_PLAYBOOK.md` first and follow it. Design: `docs/GDD.md` 15.6, 15.7, 15.10 (evidence). Contract:
`docs/TDD.md` 8f (8f.2 `Ballistics`, `Wounds`, `SurfaceClass`; the ballistics row of 8f.3; 8f.4). Starts after stubs.

## YOUR PACKAGE

| | |
| --- | --- |
| Worktree, branch | `m12-ballistics`, `feature/M12-ballistics`, from `feature/M12-arms`; PR target `feature/M12-arms` |
| Tickets | M12.04 |
| Owns | The ballistics row of TDD 8f.3 |
| Not yours | Who fires (arms, police), how people react (threat), level tagging (level: you test on your own walls) |
| First | Full suite as it is |

## TICKET

M12.04 Ballistics. Acceptance: every row of the GDD 15.6 surface table and "shot at" table holds on a test wall of each
class; wounds follow 15.7; evidence objects exist where a shot leaves them and are pooled.

- `Ballistics.Fire`: `RaycastAll` along the spread direction (from the stub's single hit), sorted, through triggers
  ignored; per hit the surface's rule for the round (`WeaponStats.ammo`, class); at most 2 layers passed, minus 1 point
  per layer (minimum 1); people: zone by height on the target's capsule (head: top 0.25 m; torso: 0.9 to 1.55 m
  standing, scaled crouched or prone; else limb); handgun rounds stop in a torso, rifle rounds pass with half points.
  Range: no wound beyond the build's range x 2.
- `GlassDamage` on `GlassPane`: holes, crazed discs by round (0.12, 0.2, 0.3 m), `Blocks(Vector3 point)`; `Sight`'s
  watcher line through a pane inside a disc is blocked (one rule, in `Sight.Visible`); three hits within 0.5 m make the
  pane pushable (hold E 2 s: smashed, the existing `Smashed` event, so Z5 and `WorldState` see it); a hit on a Z5 pane
  raises the glass-break sensor.
- Camera hit: destroyed (beam off); with the panel powered, a silent alarm "video loss" after 5 s. Sensor, keypad,
  panel, bell box hit: tamper, loud when set and powered. Breaching round within 0.3 m of a timber door's lock: the
  lock opens as forced (`Lock.Unlock(forced: true)`, opener Tool).
- `Wounds`: blood drops every 3 m while Wounded or worse and moving; a pool under Down, Critical and Dead; the critical
  timer (600 s) sets Dead and `HeistState.Ledger.killing`.
- Blood here is the minimum other packages build on: a drop and a pool kind on `Evidence` with `noticeRange`; the bodies
  package (wave 2) adds spatter, pool growth, trails, footprints and the bloodied player (GDD 15.8c).
- `Evidence`: casings at the ejection side (0.5 to 1.5 m), holes as decal quads on the hit face, blood, dropped
  weapons, CEW tags; each with `kind`, `noticeRange` (15.10), `armed`; `Evidence.All` for `WorldState`. Pools: 64
  casings, 128 decals, oldest recycled.

## TESTS (`BallisticsTests`, `WoundTests`: a `TestWorld` with one wall of each `SurfaceKind`)

| Test | Mutation it must catch |
| --- | --- |
| Each surface row x each round class: passes or stops as GDD 15.6 (table-driven) | JHP through plasterboard |
| Two layers then stop; points minus one per layer | Unlimited penetration |
| Handgun through a limb into a second dummy; stops in a torso; rifle through a torso at half | Every round stops in people |
| A crazed disc blocks a camera's line only inside its radius; 0.3 m outside it the camera still sees through | Whole pane opaque |
| Three hits and a push smash the pane and trip Z5; one hit on a Z5 pane trips it | Push without hits |
| Camera hit: silent alarm after 5 s with power, none without | Instant or loud |
| Breaching round opens the staff door, not the stockroom door | Breaching steel |
| Thresholds, armour, critical death at 600 s | Critical dying at once |
| 200 casings in a burst: never more than 64 live | Pool missing |

## FINISH

- Compile check clean; rebuild the level; full PlayMode suite green on your worktree with the baseline count plus your
  tests. Without a weapon in the loadout, `PreparedRunTests`, `BlindRunTests`, `RecoveryTests` and `TutorialTests`
  pass unchanged. Generated scenes and materials not committed.
- Commit and push work in progress at every green compile after a meaningful step. PR to `feature/M12-arms` (playbook
  body, `Refs` the ticket's issue once it exists). No merging.
- Keep `C:\Users\jayme\source\repos\dry-run\Builds\session.lock` fresh: `<ISO time> agent m12-ballistics: <what>`.

## REPORT

Playbook format, plus: frame cost of a 50-shot burst (main thread, profiler or a timing test); every surface rule you had
to judge.
