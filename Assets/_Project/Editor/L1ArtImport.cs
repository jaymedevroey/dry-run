using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using DryRun.Level;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;

namespace DryRun.EditorTools
{
    // M6 L1 art import: every Blender zone of level L1 (Art/Export/Batch21 to Batch35) in the scene L1, with materials and
    // a day and a night light state. Re-runnable: running it twice gives the same scene, and a zone that is exported
    // again flows in by running it again (Dry Run > L1 Art > Import and Place, or -executeMethod
    // DryRun.EditorTools.L1ArtImport.Run). Rebuild L1 (the grey-box) first when L1_block.json changed.
    //   1. Copy:      the FBX files a zone's placement.json uses (and the tree library with its leaf atlases) to
    //                 Assets/_Project/Art/L1/<Batch>/, imported with ArtImport's rules (metres, baked axes, no colliders);
    //                 L1ArtFoliagePostprocessor takes the zones' stand-in foliage out of the meshes at import.
    //   2. Materials: one URP material per slot name under Assets/_Project/Materials/L1/ from Tools/level/l1_slots.json
    //                 (the Blender slot classes; python Tools/level/l1_slots.py), in DryRun/L1 Weather Lit, which tints
    //                 the albedo by the vertex colour where a mesh carries one ('Wet' on batches 25 and 32, 'Weather'
    //                 elsewhere); emitters get a day and a night material, glass is transparent, leaf cards alpha-cut and
    //                 two-sided; ground slots are wet (darker, glossier) as the concept is. A slot the jeweller's
    //                 MaterialLibrary already makes (veneer, stainless, painted steel, laminated glass, plastics) reuses it.
    //   3. Place:     scene root L1_Art, one child per zone, one object per placement.json row named model|id|row; the
    //                 grey-box visuals of every id that has art are hidden (renderers off; colliders, doors, volumes,
    //                 markers and everything else untouched); a box collider only for a solid model with no grey-box
    //                 collider under it.
    //   4. Trees:     Batch35 library models in place of every zone's stand-in masses, near model within 60 m of the
    //                 block centre and the _Far model (no shadows) beyond, as assemble.py plants them.
    //   5. Lighting:  L1ArtLighting on L1_Art (day and night keys, emitter swaps, night lights at the lamps, fog, the
    //                 post volume with Lighting/Profiles VP_Day and VP_Night). Dry Run > L1 Art > Switch Day / Night.
    // The report is Builds/L1/art_import.txt.
    public static partial class L1ArtImport
    {
        public const string ExportRoot = "Art/Export";
        public const string ArtFolder = LevelKit.Root + "/Art/L1";
        public const string MaterialFolder = LevelKit.Root + "/Materials/L1";
        public const string ShaderName = "DryRun/L1 Weather Lit";
        public const string SlotTablePath = "Tools/level/l1_slots.json";
        public const string ReportPath = "Builds/L1/art_import.txt";
        public const string RootName = "L1_Art";
        public const string TreeBatch = "Batch35_L1_Trees";
        public const string TreeZone = "trees";
        public const string DressingGroup = "ExteriorViewDressing";
        const float NearM = 60f;
        static readonly Vector2 BlockCentre = new Vector2(3f, 3f);

        public struct Zone
        {
            public string name, batch;
            public bool farBank, wetMask, interior;
            public Zone(string name, string batch, bool farBank = false, bool wetMask = false, bool interior = false)
            {
                this.name = name;
                this.batch = batch;
                this.farBank = farBank;
                this.wetMask = wetMask;
                this.interior = interior;
            }
        }

        // assemble.py ZONES, in its order. Batch20_L1_Kit's placement.json holds one sample house on the terrace's B06
        // plot; the terrace (batch 31) builds that house, so the kit is not placed (as in the assembly).
        public static readonly Zone[] Zones =
        {
            new Zone("quay", "Batch21_L1_QuayCanal"),
            new Zone("roadworks", "Batch22_L1_Roadworks"),
            new Zone("furniture", "Batch23_L1_StreetFurniture"),
            new Zone("vehicles", "Batch24_L1_Vehicles"),
            new Zone("streets", "Batch25_L1_Streets", wetMask: true),
            new Zone("farbank-south", "Batch26_L1_FarBankSouth", farBank: true),
            new Zone("farbank-west", "Batch27_L1_FarBankWest", farBank: true),
            new Zone("backdrop", "Batch28_L1_Backdrop"),
            // The 01-12 walk: the ground skirt and hill ring round the level, the canal beyond the bridge, the west bank.
            new Zone("surroundings", "Batch36_L1_Surroundings"),
            new Zone("jeweller", "Batch29_L1_Jeweller"),
            new Zone("cafe", "Batch30_L1_CafeLockup"),
            new Zone("terrace", "Batch31_L1_TerraceRow"),
            new Zone("yard", "Batch32_L1_Yard", wetMask: true),
            new Zone("cottages", "Batch33_L1_Cottages"),
            new Zone("viaduct", "Batch34_L1_Viaduct"),
            // The jeweller's inside (L1ArtInterior): the fit-out batches. A batch not exported yet is left out.
            new Zone("showroom", "Batch41_L1_Showroom", interior: true),
            new Zone("back", "Batch42_L1_BackOfHouse", interior: true),
            new Zone("upper", "Batch43_L1_UpperFloor", interior: true),
        };

        // Kept as modelled: the far silhouette and potted plants (assemble.py TREE_KEEP).
        static readonly string[] TreeKeep = { "Backdrop_Horizon", "CafeLockup_Planter", "CafeLockup_TerraceTable" };
        public static bool KeepsFoliage(string model) => TreeKeep.Any(model.Contains) || KeptByPlacement.Contains(model);

        // A zone's placement.json row marked "keep": true is finished foliage (the viaduct's leaf-card ivy), not a stand-in.
        static HashSet<string> keptByPlacement;
        static HashSet<string> KeptByPlacement
        {
            get
            {
                if (keptByPlacement != null) return keptByPlacement;
                keptByPlacement = new HashSet<string>();
                foreach (Zone z in Zones)
                {
                    string path = PlacementPath(z);
                    if (!File.Exists(path)) continue;
                    foreach (L1Json i in L1Json.Parse(File.ReadAllText(path))["instances"].Items)
                        if (i.Has("keep") && i["keep"].Value is bool k && k) keptByPlacement.Add(i["model"].S);
                }

                return keptByPlacement;
            }
        }

        // ---------------------------------------------------------------- placement rows
        public sealed class Row
        {
            public string model, id;
            public int index;
            public Vector3 position, scale;
            public float yaw;
            public bool solid, nightOnly, farBank, moving;
            public string role;
            public string allIds;                          // id and every entry of 'ids' (the underpass also stands for K14)
            public string batch;                           // a row naming a model of another batch (the backdrop's library trees)
            public string lightType;                       // lights_unity.type: the zone's suggested night lights
            public List<Vector3> lights = new List<Vector3>();
            public Dictionary<string, string> overrides;   // material_override: slot -> slot (this instance only)
            public string loot;                            // loot: the gameplay loot this art is (taking it takes the art)
            public bool fixtureNight;                      // night: a fitting that stays lit at night (its emitters too)
            public bool stock;                             // a row of the 'stock' list: dressing, no collider
            public string Name => $"{model}|{id}|{index}";
        }

        public static string PlacementPath(Zone z) => $"{ExportRoot}/{z.batch}/placement.json";

        public static List<Row> ReadRows(Zone z)
        {
            var rows = new List<Row>();
            string path = PlacementPath(z);
            if (!File.Exists(path)) return rows;
            L1Json doc = L1Json.Parse(File.ReadAllText(path));
            int k = 0;
            IEnumerable<(L1Json, bool)> all = doc["instances"].Items.Select(x => (x, false));
            if (doc.Has("stock")) all = all.Concat(doc["stock"].Items.Select(x => (x, true)));
            foreach ((L1Json i, bool isStock) in all)
            {
                var row = new Row { model = i["model"].S, index = k++, stock = isStock };
                if (i.Has("material_override"))
                {
                    row.overrides = new Dictionary<string, string>();
                    foreach (string from in i["material_override"].Keys) row.overrides[from] = i["material_override"][from].S;
                }

                row.loot = i.Get("loot").Str(null);
                row.fixtureNight = i.Has("night") && i["night"].Value is bool fn && fn;
                row.id = IdOf(i);
                row.allIds = row.id;
                if (i.Has("ids"))
                    foreach (L1Json e in i["ids"].Items)
                        if (e.Value is string s) row.allIds += " " + s;
                L1Json pos = i.Has("position") ? i["position"] : i["position_unity"];
                row.position = pos.V3;
                row.yaw = i.Num("yaw", i.Num("yaw_deg", 0f));
                row.scale = Vector3.one;
                if (i.Has("scale"))
                {
                    L1Json s = i["scale"];
                    row.scale = s.Value is double d ? Vector3.one * (float)d : s.V3;
                }

                row.solid = i.Has("solid") && i["solid"].Value is bool b && b;
                row.nightOnly = i.Has("night_only") && i["night_only"].Value is bool n && n;
                row.farBank = z.farBank || i.Get("layer").Str() == "FarBank";
                row.moving = i.Has("motion");
                row.role = i.Get("role").Str();
                row.batch = i.Has("batch") ? i["batch"].S : null;
                if (i.Has("lights_unity"))
                {
                    row.lightType = i["lights_unity"].Get("type").Str();
                    foreach (L1Json p in i["lights_unity"]["positions"].Items) row.lights.Add(p.V3);
                }

                rows.Add(row);
            }

            return rows;
        }

        // assemble.py read_generic: id, else inventory_id, else the first of ids, else instance.
        public static string IdOf(L1Json i)
        {
            if (i.Has("id") && i["id"].Value is string a) return a;
            if (i.Has("inventory_id") && i["inventory_id"].Value is string b) return b;
            if (i.Has("ids") && i["ids"].Count > 0) return i["ids"][0].S;
            return i.Get("instance").Str("None");
        }

        public static string SlotOf(string materialName) => Regex.Replace(materialName ?? "", @"\.\d{3}$", "").Replace(" (Instance)", "");

        // ---------------------------------------------------------------- entry points
        [MenuItem("Dry Run/L1 Art/Import and Place")]
        public static void Run()
        {
            var report = new List<string>();
            var problems = new List<string>();
            keptByPlacement = null;
            DateTime t0 = DateTime.Now;
            int copied = CopyArt(report);
            report.Add($"copy: {copied} files written ({(DateTime.Now - t0).TotalSeconds:0} s)");

            var scene = EditorSceneManager.OpenScene(L1Builder.ScenePath, OpenSceneMode.Single);
            Place(report, problems);
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            AssetDatabase.SaveAssets();
            report.Add($"total {(DateTime.Now - t0).TotalSeconds:0} s");
            report.AddRange(problems.Select(p => "PROBLEM " + p));
            Directory.CreateDirectory(Path.GetDirectoryName(ReportPath));
            File.WriteAllLines(ReportPath, report);
            Debug.Log($"[DryRun] L1 art: {report.Count} report lines in {ReportPath}, {problems.Count} problems");
            if (problems.Count > 0) throw new InvalidOperationException("L1 art import problems:\n" + string.Join("\n", problems));
        }

        [MenuItem("Dry Run/L1 Art/Switch Day - Night")]
        public static void Toggle()
        {
            L1ArtLighting art = UnityEngine.Object.FindAnyObjectByType<L1ArtLighting>(FindObjectsInactive.Include);
            if (art == null)
            {
                EditorSceneManager.OpenScene(L1Builder.ScenePath, OpenSceneMode.Single);
                art = UnityEngine.Object.FindAnyObjectByType<L1ArtLighting>(FindObjectsInactive.Include);
            }

            if (art == null) throw new InvalidOperationException("No L1_Art in the L1 scene: run Dry Run > L1 Art > Import and Place");
            bool day = !art.IsDay;
            SetState(art, day);
            Debug.Log("[DryRun] L1 art lighting: " + (day ? "Day" : "Night"));
        }

        public static void ApplyDay() => SetSaved(true);
        public static void ApplyNight() => SetSaved(false);

        // The state in the editor (both the grey-box PhaseLighting and the art) and the scene's own mode.
        public static void SetState(L1ArtLighting art, bool day)
        {
            PhaseLighting phase = UnityEngine.Object.FindAnyObjectByType<PhaseLighting>(FindObjectsInactive.Include);
            if (phase != null) phase.ApplyLights(day);
            art.mode = day ? L1ArtLighting.Mode.Day : L1ArtLighting.Mode.Night;
            art.Apply(day);
            EditorUtility.SetDirty(art);
        }

        static void SetSaved(bool day)
        {
            var scene = EditorSceneManager.OpenScene(L1Builder.ScenePath, OpenSceneMode.Single);
            L1ArtLighting art = UnityEngine.Object.FindAnyObjectByType<L1ArtLighting>(FindObjectsInactive.Include);
            if (art == null) throw new InvalidOperationException("No L1_Art in the L1 scene");
            SetState(art, day);
            EditorSceneManager.SaveScene(scene);
        }

        // ---------------------------------------------------------------- 1. copy
        static int CopyArt(List<string> report)
        {
            int written = 0;
            Dictionary<string, HashSet<string>> referenced = ReferencedModels();
            var batches = Zones.Select(z => z.batch).Concat(new[] { TreeBatch, KitBatch + "/Textures" }).Concat(referenced.Keys);
            AssetDatabase.StartAssetEditing();
            try
            {
                foreach (string batch in batches)
                {
                    string src = $"{ExportRoot}/{batch}", dst = $"{ArtFolder}/{batch}";
                    if (!Directory.Exists(src)) continue;
                    Directory.CreateDirectory(dst);
                    var wanted = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
                    foreach (string file in Directory.GetFiles(src))
                    {
                        string ext = Path.GetExtension(file).ToLowerInvariant();
                        if (ext != ".fbx" && !((batch == TreeBatch || batch.EndsWith("/Textures", StringComparison.Ordinal) || InteriorBatch(batch)) && ext == ".png")) continue;
                        string name = Path.GetFileName(file);
                        if (referenced.TryGetValue(batch, out var only) && !only.Contains(name)) continue;
                        wanted.Add(name);
                        string to = $"{dst}/{name}";
                        if (File.Exists(to) && SameBytes(file, to)) continue;
                        File.Copy(file, to, true);
                        written++;
                    }

                    foreach (string file in Directory.GetFiles(dst))
                    {
                        string name = Path.GetFileName(file);
                        if (name.EndsWith(".meta", StringComparison.Ordinal) || wanted.Contains(name)) continue;
                        AssetDatabase.DeleteAsset($"{dst}/{name}");
                        report.Add($"copy: removed {dst}/{name} (no longer exported)");
                    }
                }
            }
            finally
            {
                AssetDatabase.StopAssetEditing();
            }

            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
            // A model whose import rules changed since it was last imported (ArtImport.Nested) is imported again.
            foreach (string fbx in Directory.GetFiles(ArtFolder, "*.fbx", SearchOption.AllDirectories))
            {
                string path = fbx.Replace('\\', '/');
                if (AssetImporter.GetAtPath(path) is ModelImporter mi && mi.bakeAxisConversion == ArtImport.Nested(path))
                {
                    mi.SaveAndReimport();
                    report.Add("copy: imported again with the current rules: " + path);
                }
            }

            foreach (string atlas in Directory.GetFiles($"{ArtFolder}/{TreeBatch}", "*.png"))
                LeafAtlasSettings(atlas.Replace('\\', '/'));
            if (Directory.Exists(KitFolder))
            {
                AssetDatabase.StartAssetEditing();
                try
                {
                    foreach (string tex in Directory.GetFiles(KitFolder, "*.png")) KitImport(tex.Replace('\\', '/'));
                }
                finally
                {
                    AssetDatabase.StopAssetEditing();
                }
            }
            return written;
        }

        static bool SameBytes(string a, string b)
        {
            if (new FileInfo(a).Length != new FileInfo(b).Length) return false;
            using (var md5 = MD5.Create())
            {
                byte[] x, y;
                using (var s = File.OpenRead(a)) x = md5.ComputeHash(s);
                using (var s = File.OpenRead(b)) y = md5.ComputeHash(s);
                return x.SequenceEqual(y);
            }
        }

        static void LeafAtlasSettings(string path)
        {
            var importer = AssetImporter.GetAtPath(path) as TextureImporter;
            if (importer == null) return;
            bool dirty = importer.textureType != TextureImporterType.Default || !importer.sRGBTexture || !importer.alphaIsTransparency ||
                         importer.alphaSource != TextureImporterAlphaSource.FromInput || !importer.mipmapEnabled || !importer.mipMapsPreserveCoverage ||
                         importer.maxTextureSize != 2048;
            if (!dirty) return;
            importer.textureType = TextureImporterType.Default;
            importer.sRGBTexture = true;
            importer.alphaSource = TextureImporterAlphaSource.FromInput;
            importer.alphaIsTransparency = true;
            importer.mipmapEnabled = true;
            importer.mipMapsPreserveCoverage = true;
            importer.alphaTestReferenceValue = 0.5f;
            importer.maxTextureSize = 2048;
            importer.wrapMode = TextureWrapMode.Clamp;
            importer.anisoLevel = 4;
            importer.SaveAndReimport();
        }

        // ---------------------------------------------------------------- 2. materials
        public struct Spec
        {
            public Color albedo;
            public float metallic, smooth;
            public string source;
        }

        static Dictionary<string, Spec> slots;

        public static Dictionary<string, Spec> Slots
        {
            get
            {
                if (slots != null) return slots;
                slots = new Dictionary<string, Spec>();
                L1Json table = L1Json.Parse(File.ReadAllText(SlotTablePath))["slots"];
                foreach (string name in table.Keys)
                {
                    L1Json s = table[name];
                    ColorUtility.TryParseHtmlString(s["albedo"].S, out Color c);
                    slots[name] = new Spec { albedo = c, metallic = s["metallic"].F, smooth = s["smooth"].F, source = s.Get("source").Str() };
                }

                return slots;
            }
        }

        // The concept is wet (assemble.py WET_SLOTS): ground and roof slots darker and glossier.
        static readonly HashSet<string> WetSlots = new HashSet<string>
        {
            "Asphalt", "Asphalt_Patch", "Bitumen_Seal", "Stone_Flag", "Granite_Kerb", "Concrete_Slab", "Stone_Quay", "Setts_Gravel",
            "Gravel_Towpath", "Paint_Road_White", "Paint_Road_Yellow", "Slate_Roof", "Mud_Wet", "Roof_Felt", "Lead_Sheet",
        };

        // Emitters (assemble.py EMIT_DAY, EMIT_NIGHT, EMIT_COLOUR; ART_PIPELINE 3): colour and day and night strength.
        static readonly Dictionary<string, (string colour, float day, float night)> Emitters = new Dictionary<string, (string, float, float)>
        {
            ["Emit_Window_Warm"] = ("#FFC98A", 1.5f, 3.5f),
            ["Emit_Lamp_Warm"] = ("#FFD9A0", 0.0f, 6.0f),
            ["Emit_Tunnel_Warm"] = ("#FFD8A8", 0.6f, 5.0f),
            ["Emit_Signal_Red"] = ("#FF2A1A", 3.0f, 4.0f),
            ["Emit_Signal_Green"] = ("#3DFF9A", 3.0f, 4.0f),
            ["Emit_Car_Head"] = ("#FFF4E0", 0f, 0f),
            ["Emit_Car_Tail"] = ("#FF2A1A", 0f, 0f),
            ["Emit_Car_Indicator"] = ("#FF8A1A", 0f, 0f),
            ["Emit_Orange"] = ("#FF6A00", 0f, 0f),
            // The jeweller's inside (Batch41 to 43): case strips and diffusers by day only; a fitting flagged night keeps
            // its own lit at night (the _On variant); standby LEDs and exit signs burn in both states.
            ["Emit_Diffuser"] = ("#FFF6E8", 2.0f, 0f),
            ["Emit_Diffuser_On"] = ("#FFF6E8", 2.0f, 2.0f),
            ["Emit_Red"] = ("#FF2A1A", 1.0f, 1.0f),
            ["Emit_ExitGreen"] = ("#3DFF9A", 2.0f, 2.0f),
            ["Emit_ExitWhite"] = ("#F4F7FF", 2.0f, 2.0f),
        };

        // Slots the jeweller's MaterialLibrary already makes as plain URP Lit (wear classes are never reused: their mask
        // reads the batch 08 'Wear' colour, which L1 meshes do not carry). Off by default: MaterialLibrary's materials
        // are generated by the Jeweller build with its texture bake (not committed), so reusing them would make the L1
        // scene depend on that build's output; the L1 materials carry the same ART_PIPELINE 3 class values instead.
        public static bool ReuseLibrary = Environment.GetEnvironmentVariable("DRYRUN_L1_REUSE_LIBRARY") == "1";
        static readonly string[] Reused = { "Wood_Veneer", "Stainless_Brushed", "Steel_Painted", "Glass_Laminated", "Plastic_Dark", "Plastic_White", "Steel_Painted_Secure", "Galvanised" };

        const float EmissionScale = 0.4f;

        // M6 L1 render pass, coplanar layers: Jayme saw small things flash on his first walk (the stair door's threshold
        // "very brightly"). The flicker map (L1RenderMeasureTests.Flicker_Map) found them all to be two faces in one plane
        // whose winner changes with TAA's sub-pixel jitter: the steel frame's threshold on the shell's floor boards, the
        // wall case's brass on its felt, papers on the cork board and signs on the papers, the ring trays' velvet in their
        // veneer, certificates and devices on the plaster, the zone shells' brass and cast iron on their painted timber and
        // the timber on brick and render. Most pairs lie inside one model, where no placement can part them. An applied
        // layer gets a polygon offset towards the camera in every depth pass (DryRun/L1 Weather Lit _CoplanarFactor and
        // _CoplanarUnits): it wins the tie in every frame. Measured: units alone (12 a layer, microns of the float depth)
        // changed nothing, the pairs are near ties, not exact ones; a slope factor of 1 a layer cleared them indoors but
        // pulled the zone shells' painted timber through the brick of their reveals 40 m away. So the factor only inside
        // the jeweller (its fit-out and door kits, dressIndoor: a material of their own, '_Layer'), units everywhere.
        // Layer 2 lies on layer 1, which lies on everything else (0). The models' owners still part the faces at source.
        public const float CoplanarFactor = 1f, CoplanarUnits = 12f;

        public static int CoplanarLayer(string slot)
        {
            switch (slot)
            {
                case "Brass_Aged":
                case "Stainless_Brushed":
                case "Plastic_Dark":
                case "Cast_Iron_Black":
                // walk 2: print lies on paper and labels (layer 1); at 0 the paper's slant offset buried it
                case "Ink_Print":
                    return 2;
                case "Paper_Label":
                case "Plastic_White":
                case "Plastic_White_Aged":
                case "Fabric_Velvet":
                case "Timber_Painted_Light":
                case "Timber_Painted_Dark":
                    return 1;
            }
            return slot.StartsWith("Sign_", StringComparison.Ordinal) ? 2 : 0;
        }
        static readonly Dictionary<string, Material> made = new Dictionary<string, Material>();
        static readonly HashSet<string> reuseFailed = new HashSet<string>();

        // weather: 0 none, 1 'Wet' (R wet, G dirt), 2 'Weather' (R soot, G moss). night: the emitter's night state.
        // uvPerMetre: the mesh's box projection (0.5 architecture and ground, 1.0 props; Textures/manifest.json uv).
        // dayOff: an emitter low by day (the jeweller's blinds: a faint warm glow behind dark glass by day, warm at night).
        public static Material MaterialFor(string slot, int weather, bool night, List<string> problems, List<string> report, float uvPerMetre = 0.5f, bool dayOff = false)
        {
            bool emitter = Emitters.ContainsKey(slot);
            if (!emitter) night = false;
            float dim = emitter ? dimEmitters * (slot == "Emit_Window_Warm" ? seenWindowEmit : 1f) : 1f;
            if (!emitter || night) dayOff = false;
            bool shutterSteel = shutter && slot == "Galvanised";
            bool textured = Kit.ContainsKey(slot) || DetailOf.ContainsKey(slot);
            if (!textured) uvPerMetre = 0.5f;
            // a kit set dressed indoors (the cellar's brick, the strong room's slab) is dry: its own material
            bool dryKit = dressIndoor && Kit.TryGetValue(slot, out KitEntry ke) && !ke.interior;
            // an applied layer inside the jeweller (its fit-out and door kits) gets the slope factor too: its own material
            int layer = CoplanarLayer(slot);
            bool indoorLayer = dressIndoor && layer > 0;
            string key = slot + (weather == 1 ? "_Wet" : weather == 2 ? "_Weather" : "") + (uvPerMetre > 0.75f ? "_Prop" : "") + (dryKit ? "_In" : "") +
                         (emitter ? night ? "_Night" : dayOff ? "_DayLow" : "_Day" : "") + (dim < 1f ? $"_Dim{Mathf.RoundToInt(dim * 100f)}" : "") +
                         (shutterSteel ? "_Shutter" : "") + (indoorLayer ? "_Layer" : "");
            if (made.TryGetValue(key, out Material done) && done != null) return done;

            if (ReuseLibrary && weather == 0 && !emitter && Reused.Contains(slot) && !reuseFailed.Contains(slot))
            {
                Material lib = null;
                try { lib = MaterialLibrary.Slot(slot, problems); }
                catch (Exception e) { report.Add($"materials: {slot}: MaterialLibrary failed ({e.Message}); an L1 material instead"); }
                if (lib != null)
                {
                    lib.enableInstancing = true;
                    made[key] = lib;
                    report.Add($"materials: {slot} -> {AssetDatabase.GetAssetPath(lib)} (reused)");
                    return lib;
                }

                reuseFailed.Add(slot);
            }

            if (!Slots.TryGetValue(SpecSlot(slot), out Spec spec))
            {
                problems.Add($"Material slot '{slot}' has no class in {SlotTablePath} (add it where the zone defines its slots and run Tools/level/l1_slots.py)");
                spec = new Spec { albedo = new Color(0.5f, 0.5f, 0.5f), smooth = 0.3f, source = "missing" };
            }

            Directory.CreateDirectory(MaterialFolder);
            string path = $"{MaterialFolder}/M_L1_{key}.mat";
            Shader shader = Shader.Find(ShaderName);
            if (shader == null) throw new InvalidOperationException("No shader " + ShaderName);
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m == null)
            {
                m = new Material(shader);
                AssetDatabase.CreateAsset(m, path);
            }

            m.shader = shader;
            m.shaderKeywords = new string[0];
            Color albedo = spec.albedo;
            float smooth = spec.smooth, metallic = spec.metallic;
            if (WetSlots.Contains(slot))
            {
                float dark = slot.StartsWith("Asphalt", StringComparison.Ordinal) ? 1f : 0.82f;     // the road reads lighter than its class: the wet sheen
                albedo = new Color(albedo.r * dark, albedo.g * dark, albedo.b * dark);
                smooth = slot == "Slate_Roof" || slot == "Roof_Felt" || slot == "Lead_Sheet" ? Mathf.Min(0.72f, smooth + 0.25f) : Mathf.Min(0.86f, smooth + 0.45f);
            }

            m.SetFloat("_WorkflowMode", 1f);
            m.SetFloat("_Metallic", metallic);
            m.SetFloat("_Smoothness", smooth);
            m.SetFloat("_SpecularHighlights", 1f);
            m.SetFloat("_EnvironmentReflections", 1f);
            m.SetFloat("_ReceiveShadows", 1f);
            m.SetFloat("_Cull", (float)CullMode.Back);
            m.SetFloat("_AlphaClip", 0f);
            m.SetTexture("_BaseMap", null);
            m.SetTexture("_BumpMap", null);
            m.SetFloat("_WaterFlow", 0f);
            m.SetFloat("_PlanarReflection", 0f);
            m.SetFloat("_CoplanarFactor", indoorLayer ? -CoplanarFactor * layer : 0f);
            m.SetFloat("_CoplanarUnits", -CoplanarUnits * layer);
            m.SetTextureScale("_BaseMap", Vector2.one);
            m.SetColor("_EmissionColor", Color.black);
            m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.EmissiveIsBlack;

            bool glass = slot.StartsWith("Glass", StringComparison.Ordinal) || slot == "Film_Wrap";
            bool card = slot.StartsWith("Foliage_Card", StringComparison.Ordinal);
            bool water = slot.StartsWith("Water", StringComparison.Ordinal);
            // Glass reads dark and reflective (premultiplied: the reflection stays whole however clear the pane is), clear
            // enough to show a lit room, a display or blinds behind it; the class's pale albedo is the glass edge, not the face.
            float alpha = slot == "Glass_Car_Tint" ? 0.85f : slot == "Film_Wrap" ? 0.7f : slot == "Glass_Laminated" ? 0.15f : 0.3f;
            if (glass && slot != "Film_Wrap")
            {
                albedo = slot == "Glass_Car_Tint" ? Hex("#121516") : Hex("#1A1F21");
                smooth = 0.96f;
            }

            // Still canal water: grey-green, near mirror smooth, a slow ripple normal; it reflects the quay probes.
            if (water)
            {
                albedo = slot == "Water_Muddy" ? Hex("#2C281F") : Hex("#3A423B");
                smooth = 0.97f;
            }

            // The roller shutter's curtain (look round 4): weathered galvanised laths, mid-dark and dull. The class's bright
            // polished value (metallic 1, albedo #A7ABAE, smoothness 0.42) turned the whole curtain into a broad specular
            // mirror of the night key (the moon) and read as a pale blue-grey panel, the brightest thing on the facade.
            if (shutterSteel)
            {
                albedo = Hex("#5C6064");
                metallic = 0.45f;
                smooth = 0.3f;
            }

            m.SetColor("_BaseColor", new Color(albedo.r, albedo.g, albedo.b, glass ? alpha : 1f));
            m.SetFloat("_Smoothness", smooth);
            m.SetFloat("_Metallic", metallic);
            m.SetFloat("_WorkflowMode", 1f);
            m.DisableKeyword("_SPECULAR_SETUP");
            Opaque(m);
            if (glass) Transparent(m, slot != "Film_Wrap");
            // Batch42's cobweb: a thin veil, not a sheet.
            if (slot == "Cobweb")
            {
                m.SetColor("_BaseColor", new Color(albedo.r, albedo.g, albedo.b, 0.35f));
                Transparent(m);
            }
            if (water)
            {
                m.SetTexture("_BumpMap", RippleMap());
                m.SetTextureScale("_BaseMap", Vector2.one / 8f);
                m.SetFloat("_BumpScale", 0.02f);
                m.EnableKeyword("_NORMALMAP");
                // the ripple moves (polish round: it was a still map, the canal stood like glass): two layers scrolled
                // by time in the shader, at a strength that breaks the lamps' and windows' reflections into soft streaks
                m.SetFloat("_WaterFlow", WaterFlow);
                // the canal (not the trench's muddy pool) mirrors the planar reflection (L1PlanarReflection)
                m.SetFloat("_PlanarReflection", slot == "Water_Canal" ? 1f : 0f);
                // a stronger reflectance than clean water's 2 %: the concept's canal is a grey-green mirror of the
                // buildings and the sky (specular set-up, F0 9 %), a calmer ripple so the reflections hold together
                m.SetFloat("_WorkflowMode", 0f);
                m.EnableKeyword("_SPECULAR_SETUP");
                m.SetColor("_SpecColor", new Color(0.09f, 0.095f, 0.09f));
            }

            if (shutterSteel)
            {
                m.SetTexture("_BumpMap", SlatMap());
                m.SetFloat("_BumpScale", 1f);
                m.EnableKeyword("_NORMALMAP");
                m.SetTextureScale("_BaseMap", new Vector2(1f, 1f / (SlatPitch * uvPerMetre)));
            }
            // Batch22's fence panels at a distance (their _LOD1 and _LOD2): the welded mesh as one two-sided card, the
            // wires in the alpha of a map of one mesh cell per UV unit. Alpha-blended, so the mip chain's averaged
            // alpha turns the wires into an even veil where they are under a pixel (walk 2: real wire and alpha-cut
            // wire both shimmer there); specular is scaled by the alpha with the rest (no premultiply).
            // Batch34's guard-rail panels likewise (Galvanised_Bars: the 18 mm bars on their about 120 mm spacing).
            if (slot == "Galvanised_Mesh" || slot == "Galvanised_Bars")
            {
                m.SetTexture("_BaseMap", slot == "Galvanised_Mesh" ? GridMap("T_L1_WeldMesh", 0.004f / 0.0745f, 0.004f / 0.2215f) : GridMap("T_L1_RailBars", 0.018f / 0.12f, 0f));
                m.SetTextureScale("_BaseMap", Vector2.one);
                m.SetColor("_BaseColor", new Color(albedo.r, albedo.g, albedo.b, 1f));
                Transparent(m);
                m.SetFloat("_Cull", (float)CullMode.Off);
            }

            if (card)
            {
                string atlas = slot.EndsWith("Autumn", StringComparison.Ordinal) ? "T_L1_LeafAtlas_Autumn.png" : "T_L1_LeafAtlas_Green.png";
                var tex = AssetDatabase.LoadAssetAtPath<Texture2D>($"{ArtFolder}/{TreeBatch}/{atlas}");
                if (tex == null) problems.Add($"{slot}: no leaf atlas {atlas}");
                m.SetTexture("_BaseMap", tex);
                m.SetColor("_BaseColor", Color.white);
                m.SetFloat("_AlphaClip", 1f);
                m.SetFloat("_Cutoff", 0.5f);
                m.EnableKeyword("_ALPHATEST_ON");
                m.SetFloat("_Cull", (float)CullMode.Off);
                m.SetOverrideTag("RenderType", "TransparentCutout");
                m.renderQueue = (int)RenderQueue.AlphaTest;
            }

            m.SetFloat("_Wetness", 0f);
            m.SetFloat("_PuddleStrength", 0f);
            m.SetFloat("_SlopeProject", 0f);
            m.SetFloat("_TintVariation", 0f);
            m.SetFloat("_Saturation", 1f);
            m.SetFloat("_FootGrime", 0f);
            m.SetTexture("_MetallicGlossMap", null);
            m.SetTexture("_OcclusionMap", null);
            m.SetTexture("_GrimeMap", null);
            m.SetTexture("_MossMap", null);
            m.SetTexture("_MossMask", null);
            if (!glass && !card && !KitSet(m, slot, weather, uvPerMetre)) Detail(m, slot, albedo, uvPerMetre);
            m.SetFloat("_WeatherMode", weather);
            if (weather == 1)
            {
                m.SetColor("_WeatherColorR", new Color(0f, 0f, 0f, 0.22f));
                m.SetColor("_WeatherColorG", new Color(0.3f, 0.27f, 0.22f));
                m.SetFloat("_WeatherStrengthR", 1f);
                m.SetFloat("_WeatherStrengthG", 0.3f);
                m.SetFloat("_WetSmoothness", 0.9f);
            }
            else if (weather == 2)
            {
                m.SetColor("_WeatherColorR", new Color(0.17f, 0.145f, 0.133f, 0f));
                m.SetColor("_WeatherColorG", new Color(0.29f, 0.3f, 0.19f));
                m.SetFloat("_WeatherStrengthR", 0.7f);
                m.SetFloat("_WeatherStrengthG", 0.75f);
                WeatherMaps(m, uvPerMetre);
            }

            if (emitter)
            {
                var e = Emitters[slot];
                ColorUtility.TryParseHtmlString(e.colour, out Color ec);
                float strength = (night ? e.night : dayOff ? e.day * BlindsDay : e.day) * EmissionScale * dim;
                if (strength > 0f)
                {
                    m.EnableKeyword("_EMISSION");
                    m.SetColor("_EmissionColor", ec.linear * strength);
                    m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeEmissive;
                }
            }

            PrintedCard(m, slot, problems);
            m.enableInstancing = true;
            EditorUtility.SetDirty(m);
            made[key] = m;
            return m;
        }

        // Surface detail from the project's own texture bake (TextureBake: the jeweller's class maps, ART_BIBLE 4), laid
        // over the slot colour: the map's mean is divided out, so the slot's albedo stays the mean. Tile sizes as the
        // maps are drawn (bricks 225 x 75 mm in 2.25 m, slabs 600 mm in 2.4 m); L1 UVs are metres, the streets' and the
        // yard's ground (the 'Wet' meshes) half a UV per metre.
        static readonly Dictionary<string, (string surface, float tile, float bump)> DetailOf = new Dictionary<string, (string, float, float)>
        {
            ["Brick_RedBrown"] = ("Brick", 2.25f, 0.8f), ["Facade_Brick_Windowed"] = ("Brick", 2.25f, 0.6f),
            ["Stone_Flag"] = ("Paving", 2.4f, 0.45f), ["Concrete_Slab"] = ("Paving", 4.8f, 0.35f),
            ["Asphalt"] = ("Asphalt", 2f, 0.2f), ["Asphalt_Patch"] = ("Asphalt", 2f, 0.2f), ["Bitumen_Seal"] = ("Asphalt", 2f, 0.15f),
            ["Render_Buff"] = ("PlasterFront", 2f, 0.6f), ["Render_White"] = ("PlasterFront", 2f, 0.6f), ["Facade_Render_Windowed"] = ("PlasterFront", 2f, 0.4f),
            ["Stone_Ashlar_Buff"] = ("Concrete", 2f, 0.6f), ["Stone_Dressed"] = ("Concrete", 2f, 0.4f), ["Stone_Quay"] = ("Concrete", 1.5f, 0.8f),
            ["Ashlar_Sooted"] = ("Concrete", 2f, 0.6f), ["Stone_Sooted"] = ("Concrete", 2f, 0.6f), ["Granite_Kerb"] = ("Concrete", 1f, 0.5f),
            ["Setts_Gravel"] = ("Paving", 1.2f, 0.8f), ["Slate_Roof"] = ("Concrete", 1f, 0.5f), ["Roof_Felt"] = ("Asphalt", 2f, 0.4f),
            ["Lead_Sheet"] = ("Concrete", 2f, 0.3f), ["Mud_Wet"] = ("Concrete", 2f, 0.6f), ["Ground_Earth"] = ("Concrete", 3f, 0.5f),
            ["Timber_Painted_Dark"] = ("Paint", 1f, 0.3f), ["Timber_Painted_Light"] = ("Paint", 1f, 0.3f), ["Timber_Hardwood"] = ("Veneer", 1f, 0.4f),
            ["Wood_Veneer"] = ("Veneer", 1f, 0.4f), ["Steel_Painted"] = ("Paint", 1f, 0.3f), ["Cast_Iron_Black"] = ("Paint", 1f, 0.3f),
        };

        static Dictionary<string, Color> surfaceMean;

        static void EnsureDetail()
        {
            if (surfaceMean != null) return;
            surfaceMean = new Dictionary<string, Color>();
            var wanted = new HashSet<string>(DetailOf.Values.Select(v => v.surface));
            var maps = TextureBake.BakeAll().Where(m => wanted.Any(s => m.name == $"TG_{s}_BC" || m.name == $"TG_{s}_N")).ToList();
            foreach (TextureBake.Map map in maps.Where(m => m.kind == TextureBake.MapKind.BaseColor))
            {
                double r = 0, g = 0, b = 0;
                foreach (Color32 c in map.pixels)
                {
                    Color l = ((Color)c).linear;
                    r += l.r;
                    g += l.g;
                    b += l.b;
                }

                int n = map.pixels.Length;
                surfaceMean[map.name] = new Color((float)(r / n), (float)(g / n), (float)(b / n));
            }

            TextureBake.Write(maps);
            foreach (string s in wanted)
            {
                string path = $"{TextureBake.Folder}/TG_{s}_N.png";
                if (AssetImporter.GetAtPath(path) is TextureImporter ti && ti.textureType != TextureImporterType.NormalMap)
                {
                    ti.textureType = TextureImporterType.NormalMap;
                    ti.SaveAndReimport();
                }
            }
        }

        // ---------------------------------------------------------------- kit texture sets
        // Art/Export/Batch20_L1_Kit/Textures (manifest.json): albedo sRGB, normal OpenGL Y+, mask linear (R metallic, G AO,
        // B wetness, A smoothness dry), metres per tile per slot; copied with the FBX to Art/L1/Batch20_L1_Kit/Textures.
        public const string KitBatch = "Batch20_L1_Kit";
        public static string KitFolder => $"{ArtFolder}/{KitBatch}/Textures";

        public struct KitEntry
        {
            public string albedo, normal, mask;
            public Vector2 tile;
            public float smoothDry, smoothWet;
            public int size;
            public bool interior;                               // manifest "interior": an indoor set, never rained on
        }

        static Dictionary<string, KitEntry> kit;
        static readonly Dictionary<string, string> KitAliases = new Dictionary<string, string> { ["Fabric_Velvet"] = "Fabric_Velvet_Navy" };

        public static Dictionary<string, KitEntry> Kit
        {
            get
            {
                if (kit != null) return kit;
                kit = new Dictionary<string, KitEntry>();
                string path = $"{ExportRoot}/{KitBatch}/Textures/manifest.json";
                if (!File.Exists(path)) return kit;
                L1Json slotsJson = L1Json.Parse(File.ReadAllText(path))["slots"];
                foreach (string name in slotsJson.Keys)
                {
                    L1Json s = slotsJson[name];
                    kit[name] = new KitEntry
                    {
                        albedo = s.Get("albedo").Str(), normal = s.Get("normal").Str(), mask = s.Get("mask").Str(),
                        tile = new Vector2(s["tile_m"][0].F, s["tile_m"][1].F), smoothDry = s.Num("smoothness_dry", 0.3f),
                        smoothWet = s.Num("smoothness_wet", 0.6f), size = (int)s.Num("size", 1024f),
                        interior = s.Has("interior") && s["interior"].B,
                    };
                }

                // The meshes' case beds and cushions carry 'Fabric_Velvet' (navy, #3A4250); the kit names its set by colour.
                foreach (var alias in KitAliases)
                    if (!kit.ContainsKey(alias.Key) && kit.TryGetValue(alias.Value, out KitEntry e)) kit[alias.Key] = e;

                return kit;
            }
        }

        static Texture2D KitTexture(string file) => string.IsNullOrEmpty(file) ? null : AssetDatabase.LoadAssetAtPath<Texture2D>($"{KitFolder}/{file}");

        // Ground: rained on, puddles in the low spots. Roofs: rained on. Walls: a little wet where porous.
        static readonly HashSet<string> PuddleSlots = new HashSet<string>
        {
            "Asphalt", "Asphalt_Patch", "Bitumen_Seal", "Stone_Flag", "Concrete_Slab", "Setts_Gravel", "Gravel_Towpath", "Mud_Wet", "Ground_Earth", "Roof_Felt", "Roof_Felt_Mineral",
        };

        // Weak sets compensated in the material (integrator, look round 3): brick a little flat and red, ashlar a little
        // yellow and clean; flags, render and sooted ashlar repeat visibly on big surfaces (world tint variation).
        // Look round 4: both brick sets read more saturated and orange than the concept's sooty brown-red (worst on the
        // brick block right of the jeweller and the far-bank mill): lower in value and towards their luminance.
        static readonly Dictionary<string, Color> KitTint = new Dictionary<string, Color>
        {
            ["Brick_RedBrown"] = new Color(0.86f, 0.82f, 0.82f), ["Facade_Brick_Windowed"] = new Color(0.88f, 0.85f, 0.85f),
            ["Stone_Ashlar_Buff"] = new Color(0.92f, 0.92f, 0.96f), ["Stone_Dressed"] = new Color(0.94f, 0.94f, 0.97f),
        };

        static readonly Dictionary<string, float> KitSaturation = new Dictionary<string, float>
        {
            ["Brick_RedBrown"] = 0.74f, ["Facade_Brick_Windowed"] = 0.74f,
        };

        // Splash-back and soot at the foot of the walls (the kit's wall sets; vertical faces only, see the shader).
        static readonly Dictionary<string, float> KitFootGrime = new Dictionary<string, float>
        {
            ["Brick_RedBrown"] = 0.45f, ["Facade_Brick_Windowed"] = 0.45f, ["Render_White"] = 0.4f, ["Render_Buff"] = 0.4f,
            ["Facade_Render_Windowed"] = 0.4f, ["Stone_Ashlar_Buff"] = 0.35f, ["Ashlar_Sooted"] = 0.3f, ["Stone_Dressed"] = 0.3f,
        };

        static readonly Dictionary<string, float> KitVariation = new Dictionary<string, float>
        {
            ["Render_White"] = 0.16f, ["Ashlar_Sooted"] = 0.16f, ["Stone_Flag"] = 0.14f, ["Brick_RedBrown"] = 0.1f, ["Stone_Ashlar_Buff"] = 0.1f,
            ["Render_Buff"] = 0.12f, ["Asphalt"] = 0.1f, ["Slate_Roof"] = 0.1f, ["Stone_Quay"] = 0.1f, ["Concrete_Slab"] = 0.1f,
        };

        static bool KitSet(Material m, string slot, int weather, float uvPerMetre)
        {
            if (!Kit.TryGetValue(slot, out KitEntry k)) return false;
            Texture2D albedo = KitTexture(k.albedo), normal = KitTexture(k.normal), mask = KitTexture(k.mask);
            if (albedo == null) return false;
            m.SetColor("_BaseColor", KitTint.TryGetValue(slot, out Color tint) ? tint : Color.white);
            m.SetTexture("_BaseMap", albedo);
            m.SetTextureScale("_BaseMap", new Vector2(1f / (k.tile.x * uvPerMetre), 1f / (k.tile.y * uvPerMetre)));
            m.SetTextureOffset("_BaseMap", Vector2.zero);
            if (normal != null)
            {
                m.SetTexture("_BumpMap", normal);
                m.SetFloat("_BumpScale", slot == "Brick_RedBrown" ? 1.25f : 1f);
                m.EnableKeyword("_NORMALMAP");
            }

            if (mask != null)
            {
                m.SetTexture("_MetallicGlossMap", mask);
                m.EnableKeyword("_METALLICSPECGLOSSMAP");
                m.SetFloat("_Smoothness", 1f);                  // URP: a multiplier on the mask's A once the map is set
                m.SetFloat("_Metallic", 0f);
                m.SetTexture("_OcclusionMap", mask);
                m.SetFloat("_OcclusionStrength", 0.85f);
                m.EnableKeyword("_OCCLUSIONMAP");
            }

            // Indoors (an interior set, or any set on a piece dressed inside): no rain, no puddles, no moss, no splash-back
            // grime, no world tint drift; the set's own mask carries its smoothness (fix round point 5).
            bool indoor = k.interior || dressIndoor;
            bool ground = !indoor && PuddleSlots.Contains(slot), roof = !indoor && (slot == "Slate_Roof" || slot.StartsWith("Roof_Felt", StringComparison.Ordinal) || slot == "Lead_Sheet");
            m.SetFloat("_WetSmoothness", indoor ? k.smoothDry : k.smoothWet);
            m.SetFloat("_Wetness", indoor ? 0f : ground ? 0.85f : roof ? 0.7f : 0.3f);
            m.SetFloat("_PuddleStrength", ground && !roof ? 1f : 0f);
            m.SetFloat("_TintVariation", indoor ? 0f : KitVariation.TryGetValue(slot, out float v) ? v : 0.06f);
            m.SetFloat("_Saturation", KitSaturation.TryGetValue(slot, out float sat) ? sat : 1f);
            m.SetFloat("_FootGrime", indoor ? 0f : KitFootGrime.TryGetValue(slot, out float foot) ? foot : 0f);
            // The set's boards run along V; the shell's Floor_Boards faces run their boards along U.
            m.SetFloat("_UVSwap", slot == "Floor_Boards" ? 1f : 0f);
            if (slot == "Slate_Roof")
            {
                m.SetFloat("_SlopeProject", 1f);
                m.SetFloat("_SlopeTile", k.tile.x);
            }

            return true;
        }

        // The kit's weathering maps on a 'Weather' variant: grime multiplied by R, moss blended in by G x its coverage, on
        // the mesh's own metres (the base map's scale divided out).
        static void WeatherMaps(Material m, float uvPerMetre)
        {
            if (!Kit.TryGetValue("Weather_Grime", out KitEntry grime) || !Kit.TryGetValue("Weather_Moss", out KitEntry moss)) return;
            Texture2D g = KitTexture(grime.albedo), ma = KitTexture(moss.albedo), mm = KitTexture(moss.mask);
            if (g == null || ma == null || mm == null) return;
            float baseScale = m.GetTexture("_BaseMap") != null ? m.GetTextureScale("_BaseMap").x : 1f;
            m.SetTexture("_GrimeMap", g);
            m.SetTexture("_MossMap", ma);
            m.SetTexture("_MossMask", mm);
            m.SetFloat("_GrimeScale", 1f / (grime.tile.x * uvPerMetre * baseScale));
            m.SetFloat("_MossScale", 1f / (moss.tile.x * uvPerMetre * baseScale));
            m.SetFloat("_WeatherStrengthR", 1f);
            m.SetFloat("_WeatherStrengthG", 1f);
            m.EnableKeyword("_WEATHERMAPS");
        }

        static void KitImport(string path)
        {
            if (!(AssetImporter.GetAtPath(path) is TextureImporter ti)) return;
            string name = Path.GetFileNameWithoutExtension(path);
            bool normal = name.EndsWith("_Normal", StringComparison.Ordinal);
            bool linear = name.EndsWith("_Mask", StringComparison.Ordinal) || name.Contains("Weather_Grime");
            string slot = Kit.Keys.FirstOrDefault(s => name.StartsWith("T_L1_" + s + "_", StringComparison.Ordinal));
            int size = slot != null ? Mathf.Min(2048, Kit[slot].size) : 2048;
            TextureImporterType type = normal ? TextureImporterType.NormalMap : TextureImporterType.Default;
            if (ti.textureType == type && ti.sRGBTexture == !(normal || linear) && ti.maxTextureSize == size && ti.mipmapEnabled &&
                ti.textureCompression == TextureImporterCompression.CompressedHQ && ti.wrapMode == TextureWrapMode.Repeat) return;
            ti.textureType = type;
            ti.sRGBTexture = !(normal || linear);
            ti.mipmapEnabled = true;
            ti.maxTextureSize = size;
            ti.textureCompression = TextureImporterCompression.CompressedHQ;
            ti.wrapMode = TextureWrapMode.Repeat;
            ti.anisoLevel = 8;
            ti.alphaSource = TextureImporterAlphaSource.FromInput;
            ti.SaveAndReimport();
        }

        static void Detail(Material m, string slot, Color albedo, float uvPerMetre)
        {
            if (!DetailOf.TryGetValue(slot, out var d)) return;
            EnsureDetail();
            Texture2D bc = TextureBake.Load($"TG_{d.surface}_BC"), n = TextureBake.Load($"TG_{d.surface}_N");
            if (bc == null || !surfaceMean.TryGetValue($"TG_{d.surface}_BC", out Color mean)) return;
            Color target = albedo.linear;
            var tint = new Color(Mathf.Min(4f, target.r / Mathf.Max(1e-3f, mean.r)), Mathf.Min(4f, target.g / Mathf.Max(1e-3f, mean.g)),
                                 Mathf.Min(4f, target.b / Mathf.Max(1e-3f, mean.b)));
            m.SetColor("_BaseColor", tint.gamma);
            m.SetTexture("_BaseMap", bc);
            m.SetTextureScale("_BaseMap", Vector2.one / (d.tile * uvPerMetre));
            if (n != null)
            {
                m.SetTexture("_BumpMap", n);
                m.SetFloat("_BumpScale", d.bump);
                m.EnableKeyword("_NORMALMAP");
            }
        }

        static void Opaque(Material m)
        {
            m.SetFloat("_Surface", 0f);
            m.SetFloat("_Blend", 0f);
            m.SetFloat("_SrcBlend", (float)BlendMode.One);
            m.SetFloat("_DstBlend", (float)BlendMode.Zero);
            m.SetFloat("_SrcBlendAlpha", (float)BlendMode.One);
            m.SetFloat("_DstBlendAlpha", (float)BlendMode.Zero);
            m.SetFloat("_ZWrite", 1f);
            m.SetOverrideTag("RenderType", "Opaque");
            m.renderQueue = (int)RenderQueue.Geometry;
            m.SetShaderPassEnabled("ShadowCaster", true);
            m.SetShaderPassEnabled("DepthOnly", true);
        }

        // The jeweller's first-floor blinds by day: a faint glow of the rooms behind them (the concept), not off.
        const float BlindsDay = 0.3f;

        // Roller shutter laths: 77 mm pitch, a shallow convex face and the hinge groove between laths.
        const float SlatPitch = 0.077f;
        static Texture2D slats;

        static Texture2D SlatMap()
        {
            if (slats != null) return slats;
            const int w = 8, h = 64;
            string path = $"{MaterialFolder}/T_L1_ShutterSlat_N.png";
            if (!File.Exists(path))
            {
                var height = new float[h];
                for (int y = 0; y < h; y++)
                {
                    float t = (y + 0.5f) / h;
                    height[y] = t < 0.82f ? Mathf.Sin(t / 0.82f * Mathf.PI) * 0.6f : -0.35f * Mathf.Sin((t - 0.82f) / 0.18f * Mathf.PI);
                }

                var px = new Color32[w * h];
                for (int y = 0; y < h; y++)
                {
                    float dy = (height[(y + 1) % h] - height[(y + h - 1) % h]) * 0.5f * h * 0.12f;
                    var nn = new Vector3(0f, -dy, 1f).normalized;
                    for (int x = 0; x < w; x++)
                        px[y * w + x] = new Color32((byte)(nn.x * 127.5f + 127.5f), (byte)(nn.y * 127.5f + 127.5f), (byte)(nn.z * 127.5f + 127.5f), 255);
                }

                var tex = new Texture2D(w, h, TextureFormat.RGBA32, false, true);
                tex.SetPixels32(px);
                File.WriteAllBytes(path, tex.EncodeToPNG());
                UnityEngine.Object.DestroyImmediate(tex);
                AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceSynchronousImport);
            }

            if (AssetImporter.GetAtPath(path) is TextureImporter ti && ti.textureType != TextureImporterType.NormalMap)
            {
                ti.textureType = TextureImporterType.NormalMap;
                ti.wrapMode = TextureWrapMode.Repeat;
                ti.SaveAndReimport();
            }

            slats = AssetDatabase.LoadAssetAtPath<Texture2D>(path);
            return slats;
        }

        static readonly Dictionary<string, Texture2D> gridMaps = new Dictionary<string, Texture2D>();

        // One cell of a wire grid (geo.Model.card in the Blender batches): the fence panels' welded mesh (Batch22
        // rw_fence.panel: 4 mm wire on a 74.5 x 221.5 mm cell), the guard-rail bars (Batch34: 18 mm on about 120 mm,
        // no cross wires); the wires on the cell's edges (UV integers), wireU and wireV their width in cells: white,
        // alpha the share of the texel the wires cover, so every mip level keeps the wire's true coverage instead of a
        // cut-out that comes and goes.
        static Texture2D GridMap(string name, float wireU, float wireV)
        {
            if (gridMaps.TryGetValue(name, out Texture2D done) && done != null) return done;
            const int w = 64, h = 256;
            string path = $"{MaterialFolder}/{name}.png";
            if (!File.Exists(path))
            {
                // the share of the texel [a, b] (cell units) inside a wire of width t centred on 0 (and on 1)
                float Cover(float a, float b, float t)
                {
                    float c = Mathf.Max(0f, Mathf.Min(b, t * 0.5f) - Mathf.Max(a, -t * 0.5f)) + Mathf.Max(0f, Mathf.Min(b, 1f + t * 0.5f) - Mathf.Max(a, 1f - t * 0.5f));
                    return c / (b - a);
                }

                var px = new Color32[w * h];
                for (int y = 0; y < h; y++)
                for (int x = 0; x < w; x++)
                {
                    float cu = Cover(x / (float)w, (x + 1) / (float)w, wireU), cv = Cover(y / (float)h, (y + 1) / (float)h, wireV);
                    float a = 1f - (1f - cu) * (1f - cv);
                    px[y * w + x] = new Color32(255, 255, 255, (byte)Mathf.RoundToInt(255f * a));
                }

                var tex = new Texture2D(w, h, TextureFormat.RGBA32, false);
                tex.SetPixels32(px);
                File.WriteAllBytes(path, tex.EncodeToPNG());
                UnityEngine.Object.DestroyImmediate(tex);
                AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceSynchronousImport);
            }

            // mip bias 1.5: the grid's last levels with structure (a cell of two to four texels) still beat against the
            // pixels from 30 m (walk 2: what stood behind a far panel shimmered through it); biased, a cell under about
            // six pixels is already the even veil
            if (AssetImporter.GetAtPath(path) is TextureImporter ti && (!ti.alphaIsTransparency || !ti.mipmapEnabled || ti.anisoLevel != 8 || ti.wrapMode != TextureWrapMode.Repeat || Mathf.Abs(ti.mipMapBias - 1.5f) > 0.01f))
            {
                ti.textureType = TextureImporterType.Default;
                ti.sRGBTexture = true;
                ti.alphaSource = TextureImporterAlphaSource.FromInput;
                ti.alphaIsTransparency = true;
                ti.mipmapEnabled = true;
                ti.mipmapFilter = TextureImporterMipFilter.BoxFilter;
                ti.wrapMode = TextureWrapMode.Repeat;
                ti.filterMode = FilterMode.Trilinear;
                ti.anisoLevel = 8;
                ti.mipMapBias = 1.5f;
                ti.textureCompression = TextureImporterCompression.Uncompressed;
                ti.SaveAndReimport();
            }

            gridMaps[name] = AssetDatabase.LoadAssetAtPath<Texture2D>(path);
            return gridMaps[name];
        }

        // The ripple's slope (lighting follow-up: 0.16 moved the canal's pixels by under one level a second, and Jayme saw
        // standing water; 0.26 with the planar reflection wavering on it reads as calm water that moves, not as sea).
        public const float WaterFlow = 0.26f;
        static Texture2D ripple;

        // A tileable ripple normal map for still water (a few long low swells and fine wind ripples), written once.
        static Texture2D RippleMap()
        {
            if (ripple != null) return ripple;
            const int n = 256;
            string path = $"{MaterialFolder}/T_L1_Ripple_N.png";
            if (!File.Exists(path))
            {
                var h = new float[n * n];
                for (int y = 0; y < n; y++)
                for (int x = 0; x < n; x++)
                {
                    float u = x * 2f * Mathf.PI / n, v = y * 2f * Mathf.PI / n;
                    h[y * n + x] = 0.5f * Mathf.Sin(u * 2 + v) + 0.35f * Mathf.Sin(u * 3 - v * 2 + 1.3f) + 0.25f * Mathf.Sin(v * 5 + u + 0.7f)
                                   + 0.12f * Mathf.Sin(u * 11 + v * 7 + 2.1f) + 0.1f * Mathf.Sin(u * 9 - v * 13 + 0.4f) + 0.08f * Mathf.Sin(u * 17 + v * 3);
                }

                var px = new Color32[n * n];
                for (int y = 0; y < n; y++)
                for (int x = 0; x < n; x++)
                {
                    float dx = (h[y * n + (x + 1) % n] - h[y * n + (x + n - 1) % n]) * 0.5f * 6f;
                    float dy = (h[(y + 1) % n * n + x] - h[(y + n - 1) % n * n + x]) * 0.5f * 6f;
                    var nn = new Vector3(-dx, -dy, 1f).normalized;
                    px[y * n + x] = new Color32((byte)(nn.x * 127.5f + 127.5f), (byte)(nn.y * 127.5f + 127.5f), (byte)(nn.z * 127.5f + 127.5f), 255);
                }

                var tex = new Texture2D(n, n, TextureFormat.RGBA32, false, true);
                tex.SetPixels32(px);
                File.WriteAllBytes(path, tex.EncodeToPNG());
                UnityEngine.Object.DestroyImmediate(tex);
                AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceSynchronousImport);
            }

            if (AssetImporter.GetAtPath(path) is TextureImporter ti && (ti.textureType != TextureImporterType.NormalMap || ti.anisoLevel != 8 || !ti.mipmapEnabled))
            {
                ti.textureType = TextureImporterType.NormalMap;
                ti.wrapMode = TextureWrapMode.Repeat;
                ti.mipmapEnabled = true;
                ti.anisoLevel = 8;
                ti.SaveAndReimport();
            }

            ripple = AssetDatabase.LoadAssetAtPath<Texture2D>(path);
            return ripple;
        }

        static void Transparent(Material m, bool premultiply = false)
        {
            m.SetFloat("_Surface", 1f);
            m.SetFloat("_Blend", premultiply ? 1f : 0f);
            if (premultiply)
            {
                m.SetFloat("_SrcBlend", (float)BlendMode.One);
                m.SetFloat("_DstBlend", (float)BlendMode.OneMinusSrcAlpha);
                m.SetFloat("_SrcBlendAlpha", (float)BlendMode.One);
                m.SetFloat("_DstBlendAlpha", (float)BlendMode.OneMinusSrcAlpha);
                m.SetFloat("_ZWrite", 0f);
                m.SetOverrideTag("RenderType", "Transparent");
                m.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");
                m.EnableKeyword("_ALPHAPREMULTIPLY_ON");
                m.renderQueue = (int)RenderQueue.Transparent;
                m.SetShaderPassEnabled("ShadowCaster", false);
                m.SetShaderPassEnabled("DepthOnly", false);
                return;
            }

            m.SetFloat("_SrcBlend", (float)BlendMode.SrcAlpha);
            m.SetFloat("_DstBlend", (float)BlendMode.OneMinusSrcAlpha);
            m.SetFloat("_SrcBlendAlpha", (float)BlendMode.One);
            m.SetFloat("_DstBlendAlpha", (float)BlendMode.OneMinusSrcAlpha);
            m.SetFloat("_ZWrite", 0f);
            m.SetOverrideTag("RenderType", "Transparent");
            m.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");
            m.renderQueue = (int)RenderQueue.Transparent;
            m.SetShaderPassEnabled("ShadowCaster", false);
            m.SetShaderPassEnabled("DepthOnly", false);
        }

        // ---------------------------------------------------------------- 3. place
        sealed class Placed
        {
            public Row row;
            public Zone zone;
            public GameObject go;
        }

        static void Place(List<string> report, List<string> problems)
        {
            made.Clear();
            reuseFailed.Clear();
            attached.Clear();
            slots = null;
            kit = null;
            GameObject levelGo = GameObject.Find("Level");
            if (levelGo == null) throw new InvalidOperationException("No Level in the L1 scene: Dry Run > Rebuild L1 first");
            Transform level = levelGo.transform;

            // Undo an earlier run: the grey-box visuals it hid come back, its root goes.
            foreach (GameObject old in SceneRoots().Where(g => g.name == RootName).ToList())
            {
                L1ArtLighting before = old.GetComponent<L1ArtLighting>();
                if (before != null)
                {
                    foreach (Renderer r in before.hiddenGreybox)
                        if (r != null) r.enabled = true;
                    foreach (GameObject g in before.attached)
                        if (g != null) UnityEngine.Object.DestroyImmediate(g);
                }
                UnityEngine.Object.DestroyImmediate(old);
            }

            cards = null;
            int lodCount = 0;
            var root = new GameObject(RootName);
            L1ArtLighting art = root.AddComponent<L1ArtLighting>();
            var placed = new List<Placed>();
            var swaps = new List<L1ArtLighting.Swap>();
            var nightOnly = new List<GameObject>();
            var farBank = new List<GameObject>();
            var coloured = new SortedSet<string>();
            foreach (Zone z in Zones)
            {
                List<Row> rows = ReadRows(z);
                Transform group = LevelKit.Group(z.name, root.transform);
                if (rows.Count == 0)
                {
                    report.Add($"zone {z.name}: no placement.json, left out");
                    continue;
                }

                int n = 0;
                foreach (Row row in rows)
                {
                    string fbx = $"{ArtFolder}/{row.batch ?? z.batch}/{row.model}.fbx";
                    var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(fbx);
                    if (prefab == null)
                    {
                        problems.Add($"{z.name} {row.Name}: no model {fbx}");
                        continue;
                    }

                    // Exterior view dressing (the showroom seen through the shop window) stands under a child of its own,
                    // to be switched off or removed when the playable interior replaces it.
                    Transform parent = group;
                    if (row.role == "exterior_view_dressing")
                        parent = group.Find(DressingGroup) ?? LevelKit.Group(DressingGroup, group);
                    var go = (GameObject)PrefabUtility.InstantiatePrefab(prefab, parent);
                    go.name = row.Name;
                    go.transform.SetLocalPositionAndRotation(row.position, Quaternion.Euler(0f, row.yaw, 0f));
                    go.transform.localScale = row.scale;
                    // The shop shutter stands half down over the window, as in the concept (placement.json gives its
                    // raised pose and a 1.15 m drop; the game's shutter hook-up drives it later).
                    if (row.model.EndsWith("_ShutterCurtain", StringComparison.Ordinal)) go.transform.localPosition += Vector3.down * 0.4f;
                    if (PositionOverrides.TryGetValue(row.model + "|" + row.id, out Vector3 moved))
                    {
                        report.Add($"placement override: {row.Name} from {row.position} to {moved} (for the batch owner to take over)");
                        go.transform.localPosition = moved;
                    }

                    if (Lods(go, Path.GetDirectoryName(fbx).Replace('\\', '/'), row.model, z.name == "vehicles", report)) lodCount++;
                    seenWindowEmit = L1WindowInteriors.SeenOnly(z.name, row.id) ? SeenWindowEmit : 1f;
                    slotOverride = row.overrides;
                    fixtureOn = z.interior && row.fixtureNight;
                    // Inside the jeweller nothing weathers: no wetness, puddles, moss or soot blend (weather 0), whatever the
                    // mesh's vertex colours say.
                    bool indoors = z.interior || row.role == "interior_shell";
                    Dress(go, indoors ? 0 : z.wetMask ? 1 : 2, swaps, coloured, problems, report, UvPerMetre(go, z.name), indoors);
                    dressIndoor = false;
                    slotOverride = null;
                    fixtureOn = false;
                    seenWindowEmit = 1f;
                    if (row.model.EndsWith("_Far", StringComparison.Ordinal))
                        foreach (Renderer r in go.GetComponentsInChildren<Renderer>(true)) r.shadowCastingMode = ShadowCastingMode.Off;
                    if (row.nightOnly) nightOnly.Add(go);
                    if (row.farBank && row.model != "SM_L1_FarBankSouth_Terrace") farBank.Add(go);
                    placed.Add(new Placed { row = row, zone = z, go = go });
                    n++;
                }

                report.Add($"zone {z.name}: {n} of {rows.Count} instances placed");
            }

            report.Add("vertex colours (weather tint) on: " + string.Join(", ", coloured));
            report.Add($"lods: {lodCount} placed models with an LODGroup (_LOD1, _LOD2 files)");

            var greyboxHidden = HideGreybox(level, placed, report);
            InteriorResult interiorArt = Interior(level, root.transform, placed, greyboxHidden, report, problems);
            DoorsAndDevices(level, greyboxHidden, swaps, report, problems);
            FitOutColliders(level, placed, report, problems);
            Trees(root.transform, placed, swaps, farBank, report, problems);
            Colliders(level, placed, report);
            List<Light> lights = NightLights(root.transform, level, placed, report);
            L1WindowInteriors.Build(placed.Select(p => (p.zone.name, p.go)), swaps, report);
            Statics(root);

            L1Builder.Rebake(problems, report);
            art.swaps = swaps.ToArray();
            art.nightOnly = nightOnly.ToArray();
            art.farBank = farBank.ToArray();
            // the underpass's lamps burn day and night (polish round: by day its emitters glowed and lit nothing, the
            // tunnel a black hole past its mouth)
            art.nightLights = lights.Where(l => !l.name.StartsWith(TunnelLamp, StringComparison.Ordinal)).ToArray();
            art.allDayLights = lights.Where(l => l.name.StartsWith(TunnelLamp, StringComparison.Ordinal)).ToArray();
            art.hiddenGreybox = greyboxHidden.ToArray();
            art.attached = attached.ToArray();
            art.replacedGreyboxLights = replaced.ToArray();
            interiorArt.Apply(art);
            Keys(art, level);
            PlanarReflection(art, report, problems);
            report.Add($"materials: {made.Count} ({made.Values.Distinct().Count()} distinct assets)");
            Probes(art, report, problems);
            SetState(art, false);
            art.mode = L1ArtLighting.Mode.FollowPhase;
            int errors = root.GetComponentsInChildren<Renderer>(true).SelectMany(r => r.sharedMaterials)
                .Count(m => m == null || m.shader == null || m.shader.name == "Hidden/InternalErrorShader");
            if (errors > 0) problems.Add($"{errors} renderer material slots under {RootName} are empty or on the error shader");
        }

        static IEnumerable<GameObject> SceneRoots() => UnityEngine.SceneManagement.SceneManager.GetActiveScene().GetRootGameObjects();

        // Materials of every renderer of one placed model, by slot name; emitter slots get a day and a night set.
        // A prop (street furniture, bins, small dressing: under 2.6 m every way) carries 1.0 UV per metre, everything else 0.5.
        static float UvPerMetre(GameObject go, string zone)
        {
            if (zone == "streets" || zone == "quay") return 0.5f;
            Vector3 size = Vector3.zero;
            foreach (MeshFilter f in go.GetComponentsInChildren<MeshFilter>(true))
                if (f.sharedMesh != null) size = Vector3.Max(size, Vector3.Scale(f.sharedMesh.bounds.size, f.transform.lossyScale));
            return Mathf.Max(size.x, Mathf.Max(size.y, size.z)) <= 2.6f ? 1f : 0.5f;
        }

        static float dimEmitters = 1f;
        // The warm window emitters of the buildings the player only sees (polish round): at full strength (3.5 at night,
        // through the post's +1.1 exposure) the shopfronts' interior boxes burnt to flat cream panels with black
        // silhouettes. L1WindowInteriors now puts a room with depth on the back card; what stays in view of the box
        // (its sides and top) glows as a dim warm wall at this share.
        const float SeenWindowEmit = 0.14f;
        static float seenWindowEmit = 1f;
        static bool shutter;
        static bool dressIndoor;

        static void Dress(GameObject go, int weatherOfZone, List<L1ArtLighting.Swap> swaps, SortedSet<string> coloured, List<string> problems, List<string> report, float uvPerMetre = 0.5f, bool indoor = false)
        {
            bool dayOff = go.name.Contains("_Blinds");
            // The shop window's display panels at a third, so the display reads, not burns; the showroom behind it lower
            // still (its lit wall cases, seen past the display's sides, read as two bright cream rectangles): the
            // display's own downlights carry the window (look round 4).
            dimEmitters = go.name.Contains("_WindowDisplay") ? 0.35f : 1f;
            shutter = go.name.Contains("_ShutterCurtain");
            dressIndoor = indoor;
            foreach (Renderer r in go.GetComponentsInChildren<Renderer>(true))
            {
                Mesh mesh = r.GetComponent<MeshFilter>() != null ? r.GetComponent<MeshFilter>().sharedMesh : null;
                bool colour = mesh != null && mesh.HasVertexAttribute(VertexAttribute.Color);
                if (colour) coloured.Add(go.name.Split('|')[0]);
                int weather = colour ? weatherOfZone : 0;
                Material[] src = r.sharedMaterials;
                var day = new Material[src.Length];
                var night = new Material[src.Length];
                bool differs = false;
                for (int i = 0; i < src.Length; i++)
                {
                    string slot = src[i] != null ? MappedSlot(SlotOf(src[i].name)) : null;
                    if (slot == null)
                    {
                        problems.Add($"{go.name}: renderer {r.name} slot {i} has no material");
                        continue;
                    }

                    day[i] = MaterialFor(slot, weather, false, problems, report, uvPerMetre, dayOff);
                    night[i] = MaterialFor(slot, weather, true, problems, report, uvPerMetre);
                    differs |= day[i] != night[i];
                }

                r.sharedMaterials = night;
                if (differs) swaps.Add(new L1ArtLighting.Swap { renderer = r, day = day, night = night });
            }

            dimEmitters = 1f;
            shutter = false;
        }

        // ---------------------------------------------------------------- grey-box visuals the art replaces
        static List<Renderer> HideGreybox(Transform level, List<Placed> placed, List<string> report)
        {
            L1Json json = L1Json.Parse(File.ReadAllText(L1Layout.SourcePath));
            var openingsOf = new Dictionary<string, List<string>>();
            foreach (L1Json o in json["openings"].Items)
            {
                string b = o.Get("building").Str();
                if (!openingsOf.TryGetValue(b, out var list)) openingsOf[b] = list = new List<string>();
                list.Add(o["id"].S);
            }

            var ids = new SortedSet<string>(StringComparer.Ordinal);
            foreach (Placed p in placed)
                foreach (Match m in Regex.Matches(p.row.allIds ?? p.row.id, @"\b([A-Z]\d{2,3})\b"))
                {
                    ids.Add(m.Groups[1].Value);
                    if (openingsOf.TryGetValue(m.Groups[1].Value, out var os)) foreach (string o in os) ids.Add(o);
                }

            var hidden = new List<Renderer>();
            var matched = new SortedSet<string>(StringComparer.Ordinal);
            var roots = new[] { level.Find("Outside"), level.Find("Backdrop") }.Where(t => t != null);
            foreach (Transform top in roots)
                foreach (Transform t in top.GetComponentsInChildren<Transform>(true))
                {
                    int space = t.name.IndexOf(' ');
                    if (space <= 0) continue;
                    string id = t.name.Substring(0, space);
                    if (!ids.Contains(id)) continue;
                    matched.Add(id);
                    foreach (Renderer r in t.GetComponentsInChildren<Renderer>(true))
                        if (r.enabled && !hidden.Contains(r)) { r.enabled = false; hidden.Add(r); }
                }

            // Pieces the grey-box builds without an id: the quay wall and railing, the works and the underpass boom.
            var zones = new HashSet<string>(placed.Select(p => p.zone.name));
            Transform quay = level.Find("Outside/Quay");
            if (zones.Contains("quay") && quay != null) HideAll(quay, hidden);
            Transform boundary = level.Find("Outside/Boundary");
            if (boundary != null)
                foreach (Transform t in boundary.GetComponentsInChildren<Transform>(true))
                {
                    bool works = zones.Contains("roadworks") && (t.name == "Water-filled barriers" || t.name == "Mesh panels" || t.name == "Orange mesh");
                    bool boom = zones.Contains("viaduct") && (t.name == "Boom Post" || t.name == "Boom" || t.name == "Guard rail panels");
                    if (works || boom) HideAll(t, hidden);
                }

            if (zones.Contains("jeweller")) JewellerGreybox(level, json, placed, hidden, report);
            Transform escape = level.Find("Traversals/Fire Escape");
            if (zones.Contains("yard") && escape != null) HideAll(escape, hidden);

            report.Add($"grey-box: {hidden.Count} renderers hidden for {matched.Count} ids ({string.Join(" ", matched)})");
            report.Add($"grey-box: ids with art and no grey-box object: {string.Join(" ", ids.Where(i => !matched.Contains(i)))}");
            return hidden;
        }

        // The jeweller's grey-box is gameplay inside and out: its outer walls (Wall, Post, Band, Parapet and the panes in
        // them on the B01 to B03 outline) and its roof lose their renderers where the art shell stands; every moving
        // part of the art (door leaves, sash, shutter, grille, pane) rides on the pivot of the grey-box door or link
        // leaf it dresses, which loses its renderers, so the art opens with the game.
        static readonly List<GameObject> attached = new List<GameObject>();

        static void JewellerGreybox(Transform level, L1Json json, List<Placed> placed, List<Renderer> hidden, List<string> report)
        {
            var parts = new HashSet<string>(json["jeweller"]["parts"].Items.Select(p => p.S));
            var edges = new List<(Vector2 a, Vector2 b)>();
            foreach (L1Json b in json["buildings"].Items)
            {
                if (!parts.Contains(b["id"].S)) continue;
                List<Vector2> fp = b["footprint"].Polygon;
                for (int i = 0; i < fp.Count; i++) edges.Add((fp[i], fp[(i + 1) % fp.Count]));
            }

            float Dist(Vector2 p) => edges.Min(e =>
            {
                Vector2 d = e.b - e.a;
                float t = Mathf.Clamp01(Vector2.Dot(p - e.a, d) / Mathf.Max(1e-6f, d.sqrMagnitude));
                return (e.a + d * t - p).magnitude;
            });

            int walls = 0;
            Transform jeweller = level.Find("Jeweller");
            if (jeweller != null)
                foreach (Renderer r in jeweller.GetComponentsInChildren<Renderer>(true))
                {
                    string n = r.gameObject.name;
                    bool roof = r.transform.IsChildOf(jeweller.Find("Roof") ?? jeweller);
                    bool outer = (n == "Wall" || n == "Post" || n == "Band" || n == "Parapet" || n == "Pane") &&
                                 Dist(new Vector2(r.bounds.center.x, r.bounds.center.z)) < 0.3f;
                    // the roof slabs of the flat-roofed parts (Floors/Roof *) lie on top of the art's own flat roofs; under
                    // the corner block's hip roof the slab is the first floor's ceiling and stays (hidden, the rooms
                    // under it looked up into the underside of the slates: polish round)
                    outer |= n.StartsWith("Roof", StringComparison.Ordinal) && r.transform.parent != null && r.transform.parent.name == "Floors" &&
                             !UnderPitchedRoof(json, parts, new Vector2(r.bounds.center.x, r.bounds.center.z));
                    if (!(outer || roof && jeweller.Find("Roof") != null) || !r.enabled || hidden.Contains(r)) continue;
                    r.enabled = false;
                    hidden.Add(r);
                    walls++;
                }

            // Grey-box glass in the jeweller's outer walls, wherever the builder hung it (the shop window's pane sits under
            // Traversals/Shop Window): pale blue in front of the art's own glass and the window display.
            foreach (Renderer r in level.GetComponentsInChildren<Renderer>(true))
            {
                Material sm = r.sharedMaterial;
                if (sm == null || !sm.name.StartsWith("L1_Glass", StringComparison.Ordinal) || !r.enabled || hidden.Contains(r)) continue;
                if (Dist(new Vector2(r.bounds.center.x, r.bounds.center.z)) > 0.6f) continue;
                r.enabled = false;
                hidden.Add(r);
                walls++;
            }

            // M6-L1 hook-up: a moving part rides the nearest moving grey-box part: a door's hinge pivot, the second leaf of a
            // pair (the front door, Door.pairPivot) or the shutter's leaf (Shutter.leaf), and turns or drops with it.
            var movers = new List<(Transform pivot, string name)>();
            foreach (Door d in level.GetComponentsInChildren<Door>(true).Where(d => d.pivot != null))
            {
                movers.Add((d.pivot, d.name));
                if (d.pairPivot != null) movers.Add((d.pairPivot, d.name + " (pair leaf)"));
            }

            foreach (DryRun.Heist.Shutter s in level.GetComponentsInChildren<DryRun.Heist.Shutter>(true).Where(s => s.leaf != null))
                movers.Add((s.leaf, s.name));
            var dressed = new List<string>();
            foreach (Placed p in placed.Where(q => (q.zone.name == "jeweller" || q.zone.interior) && q.row.moving || q.zone.name == "yard" && q.row.model.Contains("Gate")))
            {
                Vector3 at = ArtCentre(p.go);
                var mover = movers.OrderBy(m => (MoverCentre(m.pivot) - at).magnitude).FirstOrDefault();
                if (mover.pivot == null || (MoverCentre(mover.pivot) - at).magnitude > 1.5f)
                {
                    dressed.Add($"{p.row.Name} (no grey-box leaf within 1.5 m: static)");
                    continue;
                }

                HideAll(mover.pivot, hidden);
                p.go.transform.SetParent(mover.pivot, true);
                attached.Add(p.go);
                dressed.Add($"{p.row.Name} on {mover.name}");
            }

            report.Add($"jeweller: {walls} outer wall and roof renderers hidden; moving parts: {string.Join(", ", dressed)}");

            // M6-L1 hook-up: the art's glass in front of a laminated pane goes with the pane when it is smashed.
            var panes = new List<string>();
            Physics.SyncTransforms();
            foreach (DryRun.Heist.GlassPane pane in level.GetComponentsInChildren<DryRun.Heist.GlassPane>(true))
            {
                Collider body = pane.pane != null ? pane.pane : pane.GetComponent<Collider>();
                if (body == null) continue;
                Bounds near = body.bounds;
                near.Expand(new Vector3(0.25f, 0.05f, 0.25f));
                var glass = new List<Renderer>();
                // A row of role "pane" (the shell's separate panes: O03 now, O12, the sash and the fanlight to come) and any
                // child mesh named Glass inside a model (door leaves): whichever stands in front of this pane.
                foreach (Placed p in placed.Where(q => q.zone.name == "jeweller" || q.zone.name == "cafe" || q.zone.interior))
                    foreach (Renderer r in p.go.GetComponentsInChildren<Renderer>(true))
                    {
                        bool isGlass = p.row.role == "pane" || p.row.model.EndsWith("_Pane", StringComparison.Ordinal) || r.name.IndexOf("glass", StringComparison.OrdinalIgnoreCase) >= 0 ||
                                       r.sharedMaterials.Length == 1 && r.sharedMaterials.Any(m => m != null && m.name.IndexOf("glass", StringComparison.OrdinalIgnoreCase) >= 0);
                        if (isGlass && near.Contains(r.bounds.center) && !glass.Contains(r)) glass.Add(r);
                    }

                pane.art = glass.ToArray();
                Renderer nearestPane = placed.Where(q => q.row.model.EndsWith("_Pane", StringComparison.Ordinal)).SelectMany(q => q.go.GetComponentsInChildren<Renderer>(true))
                    .OrderBy(r => (r.bounds.center - body.bounds.center).sqrMagnitude).FirstOrDefault();
                panes.Add($"{pane.name}: {glass.Count}" + (glass.Count == 0 && nearestPane != null
                    ? $" (nearest separate pane {nearestPane.name} at {nearestPane.bounds.center}, the gameplay pane at {body.bounds.center} {body.bounds.size})" : ""));
            }

            report.Add($"jeweller: art glass hidden on a smash: {string.Join(", ", panes)}");

            // The glazing locks (the stair window's sash, the basement pane): the art riding their leaf's pivot that is a
            // pane (role pane) or a Glass child goes when a tool defeats the lock (Lock.glassArt).
            var glazed = new List<string>();
            foreach (DryRun.Heist.Lock l in level.GetComponentsInChildren<DryRun.Heist.Lock>(true).Where(l => l.glazing))
            {
                Door leaf = l.GetComponent<Door>();
                if (leaf == null || leaf.pivot == null) continue;
                var art = new List<Renderer>();
                foreach (Placed p in placed.Where(q => q.go.transform.IsChildOf(leaf.pivot)))
                    foreach (Renderer r in p.go.GetComponentsInChildren<Renderer>(true))
                        if (p.row.role == "pane" || r.name.IndexOf("glass", StringComparison.OrdinalIgnoreCase) >= 0) art.Add(r);
                l.glassArt = art.ToArray();
                glazed.Add($"{l.name}: {art.Count}");
            }

            report.Add($"jeweller: art glass hidden when a glazing lock is cut or broken: {string.Join(", ", glazed)}");

            // The crew's van model rides the Getaway van, so a plan that parks it on another bay moves the model too.
            DryRun.Heist.Getaway getaway = level.GetComponentInChildren<DryRun.Heist.Getaway>(true);
            Placed vanArt = placed.FirstOrDefault(q => q.row.model.Contains("PanelVan"));
            if (getaway != null && vanArt != null && (ArtCentre(vanArt.go) - getaway.transform.position).magnitude < 2.5f)
            {
                HideAll(getaway.transform, hidden);
                vanArt.go.transform.SetParent(getaway.transform, true);
                foreach (Transform t in vanArt.go.GetComponentsInChildren<Transform>(true)) t.gameObject.isStatic = false;
                attached.Add(vanArt.go);
                report.Add($"jeweller: {vanArt.row.Name} rides the Getaway van");
            }
        }

        // The middle of what a moving part shows, and of what a grey-box mover moves: matched by these, a pair's two leaves
        // each find their own hinge (their origins can share the opening's middle).
        static Vector3 ArtCentre(GameObject go)
        {
            Renderer[] rs = go.GetComponentsInChildren<Renderer>(true);
            if (rs.Length == 0) return go.transform.position;
            Bounds b = rs[0].bounds;
            foreach (Renderer r in rs) b.Encapsulate(r.bounds);
            return b.center;
        }

        // By the leaf's collider: the grey-box glass leaves' renderers are already hidden here.
        static Vector3 MoverCentre(Transform pivot)
        {
            Collider[] cs = pivot.GetComponentsInChildren<Collider>(true);
            if (cs.Length == 0) return pivot.position;
            Physics.SyncTransforms();
            Bounds b = cs[0].bounds;
            foreach (Collider c in cs) b.Encapsulate(c.bounds);
            return b.center;
        }

        static bool UnderPitchedRoof(L1Json json, HashSet<string> parts, Vector2 p)
        {
            foreach (L1Json b in json["buildings"].Items)
            {
                if (!parts.Contains(b["id"].S) || !Inside(b["footprint"].Polygon, p)) continue;
                string shape = b["roof"]["shape"].S;
                return !(shape == "flat" || b["ridge"].F <= b["eaves"].F + 0.01f);
            }

            return false;
        }

        static bool Inside(List<Vector2> poly, Vector2 p)
        {
            bool inside = false;
            for (int i = 0, j = poly.Count - 1; i < poly.Count; j = i++)
                if ((poly[i].y > p.y) != (poly[j].y > p.y) && p.x < (poly[j].x - poly[i].x) * (p.y - poly[i].y) / (poly[j].y - poly[i].y) + poly[i].x)
                    inside = !inside;
            return inside;
        }

        static void HideAll(Transform t, List<Renderer> hidden)
        {
            foreach (Renderer r in t.GetComponentsInChildren<Renderer>(true))
                if (r.enabled && !hidden.Contains(r)) { r.enabled = false; hidden.Add(r); }
        }

        // ---------------------------------------------------------------- colliders
        // A solid model gets a box collider (its renderers' bounds, from 0.3 m above its foot) only where no grey-box
        // collider stands in that box; models over 12 m (buildings, walls) and moving parts never: the grey-box owns them.
        static void Colliders(Transform level, List<Placed> placed, List<string> report)
        {
            Physics.SyncTransforms();
            var added = new List<string>();
            int covered = 0, large = 0, moving = 0;
            foreach (Placed p in placed)
            {
                // the jeweller is gameplay geometry (doors, cuttable glass, grilles): its collision is the grey-box's alone
                if (!p.row.solid || p.row.farBank || p.zone.name == "backdrop" || p.zone.name == "jeweller" || p.zone.interior) continue;
                if (p.row.moving) { moving++; continue; }
                Renderer[] rs = p.go.GetComponentsInChildren<Renderer>(true);
                if (rs.Length == 0) continue;
                Bounds b = rs[0].bounds;
                foreach (Renderer r in rs) b.Encapsulate(r.bounds);
                if (Mathf.Max(b.size.x, b.size.z) > 12f || b.size.y > 12f) { large++; continue; }
                Vector3 lo = b.min, hi = b.max;
                lo.y = Mathf.Min(lo.y + 0.3f, hi.y - 0.05f);
                var probe = new Bounds((lo + hi) * 0.5f, hi - lo);
                bool greybox = Physics.OverlapBox(probe.center, probe.extents, Quaternion.identity, ~0, QueryTriggerInteraction.Ignore)
                    .Any(c => c.transform.IsChildOf(level));
                if (greybox) { covered++; continue; }
                // the collider in the model's own frame: its local bounds
                Bounds local = new Bounds();
                bool first = true;
                foreach (MeshFilter f in p.go.GetComponentsInChildren<MeshFilter>(true))
                {
                    if (f.sharedMesh == null) continue;
                    Matrix4x4 m = p.go.transform.worldToLocalMatrix * f.transform.localToWorldMatrix;
                    Bounds mb = f.sharedMesh.bounds;
                    foreach (Vector3 c in Corners(mb))
                    {
                        Vector3 q = m.MultiplyPoint3x4(c);
                        if (first) { local = new Bounds(q, Vector3.zero); first = false; }
                        else local.Encapsulate(q);
                    }
                }

                var box = p.go.AddComponent<BoxCollider>();
                box.center = local.center;
                box.size = local.size;
                added.Add(p.row.Name);
            }

            report.Add($"colliders: {added.Count} added ({string.Join(", ", added)}); {covered} solid models stand in a grey-box collider; {large} over 12 m and {moving} moving parts left to the grey-box");
        }

        static IEnumerable<Vector3> Corners(Bounds b)
        {
            for (int i = 0; i < 8; i++)
                yield return new Vector3((i & 1) == 0 ? b.min.x : b.max.x, (i & 2) == 0 ? b.min.y : b.max.y, (i & 4) == 0 ? b.min.z : b.max.z);
        }

        // ---------------------------------------------------------------- static flags
        static void Statics(GameObject root)
        {
            const StaticEditorFlags flags = StaticEditorFlags.BatchingStatic | StaticEditorFlags.OccluderStatic | StaticEditorFlags.OccludeeStatic |
                                            StaticEditorFlags.ReflectionProbeStatic;
            foreach (Transform t in root.GetComponentsInChildren<Transform>(true))
            {
                if (t.GetComponent<Light>() != null || t.GetComponent<Volume>() != null) continue;
                GameObjectUtility.SetStaticEditorFlags(t.gameObject, flags);
            }
        }

        // ---------------------------------------------------------------- night lights
        // assemble.py LAMP_LIGHTS: model, level offset of the light from the pivot (turned with the model), watts.
        static readonly Dictionary<string, (Vector3 offset, float watts)> LampLights = new Dictionary<string, (Vector3, float)>
        {
            // at the bulb inside the lantern glass (Batch23 lights: local 0, 3.47, 0); at 3.75 it sat in the canopy
            ["SM_L1_Furniture_StreetLamp"] = (new Vector3(0f, 3.47f, 0f), 120f),
            ["SM_L1_TerraceRow_WallLamp"] = (new Vector3(-0.2f, -0.2f, 0f), 25f),
            // the underpass reads as a dark receding tunnel with a few warm pools (look round 4): its bulkheads lower than
            // the 40 W of assemble.py, whose 9 m range washed the whole barrel and its end wall; the end wall's own light
            // (K14, in the underpass model) a small pool at the dead end
            ["SM_L1_Viaduct_TunnelLight"] = (new Vector3(0f, -0.1f, 0f), 25f),     // polish: 12 W left the barrel's south wall black
            // the street lamp of the cross street beyond the underpass (smallfixes; Batch34 lights: 39.77, 5.24, -0.6)
            ["SM_L1_Viaduct_StreetLamp"] = (new Vector3(-0.78f, 5.24f, 0f), 60f),
            ["SM_L1_FarBankSouth_WallLamp"] = (new Vector3(0f, 0.1f, 0.25f), 25f),
            ["SM_L1_FarBankWest_P84_WallLamp"] = (new Vector3(0f, 0f, -0.3f), 25f),
            ["SM_L1_FarBankWest_B22_Lamp"] = (new Vector3(0f, 3.4f, 0f), 60f),
            ["SM_L1_Jeweller_P03_WallLantern"] = (new Vector3(0f, -0.1f, 0.2f), 30f),
            ["SM_L1_Jeweller_Bulkhead"] = (new Vector3(0f, -0.12f, 0f), 15f),
        };

        static readonly Color LampColour = new Color(1f, 0.784f, 0.541f);    // #FFC88A
        const string TunnelLamp = "Tunnel Lamp ";
        static readonly List<Light> replaced = new List<Light>();

        static List<Light> NightLights(Transform root, Transform level, List<Placed> placed, List<string> report)
        {
            Transform group = LevelKit.Group("Night Lights", root);
            var lights = new List<Light>();
            int shadows = 0;
            // An art lamp's light stands in at night for the grey-box lamp light within 1.5 m of it (PhaseLighting still
            // owns that one; L1ArtLighting switches it off at night): at the lamp head, brighter, a pool on the pavement.
            PhaseLighting phase = level.GetComponentInChildren<PhaseLighting>(true);
            var greybox = phase != null && phase.nightOnly != null ? phase.nightOnly.Where(l => l != null && l.type == LightType.Point).ToList() : new List<Light>();
            replaced.Clear();
            foreach (Placed p in placed)
            {
                if (!LampLights.TryGetValue(p.row.model, out var spec)) continue;
                Vector3 pos = p.go.transform.TransformPoint(spec.offset);
                replaced.AddRange(greybox.Where(g => (g.transform.position - pos).magnitude < 1.5f && !replaced.Contains(g)));
                bool street = spec.watts >= 60f;
                bool near = Vector2.Distance(new Vector2(pos.x, pos.z), BlockCentre) < 35f;
                float intensity = street ? 0.75f * Mathf.Sqrt(spec.watts) : 0.6f * Mathf.Sqrt(spec.watts);
                float range = street ? 16f : 1.4f * Mathf.Sqrt(spec.watts);
                bool shadow = near && shadows < 8;
                if (shadow) shadows++;
                bool tunnel = p.row.model == "SM_L1_Viaduct_TunnelLight";
                lights.Add(PointLight(group, (tunnel ? TunnelLamp : "Lamp ") + p.row.id, pos, LampColour, intensity, range, shadow));
            }

            int shared = replaced.Count;

            // The zones' own suggested lights (placement.json lights_unity: the window display's downlights, the showroom
            // backdrop's ceiling lights), under the model's parent so they go with it when the dressing is switched off.
            int suggested = 0;
            foreach (Placed p in placed.Where(q => q.row.lights.Count > 0))
            {
                string type = p.row.lightType ?? "";
                Match colour = Regex.Match(type, "#[0-9A-Fa-f]{6}"), range = Regex.Match(type, @"range ([\d.]+) m"), cone = Regex.Match(type, @"(\d+) deg");
                Color c = colour.Success ? Hex(colour.Value) : LampColour;
                float r = range.Success ? float.Parse(range.Groups[1].Value, CultureInfo.InvariantCulture) : 4f;
                bool spot = type.StartsWith("spot", StringComparison.Ordinal);
                Transform holder = LevelKit.Group($"Lights {p.row.model}", p.go.transform.parent);
                for (int k = 0; k < p.row.lights.Count; k++)
                {
                    // The display's downlights carry the shop window: the jewellery and busts lit warm, the showroom's
                    // ceiling lights behind them low (look round 4). The suggested 1.8 m is the throw to the display
                    // bed; URP's range is where the light reaches zero, so it gets 2.6 m to keep the busts in the pool.
                    float intensity = spot ? 3.4f : 0.15f;
                    Light l = PointLight(holder, $"{p.row.id} {k}", p.row.lights[k], c, intensity, spot ? Mathf.Max(r, 2.6f) : r, false);
                    if (spot)
                    {
                        l.type = LightType.Spot;
                        l.spotAngle = cone.Success ? float.Parse(cone.Groups[1].Value, CultureInfo.InvariantCulture) : 40f;
                        l.transform.rotation = Quaternion.Euler(90f, 0f, 0f);
                    }

                    lights.Add(l);
                    suggested++;
                }
            }

            // No suggestion from the jeweller: one light for the lit shop window (O03).
            if (!placed.Any(q => q.zone.name == "jeweller" && q.row.lights.Count > 0))
                lights.Add(PointLight(group, "Shop Window O03", new Vector3(2.9f, 2.3f, 0.9f), new Color(1f, 0.93f, 0.82f), 2.2f, 4.5f, false));
            // The lit window's spill out onto the pavement and up the shutter's bottom laths (the display lights face down
            // into the window and cannot reach out through it).
            // Both are spots aimed away from the pane: a point light in front of the glass put its own highlight on it.
            if (placed.Any(q => q.row.model.EndsWith("_O03_WindowDisplay", StringComparison.Ordinal)))
            {
                lights.Add(SpotAt(PointLight(group, "Shop Window Spill O03", new Vector3(2.9f, 1.85f, 0.15f), Hex("#FFC98A"), 0.9f, 4f, false),
                                  new Vector3(2.9f, 0f, -1.4f), 110f));
                lights.Add(SpotAt(PointLight(group, "Shutter Spill O03", new Vector3(2.9f, 1.1f, -0.4f), Hex("#FFC98A"), 0.35f, 1.8f, false),
                                  new Vector3(2.9f, 2.5f, 0f), 70f));
            }
            report.Add($"night lights: {suggested} from the zones' lights_unity");
            report.Add($"night lights: {lights.Count} ({shadows} with shadows); {shared} grey-box lamp lights stood in for at night");
            return lights;
        }

        static Light SpotAt(Light l, Vector3 target, float angle)
        {
            l.type = LightType.Spot;
            l.spotAngle = angle;
            l.transform.rotation = Quaternion.LookRotation(target - l.transform.position);
            return l;
        }

        static Light PointLight(Transform parent, string name, Vector3 pos, Color colour, float intensity, float range, bool shadows)
        {
            var light = new GameObject(name).AddComponent<Light>();
            light.transform.SetParent(parent, false);
            light.transform.position = pos;
            light.type = LightType.Point;
            light.color = colour;
            light.intensity = intensity;
            light.range = range;
            light.shadows = shadows ? LightShadows.Soft : LightShadows.None;
            light.shadowBias = 0.03f;
            light.lightmapBakeType = LightmapBakeType.Realtime;
            light.enabled = false;
            return light;
        }

        // ---------------------------------------------------------------- light keys
        static Color Hex(string h)
        {
            ColorUtility.TryParseHtmlString(h, out Color c);
            return c;
        }

        // The Blender review world by day (Batch40 assemble.py KEYS["day"]): its colours at strength 1.3. The trilight
        // ambient takes display colours, which Unity linearises after the gain: 1.3 in linear light is 1.3^(1/2.2) on them.
        public const string DayZenith = "#7A8089", DayHorizon = "#B9B7B2", DayGround = "#45464A";
        public const float DaySkyStrength = 1.3f;
        public static readonly float DayAmbientGain = Mathf.Pow(DaySkyStrength, 1f / 2.2f);

        static void Keys(L1ArtLighting art, Transform level)
        {
            PhaseLighting phase = level.GetComponentInChildren<PhaseLighting>(true);
            art.sun = phase != null ? phase.sun : null;
            // Overcast wet late afternoon (concept_01): a dim diffuse key from a low veiled sun at azimuth 250, elevation 14,
            // soft weak shadows, a grey cloud deck, cool grey haze from 110 m (look round 4: from 55 m it washed out the
            // first rows of the backdrop town, which keep their colour in the concept).
            // The sky light is the Blender review world's (Batch40 assemble.py KEYS day: zenith, horizon, ground at strength
            // 1.3), so the bake gets the same sky as the reference renders: lighting follow-up, the old trilight's equator
            // (#94918B at 1.15) gave walls and the wet street about 40 % less sky than the horizon band does in Blender, and
            // the day read as dusk next to the reference.
            art.day = new L1ArtLighting.Key
            {
                sky = Hex(DayZenith), equator = Hex(DayHorizon), ground = Hex(DayGround), ambientIntensity = DayAmbientGain,
                sunColor = Hex("#E9E1D6"), sunIntensity = 0.32f, sunShadowStrength = 0.45f, sunEuler = new Vector3(14f, 70f, 0f),
                fogColor = Hex("#A29F9A"), fogStart = 110f, fogEnd = 760f, background = Hex("#A29F9A"),
            };
            // Night: moonlit sky glow (blue, enough to keep silhouettes and the wet road readable), the town's warm glow
            // low on the clouds, lamps with fog round them. The moon stands high behind the overcast (elevation 64): low
            // (38) its mirror direction off the south-facing facades came straight back to eye level, a broad pale-blue
            // specular sheet on every metal face (the shop shutter, look round 4).
            art.night = new L1ArtLighting.Key
            {
                sky = Hex("#3A4766"), equator = Hex("#323A4E"), ground = Hex("#15171C"), ambientIntensity = 0.95f,
                sunColor = Hex("#A9BBE0"), sunIntensity = 0.16f, sunShadowStrength = 0.55f, sunEuler = new Vector3(64f, -30f, 0f),
                fogColor = Hex("#232A38"), fogStart = 8f, fogEnd = 230f, background = Hex("#1E2532"),
            };
            // The viaduct underpass (G17, its end wall K14 at x 26): no baked GI, so the open-sky ambient and the probes lit
            // its inside as brightly as the street. Indirect light fades past its mouth (the viaduct's west face,
            // x = 18.22 + 0.2 z) to 8 % over 2.5 m, the main light with it (it stands for the sky); its own lamps still light it.
            Vector3 mouth = new Vector3(1f, 0f, -0.2f).normalized;
            // Since the smallfixes round the underpass runs through to a street beyond (K14's end wall gone): its far
            // mouth is the viaduct's east face, 9 m on (x = 27.22 + 0.2 z); the depth is the nearer mouth's, so the
            // barrel is darkest in its middle and the far mouth opens onto the lit street.
            art.enclosureMin = new Vector4(16.5f, -1f, -9.8f, 0f);
            art.enclosureMax = new Vector4(27.6f, 6.2f, 0.8f, 0f);
            art.enclosurePlane = new Vector4(mouth.x, mouth.y, mouth.z, -18.22f / new Vector3(1f, 0f, -0.2f).magnitude);
            art.enclosurePlane2 = new Vector4(-mouth.x, -mouth.y, -mouth.z, 27.22f / new Vector3(1f, 0f, -0.2f).magnitude);
            art.enclosureParams = new Vector4(2.5f, 0.14f, 0f, 0f);
            art.day.reflection = SkyCube("Day", Hex(DayZenith), Hex(DayHorizon), Hex(DayGround), DaySkyStrength);
            art.day.reflectionIntensity = 1f;
            art.night.reflection = SkyCube("Night", Hex("#1C2638"), Hex("#34384A"), Hex("#0C0D10"), 0.8f);
            art.night.reflectionIntensity = 1f;
            art.day.skybox = SkyMaterial("Day", Hex("#83858A"), Hex("#B2AFAA"), Hex("#5A5958"), Hex("#B4B2AE"), Hex("#8A8B8F"), Color.black, 1f);
            art.night.skybox = SkyMaterial("Night", Hex("#101625"), Hex("#262D3B"), Hex("#0B0C10"), Hex("#1E2433"), Hex("#141A28"), Hex("#2A1E16"), 1f);

            Transform old = art.transform.Find("Volume");
            if (old != null) UnityEngine.Object.DestroyImmediate(old.gameObject);
            var volumeGo = new GameObject("Volume");
            volumeGo.transform.SetParent(art.transform, false);
            var volume = volumeGo.AddComponent<Volume>();
            volume.isGlobal = true;
            volume.priority = 1f;
            art.volume = volume;
            // The jeweller's VP_Day and VP_Night are keyed for its interiors; the exterior gets its own pair (same
            // components): ACES, desaturated and slightly cool grading, a little bloom on windows and lamps, faint vignette.
            art.dayProfile = Profile("Day", exposure: 0.35f, saturation: -25f, contrast: 12f, filter: new Color(1f, 0.99f, 0.97f), temperature: -2f, bloom: 0.25f);
            art.nightProfile = Profile("Night", exposure: 1.1f, saturation: -12f, contrast: 8f, filter: new Color(0.93f, 0.96f, 1f), temperature: -4f, bloom: 0.45f);
            if (phase != null)
            {
                phase.volume = volume;
                phase.dayProfile = art.dayProfile;
                phase.nightProfile = art.nightProfile;
                phase.daySky = art.day.background;
                phase.nightSky = art.night.background;
                EditorUtility.SetDirty(phase);
            }
        }

        // The canal's planar reflection (L1PlanarReflection on L1_Art): the canal surfaces (renderers named for water or
        // the canal carrying the canal material) and the water plane, the top of the quay's water.
        public const string CanalMaterial = "M_L1_Water_Canal";

        static void PlanarReflection(L1ArtLighting art, List<string> report, List<string> problems)
        {
            L1PlanarReflection planar = art.GetComponent<L1PlanarReflection>();
            if (planar == null) planar = art.gameObject.AddComponent<L1PlanarReflection>();
            Renderer[] water = art.GetComponentsInChildren<Renderer>(true)
                .Where(r => (r.name.Contains("Water") || r.name.Contains("Canal")) && r.sharedMaterials.Any(m => m != null && m.name == CanalMaterial)).ToArray();
            Renderer[] quay = water.Where(r => r.name.Contains("Quay_Water")).ToArray();
            if (quay.Length == 0) { problems.Add("planar reflection: no quay water (SM_L1_Quay_Water_*) carries " + CanalMaterial); return; }
            planar.water = water;
            planar.planeY = quay.Max(r => r.bounds.max.y);
            planar.layers = 1;     // Default only: not the player (Ignore Raycast), held gear or UI
            EditorUtility.SetDirty(planar);
            report.Add(FormattableString.Invariant($"planar reflection: {water.Length} canal surfaces, plane at y {planar.planeY:0.00}, {planar.resolutionScale:0.00} of the screen"));
        }

        static Material SkyMaterial(string name, Color zenith, Color horizon, Color ground, Color cloudLight, Color cloudDark, Color glow, float exposure)
        {
            string path = $"{MaterialFolder}/M_L1_Sky_{name}.mat";
            Shader shader = Shader.Find("DryRun/L1 Overcast Sky");
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m == null)
            {
                m = new Material(shader);
                AssetDatabase.CreateAsset(m, path);
            }

            m.shader = shader;
            m.SetColor("_Zenith", zenith);
            m.SetColor("_Horizon", horizon);
            m.SetColor("_Ground", ground);
            m.SetColor("_CloudLight", cloudLight);
            m.SetColor("_CloudDark", cloudDark);
            m.SetColor("_Glow", glow);
            m.SetFloat("_Cover", 0.8f);
            m.SetFloat("_Scale", 1.4f);
            m.SetFloat("_Exposure", exposure);
            EditorUtility.SetDirty(m);
            return m;
        }

        static VolumeProfile Profile(string name, float exposure, float saturation, float contrast, Color filter, float temperature, float bloom)
        {
            string path = $"{MaterialFolder}/VP_L1_{name}.asset";
            var old = AssetDatabase.LoadAssetAtPath<VolumeProfile>(path);
            if (old != null) AssetDatabase.DeleteAsset(path);
            var p = ScriptableObject.CreateInstance<VolumeProfile>();
            AssetDatabase.CreateAsset(p, path);
            var tone = p.Add<UnityEngine.Rendering.Universal.Tonemapping>(true);
            tone.mode.Override(UnityEngine.Rendering.Universal.TonemappingMode.ACES);
            var grade = p.Add<UnityEngine.Rendering.Universal.ColorAdjustments>(true);
            grade.postExposure.Override(exposure);
            grade.saturation.Override(saturation);
            grade.contrast.Override(contrast);
            grade.colorFilter.Override(filter);
            var wb = p.Add<UnityEngine.Rendering.Universal.WhiteBalance>(true);
            wb.temperature.Override(temperature);
            var b = p.Add<UnityEngine.Rendering.Universal.Bloom>(true);
            b.threshold.Override(1.0f);
            b.intensity.Override(bloom);
            b.scatter.Override(0.65f);
            var v = p.Add<UnityEngine.Rendering.Universal.Vignette>(true);
            v.intensity.Override(0.12f);
            foreach (VolumeComponent c in p.components) AssetDatabase.AddObjectToAsset(c, p);
            EditorUtility.SetDirty(p);
            return p;
        }

        // ---------------------------------------------------------------- reflection probes
        // Wet ground, glass and water reflect their surroundings: a box-projected probe over the street in front of the
        // jeweller, two over the canal arms and one in the yard, baked by the import for each state (Materials/L1/Probes)
        // and swapped by L1ArtLighting, as PhaseLighting swaps the jeweller's room probes. The canal boxes reach 20 m up
        // (look round 4): 10 m tall, the water's reflected rays met the box's sides and the canal mirrored the dark feet
        // of the quay buildings, not the sky above them.
        static readonly (string name, Vector3 centre, Vector3 size)[] ProbeBoxes =
        {
            ("Street", new Vector3(2f, 3f, -7f), new Vector3(34f, 10f, 18f)),
            ("QuayWest", new Vector3(-15.5f, 8f, 2f), new Vector3(10f, 24f, 50f)),
            ("QuaySouth", new Vector3(3f, 8f, -22f), new Vector3(34f, 24f, 14f)),
            ("Yard", new Vector3(10.5f, 3f, 3f), new Vector3(7f, 8f, 8f)),
            ("CanalSide", new Vector3(-5f, 3f, 9f), new Vector3(12f, 10f, 18f)),
        };

        // Lighting pass: every room of the jeweller gets its own box-projected probe, so the cases' glass, the terrazzo and
        // the brass reflect their room and not the street (room boxes from the level's RoomVolumes, one per room name).
        static List<(string name, Vector3 centre, Vector3 size, bool room)> AllProbeBoxes(Transform level)
        {
            var boxes = ProbeBoxes.Select(b => (b.name, b.centre, b.size, false)).ToList();
            L1Layout layout = level != null ? level.GetComponentInChildren<L1Layout>(true) : null;
            var rooms = new SortedDictionary<string, Bounds>();
            if (level != null)
                foreach (RoomVolume v in level.GetComponentsInChildren<RoomVolume>(true))
                {
                    if (layout != null && Array.IndexOf(layout.outsideAreas, v.roomName) >= 0) continue;
                    if (rooms.TryGetValue(v.roomName, out Bounds b)) { b.Encapsulate(v.bounds); rooms[v.roomName] = b; }
                    else rooms[v.roomName] = v.bounds;
                }

            foreach (var r in rooms) boxes.Add(("Room " + r.Key, r.Value.center, r.Value.size, true));
            return boxes;
        }

        public static void Probes(L1ArtLighting art, List<string> report, List<string> problems)
        {
            // Every earlier group goes first: LevelKit.Group adds a new one each call, and a probe left from an earlier run
            // (enabled, no texture of this run) blended black into the wet street's reflections.
            for (int c = art.transform.childCount - 1; c >= 0; c--)
                if (art.transform.GetChild(c).name == "Reflection Probes") UnityEngine.Object.DestroyImmediate(art.transform.GetChild(c).gameObject);
            Transform group = LevelKit.Group("Reflection Probes", art.transform);
            var probes = new List<ReflectionProbe>();
            GameObject levelRoot = GameObject.Find("Level");
            var allBoxes = AllProbeBoxes(levelRoot != null ? levelRoot.transform : null);
            foreach (var b in allBoxes)
            {
                if (b.room)
                {
                    var inside = new GameObject("Probe " + b.name).AddComponent<ReflectionProbe>();
                    inside.transform.SetParent(group, false);
                    float floor = b.centre.y - b.size.y * 0.5f;
                    inside.transform.position = new Vector3(b.centre.x, floor + 1.6f, b.centre.z);
                    inside.center = b.centre - inside.transform.position;
                    inside.size = b.size + new Vector3(0.1f, 0f, 0.1f);
                    inside.mode = ReflectionProbeMode.Custom;
                    inside.boxProjection = true;
                    inside.blendDistance = 0.3f;
                    inside.resolution = 128;
                    inside.hdr = true;
                    inside.clearFlags = ReflectionProbeClearFlags.Skybox;
                    inside.importance = 3;
                    inside.farClipPlane = 100f;
                    probes.Add(inside);
                    continue;
                }

                var probe = new GameObject("Probe " + b.name).AddComponent<ReflectionProbe>();
                probe.transform.SetParent(group, false);
                probe.transform.position = new Vector3(b.centre.x, 1.6f, b.centre.z);
                probe.center = new Vector3(0f, b.centre.y - 1.6f, 0f);
                probe.size = b.size;
                probe.mode = ReflectionProbeMode.Custom;
                probe.boxProjection = true;
                probe.blendDistance = 2f;
                probe.resolution = 256;
                probe.hdr = true;
                probe.clearFlags = ReflectionProbeClearFlags.Skybox;
                probe.importance = 2;
                probe.farClipPlane = 600f;
                probes.Add(probe);
            }

            art.probes = probes.ToArray();
            Directory.CreateDirectory($"{MaterialFolder}/Probes");
            // The first face of the first bake after a shader change came out as noise (black, white and red texels: the
            // street probe's +X face by day, look round 4): shaders compile synchronously, and one throw-away bake first.
            bool async = ShaderUtil.allowAsyncCompilation;
            ShaderUtil.allowAsyncCompilation = false;
            SetState(art, true);
            foreach (ReflectionProbe q in probes) q.enabled = q == probes[0];
            string warm = $"{MaterialFolder}/Probes/P_L1_Warmup.exr";
            Lightmapping.BakeReflectionProbe(probes[0], warm);
            AssetDatabase.DeleteAsset(warm);
            foreach (bool day in new[] { true, false })
            {
                SetState(art, day);
                var textures = new Texture[probes.Count];
                for (int i = 0; i < probes.Count; i++)
                {
                    string path = $"{MaterialFolder}/Probes/P_L1_{allBoxes[i].name.Replace(' ', '_')}_{(day ? "Day" : "Night")}.exr";
                    // one bounce only: every probe empty and off while one bakes, so no earlier bake (of this run or the
                    // last) feeds back into it; the scene reflects the fallback sky meanwhile
                    foreach (ReflectionProbe q in probes)
                    {
                        q.customBakedTexture = null;
                        q.enabled = q == probes[i];
                    }

                    AssetDatabase.DeleteAsset(path);
                    bool ok = Lightmapping.BakeReflectionProbe(probes[i], path);
                    AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceSynchronousImport);
                    textures[i] = Clamped(path);
                    if (!ok || textures[i] == null || textures[i].dimension != TextureDimension.Cube)
                        problems.Add($"probes: {path} did not bake as a cubemap");
                }

                if (day) art.day.probeTextures = textures;
                else art.night.probeTextures = textures;
            }

            foreach (ReflectionProbe q in probes) q.enabled = true;
            ShaderUtil.allowAsyncCompilation = async;

            report.Add($"probes: {probes.Count} baked for day and night");
        }

        // A baked probe holds hot texels (the sun's highlight on a puddle, a lamp's emitter: thousands), which the rough
        // mips spread into white glare on every wet or metal surface: the probe is kept as a clamped copy (each texel's
        // brightest channel at most ProbeClamp), mipmapped, beside the bake.
        const float ProbeClamp = 3f;

        static Texture Clamped(string exrPath)
        {
            if (!(AssetImporter.GetAtPath(exrPath) is TextureImporter ti)) return null;
            ti.isReadable = true;
            ti.textureCompression = TextureImporterCompression.Uncompressed;
            ti.SaveAndReimport();
            var src = AssetDatabase.LoadAssetAtPath<Cubemap>(exrPath);
            if (src == null) return null;
            int size = src.width;
            var dst = new Cubemap(size, TextureFormat.RGBAHalf, true);
            foreach (CubemapFace f in new[] { CubemapFace.PositiveX, CubemapFace.NegativeX, CubemapFace.PositiveY, CubemapFace.NegativeY, CubemapFace.PositiveZ, CubemapFace.NegativeZ })
            {
                Color[] px = src.GetPixels(f);
                for (int k = 0; k < px.Length; k++)
                {
                    Color c = px[k];
                    float m = c.maxColorComponent;
                    if (float.IsNaN(m) || float.IsInfinity(m)) c = Color.black;
                    else if (m > ProbeClamp) c *= ProbeClamp / m;
                    c.a = 1f;
                    px[k] = c;
                }

                dst.SetPixels(px, f);
            }

            dst.Apply(true);
            string path = Path.ChangeExtension(exrPath, ".asset");
            if (AssetDatabase.LoadAssetAtPath<Cubemap>(path) != null) AssetDatabase.DeleteAsset(path);
            AssetDatabase.CreateAsset(dst, path);
            return dst;
        }

        // The fallback sky outside every probe: wet ground, glass and water reflect this sky (zenith, horizon, ground, as the review
        // renders' world), a small HDR cubemap written once per state.
        static Cubemap SkyCube(string name, Color zenith, Color horizon, Color ground, float gain)
        {
            const int size = 32;
            string path = $"{MaterialFolder}/T_L1_Sky_{name}.asset";
            Directory.CreateDirectory(MaterialFolder);
            var cube = new Cubemap(size, TextureFormat.RGBAHalf, true);
            var faces = new[] { CubemapFace.PositiveX, CubemapFace.NegativeX, CubemapFace.PositiveY, CubemapFace.NegativeY, CubemapFace.PositiveZ, CubemapFace.NegativeZ };
            foreach (CubemapFace face in faces)
            {
                var px = new Color[size * size];
                for (int y = 0; y < size; y++)
                for (int x = 0; x < size; x++)
                {
                    float u = (x + 0.5f) / size * 2f - 1f, v = 1f - (y + 0.5f) / size * 2f;     // row 0 at the top
                    Vector3 d = face switch
                    {
                        CubemapFace.PositiveX => new Vector3(1f, v, -u),
                        CubemapFace.NegativeX => new Vector3(-1f, v, u),
                        CubemapFace.PositiveY => new Vector3(u, 1f, -v),
                        CubemapFace.NegativeY => new Vector3(u, -1f, v),
                        CubemapFace.PositiveZ => new Vector3(u, v, 1f),
                        _ => new Vector3(-u, v, -1f),
                    };
                    float e = d.normalized.y;
                    Color c = e >= 0f ? Color.Lerp(horizon, zenith, Mathf.SmoothStep(0f, 1f, Mathf.Clamp01(e / 0.6f)))
                                      : Color.Lerp(horizon, ground, Mathf.SmoothStep(0f, 1f, Mathf.Clamp01(-e / 0.15f)));
                    Color lin = c.linear * gain;
                    px[y * size + x] = new Color(lin.r, lin.g, lin.b, 1f);
                }

                cube.SetPixels(px, face);
            }

            cube.Apply(true);
            if (AssetDatabase.LoadAssetAtPath<Cubemap>(path) != null) AssetDatabase.DeleteAsset(path);
            AssetDatabase.CreateAsset(cube, path);
            return cube;
        }

        // ---------------------------------------------------------------- 4. trees
#pragma warning disable CS0649     // filled by JsonUtility
        [Serializable] class Catalogue { public CatModel[] models; }

        [Serializable]
        class CatModel
        {
            public string name;
            public float height_m, crown_width_m;
            public string[] level_ids;
        }
#pragma warning restore CS0649

        static readonly (string hint, string[] names)[] TreeHints =
        {
            ("Oak", new[] { "Oak_Large_Autumn" }), ("Bare", new[] { "Bare_Large_A", "Bare_Large_B" }),
            ("Tall", new[] { "RowTree_Tall_A", "RowTree_Tall_B", "RowTree_Tall_C" }),
            ("P81_Tree", new[] { "RowTree_Tall_A", "RowTree_Tall_B", "RowTree_Tall_C" }),
            ("Yellow", new[] { "Autumn_Medium_B", "Garden_Small_B" }), ("Rust", new[] { "Autumn_Medium_A" }),
            ("K05", new[] { "Autumn_Medium_B", "Autumn_Medium_C" }), ("K04", new[] { "Autumn_Medium_A" }),
            ("Scrub", new[] { "Autumn_Medium_C", "Garden_Small_A" }), ("Belt", new[] { "Autumn_Medium_A", "Autumn_Medium_B", "Autumn_Medium_C" }),
        };

        static readonly string[] ScatterSrc = { "Belt", "Undergrowth", "GapTrees", "Embankment", "Backs", "Viaduct_Scrub", "Bush", "Wall", "Cottages" };
        static readonly string[] CoverOnly = { "Embankment", "Wall", "Cottages", "Backs", "Undergrowth", "Viaduct_Scrub", "Bush" };

        static readonly Dictionary<string, string[]> KindModels = new Dictionary<string, string[]>
        {
            ["tree"] = new[] { "Autumn_Medium_A", "Autumn_Medium_B", "Autumn_Medium_C" },
            ["small"] = new[] { "Garden_Small_A", "Garden_Small_B" },
            ["shrub"] = new[] { "Shrub_A", "Shrub_B", "Shrub_C" },
            ["hedge"] = new[] { "Hedge_Section" },
            ["ivy"] = new[] { "Ivy_Patch" },
        };

        // A stable number in [0, 1) from any values (FNV-1a over their invariant text): the plan repeats exactly.
        static float H(params object[] a)
        {
            string s = string.Join("|", a.Select(x => x is float f ? f.ToString("0.###", CultureInfo.InvariantCulture) : Convert.ToString(x, CultureInfo.InvariantCulture)));
            uint h = 2166136261;
            foreach (byte c in Encoding.UTF8.GetBytes(s)) h = (h ^ c) * 16777619;
            return h / 4294967296f;
        }

        sealed class WorldMass
        {
            public string src, iid;
            public bool farBank;
            public Vector3 lo, hi;
            public bool bark, hasBase;
            public Vector2 barkBase;
            public List<L1ArtFoliage.Cell> cells;
        }

        struct Plant
        {
            public string name;
            public Vector3 pos, scale;
            public float yaw;
            public bool farBank;
            public string iid, src;
        }

        static string Kind(WorldMass m)
        {
            string src = m.src;
            float h = m.hi.y - m.lo.y;
            float sx = m.hi.x - m.lo.x, sz = m.hi.z - m.lo.z;
            float w = Mathf.Max(sx, sz), d = Mathf.Min(sx, sz);
            if (src.Contains("Ivy") && !src.Contains("Bush")) return "ivy";
            float area = m.cells.Sum(c => c.a);
            float ny = m.cells.Sum(c => Mathf.Abs(c.n.y) * c.a) / Mathf.Max(1e-6f, area);
            if (!m.bark && d < 0.7f && h > 0.8f && ny < 0.45f) return "ivy";
            if (!m.bark && CoverOnly.Any(src.Contains)) return "shrub";
            if (m.bark && h > 6f) return "tree";
            if (h > 6f && !src.Contains("Scrub") && !src.Contains("Undergrowth")) return "tree";
            if (h > 3.2f) return "small";
            if ((src.Contains("Backs") || src.Contains("Garden")) && w / Mathf.Max(d, 0.3f) > 2.5f && h > 1f) return "hedge";
            return "shrub";
        }

        static void Trees(Transform root, List<Placed> placed, List<L1ArtLighting.Swap> swaps, List<GameObject> farBank, List<string> report, List<string> problems)
        {
            string catPath = $"{ExportRoot}/{TreeBatch}/catalogue.json";
            if (!File.Exists(catPath)) { problems.Add("No tree catalogue " + catPath); return; }
            var cat = JsonUtility.FromJson<Catalogue>(File.ReadAllText(catPath));
            var models = cat.models.ToDictionary(m => m.name);

            // 1. stand-in masses in level space
            var jobs = new List<WorldMass>();
            foreach (Placed p in placed)
            {
                L1ArtFoliage.Doc doc = L1ArtFoliage.Read(p.row.model);
                if (doc == null) continue;
                Matrix4x4 m = p.go.transform.localToWorldMatrix;
                foreach (L1ArtFoliage.Mass mass in doc.masses)
                {
                    var wm = new WorldMass
                    {
                        src = p.row.model, iid = p.row.id, farBank = p.row.farBank, bark = mass.bark, hasBase = mass.hasBase,
                        cells = new List<L1ArtFoliage.Cell>(),
                    };
                    wm.lo = Vector3.one * float.MaxValue;
                    wm.hi = Vector3.one * float.MinValue;
                    foreach (L1ArtFoliage.Cell c in mass.cells)
                    {
                        var w = new L1ArtFoliage.Cell
                        {
                            c = m.MultiplyPoint3x4(c.c), n = m.MultiplyVector(c.n).normalized, a = c.a, up = c.up,
                            y0 = m.MultiplyPoint3x4(new Vector3(c.c.x, c.y0, c.c.z)).y, y1 = m.MultiplyPoint3x4(new Vector3(c.c.x, c.y1, c.c.z)).y,
                        };
                        wm.cells.Add(w);
                    }

                    foreach (Vector3 corner in Corners(new Bounds((mass.lo + mass.hi) * 0.5f, mass.hi - mass.lo)))
                    {
                        Vector3 q = m.MultiplyPoint3x4(corner);
                        wm.lo = Vector3.Min(wm.lo, q);
                        wm.hi = Vector3.Max(wm.hi, q);
                    }

                    if (mass.hasBase)
                    {
                        Vector3 b = m.MultiplyPoint3x4(new Vector3(mass.barkBase.x, 0f, mass.barkBase.y));
                        wm.barkBase = new Vector2(b.x, b.z);
                    }

                    jobs.Add(wm);
                }
            }

            report.Add($"trees: {jobs.Count} stand-in masses from {jobs.Select(j => j.src + j.iid).Distinct().Count()} instances");

            // ground under a point: temporary mesh colliders on every placed model
            var temp = new List<MeshCollider>();
            foreach (Placed p in placed)
                foreach (MeshFilter f in p.go.GetComponentsInChildren<MeshFilter>(true))
                    if (f.sharedMesh != null) temp.Add(f.gameObject.AddComponent<MeshCollider>());
            var tempSet = new HashSet<Collider>(temp);
            Physics.SyncTransforms();

            float Ground(float x, float z, float top, float reference, bool slope)
            {
                var hits = Physics.RaycastAll(new Vector3(x, top + 0.5f, z), Vector3.down, 120f, ~0, QueryTriggerInteraction.Ignore)
                    .Where(h => tempSet.Contains(h.collider) && h.normal.y >= (slope ? 0.1f : 0.3f)).Select(h => h.point.y).ToList();
                if (hits.Count == 0) return reference;
                float g = hits.OrderBy(y => Mathf.Abs(y - reference) + (y <= reference + 0.5f ? 0f : 2f)).First();
                if (slope && reference - g > 1f) return reference - 0.1f;
                return g;
            }

            string Pick(string kind, string src, string iid, string salt)
            {
                string[] cands = null;
                if (kind == "tree" || kind == "small")
                {
                    foreach (var (hint, names) in TreeHints)
                        if (src.Contains(hint)) { cands = names; break; }
                    if (cands == null)
                    {
                        var toks = new HashSet<string>(Regex.Split(iid ?? "", "[ ,]+"));
                        cands = KindModels[kind].Where(nm => models[nm].level_ids != null && models[nm].level_ids.Any(toks.Contains)).ToArray();
                        if (cands.Length == 0) cands = KindModels[kind];
                    }

                    if (kind == "small")
                    {
                        cands = cands.Where(nm => models[nm].height_m < 13.5f).ToArray();
                        if (cands.Length == 0) cands = KindModels["small"];
                    }
                }
                else if (kind == "shrub" && (src.Contains("Viaduct") || src.Contains("Embankment") || src.Contains("Bush")))
                    cands = new[] { "Shrub_A", "Shrub_B" };
                else cands = KindModels[kind];
                return cands[(int)(H(src, iid, salt) * cands.Length) % cands.Length];
            }

            // 2. the plan
            var plan = new List<Plant>();
            var summary = new SortedDictionary<string, int>();
            foreach (WorldMass m in jobs)
            {
                string kind = Kind(m);
                summary[$"{m.src}:{kind}"] = summary.TryGetValue($"{m.src}:{kind}", out int c0) ? c0 + 1 : 1;
                string salt0 = $"{Mathf.Round(m.lo.x)},{Mathf.Round(m.lo.z)}";
                string name0 = Pick(kind, m.src, m.iid, salt0);
                CatModel mod = models[name0];
                float cw = mod.crown_width_m;
                if (kind == "ivy")
                {
                    foreach (L1ArtFoliage.Cell pt in Thin(m.cells, 2.6f))
                    {
                        var near = m.cells.Where(f => (f.c - pt.c).magnitude < 2f).ToList();
                        Vector2 nxz = Vector2.zero;
                        foreach (var f in near) nxz += new Vector2(f.n.x, f.n.z) * f.a;
                        if (nxz.magnitude < 1e-4f) nxz = new Vector2(0f, -1f);
                        nxz.Normalize();
                        float foot = near.Min(f => f.y0), top = near.Max(f => f.y1);
                        // the patch faces -z: turn it to face out along n (assemble.py: Blender rotation atan2(n.x, -n.y))
                        float yaw = -Mathf.Atan2(nxz.x, -nxz.y) * Mathf.Rad2Deg;
                        if (m.src.Contains("Viaduct_Ivy"))
                        {
                            plan.Add(new Plant { name = "Ivy_Hanging", pos = new Vector3(pt.c.x, top - 0.3f, pt.c.z), yaw = yaw, scale = new Vector3(0.85f, 1f, 1f), farBank = m.farBank, iid = m.iid, src = m.src });
                            continue;
                        }

                        float sz = Mathf.Clamp((top - foot) / mod.height_m, 0.5f, 1.4f);
                        plan.Add(new Plant { name = name0, pos = new Vector3(pt.c.x, foot, pt.c.z), yaw = yaw, scale = new Vector3(1f, sz, 1f), farBank = m.farBank, iid = m.iid, src = m.src });
                    }

                    continue;
                }

                if (kind == "hedge")
                {
                    bool alongX = m.hi.x - m.lo.x >= m.hi.z - m.lo.z;
                    float length = alongX ? m.hi.x - m.lo.x : m.hi.z - m.lo.z;
                    int count = Mathf.Max(1, Mathf.RoundToInt(length / 3f));
                    float sx = length / (3f * count);
                    float cx = (m.lo.x + m.hi.x) * 0.5f, cz = (m.lo.z + m.hi.z) * 0.5f;
                    float g = Ground(cx, cz, m.hi.y, m.lo.y, false);
                    float sz = Mathf.Clamp((m.hi.y - g) / mod.height_m, 0.4f, 1.3f);
                    for (int k = 0; k < count; k++)
                    {
                        float t = (alongX ? m.lo.x : m.lo.z) + (k + 0.5f) * length / count;
                        Vector3 p = alongX ? new Vector3(t, g, cz) : new Vector3(cx, g, t);
                        plan.Add(new Plant { name = name0, pos = p, yaw = alongX ? 0f : -90f, scale = new Vector3(sx, sz, 1f), farBank = m.farBank, iid = m.iid, src = m.src });
                    }

                    continue;
                }

                float span = Mathf.Max(m.hi.x - m.lo.x, m.hi.z - m.lo.z);
                bool scatter = ScatterSrc.Any(m.src.Contains);
                bool single = m.bark && !scatter;
                var pts = new List<Vector3>();
                if ((kind == "tree" || kind == "small") && (single || span <= Mathf.Max((scatter ? 0.8f : 1.25f) * cw, 4f)))
                {
                    Vector2 c = m.hasBase ? m.barkBase : new Vector2((m.lo.x + m.hi.x) * 0.5f, (m.lo.z + m.hi.z) * 0.5f);
                    pts.Add(new Vector3(c.x, m.hi.y, c.y));
                }
                else
                {
                    float spacing = Mathf.Max(1.4f, cw * (m.src.Contains("GapTrees") ? 0.4f : kind == "tree" || kind == "small" ? 0.65f : 0.9f));
                    foreach (L1ArtFoliage.Cell pt in Thin(m.cells.Where(f => f.up).ToList(), spacing))
                    {
                        float top = m.cells.Where(f => new Vector2(f.c.x - pt.c.x, f.c.z - pt.c.z).magnitude < spacing).Select(f => f.c.y).DefaultIfEmpty(pt.c.y).Max();
                        pts.Add(new Vector3(pt.c.x, Mathf.Max(top, pt.c.y), pt.c.z));
                    }
                }

                bool cover = CoverOnly.Any(m.src.Contains);
                for (int k = 0; k < pts.Count; k++)
                {
                    Vector3 c = pts[k];
                    string name = k == 0 ? name0 : Pick(kind, m.src, m.iid, $"{Mathf.Round(c.x)},{Mathf.Round(c.z)}");
                    CatModel md = models[name];
                    float baseY = cover ? m.cells.Where(f => new Vector2(f.c.x - c.x, f.c.z - c.z).magnitude < 2.5f).Select(f => f.c.y).DefaultIfEmpty(c.y).Min() : m.lo.y;
                    baseY = Mathf.Min(baseY, c.y);
                    float g = Ground(c.x, c.z, c.y, baseY, cover);
                    float hgt = c.y - g;
                    float s = hgt > 0.3f ? Mathf.Clamp(hgt / md.height_m, 0.55f, 1.35f) : 1f;
                    plan.Add(new Plant { name = name, pos = new Vector3(c.x, g, c.z), yaw = H(m.src, k, c.x) * 360f, scale = Vector3.one * s, farBank = m.farBank, iid = m.iid, src = m.src });
                }
            }

            foreach (MeshCollider t in temp) UnityEngine.Object.DestroyImmediate(t);
            foreach (var s in summary) report.Add($"trees: {s.Key} masses {s.Value}");

            // 3. the library models
            Transform group = LevelKit.Group(TreeZone, root);
            var counts = new SortedDictionary<string, int>();
            var dummyColoured = new SortedSet<string>();
            for (int k = 0; k < plan.Count; k++)
            {
                Plant p = plan[k];
                bool far = Vector2.Distance(new Vector2(p.pos.x, p.pos.z), BlockCentre) > NearM;
                string model = "SM_L1_Trees_" + p.name + (far ? "_Far" : "");
                var prefab = AssetDatabase.LoadAssetAtPath<GameObject>($"{ArtFolder}/{TreeBatch}/{model}.fbx");
                if (prefab == null) { problems.Add($"trees: no model {model}"); continue; }
                var go = (GameObject)PrefabUtility.InstantiatePrefab(prefab, group);
                go.name = $"{model}|{p.iid}|{k}";
                go.transform.SetLocalPositionAndRotation(p.pos, Quaternion.Euler(0f, p.yaw, 0f));
                go.transform.localScale = p.scale;
                Dress(go, 0, swaps, dummyColoured, problems, report);
                if (far)
                    foreach (Renderer r in go.GetComponentsInChildren<Renderer>(true))
                        r.shadowCastingMode = ShadowCastingMode.Off;
                if (p.farBank) farBank.Add(go);
                counts[model] = counts.TryGetValue(model, out int c) ? c + 1 : 1;
            }

            report.Add($"trees: {plan.Count} library instances: " + string.Join(", ", counts.Select(c => $"{c.Key.Replace("SM_L1_Trees_", "")} {c.Value}")));
        }

        // assemble.py _thin: in grid order, keep a point when every kept one is at least spacing away (plan distance).
        static List<L1ArtFoliage.Cell> Thin(List<L1ArtFoliage.Cell> pts, float spacing)
        {
            var keep = new List<L1ArtFoliage.Cell>();
            foreach (var p in pts.OrderBy(q => Mathf.Round(q.c.x / spacing)).ThenBy(q => Mathf.Round(q.c.z / spacing)).ThenBy(q => -q.c.y).ThenBy(q => q.c.x).ThenBy(q => q.c.z))
                if (keep.All(k => new Vector2(p.c.x - k.c.x, p.c.z - k.c.z).magnitude >= spacing)) keep.Add(p);
            return keep;
        }
    }
}
