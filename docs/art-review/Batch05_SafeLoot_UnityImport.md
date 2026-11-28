# Batch05_SafeLoot: Unity import and level package

`feature/M6-b05-import` (from `feature/M6-slice`, `feature/M6-art-b05-safe-loot` merged at its round 3 approval `9dccfde`)
puts the approved safe and loot models into the jeweller level, with the gameplay data that follows from them
(`Art/Export/Batch05_SafeLoot/metrics.json`, `level_tickets`; review rulings in `docs/art-review/Batch05_SafeLoot.md`).

## Import

| Point | How |
| --- | --- |
| Files | The 9 models and the LOD1 and LOD2 of the four over 0.3 m, byte for byte the batch's export, under `Assets/_Project/Art/SafeLoot` |
| Hierarchy | Nested as batch 08 (`ArtImport.SafeLootFolder`): a root empty, the parts on their pivots (the safe's door on its hinge, the lids), and the `Mount_Point`, `Drill_Scar`, `Dial_Point`, `Handle_Point` and `Grip_R` empties as transforms |
| Materials | `MaterialLibrary`: `Paint_Safe_Worn` and `Paint_Safe_Interior` as wear classes; `Gold_Polished`, `Gold_Cast`, `Aluminium_Sheet`, `Steel_Temper_Blue`, `Steel_Temper_Straw` as untextured metals (a tinted class map would grey the gold); `Fabric_Velvet` (cloth, no sheen in URP), `Paper_Banknote`, `Paper_Band` |
| Loot | Every loot box renders its model and keeps only its collider (the pick-up volume); the display watch's box is the watch on its cuff, 100 x 75 x 90 mm (was a 300 x 80 x 200 mm block) |

## Level package (tickets of `metrics.json`)

| Ticket | Done |
| --- | --- |
| Safe at its real size | The `Safe` box cut from 0.8 x 1.6 x 1.0 m to the model's 0.63 x 1.6 x 0.75 m footprint (x 9.0 to 9.63, z 12.8 to 13.55) |
| No tray stand | `Safe Tray Stand` deleted; the three trays lie on the safe's middle shelf (felt top y 0.843) at `tray_positions`, still `Safe.contents`, shown when it opens. Pick-up boxes 60 mm high so the GDD 14.4 focus brackets frame the 38 to 48 mm trays |
| The open safe is a body | `SafeDoor`: shut, the box; open, the box shrinks to the back wall and the side walls, plinth, top and three shelves come on, and the leaf (630 x 63 mm) stands on the hinge axis (8.977, 13.518) at 105 degrees and carves the NavMesh. Its bounds are set from the transform at build time (a collider made that frame has no bounds yet) |
| Drill | `GearMounts.DrillPoint` returns the model's `Drill_Scar` with the door face's normal; the drill's own `Mount_Point` lands on the safe's (0.00 mm off in `SafeLootSnapshots`) |
| Drilled state | `ArtPass.DrillScars` switches the model's drilled parts (`Door_Face_Drilled`, `Drill_Damage`, `Drill_Chips_Floor`) and hides the intact face (`DamageMarks.intact`) instead of the decal quad |
| Encounter audit | Loot in a safe is checked for reach with the safe open |
| Values | GDD values kept: gold bar case 8,000, cash box 1,500 (review F1, F2: the models were made to match them) |
| Stand points | `PreparedPlayer.TrayStand` (8.68, 13.12): crouched, 0.9 m from the strong room camera's bracket, below its cone. At (8.4, 13.0), as the ticket proposed, the camera read him at 0.57 and route A had no way back out of the strong room. The test stands at the safe (`BlindRunTests`, `RecoveryTests`, `RouteTests`) moved from (8.3, 13.3), inside the open leaf, to (8.4, 13.0); `HeistTests` and `OutcomeTests` take the trays from (8.3, 12.95) in front of the opening |

## Measured

| What | Value |
| --- | --- |
| NavMesh | vertices 702, triangles 332, area 795.175 m2 (was 794.942), hash 507DBC47C7B06C16 (`ArtImportTests` fingerprint updated) |
| Route A (`PreparedRunTests`) | Clean, 55,000, no alarm; strong room camera 0.47 at most, 0.00 at the trays (was 0.58 at the stand); GDD 13.14 |
| Guard | Lap 45.58 s, dwell 3.38 s; the 2 s dwell mutation 39.58 s, 2.38 s: as the last green cycle |
| Tests | `SafeLootTests` (5): trays held while the safe is shut; taken through the open door only; the drill seats on `Mount_Point` and leaves the drilled door; the open leaf stands where the model swings and blocks the player; every loot piece rests on what it lies on |

## What the snapshots show (`Builds/Snapshots/b05_{night,day}_*.jpg`, `SafeLootSnapshots.Capture`)

| View | Seen |
| --- | --- |
| Shut safe, by day (`b05_day_safe_closed_*`) | Reads as a dark grey enamel Grade III safe in the corner of the strong room: door with two hinge knuckles, black fluted dial, lever handle, a label on its south side. Its soft shadow on the north wall behind it is visibly dithered (shadow filtering noise at 0.25 m from the wall), most at the player's eye at 0.9 m |
| Shut safe, by night | Under the torch stand-in (the night guard's torch: 90 degree spot, intensity 8) the enamel clips to near white at 0.9 m and from the door; the `_level` view (night lights only) reads it as a dark box. The stand-in is too strong at this distance; the player has no torch in the game |
| Open safe with the trays | By day and by night (level lights) the door stands open at 105 degrees, the interior pale grey, three shelves, the three trays side by side on the middle one, rings, chains and earrings in their cavities; by day they read at the player's eye from the tray stand. Under the torch stand-in the trays and interior clip to white. Crouched at the tray stand the eye (1.0 m) is just above the shelf: the trays show as a row of box fronts |
| Drilled | At 0.5 m: a small drilled hole right of the dial with a few short scratches below it; the temper colours of the bare ring do not read at this size by day or by night. From the player's eye at 0.9 m the hole is a dot. The drill seated at 50 percent sits on the face at the dial's height |
