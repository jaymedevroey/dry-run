using System.Collections;
using System.Collections.Generic;
using System.Linq;
using DryRun.Heist;
using DryRun.Level;
using DryRun.Player;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace DryRun.Tests
{
    // M6-L1 walk fixes (Jayme's first free walk of L1, 01-12): the stair is open and walkable from the basement to the first
    // floor and back, no neighbour's art stands inside the jeweller, the office chairs stand at the desk the way they are
    // used while the knee-hole still takes a player, and the strong room door shows the stairwell what it is. Measured on
    // the built scene with the art (L1_Art) in, through the Bot's real input where a player is involved.
    public class L1WalkInteriorTests
    {
        const string ScenePath = "Assets/_Project/Scenes/L1.unity";
        const int ProbeLayer = 31;
        static int teardowns;

        Bot bot;
        readonly List<GameObject> probes = new List<GameObject>();
        int unprobed;
        readonly SortedSet<string> unprobedNames = new SortedSet<string>();

        IEnumerator Load()
        {
            Time.captureFramerate = 50;
            Session.Begin(LevelPhase.Night);
#if UNITY_EDITOR
            yield return UnityEditor.SceneManagement.EditorSceneManager.LoadSceneAsyncInPlayMode(ScenePath, new LoadSceneParameters(LoadSceneMode.Single));
#else
            SceneManager.LoadScene("L1");
#endif
            yield return null;
            yield return null;
            L1Quiet.Mission();
            Assert.IsNotNull(GameObject.Find("L1_Art"), "No L1_Art: rebuild with Dry Run > Rebuild L1 (art on)");
            bot = new Bot(GameObject.Find("Player").GetComponent<FirstPersonController>());
            yield return bot.Wait(0.3f);
        }

        [UnityTearDown]
        public IEnumerator TearDown()
        {
            Time.captureFramerate = 0;
            foreach (GameObject g in probes) if (g != null) Object.Destroy(g);
            probes.Clear();
            unprobed = 0;
            unprobedNames.Clear();
            Physics.queriesHitBackfaces = false;
            Scene l1 = SceneManager.GetSceneByName("L1");
            if (!l1.IsValid() || !l1.isLoaded) yield break;
            Scene empty = SceneManager.CreateScene("After L1 walk interior " + ++teardowns);
            SceneManager.SetActiveScene(empty);
            yield return SceneManager.UnloadSceneAsync(l1);
        }

        // ---------------------------------------------------------------- finding 1: the stair

        [UnityTest]
        public IEnumerator Stairs_Are_Walked_From_The_Basement_To_The_First_Floor_And_Back()
        {
            yield return Load();
            TestWorld.UnlockAll(false);
            var legs = new (string room, Vector3 at)[]
            {
                ("Basement Stairs", new Vector3(10.2f, -2.6f, 6.6f)),
                ("Stairwell", new Vector3(9.6f, 0f, 6.65f)),
                ("Stairwell", new Vector3(9.6f, 3.2f, 6.7f)),
                ("Upper Hall", new Vector3(6.6f, 3.2f, 7.4f)),
                ("Stairwell", new Vector3(9.6f, 3.2f, 6.7f)),
                ("Stairwell", new Vector3(9.6f, 0f, 6.65f)),
                ("Basement Stairs", new Vector3(10.2f, -2.6f, 6.6f)),
                ("Cellar", new Vector3(7.2f, -2.6f, 6.75f)),
            };
            bot.Player.Teleport(new Vector3(7.2f, -2.6f, 6.75f) + Vector3.up * 0.02f, 90f);
            yield return bot.Wait(0.3f);
            Assert.AreEqual("Cellar", bot.Room, "Control: the walk starts in the cellar");
            foreach (var (room, at) in legs)
            {
                yield return bot.WalkTo(at, 40f);
                Vector3 p = bot.Player.transform.position;
                Assert.Less(Flat(p, at), 0.4f, $"The Bot did not reach {room} at {at} (stands at {p})");
                Assert.Less(Mathf.Abs(p.y - at.y), 0.15f, $"{room} at {at}: the Bot's feet are at {p.y:0.00}, not on that floor");
                Assert.AreEqual(room, bot.Room, $"At {at}");
            }
        }

        [UnityTest]
        public IEnumerator Nothing_But_The_Stairs_Lies_In_The_Stair_Void_On_Any_Storey()
        {
            yield return Load();
            // The void of both dog-legs (LEVEL_L1 4.2: stairwell 8.4 to 10.8 x 6.0 to 10.4 on wall centre lines; the
            // flights and landings north of the landing strip), 0.2 m in from the walls and the strip's edge.
            // From 0.1 m above the basement floor to 0.1 m under the first floor's ceiling.
            var box = new Bounds(new Vector3(9.6f, 1.75f, 8.85f), new Vector3(1.8f, 8.5f, 2.5f));
            MeshProbes(r => r.bounds.Intersects(box));
            var strays = new SortedSet<string>();
            int columns = 0;
            for (float x = box.min.x; x <= box.max.x + 1e-4f; x += 0.1f)
            for (float z = box.min.z; z <= box.max.z + 1e-4f; z += 0.1f)
            {
                columns++;
                float done = 0f;
                Vector3 from = new Vector3(x, box.max.y, z);
                while (done < box.size.y && Physics.Raycast(from + Vector3.down * done, Vector3.down, out RaycastHit hit, box.size.y - done, 1 << ProbeLayer))
                {
                    string owner = hit.collider.name;
                    // The flights, landings, strings, rails and spine walls are the stair itself; Batch42's under-stair
                    // storage stands in the cupboard under the basement's first flight, not in the open well.
                    if (!owner.Contains("_Int_Stairs") && !owner.Contains("_UnderStair_")) strays.Add($"{owner} at y {hit.point.y:0.00}");
                    done += hit.distance + 0.003f;
                }
            }

            Assert.Greater(columns, 300, "Control: the void is sampled");
            Assert.IsEmpty(strays, "In the stair void: " + string.Join("; ", strays.Take(8)));
        }

        // ---------------------------------------------------------------- finding 2: no neighbour inside

        [UnityTest]
        public IEnumerator No_Neighbour_Stands_Inside_The_Jewellers_Rooms()
        {
            yield return Load();
            Transform art = GameObject.Find("L1_Art").transform;
            // (No "trees": the indoor pot plants keep their own leaves, L1ArtImport TreeKeep; walk 2, 01-12.)
            var own = new HashSet<string> { "jeweller", "showroom", "back", "upper", "InteriorLights" };
            // (Not the generated room boxes behind the neighbours' own windows, L1WindowInteriors: no model file to probe.)
            MeshProbes(r => !own.Contains(ZoneOf(r.transform, art)) && r.transform.IsChildOf(art) && r.name != "WindowInteriors");
            Assert.Greater(probes.Count, 10, "Control: the neighbours' art is probed");
            Assert.AreEqual(0, unprobed, "Control: every neighbour's mesh is probed; not: " + string.Join(", ", unprobedNames.Take(12)));
            Assert.IsTrue(probes.Any(p => p.name.StartsWith("SM_L1_CafeLockup_Cafe|")), "Control: the cafe (B05, against the office's north wall) is probed");
            var inside = new SortedSet<string>();
            int cells = 0;
            foreach (float floor in new[] { -2.6f, 0f, 3.2f })
            for (float x = -1.15f; x <= 12.7f; x += 0.1f)
            for (float z = 0.1f; z <= 10.3f; z += 0.1f)
            {
                string room = RoomVolume.At(new Vector3(x, floor + 0.1f, z))?.roomName;
                if (room == null || room == "Street" || room == "Yard" || room.StartsWith("Fire Escape")) continue;
                // Only the room's own floor: 0.12 m in from its volume's edge, the walls' centre lines (the walls are 0.2 m).
                bool clear = true;
                foreach (Vector2 d in new[] { new Vector2(0.12f, 0f), new Vector2(-0.12f, 0f), new Vector2(0f, 0.12f), new Vector2(0f, -0.12f) })
                    clear &= RoomVolume.At(new Vector3(x + d.x, floor + 0.1f, z + d.y))?.roomName == room;
                if (!clear) continue;
                cells++;
                float lo = floor + 0.08f, hi = floor < -1f ? -0.25f : floor + 2.92f;     // the basement's ceiling is the slab's underside
                Vector3 c = new Vector3(x, (lo + hi) * 0.5f, z);
                foreach (Collider hit in Physics.OverlapBox(c, new Vector3(0.04f, (hi - lo) * 0.5f, 0.04f), Quaternion.identity, 1 << ProbeLayer))
                    if (!inside.Any(s => s.StartsWith($"{hit.name} in the {room}"))) inside.Add($"{hit.name} in the {room} at ({x:0.00}, {c.y:0.0}, {z:0.00})");
            }

            Assert.Greater(cells, 4000, "Control: the jeweller's rooms are sampled");
            Assert.IsEmpty(inside, "A neighbour's art inside the jeweller: " + string.Join("; ", inside.Take(8)));
        }

        // ---------------------------------------------------------------- finding 4: the office chairs

        [UnityTest]
        public IEnumerator Office_Chairs_Stand_At_The_Desk_As_They_Are_Used_And_The_Knee_Hole_Still_Takes_A_Player()
        {
            yield return Load();
            Bounds desk = Art("SM_L1_Upper_Office_Desk|").GetComponentsInChildren<Renderer>().Select(r => r.bounds).Aggregate((a, b) => { a.Encapsulate(b); return a; });
            Transform kit = Art("SM_L1_Upper_Office_DeskKit|");
            Transform manager = Art("SM_L1_Upper_Office_Chair_Manager|"), visitor = Art("SM_L1_Upper_Office_Chair_Visitor|");
            Bounds m = BoundsOf(manager), v = BoundsOf(visitor);

            // The monitor faces the manager (north, Batch43 m_office: the screen faces the desk's front, +z).
            Assert.Less(Vector3.Angle(manager.forward, Vector3.back), 10f, $"The manager's chair faces the monitor (south), not {manager.forward}");
            Assert.Greater(m.center.z, desk.max.z, "The manager's chair stands behind the desk (the knee-hole side)");
            Assert.Less(m.min.z - desk.max.z, 0.12f, $"The manager's chair is pushed in to the desk ({m.min.z - desk.max.z:0.00} m off its edge)");
            Assert.IsTrue(manager.GetComponent<Collider>() != null, "The manager's chair has no collider: the player walks through it");
            Assert.IsTrue(visitor.GetComponent<Collider>() != null, "The visitor's chair has no collider: the player walks through it");
            Vector3 monitor = kit.TransformPoint(new Vector3(0.15f, 0f, -0.24f)) - manager.position;      // m_office: the monitor's foot
            monitor.y = 0f;
            Assert.Less(Vector3.Angle(manager.forward, monitor), 25f, "The manager's chair faces the monitor");
            Assert.Less(monitor.magnitude, 1.3f, "The manager's chair is at the monitor");
            Assert.Less(Vector3.Angle(visitor.forward, Vector3.forward), 10f, $"The visitor's chair faces the desk (north), not {visitor.forward}");
            Assert.Less(v.center.z, desk.min.z, "The visitor's chair stands in front of the desk");
            Assert.Less(desk.min.z - v.max.z, 0.5f, "The visitor's chair is at the desk, not across the room");
            Assert.Greater(v.center.x, desk.min.x, "The visitor's chair faces the desk's front, not its end");
            Assert.Less(v.center.x, desk.max.x, "The visitor's chair faces the desk's front, not its end");

            // The knee-hole: in through the Bot's real input past the chair, and out again to a free place to stand.
            HidingSpot spot = HidingSpot.All.Single(s => s.name == "Office Desk Knee-hole");
            CharacterController body = bot.Player.GetComponent<CharacterController>();
            Assert.Greater(spot.opening.x - body.radius, m.max.x, "The crawl-out place at the opening clears the manager's chair");
            bot.Player.Teleport(new Vector3(spot.opening.x, spot.opening.y + 0.02f, spot.opening.z + 0.35f), 180f);
            bot.Input.frame.crouch = true;
            yield return bot.Wait(0.4f);
            Assert.IsTrue(bot.Player.IsCrouching);
            // A player beside the chair looks into the knee-hole past it, at the near end of the space under the desk (its
            // north end, 0.15 m in: the knee-hole now lies under the desk one sees, whose top hides its far end; walk 2).
            bot.LookAt(new Vector3(spot.volume.max.x - 0.08f, spot.volume.center.y, spot.volume.max.z - 0.15f));
            yield return null;
            Assert.IsTrue(Physics.Raycast(bot.Player.EyePosition, (new Vector3(spot.volume.max.x - 0.08f, spot.volume.center.y, spot.volume.max.z - 0.15f) - bot.Player.EyePosition).normalized,
                out RaycastHit aim, 3f, ~(1 << PlayerFactory.PlayerLayer), QueryTriggerInteraction.Collide) && aim.collider.gameObject == spot.gameObject,
                $"From beside the chair the knee-hole is not what the player looks at ({aim.collider?.name})");
            bot.Input.frame.interact = true;
            yield return null;
            bot.Input.frame.interact = false;
            float t = 0f;
            while ((bot.Player.HiddenIn != spot || bot.Player.IsTraversing) && t < 4f) { t += Time.deltaTime; yield return null; }
            Assert.AreSame(spot, bot.Player.HiddenIn, "He did not crawl in under the desk");
            Assert.IsTrue(spot.Conceals(bot.Player), "Under the desk he is hidden");
            bot.Input.frame.interact = true;
            yield return null;
            bot.Input.frame.interact = false;
            t = 0f;
            while ((bot.Player.HiddenIn != null || bot.Player.IsTraversing) && t < 4f) { t += Time.deltaTime; yield return null; }
            Assert.IsNull(bot.Player.HiddenIn, "He did not crawl out");
            Vector3 p = bot.Player.transform.position;
            var capsule = new Bounds(p + Vector3.up * 0.55f, new Vector3(body.radius * 2f, 1.1f, body.radius * 2f));
            Assert.IsFalse(capsule.Intersects(manager.GetComponent<Collider>().bounds), "Out at the opening he stands inside the manager's chair");
            bot.Input.frame.crouch = false;
            Vector3 away = new Vector3(spot.opening.x, spot.opening.y, spot.opening.z + 1.0f);
            yield return bot.WalkTo(away, 10f);
            Assert.Less(Flat(bot.Player.transform.position, away), 0.4f, "He walks away from the desk");
        }

        // ---------------------------------------------------------------- finding 5: the strong room

        [UnityTest]
        public IEnumerator Strong_Room_Door_Shows_The_Stairwell_What_It_Is_And_The_Safe_Stands_Behind_It()
        {
            yield return Load();
            Transform door = GameObject.Find("Level/Doors/Strong Room Door").transform;
            Vector3 stairwell = new Vector3(9.6f, 1.6f, 6.75f);
            Transform sign = door.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == "SM_Door_Sign_Secure_A");
            Assert.IsNotNull(sign, "The strong room door has no SECURE AREA sign");
            Assert.Less(sign.position.x, 10.8f, "The SECURE AREA sign is on the strong room's face, not the stairwell's");
            Assert.Greater(Vector3.Dot(sign.forward, (stairwell - sign.position).normalized), 0.7f, "The sign faces the stairwell");
            Assert.Greater(sign.lossyScale.x * sign.lossyScale.y * sign.lossyScale.z, 0f, "The sign's lettering is mirrored");
            Assert.IsTrue(door.GetComponentsInChildren<Transform>(true).Any(t => t.name.StartsWith("SM_Door_Reader") && t.position.x < 10.8f),
                "No card reader on the stairwell side of the strong room door");
            Assert.IsTrue(door.GetComponentsInChildren<Transform>(true).Any(t => t.name == "SM_Door_Leaf_Security_A"), "The strong room door has no security leaf");

            Transform safe = Art("SM_Safe_A|");
            Renderer body = safe.GetComponentsInChildren<Renderer>().FirstOrDefault(r => r.enabled && r.gameObject.activeInHierarchy);
            Assert.IsNotNull(body, "The safe's art is not drawn");
            Assert.AreEqual("Strong Room", RoomVolume.At(safe.position + Vector3.up * 0.1f)?.roomName, "The safe stands in the strong room");
            Assert.Less(Flat(safe.position, new Vector3(11.8f, 0f, 8.95f)), 0.15f, "The safe stands against the strong room's north wall (LEVEL_L1 6)");
        }

        // ---------------------------------------------------------------- helpers

        static Transform Art(string prefix)
        {
            Transform art = GameObject.Find("L1_Art").transform;
            Transform t = art.GetComponentsInChildren<Transform>(true).FirstOrDefault(c => c.name.StartsWith(prefix));
            Assert.IsNotNull(t, $"No {prefix} under L1_Art");
            return t;
        }

        static Bounds BoundsOf(Transform t)
        {
            Collider c = t.GetComponent<Collider>();
            if (c != null) return c.bounds;
            Renderer[] rs = t.GetComponentsInChildren<Renderer>();
            Bounds b = rs[0].bounds;
            foreach (Renderer r in rs) b.Encapsulate(r.bounds);
            return b;
        }

        static string ZoneOf(Transform t, Transform art)
        {
            while (t.parent != null && t.parent != art) t = t.parent;
            return t.name;
        }

        // A mesh collider on a probe layer for every drawn mesh the filter takes (LOD0 only: the other levels are copies).
        void MeshProbes(System.Func<Renderer, bool> take)
        {
            Physics.queriesHitBackfaces = true;
            foreach (MeshRenderer r in Object.FindObjectsByType<MeshRenderer>(FindObjectsInactive.Exclude))
            {
                if (!r.enabled || r.name.Contains("_LOD1") || r.name.Contains("_LOD2") || !take(r)) continue;
                MeshFilter f = r.GetComponent<MeshFilter>();
                Mesh mesh = f != null ? f.sharedMesh : null;
                // A statically batched renderer draws a slice of the scene's combined mesh: probe its own model's mesh.
                if (r.isPartOfStaticBatch)
                {
#if UNITY_EDITOR
                    mesh = ModelMesh(r);
#else
                    mesh = null;
#endif
                }

                if (mesh == null) { unprobed++; unprobedNames.Add(Owner(r) + "/" + r.name); continue; }
                var go = new GameObject(Owner(r));
                go.layer = ProbeLayer;
                go.transform.SetPositionAndRotation(r.transform.position, r.transform.rotation);
                go.transform.localScale = r.transform.lossyScale;
                go.AddComponent<MeshCollider>().sharedMesh = mesh;
                probes.Add(go);
            }

            Physics.SyncTransforms();
        }

#if UNITY_EDITOR
        // The renderer's own mesh from its model file: the placed root is named "<model>|<id>|<n>" (L1ArtImport), the
        // renderer sits at the same path under the root as in the model.
        static Mesh ModelMesh(Renderer r)
        {
            Transform root = r.transform;
            while (root != null && !(root.name.StartsWith("SM_") && root.name.Contains("|"))) root = root.parent;
            if (root == null) return null;
            string model = root.name.Split('|')[0];
            string path = "";
            for (Transform t = r.transform; t != root; t = t.parent) path = path.Length == 0 ? t.name : t.name + "/" + path;
            if (meshes.TryGetValue(model + "/" + path, out Mesh known)) return known;
            meshes[model + "/" + path] = null;
            foreach (string guid in UnityEditor.AssetDatabase.FindAssets(model + " t:GameObject", new[] { "Assets/_Project/Art" }))
            {
                string file = UnityEditor.AssetDatabase.GUIDToAssetPath(guid);
                if (System.IO.Path.GetFileNameWithoutExtension(file) != model) continue;
                var prefab = UnityEditor.AssetDatabase.LoadAssetAtPath<GameObject>(file);
                Transform part = path.Length == 0 ? prefab.transform : prefab.transform.Find(path);
                MeshFilter f = part != null ? part.GetComponent<MeshFilter>() : null;
                if (f != null && f.sharedMesh != null) return meshes[model + "/" + path] = f.sharedMesh;
            }

            return null;
        }

        static readonly Dictionary<string, Mesh> meshes = new Dictionary<string, Mesh>();
#endif

        static string Owner(Renderer r)
        {
            for (Transform t = r.transform; t != null; t = t.parent)
                if (t.name.StartsWith("SM_") && t.name.Contains("|")) return t.name;
            return r.name;
        }

        static float Flat(Vector3 a, Vector3 b) => new Vector2(a.x - b.x, a.z - b.z).magnitude;
    }
}
