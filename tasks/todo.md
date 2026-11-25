# Dry Run - todo

## Decisions (25-11-2026)

- Serious tone, look inspired by Rob Run; not the goofy style of Tandem Heist
- Single player first, first-person camera
- Contained missions (one building), systemic rather than scripted, no open world
- Separate project from Tandem Heist, Unity 6000.4.8f1 + URP
- Greybox until planning a heist is fun; the look comes after that

## Step 1: greybox level, first-person controller, interaction (done 25-11-2026)

- [x] Project scaffold: Unity 6 URP project, assemblies, English docs, git
  Check: batch mode opens and imports with zero compile errors or warnings
- [x] First-person controller (walk, sprint, crouch, look) behind an input abstraction
  Check: ControllerTests pass (speed, crouch under a low ceiling, look clamp)
- [x] Interaction: doors that open away from you, ladder, roof hatch, basement window
  Check: Traversals_Work_In_Both_Directions and Door_Refuses_To_Close_On_The_Player pass
- [x] Greybox jeweller generated from layout data: 12 rooms, 4 entrances
  Check: Builds/audit.txt is empty (no opening on a wall post, every room on the NavMesh)
- [x] Every room reachable through every entrance, played through real input
  Check: Front_Door / Back_Door / Roof_Hatch / Basement_Window _Reaches_Every_Room pass,
  and each asserts that exactly the doors on its routes ended up open
- [x] Stairs feel smooth
  Check: Stairs_Are_Smooth_Both_Ways passes (under 5% airborne frames)
- [x] Visual check of floor plans and one view per area
  Check: 3 plans and 12 eye-level snapshots looked at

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

## Review 1 (25-11-2026): step 1

**Changed:** new project. Runtime: first-person controller behind `IInputSource`, interactor, doors,
traversal links (ladder, hatch, window), room volumes, placeholder HUD. Editor: data-driven
`JewellerBuilder` (walls derived from room edges, posts at corners, NavMesh bake, reachability audit)
and `LevelSnapshot`. Tests: 4 controller tests and 8 level tests driven by a bot through real input.

**Tested:**
- Level generates in batch mode with an empty audit.
- 12 of 12 PlayMode tests pass. The four entrance tests walk the bot into the building through that
  entrance and on to all 12 rooms, then assert that exactly the doors on those routes are open.
- Snapshots checked: plans match the layout data, every area renders, no missing walls or floors.
- Layout data checked outside Unity (Builds/layout_check.py). It caught a counter blocking the staff
  room door before the first build.

**Found and fixed:** the first snapshot after opening a scene rendered washed out; one warm-up
frame is now thrown away.

**Placeholder, not finished:**
- Everything visual is grey boxes with flat ambient light. No art, sound or animation.
- Ladder, hatch and window are scripted moves along a path, not physical climbing.
- HUD is IMGUI text.
- Basement ceilings show the floor colour of the room above.

**Risks and open points:**
- How movement feels (speed, crouch, look sensitivity) is only verified as numbers, not by a person.
- Open door leaves are triggers, so you can walk through an open leaf. Deliberate; revisit if it looks wrong.
- Lids and grates stay open after use and cannot be closed yet. That matters once guards notice things.
- Stair ramp is 40 degrees against a 45 degree limit.
