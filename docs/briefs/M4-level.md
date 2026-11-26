# M4 brief: level (L1 security and escape pass)

Read `Tools/ci/AGENT_PLAYBOOK.md` first and follow it. Design: `docs/GDD.md` 13.3 to 13.7, 13.11, 13.12. Contract: `docs/TDD.md` 8d.

## YOUR PACKAGE

| | |
| --- | --- |
| Worktree, branch | `level`, `feature/M4-level`, base and PR target `feature/M4-escalation` |
| Tickets | M4.11 (#129), M4.08 (#60); placement for M4.04, M4.05, M4.06 |
| Owns | `Editor/JewellerBuilder.cs`, `SecurityPass.cs`, `EscapePass.cs`, `EncounterAudit.cs`, `LevelSnapshot.cs`; `Scripts/Heist/IntelPlacement.cs`, `IntelSubject.cs`; `Scripts/UI/PlanBoard.cs` (markers for Sensor, Panel, Maglock, HidingSpot only); `docs/LEVEL_JEWELLER.md`; `HeistTests.Scene_Is_Wired_*`, `HeistTests.Taking_Every_Item_*`, `RouteTests`, `LockPassTests`, `DayPassTests`, `IntelTests`, `IntelConsistencyTests`, `JewellerTests`; new `SecurityPassTests`, `EscapePassTests` |
| Not yours | Behaviour of anything you place (alarm, guards, police: stubs until they merge). `RoomGraph` and its builder fill are complete. `RouteSolver` is the qa wave's |

## TICKETS

M4.11 L1 security pass. Acceptance: no silent entry without a scouted fact.
- `SecurityPass.Apply`: under `Level/Security/Alarm` the `AlarmPanel` (utility, beside the fuse box, `standbyBattery`
  false), one `Sensor` per zone of GDD 13.3 (Z1 to Z7; Z2 `entryRoute`; Z7 `Silent`), the `Keypad` (corridor west
  wall by the back door, about 3.6, 1.4, 13.8), the closing checklist with `AlarmCodeNote` on the staff room board
  beside the rota, the guard's `PanicButton` on `Level/Security/Guard`, a `GlassPane` and a `Shutter` per shop window.
  `Maglock` on the stockroom and strong room door objects, a `BreakGlass` on each egress side.
- Loot: one display watch, 1,500, on the east window bed; a showcase lock (tier 1, keyLevel 1) on the bed's back
  panel; reach from the street only through the smashed pane, from inside through the showcase. Total 55,000.
- Intel (`IntelPlacement`, `IntelSubject.Describe`): sensors (kind Sensor, 4 m), keypad (Panel, close-only: zone list,
  "BATTERY FAULT"), checklist (Note, close-only: code 2481 and "checked at closing: front door, back door"), maglocks
  (Maglock, 4 m), hiding spots (HidingSpot). Lock facts of contact and reader doors gain "contact" or "card reader,
  alarmed". Every new subject observable legitimately or by trespass (OBSERVABILITY audit); board markers drawn.
- Audit: the night spawn and the street walk to each entry are outside every camera cone through glass (M4.15 makes
  cameras see through it); list the shop-window sightlines in `Builds/encounter.txt`.

M4.08 L1 escape pass. Acceptance: two or more exits per lockdown state.
- `EscapePass.Apply`: `HidingSpot`s of GDD 13.7 (volume, opening on the NavMesh, room), `PolicePost`s of 13.5
  (stage 1: street front, alley opposite the back door; stage 2: side-passage street mouth, alley east; stage 3: entry
  posts at the front door). Car stand points for each stage at the street.
- ESCAPE audit section, build fails otherwise: for every room and each state (no lockdown; lockdown powered;
  lockdown unpowered) at least 2 distinct exits reachable by hand, counting card doors as passable (he came through),
  held maglocks as blocked unless a break-glass is on his side, grilles as blocked. At stage 2 every exit inside some
  post's cone (with its sweep) within 15 m; at stage 1 at least one exit outside every cone.

## TESTS (level scene, `Bot` for every player move; components may be stubs on your branch)

| Test | Mutation it must catch |
| --- | --- |
| Security pass matches the GDD zone table: each zone's device, door, mode, kind | A zone missing or on the wrong door |
| Every entry has a sensor; the only zone with an entry delay is the back door | Front door made entry route |
| Display watch reachable from inside via the showcase only with a tool or the L1 card; not from the street with the pane whole | Reach through glass |
| Every new intel subject is learned from its audit stand by a walking `Bot` | Subject unobservable |
| ESCAPE audit: remove the strong room break-glass in a copy of the data and the audit fails | Audit does not check break-glass |
| Rewritten `RouteTests`: prepared routes A, B, C of GDD 13.12 played from the street, seconds against the solver; the crowbar window route: alarm at the pane, strong room held after lockdown (asserts hold once alarm merges) | |
| Rewrites listed in TDD 8d for your tests | |

Snapshot every room you changed; look at them (lesson 5). Report in the playbook format, plus: positions you moved
from the GDD and why, and the ESCAPE table.
