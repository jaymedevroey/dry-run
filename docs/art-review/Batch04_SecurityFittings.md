# Batch04_SecurityFittings: art review

Reviewer: separate agent, against `docs/ART_BIBLE.md` (9.1 and the "Outside" columns void), `docs/ART_PIPELINE.md` (3
with the batch 4 classes, 4, the batch 4 row), the standard set in `Batch01_ShowroomFitout.md`, `Batch02_Doors.md` and
`Batch08_ToolsGear.md`, GDD 2, 4, 12, 13.2 to 13.6, 13.10, 13.11, 14.4 and 14.9, and the code (`FuseBox.cs`,
`SecurityCamera.cs`, `Practical.cs`, `JewellerBuilder.AddCamera`, `LightingPass` fittings and practicals). Material:
`Builds/art-review/Batch04_SecurityFittings/round1/` at `1bec9b0` (all 133 JPGs, `metrics.json`, `build.log`). Image
names below are that folder's JPGs.

## Round 1 (27-11-2026)

**Batch verdict: rework.** Seven of the fourteen models can go into the player's world as they are: the camera, the
heavy-duty contact, the bell box, the exit sign, the T8 batten and both LED profiles. Every reference dimension holds
to 3 percent, every model is inside its budget, and the camera, exit sign and bell box read at the distance the player
studies them. The batch fails where the game needs it most. The one action the power route turns on, the main switch,
does not read: the fuse box with the power on and with the power cut are the same picture at the player's distance
(`set_utility_torch_night` against `set_utility_powercut_torch_night`). The hero prop's inside is a near-blank white
shroud with toy-block breakers, and it has no visible handle. The PIR does not read as a PIR. The downlights are flat
opal discs where the lighting key asks for spots. Conduits and cables on four devices stop in mid-air. And no lit
against off pair can be judged at all, because the review renders emitters at 5 percent (night) and 15 percent (day) of
their game strength: the showroom at night and after the power cut measure 0.273 and 0.266 and look the same
(`set_security_downlight_night`, `set_showroom_powercut_night`).

### Verdicts per model

| Model | Verdict | Main reason (image) |
| --- | --- | --- |
| SM_Sec_FuseBox_A | rework | Right enclosure, right board layout (main switch, two RCDs, SPD, three rows of MCBs, circuit chart in the door), exact fit in the builder box (`SM_Sec_FuseBox_A_open_34`). But the main switch is a small black lever whose I and O differ by 42 degrees: on and cut are indistinguishable at 1.2 m with the torch (`set_utility_torch_night`, `set_utility_powercut_torch_night`) and even at 0.4 m it needs the "I" tick to tell (`_detail`, `_detail_door`). Breakers are cubes on white blocks, the shroud is mostly blank, the door has a 10 mm lock dot and no handle (`_34`, `_elevation`), three conduits stop 0.15 m under the slab (`set_utility_panel_day`), the front is factory-clean |
| SM_Sec_AlarmPanel_A | rework | Credible RAL 7035 panel: hinged lid, captive screws, louvres, INTRUDER ALARM label, power LED, board, transformer and 17 Ah battery inside (`_34`, `_detail`, `_detail_inside`). The LED reads with the torch and goes dark on a cut (`set_utility_torch_night`, `set_utility_powercut_torch_night`). But both conduits and the flex end in air 0.6 m under the slab (`set_utility_panel_day`, `set_utility_panel_night`) |
| SM_Sec_Camera_A | approve | A box camera in an internal housing on a 24 V scanner, drop rod and ceiling flange: an installer recognises it (`_34`, `_detail_mount`, `_elevation`). The head turns about the knuckle as the code yaws and pitches it, the cable leaves from the rotating collar (`_pan_left_34`, `_pan_right_34`). From 4 to 8 m below it reads as a camera and the dark window says which way it looks (`set_showroom_camera_day`, `set_corridor_north_day`, `set_strongroom_camera_day`). Notes below |
| SM_Sec_GlassBreak_A | rework | Reads as an acoustic detector (round grille, LED, label, screw: `_detail`, `_tripped_34`). Its cable runs 150 mm down the partition and stops (`set_window_glassbreak_day`, `_elevation`) |
| SM_Sec_PIR_A | rework | Does not read as a PIR: five flat white slats on a box read as a vent or a speaker (`_detail`, `_34`, `set_stockroom_pir_day`, `set_corridor_pir_day`). Flat to the wall, a 250 mm cable stub hanging down. Not in L1 by the ruling below |
| SM_Sec_BellBox_A | approve | Bell box with ALARM / PROTECTED PREMISES, louvres and an amber strobe lens; reads from the pavement by day and night, and the strobe floods the fascia on a loud alarm (`set_bellbox_scout_day`, `set_shopfront_scout_night`, `set_shopfront_alarm_night`) |
| SM_Sec_Contact_Window_A | rework | Reed switch and magnet in the reveal beside the casement, as an installer fits it; reads under the torch at arm's length (`set_basement_window_torch_night`). The cable runs 250 mm down with two clips and ends in air (`_34`, `_elevation`) |
| SM_Sec_Contact_HeavyDuty_A | approve | Aluminium switch on flanges, separate magnet, armoured lead to a ceiling junction box (`_34`, `_detail`). The switch is out of sight in the shaft by day; the junction box and its armoured lead at the opening are the tell, and the switch reads under the torch (`set_staffroom_hatch_day`, `set_staffroom_hatch_torch_night`) |
| SM_Fit_ExitSign_A | approve | Maintained box with the ISO 7010 running man, door and arrow, charge LED, mini-trunking to the ceiling (`_detail`, `_unlit_34`). Reads at a glance by day and as the green accent at night (`set_front_door_inside_day`, `set_front_door_inside_night`, `set_corridor_north_night`). One integration fault, B5 below |
| SM_Fit_Downlight_A | rework | A flat opal disc, the look of an office or bathroom ceiling light. ART_BIBLE 5.3 keys the showroom downlights as spots (60 degrees), and a jeweller's showroom is lit by spots. Lit and off cannot be told apart in the review (`_lit_34`, `_off_34`, `set_showroom_ceiling_day`) |
| SM_Fit_Downlight_Security_A | rework | Same disc at 240 mm; ART_BIBLE 5.2 keys it as a 50 degree spot. On and power cut are the same picture (`set_security_downlight_night`, `set_showroom_powercut_night`) |
| SM_Fit_Batten_A | approve | T8 single batten with opal diffuser and a ceiling junction box; reads as the back-of-house fitting, lit by day and dark at night (`set_corridor_north_day`, `set_corridor_north_night`, `set_staffroom_hatch_day`). Fix the open edges with the next export |
| SM_Fit_LEDProfile_Window_A | approve | Aluminium profile, opal cover, end cap, lead, clips (`_detail`); a lit line under the pelmet by day, off at night as the code sets it (`set_window_profile_day`) |
| SM_Fit_LEDStrip_Island_A | approve | A 14 mm strip with an end cap on the underside of batch 01's profile (`_detail`); nothing more is needed at that size |

### Readability of the states (point 2 of the brief)

| State | Reads? | What carries it, or what would |
| --- | --- | --- |
| Bell box quiet / sounding | yes | Strobe lit and the orange point light on the fascia (`set_shopfront_alarm_night`) |
| Exit sign | yes | Green legend, always lit |
| Panel powered / cut | yes, from 1.5 m with a torch | 5 mm red LED lit / dark (`set_utility_torch_night`, `set_utility_powercut_torch_night`) |
| Main switch I / O (power on / cut) | **no** | FuseBox #1: a red handle on a yellow plate with a 90 degree throw, horizontal against vertical |
| Showroom security downlight on / power cut | **no in the review** | The review renders emitters at 5 percent and keeps the night point fills under the ceiling, which the power does not switch. The model change (Downlight #1) gives a bright small source against a dark cavity; B1 makes the review show it |
| Batten, LED profile, downlights lit / off (studio) | **no in the review** | `_lit_34` and `_off_34` are the same image for all four; B1 |
| Camera live / dead | not judged | The code switches the beam off on a cut and stops the head; the 3 mm tally LED is invisible from below. No beam is in the review (B1) |
| Glass-break normal / tripped | no, and not needed | The LED is a 2 px dot behind the dropped grille (`set_window_glassbreak_tripped_night`); the siren and strobe carry the event. No Practical kind exists for it: the LED stays dark in L1 |
| PIR walk test | n/a | Not in L1 |

### Change lists (most important first)

**SM_Sec_FuseBox_A** (the hero; 7570 of 8000 triangles: recover from the conduits and the blank shroud)

| # | Change |
| --- | --- |
| 1 | Main isolator that reads from 2.5 m and tells its state from 1.2 m: a 4-pole rotary main switch, red handle about 70 x 22 mm on a yellow square plate about 90 x 90 mm (`Sign_Yellow`; handle on a new `Plastic_Red` class, safety red about `#B0383A`, smoothness 0.5), I and O engraved 8 mm on the plate. Throw 90 degrees: I vertical, O horizontal. Replace the 42 degree lever. Update `Main_Switch` motion and the integration line (0 to -90) |
| 2 | Put it where the eye lands: top left of the board, "MAIN SWITCH" at 12 mm caps on its own label directly above, and render one view at 0.4 m and one at 1.2 m with the torch for each state |
| 3 | Visible handle on the door (ART_BIBLE 7 "visible handle"): a swing or T-handle about 90 mm on the lock insert, chromed zinc, with a 20 mm escutcheon. The 10 mm black dot reads as nothing at 2.5 m (`_elevation`) |
| 4 | Cable entry as a shop board has it: a 100 x 50 mm PVC trunking (`Plastic_White_Aged`) from the top of the box to the slab soffit (0.50 m at the placement) and the incoming supply as a 25 mm armoured cable on saddles into a gland plate. Nothing ends below the ceiling (now three 20 mm conduits stop about 0.15 m short: `set_utility_panel_day`) |
| 5 | Board density: four rows at 150 mm pitch, each about 80 percent populated, the rest blanking plates; MCBs with a raised centre front and a lever toggle about 8 mm wide standing 8 to 10 mm proud (not cubes), a printed rating patch; a darker gap between rows so the rails read. Keep the shroud cut-outs tight round the devices, so the missing device bodies behind it stay hidden from 30 degrees off axis |
| 6 | Circuit chart a player can use: a printed sheet filling the door pocket (about 210 x 297 mm), heading glyphs as now, circuit lines as ink bars, and "15 ALARM PANEL" and "16 CCTV" as real glyphs at 6 mm or more (the strings are in `printed_text`). Now a small label on a black pocket (`set_utility_torch_night`) |
| 7 | Wear where use makes it: hand polish and grime round the handle (about 150 mm), chips on the door's opening edge and the box corners, soft dust on the top face (B3). The front reads factory-clean from 2.5 m (`_34`) |

**SM_Sec_AlarmPanel_A**

| # | Change |
| --- | --- |
| 1 | Both 20 mm conduits and the flex run up to the slab soffit at the placement (0.95 m above the lid top), saddled within 150 mm of the ceiling and every 300 mm; now they stop at 0.30 and 0.35 m (`set_utility_panel_day`) |
| 2 | Soft dust on the top face and a scuffed band on the lid's opening edge (B3, B4) |

**SM_Sec_PIR_A** (for the later level, not L1)

| # | Change |
| --- | --- |
| 1 | Lens: a Fresnel window over the upper 45 percent of the front, curved (radius about 35 mm), milky translucent white a step darker than the body, 8 to 12 vertical facet lines. Remove the five slats |
| 2 | Body: front face tapered so the lens looks about 10 degrees down; the corner bracket visible, the body bisecting the corner |
| 3 | Cable enters through the bracket into the wall (grommet, B2); remove the 250 mm stub |

**SM_Fit_Downlight_A and SM_Fit_Downlight_Security_A**

| # | Change |
| --- | --- |
| 1 | Spot, not panel: inside the same builder box (180 or 240 x 40 mm) a white surface cylinder with a recessed specular reflector cone (`Stainless_Brushed`) and the emitter (`Emit_Warm`) as a 40 to 50 mm source set 25 to 30 mm up inside it. Lit: a bright small source and a glowing reflector; off: a dark cavity. That is the on / off read the power cut needs |
| 2 | Security downlight: the same family at 240 mm, with the reflector narrower (the 50 degree key of 5.2) |
| 3 | Outer rim at 64 segments or more; the facets show in `_elevation` |

**SM_Sec_GlassBreak_A**

| # | Change |
| --- | --- |
| 1 | Cable ends in a 6 mm grommet into the partition 20 mm below the base (a concealed run, the installer's way on finished shopfitting), or runs up to the pelmet. Remove the 150 mm run that stops on the wall (`set_window_glassbreak_day`) |

**SM_Sec_Contact_Window_A**

| # | Change |
| --- | --- |
| 1 | Cable ends in a grommet into the reveal within 30 mm of the switch, or runs to the window head and into the wall. Remove the 250 mm run that ends in air |

**Approved models: notes to carry with the next export** (no review)

| Model | Note |
| --- | --- |
| Camera | Move `LED_Status` to the underside of the housing near the front, 5 mm, so a player below can see it. `Lens_Point`: accept moving the beam light and `Sight` origin there (0.13 m); a gameplay call, recommended so the beam leaves the lens |
| Exit sign | B5. Halo: 1 mm is sub-pixel at 2.3 m; widen it to 12 to 15 mm on the top and one side (an older, larger sign was there) or drop the part and the class |
| Batten | Close the 32 open edges (ART_PIPELINE 2: closed solids) |
| Bell box | The grime runs under the louvres do not show from the pavement; a 10 to 20 percent value step would |
| Heavy-duty contact | The aluminium mottle is coarse in `_elevation`; acceptable as die-cast |

### Batch-level points

| # | Point | Seen in |
| --- | --- | --- |
| B1 | The review cannot show states. Emitters render at 5 percent (night) and 15 percent (day) of the Unity strength (`metrics.json` `review_emission_scale`), and the night set keeps point fills 0.6 m under the ceilings that the power does not switch. Round 2: render every state pair with emitters at their `materials_added` HDR strength under the fixed exposure (if they bloom, that is the information); switch the fills with the power in the power-cut views or drop them; add the camera's beam as a 55 degree, 9 m spot from `Lens_Point` in the camera night views (on for live, none for cut) | `set_security_downlight_night`, `set_showroom_powercut_night`, all `_lit_34` / `_off_34` |
| B2 | No cable or conduit ends in air: each ends at the slab, a trunking, a junction box or a grommet into the wall. Fuse box, panel, glass-break, window contact, PIR | `set_utility_panel_day`, `set_window_glassbreak_day`, `SM_Sec_Contact_Window_A_34`, `SM_Sec_PIR_A_34` |
| B3 | Dust renders as white grains on upward faces, the pumice look batch 08 S1 ruled out: camera scanner top, bell box top, exit box top, contact tops. Make dust a soft value lift, grain under 0.5 mm, at most 15 percent contrast | `SM_Sec_Camera_A_detail_mount`, `SM_Sec_BellBox_A_34`, `SM_Fit_ExitSign_A_34`, `SM_Sec_Contact_Window_A_detail` |
| B4 | Tone: the yellowed ABS on the old detectors against the batch 2 white contacts is the right "installed years ago" read. The metal enclosures do not have it: fuse box and panel fronts are clean from 2.5 m | `SM_Sec_FuseBox_A_34`, `set_utility_panel_night` |
| B5 | Integration fault: `Practical.Show` puts one `onMaterial` on every emitter. With the exit sign's `emitters = [Legend, Legend_Figure, LED_Charge]` and `Fittings.green`, the white pictogram turns green and disappears. Use `emitters = [Legend]`; give `Legend_Figure` its own always-lit white material and `LED_Charge` an always-lit green, outside the practical | `Practical.cs`, `metrics.json` exit sign `integration` |
| B6 | Code ticket, not the art's: `FuseBox.Interact` only calls `SetPower(false)`; nothing opens the door or turns the switch, and nothing puts them back on the guard's repair. Until it does, the box shows door shut and switch I with the power out. Also make `metrics.json` agree with itself: the door's motion is 0 to 120, the integration line says 110 | `FuseBox.cs`, `metrics.json` |

### Values and exposure (ART_BIBLE 5.1)

10 of the 37 set views are in their band (shopfront day and night, glass-break day, island night, corridor north day,
utility night, staff room hatch day, basement night and with the torch, stockroom day), not "about half".

| Group | Views (mean log luminance against the band) | Cause |
| --- | --- | --- |
| Showroom over by day | camera 0.350, ceiling 0.355, security downlight 0.497, island 0.301, front door 0.244 (0.16 to 0.24); window profile 0.323 (street 0.20 to 0.28) | Review set: ceiling-facing close-ups lit by the review fills, not the reference stand points. Not the models |
| Showroom over at night | camera 0.162, ceiling 0.117, security downlight 0.273, power cut 0.266, front door 0.104 (0.04 to 0.08) | Review set: unswitched point fills under the ceiling. The power cut leaving the value unchanged proves it |
| Back of house over at night, two views brighter than by day | night / day: corridor PIR 0.150 / 0.095, strong room camera 0.105 / 0.058, staff room hatch 0.135 / 0.159, corridor north 0.068 / 0.129 (night band 0.02 to 0.05); corridor PIR day 0.095 and strong room day 0.058 also out | Review set fills: too strong at night, uneven by day (corridor under, strong room over) |
| Below the 0.02 floor by day | utility 0.0115, basement window 0.0119 | Review set: no day fill in the basement (6.1 has one) |
| Dark street views at night | glass-break tripped 0.0093 (31 percent crushed), window profile 0.0053 (31 percent), bell box 0.0257 | Framing into an unlit bed behind the grille and into the sky; the profile is off at night by the code |
| Events and torch | alarm 0.113; utility torch 0.081 and 0.081, hatch torch 0.096 | Expected: the alarm is the loudest thing the game shows, the torch is the key light |
| Albedo | All new classes inside 40 to 235 (`Emit_Red` off lens 43, `Emit_ExitWhite` 232) | Holds |

No failure in this table is a model's albedo. The emitters cannot be judged here (B1).

### Material classes

| Class | Ruling | Why |
| --- | --- | --- |
| `Paint_Enclosure_Grey` `#CBD0CC` | keep | RAL 7035 itself; no light-grey painted class existed |
| `Plastic_White_Aged` `#D8D2BE` | keep | Carries the age of the old devices against batch 2's replacements |
| `Paint_White_Fitting` `#E3E2DC`, 0.55 | merge into `Plastic_White` `#E2E2DC`, 0.50 | Within 1 luma and 0.05 smoothness; luminaires at 3 m never show the chips its wear adds |
| `Paint_Wall_Old` | keep only with the widened halo | A class for a 1 mm sub-pixel strip is not worth a material |
| `Paper_Label` | keep, as the existing `Paper` key | No new Unity material |
| `Sign_Yellow` `#E8A90E` | keep | ISO 7010 warning yellow; also the main switch plate |
| `Emit_Warm`, `Emit_Cool`, `Emit_Display` (off) | one off material for the three | Off albedos within 3 luma; the lit materials stay three |
| `Emit_ExitGreen`, `Emit_ExitWhite`, `Emit_Red`, `Emit_Orange` | keep | Distinct lit colours; the opal off state is right, `Fittings.dark` reads as a black diffuser |
| `Plastic_Red` (new, FuseBox #1) | add | Safety red for the main switch handle |

Doc ticket for the art lead: add the kept classes to ART_BIBLE 3.2 and 4.

### Numbers

| Check | Result |
| --- | --- |
| 3 percent rule | Holds on every referenced dimension: panel 320 x 398 x 121 (+0.25 percent depth), lid 325 x 405, battery 181 x 76 x 167, fuse box 800 x 600 x 150 and 17.5 mm modules, camera housing 279 (-0.22), glass-break 50 x 70 x 25, PIR 60 x 107 x 48 (+2.3 depth), bell box 325 x 197 x 55, contacts 60 x 23 x 13 and 80 x 25 x 14, exit box 390 x 192 x 60, T8 batten 1227 x 61 x 82, LED profile 2.942 of 2.95 m. Products named, dimensions not checked against datasheets (see Could not judge); heavy-duty contact and profile section are estimates, plausible |
| Triangles | Fuse box 7570 of 8000 (hero budget accepted: it is the power route's interactable), panel 2968, camera 2734, bell box 2638, PIR 1664, exit sign 1608, glass-break 1440, heavy-duty contact 1028, downlights 864 each, window contact 488, batten 434, LED profile 292, strip 100. Panel and fuse box have little headroom for the rework |
| LODs | 50 and 25 percent (49.9 to 52.5 and 24.7 to 28.6) on the fuse box, panel, camera, bell box, exit sign, batten and profile, hierarchy kept. One LOD on the parts under 0.3 m. The PIR is 0.357 m only with its cable stub; after PIR #3 it is under 0.3 m |
| Mesh faults | 0 zero-area faces and 0 faces under 0.01 mm2 on all 14; open edges 0 except the batten (32) |
| FBX | Nested, round trip 0.0 mm and 0.0 degrees on every part and empty, Wear colours present (the builder's Blender re-import) |
| Footprints | Fuse box (0.3 mm core) and both downlights (0.0 mm) fit their boxes; the fuse box's 348 mm beyond is the conduits. The rest are real dimensions against stand-in boxes (rulings below) |
| Pivots and motion | Lid 0 to 110 about its left edge; camera head at the game's head origin; window magnet rides the pane; the fuse box door and switch as in B6 and FuseBox #1 |

### Rulings on the level and design points

| Point | Ruling |
| --- | --- |
| PIRs (GDD 13.3: the L1 panel is set in perimeter mode, no interior motion sensors; motion is M7) | **Leave them out of L1.** A device that looks like a threat and never acts teaches the tutorial player a false rule, is no intel subject on the plan board, and breaks "what the day shows is what the night has" (GDD 12). Build the model for the level that arms them (M7), after PIR #1 to #3. If Jayme wants them in L1 as a real building's part-set sensors, that is a design question with a cost: they need a tell the player can read (an unlit LED by day as well, and an Oskar line) |
| Seismic detector | Needed: GDD 13.3 Z7 and the 13.11 day intel ("Seismic sensor: on the safe"). Build it with `Batch05_SafeLoot`, because it mounts on the safe body and must fit the safe's geometry; add it to that batch's content. Not held against this batch |
| Light fittings for the stockroom, strong room, utility, storage and basement stairs | A room with no fitting at all breaks pillar 1. No new model: place `SM_Fit_Batten_A` in each, off by day and night by the existing rule (staff switch them on when they go in). Level ticket for `LightingPass` (fitting, practical, no light added) |
| Models smaller than their stand-in boxes (panel, glass-break, bell box, exit sign) | **Accept.** Real dimensions win, as in batches 1 and 2. Shrink the boxes and move the read points to the `Focus` empties per the integration lines; the boxes keep their colliders. The cost is one check in Unity: the smaller glass-break must still count as seen from the showroom (GDD 13.11) |
| Contacts moved into the reveal | **Accept** (GDD 14.9 #30 already decided this for the doors). Cost: the hatch opening must be cut in the staff room ceiling (the level slab is solid there; level ticket), the sensor boxes move to the given coordinates, and the hatch contact is read from below by its junction box and armoured lead, so the lock-facts read volume goes on the junction box |
| Integration tickets | B5 (exit sign practical), B6 (fuse box door and switch in code), camera `Lens_Point` (gameplay), glass-break LED stays dark (no Practical kind) |

### Could not judge

| Item | Why |
| --- | --- |
| Any lit, off or cut state at game strength | Emitters at 5 and 15 percent in every render (B1) |
| Camera live against dead at night | No beam in the review; the 3 mm LED is invisible from below |
| Fuse box door and switch animation in the game | `FuseBox.Interact` drives neither (B6) |
| Bell box from across the street | The scouting views stand 3.4 m from the fascia, not 8 to 10 m |
| The named products' published dimensions | Plausibility judged; no datasheet checked |
| The glass-break read from inside the showroom | No view from the showroom floor |
| LOD1 and LOD2 meshes | Triangle counts only, no image |
| FBX import, axes, slot mapping, the `Wear` mask in `DryRun/Wear Lit` on these models | Nothing imported into Unity |
| Back of house wear at night | The night views are lit by the review fills, not the game key |

## Round 2 (28-11-2026)

Material: `Builds/art-review/Batch04_SecurityFittings/round2/` at `26888b5` (all 198 JPGs: 165 views, 25 `pair_*`
sheets, 7 `compare_*` sheets, the contact sheet; crops of the PNGs where a detail decided a verdict), `metrics.json`
(identical to `Art/Export/Batch04_SecurityFittings/metrics.json`, same MD5), `build.log`. Same yardstick as round 1.

**Batch verdict: approve.** All fourteen models go into the player's world. The points that held the batch back are
fixed in the geometry: the fuse box is now the hero the power route needs (a red rotary main switch on a yellow plate,
vertical for I, horizontal for O, a MAIN SWITCH label, a swing handle, trunking and an armoured supply to the slab, four
full rows of breakers, a circuit chart with readable entries), the downlights are spots with a reflector that read lit
against off, the PIR reads as a PIR, and no cable or conduit ends in the air. What is still open is not a modelling
matter: wear on light paint (a shader decision, ruled below), the review torch, the review's camera beam stand-in, the
exit legend's emission strength and the review set's night keys. Each goes to the Unity import or the lighting package;
none is worth the last rework round, which is not used.

The four play questions:

| Question | Answer | Seen in |
| --- | --- | --- |
| Can the player find and read the fuse box and its switch state in the utility room by torch at night? | Yes. The box, its trunking and the supply read from the utility doorway by day and by torch; with the door open the red handle on the yellow plate reads its state from 2.5 m when the torch is not on the plate (`set_utility_torch_night` against `set_utility_powercut_torch_night`), and by its shape (tall against wide) at 1.2 and 0.4 m even where the review torch bleaches its colour (`pair_power_fusebox_12m`, `pair_power_fusebox_04m`) | `pair_power_utility_panel`, `pair_studio_fusebox_switch` |
| Can he tell an armed panel from a disarmed one, a live camera from a dead one? | Panel: the model shows powered against cut (red LED lit or dark, readable to about 2.5 m by torch); set or unset is the keypad's to show (batch 2, GDD 13.3), not the panel's, and nothing on the panel should claim it. Camera: live against dead reads at once in the review, but it is carried by the beam stand-in, not by the model (the 5 mm LED is a close-range tell only, by design); the head stopping is the second tell and is the code's | `pair_studio_panel`, `pair_camera_showroom`, `pair_camera_corridor`, `pair_camera_strongroom` |
| Does a power cut read at a glance in the showroom? | Inside, yes: the security downlight goes from a bright source in a glowing reflector to a dark cavity and the island goes dark; the view drops from 0.198 to 0.060 (in band). Part of that drop in the review is the camera beam stand-in going off with it. From the street, no: `pair_power_shopfront` is the same picture twice, because the window bed's back partition hides the island. That is a lighting and level question, not this batch's | `pair_power_showroom_night`, `pair_power_shopfront` |
| Do the devices look like the real installed things, wired the way an installer would? | Yes. Every run ends at the slab, a trunking, a junction box or a grommet; the board is a credible shop distribution board; the detectors carry the yellowed ABS of an older install against batch 2's newer contacts | `SM_Sec_FuseBox_A_detail_board`, `_detail_top`, `SM_Sec_AlarmPanel_A_detail_top`, `SM_Sec_GlassBreak_A_elevation`, `SM_Sec_Contact_Window_A_34` |

The builder's account was checked against the pictures and the numbers. Two of its "open" numbers are stale: they are
from a run before the last two commits (`build.log` holds both runs). In the delivered `metrics.json` the showroom
power-cut view measures 0.0596 (in band, not 0.005) and `set_utility_panel_night` measures 0.1558 (not 0.076: further
out of band than the account says, three times the top of the band and six times the day view). Everything else in the
account holds as stated.

### Round 1 points

| Round 1 point | Round 2 | From what I see |
| --- | --- | --- |
| FuseBox #1 rotary main switch, red on yellow, 90 degree throw | fixed | Red handle (`Plastic_Red` `#B0383A`) on a yellow square plate, I and O engraved, I vertical and O horizontal; `metrics.json` motion 0 to -90 (`pair_studio_fusebox_switch`) |
| FuseBox #2 top left, MAIN SWITCH label, views at 0.4 and 1.2 m by torch | fixed | Top left of the board, label above it in real glyphs, readable at 1.2 m (`set_fusebox_12m_torch_night`); both distances rendered for both states |
| FuseBox #3 visible door handle | fixed | Chromed swing handle with a key slot on the lock side; reads as a dark vertical handle at 2.5 m by day (`set_utility_panel_day`, `SM_Sec_FuseBox_A_detail_handle`) |
| FuseBox #4 trunking and armoured supply to the slab | fixed | White aged trunking from the top to the soffit, black armoured cable on cleats into a gland plate (`SM_Sec_FuseBox_A_detail_top`, `set_utility_panel_day`) |
| FuseBox #5 board density, real MCBs, dark gaps between rows | fixed | Four rows: main switch, two RCDs, SPD with green flag and a row of MCBs; then two full rows; then MCBs, wide modules and a timer; blanking plates; dark rails between rows. One MCB per row stands tripped, a good touch. The toggles are still plain black blocks: fine at 0.4 m, not worth geometry (`SM_Sec_FuseBox_A_detail_board`) |
| FuseBox #6 a circuit chart a player can use | fixed | Full sheet in the door, CIRCUIT CHART heading, "15 ALARM PANEL" and "16 CCTV" in real glyphs, the rest ink bars; the two lines read at 1.2 m by torch (`SM_Sec_FuseBox_A_detail_door`, `set_fusebox_12m_torch_night`) |
| FuseBox #7 wear where use makes it | partly | Present in the mask and at close range; the front reads factory-clean from 2.5 m. Not a modelling matter: ruling below |
| AlarmPanel #1 conduits and flex to the soffit | fixed | Two 20 mm conduits and the flex run to the slab, saddled (`SM_Sec_AlarmPanel_A_34`, `set_utility_panel_day`) |
| AlarmPanel #2 dust on top, scuffed lid edge | partly | Chips on the lid's opening edge and dust read at the detail distance only (`SM_Sec_AlarmPanel_A_detail`). Same ruling as the fuse box |
| PIR #1 Fresnel lens | fixed | Curved lens over the upper front, a step darker than the body, vertical facets (`SM_Sec_PIR_A_34`, `_detail`) |
| PIR #2 tapered front, corner bracket | fixed | Front angled down, corner bracket visible, body bisects the corner (`SM_Sec_PIR_A_detail_side`) |
| PIR #3 cable through the bracket, no stub | fixed | Grommet at the foot of the bracket (`SM_Sec_PIR_A_elevation`) |
| Downlight #1 spot, not panel | fixed | White surface cylinder, brushed reflector cone, 45 mm source set up inside; lit: bright source and glowing cone; off: dark cavity (`compare_SM_Fit_Downlight_A`, `pair_studio_downlight`) |
| Downlight #2 security downlight narrower | fixed | Same family at 240 mm with a smaller, deeper reflector; reads as a different fitting from the six, which helps the player name the one left on (`compare_SM_Fit_Downlight_Security_A`) |
| Downlight #3 rim at 64 segments or more | fixed | `SM_Fit_Downlight_Security_A_wire_34`; no facets in `_elevation` |
| GlassBreak #1 cable into a grommet | fixed | Short lead into a black grommet under the base (`SM_Sec_GlassBreak_A_elevation`) |
| ContactWindow #1 cable into a grommet | fixed | Same, within 30 mm of the switch (`SM_Sec_Contact_Window_A_34`) |
| Camera note: LED under the housing | fixed | `SM_Sec_Camera_A_detail_led` |
| Camera note: `Lens_Point` for beam and `Sight` | carried | Empty at (0, -0.0845, 0.1) on the head; the move is the gameplay ticket, unchanged |
| Exit sign note: B5 and the halo | fixed in the data | Integration line now says `emitters = [Legend]` only with the figure and LED on their own always-lit materials; halo widened to 13 to 14 mm. Its edge looks ragged in `SM_Fit_ExitSign_A_detail`; an old sign's ghost is a straight-edged rectangle. Not visible at 2.3 m; ship |
| Batten note: 32 open edges | fixed | 0 open edges in `metrics.json` |
| Bell box note: grime runs a value step | not | No grime under the louvres shows at any distance. Not needed: the box reads from 8.5 m without it (`pair_alarm_bellbox_street`) |
| Heavy-duty contact note: coarse mottle | accepted | Unchanged, as accepted |
| B1 states at game strength | fixed, with two review-set faults | Every emitter at its `materials_added` strength (`review_emission_scale` 1.0); power-cut views switch the mains only; beams added. Faults: the beam stand-in floods the room when the view stands in its cone (showroom camera night 0.384, strong room 0.302, corridor 0.123) and leaves hard cone edges on walls and ceilings (`set_security_downlight_night`, `set_corridor_north_night`); no view shows a beam from outside its cone |
| B2 no cable in the air | fixed | Checked on all fourteen, in the studio and in the sets |
| B3 dust as a soft value lift | fixed | No white grains on any upward face (camera scanner, bell box, exit box, contacts) |
| B4 enclosure fronts clean from 2.5 m | partly | Ruling below |
| B5 exit sign practical | fixed in the data | Code ticket stays (`Practical.cs`, `LightingPass`) |
| B6 fuse box door and switch in code | open, code | Ticket in `metrics.json`; the door motion now reads 0 to 110 in both places |
| Ruling: PIR out of L1 | honoured | `level_status`; no L1 view shows it |
| Ruling: battens in the five unlit rooms | carried | Level ticket in `metrics.json` |
| Ruling: smaller real devices, boxes shrink | carried | Each integration line gives the new box |
| Ruling: contacts in the reveal, hatch opening | carried | The review set cuts the opening; the level ticket stands |
| Ruling: seismic detector with batch 5 | carried | Ticket in `metrics.json` |

### Verdicts per model

| Model | Verdict | Reasons | Holds from |
| --- | --- | --- | --- |
| SM_Sec_FuseBox_A | approve | The hero now carries the route: board, isolator, label, handle, trunking, supply and chart are what an electrician fits, and the state reads by shape and colour (above). 7900 of 8000 triangles: no headroom left; any later addition must take triangles from the toggles or the trunking. Fronts clean (wear ruling) | The box and its supply from 4 m (the utility doorway); the handle from 2.5 m; the switch state from 2.5 m by torch, by shape down to 0.4 m |
| SM_Sec_AlarmPanel_A | approve | RAL 7035 panel with lid, screws, louvres, INTRUDER ALARM label, board, transformer and 12 V 17 Ah battery, conduits to the slab; powered against cut by the LED. 2938 of 3000 triangles | As a panel from 4 m; the LED from about 2.5 m by torch; the label at 1 m |
| SM_Sec_Camera_A | approve | Unchanged and approved in round 1; LED moved under the housing. Live against dead is the beam's and the code's to show, not the model's | 4 to 8 m from below; the LED within about 1.5 m |
| SM_Sec_GlassBreak_A | approve | Acoustic detector with grille, LED, label, screw and a grommeted lead. It sits on the street face of the partition, where an installer puts a detector that must hear the glass; that is why it cannot be seen from the showroom (design ticket below) | 2.3 m from the street through the glass by day; its tripped LED at about 1 m |
| SM_Sec_PIR_A | approve (M7) | Reads as a PIR: curved Fresnel window, tapered body, corner bracket, grommet. Not in L1 by the ruling | Studio only; judged at 0.5 to 2.5 m |
| SM_Sec_BellBox_A | approve | Unchanged; now seen from across the street: quiet it is a small pale box above the fascia, sounding it is the loudest thing in the frame | 8.5 m by day and night (`pair_alarm_bellbox_street`) |
| SM_Sec_Contact_Window_A | approve | Reed and magnet in the reveal, lead into a grommet | Arm's length by torch (`set_basement_window_torch_night`) |
| SM_Sec_Contact_HeavyDuty_A | approve | Unchanged; the junction box and armoured lead read from below the hatch | About 2 m from the staff room floor |
| SM_Fit_ExitSign_A | approve | Model unchanged but for the halo. The lit legend clips to white at night and loses its green to the spill (`set_front_door_inside_night`): an emission strength matter for the Unity import, not the model | 2 to 10 m |
| SM_Fit_Downlight_A | approve | A spot a jeweller's ceiling has; on and off read | 2 to 6 m under a 3 m ceiling |
| SM_Fit_Downlight_Security_A | approve | Same family, wider plate, narrow reflector; the power cut reads on it | Same |
| SM_Fit_Batten_A | approve | Unchanged, open edges closed | Room scale |
| SM_Fit_LEDProfile_Window_A | approve | Unchanged; the lead loops up into the pelmet | As a line from 2 to 3 m |
| SM_Fit_LEDStrip_Island_A | approve | Unchanged | As a line from 1 to 3 m |

### Open points: last round or not

| Open point | Ruling | Belongs to |
| --- | --- | --- |
| Wear on the fuse box and panel fronts not visible from 2.5 m | Not a modelling matter; ships as is from 2.5 m (see the wear ruling) | Unity import (`DryRun/Wear Lit`) |
| Torch power assumed; its hotspot bleaches the switch at 0.4 and 1.2 m | Not a modelling matter. The state survives it by shape; the review torch is a hard-edged disc that clips, unlike a real LED torch's falloff. Re-check the 0.4 m read once the player's torch exists (GDD 12 question 2) | Player torch (lighting package) |
| Showroom power-cut view under the floor | Resolved: 0.0596 in the delivered run | none |
| `set_utility_panel_night` 0.156, brighter than by day (0.025) | Review set, not the models: the game measures the utility at 0.030 at night (ART_BIBLE 6.1). Probable cause, not proven: the room has no lit fitting by day, so the day view lives on the basement window, while the night view carries the room fill plus 2 stops of exposure; the fill's hot spot on the ceiling shows it | Review set, if a batch reuses it |
| Glass-break not visible from the showroom | Not a modelling matter: the detector is where it must be. GDD 13.11 says glass-break sensors are read "from the showroom"; with this window bed that read can only come from the street by day (visible at 2.3 m through the glass) or through the showcase door. A design or level ticket for the owner's side | Level and GDD 13.11 |
| Camera beam stand-in floods the room | Review set; the game's beam must stay an accent (ART_BIBLE 5.2) and the showroom must stay in its night band with the beams on | Lighting package in Unity |
| Exit legend clips to white at night | Emission strength (x4) under +2 stops; lower the legend strength or tint until the face stays green | Unity import |
| Panel and camera LEDs invisible in the studio pairs | By design: 5 mm LEDs are close-range tells. The panel LED reads at about 2.5 m by torch in the set | none |
| A bright disc in the window bed (`set_window_profile_night`, `set_window_glassbreak_day`) | A review fill light rendered visible to the camera, not a model | Review set |
| Street read of a power cut (`pair_power_shopfront`) | The island's pool is hidden behind the window bed partition from the street | Lighting and level |

### Wear ruling (grime channel or not)

No grime channel. The `Wear` mask stays three channels (R chips and scuffs, G polish, B dust), as batch 8 shipped it.
What is missing is in the shader, not the mask: on light paint (`Paint_Enclosure_Grey` `#CBD0CC`, `Plastic_White_Aged`)
a dust lift and a polish zone are invisible, because real dust and hand grease on light paint darken it. Ticket for the
Unity import, in `DryRun/Wear Lit`, per material: dust (B) tints toward a dust colour of about `#8F897C` at no more than
15 percent instead of lifting value, so it darkens light paint and lightens dark; polish (G) on the light classes also
darkens albedo by about 10 percent (hand grease round the fuse box handle and the panel's lid screws). Check it on the
fuse box from 2.5 m by torch. If that still does not show, the next step is a decal round the handle, not a new mask
channel. ART_BIBLE 2 leaves "grime as decoration": a basement enclosure that reads clean is credible; the hand marks
are the one wear a player should see.

### What the Unity import needs

| Model | Emitters and practicals | Moving parts | Mount and read points |
| --- | --- | --- | --- |
| Fuse box | none | `Door` 0 to 110 degrees about its hinge; `Main_Switch` 0 (I, vertical) to -90 (O, horizontal) about the plate normal. `FuseBox.Interact` opens the door and turns the switch to O; the guard's repair turns it to I and shuts the door (code ticket, B6) | Exact fit in the builder box at (9.9, -1.1, 11.3) yaw -90; `Focus` (door centre, intel and interaction), `Handle_Point`, `Switch_Point` |
| Alarm panel | `LED_Power`: `Panel LED` practical (mains), red lit, dark on a cut | `Lid` (review only) | Back on the east wall at (9.9, -1.35, 12.0); box shrinks per the integration line; `Focus` on the lid |
| Camera | `LED_Status`: Practical Standby | `Head` under the game's Head transform | Root at each camera position; `Lens_Point` for the beam and `Sight` (gameplay ticket) |
| Bell box | `Lens_Strobe`: Practical Strobe | none | `Strobe_Point` for the `Alarm Strobe` light |
| Exit sign | `Legend` only: Practical ExitSign, `Fittings.green`; `Legend_Figure` and `LED_Charge` on their own always-lit materials (B5); lower the legend's strength (above) | none | Replaces the three emitters; their lights stay |
| Downlights | `Diffuser`: Practical Mains (day) for the six, Practical Mains (night) for the security one; on `Fittings.warm`, off `Emit_Diffuser` | none | Exact fit at y 3.0; spots stay at 60 and 50 degrees |
| Batten | `Diffuser`: Practical Mains (day), `Fittings.cool` | none | Seven placements, junction box 0.7 m north; plus the five unlit rooms (level ticket) |
| LED profile, LED strip | `Diffuser`, `Fittings.display` | none | Pelmet underside; island profile underside |
| Glass-break | `LED_Alarm` stays dark in L1 | none | Street face of the partition; box shrinks |
| Contacts | none | Magnets under the casement and the hatch lid | Reveal positions per the integration lines; hatch opening in the slab |
| All | Slots through a Batch04 `MaterialLibrary` table on `DryRun/Wear Lit`; the wear ruling above; no colliders on the models | | |

### Values (ART_BIBLE 5.1)

30 of 47 set views are in their band. Out: the alarm (expected, 0.116); the bell box from the street by day (0.469 at
the minimum key factor, sky-dominated) and from the pavement (0.284); the window views at night (0.046, 0.048, 0.022:
key factor capped at 8); the showroom and corridor night views with a camera beam in them (0.097 to 0.384: the beam
stand-in, see above); the utility at night (0.156); the window profile by day (0.322); the staff room hatch at night and
the fuse box at 0.4 m with the torch (0.051 and 0.050, on the edge). None is a model's albedo; every albedo stays inside
40 to 235 (`Plastic_Red` 81.7).

### Numbers

| Check | Result |
| --- | --- |
| Triangles | Fuse box 7900 of 8000, panel 2938, camera 2786, bell box 2638, exit sign 1624, glass-break 1372, downlights 1152 each, heavy-duty contact 1028, PIR 752, batten 464, window contact 460, LED profile 292, strip 100: all inside budget |
| Mesh faults | 0 open edges, 0 zero-area faces, 0 faces under 0.01 mm2 on all fourteen |
| LODs | 50 and 25 percent on the fuse box, panel, camera, bell box, exit sign, batten and profile; one LOD on the parts under 0.3 m (the PIR now included) |
| FBX round trip | Nested, 0.0 mm and 0.0 degrees on every part, pivot and empty; hierarchy kept |

### Could not judge

| Item | Why |
| --- | --- |
| Camera live against dead as the game will show it | The review's beam is a stand-in that floods the room from inside its cone; no view shows a beam from the side |
| The switch read under the real player torch | The torch is an assumption (GDD 12 question 2) |
| The wear ruling's effect | Needs `DryRun/Wear Lit` in Unity |
| LOD1 and LOD2 meshes, FBX import, slot mapping | Counts only; nothing imported into Unity |
| The fuse box door and switch animating in play | Code ticket B6 |
| The named products' published dimensions | Unchanged from round 1: plausible, no datasheet checked |
