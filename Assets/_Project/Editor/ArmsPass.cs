using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using DryRun.Gear;
using DryRun.Heist;
using UnityEditor;
using UnityEngine;

namespace DryRun.EditorTools
{
    // Batch 11, the player's first-person arms (TDD 8e.14), into the gear kit: SK_Player_Arms_A on its material, with the
    // per-tool clips and data of Art/Export/Batch11_FirstPersonArms/metrics.json, as Generated/Gear/SK_Player_Arms_A.prefab
    // (not committed). Called by GearPass.Kit.
    //   Frame: the model is imported without a baked axis conversion. Every action's sockets are sampled and fitted to the
    //          positions metrics.json gives in camera space (the best of the 24 axis rotations plus a translation); the
    //          fit goes on the prefab's Base, and a residual over 2 mm is a build problem (a broken export).
    //   Rest:  round 1 has no clip at the ruled rest transforms; the per-tool table below names the action used and the
    //          ruled transform, and the rigid correction between them is stored. From round 2 the rest clip is
    //          <Tool>_Rest at poses.<Tool>_Rest.rest_transform_unity_cam and the correction is identity.
    //   Stance: poses.<Tool>_Work.stance when present, else the rulings (TDD 8e.14.4).
    //   Limits: the wrist of every pose against joint_limits (else the ruled wrist limits): reported for round 1, a build
    //          problem from round 2.
    public static class ArmsPass
    {
        public const string MetricsPath = "Art/Export/Batch11_FirstPersonArms/metrics.json";
        public const string ModelPath = LevelKit.Root + "/Art/Player/SK_Player_Arms_A.fbx";
        public const string MapPrefix = LevelKit.Root + "/Art/Player/T_Player_Arms_A_";
        public const string PrefabPath = GearPass.KitFolder + "/SK_Player_Arms_A.prefab";
        public const string MaterialPath = GearPass.KitFolder + "/M_Player_Arms_A.mat";
        public const float MaxFitMm = 2f;

        static readonly (ToolId tool, string prefix, string model)[] ToolNames =
        {
            (ToolId.LockPick, "LockPick", "SM_Tool_LockPick_Set"), (ToolId.Crowbar, "Crowbar", "SM_Tool_Crowbar_A"),
            (ToolId.Drill, "Drill", "SM_Tool_Drill_Mag_A"), (ToolId.GlassCutter, "Cutter", "SM_Tool_GlassCutter_A"),
        };

        // Round 1 (docs/art-review/Batch11_FirstPersonArms.md 6 and the integrator's rulings): the action whose hold is
        // nearest the ruling, and where the ruling moves it. Lock pick: the proposal, adopted. Crowbar: the proposal with
        // the bar's top leaned 25 deg away from the camera and 15 deg outward about the grip. Drill: the game's rest.
        // Cutter: the proposal 0.03 m left.
        static string Round1Rest(string prefix) => prefix == "Drill" ? "Drill_Rest" : prefix + "_RestProposed";

        static void Round1Rule(string prefix, ref Vector3 at, ref Vector3 dir, ref Vector3 up)
        {
            if (prefix == "Crowbar")
            {
                Quaternion lean = Quaternion.AngleAxis(-15f, Vector3.forward) * Quaternion.AngleAxis(25f, Vector3.right);
                dir = lean * dir;
                up = lean * up;
            }
            else if (prefix == "Cutter") at += new Vector3(-0.03f, 0f, 0f);
        }

        // The ruled stances (TDD 8e.14.4), used while metrics.json carries none.
        static ArmsStance RuledStance(ToolId tool) => tool switch
        {
            ToolId.LockPick => new ArmsStance { crouched = true, eyeHeight = 0.975f, distance = 0.40f, side = 0f, sideRef = SideRef.None, aim = true },
            ToolId.Crowbar => new ArmsStance { crouched = false, eyeHeight = 1.65f, distance = 0.50f, side = 0.30f, sideRef = SideRef.Hinge, pitch = -30f },
            ToolId.Drill => new ArmsStance { crouched = false, eyeHeight = 1.65f, distance = 0.60f, side = 0.20f, sideRef = SideRef.Capstan, pitch = -20f },
            _ => new ArmsStance { crouched = true, eyeHeight = 0.95f, distance = 0.40f, side = 0f, sideRef = SideRef.None, pitch = -30f },
        };

        // Wrist limits (review change 4) while metrics.json carries no joint_limits.
        const float FlexionLimit = 75f, ExtensionLimit = 65f, DeviationLimit = 35f;

        public static GameObject Build(List<string> problems, List<string> report)
        {
            report.Add("");
            report.Add("Arms pass (batch 11 first-person arms, TDD 8e.14)");
            var asset = AssetDatabase.LoadAssetAtPath<GameObject>(ModelPath);
            if (asset == null || !File.Exists(MetricsPath)) { problems.Add($"Arms pass: no {ModelPath} or {MetricsPath}"); return null; }
            var metrics = (Dictionary<string, object>)DoorRefit.Json.Parse(File.ReadAllText(MetricsPath));
            int round = metrics.TryGetValue("round", out object r) ? (int)(double)r : 0;
            var poses = (Dictionary<string, object>)metrics["poses"];
            Dictionary<string, AnimationClip> clips = AssetDatabase.LoadAllAssetsAtPath(ModelPath).OfType<AnimationClip>()
                .Where(c => !c.name.StartsWith("__preview__", StringComparison.Ordinal)).ToDictionary(c => c.name);
            report.Add($"round {round}; {clips.Count} clips: {string.Join(", ", clips.Keys.OrderBy(k => k))}");

            var root = new GameObject("SK_Player_Arms_A");
            var holder = new GameObject("Base").transform;
            holder.SetParent(root.transform, false);
            var model = (GameObject)PrefabUtility.InstantiatePrefab(asset);
            model.transform.SetParent(holder, false);
            try
            {
                var rig = root.AddComponent<ArmsRig>();
                rig.round = round;
                rig.model = model.GetComponent<Animator>();
                if (rig.model == null) { problems.Add("Arms pass: the model has no Animator (not imported as Generic)"); return null; }
                rig.model.applyRootMotion = false;
                rig.model.cullingMode = AnimatorCullingMode.AlwaysAnimate;
                rig.model.runtimeAnimatorController = null;
                if (clips.TryGetValue("Empty_Rest", out AnimationClip empty) || clips.TryGetValue("Empty", out empty)) rig.empty = empty;

                Fit(rig, model, poses, clips, problems, report);
                Material material = BuildMaterial(problems);
                foreach (SkinnedMeshRenderer smr in model.GetComponentsInChildren<SkinnedMeshRenderer>(true))
                {
                    smr.sharedMaterials = Enumerable.Repeat(material, smr.sharedMaterials.Length).ToArray();
                    smr.updateWhenOffscreen = true;
                    smr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                    smr.receiveShadows = false;
                    smr.quality = SkinQuality.Bone4;
                    report.Add($"{smr.name}: {smr.sharedMesh.triangles.Length / 3} triangles, {smr.bones.Length} bones, {smr.sharedMaterials.Length} slots on {material.name}");
                }

                foreach ((ToolId tool, string prefix, string modelName) in ToolNames)
                    rig.tools.Add(Tool(tool, prefix, modelName, round, metrics, poses, clips, problems, report));
                Limits(round, metrics, poses, problems, report);
                foreach (Transform t in root.GetComponentsInChildren<Transform>(true))
                {
                    t.gameObject.layer = 0;
                    t.gameObject.isStatic = false;
                }

                foreach (Collider c in root.GetComponentsInChildren<Collider>(true)) problems.Add($"Arms pass: collider {c.name} on the arms");
                if (ArmsRig.Find(root.transform, ArmsRig.RightSocket) == null || ArmsRig.Find(root.transform, ArmsRig.LeftSocket) == null)
                    problems.Add("Arms pass: a grip socket bone is missing");
                if (!rig.Complete) problems.Add("Arms pass: a tool has no rest or work clip; the held view will show it without hands");
                GameObject prefab = PrefabUtility.SaveAsPrefabAsset(root, PrefabPath);
                if (prefab == null) problems.Add($"Arms pass: could not save {PrefabPath}");
                else report.Add($"prefab {PrefabPath}");
                return prefab;
            }
            finally
            {
                UnityEngine.Object.DestroyImmediate(root);
            }
        }

        // The model frame: sample every action, fit its sockets to metrics.json's camera-space positions.
        static void Fit(ArmsRig rig, GameObject model, Dictionary<string, object> poses, Dictionary<string, AnimationClip> clips, List<string> problems, List<string> report)
        {
            Transform holder = model.transform.parent;
            var from = new List<Vector3>();
            var to = new List<Vector3>();
            foreach (KeyValuePair<string, object> pose in poses)
            {
                if (!clips.TryGetValue(pose.Key, out AnimationClip clip)) continue;
                var sockets = Dict(pose.Value, "sockets");
                if (sockets == null) continue;
                clip.SampleAnimation(model, 0f);
                foreach ((string side, string bone) in new[] { ("_R", ArmsRig.RightSocket), ("_L", ArmsRig.LeftSocket) })
                {
                    Transform s = ArmsRig.Find(model.transform, bone);
                    var data = Dict(sockets, side);
                    if (s == null || data == null) continue;
                    from.Add(holder.InverseTransformPoint(s.position));
                    to.Add(V(data["position_unity_cam"]));
                }
            }

            if (from.Count < 3) { problems.Add("Arms pass: fewer than 3 sockets to fit the model's frame"); return; }
            Vector3 cf = Mean(from), ct = Mean(to);
            float best = float.MaxValue;
            Quaternion bestRotation = Quaternion.identity;
            foreach (Quaternion q in AxisRotations())
            {
                float sum = 0f;
                for (int i = 0; i < from.Count; i++) sum += (q * (from[i] - cf) + ct - to[i]).sqrMagnitude;
                if (sum < best) { best = sum; bestRotation = q; }
            }

            holder.localRotation = bestRotation;
            holder.localPosition = ct - bestRotation * cf;
            rig.calibrationMm = Mathf.Sqrt(best / from.Count) * 1000f;
            report.Add(string.Format(CultureInfo.InvariantCulture, "frame: rotation {0}, offset {1:F4}, socket RMS {2:F2} mm over {3} sockets",
                bestRotation.eulerAngles, holder.localPosition, rig.calibrationMm, from.Count));
            if (rig.calibrationMm > MaxFitMm) problems.Add($"Arms pass: the sockets fit metrics.json to {rig.calibrationMm:F1} mm RMS (limit {MaxFitMm} mm): axes, units or bind space changed");
            if (rig.empty != null) rig.empty.SampleAnimation(model, 0f);
        }

        static ArmsTool Tool(ToolId id, string prefix, string modelName, int round, Dictionary<string, object> metrics, Dictionary<string, object> poses,
            Dictionary<string, AnimationClip> clips, List<string> problems, List<string> report)
        {
            var t = new ArmsTool { tool = id };
            t.restAction = round <= 1 ? Round1Rest(prefix) : prefix + "_Rest";
            t.workAction = prefix + "_Work";
            AnimationClip Clip(string name) => clips.TryGetValue(name, out AnimationClip c) ? c : null;
            t.rest = Clip(t.restAction);
            t.work = Clip(t.workAction);
            t.restIdle = Clip(prefix + "_Rest_Idle");
            t.equip = Clip(prefix + "_Equip");
            t.unequip = Clip(prefix + "_Unequip");
            t.toWork = Clip(prefix + "_RestToWork");
            t.toRest = Clip(prefix + "_WorkToRest");
            t.workLoop = Clip(prefix + "_Work_Loop");
            t.workProgress = Clip(prefix + "_Work_Progress");
            if (t.rest == null) problems.Add($"Arms pass: no rest clip {t.restAction}");
            if (t.work == null) problems.Add($"Arms pass: no work clip {t.workAction}");

            // The transforms the rest clip was solved at, and the ruled ones.
            Dictionary<string, object> solved = Dict(Dict(poses, t.restAction), "rest_transform_unity_cam");
            if (solved == null && round <= 1)
                solved = Dict(metrics, t.restAction.EndsWith("Proposed", StringComparison.Ordinal) ? "proposed_rest_transforms_unity_cam" : "game_rest_transforms_unity_cam");
            var items = new List<ArmsItemRest>();
            for (int i = 0; solved != null && solved.ContainsKey($"{modelName}[{i}]"); i++)
            {
                var d = (Dictionary<string, object>)solved[$"{modelName}[{i}]"];
                items.Add(new ArmsItemRest { at = V(d["at"]), dir = V(d["dir"]).normalized, up = V(d["up"]).normalized });
            }

            if (items.Count == 0) { problems.Add($"Arms pass: no rest transform for {modelName} ({t.restAction})"); return t; }
            ArmsItemRest s0 = items[0];
            ArmsItemRest[] ruled = items.ToArray();
            if (round <= 1)
            {
                Vector3 at = s0.at, dir = s0.dir, up = s0.up;
                Round1Rule(prefix, ref at, ref dir, ref up);
                Quaternion rs = Quaternion.LookRotation(s0.dir, s0.up), rt = Quaternion.LookRotation(dir, up);
                t.restRotation = rt * Quaternion.Inverse(rs);
                t.restOffset = at - t.restRotation * s0.at;
                for (int i = 0; i < ruled.Length; i++)
                    ruled[i] = new ArmsItemRest { at = t.restRotation * items[i].at + t.restOffset, dir = t.restRotation * items[i].dir, up = t.restRotation * items[i].up };
            }

            t.items = ruled;
            var stance = Dict(Dict(poses, t.workAction), "stance");
            t.stance = stance != null ? Stance(stance, RuledStance(id)) : RuledStance(id);
            report.Add(string.Format(CultureInfo.InvariantCulture,
                "{0}: rest {1} (correction {2:F1} deg, {3:F3} m), work {4}; idle {5}, equip {6}, loop {7}, progress {8}; stance {9} eye {10:F3} off {11:F2} side {12:F2} {13} pitch {14}",
                prefix, t.restAction, Quaternion.Angle(Quaternion.identity, t.restRotation), t.restOffset.magnitude, t.workAction,
                t.restIdle != null, t.equip != null, t.workLoop != null, t.workProgress != null, stance != null ? "metrics" : "ruled",
                t.stance.eyeHeight, t.stance.distance, t.stance.side, t.stance.sideRef, t.stance.aim ? "aim" : t.stance.pitch.ToString("F0", CultureInfo.InvariantCulture)));
            return t;
        }

        static ArmsStance Stance(Dictionary<string, object> d, ArmsStance fallback)
        {
            float F(string key, float def) => d.TryGetValue(key, out object v) && v is double x ? (float)x : def;
            ArmsStance s = fallback;
            if (d.TryGetValue("posture", out object p) && p is string posture) s.crouched = posture == "crouched";
            s.eyeHeight = F("eye_height_m", s.eyeHeight);
            s.distance = F("distance_m", s.distance);
            s.side = F("side_m", s.side);
            if (d.TryGetValue("side_ref", out object sr) && sr is string side)
                s.sideRef = side == "hinge" ? SideRef.Hinge : side == "capstan" ? SideRef.Capstan : SideRef.None;
            if (d.ContainsKey("pitch_deg"))
            {
                s.aim = !(d["pitch_deg"] is double);
                s.pitch = s.aim ? 0f : (float)(double)d["pitch_deg"];
            }

            return s;
        }

        static void Limits(int round, Dictionary<string, object> metrics, Dictionary<string, object> poses, List<string> problems, List<string> report)
        {
            float flex = FlexionLimit, ext = ExtensionLimit, dev = DeviationLimit;
            var limits = Dict(Dict(metrics, "joint_limits"), "wrist");
            if (limits != null)
            {
                if (limits.TryGetValue("flexion", out object f) && f is double fd) flex = (float)fd;
                if (limits.TryGetValue("extension", out object e) && e is double ed) ext = (float)ed;
                if (limits.TryGetValue("ulnar", out object u) && u is double ud) dev = (float)ud;
            }

            var breaches = new List<string>();
            foreach (KeyValuePair<string, object> pose in poses)
            {
                var hands = Dict(pose.Value, "hands");
                if (hands == null) continue;
                foreach (KeyValuePair<string, object> hand in hands)
                {
                    if (!(hand.Value is Dictionary<string, object> h)) continue;
                    float fl = h.TryGetValue("wrist_flexion_deg", out object a) && a is double ad ? (float)ad : 0f;
                    float dv = h.TryGetValue("wrist_deviation_deg", out object b) && b is double bd ? (float)bd : 0f;
                    if (fl > flex || -fl > ext || Mathf.Abs(dv) > dev)
                        breaches.Add(string.Format(CultureInfo.InvariantCulture, "{0}{1} flexion {2:F1} deviation {3:F1}", pose.Key, hand.Key, fl, dv));
                }
            }

            report.Add(string.Format(CultureInfo.InvariantCulture, "wrist limits flexion {0} extension {1} deviation {2}: {3} breaches{4}", flex, ext, dev, breaches.Count,
                breaches.Count > 0 ? ": " + string.Join("; ", breaches) : ""));
            if (round >= 2)
                foreach (string b in breaches) problems.Add("Arms pass: wrist outside the joint limits: " + b);
        }

        // URP Lit on the batch's four maps (TDD 8e.14.4): _MS is URP's metallic map (R metallic, A smoothness).
        static Material BuildMaterial(List<string> problems)
        {
            Texture2D Map(string suffix)
            {
                var tex = AssetDatabase.LoadAssetAtPath<Texture2D>(MapPrefix + suffix + ".png");
                if (tex == null) problems.Add($"Arms pass: no map {MapPrefix}{suffix}.png");
                return tex;
            }

            var material = AssetDatabase.LoadAssetAtPath<Material>(MaterialPath);
            if (material == null)
            {
                material = new Material(Shader.Find(MaterialLibrary.LitShader));
                AssetDatabase.CreateAsset(material, MaterialPath);
            }

            material.shader = Shader.Find(MaterialLibrary.LitShader);
            material.name = "M_Player_Arms_A";
            material.SetTexture("_BaseMap", Map("BC"));
            material.SetColor("_BaseColor", Color.white);
            material.SetTexture("_BumpMap", Map("N"));
            material.SetFloat("_BumpScale", 1f);
            material.SetTexture("_MetallicGlossMap", Map("MS"));
            material.SetFloat("_Metallic", 0f);
            material.SetFloat("_Smoothness", 1f);
            material.SetFloat("_SmoothnessTextureChannel", 0f);
            material.SetTexture("_OcclusionMap", Map("AO"));
            material.SetFloat("_OcclusionStrength", 1f);
            material.EnableKeyword("_NORMALMAP");
            material.EnableKeyword("_METALLICSPECGLOSSMAP");
            material.EnableKeyword("_OCCLUSIONMAP");
            material.enableInstancing = false;
            EditorUtility.SetDirty(material);
            return material;
        }

        static IEnumerable<Quaternion> AxisRotations()
        {
            int[][] perms = { new[] { 0, 1, 2 }, new[] { 0, 2, 1 }, new[] { 1, 0, 2 }, new[] { 1, 2, 0 }, new[] { 2, 0, 1 }, new[] { 2, 1, 0 } };
            foreach (int[] p in perms)
                for (int signs = 0; signs < 8; signs++)
                {
                    var m = Matrix4x4.identity;
                    for (int c = 0; c < 3; c++)
                    {
                        var col = Vector4.zero;
                        col[p[c]] = (signs & (1 << c)) != 0 ? -1f : 1f;
                        m.SetColumn(c, col);
                    }

                    if (m.determinant > 0f) yield return m.rotation;
                }
        }

        static Dictionary<string, object> Dict(object o, string key) =>
            o is Dictionary<string, object> d && d.TryGetValue(key, out object v) ? v as Dictionary<string, object> : null;

        static Vector3 V(object o)
        {
            var l = (List<object>)o;
            return new Vector3((float)(double)l[0], (float)(double)l[1], (float)(double)l[2]);
        }

        static Vector3 Mean(List<Vector3> points)
        {
            Vector3 sum = Vector3.zero;
            foreach (Vector3 p in points) sum += p;
            return sum / points.Count;
        }
    }
}
