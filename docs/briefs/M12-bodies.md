# M12 brief: bodies (carry, hide) and blood

Read `Tools/ci/AGENT_PLAYBOOK.md` first and follow it. Design: `docs/GDD.md` 15.8c (all of it), 15.10 (evidence, DNA),
13.7 (hiding). Contract: `docs/TDD.md` 8f (the bodies row of the wave 2 table in 8f.3; 8f.4: `HidingSpot.cs`).
Starts after wave 1 merged; runs beside melee (rebase on it before your PR if it merged first).

## YOUR PACKAGE

| | |
| --- | --- |
| Worktree, branch | `m12-bodies`, `feature/M12-bodies`, from `feature/M12-arms`; PR target `feature/M12-arms` |
| Tickets | M12.19, M12.20 |
| Owns | The bodies row of TDD 8f.3 |
| Not yours | Who falls (melee, ballistics), the reactions to a person seen lying (threat built them: you make sure carried and hidden people are seen or not by those rules) |
| First | Full suite |

## TICKET

M12.19 Carry and hide. Acceptance: a person unconscious, down, restrained or dead can be lifted (hold E 2 s), carried
(1.6 m/s, crouched 1.0, + 2 m stride noise, no weapon or tool), put down silently (E 1 s) or dropped (4 m), and hidden in
a 13.7 spot whose stance fits, one per spot; hidden, he is seen only from 1.0 m of the opening or by a check; the entry
team finds every hidden person.

M12.20 Blood. Acceptance: every row of the 15.8c blood table exists with its size and notice range, as evidence the
guard, staff, officers and the entry team notice; footprints lead from a pool; a bloodied player is recognised at 6 m;
the player's own blood sets `Ledger.dnaLeft`.

- `Carry` (`[PlayerPart(870)]`): the carried person's capsule rides a shoulder transform (placeholder until characters);
  colliders off while carried; doors by hand only.
- `HidingSpot.Occupant`: concealment and `Check` as for the player; the player cannot hide in an occupied spot.
- `Blood`: spatter decals behind a hit along the shot (sizes by round and blow), pools growing over 30 s by state,
  trails (3 m Wounded, 1 m Critical or carried), smears on a drag off a pool, 5 footprints over 4 m after the player
  steps in a pool, the bloodied flag on the player (hit or struck someone within 1.5 m, carried a bleeding person); all
  on the `Evidence` pools (128 decals shared with holes; oldest recycled, never one in a guard's current view).

## TESTS (`BodyTests`, `BloodTests`)

| Test | Mutation it must catch |
| --- | --- |
| Lift 2 s, carry 1.6 m/s, stride noise + 2 m, no fire while carrying | Weapon use while carrying |
| Hidden in the staff locker: the guard walks past at 1.5 m and does not notice; at 1.0 m of the opening he does | Hidden bodies seen through doors |
| A second person cannot go into an occupied spot; the player cannot hide in it | Two per spot |
| Entry team sweep finds every hidden person | Team skipping occupied spots |
| Spatter 0.2 m handgun, 0.4 m slug at 3 m; pool 0.6 / 1.0 / 1.2 m after 30 s | Pool at full size at once |
| Footprints: 5 within 4 m after a pool; the entry team noticing them goes to the spot they lead to | Prints not evidence |
| Bloodied player seen by staff at 6 m by day: weapon recognised | Bloodied flag ignored |
| Player wounded at the scene: `dnaLeft`, heat +2 | DNA missing |

## FINISH

- Compile check clean; rebuild the level; full PlayMode suite green with the baseline count plus your tests. Without a
  weapon, a blow, a carry or a hostage in the run, `PreparedRunTests`, `BlindRunTests`, `RecoveryTests` and
  `TutorialTests` pass unchanged. Generated scenes and materials not committed.
- Characters do not exist yet: use the placeholders of TDD 8f.1 (capsules moved by code) and say so in the report.
- Commit and push work in progress at every green compile after a meaningful step. PR to `feature/M12-arms` (playbook
  body). No merging.
- Keep `C:\Users\jayme\source\repos\dry-run\Builds\session.lock` fresh: `<ISO time> agent m12-bodies: <what>`.

## REPORT

Playbook format, plus: every rule of GDD 15.8a to 15.8d you had to judge; what waits for the characters.
