# M12 brief: level (the weapons pass on L1)

Read `Tools/ci/AGENT_PLAYBOOK.md` first and follow it. Design: `docs/GDD.md` 15.6 (surfaces), 15.8 (buttons, pendant),
15.9 (cover, 3A), 15.11 (day stock), 15.15; `docs/LEVEL_JEWELLER.md`. Contract: `docs/TDD.md` 8f (the level row of
8f.3; `WeaponPass` hook). Starts after stubs; merges first in wave 1.

## YOUR PACKAGE

| | |
| --- | --- |
| Worktree, branch | `m12-level`, `feature/M12-level`, from `feature/M12-arms`; PR target `feature/M12-arms` |
| Tickets | M12.07 |
| Owns | The level row of TDD 8f.3 |
| Not yours | `JewellerBuilder.cs` (everything goes through `WeaponPass.Apply`), runtime behaviour of the objects you place |
| First | Full suite; record the level fingerprint (`LevelFingerprint`) and the guard lap times |

## TICKET

M12.07 L1 weapons pass. Acceptance: every collider of L1 carries the `SurfaceClass` GDD 15.6 names; the hold-up
buttons, the lone-worker card, the keys on the assistant's wrist, the police cover points, the 3A post and the day
stock exist, are observable where GDD 15.15 says, and the night is unchanged (fingerprint and laps equal).

- Surfaces: by room edge (exterior and party walls Brick; secure-wing and basement walls, floors, ceilings Concrete;
  every other interior wall Plasterboard), by door (table 15.6), panes and case glass Glass, case bodies and furniture
  Furniture, the safe Safe, grilles Safe. The audit lists any collider without one and fails.
- Hold-up buttons (`PanicButton`, day group): under the sales counter at the till, office desk, workshop bench; intel
  subject `HoldUpButton`, range 2.5 m from the staff side.
- Lone-worker card on the staff room board 0.3 m from the rota, `Notice` intel at 2.5 m: "Lone worker: pendant, man-down
  45 s, no-motion 90 s; check-in every 2 minutes, on the even minute" (GDD 15.15).
- The shop phone on the sales counter (the negotiator calls it, GDD 15.8a): an object with an `IntelSubject`; the hostage
  package adds its behaviour. Keys on the assistant: a fact on her `IntelSubject` at 2.5 m by day.
- `PolicePost.cover` per post: on the NavMesh within 3 m, a full-cover point between the post and the building (the car
  at the front, the alley bins); the 3A post at the front door, `armedOnly`.
- Day stock: the 15.11 pickups under a `DayRun` group (enabled only when `Session.DayRun`), in the cases; the till
  (2,000). The recon visit shows the cases' contents as intel only.
- `docs/LEVEL_JEWELLER.md`: a "Weapons pass (M12.07)" section with the surface map and the placements.

## TESTS (`WeaponPassTests`)

| Test | Mutation it must catch |
| --- | --- |
| Every collider under `Level` has a `SurfaceClass` | A wall missed |
| Spot checks: back door HollowSteel, stockroom door PlatedSteel, staff door TimberDoor, strong room wall Concrete, corridor partition Plasterboard, east window Glass | Wrong class on a door |
| Buttons and card observable by day from where 15.15 says; not observable from the showroom floor | Button seen from the customer side |
| Day stock present only with `Session.DayRun`; the night take still 55,000 in 8 items | Day stock at night |
| Every post has a cover point on the NavMesh within 3 m | A post without cover |
| Fingerprint and the guard's lap equal the baseline | Builder geometry changed |

## FINISH

- Compile check clean; rebuild the level; full PlayMode suite green on your worktree with the baseline count plus your
  tests. Without a weapon in the loadout, `PreparedRunTests`, `BlindRunTests`, `RecoveryTests` and `TutorialTests`
  pass unchanged. Generated scenes and materials not committed.
- Commit and push work in progress at every green compile after a meaningful step. PR to `feature/M12-arms` (playbook
  body, `Refs` the ticket's issue once it exists). No merging.
- Keep `C:\Users\jayme\source\repos\dry-run\Builds\session.lock` fresh: `<ISO time> agent m12-level: <what>`.

## REPORT

Playbook format, plus: the surface map as a table per room; the fingerprint before and after.
