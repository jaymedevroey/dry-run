# M6 brief: first-person arms, what the Blender builder delivers (M6.06, #74)

For the Batch11 builder (`art-arms`, `feature/M6-art-arms`). The contract with every reason is `docs/TDD.md` 8e.14;
this page is the checklist to build to without asking. Unity imports the export as it is (`Editor/ArmsPass.cs`): if
the names and data below hold, a re-export drops in with no code change, and the importer fails the build where they
do not.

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

Rest (Unity camera space at the 55 deg view; `at` is the grip marker, the socket's origin):

| Tool | `at` | `dir` | `up` | Check |
| --- | --- | --- | --- | --- |
| Lock pick, pick | 0.115, -0.085, 0.300 | -0.32, 0.45, 1.0 | 0.3, 1.0, 0.0 | Hand 80 px or more from the right and bottom edges (1920 x 1080) |
| Lock pick, tension tool | 0.104, -0.097, 0.296 | -0.28, 0.41, 1.0 | -1.0, 0.3, 0.0 | In the same fingers |
| Crowbar | 0.20, -0.15, 0.42 | the proposal (0.1, -1.0, 0.35) with the bar's top leaned 25 deg away from the camera and 15 deg outward about the grip | | Claw tip 20 to 35 % of the frame height from the top, right of centre; whole fist in frame; the bar never crosses the centre column |
| Drill | 0.26, -0.20, 0.46 | -0.25, -0.05, 1.0 | 0.05, 1.0, 0.1 | Four fingers under the carry handle's bar (refitted drill: inner length 110 mm or more, clearance 35 mm) |
| Cutter | 0.12, -0.115, 0.30 | -0.32, 0.10, 1.0 | 0.05, 1.0, 0.0 | Loose fist on knob and head; clear of the edges |

Write the transform each rest clip was solved at as `poses.<Tool>_Rest.rest_transform_unity_cam` (keyed like round 1's
`proposed_rest_transforms_unity_cam`: `"SM_Tool_LockPick_Set[0]": { "at", "dir", "up" }`).

Work stances: solve each work clip from this camera and write it as `poses.<Tool>_Work.stance`, with the target in the
stance's camera space as `target_unity_cam: { "point", "normal" }`:

| Work | `posture` | `eye_height_m` | `distance_m` | `side_m`, `side_ref` | `pitch_deg` | Target |
| --- | --- | ---: | ---: | --- | ---: | --- |
| Lock pick | crouched | 0.975 | 0.40 | 0, `none` | null (aim at the keyway) | Keyway: 0.98 m, 60 mm in from the leaf's free edge |
| Crowbar | standing | 1.65 | 0.50 | 0.30, `hinge` | -30 | Latch gap at 1.0 m; the bar's end at 1.0 to 1.1 m, both fists on it, chisel and the leaf edge visible above the left fist |
| Drill | standing | 1.65 | 0.60 | 0.20, `capstan` | -20 | Drill point on the safe door; bit and entry readable along the drill's side |
| Cutter | crouched | 0.95 | 0.40 | 0, `none` | -30 | Cut centre on the basement pane, cup and circle in the centre third |

Eye height is over the floor the player stands on; distance is off the face along its normal; yaw faces the target.
Unity measures the gap between your work clip's working end and the game's target at the reached stance: it must be
10 mm or less from round 2 on.

## 4. Joint limits

Enforce in the solve and publish as `joint_limits` in `metrics.json` (degrees). Wrist, hard: flexion 75, extension 65,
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
`m6-ui` worktree): a spot 0.25 m above and 0.20 m behind the eye aimed 35 deg down, 4000 K, no shadows, night 0.35,
day 0.15 (URP units), lighting only the arms and the held tool.
