using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Reflection;
using DryRun.Level;
using DryRun.Player;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using Debug = UnityEngine.Debug;
using Object = UnityEngine.Object;

namespace DryRun.EditorTools
{
    // The L1 lighting pass: baked bounce light for the whole level by day and by night, on top of the real-time lights.
    //
    // Adaptive probe volumes, one lighting scenario per state (Day, Night), not lightmaps: the level is built by code from
    // FBX whose UV sets were not made for lightmaps (no second UV channel, overlapping box-projected UVs), and a lightmap
    // set per state would double the data and need a lightmap swap at every state change; the probes need no UVs, take
    // the state as a scenario (PhaseLighting selects it at load, L1ArtLighting on F2), and light moving things the same as
    // static ones. Lights stay real-time for their direct light and shadows (Mixed, Baked Indirect): the bake adds only
    // what bounces. Emissive surfaces (lit windows, lamp diffusers, display strips) are baked emitters.
    //
    // Leaks: the probes are split by rendering layer (APV rendering-layer masks): every renderer inside the jeweller is on
    // the Interior layer, everything else on the Exterior layer; a probe takes the layer of what it sees, and a renderer
    // reads only probes of its own layer, so the street's sky light cannot reach the cellar through a 0.3 m wall and the
    // showroom's lamps cannot reach the pavement through one. Interior lamps light only Interior renderers (light layers);
    // the window displays and the street lamps light both, as they shine through glass.
    //
    // Dry Run > L1 Art > Bake Lighting, or -executeMethod DryRun.EditorTools.L1Lighting.Bake; Rebuild L1 runs it after the
    // art import (DRYRUN_L1_NO_BAKE=1 skips it and says so). The baked data is generated (Lighting/Generated, not in git),
    // like the scene it belongs to.
    public static class L1Lighting
    {
        public const string BakingSetPath = LightingPass.Generated + "/L1 APV.asset";
        const string SettingsPath = LightingPass.Generated + "/L1.lighting";
        public const string ReportPath = "Builds/L1/lighting.txt";

        // Rendering layers (TagManager names "Light Layer 1" and "Light Layer 2"): bit 0 stays on everything, so every
        // light whose mask is the default still lights everything.
        public const uint InteriorLayer = 1u << 1, ExteriorLayer = 1u << 2;

        public const float MinProbeDistance = 0.5f;     // 0.5 m inside the jeweller, 1.5 m and up outside
        const string OptionsProfilePath = LightingPass.Folder + "/Profiles/VP_L1_Probes.asset";

        [MenuItem("Dry Run/L1 Art/Bake Lighting")]
        public static void Bake()
        {
            var watch = Stopwatch.StartNew();
            var report = new List<string>();
            var problems = new List<string>();
            var scene = EditorSceneManager.OpenScene(L1Builder.ScenePath, OpenSceneMode.Single);
            try
            {
                Run(scene, report, problems);
            }
            catch (Exception e)
            {
                problems.Add("L1 lighting bake failed: " + e);
            }

            report.Add($"total {watch.Elapsed.TotalSeconds:0} s");
            report.AddRange(problems.Select(p => "PROBLEM " + p));
            Directory.CreateDirectory(Path.GetDirectoryName(ReportPath));
            File.WriteAllLines(ReportPath, report);
            Debug.Log($"[DryRun] L1 lighting: {watch.Elapsed.TotalSeconds:0} s, {problems.Count} problems ({ReportPath})");
            if (problems.Count > 0) throw new InvalidOperationException("L1 lighting problems:\n" + string.Join("\n", problems));
        }

        public static void Run(UnityEngine.SceneManagement.Scene scene, List<string> report, List<string> problems)
        {
            Transform level = GameObject.Find("Level").transform;
            L1ArtLighting art = Object.FindAnyObjectByType<L1ArtLighting>(FindObjectsInactive.Include);
            PhaseLighting phase = level.GetComponentInChildren<PhaseLighting>(true);
            if (art == null) { problems.Add("No L1_Art: run the art import first"); return; }

            Prepare(level, art, phase, report);
            var watch = Stopwatch.StartNew();
            BakeProbes(scene, art, report, problems);
            report.Add($"probes: both scenarios in {watch.Elapsed.TotalSeconds:0} s");
            if (problems.Count > 0) return;

            // The rooms' and the street's reflection probes, after the probes: they see the bounce light too.
            watch.Restart();
            L1ArtImport.Probes(art, report, problems);
            report.Add($"reflection probes: {art.probes.Length} per state in {watch.Elapsed.TotalSeconds:0} s");

            L1ArtImport.SetState(art, false);
            art.mode = L1ArtLighting.Mode.FollowPhase;
            EditorUtility.SetDirty(art);
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            AssetDatabase.SaveAssets();

            long bytes = Directory.GetFiles(LightingPass.Generated, "L1 APV*", SearchOption.AllDirectories).Where(f => !f.EndsWith(".meta"))
                .Concat(Directory.GetDirectories(LightingPass.Generated, "L1*").SelectMany(d => Directory.GetFiles(d, "*", SearchOption.AllDirectories)))
                .Where(f => !f.EndsWith(".meta")).Distinct().Sum(f => new FileInfo(f).Length);
            long probeBytes = Directory.GetFiles(L1ArtImport.MaterialFolder + "/Probes", "*.exr").Sum(f => new FileInfo(f).Length);
            report.Add($"data: probe volumes {bytes / 1048576.0:0.0} MB, reflection probes {probeBytes / 1048576.0:0.0} MB (generated, not in git)");
        }

        // Every light of the level with its state lists, type, intensity, range, shadows and layer (Builds/L1/lights.txt).
        public static void DumpLights()
        {
            EditorSceneManager.OpenScene(L1Builder.ScenePath, OpenSceneMode.Single);
            L1ArtLighting art = Object.FindAnyObjectByType<L1ArtLighting>(FindObjectsInactive.Include);
            Transform level = GameObject.Find("Level").transform;
            PhaseLighting phase = level.GetComponentInChildren<PhaseLighting>(true);
            Bounds inside = InsideBounds(art);
            var lines = new List<string>();
            foreach (Light l in level.GetComponentsInChildren<Light>(true).Concat(art.GetComponentsInChildren<Light>(true)))
            {
                string list = art.dayLights.Contains(l) ? "day" : art.nightLights.Contains(l) ? "night" : art.allDayLights.Contains(l) ? "always"
                    : phase.nightOnly.Contains(l) ? "phase-night" : phase.dayOnly.Contains(l) ? "phase-day" : art.replacedGreyboxLights.Contains(l) ? "replaced" : "-";
                Vector3 p = l.transform.position;
                lines.Add(FormattableString.Invariant($"{list};{(inside.Contains(p) ? "in" : "out")};{l.type};{l.intensity:0.00};{l.range:0.0};{l.shadows};{l.renderingLayerMask};{l.lightmapBakeType};({p.x:0.0},{p.y:0.0},{p.z:0.0});{PathOf(l.transform)}"));
            }

            Directory.CreateDirectory("Builds/L1");
            File.WriteAllLines("Builds/L1/lights.txt", lines.OrderBy(x => x));
        }

        static string PathOf(Transform t) => t.parent == null ? t.name : PathOf(t.parent) + "/" + t.name;

        // ---------------------------------------------------------------- set-up

        static void Prepare(Transform level, L1ArtLighting art, PhaseLighting phase, List<string> report)
        {
            Bounds inside = InsideBounds(art);
            Transform artRoot = art.transform;
            var attached = new HashSet<GameObject>(art.attached.Where(g => g != null));
            int contributing = 0, interior = 0;
            foreach (Renderer r in level.GetComponentsInChildren<Renderer>(true).Concat(artRoot.GetComponentsInChildren<Renderer>(true)))
            {
                if (r is ParticleSystemRenderer || r.GetComponent<ReflectionProbe>() != null) continue;
                bool isInterior = IsInterior(r, artRoot, inside);
                r.renderingLayerMask = 1u | (isInterior ? InteriorLayer : ExteriorLayer);
                if (isInterior) interior++;
                if (r is MeshRenderer mr) mr.receiveGI = ReceiveGI.LightProbes;
                GameObject go = r.gameObject;
                StaticEditorFlags flags = GameObjectUtility.GetStaticEditorFlags(go) & ~StaticEditorFlags.ContributeGI;
                if (Contributes(r, level, artRoot, attached))
                {
                    flags |= StaticEditorFlags.ContributeGI;
                    contributing++;
                    foreach (Material m in r.sharedMaterials)
                        if (m != null && m.IsKeywordEnabled("_EMISSION")) m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.BakedEmissive;
                }

                GameObjectUtility.SetStaticEditorFlags(go, flags);
            }

            // The night materials of swapped renderers are not on them now: flag their emitters too.
            foreach (L1ArtLighting.Swap s in art.swaps)
                foreach (Material m in (s.day ?? new Material[0]).Concat(s.night ?? new Material[0]))
                    if (m != null && m.IsKeywordEnabled("_EMISSION")) m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.BakedEmissive;

            report.Add($"renderers: {contributing} contribute to the bake, {interior} on the Interior layer");
            WindowSky(level, art, report);

            // The phase's lights bake their bounce (Mixed); the rest (alarm strobes, torches, LEDs) stay real-time only.
            var baked = new HashSet<Light>();
            void Add(IEnumerable<Light> lights) { foreach (Light l in lights ?? Enumerable.Empty<Light>()) if (l != null) baked.Add(l); }
            Add(art.nightLights); Add(art.dayLights); Add(art.allDayLights);
            if (art.sun != null) baked.Add(art.sun);
            if (phase != null) { Add(phase.nightOnly); Add(phase.dayOnly); if (phase.sun != null) baked.Add(phase.sun); }
            foreach (Light l in art.replacedGreyboxLights) if (l != null) baked.Remove(l);
            int mixed = 0, interiorLights = 0, outsideOnly = 0, shadowed = 0;
            var shadowLights = new List<Light>();
            var sky = new HashSet<Light>(art.windowSky.Where(l => l != null));
            foreach (Light l in level.GetComponentsInChildren<Light>(true).Concat(artRoot.GetComponentsInChildren<Light>(true)))
            {
                if (sky.Contains(l)) continue;     // WindowSky set them up: baked only, Interior layer
                l.lightmapBakeType = baked.Contains(l) ? LightmapBakeType.Mixed : LightmapBakeType.Realtime;
                if (baked.Contains(l)) mixed++;
                // Inside lamps light the inside only, so none reaches the pavement through a wall. Outside lamps without
                // shadows light the outside only (nothing stops them at a wall); with shadows, and the window displays,
                // they light both, as they shine through glass.
                bool through = l.name.Contains("Display") || l.name.Contains("Window") || l.name.Contains("Shopfront") || l.name.Contains("Spill") ||
                               System.Text.RegularExpressions.Regex.IsMatch(l.name, @"^O\d\d\b");
                bool lampInside = l.type != LightType.Directional && inside.Contains(l.transform.position) && !through;
                bool openOutside = l.type != LightType.Directional && !lampInside && !through && l.shadows == LightShadows.None;
                l.renderingLayerMask = lampInside ? (int)InteriorLayer : openOutside ? (int)ExteriorLayer : -1;
                if (lampInside) interiorLights++;
                if (openOutside) outsideOnly++;

                // The rooms' ceiling fittings cast soft shadows (case feet, sills, the island under its downlights: the
                // contact shading the flat look lacked); small LEDs, signs and lamps in cases do not.
                if (lampInside && !CeilingFitting.IsMatch(l.name)) l.shadows = LightShadows.None;
                if (lampInside && CeilingFitting.IsMatch(l.name))
                {
                    shadowLights.Add(l);
                    l.shadows = LightShadows.Soft;
                    l.shadowStrength = 1f;
                    var data = new SerializedObject(l.GetUniversalAdditionalLightData());
                    SerializedProperty tier = data.FindProperty("m_AdditionalLightsShadowResolutionTier");
                    if (tier != null) { tier.intValue = 0; data.ApplyModifiedPropertiesWithoutUndo(); }     // 512 px: some 60 shadow slices share the 4096 atlas
                    shadowed++;
                }
            }

            art.interiorShadowLights = shadowLights.ToArray();
            art.insideBounds = inside;
            report.Add($"lights: {shadowed} interior ceiling fittings cast soft shadows while the camera is in the jeweller");

            report.Add($"lights: {mixed} mixed (direct real-time, bounce baked), {interiorLights} interior lamps on the Interior layer only, {outsideOnly} unshadowed outside lamps on the Exterior layer only");

            BuildVolumes(level, artRoot, inside);
            InteriorExposure(art, report);
        }

        // Daylight through the showroom's windows. The reference render (Batch41 build.py, day) lights the room through
        // its panes with rectangular "sky" area lights; the bake's sky alone, through the shop window, the canal window
        // and the fanlight, left the room to its downlights. One baked rectangle light per pane of the jeweller's shell
        // that opens the showroom to the outside, 4 cm inside the glass, the pane's size, facing into the room, the
        // reference's sky colour; Baked only (URP renders no area light in real time: the light lives in the Day probe
        // scenario, so it costs nothing at run time), on by day only, so the Night scenario has none. Inside the glass
        // and facing in, it cannot light the pavement: the exterior probes behind it see its back.
        public static float WindowSkyIntensity = 6f;
        const string WindowSkyGroup = "Window Sky";

        static void WindowSky(Transform level, L1ArtLighting art, List<string> report)
        {
            for (int c = art.transform.childCount - 1; c >= 0; c--)
                if (art.transform.GetChild(c).name == WindowSkyGroup) Object.DestroyImmediate(art.transform.GetChild(c).gameObject);
            var rooms = level.GetComponentsInChildren<RoomVolume>(true).Where(v => v.roomName == "Showroom").Select(v => v.bounds).ToList();
            if (rooms.Count == 0) { art.windowSky = new Light[0]; return; }
            Bounds main = rooms.OrderByDescending(b => b.size.x * b.size.z).First();
            Transform jeweller = art.transform.Find("jeweller");
            Transform group = LevelKit.Group(WindowSkyGroup, art.transform);
            var lights = new List<Light>();
            var notes = new List<string>();
            foreach (Renderer r in jeweller != null ? jeweller.GetComponentsInChildren<Renderer>(true) : new Renderer[0])
            {
                if (!r.name.EndsWith("_Pane", StringComparison.Ordinal) && !r.transform.name.Contains("_Pane")) continue;
                if (!r.sharedMaterials.Any(m => m != null && m.name.Contains("Glass"))) continue;
                Bounds b = r.bounds;
                if (!rooms.Any(room => { Bounds e = room; e.Expand(1.0f); return e.Contains(b.center); })) continue;
                bool alongX = b.size.x <= b.size.z;     // the pane's thin axis is its normal
                float thin = Mathf.Min(b.size.x, b.size.z);
                if (thin > 0.05f) { notes.Add($"{r.name} not axis-aligned ({b.size.x:0.00} x {b.size.z:0.00}), no sky light"); continue; }
                Vector3 inward = alongX ? new Vector3(Mathf.Sign(main.center.x - b.center.x), 0f, 0f) : new Vector3(0f, 0f, Mathf.Sign(main.center.z - b.center.z));
                float width = alongX ? b.size.z : b.size.x;
                var l = new GameObject("Window Sky " + r.name.Split('_').FirstOrDefault(s => System.Text.RegularExpressions.Regex.IsMatch(s, @"^O\d\d$"))).AddComponent<Light>();
                l.transform.SetParent(group, false);
                l.transform.position = b.center + inward * 0.04f;
                l.transform.rotation = Quaternion.LookRotation(inward, Vector3.up);
                l.type = LightType.Rectangle;
                l.areaSize = new Vector2(width, b.size.y);
                l.color = new Color(0.86f, 0.89f, 0.93f);     // #DCE3EC, the reference's panels
                l.intensity = WindowSkyIntensity;
                l.lightmapBakeType = LightmapBakeType.Baked;
                l.shadows = LightShadows.Soft;
                l.renderingLayerMask = (int)InteriorLayer;
                l.enabled = art.IsDay;
                lights.Add(l);
                notes.Add(FormattableString.Invariant($"{l.name}: {width:0.00} x {b.size.y:0.00} m at ({l.transform.position.x:0.00}, {l.transform.position.y:0.00}, {l.transform.position.z:0.00}) facing {inward}"));
            }

            art.windowSky = lights.ToArray();
            EditorUtility.SetDirty(art);
            report.Add(FormattableString.Invariant($"window sky: {lights.Count} baked area lights in the showroom's panes at {WindowSkyIntensity:0.0} (day scenario only)"));
            report.AddRange(notes.Select(n => "  " + n));
        }

        // Exposure per zone. With the bounce baked the inside by day is lit by its windows and its own fittings, and at the
        // street's exposure the staff room and the upper hall burnt out.
        // Post exposure (absolute, as the street's +0.35 by day and +1.1 at night): the showroom by day, the back of house
        // (every other room of the jeweller: white plaster under battens) by day; at night both keep the import's value.
        public static float ShowroomDayExposure = 0.3f, BackDayExposure = -1.0f;

        static void InteriorExposure(L1ArtLighting art, List<string> report)
        {
            if (art.interiorVolume == null) return;
            VolumeProfile night = art.interiorNightProfile != null ? art.interiorNightProfile : art.interiorVolume.sharedProfile;
            art.interiorNightProfile = night;
            art.interiorDayProfile = ExposureProfile("VP_L1_InteriorDay", ShowroomDayExposure);
            art.interiorVolume.blendDistance = 0.6f;

            // The back of house: one volume over its rooms' boxes (a box collider per room volume), above the jeweller's.
            Transform root = art.interiorVolume.transform.parent;
            Transform old = root.Find("BackOfHouseVolume");
            if (old != null) Object.DestroyImmediate(old.gameObject);
            var go = new GameObject("BackOfHouseVolume") { layer = art.interiorVolume.gameObject.layer };
            go.transform.SetParent(root, false);
            Transform level = GameObject.Find("Level").transform;
            L1Layout layout = level.GetComponentInChildren<L1Layout>(true);
            int boxes = 0;
            foreach (RoomVolume v in level.GetComponentsInChildren<RoomVolume>(true))
            {
                if (v.roomName == "Showroom" || layout != null && Array.IndexOf(layout.outsideAreas, v.roomName) >= 0) continue;
                var box = go.AddComponent<BoxCollider>();
                box.isTrigger = true;
                box.center = v.bounds.center;
                box.size = v.bounds.size;
                boxes++;
            }

            var volume = go.AddComponent<Volume>();
            volume.isGlobal = false;
            volume.priority = 6f;
            volume.blendDistance = 0.6f;
            art.exposureZones = new[]
            {
                new L1ArtLighting.Zone { volume = volume, day = ExposureProfile("VP_L1_BackDay", BackDayExposure), night = night },
            };
            EditorUtility.SetDirty(art);
            report.Add(FormattableString.Invariant($"exposure: street +0.35 by day, +1.1 at night; showroom {ShowroomDayExposure:+0.00;-0.00} by day, back of house ({boxes} room boxes) {BackDayExposure:+0.00;-0.00} by day, both {L1ArtImport.InteriorNightExposure:+0.00;-0.00} at night; 0.6 m blend at the doors"));
        }

        static VolumeProfile ExposureProfile(string name, float exposure)
        {
            string path = LightingPass.Folder + "/Profiles/" + name + ".asset";
            var profile = AssetDatabase.LoadAssetAtPath<VolumeProfile>(path);
            if (profile == null)
            {
                profile = ScriptableObject.CreateInstance<VolumeProfile>();
                AssetDatabase.CreateAsset(profile, path);
            }

            if (!profile.TryGet(out ColorAdjustments adjust))
            {
                adjust = profile.Add<ColorAdjustments>(true);
                AssetDatabase.AddObjectToAsset(adjust, profile);
            }

            adjust.postExposure.Override(exposure);
            EditorUtility.SetDirty(adjust);
            EditorUtility.SetDirty(profile);
            return profile;
        }

        static readonly System.Text.RegularExpressions.Regex CeilingFitting =
            new System.Text.RegularExpressions.Regex("Downlight|Batten|Pendant|BareBulb");

        static Bounds InsideBounds(L1ArtLighting art)
        {
            var box = art.interiorVolume != null ? art.interiorVolume.GetComponent<BoxCollider>() : null;
            if (box == null) return new Bounds(Vector3.zero, Vector3.zero);
            return new Bounds(box.transform.TransformPoint(box.center), Vector3.Scale(box.size, box.transform.lossyScale));
        }

        static readonly string[] InteriorZones = { "showroom", "back", "upper" };

        static bool IsInterior(Renderer r, Transform artRoot, Bounds inside)
        {
            Transform t = r.transform;
            while (t != null && t.parent != artRoot) t = t.parent;
            if (t != null && Array.IndexOf(InteriorZones, t.name) >= 0) return true;
            if (r.name.Contains("_Int_") || r.transform.parent != null && r.transform.parent.name.Contains("_Int_")) return true;
            for (Transform p = r.transform; p != null; p = p.parent) if (p.name.Contains("_Int_")) return true;
            if (t != null && t.name == "jeweller") return false;     // the jeweller's outer shell, glass and shopfronts
            // Grey-box pieces, devices and kit doors: by where they stand.
            Bounds b = r.bounds;
            Bounds shrunk = new Bounds(inside.center, inside.size - Vector3.one * 0.2f);
            return shrunk.Contains(b.center);
        }

        static readonly string[] SkippedZones = { "farbank-south", "farbank-west", "backdrop", "surroundings" };

        static bool Contributes(Renderer r, Transform level, Transform artRoot, HashSet<GameObject> attached)
        {
            if (!r.enabled) return false;     // inactive objects (the night-only emitters by day) keep the flag for the other state
            if (!(r is MeshRenderer)) return false;
            if (r.gameObject.layer == PlayerFactory.PlayerLayer) return false;
            for (Transform p = r.transform; p != null; p = p.parent)
            {
                if (attached.Contains(p.gameObject)) return false;
                if (p.parent == artRoot && Array.IndexOf(SkippedZones, p.name) >= 0) return false;
                if (p.parent == level && (p.name == "Doors" || p.name == "Day" || p.name == "Security" || p.name == "Traversals")) return false;
                if (p.GetComponent<LODGroup>() != null && !InLod0(p.GetComponent<LODGroup>(), r)) return false;
            }

            // Glass and leaves would block the light in the bake (the probe bake sees them as opaque): left out.
            foreach (Material m in r.sharedMaterials)
                if (m == null || m.renderQueue >= 2450 || m.name.Contains("Glass")) return false;
            return true;
        }

        static bool InLod0(LODGroup group, Renderer r)
        {
            LOD[] lods = group.GetLODs();
            return lods.Length == 0 || Array.IndexOf(lods[0].renderers, r) >= 0 || !lods.Any(l => Array.IndexOf(l.renderers, r) >= 0);
        }

        static void BuildVolumes(Transform level, Transform artRoot, Bounds inside)
        {
            for (int c = artRoot.childCount - 1; c >= 0; c--)     // LevelKit.Group adds a group per call: earlier ones go
                if (artRoot.GetChild(c).name == "Probe Volumes") Object.DestroyImmediate(artRoot.GetChild(c).gameObject);
            Transform group = LevelKit.Group("Probe Volumes", artRoot);

            // Outside: probes where there is geometry, 1.5 m apart at the finest (subdivision level 1 of 0.5 m bricks).
            var global = new GameObject("Probe Volume Global").AddComponent<ProbeVolume>();
            global.transform.SetParent(group, false);
            global.mode = ProbeVolume.Mode.Global;
            global.overridesSubdivLevels = true;
            global.lowestSubdivLevelOverride = 1;
            global.highestSubdivLevelOverride = 3;

            // Inside the jeweller: 0.5 m everywhere, empty space included (a room left to coarse bricks would blend its
            // walls with the street).
            var local = new GameObject("Probe Volume Jeweller").AddComponent<ProbeVolume>();
            local.transform.SetParent(group, false);
            local.transform.position = inside.center;
            local.mode = ProbeVolume.Mode.Local;
            local.size = inside.size + new Vector3(0.6f, 0.6f, 0.6f);
            local.fillEmptySpaces = true;
            local.overridesSubdivLevels = true;
            local.lowestSubdivLevelOverride = 0;
            local.highestSubdivLevelOverride = 0;

            // Sampling options for the whole level: no per-pixel sampling noise (with TAA it reads as grain), leak
            // reduction by validity, a normal bias of a third of the probe spacing.
            var profile = AssetDatabase.LoadAssetAtPath<VolumeProfile>(OptionsProfilePath);
            if (profile == null)
            {
                Directory.CreateDirectory(Path.GetDirectoryName(OptionsProfilePath));
                profile = ScriptableObject.CreateInstance<VolumeProfile>();
                AssetDatabase.CreateAsset(profile, OptionsProfilePath);
            }

            if (!profile.TryGet(out ProbeVolumesOptions options))
            {
                options = profile.Add<ProbeVolumesOptions>(true);
                AssetDatabase.AddObjectToAsset(options, profile);
            }

            options.normalBias.Override(0.2f);
            options.viewBias.Override(0.1f);
            options.samplingNoise.Override(0f);
            options.animateSamplingNoise.Override(false);
            options.leakReductionMode.Override(APVLeakReductionMode.Quality);
            options.minValidDotProductValue.Override(0.1f);
            EditorUtility.SetDirty(options);
            EditorUtility.SetDirty(profile);
            var volume = new GameObject("Probe Options").AddComponent<Volume>();
            volume.transform.SetParent(group, false);
            volume.isGlobal = true;
            volume.priority = 1f;
            volume.sharedProfile = profile;
        }

        // ---------------------------------------------------------------- bake

        static void BakeProbes(UnityEngine.SceneManagement.Scene scene, L1ArtLighting art, List<string> report, List<string> problems)
        {
            Directory.CreateDirectory(LightingPass.Generated);
            var settings = AssetDatabase.LoadAssetAtPath<LightingSettings>(SettingsPath);
            if (settings == null)
            {
                settings = new LightingSettings { name = "L1" };
                AssetDatabase.CreateAsset(settings, SettingsPath);
            }

            settings.bakedGI = true;
            settings.realtimeGI = false;
            settings.lightmapper = LightingSettings.Lightmapper.ProgressiveGPU;
            settings.mixedBakeMode = MixedLightingMode.IndirectOnly;
            settings.ao = false;
            settings.directSampleCount = 64;
            settings.indirectSampleCount = 1024;
            settings.environmentSampleCount = 512;
            settings.maxBounces = 4;
            EditorUtility.SetDirty(settings);
            Lightmapping.lightingSettings = settings;

            foreach (string stale in Directory.GetFiles(LightingPass.Generated, "L1 APV*"))
                if (!stale.EndsWith(".meta")) AssetDatabase.DeleteAsset(stale.Replace('\\', '/'));
            foreach (string stale in Directory.GetDirectories(LightingPass.Generated, "L1 APV*"))
                AssetDatabase.DeleteAsset(stale.Replace('\\', '/'));
            var set = ScriptableObject.CreateInstance<ProbeVolumeBakingSet>();
            set.name = "L1 APV";
            AssetDatabase.CreateAsset(set, BakingSetPath);
            set.minDistanceBetweenProbes = MinProbeDistance;
            set.simplificationLevels = 3;
            set.skyOcclusion = false;
            SetLayers(set);
            set.TryAddScene(AssetDatabase.AssetPathToGUID(scene.path));
            set.TryAddScenario(PhaseLighting.NightScenario);
            set.TryAddScenario(PhaseLighting.DayScenario);
            foreach (string other in new List<string>(set.lightingScenarios))
                if (other != PhaseLighting.NightScenario && other != PhaseLighting.DayScenario) set.RemoveScenario(other);
            EditorUtility.SetDirty(set);
            AssetDatabase.SaveAssets();
            if (!LightingPass.StartProbeSystem()) { problems.Add("L1 lighting: the probe system did not start (no render pipeline)"); return; }
            ProbeReferenceVolume.instance.SetActiveBakingSet(set);
            if (ProbeReferenceVolume.instance.currentBakingSet != set) { problems.Add("L1 lighting: the reference volume did not take the baking set"); return; }
            EditorSceneManager.SaveScene(scene);

            bool async = ShaderUtil.allowAsyncCompilation;
            ShaderUtil.allowAsyncCompilation = false;
            try
            {
                foreach (bool day in new[] { false, true })
                {
                    string scenario = day ? PhaseLighting.DayScenario : PhaseLighting.NightScenario;
                    var watch = Stopwatch.StartNew();
                    L1ArtImport.SetState(art, day);
                    if (!LightingPass.BakeProbes(set, scenario, problems)) return;
                    report.Add($"probes: {scenario} baked in {watch.Elapsed.TotalSeconds:0} s");
                }
            }
            finally
            {
                ShaderUtil.allowAsyncCompilation = async;
            }

            if (!LightingPass.SetScenario(set, PhaseLighting.NightScenario))
                problems.Add("L1 lighting: the probes could not be switched back to Night after the bake");
            EditorUtility.SetDirty(set);
            AssetDatabase.SaveAssets();
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            if (problems.Count == 0) LightingPass.VerifyLoad(set, problems);
            report.Add($"probes: {set.name}, minimum spacing {MinProbeDistance} m, rendering layers Exterior and Interior");
        }

        // The baking set's rendering-layer masks (the inspector's "Rendering Layers" of the set; internal in core 17.4).
        static void SetLayers(ProbeVolumeBakingSet set)
        {
            const BindingFlags any = BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public;
            FieldInfo use = typeof(ProbeVolumeBakingSet).GetField("useRenderingLayers", any);
            FieldInfo masks = typeof(ProbeVolumeBakingSet).GetField("renderingLayerMasks", any);
            if (use == null || masks == null) throw new MissingMemberException("ProbeVolumeBakingSet rendering layer fields not found");
            Type element = masks.FieldType.GetElementType();
            Array array = Array.CreateInstance(element, 2);
            (string name, uint mask)[] rows = { ("Exterior", ExteriorLayer), ("Interior", InteriorLayer) };
            for (int i = 0; i < rows.Length; i++)
            {
                object item = Activator.CreateInstance(element);
                element.GetField("name", any).SetValue(item, rows[i].name);
                element.GetField("mask", any).SetValue(item, (RenderingLayerMask)rows[i].mask);
                array.SetValue(item, i);
            }

            masks.SetValue(set, array);
            use.SetValue(set, true);
        }
    }
}
