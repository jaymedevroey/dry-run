# M12 brief: police (armed response, rules of engagement, the player's wounds)

Read `Tools/ci/AGENT_PLAYBOOK.md` first and follow it. Design: `docs/GDD.md` 15.7 (player rows), 15.9 (all of it),
15.10 (outcomes), 13.5. Contract: `docs/TDD.md` 8f (the police row of 8f.3; 8f.4). Starts after stubs. The combat-AI
package; if it does not fit one session, push work in progress and report exactly what remains.

## YOUR PACKAGE

| | |
| --- | --- |
| Worktree, branch | `m12-police`, `feature/M12-police`, from `feature/M12-arms`; PR target `feature/M12-arms` |
| Tickets | M12.06 |
| Owns | The police row of TDD 8f.3 |
| Not yours | People (threat), shots' bodies (ballistics: use the stub `Fire`), the HUD |
| First | Full suite; `PoliceTests`, `RecoveryTests`, `BlindRunTests` results recorded |

## TICKET

M12.06 Armed police. Acceptance: the GDD 15.9 example table reproduces within 1 s per stage; in armed class officers
contain, challenge and engage by the ROE table and never fire at an unarmed, surrendered or fleeing-holstered player;
the 3A team enters at its time; the player's wounds end the night as Arrested (shot) or Killed; every burglary-class
number of 13.5 is unchanged.

- `PoliceResponse`: stage times by `HeistState.Incident` (`WeaponRules.StageSeconds`); the upgrade rules of 15.9 on
  `IncidentUpgraded`; no entry before 3A in armed class; paramedics 60 s after the entry team.
- `PoliceOfficer`: Contain (pistol drawn, to `PolicePost.cover` when the post has one, else the post), Challenge
  ("Police! Drop it!", Voice 15 m, 2.0 s), Engage (pairs: 0.25 s, 0.8 s gap; reaction 0.6 s; spread 1.5 deg; fires
  through `Ballistics.Fire` with `WeaponRules` and a police pistol `WeaponStats`: JHP, torso 3), Arrest (13.5; in pairs
  3 s after a kneel in armed class). The threat test is the player's state, read every frame: weapon in hand
  (`WeaponHandler.Drawn` not holstered), aim within 15 deg of an officer or a person within 25 m, a shot fired, facing
  within 45 deg. Every shot an officer fires logs `[DryRun] Officer <name> fired: <reason>`. Never fire while any person other than
  the player is within 0.5 m of the line of fire (this is the human shield of GDD 15.8a; no special case). Put the target
  test, the clearance, pairs, reaction and spread in `Scripts/Arms/ArmedResponder.cs`, parameterised, so the L2 and L3
  armed guards (GDD 15.9a, built in M7 and M8) reuse it with their own rules.
- `ArmedTeam` (3A): 4 officers (shield and pistol, three carbines: 5.56, torso 4, spread 0.6, reaction 0.35), plates;
  keyholder, front door, room graph order, 2.0 m/s, a distraction device into an unseen room when the player is armed
  (blind and deaf 3 s within 6 m; 170 dB through `Noise`), hiding spots 1.5 s.
- `PlayerWounds` (`[PlayerPart(720)]`): the player's `Wounds` (vest from `Inventory.HasVest`); Wounded effects through
  `FirstPersonController` modifiers exposed by `WeaponHandler` (report if you need your own); Down or Critical:
  `HeistState.Arrest` with `Ledger.playerShot`; Dead: `HeistState.Kill`.
- `Surrender`: hold X 1 s: the weapon drops (an `Evidence` dropped weapon), kneel, officers stop firing.

## TESTS (`ArmedPoliceTests`, `IncidentTests`; L1 at night, `TestWorld.DisarmAlarm` where the panel is not the subject)

| Test | Mutation it must catch |
| --- | --- |
| The four rows of the 15.9 example table (raise the signals directly) | Burglary times in armed class |
| Upgrade at 200 s of a burglary night: stage 3 becomes 3A at 500 s; nobody enters before | Patrol entry after an upgrade |
| W7, twelve ROE cases: unarmed standing, unarmed running, holstered running, surrendered, weapon lowered and facing away, weapon drawn facing (challenge then fire after 2 s), aiming at an officer at 10 m (fire within 0.6 s), aiming at a customer, firing at a wall, aiming at an officer at 30 m (challenge only), 3A reaction 0.35 s, surrender mid-engagement (fire stops within one pair) | Any shot at the first four; no shot at the threat cases |
| Player hit by a patrol pistol, no vest: Down, Arrested (shot); with vest: Wounded and plays on | Armour ignored |
| Two carbine torso hits: Dead, Killed, heat +3 | Killed as Arrested |
| A non-player dead: Killing, payout 0, heat 5 | Killing paying |
| A customer 0.4 m from the line between an officer and an aiming player: no shot; he steps clear: fire within 0.6 s | Shooting through bystanders |
| `ArmedResponder` with guard rules (fire only when threatened, never on a challenge alone): a challenged, non-complying, non-aiming player is not shot | Police rules leaking into guards |
| Burglary class: `PoliceTests` and `RecoveryTests` unchanged | Armed postures without an armed incident |

## FINISH

- Compile check clean; rebuild the level; full PlayMode suite green on your worktree with the baseline count plus your
  tests. Without a weapon in the loadout, `PreparedRunTests`, `BlindRunTests`, `RecoveryTests` and `TutorialTests`
  pass unchanged. Generated scenes and materials not committed.
- Commit and push work in progress at every green compile after a meaningful step. PR to `feature/M12-arms` (playbook
  body, `Refs` the ticket's issue once it exists). No merging.
- Keep `C:\Users\jayme\source\repos\dry-run\Builds\session.lock` fresh: `<ISO time> agent m12-police: <what>`.

## REPORT

Playbook format, plus: the ROE log of the twelve cases; the 15.9 table as measured.
