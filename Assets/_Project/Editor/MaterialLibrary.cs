using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;
using Debug = UnityEngine.Debug;

namespace DryRun.EditorTools
{
    // M6.03 (TDD 8e.5, ART_BIBLE 4 and 8). Maps every LevelKit.Mat key to an art material Materials/Art/M_<key>.mat
    // (URP Lit, metallic workflow, one keyword set for every textured opaque class so the SRP batcher keeps one variant),
    // created or updated at build from the TextureBake maps. M_<Class>_<Variant> materials are the zone finishes the
    // art pass assigns. In-repo placeholder (rule 5): procedural maps, not photographic texture sets.
    public static class MaterialLibrary
    {
        public const string ArtFolder = LevelKit.Root + "/Materials/Art";
        public const string GreyboxFolder = LevelKit.Root + "/Materials/Greybox";
        public const string LitShader = "Universal Render Pipeline/Lit";
        // Batch 08 (tools and gear): URP Lit that reads the models' Wear vertex colour mask (Shaders/WearLit.shader).
        public const string WearShader = "DryRun/Wear Lit";

        // Debugging only: DRYRUN_GREYBOX=1 builds the level with the old flat greybox colours and no art pass.
        public static bool Greybox = Environment.GetEnvironmentVariable("DRYRUN_GREYBOX") == "1";

        public sealed class Spec
        {
            public string surface;            // TextureBake class; null: untextured (glass)
            public int tint = 0xFFFFFF;       // sRGB colour the class's base map is multiplied up or down to (0xFFFFFF: as baked)
            public int neutral;               // the class's baked mean, for tinted neutral classes
            public float smoothness = 0.3f;
            public float normal = 0.3f;
            public float occlusion;           // 0: no AO for this class (ART_BIBLE 4)
            public float tile = 2f;           // metres per texture repeat: 2 m = 512 px/m, 1 m = 1024 px/m (ART_BIBLE 7)
            public float alpha = 1f;          // < 1: transparent (glass; LevelKit.Box puts it on the glass layer)
            public bool cutout;               // alpha-tested decal
            public string baseMap;            // TG_ name overriding the class base map (printed sheets, decals)
            public Rect uvSpan;               // not empty: the maps span this UV rectangle once instead of tiling (SteelPaintedWorn)
            public float uvScale = 1f;        // repeats per UV unit on imported models (metre UVs); box meshes carry their tile in the mesh
            public WearSpec wear;             // not null: the wear shader, reading the model's Wear vertex colours (batch 08)
            public float emission;            // > 0: lit emitter at this HDR multiple of #FFF4E0 (a torch LED that is on)
            public string bagNormal;          // not null: a model's own normal map on UV1 (batch 08b), asset path
            public int queueOffset;           // transparent only: drawn this many queue steps after the clear glass (batch 06 Glass_Crazed)
            public float metallic;            // an untextured metal (batch 05 gold, sheet aluminium, temper colours); a textured class takes its metallic from its map

            public Spec WithBagNormal(string map)
            {
                var copy = (Spec)MemberwiseClone();
                copy.bagNormal = map;
                return copy;
            }
        }

        // What the Wear mask does to a class, after the review renders' wear nodes (Tools/blender/drylib/materials.py
        // add_wear): R chips or scuffs the surface toward chip (sRGB) at up to weight, with that metallic and smoothness;
        // G adds polish to the smoothness; B lays dust (#7E786E, matt) at up to dust.
        public sealed class WearSpec
        {
            public int chip;
            public float weight = 1f, metallic, smoothness, polish = 0.28f, dust = 1f;
            // Batch 04 wear ruling (Batch04_SecurityFittings.md round 2): dust as a tint toward DustTintColour at up to 15
            // percent (1) instead of batch 08's full lay-down toward #7E786E (0), and hand polish darkening light paint.
            public float dustTint, polishDarken;
        }

        public const int DustColour = 0x7E786E, DustTintColour = 0x8F897C;
        public const float LightPaintPolishDarken = 0.10f;

        // Batch 04: dust as a tint on every class, plus the polish darkening on the light paint classes.
        static WearSpec Tinting(WearSpec w, bool lightPaint)
        {
            w.dustTint = 1f;
            w.polishDarken = lightPaint ? LightPaintPolishDarken : 0f;
            return w;
        }

        // paint and coat: chipped to bare steel or aluminium. metal: scratched a shade darker and rougher. The rest
        // (plastic, rubber, fabric, card): scuffed lighter by factor in linear light, a little rougher.
        static WearSpec Bare(int metal) => new WearSpec { chip = metal, metallic = 1f, smoothness = 0.58f };
        static WearSpec Scratched(float smoothness) => new WearSpec { chip = Shade(0xA9ACAF, 0.82f), weight = 0.5f, metallic = 1f, smoothness = smoothness - 0.25f };
        static WearSpec Scuffed(int colour, float factor, float weight, float smoothness, float rougher) =>
            new WearSpec { chip = Shade(colour, factor), weight = weight, smoothness = Mathf.Max(0f, smoothness - rougher) };

        static int Shade(int rgb, float factor)
        {
            Color c = FromHex(rgb);
            int Channel(float s) => Mathf.Clamp(Mathf.RoundToInt(Mathf.LinearToGammaSpace(Mathf.Clamp01(Mathf.GammaToLinearSpace(s) * factor)) * 255f), 0, 255);
            return (Channel(c.r) << 16) | (Channel(c.g) << 8) | Channel(c.b);
        }

        // A batch 08 class: a surface map tinted to the class albedo (neutral: the map's baked mean), at uvScale repeats per
        // metre of the models' metre UVs, with its wear.
        static Spec Gear(string surface, int colour, float smoothness, float normal, float uvScale, WearSpec wear)
        {
            int neutral = surface == "Paint" ? 0xE0E0E0 : surface == "Plastic" ? 0xE6E6E6 : surface == "Stainless" ? 0xB8BBBE : 0xB8B8B8;
            return new Spec { surface = surface, tint = colour, neutral = neutral, smoothness = smoothness, normal = normal, tile = 1f, uvScale = uvScale, wear = wear };
        }

        static Spec S(string surface, float smoothness, float normal, float occlusion, float tile) =>
            new Spec { surface = surface, smoothness = smoothness, normal = normal, occlusion = occlusion, tile = tile };

        static Spec Tinted(string surface, int colour, float smoothness, float tile)
        {
            int neutral = surface == "Paint" ? 0xE0E0E0 : surface == "Plastic" ? 0xE6E6E6 : surface == "Cloth" ? 0xB8B8B8
                : surface == "Stainless" ? 0xB8BBBE : 0xFFFFFF;
            return new Spec { surface = surface, tint = colour, neutral = neutral, smoothness = smoothness, normal = 0.2f, tile = tile };
        }

        // Builder keys (every Mat( call in Editor/): the key is the asset name after M_.
        static readonly Dictionary<string, Spec> Keys = new Dictionary<string, Spec>
        {
            ["Wall"] = S("PlasterFront", 0.3f, 0.3f, 0f, 2f),
            ["Ceiling"] = S("CeilingTile", 0.08f, 0.6f, 0f, 1.8f),
            ["FloorPublic"] = S("Terrazzo", 0.72f, 0.15f, 0f, 2f),
            ["FloorStaff"] = S("Vinyl", 0.45f, 0.2f, 0f, 2f),
            ["FloorSecure"] = S("Concrete", 0.42f, 0.4f, 0.6f, 2f),
            ["FloorBasement"] = S("Concrete", 0.35f, 0.5f, 1f, 2f),
            ["Pavement"] = S("Paving", 0.28f, 0.5f, 1f, 2.4f),
            ["Neighbour"] = S("Brick", 0.2f, 0.8f, 1f, 2.25f),
            ["Door"] = S("SteelPainted", 0.42f, 0.2f, 0f, 1f),
            ["Traversal"] = S("Galvanised", 0.42f, 0.4f, 1f, 1f),
            ["Prop"] = S("Veneer", 0.52f, 0.3f, 0f, 1f),
            ["Safe"] = S("SteelPainted", 0.4f, 0.2f, 0f, 1f),
            ["Stairs"] = S("Concrete", 0.38f, 0.5f, 1f, 2f),
            // Thin glass has almost no diffuse: the ART_BIBLE 3.2 tint #DCEDE6 at a quarter of its value keeps the hue but stops
            // a lit pane, and a glass case under a downlight, from reading as a milky sheet (batch 01 import, 26-11-2026).
            ["Glass"] = new Spec { tint = 0x373B39, alpha = 0.22f, smoothness = 0.95f, normal = 0f },
            ["Loot"] = Tinted("Stainless", 0xD9B25A, 0.7f, 1f),
            ["Guard"] = S("Fabric", 0.1f, 0.4f, 0f, 1f),
            ["Van"] = Tinted("Paint", 0x3A3D42, 0.6f, 2f),
            ["KeyCard1"] = Tinted("Plastic", 0x3F9A5A, 0.55f, 1f),
            ["KeyCard2"] = Tinted("Plastic", 0xB0383A, 0.55f, 1f),
            ["Paper"] = S("Paper", 0.1f, 0f, 0f, 1f),
            ["Bin"] = Tinted("Plastic", 0x2F4A36, 0.35f, 1f),
            ["BayPaint"] = Tinted("Paint", 0xD6C46E, 0.3f, 1f),
            ["Cork"] = Tinted("Cloth", 0x8E6A45, 0.1f, 1f),
            ["Staff"] = Tinted("Cloth", 0x3E6252, 0.1f, 1f),
            ["Customer"] = Tinted("Cloth", 0x8F7A64, 0.1f, 1f),
            ["Device"] = Tinted("Plastic", 0x45484F, 0.45f, 1f),
            ["Contact"] = Tinted("Plastic", 0xE2E2DC, 0.5f, 1f),
            ["BreakGlass"] = Tinted("Plastic", 0x2E9A4E, 0.5f, 1f),
            ["Fitting"] = S("Veneer", 0.5f, 0.3f, 0f, 1f),
            ["Grille"] = S("Stainless", 0.6f, 0.25f, 0f, 1f),
        };

        // Zone finishes and trims the art pass assigns: M_<name>.
        static readonly Dictionary<string, Spec> Variants = new Dictionary<string, Spec>
        {
            ["Plaster_BackOfHouse"] = S("PlasterBack", 0.28f, 0.3f, 0f, 2f),
            ["Plaster_Secure"] = S("PlasterBack", 0.32f, 0.3f, 0f, 2f),
            ["Concrete_Wall"] = S("Concrete", 0.3f, 0.5f, 1f, 2f),
            ["Concrete_Soffit"] = S("Concrete", 0.28f, 0.4f, 1f, 2f),
            ["Roof_Membrane"] = S("Asphalt", 0.25f, 0.6f, 1f, 2f),
            ["Asphalt_Alley"] = S("Asphalt", 0.3f, 0.6f, 1f, 2f),
            ["Skirting_Front"] = Tinted("Paint", 0xCFC9BC, 0.45f, 1f),
            ["Skirting_Back"] = Tinted("Plastic", 0x4A4C4E, 0.35f, 1f),
            ["Cornice"] = Tinted("Paint", 0xE3DFD5, 0.3f, 1f),
            ["Fabric_Cloth"] = S("Fabric", 0.1f, 0.4f, 0f, 1f),
            ["Galvanised_Shelving"] = S("Galvanised", 0.42f, 0.4f, 1f, 1f),
            ["Steel_Cabinet"] = Tinted("Paint", 0x8C9196, 0.45f, 1f),
            // Batch 02 doors (ART_PIPELINE 3; ART_BIBLE 4 rows "Painted steel, worn", "Painted steel, secure", "Plastic, devices").
            // Back-of-house paint with its wear mask in the door's own coordinates; smoothness 0.38, up to 0.63 where polished.
            ["Steel_Painted_Worn"] = new Spec { surface = "SteelPaintedWorn", smoothness = 0.63f, normal = 0.2f, tile = 1f, uvSpan = TextureBake.WornDoor },
            // Secure and exterior leaf edges at the light end of 3.2 painted steel (#5A5F66) over the class's #4A4F55 bake.
            ["Steel_Painted_Secure"] = new Spec { surface = "SteelPainted", tint = 0x5A5F66, neutral = 0x4A4F55, smoothness = 0.45f, normal = 0.2f, tile = 1f },
            // Mandatory-sign blue (fire-door signs), luma 71.
            ["Sign_Blue"] = Tinted("Plastic", 0x1F4E8C, 0.5f, 1f),
            // Galvanised sheet on the security leaves: the class's spangle at a fifth of its size (cells about 10 mm, as on
            // hot-dip sheet; at the shelving's 50 mm the plates read as crazy paving), the bump halved.
            ["Galvanised_Plate"] = new Spec { surface = "Galvanised", smoothness = 0.45f, normal = 0.2f, occlusion = 1f, tile = 1f, uvScale = 5f },
            ["Damage_Splinter"] = Decal("TG_Damage_Splinter_BC"),
            ["Damage_GlassCut"] = Decal("TG_Damage_GlassCut_BC"),
            ["Damage_GlassSmash"] = Decal("TG_Damage_GlassSmash_BC"),
            ["Damage_Drill"] = Decal("TG_Damage_Drill_BC"),
            // Batch 08 tools and gear (ART_PIPELINE 3; metrics.json materials_added; review rulings of rounds 1 and 2). Every
            // class reads the Wear mask. Weave, rib and stipple pitches are the builder's: a 64-thread map at uvScale
            // repeats per metre (31.25: 0.5 mm, 52: 0.3 mm, 22.3: 0.7 mm, 15.6: 1 mm, 12.5: 1.25 mm).
            ["Gear_Stainless_Brushed"] = Gear("Stainless", 0xB8BBBE, 0.62f, 0.25f, 1f, Scratched(0.62f)),
            ["Gear_Plastic_Dark"] = Gear("Plastic", 0x45484F, 0.45f, 0.2f, 1f, Scuffed(0x45484F, 1.6f, 0.7f, 0.45f, 0.2f)),
            ["Gear_Plastic_White"] = Gear("Plastic", 0xE2E2DC, 0.5f, 0.2f, 1f, Scuffed(0xE2E2DC, 1.6f, 0.7f, 0.5f, 0.2f)),
            ["Tool_Steel_Dark"] = Gear("Paint", 0x5A5D61, 0.45f, 0.2f, 1f, Bare(0x9A9DA1)),
            ["Paint_Tool_Black"] = Gear("Paint", 0x35373B, 0.48f, 0.2f, 1f, Bare(0x8E9195)),
            ["Paint_Tool_Black_Worn"] = Gear("Paint", 0x35373B, 0.48f, 0.2f, 1f, Bare(0x8E9195)),
            ["Anodised_Black"] = Gear("Plastic", 0x2F3135, 0.58f, 0.1f, 1f, Bare(0x9A9DA1)),
            ["Aluminium_Cast"] = Gear("Stainless", 0xA6A9AC, 0.4f, 0.3f, 1f, Scratched(0.4f)),
            ["Plastic_Mid"] = Gear("Plastic", 0x5E6268, 0.42f, 0.2f, 1f, Scuffed(0x5E6268, 1.6f, 0.7f, 0.42f, 0.2f)),
            ["Rubber_Grip"] = Gear("Stipple", 0x303134, 0.22f, 0.5f, 31.25f, Scuffed(0x303134, 1.6f, 0.7f, 0.22f, 0.2f)),
            ["Rubber_Smooth"] = Gear("Plastic", 0x303134, 0.45f, 0.1f, 1f, Scuffed(0x303134, 1.6f, 0.7f, 0.45f, 0.2f)),
            ["Zip_Coil"] = Gear("RibU", 0x34363A, 0.46f, 0.8f, 12.5f, Scuffed(0x34363A, 1.6f, 0.7f, 0.46f, 0.2f)),
            ["Nylon_Webbing"] = Gear("Rib", 0x4A4E54, 0.28f, 0.6f, 15.6f, Scuffed(0x4A4E54, 1.55f, 0.8f, 0.28f, 0.15f)),
            ["Fabric_Nylon"] = Gear("Weave", 0x3A3D42, 0.32f, 0.5f, 31.25f, Scuffed(0x3A3D42, 1.55f, 0.8f, 0.32f, 0.15f)),
            // #26282B (luma 40) since Batch08b round 2, so the bag's base separates from the shell (drylib/materials.py).
            ["Fabric_Ballistic"] = Gear("Weave", 0x26282B, 0.3f, 0.5f, 22.3f, Scuffed(0x26282B, 1.55f, 0.8f, 0.3f, 0.15f)),
            ["Fabric_Lining"] = Gear("Weave", 0x4E535A, 0.34f, 0.4f, 52f, Scuffed(0x4E535A, 1.55f, 0.8f, 0.34f, 0.15f)),
            ["Card_PVC"] = Gear("Plastic", 0xE3E1DA, 0.7f, 0.1f, 1f, Scuffed(0xE3E1DA, 1.6f, 0.35f, 0.7f, 0.1f)),
            // ART_BIBLE 4 Emissive (the torch LED): off, and on while its torch is on (a guard's torch at night).
            ["Led"] = new Spec { surface = "Plastic", tint = 0xD6C98E, neutral = 0xE6E6E6, smoothness = 0.5f, normal = 0.1f, tile = 1f },
            ["Led_Lit"] = new Spec { surface = "Plastic", tint = 0xD6C98E, neutral = 0xE6E6E6, smoothness = 0.5f, normal = 0.1f, tile = 1f, emission = 4f },
            // Batch 04 security devices and light fittings (metrics.json materials_added; review round 2 class rulings). The
            // classes the batch adds read the Wear mask with the batch 04 dust tint; RAL 7035 and the aged ABS are the light
            // paint classes whose hand polish also darkens.
            ["Paint_Enclosure_Grey"] = Gear("Paint", 0xCBD0CC, 0.42f, 0.2f, 1f, Tinting(Bare(0x9A9DA1), true)),
            ["Plastic_White_Aged"] = Gear("Plastic", 0xD8D2BE, 0.4f, 0.2f, 1f, Tinting(Scuffed(0xD8D2BE, 1.25f, 0.6f, 0.4f, 0.15f), true)),
            ["Plastic_Red"] = Gear("Plastic", 0xB0383A, 0.5f, 0.2f, 1f, Tinting(Scuffed(0xB0383A, 1.6f, 0.7f, 0.5f, 0.2f), false)),
            ["Sign_Yellow"] = Gear("Plastic", 0xE8A90E, 0.5f, 0.2f, 1f, Tinting(Scuffed(0xE8A90E, 1.3f, 0.6f, 0.5f, 0.2f), false)),
            // The older paint round the exit sign, no wear (a 13 mm halo).
            ["Paint_Wall_Old"] = Tinted("Paint", 0xBDB5A4, 0.25f, 1f),
            // The off states of the switched emitters (the lit ones are LightingPass's fitting materials): the opal diffuser
            // of every downlight, batten and LED profile, the standby LED lens, the bell box's amber strobe lens.
            ["Diffuser_Off"] = Tinted("Plastic", 0xE6E4DC, 0.5f, 1f),
            ["Led_Red_Off"] = Tinted("Plastic", 0x5A1F1C, 0.7f, 1f),
            ["Strobe_Lens_Off"] = Tinted("Plastic", 0xC46A1C, 0.65f, 1f),
            // Batch 05, the safe and the loot (ART_PIPELINE 3, ART_BIBLE 3.2 and 4; metrics.json materials_added). The safe's
            // two enamels are wear classes; the rest is plain Lit. The metals are untextured: a tinted class map cannot go
            // brighter than its baked mean (Tint clamps at 1), which would grey the gold.
            ["Paint_Safe_Worn"] = Gear("Paint", 0x5A5F66, 0.42f, 0.2f, 1f, Bare(0x9A9DA1)),
            ["Paint_Safe_Interior"] = Gear("Paint", 0xA9ADA8, 0.40f, 0.2f, 1f, Bare(0x9A9DA1)),
            ["Gold_Polished"] = Metal(0xEED39A, 0.90f),
            ["Gold_Cast"] = Metal(0xF5CC78, 0.66f),
            ["Aluminium_Sheet"] = Metal(0xB9BDC1, 0.48f),
            ["Steel_Temper_Blue"] = Metal(0x97A0B2, 0.55f),
            ["Steel_Temper_Straw"] = Metal(0xBBAE8E, 0.55f),
            // Velvet is the cloth class at its own albedo (no sheen in URP Lit: Batch05 review round 1).
            ["Fabric_Velvet"] = Tinted("Cloth", 0x3A4250, 0.12f, 1f),
            ["Paper_Banknote"] = Tinted("Paper", 0xA9B09A, 0.14f, 1f),
            ["Paper_Band"] = Tinted("Paper", 0xD6CDB2, 0.12f, 1f),
            // Batch 06, architecture (ART_PIPELINE 3). Powder coat on the aluminium shopfront and front door, chipped to bare
            // aluminium; polished granite cill and stall riser (ART_BIBLE 4 has no stone class: a tinted paint class at
            // the granite's albedo and gloss); the crazing of a cracked or smashed laminated pane, transparent at 0.85
            // (the review's render value, not ART_PIPELINE's 0.55) and drawn after the clear pane.
            ["Powder_Coat_Anthracite"] = Gear("Paint", 0x3B4045, 0.55f, 0.2f, 1f, Bare(0xA6A9AC)),
            ["Stone_Granite"] = Tinted("Paint", 0x3A3936, 0.8f, 1f),
            ["Glass_Crazed"] = new Spec { tint = 0xD3DCD8, alpha = 0.85f, smoothness = 0.4f, normal = 0f, queueOffset = 1 },
        };

        static Spec Metal(int colour, float smoothness) => new Spec { tint = colour, metallic = 1f, smoothness = smoothness, normal = 0f, tile = 1f };

        // Batch 04 (Art/Security): every slot of a security device or light fitting. The batch's own classes and the
        // shared plastics and steel on their worn variants; the emitters on their off material (SecurityArtPass puts
        // the practicals' lit material on them); the rest through the material contract (Slots).
        static readonly Dictionary<string, string> SecuritySlots = new Dictionary<string, string>
        {
            ["Paint_Enclosure_Grey"] = "Paint_Enclosure_Grey",
            ["Plastic_White_Aged"] = "Plastic_White_Aged",
            ["Plastic_Red"] = "Plastic_Red",
            ["Sign_Yellow"] = "Sign_Yellow",
            ["Paint_Wall_Old"] = "Paint_Wall_Old",
            ["Stainless_Brushed"] = "Gear_Stainless_Brushed",
            ["Plastic_Dark"] = "Gear_Plastic_Dark",
            ["Plastic_White"] = "Gear_Plastic_White",
            ["Emit_Diffuser"] = "Diffuser_Off",
            ["Emit_Red"] = "Led_Red_Off",
            ["Emit_Orange"] = "Strobe_Lens_Off",
            ["Emit_ExitGreen"] = "Diffuser_Off",
            ["Emit_ExitWhite"] = "Diffuser_Off",
        };

        public static Material SecuritySlot(string slot, List<string> problems = null)
        {
            if (slot == "Paper_Label") return Resolve("Paper", Color.white, problems);
            return SecuritySlots.TryGetValue(slot, out string variant) ? Variant(variant) : Slot(slot, problems);
        }

        // Blender material slots (docs/ART_PIPELINE.md 3): each slot name is an ART_BIBLE 4 surface class and resolves to
        // the one existing art material of that class, a builder key or a variant. Plastic_Dark has no class of its own
        // in section 4; the batch 01 builder chose the Device key (plastic).
        static readonly Dictionary<string, (string name, bool variant)> Slots = new Dictionary<string, (string, bool)>
        {
            ["Wood_Veneer"] = ("Prop", false),
            ["Stainless_Brushed"] = ("Grille", false),
            ["Steel_Painted"] = ("Door", false),
            ["Glass_Laminated"] = ("Glass", false),
            ["Fabric_Felt"] = ("Fabric_Cloth", true),
            ["Galvanised"] = ("Galvanised_Plate", true),
            ["Plastic_Dark"] = ("Device", false),
            // Batch 02 doors.
            ["Steel_Painted_Worn"] = ("Steel_Painted_Worn", true),
            ["Steel_Painted_Secure"] = ("Steel_Painted_Secure", true),
            ["Sign_Blue"] = ("Sign_Blue", true),
            ["Plastic_White"] = ("Contact", false),
            ["Plastic_Green"] = ("BreakGlass", false),
            // Batch 08 tools and gear. The key-card prints keep the level's card colours (round 1 ruling); Tool_Steel and
            // Card_Print_Ink were merged into Stainless_Brushed and Plastic_Dark, Led_Phosphor into Emissive.
            ["Tool_Steel_Dark"] = ("Tool_Steel_Dark", true),
            ["Paint_Tool_Black"] = ("Paint_Tool_Black", true),
            ["Paint_Tool_Black_Worn"] = ("Paint_Tool_Black_Worn", true),
            ["Rubber_Grip"] = ("Rubber_Grip", true),
            ["Rubber_Smooth"] = ("Rubber_Smooth", true),
            ["Zip_Coil"] = ("Zip_Coil", true),
            ["Anodised_Black"] = ("Anodised_Black", true),
            ["Aluminium_Cast"] = ("Aluminium_Cast", true),
            ["Plastic_Mid"] = ("Plastic_Mid", true),
            ["Nylon_Webbing"] = ("Nylon_Webbing", true),
            ["Fabric_Nylon"] = ("Fabric_Nylon", true),
            ["Fabric_Ballistic"] = ("Fabric_Ballistic", true),
            ["Fabric_Lining"] = ("Fabric_Lining", true),
            ["Card_PVC"] = ("Card_PVC", true),
            ["Card_Print_Green"] = ("KeyCard1", false),
            ["Card_Print_Red"] = ("KeyCard2", false),
            ["Emissive"] = ("Led", true),
            // Batch 05, the safe and the loot.
            ["Paint_Safe_Worn"] = ("Paint_Safe_Worn", true),
            ["Paint_Safe_Interior"] = ("Paint_Safe_Interior", true),
            ["Gold_Polished"] = ("Gold_Polished", true),
            ["Gold_Cast"] = ("Gold_Cast", true),
            ["Aluminium_Sheet"] = ("Aluminium_Sheet", true),
            ["Steel_Temper_Blue"] = ("Steel_Temper_Blue", true),
            ["Steel_Temper_Straw"] = ("Steel_Temper_Straw", true),
            ["Fabric_Velvet"] = ("Fabric_Velvet", true),
            ["Paper_Banknote"] = ("Paper_Banknote", true),
            ["Paper_Band"] = ("Paper_Band", true),
            // Batch 06, architecture.
            ["Powder_Coat_Anthracite"] = ("Powder_Coat_Anthracite", true),
            ["Stone_Granite"] = ("Stone_Granite", true),
            ["Glass_Crazed"] = ("Glass_Crazed", true),
            ["Glass_Float"] = ("Glass", false),
            ["Concrete_Stair"] = ("Stairs", false),
            ["Roof_Membrane"] = ("Roof_Membrane", true),
            ["Skirting_Front"] = ("Skirting_Front", true),
            ["Skirting_Back"] = ("Skirting_Back", true),
            ["Cornice"] = ("Cornice", true),
        };

        // On a batch 08 model the shared slots take their worn variant (same class, plus the Wear mask), so the kit's
        // steel and plastics wear as its own classes do; the level's devices and grilles keep theirs.
        static readonly Dictionary<string, string> GearSlots = new Dictionary<string, string>
        {
            ["Stainless_Brushed"] = "Gear_Stainless_Brushed",
            ["Plastic_Dark"] = "Gear_Plastic_Dark",
            ["Plastic_White"] = "Gear_Plastic_White",
        };

        public static IEnumerable<string> SlotNames => Slots.Keys;

        // The art material of a slot on a batch 08 model. lit: its torch is on, so the Emissive slot glows.
        public static Material GearSlot(string slot, bool lit, List<string> problems = null)
        {
            if (lit && slot == "Emissive") return Variant("Led_Lit");
            return GearSlots.TryGetValue(slot, out string variant) ? Variant(variant) : Slot(slot, problems);
        }

        // Batch 08b: the slots of a model with a unique normal map (ArtImport.UniqueNormalMap) whose faces carry UV1 islands.
        // Each takes a variant of its class, M_<slot>_<model without SM_>, that adds the model's map on UV1; the class's
        // tiling detail normal stays on UV0. Zip_Coil and the hardware (and the open bag's lining and binding) have UV1
        // collapsed onto the map's neutral corner and keep their class material (GearImportTests checks the split).
        public static readonly string[] BagMapSlots = { "Fabric_Nylon", "Fabric_Ballistic", "Nylon_Webbing" };

        public static Material BagSlot(string model, string slot, string normalMap)
        {
            NewBuildCheck();
            if (normalMap == null || Array.IndexOf(BagMapSlots, slot) < 0 || !Variants.TryGetValue(slot, out Spec spec)) return null;
            string name = slot + "_" + (model.StartsWith("SM_", StringComparison.Ordinal) ? model.Substring(3) : model);
            return Get(name, spec.WithBagNormal(normalMap));
        }

        // The art material of a model's material slot; null (and a build problem) for a slot outside the contract.
        public static Material Slot(string slot, List<string> problems = null)
        {
            if (!Slots.TryGetValue(slot, out var target))
            {
                string problem = $"Material library: unknown material slot '{slot}' (add it to MaterialLibrary.Slots and ART_PIPELINE 3)";
                (problems ?? pending).Add(problem);
                Debug.LogError("[DryRun] " + problem);
                return null;
            }

            return target.variant ? Variant(target.name) : Resolve(target.name, Color.white, problems);
        }

        static Spec Decal(string map) => new Spec { surface = "Paint", baseMap = map, cutout = true, smoothness = 0.35f, normal = 0f, tile = 1f };

        public static IEnumerable<string> KeyNames => Keys.Keys;

        static readonly Dictionary<string, Material> built = new Dictionary<string, Material>();
        static readonly Dictionary<string, float> tiles = new Dictionary<string, float>();
        static readonly List<string> pending = new List<string>();
        static int sceneHandle = int.MinValue;
        static bool baked;

        public static double LastBakeSeconds { get; private set; }
        public static int LastBakeWritten { get; private set; }
        // LevelKit.Mat: a known key gives its art material; an unknown key is a build problem (no silent greybox).
        // problems null: the problem waits in a list ArtPass.Apply hands to the builder.
        public static Material Resolve(string key, Color color, List<string> problems = null)
        {
            NewBuildCheck();
            if (Greybox) return GreyboxMaterial(key, color);
            if (!Keys.TryGetValue(key, out Spec spec))
            {
                string problem = $"Material library: unknown key '{key}' (add it to MaterialLibrary.Keys)";
                (problems ?? pending).Add(problem);
                Debug.LogError("[DryRun] " + problem);
                var stand = new Material(Shader.Find(LitShader)) { name = "Unknown " + key };
                stand.SetColor("_BaseColor", color);
                return stand;
            }

            return Get(key, spec);
        }

        // An art-pass variant, M_<name>.
        public static Material Variant(string name)
        {
            NewBuildCheck();
            if (!Variants.TryGetValue(name, out Spec spec)) throw new ArgumentException("Material library: no variant " + name);
            return Get(name, spec);
        }

        // A printed sheet: the map is written to Generated/Textures, the material keeps the surface's normal and mask.
        public static Material Printed(string name, TextureBake.Map map, string surface, float smoothness)
        {
            NewBuildCheck();
            EnsureBaked();
            TextureBake.Write(new[] { map });
            var spec = new Spec { surface = surface, baseMap = map.name, smoothness = smoothness, normal = 0f, tile = 1f };
            return Make(name, spec);
        }

        // The asset as the last build left it, without baking or writing: for tests in play mode.
        public static Material Load(string name) => AssetDatabase.LoadAssetAtPath<Material>($"{ArtFolder}/M_{name}.mat");

        public static string AssetPath(UnityEngine.Object asset) => asset != null ? AssetDatabase.GetAssetPath(asset) : null;

        // Metres per texture repeat for a library material (2 m when it is not one).
        public static float TileOf(Material material)
        {
            if (material == null) return 2f;
            if (tiles.TryGetValue(material.name, out float tile)) return tile;
            string name = material.name.StartsWith("M_", StringComparison.Ordinal) ? material.name.Substring(2) : material.name;
            if (Keys.TryGetValue(name, out Spec spec) || Variants.TryGetValue(name, out spec)) return spec.tile;
            return 2f;
        }

        public static List<string> TakeProblems()
        {
            var taken = new List<string>(pending);
            pending.Clear();
            return taken;
        }

        // A new scene means a new build: materials are updated again once and the problem list starts empty.
        static void NewBuildCheck()
        {
            int handle = SceneManager.GetActiveScene().GetHashCode();
            if (handle == sceneHandle) return;
            sceneHandle = handle;
            built.Clear();
            pending.Clear();
            baked = false;
        }

        static Material Get(string name, Spec spec)
        {
            if (built.TryGetValue(name, out Material material) && material != null) return material;
            EnsureBaked();
            material = Make(name, spec);
            built[name] = material;
            return material;
        }

        static void EnsureBaked()
        {
            if (baked) return;
            baked = true;
            var clock = Stopwatch.StartNew();
            List<TextureBake.Map> maps = TextureBake.BakeAll();
            LastBakeWritten = TextureBake.Write(maps);
            LastBakeSeconds = clock.Elapsed.TotalSeconds;
            Debug.Log($"[DryRun] Texture bake: {maps.Count} maps, {LastBakeWritten} written, {LastBakeSeconds:0.0} s.");
        }

        static void SetBlend(Material m, BlendMode src, BlendMode dst, BlendMode srcAlpha, BlendMode dstAlpha, bool zWrite)
        {
            m.SetFloat("_SrcBlend", (float)src);
            m.SetFloat("_DstBlend", (float)dst);
            m.SetFloat("_SrcBlendAlpha", (float)srcAlpha);
            m.SetFloat("_DstBlendAlpha", (float)dstAlpha);
            m.SetFloat("_ZWrite", zWrite ? 1f : 0f);
        }

        static Material Make(string name, Spec spec)
        {
            Directory.CreateDirectory(ArtFolder);
            string path = $"{ArtFolder}/M_{name}.mat";
            var material = AssetDatabase.LoadAssetAtPath<Material>(path);
            Shader lit = Shader.Find(spec.wear != null ? WearShader : LitShader);
            if (lit == null) throw new InvalidOperationException("Material library: no shader " + (spec.wear != null ? WearShader : LitShader));
            if (material == null)
            {
                material = new Material(lit);
                AssetDatabase.CreateAsset(material, path);
            }
            else if (material.shader != lit) material.shader = lit;

            material.shaderKeywords = new string[0];
            material.SetFloat("_WorkflowMode", 1f);
            material.SetFloat("_Metallic", spec.metallic);
            material.SetFloat("_Smoothness", spec.smoothness);
            material.SetFloat("_SmoothnessTextureChannel", 0f);
            material.SetFloat("_SpecularHighlights", 1f);
            material.SetFloat("_EnvironmentReflections", 1f);
            material.SetFloat("_ReceiveShadows", 1f);
            material.SetFloat("_Cull", (float)CullMode.Back);
            Color tint = Tint(spec);
            material.SetColor("_BaseColor", new Color(tint.r, tint.g, tint.b, spec.alpha));

            bool textured = spec.surface != null;
            Texture2D bc = textured ? TextureBake.Load(spec.baseMap ?? $"TG_{spec.surface}_BC") : null;
            Texture2D n = textured ? TextureBake.Load($"TG_{spec.surface}_N") : null;
            Texture2D ms = textured ? TextureBake.Load($"TG_{spec.surface}_MS") : null;
            if (textured && (bc == null || n == null || ms == null)) pending.Add($"Material library: M_{name} is missing a generated map of {spec.surface}");
            material.SetTexture("_BaseMap", bc);
            material.SetTexture("_MainTex", bc);
            material.SetTexture("_BumpMap", n);
            material.SetFloat("_BumpScale", spec.normal);
            Texture2D bag = spec.bagNormal != null ? AssetDatabase.LoadAssetAtPath<Texture2D>(spec.bagNormal) : null;
            if (spec.bagNormal != null && bag == null) pending.Add($"Material library: M_{name} has no normal map {spec.bagNormal}");
            if (material.HasProperty("_BagNormalMap"))
            {
                material.SetTexture("_BagNormalMap", bag);
                material.SetFloat("_BagNormalScale", 1f);
            }
            // One door's own map (uvSpan) is laid over that UV rectangle once; every other class tiles at 1:1.
            Vector2 scale = Vector2.one * spec.uvScale, offset = Vector2.zero;
            if (spec.uvSpan.width > 0f)
            {
                scale = new Vector2(1f / spec.uvSpan.width, 1f / spec.uvSpan.height);
                offset = new Vector2(-spec.uvSpan.x * scale.x, -spec.uvSpan.y * scale.y);
            }

            material.SetTextureScale("_BaseMap", scale);
            material.SetTextureOffset("_BaseMap", offset);
            material.SetTextureScale("_MainTex", scale);
            material.SetTextureOffset("_MainTex", offset);
            material.SetTexture("_MetallicGlossMap", ms);
            material.SetTexture("_OcclusionMap", ms);
            material.SetFloat("_OcclusionStrength", spec.occlusion);
            if (bag != null) material.EnableKeyword("_BAGNORMALMAP");
            if (textured)
            {
                material.EnableKeyword("_NORMALMAP");
                material.EnableKeyword("_METALLICSPECGLOSSMAP");
                material.EnableKeyword("_OCCLUSIONMAP");
            }

            if (spec.alpha < 1f)
            {
                material.SetFloat("_Surface", 1f);
                material.SetFloat("_Blend", 0f);
                material.SetFloat("_AlphaClip", 0f);
                SetBlend(material, BlendMode.SrcAlpha, BlendMode.OneMinusSrcAlpha, BlendMode.One, BlendMode.OneMinusSrcAlpha, false);
                material.SetOverrideTag("RenderType", "Transparent");
                material.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");
                material.renderQueue = (int)RenderQueue.Transparent + spec.queueOffset;
                material.SetShaderPassEnabled("DepthOnly", false);
                material.SetShaderPassEnabled("ShadowCaster", false);
            }
            else
            {
                material.SetFloat("_Surface", 0f);
                material.SetFloat("_Blend", 0f);
                SetBlend(material, BlendMode.One, BlendMode.Zero, BlendMode.One, BlendMode.Zero, true);
                material.SetFloat("_AlphaClip", spec.cutout ? 1f : 0f);
                material.SetFloat("_Cutoff", 0.5f);
                material.SetShaderPassEnabled("DepthOnly", true);
                material.SetShaderPassEnabled("ShadowCaster", true);
                material.SetOverrideTag("RenderType", spec.cutout ? "TransparentCutout" : "Opaque");
                material.renderQueue = (int)(spec.cutout ? RenderQueue.AlphaTest : RenderQueue.Geometry);
                if (spec.cutout) material.EnableKeyword("_ALPHATEST_ON");
            }

            if (spec.wear != null)
            {
                WearSpec w = spec.wear;
                material.SetColor("_WearChipColor", FromHex(w.chip));
                material.SetFloat("_WearChipWeight", w.weight);
                material.SetFloat("_WearChipMetallic", w.metallic);
                material.SetFloat("_WearChipSmoothness", w.smoothness);
                material.SetFloat("_WearPolish", w.polish);
                material.SetColor("_WearDustColor", FromHex(w.dustTint > 0f ? DustTintColour : DustColour));
                material.SetFloat("_WearDust", w.dust);
                material.SetFloat("_WearScale", 420f);
                material.SetFloat("_WearDustTint", w.dustTint);
                material.SetFloat("_WearPolishDarken", w.polishDarken);
            }

            material.SetColor("_EmissionColor", spec.emission > 0f ? FromHex(0xFFF4E0).linear * spec.emission : Color.black);
            material.globalIlluminationFlags = spec.emission > 0f ? MaterialGlobalIlluminationFlags.RealtimeEmissive : MaterialGlobalIlluminationFlags.EmissiveIsBlack;
            if (spec.emission > 0f) material.EnableKeyword("_EMISSION");

            tiles[material.name] = spec.tile;
            EditorUtility.SetDirty(material);
            return material;
        }

        // The sRGB multiplier that takes the class's baked mean to the wanted colour (linear-space product, clamped to 1).
        static Color Tint(Spec spec)
        {
            Color want = FromHex(spec.tint);
            if (spec.neutral == 0 || spec.surface == null) return want;
            Color mean = FromHex(spec.neutral);
            return new Color(Ratio(want.r, mean.r), Ratio(want.g, mean.g), Ratio(want.b, mean.b));
        }

        static float Ratio(float want, float mean) =>
            Mathf.LinearToGammaSpace(Mathf.Clamp01(Mathf.GammaToLinearSpace(want) / Mathf.Max(1e-4f, Mathf.GammaToLinearSpace(mean))));

        static Color FromHex(int rgb) => new Color(((rgb >> 16) & 255) / 255f, ((rgb >> 8) & 255) / 255f, (rgb & 255) / 255f);

        // The pre-M6 flat colour, behind the debugging flag only.
        static Material GreyboxMaterial(string name, Color color)
        {
            Directory.CreateDirectory(GreyboxFolder);
            string path = $"{GreyboxFolder}/{name}.mat";
            var material = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (material == null)
            {
                material = new Material(Shader.Find(LitShader));
                AssetDatabase.CreateAsset(material, path);
            }

            material.SetColor("_BaseColor", color);
            material.SetFloat("_Smoothness", 0.1f);
            if (color.a < 1f)
            {
                material.SetFloat("_Surface", 1f);
                material.SetFloat("_Blend", 0f);
                SetBlend(material, BlendMode.SrcAlpha, BlendMode.OneMinusSrcAlpha, BlendMode.One, BlendMode.OneMinusSrcAlpha, false);
                material.SetOverrideTag("RenderType", "Transparent");
                material.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");
                material.renderQueue = (int)RenderQueue.Transparent;
            }

            EditorUtility.SetDirty(material);
            return material;
        }
    }
}