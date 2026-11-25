# Dry Run - todo

## Decisions (25-11-2026)

- Serious tone, look inspired by Rob Run; not the goofy style of Tandem Heist
- Single player first, first-person camera
- Contained missions (one building), systemic rather than scripted, no open world
- Separate project from Tandem Heist, Unity 6000.4.8f1 + URP
- Greybox until planning a heist is fun; the look comes after that

## Step 1: greybox level, first-person controller, interaction

Code is written and compiles. Nothing below has run in the editor yet: the Unity licence on this
machine has expired and Unity Hub is signed out, so batch mode exits with code 198.

- [x] Project scaffold: Unity 6 URP project, assemblies, English docs, git
  Check: all three assemblies compile with Unity's Roslyn, zero errors and warnings (Builds/compile-check.ps1)
- [ ] Batch mode opens the project and imports cleanly
  Check: build.log without errors (blocked on the licence)
- [ ] First-person controller (walk, sprint, crouch, look) behind an input abstraction
  Check: ControllerTests pass (speed, crouch under a low ceiling, look clamp)
- [ ] Interaction: doors that open away from you, ladder, roof hatch, basement window
  Check: Traversals_Work_In_Both_Directions and Door_Refuses_To_Close_On_The_Player pass
- [ ] Greybox jeweller generated from layout data: 12 rooms, 4 entrances
  Check: Builds/audit.txt is empty (no opening on a wall post, every room on the NavMesh)
- [ ] Every room reachable through every entrance, played through real input
  Check: Front_Door / Back_Door / Roof_Hatch / Basement_Window _Reaches_Every_Room pass
- [ ] Stairs feel smooth
  Check: Stairs_Are_Smooth_Both_Ways passes (under 5% airborne frames)
- [ ] Visual check of floor plans and one view per area
  Check: snapshots in Builds/Snapshots looked at, problems fixed or listed in the review

## Step 2: guards and cameras

- [ ] Guards with sight, hearing and patrols that investigate
- [ ] Cameras with a view cone, tied to a security room
  Check: detection is predictable; you can always tell why you were seen

## Step 3: locks, tools, power

- [ ] Lock picking (slow, quiet), key cards (steal first), forcing (fast, loud)
- [ ] Fuse box: cameras off, a guard comes to look
  Check: every door has at least two ways through

## Step 4: casing and planning

- [ ] Daytime casing visit, floor plan with your own markers, loadout within a budget
  Check: what you note during the day is true at night

## Step 5: alarm, police, escape

- [ ] Alarm starts a clock until the police arrive; loot slows you down
  Check: a failed plan can still be salvaged

## Done when

The jeweller can be cracked in at least three substantially different ways, none of them
pre-programmed, and when a plan fails you can point at your own mistake afterwards.

## Review 1 (25-11-2026): written, not yet run

**Changed:** new project. Runtime: first-person controller behind `IInputSource`, interactor, doors,
traversal links (ladder, hatch, window), room volumes, placeholder HUD. Editor: data-driven
`JewellerBuilder` (walls derived from room edges, posts at corners, NavMesh bake, reachability audit)
and `LevelSnapshot`. Tests: 4 controller tests and 8 level tests driven by a bot through real input.

**Tested:**
- Compiles: runtime, editor and test assemblies, zero errors and warnings, using Unity's own compiler.
- Layout data checked outside Unity (Builds/layout_check.py, parses the builder): rooms do not overlap,
  every opening sits in a wall and clear of posts, every room connects to the outside through doors,
  room anchors are clear of walls and props. It caught one real problem (kitchen counter in front of
  the staff room door), now fixed.

**Not tested:** everything that needs the editor. The level has never been generated, the NavMesh
never baked, and no PlayMode test has run. Treat the controller feel, the traversals and the bot
as unproven until the tests pass.

**Risks to look at first once the editor runs:**
- The test bot is the most complex untested piece; a failing reachability test may be the bot, not the level.
- Stair ramp is 40 degrees against a 45 degree limit.
- NavMesh agent radius 0.35 leaves a 0.4 m strip in a 1.1 m doorway.
- Open door leaves are triggers, so you can walk through an open leaf. Deliberate, but check how it looks.
