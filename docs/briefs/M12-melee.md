# M12 brief: melee (blows and knock-outs)

Read `Tools/ci/AGENT_PLAYBOOK.md` first and follow it. Design: `docs/GDD.md` 15.8b (all of it), 15.8c "Seen", 15.8d
(what a knock-out does to the checks), 15.10 (violence, payout). Contract: `docs/TDD.md` 8f (the melee row of the
wave 2 table in 8f.3; 8f.4: you own `Guard.cs` and `Civilian.cs` in wave 2). Starts after wave 1 merged.

## YOUR PACKAGE

| | |
| --- | --- |
| Worktree, branch | `m12-melee`, `feature/M12-melee`, from `feature/M12-arms`; PR target `feature/M12-arms` |
| Tickets | M12.17 |
| Owns | The melee row of TDD 8f.3 |
| Not yours | Carrying and blood visuals (bodies), hostages, the checks (threat merged them: you call them, never change them) |
| First | Full suite; guard lap times recorded |

## TICKET

M12.17 Melee and knock-outs. Acceptance: every row of the GDD 15.8b blow table holds from behind on an unaware person
and face to face; the knock-out clock (times, stir, dazed, waking by restraint and gag) holds; blows add wound points to
death; a knocked-out guard costs the alarm 15.8d says.

- `MeleeEmitter` (`[PlayerPart(860)]`): F, or fire with nothing in hand; reach by blow; the unaware test (meter below 0.4,
  player in the 120 deg arc behind); outcomes from `WeaponRules`, deterministic; the fall (4 m) or the catch (hold E
  during the blow, 2 s, silent); wound points through `Wounds.Take` with a melee `HitRecord`; `Ledger.violence`.
- `KnockOut`: `Wounds.KnockOut(time)`; stir 10 s before (Voice 3 m, a pose flag); dazed 20 s; waking rows: free (the
  guard presses and flees, staff press, a radio guard calls in), tied (shouts 12 m every 5 s), tied and gagged (2 m);
  the remembered face only if seen unmasked before the blow.
- Guard and Civilian: state Unconscious (lying: man-down counts), Dazed; no patrol, no check answers while out.

## TESTS (`MeleeTests`)

| Test | Mutation it must catch |
| --- | --- |
| Each blow from behind on the patrolling guard: knocked out for 30, 60, 90, 120 s, stir 10 s before, dazed 20 s | Times swapped |
| W15: 12 face-to-face or aware cases: never a knock-out; he reacts as aware | Knock-out from the front |
| Fist: one blow dazes 3 s; the second within 3 s knocks out; after 3 s it does not | Two blows any time |
| Catch: no 4 m noise; without catch: the guard of a test world 4 m away investigates | Fall silent always |
| Hammer twice on a knocked-out person: Dead, Killing | Blows on the unconscious doing nothing |
| Waking free (pendant pressed, flees), tied (shouts heard at 12 m), tied and gagged (not heard at 3 m) | Gag doing nothing |
| A knocked-out guard right after a check, pendant on him: man-down at 45 s | Man-down missing for an unconscious man |
| Without a blow: guard laps and `PreparedRunTests` unchanged | Melee changing the patrol |

## FINISH

- Compile check clean; rebuild the level; full PlayMode suite green with the baseline count plus your tests. Without a
  weapon, a blow, a carry or a hostage in the run, `PreparedRunTests`, `BlindRunTests`, `RecoveryTests` and
  `TutorialTests` pass unchanged. Generated scenes and materials not committed.
- Characters do not exist yet: use the placeholders of TDD 8f.1 (capsules moved by code) and say so in the report.
- Commit and push work in progress at every green compile after a meaningful step. PR to `feature/M12-arms` (playbook
  body). No merging.
- Keep `C:\Users\jayme\source\repos\dry-run\Builds\session.lock` fresh: `<ISO time> agent m12-melee: <what>`.

## REPORT

Playbook format, plus: every rule of GDD 15.8a to 15.8d you had to judge; what waits for the characters.
