# M12 brief: stubs (step 0, the shared weapon types)

Read `Tools/ci/AGENT_PLAYBOOK.md` first and follow it. Contract: `docs/TDD.md` 8f.2 (exact signatures), 8f.3, 8f.4.
Design: `docs/GDD.md` 15 (every number). Runs alone, before every other M12 package. About half a day.

## YOUR PACKAGE

| | |
| --- | --- |
| Worktree, branch | `m12-stubs`, `feature/M12-stubs`, from `feature/M12-arms` (the integrator cuts it from `feature/M6-slice`); PR target `feature/M12-arms` |
| Tickets | M12.02 |
| Owns | The stubs row of TDD 8f.3 |
| Not yours | Everything else. No existing behaviour changes: every test passes unchanged |
| First | Full suite as it is; write the count down |

## TICKET

M12.02 Contract step. Acceptance: the public surface of TDD 8f.2 exists exactly as written; "complete" parts work and
are tested; nothing else changes.

- Catalogue (`WeaponCatalog`, `ModRules`): every row of GDD 15.2, 15.3 (vest) and 15.5, values copied, not derived.
  `Compute` applies modifications in a fixed internal order so the result does not depend on the list order.
  Concealment steps one class worse per GDD 15.5 (never past Bag). The full stock and barrel sets slots 3.
- `WeaponRules`: the constants of 8f.2 with GDD 15 values; `RadiusFor`; `StageSeconds(Burglary, ...)` delegates to
  `EscalationRules.StageSeconds`, `Armed` uses 45, 120, 300 with the heat 3 scale.
- `Ballistics` is a stub: one `Physics.Raycast` with `Sight.Mask`, ignoring triggers, returning at most one hit with the
  collider's `SurfaceClass` (Brick when none) and the target's `Wounds` (calls `Take`); raises `Fired`.
  `SpreadDirection` is complete (GDD 15.6 spiral).
- `Wounds` (with `KnockOut`, `Unconscious`, `WakesAt`, `Stirring`, `Bleeding`), `Gunfire`, `RunLedger` (with
  `hostageTaken`, `dnaLeft`; violence also pays 0.6) complete. `HeistState.Barricade`, `BarricadeSince`,
  `DeclareBarricade` (complete: a flag and its time; the hostage package adds the police side). `InputFrame.melee` (F). `HeistState`: incident class, ledger, payout, `Kill`, the new outcome order;
  the five-argument `OutcomeFor` returns exactly what it returns today.
- `InputFrame`: the nine fields; `KeyboardMouseInput`: left and right mouse only while the cursor is locked (screens keep
  the mouse), R, B, T, G, M and X held; `ScriptedInput.Read` clears the one-shot fields.
- `Inventory.SetCarry` and `Items`; `SetLoadout` keeps its behaviour and its callers. `Plan` and `PlanRules` additions;
  `Session` fields cleared by `Begin`. `WeaponPass.Apply` empty and its one builder line.

## TESTS (`ArmsContractTests`)

| Test | Mutation it must catch |
| --- | --- |
| Catalogue equals GDD 15.2 and 15.5 (table in the test) | A value retyped wrong |
| Every illegal pair of GDD 15.5 is refused with a reason; its legal twin is allowed | The revolver accepting a suppressor |
| `Compute` with mods in any of 3 orders is equal | Order-dependent stacking |
| `RadiusFor(105) == 12`, `(102)` about 9.7, `(160)` about 543, `(127)` about 55 | 6 dB per doubling |
| 64 spread directions all within the half-angle; the same index twice is the same direction | `Random` in the spiral |
| `Wounds`: 1 Wounded, 3 Down, 4 Critical, 6 Dead; soft armour turns a torso handgun hit into 1 and leaves a rifle hit whole | Armour on every round |
| `KnockOut(60)`: `Unconscious` until `WakesAt`, `Stirring` in the last 10 s; a second knock-out adds 1 point | Knock-out without the extra point |
| `RunLedger`: violence without a weapon still gives payout 0.6; a hostage +2 heat; DNA +2 | Violence paying in full |
| `RunLedger`: each 15.10 heat row and both payout factors | Killing paying 0.6 |
| `OutcomeFor` with an empty ledger equals the M4 function on every `OutcomeTests` input | A changed M4 row |
| `SetCarry`: crowbar (2) + shotgun (2) fits, + pick fails; `SetLoadout` unchanged | Weapons outside the budget |
| `PlanRules.Cost` with a pistol, suppressor and threaded barrel = 2,850 + tools | Builds not priced |
| Builder source has `WeaponPass.Apply(level, problems);` right after `ModelPass.Apply(level, problems);` | Hook missing |

## FINISH

- Compile check clean; rebuild the level; full PlayMode suite green on your worktree with the baseline count plus your
  tests. Without a weapon in the loadout, `PreparedRunTests`, `BlindRunTests`, `RecoveryTests` and `TutorialTests`
  pass unchanged. Generated scenes and materials not committed.
- Commit and push work in progress at every green compile after a meaningful step. PR to `feature/M12-arms` (playbook
  body, `Refs` the ticket's issue once it exists). No merging.
- Keep `C:\Users\jayme\source\repos\dry-run\Builds\session.lock` fresh: `<ISO time> agent m12-stubs: <what>`.

## REPORT

Playbook format, plus: the count before and after; anything in 8f.2 that did not compile as written and what you
changed (the integrator updates 8f.2).
