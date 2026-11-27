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
