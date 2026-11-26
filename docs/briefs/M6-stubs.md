# M6 brief: stubs (step 0, the shared hooks)

Read `Tools/ci/AGENT_PLAYBOOK.md` first and follow it. Contract: `docs/TDD.md` 8e.2 (exact signatures), 8e.3, 8e.4.
Design context: `docs/GDD.md` 14. This step is small (about an hour) and runs alone, before every other M6 package.

## YOUR PACKAGE

| | |
| --- | --- |
| Worktree, branch | `m6-stubs`, `feature/M6-stubs`, from `feature/M6-slice`; PR target `feature/M6-slice` |
| Tickets | M6 contract step (refs #69, #72, #75, #76, #77, #146) |
| Owns | New `Scripts/Player/PlayerPart.cs`, `Scripts/UI/UiPanels.cs`, `Scripts/Core/GameOptions.cs`, `Scripts/Core/GuidanceFocus.cs`, `Editor/ArtPass.cs`, `Editor/LightingPass.cs`, `Tests/PlayMode/ContractTests.cs`; `Scripts/Heist/Noise.cs` (replaced as 8e.2); one line in `Scripts/Player/PlayerFactory.cs`; three lines in `Editor/JewellerBuilder.cs`. Paths under `Assets/_Project/` |
| Not yours | Everything else. Do not change any existing behaviour: every M4 test must pass unchanged |
| First | Full PlayMode suite in the worktree as it is (baseline 294 of 294 at v0.4.0, or whatever `feature/M6-slice` holds now; write the number down) |

## TICKET

M6 contract step. Acceptance: the public surface of TDD 8e.2 exists exactly as written, works, and changes nothing else.

- `PlayerPartAttribute(int order)` and `PlayerParts` (`Types`, `AddTo(GameObject root)`): reflection over the `DryRun`
  runtime assembly only, sorted by `Order` then `FullName`, cached once per domain. `PlayerFactory.Create` calls
  `PlayerParts.AddTo(root)` after `root.AddComponent<PlanBoard>()` and before `root.SetActive(true)`. No part exists yet.
- `UiLayer` constants and `UiPanels.Get(int)` / `UiPanels.Create(...)`: `PanelSettings` created with
  `ScriptableObject.CreateInstance`, `scaleMode = ScaleWithScreenSize`, `referenceResolution = 1920 x 1080`,
  `screenMatchMode = MatchWidthOrHeight`, `match = 1`, `sortingOrder` as given, `themeStyleSheet` from
  `Resources.Load<ThemeStyleSheet>("UI/DryRunTheme")` when present (it is absent until the ui package merges).
- `GameOptions`: defaults `Guidance = true`, `MasterVolume = 0.8`, `MouseSensitivity = 0.12`; `Changed` after a setter
  changes a value; `Load` and `Save` through `PlayerPrefs` keys `dr.guidance`, `dr.volume`, `dr.sensitivity`; `Load`
  is a no-op when `Application.isBatchMode`. Nothing calls `Load` yet (the ui package will, at boot).
- `GuidanceFocus`: two static strings and `Clear()`.
- `Noise`: replace the file with 8e.2 (`NoiseSource`, `NoiseEvent`, `Heard`, both `Emit` overloads). Existing callers
  keep calling `Emit(position, radius)`; do not touch them (the audio package does).
- `ArtPass.Apply`, `LightingPass.Apply`, `LightingPass.AfterSave`: empty bodies. In `JewellerBuilder.Build`:
  `ArtPass.Apply(level, problems);` then `LightingPass.Apply(level, problems);` directly after
  `WireRota(rota, security);`, and `LightingPass.AfterSave(scene, problems);` directly after
  `EditorSceneManager.SaveScene(scene, ScenePath);`. Nothing else in the builder changes.

## TESTS (`ContractTests`)

| Test | Mutation it must catch |
| --- | --- |
| A `[PlayerPart]` MonoBehaviour declared in the test assembly is not in `PlayerParts.Types` | Reflection over all assemblies |
| `PlayerParts.Types` is sorted by order, then name (assert on the list, which may be empty) | Unsorted |
| `PlayerFactory.Create` in an empty world (`TestWorld.Empty()`) still builds a working player (existing components present, `Bot` walks 1 m) | `AddTo` throwing on an empty list |
| `UiPanels.Get(10)` twice returns the same instance; `Get(20)` another; both 1920 x 1080, match 1, the requested sorting order | A new instance per call; wrong scale mode |
| `Noise.Emit(p, 4)` raises `Emitted(p, 4)` once and `Heard` once with `Source == Unknown`, `ByPlayer == true` | `Heard` not raised; raised twice |
| `GameOptions.ResetToDefaults()` gives the three defaults; setting a different value raises `Changed` once; setting the same value does not | `Changed` on every set |
| The source of `Editor/JewellerBuilder.cs` contains the three hook calls, the first two after `WireRota(rota, security);` and the third after `EditorSceneManager.SaveScene` | A hook missing or misplaced |

## FINISH

- Compile check clean; rebuild the level (`JewellerBuilder.Build`); full PlayMode suite green with the same count plus
  your tests. Generated scenes and materials not committed.
- Commit, push, PR to `feature/M6-slice` (playbook body, `Refs #69 #72 #75 #76 #77 #146`). No merging.
- Keep `C:\Users\jayme\source\repos\dry-run\Builds\session.lock` fresh: one line `<ISO time> agent m6-stubs: <what>`
  at every state change.

## REPORT

Playbook format, plus: the suite count before and after; anything in 8e.2 that did not compile as written and what you
changed (the integrator updates TDD 8e.2 to match).
