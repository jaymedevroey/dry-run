using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using System.Text.RegularExpressions;
using DryRun.Art;
using DryRun.Heist;
using DryRun.Level;
using DryRun.Player;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace DryRun.Tests
{
    // M6.03 / M6.02 in-repo art (docs/briefs/M6-materials.md). The level scene after a rebuild. Editor types (the
    // material library, the texture bake) are reached by reflection: the test assembly does not reference the editor one.
    public class MaterialTests
    {
        const string Generated = "Assets/_Project/Generated/Textures/";
        const string ArtFolder = "Assets/_Project/Materials/Art/M_";
        const string LitShader = "Universal Render Pipeline/Lit";

        // ART_BIBLE 3.2, written out here on purpose: sRGB ranges of the base colour per generated class.
        static readonly (string map, int lo, int hi)[] Albedo =
        {
            ("PlasterFront", 0xD8D2C6, 0xE6E1D6), ("PlasterBack", 0xBFBAB0, 0xCFCAC0), ("CeilingTile", 0xD9D9D4, 0xD9D9D4),
            ("Terrazzo", 0xB9B3A8, 0xB9B3A8), ("Vinyl", 0x6F7470, 0x857F75), ("Concrete", 0x8C8A86, 0x9E9B95),
            ("Veneer", 0x6B4A32, 0x8A6345), ("SteelPainted", 0x3B3F44, 0x5A5F66), ("Stainless", 0xB8BBBE, 0xB8BBBE),
            ("Brick", 0x7E4A3A, 0x9A5E4A), ("Asphalt", 0x3A3A3C, 0x4A4A4C), ("Paving", 0x8E8B85, 0xA19D96),
            ("Fabric", 0x2E3A4A, 0x2E3A4A),
        };

        [SetUp]
        public void SetUp() => Time.captureFramerate = 50;

        [TearDown]
        public void TearDown() => Time.captureFramerate = 0;

        static IEnumerator Load(LevelPhase phase)
        {
            Session.Begin(phase);
            SceneManager.LoadScene("Jeweller");
            yield return null;
            yield return null;
        }

        static object Call(string type, string method, Type[] signature, params object[] args)
        {
            Type t = Type.GetType("DryRun.EditorTools." + type + ", DryRun.Editor");
            Assert.IsNotNull(t, "Editor type " + type + " not found");
            MethodInfo m = t.GetMethod(method, BindingFlags.Public | BindingFlags.Static, null, signature, null);
            Assert.IsNotNull(m, type + "." + method + " not found");
            return m.Invoke(null, args);
        }

        static string AssetPath(UnityEngine.Object asset) => (string)Call("MaterialLibrary", "AssetPath", new[] { typeof(UnityEngine.Object) }, asset);

        static Material Library(string name) => (Material)Call("MaterialLibrary", "Load", new[] { typeof(string) }, name);

        static string Read(Color32[] px, int w, int h) => (string)Call("TextureBake", "ReadText", new[] { typeof(Color32[]), typeof(int), typeof(int) }, px, w, h);

        static Texture2D Png(string name)
        {
            string path = Generated + name + ".png";
            Assert.IsTrue(File.Exists(path), "Missing generated map " + path + " (rebuild the level)");
            var texture = new Texture2D(2, 2);
            texture.LoadImage(File.ReadAllBytes(path));
            return texture;
        }

        static string Printed(Renderer renderer)
        {
            Texture main = renderer.sharedMaterial.mainTexture;
            Assert.IsNotNull(main, renderer.name + " has no printed map");
            Texture2D png = Png(main.name);
            string text = Read(png.GetPixels32(), png.width, png.height);
            UnityEngine.Object.Destroy(png);
            return Normal(text);
        }

        static string Normal(string text) => Regex.Replace(text.ToUpperInvariant(), @"\s+", " ").Trim();

        static GameObject Find(string path)
        {
            GameObject found = GameObject.Find(path);
            Assert.IsNotNull(found, "Missing " + path);
            return found;
        }

        [UnityTest]
        public IEnumerator No_Greybox_Material_In_Shot()
        {
            foreach (LevelPhase phase in new[] { LevelPhase.Day, LevelPhase.Night })
            {
                yield return Load(phase);
                var bad = new List<string>();
                int checkedCount = 0;
                foreach (string root in new[] { "Level", "Moon", "Player" })
                {
                    GameObject go = GameObject.Find(root);
                    if (go == null) { Assert.AreNotEqual("Level", root, "No Level"); continue; }
                    foreach (Renderer renderer in go.GetComponentsInChildren<Renderer>(false))
                    {
                        if (!renderer.enabled) continue;
                        foreach (Material material in renderer.sharedMaterials)
                        {
                            checkedCount++;
                            string path = material != null ? AssetPath(material) : null;
                            bool art = path != null && path.StartsWith(ArtFolder, StringComparison.Ordinal);
                            bool lighting = path != null && path.Contains("/Lighting/");
                            if (!art && !lighting) bad.Add($"{renderer.name}: {(material != null ? material.name : "null")} ({path})");
                        }
                    }
                }

                Assert.Greater(checkedCount, 200, "Too few renderers checked in " + phase);
                Assert.IsEmpty(bad, phase + ": greybox or unknown materials in shot:\n" + string.Join("\n", bad));
            }
        }

        [Test]
        public void Unknown_Key_Fails_The_Build()
        {
            var problems = new List<string>();
            LogAssert.Expect(LogType.Error, new Regex("NoSuchKey"));
            Call("MaterialLibrary", "Resolve", new[] { typeof(string), typeof(Color), typeof(List<string>) }, "NoSuchKey", Color.magenta, problems);
            Assert.AreEqual(1, problems.Count, "An unknown key must add exactly one build problem");
            StringAssert.Contains("NoSuchKey", problems[0]);
        }

        // Texels per metre along a face: the triangle's u span over its length along the face's tangent.
        static float Density(Transform t, Mesh mesh, int submesh, float textureWidth, Vector3 worldNormal)
        {
            int[] tris = mesh.GetTriangles(submesh);
            Vector3[] v = mesh.vertices;
            Vector3[] n = mesh.normals;
            Vector4[] tangents = mesh.tangents;
            Vector2[] uv = mesh.uv;
            for (int i = 0; i < tris.Length; i += 3)
            {
                int a = tris[i], c = tris[i + 2];
                if (Vector3.Dot(t.TransformDirection(n[a]).normalized, worldNormal) < 0.99f) continue;
                Vector3 right = t.TransformDirection((Vector3)tangents[a]).normalized;
                float length = Mathf.Abs(Vector3.Dot(t.TransformPoint(v[c]) - t.TransformPoint(v[a]), right));
                return Mathf.Abs(uv[c].x - uv[a].x) * textureWidth / length;
            }

            Assert.Fail(t.name + " has no face facing " + worldNormal);
            return 0f;
        }

        [UnityTest]
        public IEnumerator Texel_Density_Matches_The_Art_Bible()
        {
            yield return Load(LevelPhase.Night);
            Material wall = Library("Wall"), loot = Library("Loot");
            Assert.IsNotNull(wall);
            Assert.IsNotNull(loot);

            // The kit itself: a 4 m wall box and a 0.3 m hero box.
            float wallTile = (float)Call("MaterialLibrary", "TileOf", new[] { typeof(Material) }, wall);
            float heroTile = (float)Call("MaterialLibrary", "TileOf", new[] { typeof(Material) }, loot);
            var holder = new GameObject("Density Probe").transform;
            var wallMesh = (Mesh)Call("LevelKit", "BoxMesh", new[] { typeof(Vector3), typeof(float) }, new Vector3(4f, 3f, 0.2f), wallTile);
            var heroMesh = (Mesh)Call("LevelKit", "BoxMesh", new[] { typeof(Vector3), typeof(float) }, new Vector3(0.3f, 0.1f, 0.3f), heroTile);
            holder.localScale = new Vector3(4f, 3f, 0.2f);
            Assert.AreEqual(512f, Density(holder, wallMesh, 0, wall.mainTexture.width, Vector3.back), 51.2f, "4 m wall");
            holder.localScale = new Vector3(0.3f, 0.1f, 0.3f);
            Assert.AreEqual(1024f, Density(holder, heroMesh, 0, loot.mainTexture.width, Vector3.up), 102.4f, "0.3 m hero box");
            UnityEngine.Object.Destroy(holder.gameObject);

            // And what the builder placed (static boxes are batched in play mode, so the probe is one that is not): the
            // getaway van at the 2 m architecture tile. The watch box was the built probe of the 1 m hero tile; since batch
            // 05 every loot box renders its model and keeps only its collider, so the hero tile is checked on the kit above.
            MeshRenderer van = Find("Level/Heist/Getaway Van").GetComponent<MeshRenderer>();
            Assert.AreEqual(512f, Density(van.transform, van.GetComponent<MeshFilter>().sharedMesh, 0, van.sharedMaterial.mainTexture.width, Vector3.back), 51.2f, "built van");
            Assert.IsNull(Find("Level/Loot/watch box").GetComponent<MeshRenderer>(), "Control: the watch box renders its batch 05 model");
        }
        [Test]
        public void Albedo_Means_Within_Range()
        {
            const float tolerance = 0.05f * 255f;
            var report = new List<string>();
            foreach (var row in Albedo)
            {
                Texture2D png = Png("TG_" + row.map + "_BC");
                Color32[] px = png.GetPixels32();
                double r = 0, g = 0, b = 0;
                foreach (Color32 p in px) { r += p.r; g += p.g; b += p.b; }
                float[] mean = { (float)(r / px.Length), (float)(g / px.Length), (float)(b / px.Length) };
                UnityEngine.Object.Destroy(png);
                for (int c = 0; c < 3; c++)
                {
                    int shift = 16 - 8 * c;
                    int lo = Math.Min((row.lo >> shift) & 255, (row.hi >> shift) & 255);
                    int hi = Math.Max((row.lo >> shift) & 255, (row.hi >> shift) & 255);
                    if (mean[c] < lo - tolerance || mean[c] > hi + tolerance)
                        report.Add($"{row.map} channel {"RGB"[c]}: mean {mean[c]:0.0} outside {lo}..{hi} (+-{tolerance:0.0})");
                }
            }

            Assert.IsEmpty(report, string.Join("\n", report));
        }

        [Test]
        public void Texture_Bake_Is_Deterministic()
        {
            var first = (IList)Call("TextureBake", "BakeAll", Type.EmptyTypes);
            var second = (IList)Call("TextureBake", "BakeAll", Type.EmptyTypes);
            Assert.Greater(first.Count, 40, "Too few maps baked");
            Assert.AreEqual(first.Count, second.Count);
            for (int i = 0; i < first.Count; i++)
            {
                string name = (string)first[i].GetType().GetField("name").GetValue(first[i]);
                Assert.AreEqual(name, (string)second[i].GetType().GetField("name").GetValue(second[i]));
                ulong a = Hash(first[i]), b = Hash(second[i]);
                Assert.AreEqual(a, b, name + " differs between two bakes");
            }
        }

        static ulong Hash(object map) =>
            (ulong)Call("TextureBake", "Hash", new[] { typeof(Color32[]) }, map.GetType().GetField("pixels").GetValue(map));

        [UnityTest]
        public IEnumerator Colliders_Unchanged()
        {
            yield return Load(LevelPhase.Night);
            GameObject level = Find("Level");
            Assert.IsEmpty(level.GetComponentsInChildren<MeshCollider>(true), "A render mesh became a collider");
            int boxes = 0, named = 0;
            foreach (BoxCollider box in level.GetComponentsInChildren<BoxCollider>(true))
            {
                var renderer = box.GetComponent<MeshRenderer>();
                if (renderer == null) continue;
                boxes++;
                Assert.Less((box.size - Vector3.one).magnitude, 1e-4f, box.name + ": collider size changed");
                Assert.Less(box.center.magnitude, 1e-4f, box.name + ": collider centre changed");
                Assert.AreEqual(1, box.GetComponents<Collider>().Length, box.name + " has several colliders");
                if (box.enabled && box.gameObject.activeInHierarchy)
                {
                    Bounds r = renderer.bounds, c = box.bounds;
                    Assert.Less((r.min - c.min).magnitude + (r.max - c.max).magnitude, 0.004f, box.name + ": render mesh and collider differ");
                }

                // Boxes the static batcher left alone still show their generated mesh, named after the size passed in.
                Mesh mesh = box.GetComponent<MeshFilter>().sharedMesh;
                if (renderer.isPartOfStaticBatch || mesh == null || !mesh.name.StartsWith("SM_Box ", StringComparison.Ordinal)) continue;
                named++;
                string[] size = mesh.name.Substring(7).Split(' ')[0].Split('x');
                var encoded = new Vector3(float.Parse(size[0], System.Globalization.CultureInfo.InvariantCulture),
                    float.Parse(size[1], System.Globalization.CultureInfo.InvariantCulture), float.Parse(size[2], System.Globalization.CultureInfo.InvariantCulture));
                Assert.Less((encoded - box.transform.localScale).magnitude, 0.002f, box.name + ": mesh size is not the box size");
            }

            // Batch 06's models took the render of the traversal handles and the hatch lid, grate and pane leaves, which were
            // most of the unbatched boxes (11 before, 6 after): the floor of this control follows them.
            Assert.Greater(named, 5, "Too few unbatched generated boxes to check");            Assert.Greater(boxes, 150, "Too few builder boxes with colliders found");
        }

        static bool Shown(DamageMarks marks)
        {
            Assert.IsNotNull(marks, "No DamageMarks");
            Assert.IsNotEmpty(marks.marks);
            foreach (GameObject mark in marks.marks)
                if (mark == null || !mark.activeInHierarchy) return false;
            return true;
        }

        [UnityTest]
        public IEnumerator Forced_Lock_Shows_Damage_And_A_Pick_Does_Not()
        {
            yield return Load(LevelPhase.Night);
            Find("Level/Security").SetActive(false);
            var player = Find("Player").GetComponent<FirstPersonController>();
            Inventory inventory = player.GetComponent<Inventory>();

            Door stock = Find("Level/Doors/Stockroom Door").GetComponent<Door>();
            Door strong = Find("Level/Doors/Strong Room Door").GetComponent<Door>();
            var window = Find("Level/Traversals/Basement Window").GetComponent<TraversalLink>();
            yield return null;
            Assert.IsFalse(Shown(stock.GetComponent<DamageMarks>()), "Marks before any damage");
            Assert.IsFalse(Shown(strong.GetComponent<DamageMarks>()));
            Assert.IsFalse(Shown(window.GetComponent<DamageMarks>()));

            inventory.SetLoadout(new[] { ToolId.Crowbar });
            stock.HoldComplete(player);
            yield return null;
            Assert.IsTrue(stock.Lock.WasForced, "Control: the crowbar forces the stockroom door");
            Assert.IsTrue(Shown(stock.GetComponent<DamageMarks>()), "A crowbarred door shows splinters");

            inventory.SetLoadout(new[] { ToolId.LockPick });
            strong.HoldComplete(player);
            yield return null;
            Assert.IsFalse(strong.Lock.IsLocked, "Control: the pick opens the strong room door");
            Assert.IsFalse(Shown(strong.GetComponent<DamageMarks>()), "A picked lock leaves no mark");

            inventory.SetLoadout(new[] { ToolId.GlassCutter });
            Find("Level/Traversals/Basement Window/Window Pane/Pivot/Leaf").GetComponent<TraversalEnd>().HoldComplete(player);
            yield return null;
            Assert.IsTrue(window.Lock.WasForced, "Control: the cutter cuts the basement pane");
            DamageMarks pane = window.GetComponent<DamageMarks>();
            Assert.IsTrue(Shown(pane), "A cut pane shows its hole");
            Assert.AreEqual("Window Pane", pane.marks[0].transform.parent.parent.name, "The hole is on the pane, not the grate");
        }

        [UnityTest]
        public IEnumerator Staff_Sign_On_The_Staff_Door()
        {
            yield return Load(LevelPhase.Day);
            // Batch 02: the engraved sign model replaced the printed box (its lettering is geometry, ArtImportTests).
            Assert.IsNull(GameObject.Find("Level/Doors/Staff Door/Pivot/Staff Only Sign"), "The printed sign box is still there");
            Transform sign = Find("Level/Doors/Staff Door/Pivot/SM_Door_Sign_StaffOnly_A").transform;
            Transform leaf = Find("Level/Doors/Staff Door/Pivot/Leaf").transform;
            Vector3 ahead = sign.position + sign.forward * 0.4f;
            RoomVolume room = RoomVolume.At(new Vector3(ahead.x, 0f, ahead.z));
            Assert.IsNotNull(room);
            Assert.AreEqual("Showroom", room.roomName, "The engraved face must look into the showroom");
            Assert.Less(Mathf.Abs(Vector3.Dot(sign.position - leaf.position, leaf.forward)), 0.04f, "The sign must sit on the leaf");
        }

        [UnityTest]
        public IEnumerator Basement_Ceiling_Is_Not_Floor_Coloured()
        {
            yield return Load(LevelPhase.Night);
            foreach (string name in new[] { "Storage", "Utility" })
            {
                RoomVolume room = RoomVolume.Find(name);
                Vector3 from = new Vector3(room.bounds.center.x, -1.5f, room.bounds.center.z);
                Assert.IsTrue(Physics.Raycast(from, Vector3.up, out RaycastHit hit, 3f, ~0, QueryTriggerInteraction.Ignore), name + ": nothing overhead");
                // The slab is static-batched in play mode: its per-face materials are what is left to read. The builder
                // gives the top face the room's floor key; the art pass the underside.
                var renderer = hit.collider.GetComponent<MeshRenderer>();
                Material over = renderer.sharedMaterials[0], under = null;
                foreach (Material m in renderer.sharedMaterials)
                    if (m != null && !m.name.StartsWith("M_Floor", StringComparison.Ordinal)) under = m;
                StringAssert.StartsWith("M_Floor", over.name, name + ": the slab overhead is not a floor slab (" + hit.collider.name + ")");                Assert.IsNotNull(under);
                Assert.AreNotSame(over, under, name + ": the soffit shows the floor above");
                Assert.IsFalse(under.name.StartsWith("M_Floor", StringComparison.Ordinal), name + ": soffit is " + under.name);
            }
        }

        [UnityTest]
        public IEnumerator Printed_Notes_Match_Their_Intel()
        {
            yield return Load(LevelPhase.Day);
            GameObject checklist = Find("Level/Security/Alarm/Closing Checklist");
            AlarmPanel panel = UnityEngine.Object.FindAnyObjectByType<AlarmPanel>(FindObjectsInactive.Include);
            string checklistText = Printed(checklist.GetComponent<Renderer>());
            StringAssert.Contains("ALARM CODE " + panel.code, checklistText, "The checklist must show the alarm code its intel reveals");
            StringAssert.Contains(Normal(checklist.GetComponent<IntelSubject>().Describe().facts), checklistText);

            GameObject rota = Find("Level/Ground/Props/Notice Board/Rota");
            IntelSubject guard = rota.GetComponent<IntelSubject>().reveals[0];
            var expected = new List<string>();
            string last = null;
            foreach (Vector3 point in guard.Describe().path)
            {
                RoomVolume room = RoomVolume.At(point);
                if (room == null || room.roomName == last) continue;
                last = room.roomName;
                expected.Add((expected.Count + 1) + " " + room.roomName.ToUpperInvariant());
            }

            Assert.GreaterOrEqual(expected.Count, 3);
            StringAssert.Contains(string.Join(" ", expected), Printed(rota.GetComponent<Renderer>()), "The rota must show the night guard's route");

            GameObject note = Find("Level/Pickups/Safe Code Note");
            StringAssert.Contains(Normal(note.GetComponent<IntelSubject>().Describe().facts), Printed(note.GetComponent<Renderer>()));
        }

        [UnityTest]
        public IEnumerator Art_Materials_Are_Srp_Batcher_Compatible()
        {
            yield return Load(LevelPhase.Night);
            var bad = new List<string>();
            foreach (Renderer renderer in Find("Level").GetComponentsInChildren<Renderer>(true))
            {
                if (renderer.HasPropertyBlock()) bad.Add(renderer.name + ": property block");
                foreach (Material material in renderer.sharedMaterials)
                {
                    if (material == null) continue;
                    string path = AssetPath(material);
                    if (path != null && path.Contains("/Lighting/")) continue;
                    // Batch 08's wear shader is URP Lit plus the Wear mask; GearImportTests proves the SRP batcher takes it.
                    if (material.shader.name != LitShader && material.shader.name != "DryRun/Wear Lit") bad.Add($"{renderer.name}: {material.name} uses {material.shader.name}");
                }
            }

            Assert.IsEmpty(bad, string.Join("\n", bad));
        }
    }
}