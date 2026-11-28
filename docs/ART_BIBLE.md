# Art bible

M6.01 (#69). Proposal for sign-off: every decision below is listed with its rejected alternative in GDD 14.9. Nothing
here is built yet. Scope: L1, the jeweller, at vertical-slice quality; the rules hold for L2 and L3.

Sources in the repository: GDD 1 (tone, references), GDD 3 (metrics), GDD 12 and 13 (day and night fiction),
`docs/LEVEL_JEWELLER.md` (layout), `JewellerBuilder` (rooms, lights, materials as built), `Assets/Settings/PC_RPAsset`
(URP: Forward+, HDR on, MSAA off, SRP batcher on, SSAO renderer feature, legacy light probes, 4 shadow cascades at 40 m).

## 1. Pillars

| # | Pillar | Means on screen | Test of a frame |
| --- | --- | --- | --- |
| 1 | A real building | Every surface is something a shopfitter would install: plaster, terrazzo, vinyl, steel, laminated glass. Nothing glows that has no reason to | Could a shopfitter name every material in shot? |
| 2 | The light is the security | At night the player reads danger from light: torch cones, camera beams, the blue of a patrol car, the keypad LED. Darkness is the player's tool and is never black-crushed | Can you tell where a watcher is looking without the HUD? |
| 3 | Quiet before it goes wrong | Low saturation, low contrast in the ambient, one warm or one alarm colour at a time. The alarm is the loudest thing the game ever shows | Is there more than one saturated colour in a calm night frame? Then it is wrong |
| 4 | Day sells the night | The day visit is bright, busy, a little shabby behind the staff door; the same rooms at night are the same objects, so what was scouted is recognised | Does a night frame of a room show the objects the day frame showed? |
| 5 | Honest placeholders | Greybox stays visibly greybox until replaced; in-repo procedural assets are clean and coherent, not fake-detailed | Would the owner mistake a placeholder for final? Then it is mislabelled |

## 2. References (described in words; no images are downloaded)

| Reference | Kind | What we take | What we leave |
| --- | --- | --- | --- |
| Rob Run (GDD 1, named by the owner) | Game, tone | Grounded, tense, serious framing of a robbery as work. The repository holds no description of its look, so this bible takes only the tone from it (assumption 1, section 11) | Anything not described in the repo |
| Rififi (1955), the silent heist sequence | Film | Half an hour without music or dialogue: the tension is sound, small noises and patience. Drives the audio bed and the absence of music at night | Black-and-white grade |
| Thief (1981) and Heat (1995), Michael Mann | Film | Night city colour: cool street light against warm interiors, dark surfaces with specular highlights, practical lights in frame, deep blacks that still hold detail | Rain, chrome-heavy sets |
| Thief: The Dark Project (1998) | Game | Light and shadow as the stealth system, readable from the image alone | Fantasy setting, the light gem as a HUD crutch |
| Hitman (2016 onward) | Game | Readable, believable mission spaces; public and staff zones told apart by finish quality (polished front of house, scuffed back of house) | Exaggerated NPC tells |
| Monaco (2013) | Game | Readable security on a plan: vision cones and devices drawn as diagrams. Drives the plan board, not the 3D view | Top-down neon look |
| A European high-street jeweller after hours | Real world | Display cases emptied and lit by a single security downlight left on for passing patrols, steel roller grille behind the glass, alarm bell box above the fascia, green exit signs, keypad LED by the back door, staff areas lit only by standby LEDs | Over-dressed luxury boutique look |
| Shop back of house (stockroom, workshop, staff room) | Real world | Vinyl floor, fluorescent battens, cable trunking, a kettle, a rota on a pin board, wear at door edges | Grime as decoration |
| Intruder-alarm and access-control installation practice | Real world | What devices look like and where they sit: PIR heads in ceiling corners, contacts on frames, a white plastic keypad at 1.4 m, a grey steel panel box in the utility, reader plates beside secure doors | Sci-fi devices |

## 3. Palette

Linear workflow (project colour space Linear). Hex values are sRGB, for albedo targets and grading checks. The night
palette is what the image reads as after lighting and grading, not albedo.

### 3.1 Scene palette

| Key | Day hex | Night hex | Use |
| --- | --- | --- | --- |
| `sky` | `#9EADBD` overcast | `#0A0D16` | Camera clear colour (until a sky material exists) and fog colour |
| `street-light` | n/a | `#FFC58A` (2700 K LED, warm) | Street lamps on the shop side |
| `street-light-cool` | n/a | `#CFE0FF` (5000 K LED) | Alley flood light over the back door |
| `moon-fill` | n/a | `#6E86B8` | Directional fill, very low |
| `interior-day` | `#FFF1DC` (3500 K) | n/a | Showroom downlights |
| `interior-staff` | `#F4F7FF` (4500 K) | n/a | Fluorescent battens, staff zone |
| `security-downlight` | n/a | `#FFE6C2` (3000 K) | The one showroom light left on at night |
| `exit-green` | `#3DDC84` | `#3DDC84` | Emergency exit signs (emissive) |
| `standby-red` | n/a | `#FF3B2F` | Standby LEDs: kettle, monitor, panel |
| `keypad-amber` | `#FFB000` | `#FFB000` | Keypad status LED; blinks during the entry delay |
| `torch` | n/a | `#FFF4E0` (4000 K LED torch) | Guard and police torches |
| `camera-idle` | `#FFFFFF` dimmed | `#DDE6FF` | Camera beam without the player in line (existing `SecurityCamera` idle colour, re-tinted) |
| `camera-seeing` | `#FF3B2F` | `#FF3B2F` | Camera beam with the player in line (existing rule, M1) |
| `police-blue` | n/a | `#2E6BFF` | Patrol car light bar, strobing 2 Hz through the shop windows |
| `alarm-sounder` | n/a | `#FF6A00` | Bell box strobe on the fascia during a loud alarm |

### 3.2 Albedo targets by surface (sRGB)

| Surface | Hex range | Notes |
| --- | --- | --- |
| Painted plaster, front of house | `#D8D2C6` to `#E6E1D6` | Warm off-white, never pure white |
| Painted plaster, back of house | `#BFBAB0` to `#CFCAC0` | Greyer, scuffed band at 0.9 to 1.1 m |
| Ceiling tile | `#D9D9D4` | Mineral fibre, 600 x 600 grid |
| Terrazzo, showroom | `#B9B3A8` base, chips `#7A7368` and `#E2DCCF` | Polished |
| Vinyl, staff | `#6F7470` to `#857F75` | Speckled |
| Concrete, basement | `#8C8A86` to `#9E9B95` | Sealed |
| Wood veneer, counters | `#6B4A32` to `#8A6345` | Walnut-like |
| Painted steel, doors and safe | `#3B3F44` to `#5A5F66` | Satin |
| Brushed stainless, display frames | `#B8BBBE` | Metallic 1 |
| Brick, exterior | `#7E4A3A` to `#9A5E4A`, mortar `#B7AFA3` | |
| Asphalt | `#3A3A3C` to `#4A4A4C` | |
| Paving slab | `#8E8B85` to `#A19D96` | 600 x 600 |
| Fabric, consultation cloth | `#2E3A4A` | Dark navy felt |
| Safe enamel, outside | `#5A5F66` | Light end of painted steel so the safe is no black slab in its dark room (batch 5) |
| Safe enamel, inside | `#A9ADA8` | Light grey, as safes are finished inside; also the first coat that key scratches on the door show (batch 5) |
| Velvet, jeweller's trays and pillows | `#3A4250` | Dark blue-grey (batch 5) |
| Paper, banknote stock | `#A9B09A` | Generic note stock, print in low contrast (batch 5) |
| Paper, note band | `#D6CDB2` | Lighter than the notes (batch 5) |
| Gold, 18 carat polished (metal) | `#EED39A` | Specular colour; paler than fine gold (batch 5) |
| Gold, 999.9 cast (metal) | `#F5CC78` | Specular colour; deeper yellow than the jewellery (batch 5) |
| Aluminium sheet (metal) | `#B9BDC1` | Smooth rolled sheet, the gold case (batch 5) |
| Steel temper colours (metal) | blue `#97A0B2`, straw `#BBAE8E` | Low saturation, the inner half of the bare ring round a drilled hole (batch 5 round 3) |

Albedo luminance stays between sRGB 40 and 235 for every non-metal (no pure black or white albedo).

## 4. Material keys

URP Lit, metallic workflow, SRP-batcher compatible (one Lit variant per surface class, no keyword sprawl). Texel
density in section 7. "In repo" is the procedural build of section 9; "Outside" names the source class.

| Class | Metallic | Smoothness | Normal strength | AO | Detail | In repo | Outside |
| --- | ---: | --- | ---: | --- | --- | --- | --- |
| Plaster, painted | 0 | 0.25 to 0.35 | 0.3 | no | Roller texture, scuffs back of house | fBm noise albedo and normal | Plaster texture set (Poly Haven, ambientCG) |
| Ceiling tile | 0 | 0.05 to 0.12 | 0.6 | no | Fissured tile, grid T-bar | Cellular noise plus grid lines | Ceiling tile set |
| Terrazzo | 0 | 0.65 to 0.8 | 0.15 | no | Chips 5 to 15 mm | Voronoi chips | Terrazzo set |
| Vinyl | 0 | 0.4 to 0.5 | 0.2 | no | Speckle, seams every 2 m | Speckle noise, seam lines | Vinyl or linoleum set |
| Concrete | 0 | 0.3 to 0.45 | 0.5 | yes | Trowel marks, stains | fBm plus stain blobs | Concrete set |
| Wood veneer | 0 | 0.45 to 0.6 | 0.3 | no | Straight grain | Stretched noise grain | Wood veneer set |
| Painted steel | 0 | 0.35 to 0.5 | 0.2 | no | Edge wear on handles | Flat plus edge mask | Painted metal set |
| Painted steel, worn (back of house) | 0 | 0.38, up to 0.63 where hands polish it | 0.2 | no | Primer chips (`#7C8084`) 2 to 5 mm in from the latch-side arrises at 0.8 to 1.3 m and below 0.3 m and along the leaf's foot; horizontal scuffs (`#3E4247`) at most 30 mm long below 0.22 m; a smoothness-only polished zone round the lever; no patch wider than 30 mm | `M_Steel_Painted_Worn`: one map over the door's own coordinates (the pipeline's metre UVs), `TextureBake` `SteelPaintedWorn` | n/a (Blender pipeline) |
| Painted steel, secure | 0 | 0.45 | 0.2 | no | Light end of 3.2 (`#5A5F66`) so secure and exterior leaves do not read as black slabs | `M_Steel_Painted_Secure`: SteelPainted tinted to `#5A5F66` | n/a |
| Plastic, devices | 0 | 0.45 to 0.5 | 0.2 | no | Dark body `#2E3033` (`M_Device`), white `#E2E2DC` (`M_Contact`: contacts, keypad), green `#2E9A4E` (`M_BreakGlass`: door release), sign blue `#1F4E8C` (`M_Sign_Blue`: fire-door signs). Luma 40 to 235 | Plastic class, tinted | n/a |
| Stainless, brushed | 1 | 0.55 to 0.7 | 0.25 | no | Brush direction | Stretched noise | Brushed metal set |
| Galvanised (grate, ladder) | 1 | 0.35 to 0.5 | 0.4 | yes | Spangle | Cellular noise | Galvanised set |
| Galvanised sheet (security leaf plates) | 1 | 0.45 | 0.2 | yes | Spangle about 10 mm (a fifth of the shelving's) | `M_Galvanised_Plate`: the class map at 5 repeats per metre on the model's metre UVs | n/a |
| Brick | 0 | 0.15 to 0.25 | 0.8 | yes | Stretcher bond 215 x 65 mm, 10 mm joints | Brick pattern generator | Brick set |
| Asphalt | 0 | 0.15 to 0.3 (night 0.45, damp) | 0.6 | yes | Aggregate | fBm aggregate | Asphalt set |
| Paving | 0 | 0.2 to 0.35 | 0.5 | yes | 600 grid, chipped edges | Grid plus noise | Paving set |
| Glass, laminated | 0 | 0.95 | 0 | no | Transparent, alpha 0.18 to 0.25, faint green edge tint `#B9D6C9` | URP Lit transparent | Same (no texture needed) |
| Fabric | 0 | 0.05 to 0.15 | 0.4 | no | Felt | Fine noise | Fabric set |
| Paper (rota, checklist, notes) | 0 | 0.1 | 0 | no | Printed lines | Generated text texture (rota rows, code line) | Same |
| Emissive (signs, LEDs) | 0 | 0.5 | 0 | no | Emission HDR 2 to 6 | URP Lit emission | Same |
| Painted steel, safe (worn) | 0 | 0.42 | 0.2 | no | `#5A5F66`; chips to bare steel on arrises and at the base, dust on top, key scratches through to the light first coat; no polish zone until a baked door mask exists (debt) | `M_Paint_Safe_Worn`, `DryRun/Wear Lit` (vertex mask) | n/a (Blender pipeline) |
| Safe interior enamel | 0 | 0.40 | 0.2 | no | `#A9ADA8`, so the open safe reads by torch light | `M_Paint_Safe_Interior`, `DryRun/Wear Lit` | n/a |
| Gold, polished (18 carat) | 1 | 0.90 | 0 | no | `#EED39A`: rings, chains, earrings, watch bezels | `M_Gold_Polished` | n/a |
| Gold, cast (999.9) | 1 | 0.66 | 0 | no | `#F5CC78`, frosted: investment bars and their stamped figures | `M_Gold_Cast` | n/a |
| Velvet | 0 | 0.12 | 0.1 | no | `#3A4250`; pile bump no higher than 0.1 mm; URP Lit has no sheen, so in Unity it is the cloth material at this albedo | `M_Fabric_Cloth` (variant) | n/a |
| Paper, banknote | 0 | 0.14 | 0 | no | `#A9B09A`, generic print in `Plastic_Dark` ink | `M_Paper_Banknote` | n/a |
| Paper, band | 0 | 0.12 | 0 | no | `#D6CDB2` | `M_Paper_Band` | n/a |
| Aluminium, sheet | 1 | 0.48 | 0 | no | `#B9BDC1`, smooth rolled sheet (cast speckle reads as hammertone on sheet) | `M_Aluminium_Sheet` | n/a |
| Steel, temper colours | 1 | 0.55 | 0 | no | Blue `#97A0B2` next to a drilled bore, straw `#BBAE8E` outside it, low saturation | `M_Steel_Temper_Blue`, `M_Steel_Temper_Straw` (Stainless tints, plain Lit) | n/a |

Rules: one material per surface class per zone (front of house, back of house, secure, exterior). Variation comes from
world-scaled UVs and the texture itself; no per-object material property blocks (they break SRP batching).

## 5. Lighting keys

URP light intensities are unitless. The real-world EV100 column is the reference the stops are derived from; the game
compresses the day-to-night range (day-for-night practice) so the night stays playable. Exposure is fixed per phase
(URP has no automatic exposure): `ColorAdjustments.postExposure` in the phase's volume profile.

### 5.1 Exposure

| Phase, place | Real-world EV100 | Game target: mean log luminance of the reference views (linear, after tonemapping) | postExposure |
| --- | ---: | --- | ---: |
| Day, street (overcast) | 12 to 13 | 0.20 to 0.28 | 0.0 |
| Day, showroom | 7 to 8 | 0.16 to 0.24 | 0.0 |
| Day, back of house | 6 to 7 | 0.12 to 0.20 | 0.0 |
| Night, street | 3 to 4 | 0.05 to 0.09 | +1.5 |
| Night, showroom (security downlight) | 1 to 2 | 0.04 to 0.08 | +1.5 |
| Night, back of house (standby LEDs, exit signs, torch) | -1 to 0 | 0.02 to 0.05 | +1.5 |

Reference views are the perf stand points of TDD 8e.8 (one per room, eye height 1.65 m, facing the room centre).
A dark room at night must still show its walls: no reference view below 0.02 (lifted blacks, pillar 2).

### 5.2 Night

| Light | Type | Colour | Shadows | Key to fill | Where |
| --- | --- | --- | --- | --- | --- |
| Moon fill | Directional | `moon-fill` | Soft | Fill only | Existing `Moon` (yaw -35, pitch 52), intensity lowered to 0.08 |
| Street lamps x 3 | Spot, 70 deg | `street-light` | Soft, one per lamp | 8:1 against ambient on the pavement | South pavement, 5 m high, 8 m apart; the middle one lights the shop front |
| Alley flood | Spot, 90 deg | `street-light-cool` | Soft | 6:1 | Over the back door at 3.4 m, aimed at the bay: the reason the alley is risky |
| Security downlight | Spot, 50 deg | `security-downlight` | Soft | 4:1 | Showroom, over the display island: why the shop window reads at night |
| Exit signs x 3 | Emissive quad plus point light r 1.5 m | `exit-green` | None (contained, 5.4) | Accent | Over the front door, the back door (corridor side), the stair door |
| Standby LEDs | Emissive only | `standby-red`, `keypad-amber` | None | Accent | Kettle (staff room), monitor (office), panel (utility), keypad (corridor) |
| Guard torch | Spot, angle and range from `Sight` (existing) | `torch` | Soft | The key light of the night | Existing |
| Camera beams | Spot (existing) plus a beam cone mesh | `camera-idle` / `camera-seeing` | Existing | Accent | Existing three cameras |
| Police light bar | 2 spots, alternating 2 Hz | `police-blue` | None | Event | On the patrol car from stage 1 |
| Alarm strobe | Point r 4 m, 2 Hz | `alarm-sounder` | None | Event | Bell box on the fascia, loud alarm only |

Ambient: flat `#1A2030` (replaces `JewellerBuilder.NightAmbient` 0.30, 0.32, 0.40, which flattens the night) plus
probe-volume bounce from the practical lights (5.5). Interior key to fill at night: 16:1 under the torch, 4:1 under
the security downlight. Shadow-casting lights in view at any stand point: at most 6 (TDD 7).

### 5.3 Day

| Light | Type | Colour | Shadows | Key to fill | Where |
| --- | --- | --- | --- | --- | --- |
| Sun, overcast | Directional | `#F3EDE2` | Soft | 2:1 | Existing `Sun` (yaw 160, pitch 48) |
| Showroom downlights x 6 | Spot, 60 deg | `interior-day` | 2 of 6 soft (over the counters) | 3:1 | Replace the point lights `Showroom West` and `Showroom East` |
| Display case strips | Emissive strip plus 1 point light per case r 1.2 m | `#FFF6E8` | None | Accent | West and east window displays, the island |
| Fluorescent battens | Point, range inside the room | `interior-staff` | None, range contained | 2:1 | One per staff room, replacing the existing `DayLights` rows |
| Stockroom, strong room, basement | Off by day (existing rule: staff switch them on when they go in) | | | | |

### 5.4 Leaks

A light leaks when it lights a surface on the far side of a wall. Two causes, both checked by the lighting package:

| Cause | Rule |
| --- | --- |
| Unshadowed light | Its range sphere stays inside its room's bounds plus 0.1 m, or it casts shadows |
| Gaps in shadow casters | Walls, slabs and door leaves overlap by at least 20 mm at every junction; doors get a frame with a 30 mm stop that overlaps the leaf edge by 15 mm (pays TDD 10 "light leaks through door-leaf gaps") |

### 5.5 Global illumination

Adaptive Probe Volumes (APV) with two lighting scenarios, `Day` and `Night`, baked by the builder from the generated
scene; the phase picks the scenario at load. No lightmaps (the scene is regenerated; lightmap UVs on generated boxes
add a risk with no gain at this size). Probe spacing 0.5 m inside, 2 m outside; one box-projected reflection probe per
room, baked per scenario. If the APV bake cannot run in batch mode, the fallback is realtime lights plus a flat
ambient and per-room reflection probes, recorded as debt (TDD 10).

## 6. Post stack

One global `Volume` per phase with a profile under `Assets/_Project/Lighting/Profiles/`. Values are the starting key;
the lighting package tunes within the ranges and records the final values here.

| Effect | Day | Night | Range allowed | Why |
| --- | --- | --- | --- | --- |
| Tonemapping | ACES | ACES | fixed | Filmic shoulder for torch and LED hotspots |
| Color adjustments: post exposure | 0.0 | +2.0 | day -0.5..0.5, night 1..2.5 | Section 5.1; final value, tuned with the exposure test |
| Color adjustments: contrast | +8 | +12 | 0..20 | |
| Color adjustments: saturation | -5 | -18 | night -25..-10 | Pillar 3 |
| White balance: temperature, tint | 0, 0 | -12, +2 | night -20..-5 | Cool night read |
| Shadows midtones highlights | neutral | shadows `#D8E4FF` at 0.9, highlights `#FFF1E0` | | Cool shadows, warm practicals |
| Bloom | threshold 1.1, intensity 0.15, scatter 0.6 | threshold 0.9, intensity 0.3, scatter 0.65 | intensity <= 0.4 | LEDs and lamps bloom; walls never |
| Vignette | 0.18, smoothness 0.4 | 0.28, smoothness 0.45 | <= 0.35 | Frames the torch |
| Film grain | Thin1, 0.05 | Thin1, 0.14 | <= 0.2 | Hides banding in dark gradients |
| SSAO (existing renderer feature) | intensity 0.6, radius 0.25, direct 0.25 | same | | Contact shadows at skirting and props |
| Motion blur | off | off | fixed | First person, readability, comfort |
| Depth of field | off | off | fixed | The player must see detail at range |
| Chromatic aberration, lens distortion, panini | off | off | fixed | Pillar 1 |
| Anti-aliasing (camera) | SMAA High | SMAA High | fixed | Works with post, no ghosting on grilles and beams |

HDR stays on. Render scale 1.0. The Planning phase disables the world camera behind the opaque plan board (TDD 8e.8).

### 6.1 Final key on the art materials (M6.04 integration, 26-11-2026)

The first key (PR #158) was measured on the greybox colours. The art materials (PR #156) sit inside their 3.2 ranges
(measured with `LightingPass.MeasureAlbedo`, `Builds/albedo.txt`) but several classes are much darker than the greybox
colour they replaced: vinyl 0.19 linear luminance against about 0.35, painted steel 0.08 against about 0.32 (the orange
greybox door), brick 0.17 against 0.25, asphalt 0.06 (roof membrane, alley). The bands of 5.1 stand; the lights were
re-keyed against them. Post exposure is unchanged: day 0.0, night +2.0 (the +1.5 in the 5.1 column is the starting
value; +2.0 ships). Every other post value is the section 6 table.

| Light (builder) | Was | Now | Why |
| --- | ---: | ---: | --- |
| Sun, overcast (`JewellerBuilder.DaySunIntensity`) | 0.55 | 1.2 | Outside by day on brick and asphalt |
| Day ambient, flat, baked into the Day probes (`DayAmbient`) | 0.60, 0.62, 0.65 | 1.20, 1.24, 1.30 | Overcast sky fill, raised with the sun |
| Day battens: Consultation / Office | 1.8 / 1.5 | 1.9 / 1.6 | Centre of the band |
| Day battens: Corridor South and North | 0.75 each | 1.75 each | Vinyl floor, steel doors |
| Day battens: Staff Room / Stairwell | 1.4 / 1.4 | 1.9 / 2.6 | Vinyl floor, steel doors |
| Showroom spots and points, Workshop batten | 12, 2.8, 2.8 | unchanged | Already in band |
| Baked room fill, night (`LightingPass.FillTable`, x 0.6 x floor area / 8.75 m2): Office, Staff Room, Corridor, Stairwell | 0.31, 0.45, 0.6, 0.55 | 0.42, 0.6, 0.9, 0.6 | No night view below 0.02. The corridor lost its light when the alley fill moved (night 0.039 to 0.018): the old alley fill, 2.2 m from the back wall at 2.8 m high, reached it in the probes (baked spill; the real-time leak audit does not cover baked fills) |
| Same, night: Stockroom, Basement Stairs, Storage, Utility | 0.48, 0.035, 1.05, 0.72 | 0.55, 0.06, 1.25, 0.85 | Same |
| Baked room fill, day (x 0.4 x area): Stockroom, Strong Room, Basement Stairs | 0.9, 1.5, 0.07 | 1.2, 1.2, 0.13 | Dark band 0.02 to 0.05 by day |
| Outside sky fill (`OutsideFills`, x 4 night, x 16 day): Street | night 9, day 5.5 | night 3, day 0.3 | The sun and sky now light the street; the paving was close to clipping |
| Side Passage | one fill at 2.6 m, range 9: night 8, day 4.5 | three fills at 4 m along the passage, range 8, sharing night 23, day 11 | One fill between two walls 1.6 m apart made a hot stripe |
| Alley | one fill at 2.8 m, range 14: night 24, day 12 | three fills at 4 m along the alley, range 10, sharing night 46, day 17 | Same, and the corridor spill above |
| Roof | night 6.5, day 0 | night 60, day 5 | Asphalt membrane |
| Probe bake samples (direct, indirect, environment) | 32, 512, 256 | 128, 1024, 512 | Rebuild to rebuild spread inside the bands (about 20 s bake either way) |

The outside fills stand for the sky (urban sky glow at night, the overcast sky by day) and the night room fills for the
spill of the street and the standby practicals; they are baked only and have no fitting. No fitting light was added.

Measured on the art materials (`LightingTests.Exposure_Is_Keyed_Per_Phase`, mean log luminance after tonemapping, the
two consecutive proof rebuilds of 26-11-2026, each followed by the full suite green; target band of 5.1 in brackets):

| Stand point | Day | Night |
| --- | --- | --- |
| Showroom | 0.183, 0.181 (0.16 to 0.24) | 0.058, 0.058 (0.04 to 0.08) |
| Consultation | 0.221, 0.217 (0.16 to 0.24) | 0.065, 0.064 (0.04 to 0.08) |
| Office | 0.149, 0.149 (0.12 to 0.20) | 0.040, 0.040 (0.02 to 0.05) |
| Staff Room | 0.180, 0.183 (0.12 to 0.20) | 0.034, 0.035 (0.02 to 0.05) |
| Corridor | 0.142, 0.135 (0.12 to 0.20) | 0.028, 0.028 (0.02 to 0.05) |
| Workshop | 0.139, 0.149 (0.12 to 0.20) | 0.037, 0.037 (0.02 to 0.05) |
| Stairwell | 0.163, 0.153 (0.12 to 0.20) | 0.029, 0.029 (0.02 to 0.05) |
| Stockroom | 0.033, 0.032 (0.02 to 0.05) | 0.029, 0.027 (0.02 to 0.05) |
| Strong Room | 0.027, 0.026 (0.02 to 0.05) | 0.036, 0.033 (0.02 to 0.05) |
| Basement Stairs | 0.034, 0.033 (0.02 to 0.05) | 0.027, 0.027 (0.02 to 0.05) |
| Storage | 0.030, 0.030 (0.02 to 0.05) | 0.028, 0.028 (0.02 to 0.05) |
| Utility | 0.028, 0.028 (0.02 to 0.05) | 0.030, 0.029 (0.02 to 0.05) |
| Street | 0.244, 0.244 (0.20 to 0.28) | 0.067, 0.067 (0.05 to 0.09) |
| Side Passage | 0.224, 0.245 (0.20 to 0.28) | 0.059, 0.069 (0.05 to 0.09) |
| Alley | 0.241, 0.242 (0.20 to 0.28) | 0.067, 0.068 (0.05 to 0.09) |
| Roof | 0.250, 0.250 (0.20 to 0.28) | 0.062, 0.062 (0.05 to 0.09) |

Read in the frames (`Builds/Exposure`, `Builds/Snapshots/sp_*`): nothing clips and no room is black. The night is a
day-for-night read: rooms are legible in a strong blue cast (fill colour, white balance -12, cool shadows), the side
passage and the alley read nearer dusk than night because the street band (0.05 to 0.09) applies to every outside view.
Open points for the art milestone, not defects of this key: the blue cast is more saturated than pillar 3 wants; the
side passage fills light the top of the neighbour's wall at the passage mouth, seen from the street; the APV sampling
noise shows as a stipple where a wall meets a corner at 480 x 270. In-repo placeholder materials (rule 5).

## 7. Kit metrics (from GDD 3)

| Metric | Value | Source |
| --- | --- | --- |
| Grid | 0.1 m; every kit piece's pivot and extents snap to it | M6.02 acceptance |
| Wall thickness | 0.2 m | GDD 3 |
| Storey | 3.0 m clear, slab 0.2 m, ground floor 0 m, roof 3.2 m, basement floor -2.6 m | GDD 3, builder |
| Wall modules | 0.5, 1.0, 2.0 m wide; 3.0 m high; corner post 0.2 x 0.2 | Builder walls are runs between corner posts; modules replace runs |
| Door opening | 1.1 x 2.1 m clear (game metric, wider than a real 0.9 m door for the 0.35 m agent and the camera) | GDD 3 |
| Door leaf | 1.08 x 2.08 x 0.045 m; frame 0.1 x 0.06 m with a 0.03 m stop | 5.4 |
| Shop window sill, head | 0.6 m, 2.5 m | Builder |
| Skirting, cornice | 0.1 m, 0.08 m | |
| Counters, desks | 0.9 m, 0.72 m | Builder, GDD 13.7 |
| Cover piece | >= 1.2 m tall | GDD 3 |
| Stair | 40 deg ramp collider, visual risers 0.18 m | GDD 3 |
| Interact reach | 2.5 m: every interactable reads at that distance (prompt plus a visible handle) | GDD 2 |
| Texel density, architecture | 512 px/m | 1080p, fov 75: a wall at 1.4 m shows about 1 texel per pixel |
| Texel density, props in reach and hero items (loot, keypad, safe, notes) | 1024 px/m | Read at 2.5 m and closer |
| Texel density, exterior beyond 10 m | 256 px/m | |
| Texture sizes | 1024 or 2048, power of two; BC7 colour, BC5 normal, BC4 masks | |
| Triangles | Wall module <= 200; prop <= 3 k; hero prop <= 8 k; character LOD0 <= 15 k; FP arms <= 12 k; total in view <= 1.5 M (TDD 7) | |
| LOD | LOD0 above 25% screen height, LOD1 50% tris above 10%, LOD2 25% tris above 3%, cull below 1.5%. Interior props under 0.3 m: one LOD, cull below 1%. Wall modules and the in-repo box kit: no LOD | |
| Collision | Simple boxes from the builder; render meshes never collide | Existing |

## 8. Naming and folders

| Asset | Prefix | Example | Folder |
| --- | --- | --- | --- |
| Static mesh | `SM_` | `SM_Door_Leaf_A` | `Assets/_Project/Art/Environment/<Set>/` |
| Prop mesh | `SM_` | `SM_Prop_Kettle` | `Assets/_Project/Art/Props/` |
| Character | `SK_` | `SK_Guard` | `Assets/_Project/Art/Characters/` |
| Material | `M_<builder key>` for every material behind a `LevelKit.Mat` key (runtime code reads the key from the name); `M_<Class>_<Variant>` for any other | `M_FloorPublic`, `M_Steel_Painted` | `Assets/_Project/Materials/Art/` |
| Texture | `T_<Name>_<Map>`; maps `BC`, `N`, `MS` (metallic R, smoothness A), `AO`, `E` | `T_Terrazzo_BC` | next to its material set |
| Generated texture (editor tool) | `TG_` | `TG_Terrazzo_BC` | `Assets/_Project/Generated/Textures/` (not committed; rebuilt by the builder) |
| Volume profile | `VP_` | `VP_Night` | `Assets/_Project/Lighting/Profiles/` |
| Shader graph | `SG_` | `SG_BeamCone` | `Assets/_Project/Lighting/Shaders/` |
| Audio clip | `A_<Bus>_<Name>_<NN>` | `A_SFX_Footstep_Tile_03` | `Assets/_Project/Audio/` (outside files), `Assets/_Project/Generated/Audio/` (synthesised) |
| UI | see `docs/UI_STYLE_GUIDE.md` | | `Assets/_Project/UI/` |
| Outside file as downloaded | keep the source name, inside `Assets/_Project/ThirdParty/<Source>/<Pack>/` with `LICENSE.txt` and `SOURCE.md` (URL, date, licence) | | |

The material names the builder passes to `LevelKit.Mat` (`Wall`, `FloorPublic`, `Door`, ...) are stable keys: the
material library maps each key to an art material (TDD 8e.5). Renaming a key is a builder change.

## 9. L1 asset list

"In repo" is what can be built now inside the repository (procedural meshes from `LevelKit`, URP Lit materials,
textures generated in the editor, lights, volumes, UI Toolkit, synthesised audio), with the package that builds it
(TDD 8e.1). "Outside" is the file class and the CC0 source proposed to the owner (HANDOFF 5; not yet answered).

| Asset | Rooms | In repo (package) | Outside source | Gap without outside files |
| --- | --- | --- | --- | --- |
| Walls, slabs, ceilings | All | World-UV box kit with plaster, ceiling tile, terrazzo, vinyl, concrete (materials) | Plaster, ceiling, terrazzo, vinyl, concrete texture sets: ambientCG, Poly Haven | Procedural textures read clean but uniform |
| Skirting, cornice, ceiling grid | All interior | Box strips from the builder data (materials) | none needed | none |
| Door leaves and frames with stops | 13 doors | Box leaf plus frame and stop (lighting, for the leak rule) | Door hardware (handle, thumb turn, closer): Kenney or Quaternius props if any fit | Handles are boxes |
| Shop windows, laminated glass, grilles | Showroom | Glass exists; grille as slatted boxes (materials) | none needed | none |
| Display cases, island, tower, counters | Showroom | Box assemblies with veneer, stainless and glass (materials) | Furniture meshes: Kenney furniture kit (stylised) | Reads as shopfitting blocks |
| Safe | Strong room | Box body, door, dial cylinder (materials) | No safe model known in the four sources | Simple but credible |
| Racking, shelves | Stockroom, storage, strong room | Box assemblies, galvanised (materials) | Shelving meshes: Kenney | |
| Office desk, chairs, consultation table and cloth, lockers, kitchen counter, kettle | Office, consultation, staff room | Box assemblies (materials) | Furniture and prop meshes: Kenney, Quaternius | Chairs are blocks |
| Notice board, rota, closing checklist, safe code note | Staff room, office | Generated paper textures with real text (materials) | none needed | none |
| Keypad, alarm panel, fuse box, contacts, PIR heads, card readers | Corridor, utility, frames | Box devices (materials) plus emissive LEDs (lighting) | none needed at slice scale | none |
| Cameras | Showroom, corridor, strong room | Existing head plus beam cone mesh (lighting) | Camera model: Kenney | Box camera |
| Exit signs, light fittings, bell box | Interior, fascia | Emissive quads and boxes (lighting) | none needed | none |
| Stairs, handrail, roof hatch, ladder, light-well grate | Stairwell, roof, alley | Existing ramps plus visual risers and rails (materials) | none needed | none |
| Exterior: facades, pavement, asphalt, bins, lamp posts, van | Street, side passage, alley | Box facades with brick, paving, asphalt; lamp posts as cylinders; van as boxes (materials) | Brick, asphalt, paving sets: Poly Haven, ambientCG; vehicle and street props: Kenney (stylised) | Facades are flat walls; the van is a box |
| Loot: trays, watch boxes, gold case, cash box, display watch | Safe, stockroom, strong room, office, window | Box items with veneer, velvet, gold metal (materials) | none needed | Simple |
| Key cards | Staff room, guard belt | Existing coloured cards plus a printed face texture (materials) | none | none |
| Characters: night guard, day guard, 3 staff, 2 customers, police | Everywhere | Capsule mannequins as now (no change) | Rigged humanoids and locomotion: Quaternius (CC0, stylised low poly), retargeted | Not reachable: no believable people in the repo |
| First-person arms, tools | Player | none (no viewmodel today) | Arms: none known in the four sources; tools: Kenney or Quaternius props | Not reachable |
| Damage: forced lock splinters, cut-glass hole, drill marks | Doors, panes, safe | URP decal projector with generated masks (materials) | Decal textures: ambientCG | Simple masks |
| Sky | Exterior | Solid clear colour (existing); a gradient sky material (lighting) | Night and overcast HDRIs: Poly Haven | No sky detail; the street is enclosed so the loss is small |
| Audio | All | Synthesised bank and routing (audio) | Foley and ambience: Kenney audio packs; no CC0 voice in the proposed list | See section 10 |

### 9.1 Outside files per source (proposal, waiting for the owner's yes)

Names are from memory and must be checked on the site before download; pick by the material key of section 4, not by
the id. Every pack goes to `Assets/_Project/ThirdParty/<Source>/<Pack>/` with its licence and a `SOURCE.md`.

| Source | Licence | Files |
| --- | --- | --- |
| Poly Haven | CC0 | Texture sets at 2K (diffuse, normal, roughness, AO): one painted plaster, one concrete floor, one red brick, one asphalt, one paving slab, one brushed metal, one painted metal. HDRIs at 2K: one overcast urban street, one urban night |
| ambientCG | CC0 | Texture sets at 2K-JPG: one terrazzo, one ceiling tile, one vinyl or linoleum, one wood veneer, one galvanised metal, one felt fabric; decal sets: scratches, cracks |
| Kenney | CC0 | Furniture Kit; a city or urban props kit (lamp posts, bins); Car Kit (van); Impact Sounds; Interface Sounds |
| Quaternius | CC0 | One rigged humanoid character pack and its universal animation library (idle, walk, run, look-around, crouch) for M6.05 |

## 10. What ship quality needs that the repository cannot reach

| Area | Reachable in repo | Not reachable without outside files |
| --- | --- | --- |
| Materials | Coherent PBR surfaces with procedural textures at the right scale and roughness | Photographic detail: wood grain, brick variation, fabric weave, metal wear |
| Architecture | Watertight kit with trims, frames, rebates | Mouldings, ironmongery, fascia signage with real typography |
| Props | Recognisable box assemblies | Organic shapes: chairs, kettle, monitor, van, tools |
| Lighting and post | Everything in sections 5 and 6 | Nothing |
| UI | Everything in `docs/UI_STYLE_GUIDE.md` with the fonts that ship with Unity (Inter, Roboto Mono) | A display face for titles (optional) |
| Characters and arms | Nothing beyond capsules | All of M6.05 and M6.06 |
| Audio | Synthesised placeholders that make every rule audible | Natural foley, ambience recordings, voice barks (M6.07 "barks" has no CC0 source in the proposed list) |

The M6 exit "ship quality (art, audio, UI)" is therefore reachable for lighting, post and UI only. Art and audio reach
"coherent placeholder" in the repository and need the owner's yes on outside files for the rest.

## 11. Assumptions

| # | Assumption | Why |
| --- | --- | --- |
| 1 | Rob Run's look is not described anywhere in the repository; this bible takes only its tone | Not verifiable from the repo; no images were looked up |
| 2 | L1 is a European high-street shop (the code formats money with the euro sign) | `HeistState.Money` |
| 3 | The CC0 pack names in 9.1 are unverified | No internet access was used |
| 4 | APV baking works from a batch-mode editor on a generated scene | Not tried; fallback in 5.5 |
