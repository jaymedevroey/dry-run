# M12 brief: threat (people under a gun)

Read `Tools/ci/AGENT_PLAYBOOK.md` first and follow it. Design: `docs/GDD.md` 15.8 (all of it), 15.8c "Seen" row, 15.8d (checks, all of it), 15.10 (evidence and
alarm sources), 15.15 (L1 people), 13.6, 13.13 #16. Contract: `docs/TDD.md` 8f (the threat row of 8f.3; 8f.4: you own
`Guard.cs` and `Civilian.cs` in wave 1). Starts after stubs. The largest AI package; if it does not fit one session,
push work in progress and report exactly what remains.

## YOUR PACKAGE

| | |
| --- | --- |
| Worktree, branch | `m12-threat`, `feature/M12-threat`, from `feature/M12-arms`; PR target `feature/M12-arms` |
| Tickets | M12.05 |
| Owns | The threat row of TDD 8f.3 |
| Not yours | Police, ballistics bodies (use the stub `Ballistics` and `Wounds` from step 0), the HUD, the day run (wave 2: by day you build the reactions and test them in a day `TestWorld`, without the robbery mode) |
| First | Full suite; `PreparedRunTests` and the guard lap times recorded |

## TICKET

M12.05 People under a gun. Acceptance: every cell of the GDD 15.8 role table holds for a weapon recognised, covered or
not, a command, control lost, an identified shot and a shot person in view; buttons and pendants raise the right alarm
with the armed class; restraints, spray, CEW and bean bag work; with no weapon drawn every existing behaviour is
unchanged.

- `Compliance` on every `Guard` and `Civilian`: recognition (meter at least 0.4 with a drawn weapon, 15 m; a mask by
  day), startle 1.0 s, covered (`ThreatEmitter.Covers`), control and its timers, prone, cowering, fleeing, restrained,
  the role table. A person with `Wounds` Down or worse does nothing.
- Guard: new states Comply, Flee, Restrained, Incapacitated, Down. Flee goes to the nearest exterior exit not past the
  player and opens it (Z1 trips, Z2 delays: the existing panel does it); the pendant (silent, armed) 1.0 s after
  recognising when not covered; no chase while a weapon is recognised. Man-down: lying 45 s gives a silent alarm
  (Burglary class unless armed already); seated restrained is not lying; a taken pendant reports nothing.
- Civilians by day: the role rows; the bang-heard look (glass, hammer, a suppressed shot outside 6 m) walks the nearest
  staff member to the doorway; staff press only uncovered and unobserved (the player's camera frustum and a clear line
  is "observed"); the day guard backs out of the front door.
- `ThreatEmitter` (`[PlayerPart(800)]`): G shouts (Voice noise 8 m through `Noise.Emit` with `NoiseSource.Voice`),
  "Down" or "Open it" (staff walk to the lock and open it: case 4 s, till 3 s, card door 2 s; the M12.08 dayrun package
  wires the day locks, you expose `Compliance.Open(target)` and test it on a test lock); E on a prone, compliant or
  incapacitated person restrains (4 s, 6 per run); E on a restrained or compliant guard takes the pendant (2 s); hold M
  toggles the mask (`Inventory.HasMask`); `Threat.Prompt` for the HUD.
- Pendant: man-down (lying 45 s), no-motion (still 90 s, 15 s vibration a conscious wearer cancels, alarm at 105 s);
  a taken pendant reports through the player: no-motion unless he moves once every 90 s, and the checks.
- `GuardChecks` (new, `Scripts/Arms/GuardChecks.cs`, yours): GDD 15.8d. Alone (L1): every 120 s from night start the
  device vibrates; a free conscious guard presses OK with no change to his round; a miss gives a silent alarm at
  check + 20 s. The player holding the pendant answers with E while it vibrates. A net (test world with three guards,
  for L2 and L3): roll call 10 s apart, 15 s grace, two more calls, the nearest guard sent (Respond) and all vigilant,
  the alarm (Armed) if not answering within 60 s or found lying; a radio answer needs the call word (`GuardChecks.CallWord`),
  a wrong one sends the nearest guard at once.
- A person lying (unconscious, down, restrained, dead) is noticed on sight at once by every guard, officer and member of
  staff (the cone and range, no meter) and by a monitored camera (silent alarm after 2 s, panel set): reactions of 15.8c.
- Restrain (ties, 4 s; also on an unconscious person) and gag (tape, E 1 s more) are two acts; a tied, ungagged person
  who is conscious shouts (Voice 12 m every 5 s), gagged 2 m.
- `WorldState`: armed evidence (`Evidence.armed`, a restrained, wounded or dead person) makes the guard press (armed)
  and flee instead of Search.
- Ledger: set `weaponRecognised`, `violence` (restrained, sprayed, tased) and `HeistState.UpgradeIncident(Armed, ...)`
  when the fact happens.

## TESTS (`ThreatTests`, `ComplianceTests`; L1 at night for the guard, a day `TestWorld` for the day people)

| Test | Mutation it must catch |
| --- | --- |
| Holstered weapon in the guard's view: he chases as today; drawn: he presses (silent, armed) at startle + 1.0 s and flees | Recognition without a drawn weapon |
| Covered at 8 m within 10 deg: he complies, no pendant; at 12 m: flees | Cover ignoring range |
| He flees through the front door with the panel set and powered: loud Z1 at once; through the back: the 30 s delay | Flight ignoring the panel |
| Commanded down, restrained prone: man-down silent alarm at 45 s; seated: none at 120 s; pendant taken: none | Man-down on a seated guard |
| Control: commanded, out of view 6 s: lost; in view, 20 s: lost; re-command resets | Permanent control |
| Shop assistant uncovered within 1.5 m of the till button presses in 1.5 s; covered: does not; observed: does not | Press while covered |
| A shot person in view halves control; customers flee when the exit is closer than the player | No panic |
| Spray: guard blinded 30 s and still presses his pendant; CEW: no press while incapacitated or dazed; restrained inside 15 s: no press | CEW stopping the pendant for ever |
| Armed evidence (a casing at 4 m) on his round: press (armed) and flee | Casing as weak sign |
| Checks at 120 and 240 s: the guard answers, his lap unchanged to the frame | A check that stops him |
| Guard removed from play (`Wounds.KnockOut` from the test) right after a check, pendant on him: man-down at 45 s; pendant taken and carried, check not answered: alarm at check + 20 s; answered by the player: none | The device answering for itself |
| Three-guard net: one silent: the nearest is sent after 15 + 30 s, alarm within 60 s of arriving if he lies there; a wrong call word sends him at once | Net without consequence |
| A tied guard on the floor in the corridor: a second guard (test world) and a monitored camera notice him at once | A meter on a body |
| Without any weapon in the run: `PreparedRunTests` and the guard laps unchanged | Compliance changing the patrol |

## FINISH

- Compile check clean; rebuild the level; full PlayMode suite green on your worktree with the baseline count plus your
  tests. Without a weapon in the loadout, `PreparedRunTests`, `BlindRunTests`, `RecoveryTests` and `TutorialTests`
  pass unchanged. Generated scenes and materials not committed.
- Commit and push work in progress at every green compile after a meaningful step. PR to `feature/M12-arms` (playbook
  body, `Refs` the ticket's issue once it exists). No merging.
- Keep `C:\Users\jayme\source\repos\dry-run\Builds\session.lock` fresh: `<ISO time> agent m12-threat: <what>`.

## REPORT

Playbook format, plus: the role table as built (one row per role, what you had to judge); any case where the guard's
flight broke an existing test, and the fix.
