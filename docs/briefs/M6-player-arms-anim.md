# M6 brief: first-person arms, what the Blender builder delivers (M6.06, #74)

For the Batch11 builder (`art-arms`, `feature/M6-art-arms`). The contract with every reason is `docs/TDD.md` 8e.14;
this page is the checklist to build to without asking. Unity imports the export as it is (`Editor/ArmsPass.cs`): if
the names and data below hold, a re-export drops in with no code change, and the importer fails the build where they
do not.

**Changed 29-11-2026 (integrator's rulings after the round 2 review).** Rest transforms, work placements and work
stances are the art's output: author the body pose first, the tool follows the hand, and publish where it ended up
(`rest_transform_unity_cam`, `sockets`, `stance`). Unity reads them; the tables of section 3 no longer bind you and stay
only as round 2's values. What binds is the framing rule of section 3 and the joint limits you publish (section 4).

## 1. File

| Item | Rule |
| --- | --- |
| One FBX | `Art/Export/Batch11_FirstPersonArms/SK_Player_Arms_A.fbx`: mesh, skeleton, every clip. Tools are never in it |
| Export | As round 1: metres, `FBX_SCALE_UNITS`, scale 1, `axis_forward` Z, `axis_up` Y, `bake_space_transform` off, no leaf bones, primary Y, secondary X, all actions baked, every bone keyed on every frame, step 1, simplify 0, 30 fps, triangulated, tangents, 4 influences |
| Take names | `Crowbar_Rest`, not `SK_Player_Arms_A|Crowbar_Rest`. Mesh data `SK_Player_Arms_A_Mesh` |
| Root | `Root` at the eye (0, 0, 0), identity in every key of every clip: no root motion. Bind space = Unity camera space |
| Bone names | The 43 of round 1 are frozen (never renamed, never reused). New joints may be inserted (the thumb roll: `Thumb_Roll_<S>` between `Hand_<S>` and `Thumb_01_<S>`) |
| Sockets | `Grip_<S>_Socket` under `Hand_<S>`: origin on the tool's grip marker, +Z (Unity) along the tool's `dir`, +Y its `up`, in every clip where that hand holds the tool. Same hand-to-tool relation in every clip of a hold; regrips only in `_RestToWork` / `_WorkToRest` |
| Maps | As round 1 (`_BC` sRGB, `_N` OpenGL, `_MS` R metallic A smoothness, `_AO`), slot `M_Player_Arms_A` |

## 2. Clips (30 fps)

`<Tool>` = `LockPick`, `Crowbar`, `Drill`, `Cutter`. Required: `<Tool>_Rest`, `<Tool>_Work`. The rest are added
round by round; Unity falls back to the static poses until they exist.

| Clip | Frames | Loop | Unity sets its time from | Content |
| --- | ---: | --- | --- | --- |
| `<Tool>_Equip` | 9 | no | raise 0..1 | Up from below the frame into the rest hold; ends on `_Rest` |
| `<Tool>_Unequip` | 6 | no | 1 - raise | From `_Rest` down out of the frame |
| `<Tool>_Rest` | 1 | | static | The rest hold at the ruled rest transform (section 3) |
| `<Tool>_Rest_Idle` | 120 | yes | clock | Grip and finger shifts only (no breathing, no sway: Unity adds those); within 5 mm and 3 deg of `_Rest`; first = last = `_Rest` |
| `<Tool>_RestToWork` | 9 | no | work weight | Rest to the work pose, regrip included; ends on `_Work` |
| `<Tool>_Work` | 1 | | static | Work pose at progress 0, solved from the stance of section 3 |
| `LockPick_Work_Loop` | 48 | yes | clock | Two rake strokes, pivot at the pick's tip in the keyway (handle rocks 6 to 10 deg, tip in and out 2 to 4 mm); left index steady on the tension tool. Within 15 mm and 8 deg of `_Work` at every frame |
| `Crowbar_Work_Progress` | 30 | no | hold progress | Frame 0 = `_Work` (chisel seated); bar end pulled out 20 deg round the bite at the last frame; both fists on the bar. Same clip for 1.5, 2 and 5 s holds |
| `Drill_Work_Progress` | 43 | no | hold progress | Right fist on the capstan knob through 430 deg (one key per 10 deg), the knob where `DrillRig` puts it at that progress; left palm on the column |
| `Cutter_Work_Progress` | 36 | no | hold progress | Right fist on the knob (`Grip_R` on the head) once round the cup (one key per 10 deg), where `CutterRig` puts it; left palm on the boss, fingers over the skirt, thumb on the glass |
| `<Tool>_WorkToRest` | 6 | no | 1 - work weight | Work back to `_Rest` |
| `Cutter_Lift` | 24 | no | clock, once | Disc out on the cup (`DiscFree` at 0.5), lowered out of frame (`SetDown` at 1.0) |
| `Empty_Rest` | 1 | | static | Nothing held, hands out of the frame (round 1's `Empty`) |
| `Empty_Idle` | 120 | yes | clock | Nothing held |
| `Empty_Door` / `Empty_Button` / `Empty_Loot` | 18 / 12 / 24 | no | clock, once | Handle or push plate; index press; both hands take and pull back. Reach to a point 0.55 m ahead on the eye ray |

Holds the work clips must read right at: lock pick 6 s and 14 s; crowbar 1.5, 2 and 5 s; drill 45 s; cutter 8 s.
Drop round 1's `*_RestProposed` actions (the ruled transform is `_Rest` now) and `Rest`.

## 3. Rest transforms and stances

Framing, the rule that binds (judged in the game at 1920 x 1080, `ArmsTests`):

| Frame | Rule |
| --- | --- |
| Rest (55 deg, looking level) | The tool's identifying part (pick's hook, crowbar's claw, drill's carry handle, cutter's cup) 40 px or more inside every edge; the gripping hand readable as a hand holding it (knuckles and thumb in frame); wrist and forearm may be cut by the bottom or right edge; the centre of the screen clear (x 700 to 1220, y 500 to 665 px) |
| Work (55 deg, ruling W) | Fingers, thumb and the tool's working end 40 px or more inside every edge; each forearm crosses the bottom edge in its own half or its own bottom corner (no elbow, upper arm, clavicle or open mesh end in the frame) |
| Drill rest | In the frame: hook grip on the carry bar, the fist and the top of the drill rising from the bottom right. `poses.<Tool>_Rest.out_of_frame_when_level: true` exists for a low carry out of view; default off, no tool uses it |

Sockets: the socket's axes must be the tool's (`forward_unity_cam` = `dir`, `up_unity_cam` = `up`) and its origin the
grip marker of the part that hand holds, in every clip, both hands (round 2's left socket in `LockPick_Work` is 55 mm
from the tension tool's grip where the tool sits in the keyway). `eye_height_m` is over the player's floor, never the
absolute height (round 2's `stance()` writes the key twice; the cutter's came out -0.45). A work clip is right when its sockets are where its `work_transform_unity_cam` puts the grips (Unity reports the gap, `WorkTransformGap`).

Ruling W (29-11-2026): a work pose is a camera-space pose at 55 deg, built like a rest; the game turns its world camera so the world's work point is drawn on your `work_target.screen_px` (TDD 8e.14.6).

Round 2's rest (Unity camera space at the 55 deg view; `at` is the grip marker, the socket's origin), for reference:

| Tool | `at` | `dir` | `up` | Check |
| --- | --- | --- | --- | --- |
| Lock pick, pick | 0.115, -0.085, 0.300 | -0.32, 0.45, 1.0 | 0.3, 1.0, 0.0 | Round 2 (passes the rest framing; round 3 moves it lower and further out) |
| Lock pick, tension tool | 0.104, -0.097, 0.296 | -0.28, 0.41, 1.0 | -1.0, 0.3, 0.0 | In the same fingers |
| Crowbar | 0.20, -0.15, 0.42 | -0.27, -0.88, -0.42 | -1.0, 0.0, 0.6 | Round 2 |
| Drill | 0.26, -0.20, 0.46 | 1.0, -0.05, 0.25 | 0.05, 1.0, 0.1 | Round 2: dir turned a quarter round (no grip on the bar at the contract's) |
| Cutter | 0.12, -0.115, 0.30 | -0.32, 0.10, 1.0 | 0.05, 1.0, 0.0 | Loose fist on knob and head; clear of the edges |

Write the transform each rest clip was solved at as `poses.<Tool>_Rest.rest_transform_unity_cam` (keyed like round 1's
`proposed_rest_transforms_unity_cam`: `"SM_Tool_LockPick_Set[0]": { "at", "dir", "up" }`).

Work poses (ruling W): solve each work clip in camera space at 55 deg and publish, per `<Tool>_Work`:

| Field | Form |
| --- | --- |
| `work_transform_unity_cam` | `[ { part, at, dir, up } ]`, one per held part, the rest's order and form (`at` the grip marker) |
| `work_target` | `{ screen_px: [x, y] (1920 x 1080, y down), depth_m, what, eye_distance_m, point_unity_cam, surface_normal_unity_cam }`: where the working end is drawn |
| `fov_deg` | 55 (anything else fails the build) |
| `stance_hint` | `{ eye_height_m over the player's floor, pitch_deg (negative down), distance_m off the face, side_m (positive: the eye right of the work point seen facing the surface), note }` |

Unity starts the view at the hint and corrects yaw and pitch until the world camera (75 deg) draws the world's work point
(keyway, latch gap, the drill point on the safe, the cut centre on the pane) on `screen_px`; the held working end and the
world's point must both be within 12 px of it. The held drill's capstan, carriage and chuck and the cutter's arm are posed
by `DrillRig` / `CutterRig` from the hold's progress in the hands: solve the knob hands to those parts at the work transform.

## 4. Joint limits

Enforce in the solve and publish as `joint_limits` in `metrics.json` (degrees), with `joint_check.rows`
(`action`, `joint`, `angle`, `low`, `high`). Unity checks every row against its bounds and against every published limit
whose path words all appear in the row's joint name (`shoulder_flexion` matches `UpperArm_R shoulder flexion`); put
comfort bands under a path containing `comfort` (reported, never failing). Publish whatever round 3 adds (forearm twist,
forearm entry) the same way: no Unity change is needed. Wrist, hard: flexion 75, extension 65,
ulnar 35, radial 25. At least as tight: elbow 0 to 145; pronation 80, supination 85; MCP 0 to 90 flexion, 20
extension, 20 spread; PIP 0 to 105; DIP 0 to 80; thumb CMC flexion 50, abduction 60, roll 0 to 60; thumb MCP 0 to 55;
thumb IP 0 to 80. Keep `poses.<Clip>.hands.<S>.wrist_flexion_deg` and `wrist_deviation_deg` per clip (for loops and
progress clips: the worst frame). Unity fails the build on a wrist outside the limits from round 2, and never rotates
a joint itself: sway, bob, breathing, landing, crouch and the stance move the whole arms root.

## 5. Events

Per clip in `metrics.json`: `poses.<Clip>.events: [{ "name": "LeafGives", "t": 1.0 }]`, `t` normalized to the clip's
driver. Names: `PickSet` (lock pick work, 1.0), `BarBite` (0.05) and `LeafGives` (1.0) on the crowbar, `BitBites`
(0.02) and `Breakthrough` (1.0) on the drill, `CircleClosed` (1.0) on the cutter, `DiscFree` and `SetDown` on
`Cutter_Lift`. No FBX markers.

## 6. Light for the review renders

Match the game's held-view fill (TDD 8e.14.7; final values in `Builds/Snapshots/held/held-light.txt` of the
`m6-ui` worktree): a spot 0.25 m above and 0.20 m behind the eye aimed 35 deg down, 4000 K, no shadows, night 0.6,
day 0.5 (URP units), lighting only the arms and the held tool. The glove's value is judged on the game's
captures (`Builds/Snapshots/held`), not on the review renders: day glove mean sRGB 30 to 45, 10th percentile 15 or more.
Round 2 in the game is 71 to 99 by day at the lock pick, crowbar and cutter rests whatever the fill: the level's own light lifts an sRGB 56 albedo that far (TDD 8e.14.7).
