# M4 brief: qa wave (after alarm, guards, ladder, police and level are merged)

Read `Tools/ci/AGENT_PLAYBOOK.md` first and follow it. Design: `docs/GDD.md` 13.10, 13.12. Contract: `docs/TDD.md` 8d.

## YOUR PACKAGE

| | |
| --- | --- |
| Worktree, branch | `qa`, `feature/M4-qa`, from `feature/M4-escalation` after the five merges; PR target the same |
| Tickets | M4.09 (#61), M4.12 (#130), M4.13 (#131) |
| Owns | `Editor/RouteSolver.cs` and `RouteLayout` in `JewellerBuilder.cs`; new `RecoveryTests`, `BlindRunTests`; removal of `HeistState.policeSeconds`/`PoliceTimer` and `PoliceResponse.policeSeconds` once nothing uses them; integration fixes anywhere, each reported with its file and owner |
| First | Full suite on the integration branch. Every failure is an integration bug (lesson 13): fix or report before new work |

## TICKETS

M4.13 Route solver approach classes. Acceptance: 3+ classes per target; no quiet full take without scouted knowledge.
- Label each solution with the `ApproachClass` of the method on the target's innermost barrier (GDD 13.10): forcing
  tool: Force; pick: Finesse; card or code got at night: Access; anything from the day: Preparation.
- Resources gain an origin: Night (cards, the guard's card, code notes read at night) or Day (code read by day,
  opening left ajar, card taken by day, battery fault plus fuse box for the power route).
- Sensors become gate and node properties; a solution is quiet when it trips none (code unsets the panel; power
  route kills it; an omitted zone is silent; a valid card on a Z6 door is silent). Blind mode: no Day resources.
- Build fails if a target has fewer than 3 classes, or if any quiet solution set that takes all targets uses no Day
  resource. `Builds/routes.txt` gains the class table and the blind and prepared summaries.

M4.12 Blind-run suite. Acceptance: best blind run under 25% of the take; prepared routes take it all.
- `BlindRunTests`: `Session.Begin(Night)`, no intel, no plan, street start. For the entries front door (the
  definition) and back door (the worst case in GDD 13.12), and each loadout within the 4,000 budget that differs in
  the blind graph, the `Bot` plays a naive greedy run: fastest tool on each lock, nearest target first, leave for the
  van when everything reachable is taken or police stage 1 is less than the walk to the van plus 10 s away.
  Take counts only if he drives off. Assert the best is below 13,750 and matches the solver's blind figure within 1,500.
- Prepared: routes A, B and C of 13.12 played through input, each 55,000, no alarm.
- Mutations: unarm Z6 (best blind run must exceed the cap and the test fail); give the panel a battery (route C fails).

M4.09 Recovery suite. Acceptance: all escapable.
- Five probe points, each an alarm raised by play, then the `Bot` escapes with a partial take: front door forced
  (loud); seen by the showroom camera (silent); stockroom door forced, player in the secure wing (loud, lockdown:
  break-glass out); drilling the safe (silent); seen by the guard in the corridor (loud, chase). Exit before stage 1
  or past a post's sweep; result Hot or Pursued, never Arrested.
- Mutation: remove the break-glass from the secure wing data and probe 3 must fail.

## REPORT

Playbook format, plus: the class table per target, the blind table measured against GDD 13.12, the five recovery
times, every integration fix with file and owner, and anything in the design that play contradicted.
