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
        };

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
        };

        public static IEnumerable<string> SlotNames => Slots.Keys;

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
            Shader lit = Shader.Find(LitShader);
            if (material == null)
            {
                material = new Material(lit);
                AssetDatabase.CreateAsset(material, path);
            }
            else if (material.shader != lit) material.shader = lit;

            material.shaderKeywords = new string[0];
            material.SetFloat("_WorkflowMode", 1f);
            material.SetFloat("_Metallic", 0f);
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
                material.renderQueue = (int)RenderQueue.Transparent;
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