# M12 brief: arms (weapon handling)

Read `Tools/ci/AGENT_PLAYBOOK.md` first and follow it. Design: `docs/GDD.md` 15.2, 15.3, 15.4, 15.5, 15.13. Contract:
`docs/TDD.md` 8f (8f.2 types, the arms row of 8f.3, 8f.4, 8f.6). Starts after stubs merged; runs beside ballistics,
level, threat and police.

## YOUR PACKAGE

| | |
| --- | --- |
| Worktree, branch | `m12-arms`, `feature/M12-arms-handling`, from `feature/M12-arms`; PR target `feature/M12-arms` |
| Tickets | M12.03 |
| Owns | The arms row of TDD 8f.3 |
| Not yours | Ballistics bodies, people, police, HUD (the ui package draws your state in wave 2: expose it, draw nothing but a debug-free state) |
| First | Full suite as it is |

## TICKET

M12.03 Weapon handling. Acceptance: every weapon and every legal build of GDD 15.5 can be carried within the slot
budget, drawn, aimed, fired in each of its modes, reloaded and holstered through `InputFrame`, with GDD 15.2 and 15.13
times at 50 fps, and each shot reaches `Ballistics.Fire` and `Gunfire.Report` with the build's stats.

- `WeaponHandler` (`[PlayerPart(700)]`; disables itself without an `Inventory`): states Holstered, Drawing, Ready,
  Aiming, Firing, Reloading, Clearing, Holstering, Lowered. Exposes `Drawn` (the build), `Def`, `InMagazine`, `Spare`,
  `Mode`, `Chambered`, `Aiming`, `CurrentSpread`, `LightOn`, `SpeedMultiplier`, `StrideNoiseBonus`, `Lowered`,
  `event Action<ShotSpec> ShotFired`.
- Selecting a weapon slot draws it (the tool is put away); selecting it again holsters. Draw time by the build's
  concealment. Sprint lowers (0.3 s to raise). No fire while hiding, traversing or holding E with a tool.
- Fire: semi per `fire`, auto while `fireHeld` at the rate, pump and double action at their rates; shotgun fires its
  pellets through `Ballistics.Fire` once per pellet with consecutive spiral indices inside the pellet cone; spread
  hip or aimed, x 1.5 walking, recoil per shot recovering 8 deg/s (applied to the camera pitch through
  `FirstPersonController`'s look, not to the aim ray alone). Spiral index restarts after 0.5 s without a shot.
- Reload: partial keeps the magazine; empty adds the difference; per shell for the shotgun; speedloader time;
  stoppage on the converted replica's 6th shot, cleared with R in 1.5 s; dry click 0.5 m noise.
- Each shot: `Gunfire.Report` with the build's heard and identified radii; `outdoors` when the muzzle is in no
  `RoomVolume` of the building. CEW: one cartridge, held fire keeps the cycle (calls `Wounds.Incapacitate` on the target
  through the ballistics hit). Spray: a 3 m cone stream calling `Wounds.Blind`. Hammer: not a weapon against people; on
  a laminated case or pane it is a hold-free 3-blow act (17 m per blow) that counts as smashing it (reuse
  `GlassPane`'s smash path through its public API; report if it needs one).
- `FirstPersonController`: only the three modifiers of 8f.4.
- `ArmsBot` (wraps `Bot`): `Draw(slot)`, `Aim(bool)`, `Fire(int shots)`, `Hold(float seconds)`, `Reload()`, `Command()`.

## TESTS (`ArmsTests`, the level scene or a `TestWorld` range; `ArmsBot` for every act)

| Test | Mutation it must catch |
| --- | --- |
| Draw times: pistol 0.8, shotgun 1.2, rifle 3.0 s, suppressed pistol 1.2 s (Bulky) within one frame | Draw time ignoring the build |
| Pistol: 15 shots then dry click; partial reload 1.5 s keeps 16 (15 + chambered); empty 1.9 s | Reload refilling to 15 with a round chambered |
| SMG auto at 900 rpm gives 15 shots in 1.0 s at 50 fps (accumulated, not one per frame) | One shot per frame cap |
| Shotgun: one press is 9 `Ballistics.Fire` calls, all inside 4 deg (sawn-off) | Pellets on the aim ray |
| Spread spiral order and restart after 0.5 s | Spread from `Random` |
| Sprinting: `fire` does nothing; 0.3 s after stopping it fires | Firing on the run |
| Converted replica: shot 6 stops, R clears in 1.5 s | Stoppage never |
| A suppressed subsonic pistol shot: `Gunfire.Shot` with 55 m heard, 6 m identified; unsuppressed 543 / 543 | Radii from the base weapon |
| A rifle plus a crowbar fails the slot budget; a pistol plus crowbar plus pick fits | Weapons outside the budget |
| Aimed walk speed x 0.6; long gun stride noise + 0.5 m | Modifiers missing |
| The guard hears an unsuppressed shot anywhere in L1 (he leaves his route: Investigate, as section 5 before threat merges) | Gunshot not on `Noise` |

## FINISH

- Compile check clean; rebuild the level; full PlayMode suite green on your worktree with the baseline count plus your
  tests. Without a weapon in the loadout, `PreparedRunTests`, `BlindRunTests`, `RecoveryTests` and `TutorialTests`
  pass unchanged. Generated scenes and materials not committed.
- Commit and push work in progress at every green compile after a meaningful step. PR to `feature/M12-arms` (playbook
  body, `Refs` the ticket's issue once it exists). No merging.
- Keep `C:\Users\jayme\source\repos\dry-run\Builds\session.lock` fresh: `<ISO time> agent m12-arms: <what>`.

## REPORT

Playbook format, plus: the handling numbers measured against GDD 15.2 (one table); anything in GDD 15 that played
wrong at 50 fps.
