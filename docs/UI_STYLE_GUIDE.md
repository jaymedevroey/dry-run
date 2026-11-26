# UI style guide

M6.08 (#76), design half. Proposal for sign-off (decisions with rejected alternatives: GDD 14.9). The UI package builds
it (`docs/briefs/M6-ui.md`); the feedback and tutorial packages build their own layers to the same tokens.

## 1. Rules

| Rule | Value |
| --- | --- |
| Technology | UI Toolkit runtime only (UXML, USS, a theme `.tss`, `PanelSettings`). No IMGUI anywhere in the runtime assembly (checked, TDD 8e.7). No uGUI canvases |
| Input | Mouse and keyboard only. No gamepad navigation in M6 |
| Reference resolution | 1920 x 1080. `PanelSettings`: Scale With Screen Size, reference 1920 x 1080, match 1 (height), so 16:10 and 21:9 keep vertical sizes and gain width |
| Safe margin | 48 px from every screen edge for anything that is not full-bleed |
| Tone | Serious, quiet, typographic. No glow, no gradients on controls, no drop shadows except the 1 px panel edge, no icons that are not functional |
| Language | English, sentence case for body and buttons ("Start the heist"), uppercase only for the three title styles. No exclamation marks |
| Numbers | Thousands separator, no decimals for money (`HeistState.Money`); seconds as whole numbers on screen |
| Silence | A silent alarm changes nothing on any layer (GDD 13.2). Checked by the UI and feedback packages |

## 2. Fonts

Only fonts already on this machine with the Unity 6000.4.8f1 editor, under
`C:\Program Files\Unity\Hub\Editor\6000.4.8f1\Editor\Data\Resources\Fonts\`, each with its licence file beside it. The UI
package copies them into the project with their licence files; nothing is downloaded.

| Family | Files copied | Licence file copied | Use |
| --- | --- | --- | --- |
| Inter | `Inter-Regular.ttf`, `Inter-SemiBold.ttf`, `Inter-Italic.ttf` | `Inter-LICENSE.txt` | All text |
| Roboto Mono | `RobotoMono-Regular.ttf`, `RobotoMono-Bold.ttf` | `RobotoMono-LICENSE.txt` | Figures that line up: money, seconds, codes, slot counts, scale bar |

Target folder `Assets/_Project/UI/Fonts/`, one TextCore `FontAsset` (dynamic, SDF) per file, referenced from USS with
`-unity-font-definition`. A display face for titles is on the outside-files wish list (ART_BIBLE 10); Inter SemiBold
with tracking stands in and is not a placeholder: it can ship.

### 2.1 Type scale (px at 1080p)

| Token class | Font | Size / line | Tracking | Case | Use |
| --- | --- | --- | --- | --- | --- |
| `.dr-display` | Inter SemiBold | 56 / 64 | 6% | Upper | End screen and visit-over title |
| `.dr-title` | Inter SemiBold | 32 / 40 | 4% | Upper | Screen titles: LOADOUT, PLAN BOARD, PAUSED |
| `.dr-label` | Inter SemiBold | 14 / 20 | 10% | Upper | Section headers in panels, HUD labels |
| `.dr-heading` | Inter SemiBold | 22 / 28 | 0 | Sentence | Selected record, banner first line |
| `.dr-body` | Inter Regular | 18 / 26 | 0 | Sentence | Body, buttons, prompts |
| `.dr-body-s` | Inter Regular | 16 / 22 | 0 | Sentence | Panel facts, tooltips, guidance second line |
| `.dr-caption` | Inter Regular | 14 / 20 | 1% | Sentence | Legend, hints, scale bar label. Smallest size on any screen |
| `.dr-mono` | Roboto Mono Regular | 18 / 26 | 0 | | Money, seconds, codes |
| `.dr-mono-s` | Roboto Mono Regular | 14 / 20 | 0 | | Slot counts, zoom percent |
| `.dr-quote` | Inter Italic | 18 / 26 | 0 | Sentence | The guidance line (spoken words) |

## 3. Tokens

USS custom properties on `:root` in `Assets/_Project/UI/Theme/Tokens.uss`, imported by `DryRun.tss`. Every other style
sheet uses `var(--token)`; layers built outside the UI package use `var(--token, <hex>)` with the hex of this table as
fallback, so they render correctly before the theme merges.

### 3.1 Colour

| Token | Hex | Use |
| --- | --- | --- |
| `--dr-ink-950` | `#0B0D10` | Full-screen scrim base (with opacity) |
| `--dr-ink-900` | `#14171C` | Screen background |
| `--dr-ink-800` | `#1E232A` | Panel background |
| `--dr-ink-700` | `#2A313A` | Dividers, control borders, tab rail |
| `--dr-ink-600` | `#3A424D` | Hover fill on dark |
| `--dr-paper-100` | `#ECE8DF` | Primary text on dark |
| `--dr-paper-300` | `#C9C4B8` | Secondary text |
| `--dr-paper-500` | `#9A968C` | Tertiary text, legend |
| `--dr-disabled` | `#7A828C` | Disabled text |
| `--dr-brass` | `#D9B36C` | Primary action, selection, focus ring (the trade: brass, gold) |
| `--dr-brass-ink` | `#14171C` | Text on brass |
| `--dr-alert` | `#B3261E` | Loud alarm fill, danger button fill |
| `--dr-alert-text` | `#FF7A70` | Alert text and lines on dark |
| `--dr-warn` | `#F5A524` | Warning (staff zone, entry delay), suspicion |
| `--dr-warn-ink` | `#14171C` | Text on warn fill |
| `--dr-info` | `#4CA8E0` | Learned intel, informational |
| `--dr-scrim` | `rgba(11, 13, 16, 0.82)` | Behind modal screens over the world |
| `--dr-hud-shade` | `rgba(11, 13, 16, 0.55)` | Behind HUD text over the world |
| Plan board inks (on paper) | | |
| `--dr-board-paper` | `#E8E4DA` | The print |
| `--dr-board-grid` | `rgba(30, 35, 40, 0.08)` minor, `0.16` major | 1 m and 5 m grid |
| `--dr-board-ink` | `#1E2328` | Walls, labels, structure |
| `--dr-board-graphite` | `#5A6068` | Room fill hatch, unknown-space edge, dimensions |
| `--dr-board-red` | `#B23A2E` | Security: cameras, wedges, sensors, panel, guard route, maglocks |
| `--dr-board-blue` | `#2F5D8A` | Access: doors, entries, locks, cards, getaway |
| `--dr-board-ochre` | `#8A5D0F` | Value: loot, safe, cash |
| `--dr-board-route` | `#233A5E` | The player's drawn route (marker) |
| `--dr-board-select` | `#D9B36C` | Selection halo (same as brass) |

### 3.2 Spacing, size, radius

| Token | Value | Token | Value |
| --- | --- | --- | --- |
| `--dr-space-1` | 4 px | `--dr-space-8` | 32 px |
| `--dr-space-2` | 8 px | `--dr-space-12` | 48 px (safe margin) |
| `--dr-space-3` | 12 px | `--dr-space-16` | 64 px |
| `--dr-space-4` | 16 px | `--dr-radius` | 2 px (controls), 0 (panels) |
| `--dr-space-6` | 24 px | `--dr-border` | 1 px, focus ring 2 px |
| `--dr-control-h` | 44 px (buttons, rows) | `--dr-control-h-s` | 32 px (tabs, chips, view controls) |
| `--dr-panel-w` | 480 px (plan board side panel) | `--dr-crosshair` | 4 px dot |

### 3.3 Motion

| Token | Value | Use |
| --- | --- | --- |
| `--dr-dur-fast` | 120 ms | Hover, press |
| `--dr-dur-base` | 200 ms | Show and hide of HUD lines, toasts |
| `--dr-dur-slow` | 320 ms | Screens in and out |
| Easing | `ease-out` in, `ease-in` out | |

## 4. Layers

One `PanelSettings` per layer from `UiPanels.Get(sortingOrder)` (TDD 8e.5), all with the settings of section 1.

| Layer | `UiLayer` | Owner | Content |
| --- | ---: | --- | --- |
| HUD | 0 | ui | Crosshair, prompt, hold progress, room and zone, status, banners, toasts, loadout strip |
| Feedback | 10 | feedback | Directional detection indicators, noise ring, interactable brackets, loud-alarm edge pulse |
| Guidance | 20 | tutorial | The guidance line |
| Screen | 100 | ui | Loadout, plan board, visit over, end screen |
| Pause | 200 | ui | Pause and options |

A screen at order 100 hides the HUD, feedback and guidance layers below it except where section 6 says otherwise
(the guidance line stays visible over the plan board).

## 5. Components

Classes in `Assets/_Project/UI/Theme/Components.uss`. States are USS pseudo-classes (`:hover`, `:active`, `:focus`,
`:disabled`, `:checked`) or the modifier classes listed.

| Component | Class | Anatomy | Normal | Hover | Pressed | Focus | Disabled | Selected / other |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Primary button | `.dr-btn.dr-btn--primary` | 44 px high, 24 px side padding, `.dr-body` SemiBold | brass fill, brass-ink text | brass +8% lightness | brass -10% | 2 px paper-100 ring, 2 px offset | ink-700 fill, disabled text | |
| Secondary button | `.dr-btn` | same | transparent, 1 px ink-700 border, paper-100 text | ink-600 fill | ink-700 fill | brass ring | disabled text, ink-700 border | |
| Danger button | `.dr-btn.dr-btn--danger` | same | alert fill, paper-100 text | +8% | -10% | paper ring | as secondary disabled | |
| Ghost button | `.dr-btn.dr-btn--ghost` | 32 px, no border | paper-300 text | paper-100 text, ink-600 fill | ink-700 | brass ring | disabled text | |
| Tool chip | `.dr-chip` | 44 px row: check square 16 px, name, slots (mono-s), price (mono-s, right) | ink-800, 1 px ink-700 | ink-600 | ink-700 | brass ring | disabled text, tooltip "Does not fit: N slots left" | `:checked`: brass left bar 4 px, check filled brass |
| Choice row | `.dr-choice` | 44 px: radio 16 px, label, price right | as chip | as chip | | brass ring | | `.is-selected`: brass radio, label SemiBold |
| Tab | `.dr-tab` | 32 px, label plus count (mono-s) | paper-300 text, no fill | paper-100 | | brass underline 2 px | disabled text when the storey has no record | `.is-selected`: paper-100, brass underline 2 px |
| Panel | `.dr-panel` | ink-800, 1 px ink-700 left edge, 24 px padding | | | | | | |
| Section header | `.dr-section` | `.dr-label` paper-500, 1 px ink-700 rule 8 px below | | | | | | |
| Banner | `.dr-banner--alert`, `--warn` | Top centre, 640 px wide, 64 px min, 16 px padding; first line `.dr-heading`, second `.dr-body-s` | alert fill with paper text; warn fill with warn-ink text | | | | | Enters with `--dr-dur-base` slide 8 px down |
| Toast | `.dr-toast` | Bottom left above the status, `.dr-body-s`, 4 px info bar on its left | hud-shade fill | | | | | Lives 3 s (GDD 12 "Learned" line), fades out `--dr-dur-base` |
| Prompt | `.dr-prompt` | Key cap plus verb under the crosshair at +56 px | `.dr-body` paper-100 on hud-shade | | | | | `.is-blocked` (locked, held shut): verb in paper-300 |
| Key cap | `.dr-key` | 28 px square, 1 px paper-300 border, radius 2, `.dr-mono-s` letter | | | | | | |
| Hold bar | `.dr-hold` | 240 x 4 px under the prompt, track ink-700, fill paper-100; noise line `.dr-caption` under it | | | | | | Fill brass while holding |
| Slot strip | `.dr-slots` | Bottom centre, cells 160 x 48, 8 px gap: number key cap plus tool name | hud-shade, paper-300 | | | | | `.is-equipped`: 2 px brass top bar, paper-100 text |
| Budget bar | `.dr-budget` | 8 px track ink-700, fill paper-100; over budget: fill alert, text alert-text | | | | | | |
| Problem list | `.dr-problems` | `.dr-body-s` alert-text, each line prefixed by a 6 px square | | | | | | |
| Tooltip | `.dr-tip` | ink-900 at 96%, 1 px border in the record's ink, 12 px padding, max 360 px | | | | | | Follows the hovered marker, flips at panel edges |
| Guidance line | `.dr-guide` | Bottom centre, 900 px max, 96 px above the slot strip: speaker `.dr-label` brass, line `.dr-quote` paper-100 on hud-shade | | | | | | Fades in 200 ms, holds at least 6 s (TDD 8e.5), fades out 320 ms |

## 6. Screen inventory

All layouts at 1920 x 1080. Coordinates are px from the top-left; boxes are approximate and the UI package may move
them by up to 16 px. Element names in brackets are the names tests click (TDD 8e.6) and are part of the contract.

### 6.1 HUD, night

```
+------------------------------------------------------------------------------------------------+
| 48,48 Room name (.dr-label paper-300)            [ALARM banner 640x64, top centre, y 48]   1872,48 |
| Stockroom                                          ALARM                       Loot  8,000 / 55,000|
|                                                    Glass broken in the shop window   Load 1 (88%)  |
|                                                    [keypad line under it, warn]      Card level 2  |
|                                                    The keypad is beeping             POWER OUT     |
|                                                                                                    |
|                                          . (crosshair 4 px, 960,540)                               |
|                                   [E] Hold: Lock pick (14 s)        (prompt, y 596)                 |
|                                   ================------- (hold bar 240x4, y 632)                   |
|                                   Heard within 1 m while you work (caption, y 644)                 |
|                                                                                                    |
| Learned: Strong room camera (toast, 48,900)                                                        |
|                                [1 Lock pick][2 Crowbar][3 Glass cutter]   (slot strip, y 984)      |
+------------------------------------------------------------------------------------------------+
```

| Element | Shows | Source (existing API) |
| --- | --- | --- |
| Room | `RoomVolume.At(feet).roomName` | as `Hud` now |
| Status block, top right, right-aligned, `.dr-mono` figures | Loot of total, load and speed, key card level, POWER OUT | `HeistState.Loot`, `lootTotal`, `Inventory.Load`, `SpeedMultiplier`, `KeyLevel`, `HeistState.PowerOn` |
| Alarm banner | `Hud.AlarmLine` (loud only) | `Hud.AlarmText` |
| Keypad line | `Hud.KeypadLine` | `Hud.KeypadText` |
| Prompt, hold bar, noise line | `Interactor.Prompt`, `HoldPrompt`, `HoldProgress`, `IsHolding`, equipped tool noise | as `Hud.DrawHold` now |
| Slot strip | `Inventory.Loadout`, `Equipped` | as now |
| Awareness meter | Removed from the HUD: detection is the feedback layer's directional indicators (GDD 14.4) | |

### 6.2 HUD, day

```
| Showroom                                        [warning banner, warn fill]                       |
| Public (zone chip: Public paper-300 / Staff only warn / Restricted alert-text)                    |
|                                                  Staff only. Back to a public area in 7 s          |
|                                                  Seen by Manager                                   |
|                                   .                                                                |
|                             [E] Take key card                                                      |
| Learned: Back Door (toast)                                                                         |
```

Sources: `Hud.ZoneLabel`, `Hud.WarningLine`, `Hud.LearnedLine` (kept as the testable text API), `Recon.Instance`.

### 6.3 Loadout (night without a plan)

```
+------------------------------------------------------------------------------------------------+
|                                    LOADOUT (title, y 160)                                         |
|                                    Slots 3 / 4 (mono)                                             |
|            +------------------------------------------------------------------+ 560,280 800 wide |
|            | [x] Lock pick         1 slot   Opens tier 1 and 2 locks, slowly and almost silently.  |
|            | [ ] Crowbar           2 slots  Forces tier 1 and 2 locks and glazing fast. ...        |
|            | [ ] Drill (disabled)  3 slots  Does not fit: 1 slot left                              |
|            | [x] Glass cutter      1 slot   Cuts through glazing quietly in 8 s. ...               |
|            +------------------------------------------------------------------+                  |
|                                    [ Start ] primary (loadout-start), y 720                       |
+------------------------------------------------------------------------------------------------+
```

Names: `loadout-tool-<ToolId>` (`loadout-tool-LockPick`), `loadout-start`. Behaviour unchanged from `LoadoutScreen`.

### 6.4 Plan board

The board is a print of an architect's floor plan on drafting paper, annotated in four inks, on a dark desk. It replaces
the glowing blue blueprint the owner rejected (lesson 19).

```
+------------------------------------------------------------------------------------------------+
| PLAN BOARD  Jeweller . drawn only from what you have seen        Wheel zoom . Right-drag pan     |
| [Basement 3] [Ground 18] [Roof 2]                                   [-] [+] [Fit] 140%           |
| +--------------------------------------------------------------+ +----------------------------+ |
| | paper #E8E4DA, 1 m / 5 m grid                                 | | SELECTED                   | |
| |                                                               | | Back Door                  | |
| |   ink walls 3 px, room names .dr-caption ink                  | | Entry . Corridor           | |
| |   unknown space: graphite 45 deg hatch, no walls              | | tier 2, opens by hand ...  | |
| |   red ink: camera wedge (filled 12%), guard route dashed       | | [Use as entry]             | |
| |   blue ink: doors, entries (E), getaway (V)                   | | ENTRY . the night starts.. | |
| |   ochre ink: loot ($), safe                                   | | (o) Back Door  ( ) Front.. | |
| |   route: 4 px marker line, round joints, numbered points      | | GETAWAY . the van waits    | |
| |                                                               | | (o) Alley 1,500            | |
| |   tooltip on hover                                            | | LOADOUT . slots 3 / 4      | |
| |                                                               | | [x] Lock pick  1  400      | |
| | scale bar 0-5 m (mono-s)                                      | | ROUTE . 4 points           | |
| +--------------------------------------------------------------+ | [Draw route][Undo][Clear]  | |
| legend: shape + ink + word for every kind                        | BUDGET  ====----           | |
|                                                                  | Cost 1,900  Left 2,100     | |
|                                                                  | [Scout again][Start heist] | |
|                                                                  +----------------------------+ |
+------------------------------------------------------------------------------------------------+
```

| Region | Box | Notes |
| --- | --- | --- |
| Desk | full screen, ink-900 | |
| Header | 48,40 to 1872,88 | Title, subtitle `.dr-body-s` paper-300, controls hint `.dr-caption` |
| Tabs | 48,104, 32 px high | `plan-tab-Basement`, `plan-tab-Ground`, `plan-tab-Roof` |
| View controls | right of the tabs, above the map | `plan-zoom-out`, `plan-zoom-in`, `plan-fit` |
| Map | 48,152 to 1376,1000 | `plan-map`: a custom element drawing with `Painter2D` (walls, wedges, routes, grid); markers are child elements so they hover, pick and carry labels |
| Legend | 48,1008 to 1376,1040 | Shape, ink and word per kind: never colour alone |
| Side panel | 1392,152 to 1872,1040, 480 wide | Sections as in `PlanBoard.Panel` today, same order |
| Buttons | panel bottom | `plan-scout` secondary, `plan-start` primary (disabled with problems listed above it) |

| Marker | Shape (16 px) | Ink | Glyph |
| --- | --- | --- | --- |
| Entry | Square outline with a notch on the outside face | blue | E |
| Door | Leaf arc symbol across the opening (architectural) | blue | none |
| Camera | Filled triangle pointing along its yaw, wedge between its sweep ends at 12% fill | red | C |
| Guard | Dashed route loop, filled circle at each waypoint | red | P |
| Sensor, panel, keypad | Circle outline | red | A, # |
| Maglock | Bar across the door | red | M |
| Loot | Diamond filled | ochre | $ |
| Safe | Square filled with a dial ring | ochre | S |
| Key card | Small rectangle | blue | K |
| Fuse box | Square outline with a bolt stroke | graphite | F |
| Note | Folded-corner square | graphite | N |
| Getaway | Rectangle 2 x 4 m to scale | blue | V |
| Hiding spot | Dotted outline of its volume | graphite | H |
| Selection, guidance focus | 3 px brass halo, 4 px off the marker; the guidance focus pulses 1 Hz | brass | |

Names: `plan-entry:<intel id>`, `plan-getaway:<intel id>`, `plan-tool-<ToolId>`, `plan-use-entry`, `plan-use-getaway`,
`plan-route-draw`, `plan-route-undo`, `plan-route-clear`. Mouse: as `PlanBoard.HandleMouse` today (wheel zoom at the
pointer, right or middle drag pan, left click select or add a route point, right click without drag removes the last
point while drawing). The model (`PlanBoardModel`) is unchanged.

### 6.5 Visit over and thrown out (day)

```
|                         VISIT OVER  /  THROWN OUT  (.dr-display, y 400)                          |
|               You left the shop.  /  Manager caught you where customers do not go. Heat 1.       |
|                           Everything you learned is kept.                                         |
|                              Plan board in 3 s (mono)                                             |
```

Scrim `--dr-scrim` over the world. Text from the existing `Hud.DrawDay` strings.

### 6.6 End screen (night)

```
|                               CLEAN GETAWAY (.dr-display, y 360)                                 |
|                      Clean: no alarm all night. (.dr-heading)                                    |
|                 Take        55,000 of 55,000   (.dr-mono, label paper-300)                        |
|                 Heat        +0, now 0 of 5                                                       |
|              [ Try the night again ] (end-retry)   [ Back to the plan board ] (end-plan)          |
|              R and P still work (caption)                                                         |
```

Title and lines from `Hud.EndTitleFor`, `OutcomeLine`, `EndTextFor` (kept). Arrested uses `--dr-alert-text` for the title;
every other outcome paper-100. Buttons do what `InputFrame.restart` and `InputFrame.plan` do today.

### 6.7 Pause

```
|                                    PAUSED                                                         |
|                              [ Resume ]        (pause-resume, primary)                            |
|                              [ Restart the night ] (pause-restart; night only)                    |
|                              [ Plan board ]    (pause-plan; night only)                           |
|                              OPTIONS                                                              |
|                              Guidance        [on/off]  (pause-guidance)                           |
|                              Volume          [----o---] (pause-volume)                            |
|                              Mouse sensitivity [---o---] (pause-sensitivity)                      |
|                              [ Quit to desktop ] (pause-quit, danger)                             |
```

Esc opens and closes it (`InputFrame.pause`). Pausing sets `Time.timeScale = 0` and freezes the player; resuming
restores both and relocks the cursor. Options bind to `GameOptions` (TDD 8e.5). Not available while the plan board or
the loadout screen is open (Esc there does nothing in M6).

### 6.8 Guidance line (tutorial layer)

```
|                       OSKAR (.dr-label brass)                                                     |
|          "Count the cameras before you count the stock." (.dr-quote, max 900 wide)               |
```

Bottom centre, 96 px above the slot strip, over everything except the pause layer. One line at a time.

### 6.9 Feedback layer (owned by the feedback package; listed for layout)

| Element | Place | Look |
| --- | --- | --- |
| Detection indicator, one per watcher with a meter above 0 | Arc on a 280 px radius circle around the screen centre, at the watcher's bearing | 48 px wide chevron; outline paper-100 at Unaware; warn at Suspicious (meter >= 0.4 or guard Investigate); filled warn at Search; filled alert pulsing 2 Hz at Chase or 1.0 |
| Noise ring | Centred low, 64 px under the crosshair | Ring whose diameter scales with the emitted radius (1 m = 8 px, 12 m = 96 px), paper-300, fades in 600 ms |
| Interactable brackets | Corners of the focused interactable's screen bounds | 2 px paper-100 corners, 12 px long; brass while holding |
| Loud alarm edge | Screen edges | 24 px alert gradient at 25% pulsing 1 Hz while the siren sounds |

### 6.10 HUD, weapons (M12, GDD 15.14)

```
|                                                                       Masked   (status block, paper-300)|
|                                                                       Wounded  (status block, warn)     |
|                                   .  (hip: 4 px dot; aimed: none)                                        |
|                             [G] Get down          (prompt, y 596)                                        |
|                             [E] Restrain (4 s)                                                           |
|                                [1 Lock pick][2 Pistol][3 Crowbar]   (slot strip)     Pistol 9 mm   (1872,960 right) |
|                                                                                  12 / 30  SEMI  o  (mono)         |
```

| Element | Shows | Source |
| --- | --- | --- |
| Weapon block (`hud-weapon`), bottom right, right-aligned | Name `.dr-body-s` paper-300; rounds in the magazine / spare `.dr-mono` paper-100; fire mode `.dr-mono-s`; a 6 px filled dot when a round is chambered; magazine 0: the count in `--dr-warn` | `WeaponHandler.Drawn` (`Def.name`, `InMagazine`, `Spare`, `Mode`, `Chambered`) |
| Crosshair | Hip: the 4 px dot, opacity 1 when steady, 0.6 while spread is over 2 deg; aimed: hidden | `WeaponHandler.Aiming`, `CurrentSpread` |
| Status block additions | `Masked` paper-300; `Wounded` warn | `Identity.Masked`, `Wounds.State` |
| Prompts | "G Get down", "G Open it", "E Restrain (4 s)", "E Take pendant (2 s)", "X Surrender" (hold bar while held) | `Threat.Prompt` |
| Slot strip | Weapons as tools; the cell carries the carry word under the name (`Holster`, `Coat`, `Bag`) in `.dr-caption` | `Inventory.Carried` |
| Never | Hit markers, kill confirmations, damage numbers, health bars, icons over people | GDD 15.14 |

### 6.11 Modification bench (M12)

Opened from the loadout screen (`loadout-bench:<WeaponId>`) and from the plan board's loadout (`plan-bench:<WeaponId>`),
at order 100, over the screen it came from. The bench is a workshop mat on the dark desk; the weapon model lies on it,
rendered by a camera into a render texture (lit by the bench key: one warm top light, one cool fill).

```
+------------------------------------------------------------------------------------------------+
| BENCH  Compact pistol 9 x 19                                          Budget left 1,850 (mono)    |
| +--------------------------------------------------------------+ +----------------------------+ |
| |                                                               | | MUZZLE                      | |
| |      weapon render, 1280 x 720, orbit by right-drag           | | (o) None                    | |
| |                                                               | | ( ) Pistol suppressor 1,200 | |
| |      (o) brass hotspot per mount point, 16 px ring            | |     Heard 543 > 55 m (subs.)| |
| |          label .dr-caption beside it                          | |     Concealed > Bulky       | |
| |                                                               | | ( ) Compensator  150 (dis.) | |
| |                                                               | |     Needs threaded barrel   | |
| +--------------------------------------------------------------+ | STATS (mono, delta in brass)| |
|  [Muzzle] [Optic] [Rail] [Magazine] [Barrel] [Ammunition]  tabs  | Heard 543  Ident. 543       | |
|                                                                  | Spread 3.0 / 0.6  Recoil 2.5| |
|                                                                  | Draw 0.8  Slots 1  Conceal C| |
|                                                                  | [Done] (bench-done, primary)| |
+------------------------------------------------------------------------------------------------+
```

| Region | Box | Notes |
| --- | --- | --- |
| Render | 48,152 to 1376,872 | `bench-view`; right-drag orbits, wheel zooms (scripted: `uiDrag`, `uiScroll`) |
| Hotspots | on the render, at the model's mount transforms projected | `bench-mount:<Mount>` (`bench-mount:Muzzle`); selected: 3 px brass halo |
| Mount tabs | 48,888, 32 px | `bench-tab:<Mount>`; disabled for a mount the weapon does not have |
| Options | side panel 1392,152, 480 wide | `.dr-choice` rows `bench-option:<ModId>`, price right; under each, its deltas `.dr-caption`; illegal or unaffordable: disabled, the reason in `.dr-caption` alert-text (GDD 15.5 table wording) |
| Stats | side panel | Every 15.2 column the build changes, `.dr-mono`, changed values in brass with the old value struck in paper-500 |
| Buttons | panel bottom | `bench-done` primary; `bench-reset` ghost |

### 6.12 Plan board, armed approach (M12)

| Addition | Place | Names, look |
| --- | --- | --- |
| Approach | Side panel, first section | `plan-approach:Night`, `plan-approach:Day` (`.dr-choice`); Day lists only the front door as entry |
| Weapons in the loadout | Loadout section, after the tools | `.dr-chip` rows `plan-weapon-<WeaponId>`; a `Bench` ghost button per row (`plan-bench:<WeaponId>`); slots and price include the build |
| Mask, restraints | Loadout section | Two fixed rows, 0 slots, checked by default for a Day approach |
| Markers | Map | Hold-up button: red circle outline with `!`; cover point (police): red tick; mask point: route marker with `M` (the player places it while drawing the route) |
| Risk panel | Under the budget | `.dr-body-s` paper-300 lines from GDD 15.9 for the loadout: "If a shot is fired: armed police in 45 s, armed team at 300 s"; "Weapon seen: heat +1, take x 0.6"; shown only with a weapon in the loadout; never a hint about the level |

## 7. Diegetic and overlay

| Information | Where it lives | Why |
| --- | --- | --- |
| Camera sees you | Diegetic: the beam turns red (existing) | Pillar 2, the light is the security |
| Guard state | Diegetic (pace, torch direction) plus feedback overlay (indicator shape) | The overlay exists because a first-person view hides what is behind you |
| Entry delay | Diegetic: keypad beep and amber LED blink; overlay keypad line | Real cue first; the line until audio ships |
| Loud alarm | Diegetic: siren, bell box strobe; overlay banner and edge pulse | |
| Silent alarm | Nothing | GDD 13.2 |
| Police stages | Diegetic: blue light, car sound, officers | No countdown anywhere (M4 removed it) |
| Intel learned | Overlay toast | No diegetic equivalent short of a notebook animation (parked with the FP arms) |
| Codes, rota, notes | Diegetic: readable paper textures at 2.5 m; overlay prompt | |
| Loot, load, card level, power | Overlay status block | A player would know these without looking |
| Zone (public, staff) | Overlay zone chip by day | Real shops sign it; a "Staff only" sign on the staff door is also placed (materials) |
| Plan board | Diegetic in fiction (the planner's print), screen in presentation | |

## 8. Contrast and colour-blind safety

Contrast ratios computed with the WCAG 2.1 formula. Target: 4.5:1 for text, 3:1 for large text (>= 24 px or 18 px
SemiBold) and for non-text signals.

| Foreground | Background | Ratio | Use | Pass |
| --- | --- | ---: | --- | --- |
| paper-100 `#ECE8DF` | ink-800 `#1E232A` | 12.9 | Body on panel | yes |
| paper-300 `#C9C4B8` | ink-800 | 9.1 | Secondary | yes |
| paper-500 `#9A968C` | ink-800 | 5.4 | Tertiary, legend | yes |
| disabled `#7A828C` | ink-800 | 4.1 | Disabled (exempt; above 3:1) | yes |
| brass `#D9B36C` | ink-800 | 8.0 | Focus ring, selection | yes |
| brass-ink `#14171C` | brass | 9.1 | Primary button text | yes |
| alert-text `#FF7A70` | ink-800 | 6.2 | Alert text | yes |
| paper-100 | alert `#B3261E` | 5.4 | Alarm banner text | yes |
| warn-ink `#14171C` | warn `#F5A524` | 8.8 | Warning banner text | yes |
| warn | ink-800 | 7.7 | Warn lines and chevrons | yes |
| info `#4CA8E0` | ink-800 | 6.0 | Toast bar | yes |
| board ink `#1E2328` | paper `#E8E4DA` | 12.5 | Walls, labels | yes |
| board red `#B23A2E` | paper | 4.7 | Security ink | yes |
| board blue `#2F5D8A` | paper | 5.4 | Access ink | yes |
| board ochre `#8A5D0F` | paper | 4.5 | Value ink | yes |
| board graphite `#5A6068` | paper | 5.0 | Structure | yes |
| route `#233A5E` | paper | 9.0 | Route | yes |

HUD text over the world always sits on `--dr-hud-shade`, so its contrast does not depend on the scene.

| Signal | Never by colour alone: also |
| --- | --- |
| Alarm vs warning | Word (ALARM / Staff only), position, edge pulse only for the alarm |
| Detection level | Indicator shape: outline, filled, pulsing |
| Board kinds | Shape and glyph per kind and the word in the legend; red and blue inks differ in lightness as well as hue |
| Selected | Brass halo plus SemiBold label |
| Disabled | Lower contrast plus the reason in a tooltip or problem line |
| Over budget | Number in alert-text plus "Over by" wording |

The four board inks and the HUD signal set were chosen to stay apart under deuteranopia and protanopia: no red-green
pair carries meaning (the old blueprint used green for entries next to red cameras).

## 9. Motion

| Rule | Value |
| --- | --- |
| What moves | Show and hide (fade plus at most 8 px slide), hover and press fills, the guidance focus pulse, the chase indicator pulse, the alarm edge pulse |
| What never moves | Body text, numbers while being read (a counter updates in place), the plan under the cursor except by the player's own zoom and pan |
| Durations | 120, 200, 320 ms tokens; pulses 1 Hz or 2 Hz, never faster |
| Silent alarm | No motion change on any layer |
| Paused | UI animations run on unscaled time; the world is frozen |

## 10. Input map (mouse and keyboard)

| Key | Action | `InputFrame` field |
| --- | --- | --- |
| WASD, Shift, Ctrl or C, E, 1-4 | As GDD 2 | existing |
| R, P | End screen: retry, plan board | `restart`, `plan` (existing) |
| Esc | Pause and resume | `pause` (new, TDD 8e.6) |
| Left click | Buttons, select, add a route point | real clicks: UI Toolkit; scripted: `ui`, `uiPoint`, `uiButton` |
| Right drag, middle drag | Pan the board | real: UI Toolkit pointer events; scripted: `uiPoint`, `uiButton`, `uiDrag` |
| Wheel | Zoom the board at the pointer | `uiScroll` |
| Left mouse, right mouse (play) | Fire, aim (M12) | `fire`, `fireHeld`, `aim` |
| R (play), B, T, G | Reload, fire mode, light, command (M12); R on the end screen stays retry | `reload`, `fireMode`, `light`, `command` |
| Hold M, hold X | Mask, surrender (M12) | `maskHeld`, `surrenderHeld` |

## 11. Files

| Path | Content |
| --- | --- |
| `Assets/_Project/UI/Fonts/` | Fonts, FontAssets, licence files |
| `Assets/_Project/UI/Theme/` | `DryRun.tss`, `Tokens.uss`, `Components.uss` |
| `Assets/_Project/UI/Screens/` | `Hud.uxml/uss`, `Loadout.uxml/uss`, `PlanBoard.uxml/uss`, `VisitOver.uxml`, `EndScreen.uxml`, `Pause.uxml` |
| `Assets/_Project/Resources/UI/` | `DryRunTheme.tss` reference for `UiPanels.Get` (the only Resources folder in M6) |
| `Assets/_Project/Feedback/` | The feedback layer's UXML and USS (feedback package) |
| `Assets/_Project/Tutorial/` | The guidance layer's UXML and USS (tutorial package) |
