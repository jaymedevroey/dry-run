# M6 brief: audio (in-repo part of M6.07: routing, synthesised placeholders)

Read `Tools/ci/AGENT_PLAYBOOK.md` first and follow it. Design: `docs/GDD.md` 5 (noise), 8 (tool noise), 13.2, 13.3
(entry delay beep, siren), 14.5 (your rules), 14.9 rows 16 to 19; `docs/ART_BIBLE.md` 2 (the Rififi rule), 8 (naming).
Contract: `docs/TDD.md` 8e (8e.2 `Noise`, `PlayerPart`, `GameOptions`; 8e.5 "Audio exposes"). Starts after the stubs
package (step 0) has merged. Everything here is an in-repo placeholder: label it so, never present it as final (rule 5).

## YOUR PACKAGE

| | |
| --- | --- |
| Worktree, branch | `m6-audio`, `feature/M6-audio`, from `feature/M6-slice`; PR target `feature/M6-slice` |
| Tickets | M6.07 (#75), in-repo part: routing, buses, synthesised placeholders. The ticket stays open for the outside audio |
| Owns | New `Scripts/Audio/**` (`AudioDirector` as `[PlayerPart(300)]`, `AudioBus`, `SynthBank`, `NoiseAudio`, `SurfaceMap`, `NpcFootsteps`, `AlarmAudio`, `Ambience`); `Scripts/Heist/Noise.cs`; only the `Noise.Emit` call lines in `Scripts/Player/FirstPersonController.cs`, `Scripts/Level/Door.cs`, `Scripts/Heist/Lock.cs`, `Scripts/Heist/GlassPane.cs`; new `Tests/PlayMode/AudioTests.cs`. Paths under `Assets/_Project/` |
| Not yours | The rules of noise (radii, cadence: GDD 5 and 8 stand), guards' hearing, every other line of the four files above, the HUD, `Packages/manifest.json` (no new packages) |
| First | Full suite as it is |

## TICKET

M6.07 in-repo part. Acceptance (#75): noise events audible 1:1, as GDD 14.5 defines it.

- Call sites: pass a `NoiseEvent` with its source: footstep (`FirstPersonController`), door use (`Door`), tool work and
  burst (`Lock`, with the tool id in the emitter), glass smash (`GlassPane`). The radius each passes is unchanged.
- `NoiseAudio`: on `Noise.Heard`, play exactly one pooled `AudioSource` at the event position: spatial blend 1, custom
  roll-off linear from full at 0.5 m to 0 at the event radius (`maxDistance = radius`), clip by source and surface.
  `Played` event for tests. Pool of 24 sources; the oldest is stolen when full.
- `SurfaceMap`: floor surface under the feet by the material key of the floor renderer (`FloorPublic` tile,
  `FloorStaff` vinyl, `FloorSecure` vinyl, `FloorBasement` concrete, `Pavement` paving, `Stairs` and `Traversal`
  metal), via a downward raycast. The key is the material's name with an `M_` prefix removed: the materials package
  names every art material `M_<key>` (ART_BIBLE 8), so the keys stay readable at runtime.
- `SynthBank`: deterministic runtime synthesis with `AudioClip.Create` (44.1 kHz mono, seeded noise, no `Random`
  state shared with the game): footsteps per surface (4 variations each, filtered noise bursts), door open and close,
  pick ticks, crowbar crack, drill loop, cutter scrape, glass smash, keypad beep (2 kHz, 80 ms, 1 Hz), siren (two-tone
  sounder warble), safe dial clicks, street ambience (low rumble plus distant traffic), building hum (50 Hz plus
  harmonics, HVAC hiss), night ambience quieter than day. `Hash(key)` over the samples for the determinism test.
- `NpcFootsteps`: each `Guard`, `PoliceOfficer` and reporting `Civilian` plays footsteps at its pace from its
  `NavMeshAgent` velocity (no `Noise` event: they are not heard by guards), linear roll-off to 12 m.
- `AlarmAudio`: siren while `AlarmPanel.Instance.Sounding` (stops with the power, GDD 13.3); keypad beep at the keypad
  while `EntryDelayRemaining > 0`; nothing for a silent alarm.
- `Ambience`: street and building beds by phase (day busier), none in the Planning phase. No music.
- `AudioBus`: Master, Sfx, Ambience, Ui as code-side gains; Master follows `GameOptions.MasterVolume` through
  `AudioListener.volume`.

## TESTS (the level scene; `Bot` for every player act)

| Test | Mutation it must catch |
| --- | --- |
| `Every_Noise_Event_Plays_One_Sound`: walk 10 m, open a door, pick a lock 2 s, smash a pane: the count of `Played` equals the count of `Heard`, each at the event position (within 0.01 m) with `maxDistance == radius` | A noise that plays nothing; two sounds per event |
| `Sound_Is_Silent_Beyond_The_Noise_Radius`: evaluate each played source's custom roll-off curve at the radius: 0; at half the radius: > 0 | Logarithmic roll-off |
| `Footstep_Clip_Follows_The_Floor`: walk on the showroom floor, the staff corridor, the basement: surface tile, vinyl, concrete | Surface from the room name |
| `Siren_Only_While_The_Panel_Sounds`: loud alarm: siren playing; power cut: stopped; silent alarm: no new source plays for 3 s | Siren on a silent alarm |
| `Keypad_Beeps_During_The_Entry_Delay`: open the back door at night with the panel set: beep source playing at the keypad; disarm: stops | Beep after disarm |
| `Guard_Footsteps_Are_Audible_Within_12_m`: a walking guard plays footsteps whose source sits at his feet | Silent NPCs |
| `Ambience_Follows_The_Phase`: Day: street bed louder than at Night; Planning: none | One bed for every phase |
| `Synth_Bank_Is_Deterministic`: `Hash` of every key equal across two domain-independent generations | Shared `Random` state |
| `Master_Volume_Follows_The_Option`: `GameOptions.MasterVolume = 0.3` gives `AudioListener.volume` 0.3 | Option ignored |
| Every existing guard hearing test unchanged (the radii did not move) | A radius changed at a call site |

## FINISH

- Compile check clean; full suite green (a level rebuild adds your part to the player); nothing generated committed.
- Commit and push work in progress at every green compile after a meaningful step. PR to `feature/M6-slice` (playbook
  body, `Refs #75`; say the ticket stays open). No merging.
- Keep `C:\Users\jayme\source\repos\dry-run\Builds\session.lock` fresh: `<ISO time> agent m6-audio: <what>`.

## REPORT

Playbook format, plus: the clip list with key, length and what it imitates; voice count at the busiest moment (siren,
drill, guard, ambience); main-thread cost of the synthesis at load; what will be replaced by which outside file class.
