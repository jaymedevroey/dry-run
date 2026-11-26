# M12 brief: hostage (take, hold, barricade)

Read `Tools/ci/AGENT_PLAYBOOK.md` first and follow it. Design: `docs/GDD.md` 15.8a (all of it), 15.9 (ROE, the 0.5 m
line-of-fire rule), 15.10 (heat). Contract: `docs/TDD.md` 8f (the hostage row of the wave 2 table in 8f.3; 8f.4: you
own `Compliance.cs`, `PoliceResponse.cs`, `PoliceOfficer.cs`, `ArmedTeam.cs` in wave 2). Starts after wave 1 merged.
An AI package: if it does not fit one session, push work in progress and report exactly what remains.

## YOUR PACKAGE

| | |
| --- | --- |
| Worktree, branch | `m12-hostage`, `feature/M12-hostage`, from `feature/M12-arms`; PR target `feature/M12-arms` |
| Tickets | M12.18 |
| Owns | The hostage row of TDD 8f.3 |
| Not yours | The ROE itself (`ArmedResponder`, police): the shield comes from its 0.5 m clearance, do not add a hostage case to it; carrying (bodies) |
| First | Full suite; `ArmedPoliceTests` results recorded |

## TICKET

M12.18 Hostages. Acceptance: GDD 15.8a holds: take (hold E 1.5 s, one-hand weapon, compliant, prone or restrained
person, never an officer), hold (0.4 m ahead, 1.0 m/s, "Open it" through him), secure, release (he reports to the
police); the shield works only through the line-of-fire rule plus the 10 m precision exception; the barricade
(declaration triggers, containment, harm ends it within 10 s, release resumes armed class, deliberate entry at 600 s,
negotiator, roadblocks); the van refuses a hostage; heat +2.

- `Hostage` (`[PlayerPart(880)]`): the held capsule moved by code (placeholder until characters), its colliders on so
  it blocks lines and takes hits; `Compliance` states Held and Secured; control rules of 15.8 for an unrestrained one.
- `Barricade`: `HeistState.DeclareBarricade`; `PoliceResponse` containment and the deliberate entry; negotiator calls on
  the shop phone (an `IHoldInteractable` placed by the level package's data: report if it is missing); roadblocks;
  officers follow a player with a hostage at 5 m and keep challenging.
- `ArmedTeam`: the precision rule (10 m, at least half the head clear, player aiming at the hostage or an officer).
- `Getaway`: refuses while a hostage is held; after the roadblocks a drive-off is Arrested at the roadblock.

## TESTS (`HostageTests`)

| Test | Mutation it must catch |
| --- | --- |
| Take with a pistol: held; with the rifle drawn: refused; an officer: refused | Long guns holding a hostage |
| Patrol officer facing a player holding a hostage and aiming at him: no shot; the player steps out from behind: fire within 0.6 s | A shield that makes him immune, or none |
| 3A at 8 m, head clear, aiming at the hostage: one precision shot; at 12 m: none | Precision at any range |
| Declared by an officer's sight; no entry for 600 s; harm at 200 s: entry within 10 s (W12) | Entry ignoring harm |
| Negotiator at +60 s, then every 120 s; three answers: deliberate entry at +960 s; a fourth adds nothing | Unlimited delay |
| Roadblocks at +60 s: a drive-off after is Arrested; before, seen: Identified | Escape after the roadblocks |
| The van refuses while one is held | Kidnap getaway |
| W11 strategies (wait, negotiate, walk out, release all): none Clean or Hot; heat 5 on every drive-off | A hostage as a way out |

## FINISH

- Compile check clean; rebuild the level; full PlayMode suite green with the baseline count plus your tests. Without a
  weapon, a blow, a carry or a hostage in the run, `PreparedRunTests`, `BlindRunTests`, `RecoveryTests` and
  `TutorialTests` pass unchanged. Generated scenes and materials not committed.
- Characters do not exist yet: use the placeholders of TDD 8f.1 (capsules moved by code) and say so in the report.
- Commit and push work in progress at every green compile after a meaningful step. PR to `feature/M12-arms` (playbook
  body). No merging.
- Keep `C:\Users\jayme\source\repos\dry-run\Builds\session.lock` fresh: `<ISO time> agent m12-hostage: <what>`.

## REPORT

Playbook format, plus: every rule of GDD 15.8a to 15.8d you had to judge; what waits for the characters.
