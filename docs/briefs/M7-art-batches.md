# M12 art batches (weapons and force) for `docs/ART_PIPELINE.md` 5

M12.11. Design: `docs/GDD.md` 15.2, 15.5, 15.13, 15.15. File name kept as the design brief asked; the milestone is M12
(M7 is L2, the private bank). The integrator adds the rows below to the batch list of `docs/ART_PIPELINE.md` 5 on
`feature/M6-art-blender` and numbers them after the batches already queued (tools, vehicles, characters). Same rules,
review loop and budgets as every batch (ART_PIPELINE 2 to 4).

## Batch rows

| # | Batch | Content | State |
| --- | --- | --- | --- |
| W1 | `BatchW1_Firearms` | The nine weapons of GDD 15.2, each built from separate moving parts with pivots where the code moves them (15.13 viewmodel): compact pistol (frame, slide with an optics plate, standard and threaded barrels, 15-round magazine, trigger); snub revolver (frame, cylinder and crane on its swing pivot, ejector rod, hammer); replica blank pistol (frame, slide, 7-round magazine, blocked barrel insert; the converted barrel goes in W2); pump shotgun (receiver, sawn-off 30 cm and full 51 cm barrels, magazine tube, pump fore-end on its slide axis, pistol grip, full buttstock); compact SMG (receiver, charging handle, folding stock on its hinge, selector, 30-round magazine, top and under rails); folding-stock rifle 7.62 x 39 (receiver, dust cover, charging handle, folding stock, 41.5 and 21 cm barrels, handguard with rail adapter and side rail, 30-round magazine, selector); CEW (body, cartridge); pepper spray canister; club hammer | Planned |
| W2 | `BatchW2_Modifications` | Every modification of GDD 15.5 as its own model, seated on the W1 mount transforms (muzzle thread, optics plate, top rail, under rail, side rail, magazine well, receiver): pistol suppressor, SMG suppressor, rifle suppressor, compensators (pistol, SMG), converted replica barrel; red dot (plate and rail versions); weapon light (pistol and rail clamps), visible laser, light-and-laser unit; vertical foregrip; 24-round pistol magazine, 50-round SMG drum, 40-round rifle magazine, revolver speedloader (loaded and empty), shotgun side-saddle (6 shells), brass catcher | Planned |
| W3 | `BatchW3_AmmoEvidence` | Cartridges and spent cases: 9 x 19 (FMJ, JHP), 9 mm PAK blank, .38 Special, 7.62 x 39; 12 ga shells colour-coded by load (00 buck, birdshot, slug, breaching, bean bag), fired and unfired; CEW cartridge (fresh, spent with wires) and its ID tags; boxes of each; bullet-hole decal meshes per surface class (plaster, timber, steel, brick, concrete, crazed laminated glass at the three disc radii); blood set (GDD 15.8c, decided by Jayme: a physical consequence, not stylised): drops, trail segments, spatter fans at 0.15, 0.2 and 0.4 m on wall and floor, pools in growth stages to 0.6, 1.0 and 1.2 m, drag smears, shoe footprints (left, right, fading), the wound patch on clothing as a decal for the greybox capsule; wet and drying roughness variants; cable ties (open, closed loop, on wrists behind the back), a tape roll and a tape gag strip (worn and torn off) | Planned |
| W4 | `BatchW4_CarryKit` | Holsters (pistol inside-waistband, suppressor-ready outside-waistband, revolver), single-point sling for SMG and rifle, holdall (open and closed, with a rifle-shaped load), balaclava (worn shell for the viewmodel edge, dropped), soft body armour vest (IIIA, worn and on the loadout bench), magazine pouches; the bench mat and bench lamp for the modification screen (UI_STYLE_GUIDE 6.11) | Planned |
| W5 | `BatchW5_PoliceArmed` | Patrol duty belt (retention holster with the police pistol, cuffs, radio, torch), patrol vest; armed response kit: 5.56 carbine with light, optic and sling, team pistol, ballistic shield with a light and a viewport, helmet, plate carrier, distraction device (fired and unfired); the armed response van (unmarked, with a roof bar) as a row for the vehicles batch | Planned |
| W6 | `BatchW6_SecurityAdditions` | Rows for the security batch (`Batch04_SecurityFittings`): hold-up buttons (under-counter, desk, bench, with their housings), the lone-worker pendant on the guard's belt (clip, OK button, pull cord) and in a hand, the lone-worker card on the staff room board (with the check-in line), the assistant's wrist-coil keys, the shop phone on the sales counter (the negotiator's line) | Planned |
| W7 | `BatchW7_ArmedGuardKit` (for L2 and L3, built with those levels) | Cash-in-transit guard: duty belt with holster and pistol, vest, helmet with visor, radio with shoulder mic, the cash cases and the delivery trolley; close-protection guard: concealed holster, pistol, earpiece radio, vest under a jacket (the jacket with the characters); a guard radio handset for the L2 and L3 net (GDD 15.8d) | Planned, after M6 |

## Not in these batches

| Item | Where it goes | Why |
| --- | --- | --- |
| First-person arms and gloves | The characters and animation batch (owner: later) | Rigged with the arms animation set (GDD 15.13) |
| Takedowns, falls, carrying a person, a hostage held and walking in front, waking, being tied | Characters and animation (owner: later) | Need the rigged characters; until then capsules moved by code (TDD 8f.1) |
| A body bag, stretcher, paramedic kit | The characters batch, with the paramedics | Seen only after the entry |
| Characters in armed and unarmed poses, wounds on characters | Characters batch | Needs rigs |
| Muzzle flash, smoke, sparks, glass dust | VFX, not models | In-repo particles in the presentation package (M12.10) |

## Acceptance per batch (in addition to ART_PIPELINE 4)

| Check | Rule |
| --- | --- |
| Real dimensions | Each weapon within 3% of a real reference of its class (overall length, height, barrel); the reviewer is given the reference figures in the build script's docstring |
| Mount points | Every mount the GDD 15.5 table lists for a weapon exists as an empty with the mount name (`Mount_Muzzle`, `Mount_Optic`, `Mount_UnderRail`, `Mount_SideRail`, `Mount_Magazine`); every W2 model seats on it with no gap or overlap over 0.5 mm (reported in `metrics.json`) |
| Moving parts | Pivots at the real axis (slide travel, cylinder crane, pump travel, stock hinge); travel distances in `metrics.json` |
| No branding | No real maker marks, logos or serial formats; generic markings only |
| Budgets | Weapon 8 k triangles (hero prop: seen at 0.4 m in first person), modification 2 k, cartridge 300, decal 50 |
| Materials | New slots for `ART_BIBLE` 4: `Steel_Blued` (`#2B2E33`, metallic 1, smoothness 0.55), `Polymer_Black` (`#1F2124`, 0, 0.35), `Brass_Cartridge` (`#B08D57`, 1, 0.6), `Rubber_Black`, `Nylon_Webbing`; the integrator adds them to the art bible and `MaterialLibrary` |
