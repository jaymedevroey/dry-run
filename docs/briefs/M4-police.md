# M4 brief: police

Read `Tools/ci/AGENT_PLAYBOOK.md` first and follow it. Design: `docs/GDD.md` 13.5. Contract: `docs/TDD.md` 8d.

## YOUR PACKAGE

| | |
| --- | --- |
| Worktree, branch | `police`, `feature/M4-police`, base and PR target `feature/M4-escalation` |
| Tickets | M4.05 (#57) |
| Owns | `Scripts/Heist/PoliceResponse.cs`, `PoliceOfficer.cs`; `HeistTests.Alarm_Starts_The_Police_Timer_And_Expiry_Fails_The_Run`; the `PoliceTimer` assertions in `SessionTests.Day_Has_No_Alarm_And_No_Loadout_Screen` and `Planning_Runs_Nothing_Of_The_Mission`; new `PoliceTests` |
| Not yours | Post positions (level: `PolicePost` via `EscapePass`), the ladder and outcome (ladder: it reads your `Stage` and `PlayerSeen`), `Sight` and `HidingSpot` behaviour (guards). `PolicePost`, `RoomGraph`, `Door.HeldShut` are complete |

## TICKETS

M4.05 Police response. Acceptance: stages on schedule; exits contested.
- Remove the M1 45 s timer from `PoliceResponse`: no run ends on a timer. Keep `policeSeconds` and `PoliceTimer`
  compiling (PoliceTimer may report seconds to the next stage); the qa wave deletes them.
- Clock from the first `AlarmRaised` of the night: `Stage` becomes 1, 2, 3 at `EscalationRules.StageSeconds(stage,
  Session.Heat)`; a later alarm does not restart it. `SinceAlarm` counts with `Time.deltaTime` only.
- At each stage spawn one `PoliceOfficer` per `PolicePost` of that stage (`PostsFor`), at the street end of the
  level (a car stand point the level gives on its stage-1 post), walking to the post. Bodies on the player layer
  like guards (sight passes through people); NavMeshAgent added at runtime, `AgentWalker` with every key.
- Perimeter officer: stands at the post looking around +-`sweep` (period 8 s, phase from his own spawn time, not the
  global clock). `Sight.CanSee` with `OfficerFov`, `OfficerRange`. Seen: run at `OfficerRun` to the LKP; arrest at
  `OfficerCatch` with a clear line: `HeistState.Arrest("The police")`. 4 s unseen: back to the post.
- Entry team (stage 3): keyholder unsets the panel (`AlarmPanel.Instance?.ForceDisarm()` is acceptable), the team goes
  in by the front door and sweeps `RoomGraph.Instance.Nearest("Showroom", all)` in order, walking to each room anchor,
  `HidingSpot.Check` on every spot in that room, arresting on sight. Perimeter posts stay.
- `PlayerSeen`: any officer has the player in sight this frame.

## TESTS (level scene, `Bot` for the player; posts may come from a test fixture until the level package lands)

| Test | Mutation it must catch |
| --- | --- |
| Alarm at t 0: nothing at 59 s, stage 1 officers at 60 s, stage 2 at 150, stage 3 at 240; heat 3 gives 45, 112.5, 180 | Stage times off, or a timer fail remains |
| The run does not end at 45 s or at any stage time without an arrest | Old timer left in |
| Officer at a post sees the player at the back door through the alley and arrests him | Officers blind |
| Player out of sight for 4 s: the officer goes back to his post | Officer omniscient |
| Stage 3 team finds a player hidden in the office desk by checking it | Team skips hiding spots |
| An officer never passes a held (maglocked) door | Officers ignore `HeldShut` |
| `PlayerSeen` true only while an officer has the line | Always true after a sighting |
| Rewrites listed in TDD 8d for your tests | |

Full suite green. Report in the playbook format, plus: measured stage times and arrival positions.
