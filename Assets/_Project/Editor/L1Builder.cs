using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using DryRun.Heist;
using DryRun.Level;
using DryRun.Player;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.AI;
using UnityEngine.Rendering;
using static DryRun.EditorTools.LevelKit;

namespace DryRun.EditorTools
{
    // M6-L1 grey-box: builds the walkable shell of the tutorial level (scene L1) from docs/level/L1_block.json, beside the
    // Jeweller, which stays as it is until the layout is approved. The JSON is read at every build, so it stays the only
    // place a layout number is typed; what is typed here is rule (wall thickness from the kit, how a flight, a rail or
    // a band is made, colours, light levels). Problems fail the build and are written to Builds/L1/audit.txt.
    // The hook-up (L1BuilderHeist.cs) adds the mission: HeistState, security, loot, the guard, the day people, hiding,
    // police and the room graph, from the same JSON. Not here: art models (L1ArtImport), the light bake.
    public static partial class L1Builder
    {
        public const string ScenePath = Root + "/Scenes/L1.unity";
        public const string NavMeshPath = Root + "/Scenes/L1_NavMesh.asset";
        public const string MaterialFolder = Root + "/Generated/L1";
        public const string AuditPath = "Builds/L1/audit.txt";

        const float Eps = 0.002f;
        const float StepRise = 0.18f;      // visual steps of a flight; the collider is a smooth ramp
        const float RailHeight = 1.1f;     // guarding at voids, landings and the fire escape

        // ---- build state ----
        static L1Json J;
        static List<string> problems;
        static float wall, half, slab;
        static readonly Dictionary<string, Material> mats = new Dictionary<string, Material>();
        static Transform level, jeweller, doorsGroup, traversals, roomsGroup, outside, farBank, ring;
        static List<Storey> storeys;
        static List<Cut> cuts;
        static readonly Dictionary<string, RoomVolume> firstVolume = new Dictionary<string, RoomVolume>();
        static readonly List<Door> builtDoors = new List<Door>();
        static HashSet<string> farBankIds;

        sealed class Storey
        {
            public string id;
            public int index;
            public float y, clear, top;      // top: the next storey's floor (or the roof slab's top)
            public Transform parent;
            public L1Json data;
            public readonly List<RoomDef> rooms = new List<RoomDef>();
            public float WallTop => y + clear;
        }

        sealed class RoomDef
        {
            public string name, zone;
            public Storey storey;
            public List<Vector2> poly;
            public Rect rect;
            public bool isRect;
            public Rect? hole;
        }

        // A hole in a wall: a door, a window, a grille. fill: "none" (a door or a link's own leaf fills it), "glass".
        sealed class Cut
        {
            public string name, fill, id;
            public Vector2 a, b;
            public float y0, y1;
            public Storey storey;
            public Transform glassParent;
            public readonly List<GameObject> glassPieces = new List<GameObject>();   // a line split by other cuts splits the pane
            public bool placed;
            public GameObject glass;
        }

        sealed class Line
        {
            public string key;
            public Storey storey;
            public Vector2 origin, dir;
            public bool axisX, axisZ;
            public readonly List<Vector2> spans = new List<Vector2>();
            public Vector2 At(float t) => origin + dir * t;
            public float T(Vector2 p) => Vector2.Dot(p - origin, dir);
            public bool On(Vector2 p) => Mathf.Abs(Cross(dir, p - origin)) < 0.02f;
        }

        [MenuItem("Dry Run/Rebuild L1")]
        public static void Build()
        {
            string text = File.ReadAllText(L1Layout.SourcePath);
            J = L1Json.Parse(text);
            problems = new List<string>();
            mats.Clear();
            firstVolume.Clear();
            builtDoors.Clear();
            L1Json kit = J["meta"]["kit"];
            wall = kit["wall"].F;
            half = wall * 0.5f;
            slab = kit["slab"].F;
            farBankIds = new HashSet<string>(J["far_bank"]["ids"].Items.Select(i => i.S));

            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            level = Group("Level", null);
            jeweller = Group("Jeweller", level);
            doorsGroup = Group("Doors", level);
            traversals = Group("Traversals", level);
            roomsGroup = Group("Rooms", level);
            outside = Group("Outside", level);
            Transform backdrop = Group("Backdrop", level);
            farBank = Group("FarBank", backdrop);
            ring = Group("Ring", backdrop);

            BuildStoreys();
            BuildCuts();
            foreach (Storey s in storeys) BuildWalls(s);
            BuildSlabs();
            BuildStairs();
            BuildJewellerRoof();
            BuildDoors();
            BuildTraversals();
            BuildDisplay();
            BuildFurniture();
            foreach (Cut c in cuts)
                if (!c.placed) problems.Add($"Opening {c.name}: no jeweller wall on its line");
            BuildInteriorVolumes();

            BuildGround();
            BuildQuayAndCanal();
            BuildBuildings();
            BuildProps();
            BuildVehicles();
            BuildBoundary();
            BuildBackdropItems();
            BuildOutsideVolumes();

            L1Layout layout = BuildLayout(text);
            BuildScouting();
            BuildGetawaySpots();
            PhaseLighting lighting = BuildLighting();
            BuildStarts(layout, lighting);
            AddEntryPoints();
            BuildHeist();

            FirstPersonController player = PlayerFactory.Create(layout.nightStart.position + Vector3.up * 0.02f, layout.nightStart.yaw);
            player.GetComponentInChildren<Camera>().backgroundColor = JewellerBuilder.NightSky;

            Physics.SyncTransforms();
            PlaceAnchors();
            CheckVolumesForTheBoard();
            AuditDoorSwings();
            NavMeshData navMesh = BakeNavMesh(player.transform);
            CheckReachability(navMesh, layout);
            CheckHeistReachability(navMesh);
            RunAudits(navMesh, layout);

            Directory.CreateDirectory(Path.GetDirectoryName(AuditPath));
            File.WriteAllLines(AuditPath, problems);
            if (problems.Count > 0)
                throw new InvalidOperationException("L1 layout problems:\n" + string.Join("\n", problems));

            Directory.CreateDirectory(Path.GetDirectoryName(ScenePath));
            EditorSceneManager.SaveScene(scene, ScenePath);
            SetBuildScenes();
            AssetDatabase.SaveAssets();
            Debug.Log($"[DryRun] L1 built: {storeys.Sum(s => s.rooms.Count)} rooms on {storeys.Count} storeys, {builtDoors.Count} doors, " +
                      $"{layout.waysIn.Length} ways in, {layout.boundary.Length} boundary segments, audit clean. Source {layout.sourceHash}.");
            // The Blender art of L1 goes back in on every rebuild (DRYRUN_L1_NO_ART=1: the grey-box alone).
            if (Environment.GetEnvironmentVariable("DRYRUN_L1_NO_ART") == "1") return;
            L1ArtImport.Run();
            // The baked bounce light is generated data of this scene (not in git): baked on every rebuild, so the level is
            // never left on the flat fallback ambient without anyone saying so. DRYRUN_L1_NO_BAKE=1 skips it, loudly.
            if (Environment.GetEnvironmentVariable("DRYRUN_L1_NO_BAKE") == "1")
                Debug.LogWarning("[DryRun] L1 lighting NOT baked (DRYRUN_L1_NO_BAKE=1): the level has no bounce light until Dry Run > L1 Art > Bake Lighting runs");
            else L1Lighting.Bake();
        }

        // ================================================================ materials

        static Material M(string name, Color color, float smoothness = 0.12f, bool twoSided = false)
        {
            if (mats.TryGetValue(name, out Material m) && m != null) return m;
            Directory.CreateDirectory(MaterialFolder);
            string path = $"{MaterialFolder}/L1_{name}.mat";
            Shader lit = Shader.Find(MaterialLibrary.LitShader);
            m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m == null)
            {
                m = new Material(lit);
                AssetDatabase.CreateAsset(m, path);
            }

            m.shader = lit;
            m.shaderKeywords = new string[0];
            m.SetColor("_BaseColor", color);
            m.SetFloat("_Smoothness", smoothness);
            m.SetFloat("_Metallic", 0f);
            m.SetFloat("_Cull", twoSided ? (float)CullMode.Off : (float)CullMode.Back);
            if (color.a < 1f)
            {
                m.SetFloat("_Surface", 1f);
                m.SetFloat("_Blend", 0f);
                m.SetFloat("_SrcBlend", (float)BlendMode.SrcAlpha);
                m.SetFloat("_DstBlend", (float)BlendMode.OneMinusSrcAlpha);
                m.SetFloat("_SrcBlendAlpha", (float)BlendMode.One);
                m.SetFloat("_DstBlendAlpha", (float)BlendMode.OneMinusSrcAlpha);
                m.SetFloat("_ZWrite", 0f);
                m.SetOverrideTag("RenderType", "Transparent");
                m.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");
                m.renderQueue = (int)RenderQueue.Transparent;
                m.SetShaderPassEnabled("ShadowCaster", false);
            }
            else
            {
                m.SetFloat("_Surface", 0f);
                m.SetFloat("_SrcBlend", (float)BlendMode.One);
                m.SetFloat("_DstBlend", (float)BlendMode.Zero);
                m.SetFloat("_ZWrite", 1f);
                m.SetOverrideTag("RenderType", "Opaque");
                m.renderQueue = (int)RenderQueue.Geometry;
                m.SetShaderPassEnabled("ShadowCaster", true);
            }

            EditorUtility.SetDirty(m);
            mats[name] = m;
            return m;
        }

        // The old grey-box key: blue public, tan staff, red secure, dark basement, orange doors, yellow climbable.
        static Material Wall => M("Wall", new Color(0.78f, 0.78f, 0.76f));
        static Material Ceiling => M("Ceiling", new Color(0.86f, 0.86f, 0.86f));
        static Material FloorPublic => M("FloorPublic", new Color(0.52f, 0.61f, 0.72f));
        static Material FloorStaff => M("FloorStaff", new Color(0.68f, 0.62f, 0.52f));
        static Material FloorSecure => M("FloorSecure", new Color(0.72f, 0.48f, 0.46f));
        static Material FloorBasement => M("FloorBasement", new Color(0.42f, 0.43f, 0.46f));
        static Material DoorMat => M("Door", new Color(0.85f, 0.52f, 0.2f));
        static Material Climb => M("Climbable", new Color(0.92f, 0.8f, 0.18f));
        static Material Glass => M("Glass", new Color(0.6f, 0.82f, 0.9f, 0.3f), 0.9f);
        static Material Stairs => M("Stairs", new Color(0.6f, 0.6f, 0.63f));
        static Material Rail => M("Rail", new Color(0.16f, 0.16f, 0.17f));
        static Material RoofMat => M("Roof", new Color(0.3f, 0.32f, 0.36f), 0.2f, true);
        static Material Pavement => M("Pavement", new Color(0.55f, 0.55f, 0.53f));
        static Material Road => M("Road", new Color(0.25f, 0.25f, 0.27f), 0.35f);
        static Material Bays => M("Bays", new Color(0.3f, 0.3f, 0.32f), 0.35f);
        static Material Yard => M("Yard", new Color(0.5f, 0.49f, 0.45f));
        static Material WorksGround => M("Works", new Color(0.38f, 0.31f, 0.24f));
        static Material Water => M("Water", new Color(0.12f, 0.2f, 0.2f), 0.9f);
        static Material QuayWall => M("QuayWall", new Color(0.4f, 0.38f, 0.34f));
        static Material Brick => M("Brick", new Color(0.55f, 0.36f, 0.3f));
        static Material Render => M("Render", new Color(0.8f, 0.76f, 0.66f));
        static Material Ashlar => M("Ashlar", new Color(0.76f, 0.68f, 0.52f));
        static Material WindowPanel => M("WindowPanel", new Color(0.18f, 0.21f, 0.26f), 0.6f);
        static Material ShopPanel => M("ShopPanel", new Color(0.62f, 0.55f, 0.36f), 0.5f);
        static Material DoorPanel => M("DoorPanel", new Color(0.32f, 0.22f, 0.16f));
        static Material Prop => M("Prop", new Color(0.44f, 0.5f, 0.46f));
        static Material FurnitureMat => M("Furniture", new Color(0.62f, 0.57f, 0.48f));
        static Material Vehicle => M("Vehicle", new Color(0.5f, 0.52f, 0.56f), 0.5f);
        static Material Barrier => M("Barrier", new Color(0.78f, 0.2f, 0.18f));
        static Material MeshFence => M("Mesh", new Color(0.62f, 0.64f, 0.62f));
        static Material Machine => M("Machine", new Color(0.86f, 0.68f, 0.12f));
        static Material Lamp => M("Lamp", new Color(1f, 0.92f, 0.7f));
        static Material Tree => M("Tree", new Color(0.4f, 0.42f, 0.24f));
        static Material Haze => M("Haze", new Color(0.52f, 0.56f, 0.6f));
        static Material BayPaint => M("BayPaint", new Color(0.86f, 0.8f, 0.42f));

        static Material FloorFor(RoomDef room)
        {
            if (room.storey.y < -0.5f) return FloorBasement;
            return room.zone == "public" ? FloorPublic : room.zone == "secure" ? FloorSecure : FloorStaff;
        }

        // ================================================================ storeys and rooms

        static void BuildStoreys()
        {
            storeys = new List<Storey>();
            foreach (L1Json f in J["jeweller"]["floors"].Items)
            {
                if (f["rooms"].Count == 0) continue;     // the roof: no access
                var s = new Storey { id = f["id"].S, y = f["y"].F, clear = f["clear"].F, data = f, index = storeys.Count };
                s.parent = Group(Title(s.id), jeweller);
                foreach (L1Json r in f["rooms"].Items)
                {
                    L1Json rect = r["rect"];
                    var room = new RoomDef
                    {
                        name = r["name"].S, zone = r["zone"].S, storey = s,
                        rect = Rect.MinMaxRect(rect[0].F, rect[1].F, rect[2].F, rect[3].F),
                    };
                    room.isRect = !r.Has("polygon");
                    room.poly = room.isRect ? RectPoly(room.rect) : CCW(r["polygon"].Polygon);
                    s.rooms.Add(room);
                }

                storeys.Add(s);
            }

            storeys.Sort((a, b) => a.y.CompareTo(b.y));
            for (int i = 0; i < storeys.Count; i++)
            {
                storeys[i].index = i;
                storeys[i].top = i + 1 < storeys.Count ? storeys[i + 1].y : storeys[i].y + storeys[i].clear + slab;
                float gap = storeys[i].top - storeys[i].WallTop;
                if (Mathf.Abs(gap - slab) > 0.01f)
                    problems.Add($"Storey {storeys[i].id}: {gap:0.00} m between its ceiling and the next floor, the kit slab is {slab:0.00} m");
            }

            foreach (Storey s in storeys)
                for (int i = 0; i < s.rooms.Count; i++)
                for (int k = i + 1; k < s.rooms.Count; k++)
                    if (Overlap(s.rooms[i], s.rooms[k]))
                        problems.Add($"Rooms {s.rooms[i].name} and {s.rooms[k].name} on {s.id} overlap");
        }

        static bool Overlap(RoomDef a, RoomDef b)
        {
            foreach (Rect ra in Strips(a.poly, null, 0.25f))
            foreach (Rect rb in Strips(b.poly, null, 0.25f))
                if (ra.xMin < rb.xMax - 0.01f && rb.xMin < ra.xMax - 0.01f && ra.yMin < rb.yMax - 0.01f && rb.yMin < ra.yMax - 0.01f)
                    return true;
            return false;
        }

        static string Title(string id) => char.ToUpperInvariant(id[0]) + id.Substring(1);

        static Storey StoreyAt(float y)
        {
            Storey found = storeys[0];
            foreach (Storey s in storeys) if (y >= s.y - 0.05f) found = s;
            return found;
        }

        static RoomDef RoomAt(Storey s, Vector2 p)
        {
            foreach (RoomDef r in s.rooms) if (InPolygon(r.poly, p)) return r;
            return null;
        }

        static RoomDef RoomNamed(string name, Storey preferred = null)
        {
            if (preferred != null)
                foreach (RoomDef r in preferred.rooms) if (r.name == name) return r;
            foreach (Storey s in storeys)
                foreach (RoomDef r in s.rooms) if (r.name == name) return r;
            return null;
        }

        // ================================================================ openings

        static void BuildCuts()
        {
            cuts = new List<Cut>();
            foreach (Storey s in storeys)
                foreach (L1Json d in s.data["doors"].Items)
                    cuts.Add(new Cut { name = d["name"].S, a = d["a"].XZ, b = d["b"].XZ, y0 = d["y"].F, y1 = d["y"].F + d["height"].F, fill = "none", storey = s });

            var jewellerParts = new HashSet<string>(J["jeweller"]["parts"].Items.Select(p => p.S));
            // A shop window is smashed for reach only where a reach-only traversal names it (the shop window O03); the
            // lock-up's window (O12, the second display since 30-11) is plain glass.
            var reach = new Dictionary<string, string>();
            foreach (L1Json t in J["jeweller"]["traversals"].Items)
                if (t["kind"].S == "reach only") reach[t.Get("opening").Str("")] = t["name"].S;
            foreach (L1Json o in J["openings"].Items)
            {
                if (!jewellerParts.Contains(o["building"].S)) continue;
                string kind = o["kind"].S;
                if (kind.StartsWith("door")) continue;      // the doors come with their door rows
                float y0 = o["sill"].F, y1 = o["head"].F;
                Storey storey = StoreyAt(y0 + 0.01f);
                if (y0 >= storey.WallTop - Eps) continue;   // a dormer window (O15) sits in the roof, above every storey's wall
                var cut = new Cut { name = o["name"].S, id = o["id"].S, a = o["a"].XZ, b = o["b"].XZ, y0 = y0, y1 = y1, storey = storey };
                cut.fill = kind.Contains("barred") ? "none" : o["access"].S == "enter" ? "none" : "glass";
                if (kind == "shop window" && reach.TryGetValue(cut.id, out string traversal)) cut.glassParent = Group(traversal, traversals);
                cuts.Add(cut);
            }
        }

        // ================================================================ walls

        // Walls are the union of the room edges of a storey, on centre lines, 0.2 m thick. A square post takes every
        // room corner, so no two wall faces of the same plane overlap; walls along x or z stop at the posts, the canted
        // wall runs into them (its faces are in no other plane). Exterior runs get the outer half of the wall through the
        // slab above (the band), and a parapet where nothing stands on the room inside and the building's eaves are higher.
        static void BuildWalls(Storey s)
        {
            var lines = new Dictionary<string, Line>();
            var vertices = new List<Vector2>();
            foreach (RoomDef r in s.rooms)
            {
                for (int i = 0; i < r.poly.Count; i++)
                {
                    Vector2 p = r.poly[i], q = r.poly[(i + 1) % r.poly.Count];
                    AddEdge(lines, s, p, q);
                    if (!vertices.Exists(v => (v - p).sqrMagnitude < 1e-6f)) vertices.Add(p);
                }
            }

            foreach (Line line in lines.Values) Merge(line.spans);

            Transform walls = Group("Walls", s.parent);
            // Corners closer than a wall's thickness share one post (the side passage's 8.3 m line meets the rear range's
            // 8.4 m line), so no two posts overlap in the same planes.
            var clusters = new List<Rect>();
            foreach (Vector2 v in vertices)
            {
                int hit = clusters.FindIndex(c => v.x > c.xMin - wall && v.x < c.xMax + wall && v.y > c.yMin - wall && v.y < c.yMax + wall);
                if (hit < 0) clusters.Add(Rect.MinMaxRect(v.x, v.y, v.x, v.y));
                else clusters[hit] = Rect.MinMaxRect(Mathf.Min(clusters[hit].xMin, v.x), Mathf.Min(clusters[hit].yMin, v.y), Mathf.Max(clusters[hit].xMax, v.x), Mathf.Max(clusters[hit].yMax, v.y));
            }

            foreach (Rect c in clusters)
                Box("Post", walls, new Vector3(c.xMin - half, s.y, c.yMin - half), new Vector3(c.xMax + half, s.WallTop, c.yMax + half), Wall);

            foreach (Line line in lines.Values)
            foreach (Vector2 span in line.spans)
                BuildWallSpan(s, line, span, vertices, walls);
        }

        static void AddEdge(Dictionary<string, Line> lines, Storey s, Vector2 p, Vector2 q)
        {
            Vector2 d = (q - p).normalized;
            if (d.x < -Eps || (Mathf.Abs(d.x) <= Eps && d.y < 0f)) d = -d;
            float offset = Cross(d, p);
            string key = string.Format(CultureInfo.InvariantCulture, "{0:0.000},{1:0.000},{2:0.000}", d.x, d.y, offset);
            if (!lines.TryGetValue(key, out Line line))
            {
                lines[key] = line = new Line
                {
                    key = key, storey = s, dir = d, origin = p - d * Vector2.Dot(p, d),
                    axisX = Mathf.Abs(d.y) < Eps, axisZ = Mathf.Abs(d.x) < Eps,
                };
            }

            float t0 = line.T(p), t1 = line.T(q);
            line.spans.Add(new Vector2(Mathf.Min(t0, t1), Mathf.Max(t0, t1)));
        }

        static void Merge(List<Vector2> spans)
        {
            spans.Sort((a, b) => a.x.CompareTo(b.x));
            for (int i = spans.Count - 1; i > 0; i--)
            {
                if (spans[i].x > spans[i - 1].y + Eps) continue;
                spans[i - 1] = new Vector2(spans[i - 1].x, Mathf.Max(spans[i - 1].y, spans[i].y));
                spans.RemoveAt(i);
            }
        }

        static void BuildWallSpan(Storey s, Line line, Vector2 span, List<Vector2> vertices, Transform walls)
        {
            bool axis = line.axisX || line.axisZ;
            // Posts on this span (every room corner on the line), in order.
            var stops = new List<float>();
            foreach (Vector2 v in vertices)
                if (line.On(v))
                {
                    float t = line.T(v);
                    if (t > span.x - Eps && t < span.y + Eps) stops.Add(t);
                }
            stops.Sort();

            var lineCuts = new List<Cut>();
            foreach (Cut c in cuts)
            {
                if (c.storey != s || !line.On(c.a) || !line.On(c.b)) continue;
                float ta = line.T(c.a), tb = line.T(c.b);
                if (Mathf.Min(ta, tb) < span.x - Eps || Mathf.Max(ta, tb) > span.y + Eps) continue;
                c.placed = true;
                lineCuts.Add(c);
                foreach (float stop in stops)
                    if (axis && stop + half > Mathf.Min(ta, tb) + Eps && stop - half < Mathf.Max(ta, tb) - Eps)
                        problems.Add($"Opening {c.name}: overlaps a wall post at {line.At(stop)}");
            }

            // Wall between the posts (axis lines stop at the post faces).
            for (int i = 0; i + 1 < stops.Count; i++)
            {
                float from = stops[i] + (axis ? half : 0f), to = stops[i + 1] - (axis ? half : 0f);
                if (to - from > Eps) WallPiece(s, line, from, to, lineCuts, walls);
            }

            // Bands and parapets per post-to-post interval of the outer side.
            // Decided per run by a point just inside it: a room under two buildings (the showroom under the corner block and
            // the side passage, since 30-11) gets the side passage's parapet where the side passage's flat roof is.
            var runs = new List<(float from, float to, float side, RoomDef inner, bool nothingAbove, float eaves)>();
            for (int i = 0; i + 1 < stops.Count; i++)
            {
                float mid = (stops[i] + stops[i + 1]) * 0.5f;
                Vector2 n = new Vector2(-line.dir.y, line.dir.x);
                Vector2 m = line.At(mid);
                RoomDef left = RoomAt(s, m + n * 0.15f), right = RoomAt(s, m - n * 0.15f);
                if ((left == null) == (right == null)) continue;
                Vector2 probe = m + n * (left == null ? -0.3f : 0.3f);
                bool above = s.index + 1 < storeys.Count && RoomAt(storeys[s.index + 1], probe) != null;
                runs.Add((stops[i], stops[i + 1], left == null ? 1f : -1f, left ?? right, !above, EavesAt(probe, s)));
            }

            for (int i = 0; i < runs.Count; i++)
            {
                float from = runs[i].from, to = runs[i].to, side = runs[i].side;
                RoomDef inner = runs[i].inner;
                bool nothingAbove = runs[i].nothingAbove;
                float eaves = runs[i].eaves;
                while (i + 1 < runs.Count && Mathf.Abs(runs[i + 1].from - to) < Eps && runs[i + 1].side == side && runs[i + 1].inner == inner
                       && runs[i + 1].nothingAbove == nothingAbove && Mathf.Abs(runs[i + 1].eaves - eaves) < Eps)
                    to = runs[++i].to;
                float ext = line.axisX ? half : 0f;
                float n0 = side > 0f ? 0f : -half, n1 = side > 0f ? half : 0f;
                // Under a room of the storey above (a cellar wall under the showroom) the band stops 1 cm under that room's
                // floor, so its top does not flicker through the floor.
                Vector2 outer = line.At((from + to) * 0.5f) + new Vector2(-line.dir.y, line.dir.x) * (side * 0.05f);
                float bandTop = s.index + 1 < storeys.Count && RoomAt(storeys[s.index + 1], outer) != null ? s.top - 0.01f : s.top;
                OBox("Band", walls, line.At(from - ext), line.At(to + ext), s.WallTop, bandTop, n0, n1, Wall);

                if (nothingAbove && eaves > s.top + Eps)
                {
                    Storey next = s.index + 1 < storeys.Count ? storeys[s.index + 1] : null;
                    bool StopsAt(float t) => next != null && next.rooms.Exists(r => r.poly.Exists(v => (v - line.At(t)).sqrMagnitude < 1e-4f));
                    float e0 = StopsAt(from) ? 0f : ext, e1 = StopsAt(to) ? 0f : ext;
                    OBox("Parapet", walls, line.At(from - e0), line.At(to + e1), s.top, eaves, -half, half, Wall);
                }
            }
        }

        // One wall piece between two posts, cut by the openings on it: solid where no opening is, glass where a glazed
        // opening is, nothing where a door or a link's own leaf will stand.
        static void WallPiece(Storey s, Line line, float from, float to, List<Cut> lineCuts, Transform walls)
        {
            var breaks = new List<float> { from, to };
            foreach (Cut c in lineCuts)
            {
                float ta = Mathf.Min(line.T(c.a), line.T(c.b)), tb = Mathf.Max(line.T(c.a), line.T(c.b));
                if (ta > from + Eps && ta < to - Eps) breaks.Add(ta);
                if (tb > from + Eps && tb < to - Eps) breaks.Add(tb);
            }

            breaks.Sort();
            for (int i = 0; i + 1 < breaks.Count; i++)
            {
                float a = breaks[i], b = breaks[i + 1];
                if (b - a < Eps) continue;
                float mid = (a + b) * 0.5f;
                var holes = new List<Cut>();
                foreach (Cut c in lineCuts)
                {
                    float ta = Mathf.Min(line.T(c.a), line.T(c.b)), tb = Mathf.Max(line.T(c.a), line.T(c.b));
                    if (mid > ta && mid < tb) holes.Add(c);
                }

                holes.Sort((p, q) => p.y0.CompareTo(q.y0));
                float y = s.y;
                foreach (Cut c in holes)
                {
                    if (c.y0 > y + Eps) OBox("Wall", walls, line.At(a), line.At(b), y, c.y0, -half, half, Wall);
                    if (c.fill == "glass")
                    {
                        GameObject pane = OBox(c.name, c.glassParent != null ? c.glassParent : walls, line.At(a), line.At(b), c.y0, c.y1, -0.01f, 0.01f, Glass);
                        c.glass = pane;
                        c.glassPieces.Add(pane);
                    }

                    y = Mathf.Max(y, c.y1);
                }

                if (s.WallTop > y + Eps) OBox("Wall", walls, line.At(a), line.At(b), y, s.WallTop, -half, half, Wall);
            }
        }

        // The wall head of the jeweller's part that stands at p (plan): a flat roof's top, else the eaves.
        static float EavesAt(Vector2 p, Storey s)
        {
            foreach (L1Json b in J["buildings"].Items)
            {
                if (!J["jeweller"]["parts"].Items.Any(q => q.S == b["id"].S)) continue;
                if (InPolygon(CCW(b["footprint"].Polygon), p)) return b["roof"].Num("top", b["eaves"].F);
            }

            return s.top;
        }

        // ================================================================ floors, ceilings, roof

        // Each room's floor slab on its centre lines; the ceiling of a room is the floor of the room above, or a roof
        // slab where nothing is above. Floors over a stair have the flights' plan cut out.
        static void BuildSlabs()
        {
            foreach (Storey s in storeys)
            {
                Transform floors = Group("Floors", s.parent);
                Rect? hole = StairHole(s.y);
                foreach (RoomDef r in s.rooms)
                {
                    Rect? h = hole.HasValue && r.isRect && r.rect.Overlaps(hole.Value) ? hole : null;
                    r.hole = h;
                    Floor("Floor " + r.name, floors, r, s.y - slab, s.y, FloorFor(r), h);
                    // A roof slab over the part of the room that no room of the storey above covers: all of it, none of it,
                    // or (the showroom under the side passage's flat roof, since 30-11) the strips left over.
                    if (s.index + 1 >= storeys.Count) { Floor("Roof " + r.name, floors, r, s.WallTop, s.top, Ceiling, null); continue; }
                    var covered = new List<Rect>();
                    foreach (RoomDef u in storeys[s.index + 1].rooms) covered.AddRange(Strips(u.poly, null, 0.25f));
                    List<Rect> open = Strips(r.poly, covered, 0.25f);
                    float openArea = open.Sum(o => o.width * o.height), allArea = Strips(r.poly, null, 0.25f).Sum(o => o.width * o.height);
                    if (openArea < 0.05f) continue;
                    if (openArea > allArea - 0.05f) Floor("Roof " + r.name, floors, r, s.WallTop, s.top, Ceiling, null);
                    else foreach (Rect o in open) Slab("Roof " + r.name, floors, o.xMin, o.yMin, o.xMax, o.yMax, s.WallTop, s.top, null, Ceiling);
                }
            }
        }

        static void Floor(string name, Transform parent, RoomDef r, float y0, float y1, Material m, Rect? hole)
        {
            if (r.isRect) Slab(name, parent, r.rect.xMin, r.rect.yMin, r.rect.xMax, r.rect.yMax, y0, y1, hole, m);
            else Prism(name, parent, r.poly, y0, y1, m, true);
        }

        // The plan of every flight and landing that climbs through this floor level from below.
        static Rect? StairHole(float y)
        {
            Rect? hole = null;
            foreach (Storey s in storeys)
            {
                var flights = Flights(s);
                if (flights.Count == 0) continue;
                float lo = flights.Min(f => Mathf.Min(f.from.y, f.to.y)), hi = flights.Max(f => Mathf.Max(f.from.y, f.to.y));
                if (!(lo < y - Eps && hi > y - Eps)) continue;
                foreach (L1Json st in s.data["stairs"].Items)
                {
                    Rect r = st.Has("rect") ? Rect.MinMaxRect(st["rect"][0].F, st["rect"][1].F, st["rect"][2].F, st["rect"][3].F) : FlightRect(st);
                    hole = hole.HasValue ? Union(hole.Value, r) : r;
                }
            }

            return hole;
        }

        static List<(Vector3 from, Vector3 to, float width, string name)> Flights(Storey s)
        {
            var list = new List<(Vector3, Vector3, float, string)>();
            foreach (L1Json st in s.data["stairs"].Items)
                if (st.Has("from")) list.Add((st["from"].V3, st["to"].V3, st["width"].F, st["name"].S));
            return list;
        }

        static Rect FlightRect(L1Json st)
        {
            Vector3 a = st["from"].V3, b = st["to"].V3;
            float w = st["width"].F * 0.5f;
            return Rect.MinMaxRect(Mathf.Min(a.x, b.x) - w, Mathf.Min(a.z, b.z), Mathf.Max(a.x, b.x) + w, Mathf.Max(a.z, b.z));
        }

        static Rect Union(Rect a, Rect b) => Rect.MinMaxRect(Mathf.Min(a.xMin, b.xMin), Mathf.Min(a.yMin, b.yMin), Mathf.Max(a.xMax, b.xMax), Mathf.Max(a.yMax, b.yMax));

        // The corner block's slate roof on its footprint, from the JSON's ridge; the rear range and the side passage are
        // flat (their roof slabs and parapets come with the rooms). A part whose eaves are lower than the wall head of the
        // storey under its roof (the lock-up B04 since 30-11: eaves 5.8 m over the kit storey's 6.4 m) gets its grey-box roof
        // and chimneys from that wall head, so neither hangs into the room below; the art keeps the image's roof line.
        static void BuildJewellerRoof()
        {
            Transform roof = Group("Roof", jeweller);
            float head = storeys[storeys.Count - 1].top;
            foreach (L1Json b in J["buildings"].Items)
            {
                if (!J["jeweller"]["parts"].Items.Any(p => p.S == b["id"].S)) continue;
                float eaves = b["eaves"].F;
                if (b["storeys"].I == storeys.Count(s => s.y >= 0f) && eaves < head - Eps) eaves = head;
                BuildRoofOf(b, roof, CCW(b["footprint"].Polygon), eaves);
            }
        }

        // ================================================================ stairs

        // A flight is a smooth ramp collider (walking never bumps) with visual steps on it. A spine wall stands between
        // the two flights of a dog-leg; rails guard the open edges of the floors over the stair.
        static void BuildStairs()
        {
            Transform group = Group("Stairs", jeweller);
            var spines = new List<(Rect plan, float y0, float y1)>();
            foreach (Storey s in storeys)
            {
                var flights = Flights(s);
                foreach (var f in flights) Flight(f.name, group, f.from, f.to, f.width, Stairs, StepRise);
                foreach (L1Json st in s.data["stairs"].Items)
                {
                    if (!st.Has("rect")) continue;
                    float y = st["y"].F;
                    L1Json r = st["rect"];
                    Box(st["name"].S, group, new Vector3(r[0].F, y - slab, r[1].F), new Vector3(r[2].F, y, r[3].F), Stairs);
                }

                if (flights.Count == 2)
                {
                    Rect a = FlightRect(s.data["stairs"].Items.First(x => x.Has("from"))), b = FlightRect(s.data["stairs"].Items.Last(x => x.Has("from")));
                    Rect left = a.xMin < b.xMin ? a : b, right = a.xMin < b.xMin ? b : a;
                    float z0 = Mathf.Max(a.yMin, b.yMin), z1 = Mathf.Min(a.yMax, b.yMax);
                    float lo = flights.Min(f => Mathf.Min(f.from.y, f.to.y)), hi = flights.Max(f => Mathf.Max(f.from.y, f.to.y));
                    bool climbsOn = storeys.Exists(o => o != s && Flights(o).Exists(f => Mathf.Abs(Mathf.Min(f.from.y, f.to.y) - hi) < Eps));
                    float top = climbsOn ? hi : StoreyAt(hi + 0.01f).WallTop;
                    if (right.xMin - left.xMax > Eps)
                    {
                        Box("Spine", group, new Vector3(left.xMax, lo, z0), new Vector3(right.xMin, top, z1), Wall);
                        spines.Add((Rect.MinMaxRect(left.xMax, z0, right.xMin, z1), lo, top));
                    }
                }
            }

            // Rails on the floor edges over the stairwell void, except where a flight arrives at that floor.
            foreach (Storey s in storeys)
            foreach (RoomDef r in s.rooms)
            {
                if (!r.hole.HasValue) continue;
                Rect h = r.hole.Value;
                foreach (var edge in new[] { (h.yMin, r.rect.yMin), (h.yMax, r.rect.yMax) })
                {
                    if (Mathf.Abs(edge.Item1 - edge.Item2) <= half + Eps) continue;     // at the wall's inner face
                    var open = new List<Vector2> { new Vector2(h.xMin, h.xMax) };
                    foreach (Storey o in storeys)
                    foreach (var f in Flights(o))
                    {
                        Vector3 end = Mathf.Abs(f.from.y - s.y) < 0.05f ? f.from : Mathf.Abs(f.to.y - s.y) < 0.05f ? f.to : Vector3.positiveInfinity;
                        if (float.IsInfinity(end.x) || Mathf.Abs(end.z - edge.Item1) > 0.05f) continue;
                        Subtract(open, end.x - f.width * 0.5f, end.x + f.width * 0.5f);
                    }

                    foreach (var sp in spines) if (sp.y1 > s.y + Eps && sp.y0 < s.y + 1f) Subtract(open, sp.plan.xMin, sp.plan.xMax);
                    foreach (Vector2 o in open)
                        if (o.y - o.x > 0.05f)
                            Box("Rail", group, new Vector3(o.x, s.y, edge.Item1 - 0.025f), new Vector3(o.y, s.y + RailHeight, edge.Item1 + 0.025f), Rail);
                }
            }
        }

        static void Subtract(List<Vector2> intervals, float a, float b)
        {
            for (int i = intervals.Count - 1; i >= 0; i--)
            {
                Vector2 v = intervals[i];
                if (b <= v.x + Eps || a >= v.y - Eps) continue;
                intervals.RemoveAt(i);
                if (a > v.x + Eps) intervals.Add(new Vector2(v.x, a));
                if (b < v.y - Eps) intervals.Add(new Vector2(b, v.y));
            }
        }

        // from and to are the centre of the flight's foot and head at their floor heights.
        static void Flight(string name, Transform parent, Vector3 from, Vector3 to, float width, Material m, float rise)
        {
            Transform flight = Group(name, parent);
            Vector3 low = from.y < to.y ? from : to, high = from.y < to.y ? to : from;
            Vector3 run = high - low;
            Vector3 flat = new Vector3(run.x, 0f, run.z);
            int count = Mathf.Max(2, Mathf.RoundToInt(run.y / rise));
            Quaternion facing = Quaternion.LookRotation(flat.normalized, Vector3.up);
            for (int i = 0; i < count; i++)
            {
                float t0 = (float)i / count, t1 = (float)(i + 1) / count;
                Vector3 c = low + flat * ((t0 + t1) * 0.5f);
                float top = low.y + run.y * t1, bottom = top - run.y / count - 0.15f;
                GameObject step = Box("Step", flight, -new Vector3(width, top - bottom, flat.magnitude / count) * 0.5f,
                    new Vector3(width, top - bottom, flat.magnitude / count) * 0.5f, m, false);
                step.transform.SetPositionAndRotation(new Vector3(c.x, (top + bottom) * 0.5f, c.z), facing);
            }

            Quaternion slope = Quaternion.LookRotation(run.normalized, Vector3.up);
            var ramp = new GameObject("Ramp") { isStatic = true };
            ramp.transform.SetParent(flight, false);
            ramp.transform.SetPositionAndRotation((low + high) * 0.5f - slope * Vector3.up * 0.1f, slope);
            ramp.AddComponent<BoxCollider>().size = new Vector3(width, 0.2f, run.magnitude);
        }

        // ================================================================ doors

        static void BuildDoors()
        {
            var glazed = new HashSet<string>(J["jeweller"]["glazed_doors"].Items.Select(g => g.S));
            var dayOpen = new HashSet<string>(J["jeweller"]["day_open_doors"].Items.Select(g => g.S));
            foreach (Storey s in storeys)
            foreach (L1Json d in s.data["doors"].Items)
            {
                string name = d["name"].S;
                Vector2 a = d["a"].XZ, b = d["b"].XZ;
                Vector2 mid = (a + b) * 0.5f, u = (b - a).normalized, n = new Vector2(-u.y, u.x);
                string into = d["opens_into"].S;
                Vector2 intoSide = SideOf(s, mid, n, into, name);
                Door door = Hang(name, doorsGroup, a, b, s.y, d["height"].F, d["hinge_at"].S, intoSide,
                    glazed.Contains(name) ? Glass : DoorMat);
                door.label = "door";
                builtDoors.Add(door);

                L1Json lk = d["lock"];
                int tier = lk["tier"].I;
                if (tier <= 0) continue;
                Lock padlock = JewellerBuilder.AddLock(door.gameObject, tier, lk["keyLevel"].I, false);
                padlock.openByDay = dayOpen.Contains(name);
                L1Json hand = lk.Get("by_hand_from");
                if (hand.IsNull) continue;
                if (padlock.keyLevel > 0) problems.Add($"Door {name}: a card lock cannot be one-sided");
                Vector2 inside = SideOf(s, mid, n, hand.S, name);
                padlock.oneSided = true;
                padlock.checkedAtClosing = true;     // GDD 13.3: staff lock the doors when they leave (front, side, fire exit)
                padlock.insidePoint = new Vector3(mid.x + inside.x, s.y + 1f, mid.y + inside.y);
                padlock.outsidePoint = new Vector3(mid.x - inside.x, s.y + 1f, mid.y - inside.y);
            }
        }

        // The unit vector from a door's middle into the named room (or outside, for Street and Fire Escape).
        static Vector2 SideOf(Storey s, Vector2 mid, Vector2 n, string room, string what)
        {
            RoomDef left = RoomAt(s, mid + n * 0.4f), right = RoomAt(s, mid - n * 0.4f);
            if (left != null && left.name == room) return n;
            if (right != null && right.name == room) return -n;
            if (RoomNamed(room, s) == null || RoomNamed(room, s).storey != s)
            {
                if (left == null && right != null) return n;
                if (right == null && left != null) return -n;
            }

            problems.Add($"{what}: neither side of it is {room}");
            return n;
        }

        // A one-way hinged leaf in an opening from a to b: hinged at the named end, opening into the side `into` points
        // to (Door: with stops it turns to +openAngle towards local -z). The leaf lies along +x from its hinge, or along -x
        // with a negative openAngle where the hand of the door asks for it.
        static Door Hang(string name, Transform parent, Vector2 a, Vector2 b, float y, float height, string hingeAt, Vector2 into, Material m)
        {
            Vector2 hinge = a, free = b;
            bool HingeFirst(Vector2 p, Vector2 q) =>
                hingeAt.Contains("south") ? p.y < q.y : hingeAt.Contains("north") ? p.y > q.y : hingeAt.Contains("west") ? p.x < q.x : hingeAt.Contains("east") ? p.x > q.x : true;
            if (!HingeFirst(a, b)) { hinge = b; free = a; }
            Vector2 u = (free - hinge).normalized;
            float width = (free - hinge).magnitude - 0.04f;
            Quaternion rotation = Quaternion.LookRotation(new Vector3(-into.x, 0f, -into.y), Vector3.up);
            Vector3 right = rotation * Vector3.right;
            float hand = Vector3.Dot(new Vector3(u.x, 0f, u.y), right) >= 0f ? 1f : -1f;
            Vector3 root = new Vector3(hinge.x + u.x * 0.02f, y, hinge.y + u.y * 0.02f);
            float h = height - 0.04f;
            Door door = Flap(name, parent, root, rotation, new Vector3(hand * width * 0.5f, 0.01f + h * 0.5f, 0f),
                new Vector3(width, h, 0.05f), Vector3.up, 90f * hand, false, m);
            door.doorway = true;
            return door;
        }

        // ================================================================ traversals

        static void BuildTraversals()
        {
            foreach (L1Json t in J["jeweller"]["traversals"].Items)
            {
                string kind = t["kind"].S, name = t["name"].S;
                if (kind == "window link") WindowLink(t);
                else if (kind == "gate") Gate(t);
                else if (kind.StartsWith("stair")) FireEscape(t);
                else if (kind == "reach only") ShopWindow(t);
                else problems.Add($"Traversal {name}: kind '{kind}' is not built");
            }
        }

        static L1Json PropOf(string kind)
        {
            foreach (L1Json p in J["props"].Items) if (p["kind"].S == kind) return p;
            throw new InvalidOperationException("L1 JSON: no prop of kind " + kind);
        }

        // The stair gate: a hinged leaf across the foot of the fire escape, padlocked on the street side, a panic latch
        // on the stair side (one-sided lock). Hinged on the cage panel's post, it opens outwards, towards the street.
        static void Gate(L1Json t)
        {
            L1Json p = PropOf("gate");
            Vector3 pos = p["pos"].V3, size = p["size"].V3;
            float yaw = p["yaw"].F;
            Vector3 along = Quaternion.Euler(0f, yaw, 0f) * Vector3.right * (size.x * 0.5f);
            Vector2 a = new Vector2(pos.x - along.x, pos.z - along.z), b = new Vector2(pos.x + along.x, pos.z + along.z);
            Vector3 start = t["start"].V3, end = t["end"].V3;
            Vector2 street = new Vector2(start.x - pos.x, start.z - pos.z).normalized;
            Door gate = Hang(t["name"].S, traversals, a, b, pos.y, size.y, "west", street, Climb);
            gate.label = "gate";
            builtDoors.Add(gate);
            L1Json lk = t["lock"];
            Lock padlock = JewellerBuilder.AddLock(gate.gameObject, lk["tier"].I, lk["keyLevel"].I, false);
            padlock.oneSided = !lk.Get("by_hand_from").IsNull;
            padlock.insidePoint = end + Vector3.up;
            padlock.outsidePoint = start + Vector3.up;
            padlock.checkedAtClosing = false;
        }

        // The fire escape: a walkable steel stair (a ramp, like the stairs inside) up to its landing, with a handrail on
        // the yard side and a balustrade round the landing.
        static void FireEscape(L1Json t)
        {
            Transform group = Group(t["name"].S, traversals);
            L1Json stair = PropOf("stair"), landing = PropOf("landing"), cage = PropOf("fence");
            Vector3 from = t["start"].V3, to = t["end"].V3;
            // The ramp fills the clear width between the cage panel and the wall behind the stair; the treads are the prop's.
            float cageX = cage["pos"].V3.x + cage["size"].V3.x * 0.5f;
            float wallX = stair["pos"].V3.x + (stair["pos"].V3.x - cageX);
            float treads = stair["size"].V3.x;
            Flight("Stair", group, from, to, treads, Climb, to.y / Mathf.Max(1, stair.Get("treads").IsNull ? 17 : stair["treads"].I));
            Transform ramp = group.Find("Stair/Ramp");
            ramp.GetComponent<BoxCollider>().size = new Vector3(wallX - cageX - 0.04f, 0.2f, ramp.GetComponent<BoxCollider>().size.z);

            Vector3 lp = landing["pos"].V3, ls = landing["size"].V3;
            float x0 = lp.x - ls.x * 0.5f, x1 = lp.x + ls.x * 0.5f, z0 = lp.z - ls.z * 0.5f, z1 = lp.z + ls.z * 0.5f;
            Box("Landing", group, new Vector3(x0, lp.y - 0.1f, z0), new Vector3(x1, lp.y, z1), Climb);
            float rail = ls.y;
            Box("Balustrade South", group, new Vector3(x0, lp.y, z0 - 0.04f), new Vector3(cageX, lp.y + rail, z0), Rail);
            Box("Balustrade West", group, new Vector3(x0 - 0.04f, lp.y, z0 - 0.04f), new Vector3(x0, lp.y + rail, z1), Rail);

            // Handrail on the open side, from where the cage panel ends to the landing: a sloped box, collider and all.
            float cageTop = cage["pos"].V3.z + cage["size"].V3.z * 0.5f;
            float t0 = Mathf.InverseLerp(from.z, to.z, cageTop);
            Vector3 r0 = new Vector3(cageX - 0.02f, Mathf.Lerp(from.y, to.y, t0), cageTop), r1 = new Vector3(cageX - 0.02f, to.y, to.z);
            Vector3 c = (r0 + r1) * 0.5f + Vector3.up * (rail * 0.5f);
            GameObject hand = Box("Handrail", group, -new Vector3(0.04f, rail, (r1 - r0).magnitude) * 0.5f, new Vector3(0.04f, rail, (r1 - r0).magnitude) * 0.5f, Rail);
            hand.transform.SetPositionAndRotation(c, Quaternion.LookRotation(r1 - r0, Vector3.up));
        }

        // A window link: the player climbs through, scripted, once every barrier on it is gone. The stair window is one
        // sash (glazing, by hand from the stairwell). The basement window is two barriers: the padlocked hinged grille
        // in the plinth, then the pane at the foot of the light shaft (glazing, by hand from the utility).
        static void WindowLink(L1Json t)
        {
            string name = t["name"].S;
            Vector3 start = t["start"].V3, end = t["end"].V3;
            L1Json opening = null;
            foreach (L1Json o in J["openings"].Items)
                if (J["jeweller"]["parts"].Items.Any(p => p.S == o["building"].S) && o["access"].S == "enter" && !o["kind"].S.StartsWith("door")
                    && Vector2.Distance(Closest(o["a"].XZ, o["b"].XZ, new Vector2(start.x, start.z)), new Vector2(start.x, start.z)) < 1.6f
                    && Mathf.Abs(o["sill"].F - start.y) < 1.5f)
                    opening = o;
            if (opening == null) { problems.Add($"Traversal {name}: no opening of the jeweller beside its start"); return; }

            Vector2 oa = opening["a"].XZ, ob = opening["b"].XZ;
            float sill = opening["sill"].F, head = opening["head"].F;
            Vector2 outward = new Vector2(start.x - end.x, start.z - end.z);
            Vector2 u = (ob - oa).normalized, n = new Vector2(-u.y, u.x);
            if (Vector2.Dot(n, outward) < 0f) n = -n;

            var waypoints = new List<Vector3> { start };
            Vector3 Over(Vector2 p, float y) => new Vector3(p.x, y, p.y);
            Vector2 onLine = Closest(oa, ob, new Vector2(end.x, end.z));
            bool barred = opening["kind"].S.Contains("barred");
            if (!barred)
            {
                // Over the sill: the feet rise to just under it, so the body passes the opening (the climb is scripted).
                float through = Mathf.Clamp((sill + head) * 0.5f - 0.5f, sill, head - 0.6f);
                waypoints.Add(Over(onLine + n * 0.35f, through));
                waypoints.Add(Over(onLine - n * 0.35f, through));
            }

            TraversalLink link = Link(name, traversals, 0.4f);
            var opens = new List<Door>();
            var barriers = new List<Lock>();
            Transform holder = link.transform;

            // The grille or sash in the wall opening: hinged at its west (or south) end; the grille opens out, the sash in.
            // A grille hangs on the facade's outer face, so it can be reached from the pavement; a sash sits in the wall.
            Vector2 face = barred ? n * (half + 0.03f) : Vector2.zero;
            Door leaf = HangLeaf(barred ? "Grille" : "Sash", holder, oa + face, ob + face, sill, head, barred ? n : -n, barred ? Climb : Glass);
            opens.Add(leaf);
            L1Json lk = t.Get("lock"), glazing = t.Get("glazing");
            if (!lk.IsNull)
            {
                Lock grille = JewellerBuilder.AddLock(link.gameObject, lk["tier"].I, lk["keyLevel"].I, false);
                barriers.Add(grille);
            }

            if (!glazing.IsNull && barred)
            {
                // The pane behind the grille, from the basement floor's window row: hinged at its head, opening inwards.
                L1Json pane = null;
                foreach (Storey s in storeys)
                    foreach (L1Json w in s.data["windows"].Items)
                        if (w.Get("opening").Str() == opening["id"].S && w.Has("pane")) pane = w["pane"];
                if (pane == null) { problems.Add($"Traversal {name}: no pane in the floors' window rows"); return; }
                Vector2 pa = pane["a"].XZ, pb = pane["b"].XZ;
                float ps = pane["sill"].F, ph = pane["head"].F;
                Vector2 pu = (pb - pa).normalized;
                var root = new Vector3(pa.x + pu.x * 0.02f, ph, pa.y + pu.y * 0.02f);
                float paneWidth = (pb - pa).magnitude - 0.04f;
                Quaternion rot = Quaternion.LookRotation(new Vector3(n.x, 0f, n.y), Vector3.up);
                Vector3 right = rot * Vector3.right;
                float hand = Vector3.Dot(new Vector3(pu.x, 0f, pu.y), right) >= 0f ? 1f : -1f;
                Door paneDoor = Flap("Basement Pane", holder, root, rot, new Vector3(hand * paneWidth * 0.5f, -(ph - ps) * 0.5f, 0f),
                    new Vector3(paneWidth, ph - ps - 0.02f, 0.03f), Vector3.right, 90f, false, Glass);
                paneDoor.label = "pane";
                Lock paneLock = JewellerBuilder.AddLock(paneDoor.gameObject, 1, 0, true);
                MakeOneSided(paneLock, glazing, end, start);
                barriers.Add(paneLock);
                opens.Add(paneDoor);
                End(paneDoor.leaf.gameObject, link, TraversalEnd.Side.End, "Climb out through the window");
                // The pane sits on a ledge at the shaft's foot.
                Vector2 pn = new Vector2(-pu.y, pu.x);
                if (Vector2.Dot(pn, n) > 0f) pn = -pn;
                OBox("Shaft Ledge", holder, pa, pb, ps - 0.05f, ps, -0.12f, 0f, Wall);
                // Crouched through the grille, down the shaft behind it, through the pane and down to the utility floor.
                Vector2 paneMid = Closest(pa, pb, new Vector2(end.x, end.z));
                waypoints.Add(Over(onLine + n * 0.3f, start.y));
                waypoints.Add(Over(onLine - n * 0.02f, sill));
                waypoints.Add(Over(paneMid - pn * 0.05f, (ps + ph) * 0.5f - 0.4f));
                waypoints.Add(Over(paneMid + pn * 0.35f, ps - 0.6f));
                End(leaf.leaf.gameObject, link, TraversalEnd.Side.Start, "Open the grille and climb in");
            }
            else if (!glazing.IsNull)
            {
                Lock sash = JewellerBuilder.AddLock(leaf.gameObject, 1, 0, true);
                MakeOneSided(sash, glazing, end, start);
                barriers.Add(sash);
                var e = leaf.leaf.gameObject.AddComponent<TraversalEnd>();
                e.link = link;
                e.side = TraversalEnd.Side.ByNormal;
                e.startSideNormal = new Vector3(n.x, 0f, n.y);
                e.prompt = "Climb through the window";
            }

            waypoints.Add(end);
            link.waypoints = waypoints.ToArray();
            link.opens = opens.ToArray();
            link.barriers = barriers.ToArray();
            if (barriers.Count == 0) problems.Add($"Traversal {name}: no barrier");
        }

        static void MakeOneSided(Lock padlock, L1Json glazing, Vector3 inside, Vector3 outside)
        {
            if (glazing.Get("by_hand_from").IsNull) return;
            padlock.oneSided = true;
            padlock.checkedAtClosing = false;    // GDD 13.3: windows are not checked at closing
            padlock.insidePoint = inside + Vector3.up;
            padlock.outsidePoint = outside + Vector3.up;
        }

        // A leaf in a window opening: vertical hinge at the opening's first end, opening towards `into`.
        static Door HangLeaf(string name, Transform parent, Vector2 a, Vector2 b, float sill, float head, Vector2 into, Material m)
        {
            Door door = Hang(name, parent, a, b, sill, head - sill, a.x < b.x ? "west" : "south", into, m);
            door.doorway = false;
            door.label = name.ToLowerInvariant();
            return door;
        }

        // The shop window: laminated, smashed by the crowbar for reach (GlassPane); never a way in.
        static void ShopWindow(L1Json t)
        {
            string opening = t.Get("opening").Str("");
            foreach (Cut c in cuts)
            {
                if (c.glassParent == null || c.glass == null || c.id != opening) continue;
                WholePane(c);
                c.glass.name = "Pane";
                c.glass.AddComponent<GlassPane>().pane = c.glass.GetComponent<Collider>();
                return;
            }

            problems.Add($"Traversal {t["name"].S}: no shop window glass was built");
        }

        // The window displays behind the shop windows (floors' window rows): a bed from a to b on the window's line, depth
        // into the room from the wall's inner face, and a back up to the window head where the display is closed-backed
        // (the shop window O03); the canal window's display (O12, since 30-11) is open-backed, so the showroom is seen.
        static void BuildDisplay()
        {
            foreach (Storey s in storeys)
            foreach (L1Json w in s.data["windows"].Items)
            {
                if (!w.Has("display")) continue;
                L1Json d = w["display"];
                L1Json opening = J["openings"].Items.FirstOrDefault(o => o["id"].S == w["opening"].S);
                if (opening == null) { problems.Add($"Display {w["name"].S}: no opening {w["opening"].S}"); continue; }
                Vector2 a = d["a"].XZ, b = d["b"].XZ, u = (b - a).normalized, left = new Vector2(-u.y, u.x);
                float side = RoomAt(s, (a + b) * 0.5f + left * 0.5f) != null ? 1f : -1f;
                float bed = d["bed_y"].F, n0 = half, n1 = half + d["depth"].F;
                Transform group = Group(w["name"].S == "Shop window" ? "Window Display" : w["name"].S + " Display", s.parent);
                OBox("Display Bed", group, a, b, s.y, s.y + bed, side > 0f ? n0 : -n1, side > 0f ? n1 : -n0, Prop);
                if (d.Get("back").IsNull || d["back"].B)
                    OBox("Display Back", group, a, b, s.y + bed, opening["head"].F, side > 0f ? n1 - 0.05f : -n1, side > 0f ? n1 : 0.05f - n1, Prop);
            }
        }

        // The showroom fit-out of 30-11 (jeweller.furniture): one grey-box box with collision per piece, so the NavMesh, the
        // aisle tests and a walk feel the furniture; the art wave dresses them.
        static void BuildFurniture()
        {
            if (!J["jeweller"].Has("furniture")) return;
            foreach (L1Json f in J["jeweller"]["furniture"].Items)
            {
                string name = f["name"].S;
                Storey s = storeys.FirstOrDefault(o => o.id == f["floor"].S);
                if (s == null) { problems.Add($"Furniture {name}: no storey {f["floor"].S}"); continue; }
                L1Json r = f["rect"];
                Rect rect = Rect.MinMaxRect(r[0].F, r[1].F, r[2].F, r[3].F);
                RoomDef room = RoomAt(s, rect.center);
                if (room == null || room.name != f["room"].S) problems.Add($"Furniture {name}: its middle is not in {f["room"].S}");
                Transform group = s.parent.Find("Furniture") ?? Group("Furniture", s.parent);
                Box(name, group, new Vector3(rect.xMin, s.y, rect.yMin), new Vector3(rect.xMax, s.y + f["height"].F, rect.yMax), FurnitureMat);
            }
        }

        // ================================================================ room volumes

        static void BuildInteriorVolumes()
        {
            var done = new HashSet<string>();
            foreach (Storey s in storeys)
            foreach (RoomDef r in s.rooms)
            {
                // A room of the same name and plan on the storey above is the same room (the stairwell): one volume.
                Storey topStorey = s;
                foreach (Storey o in storeys)
                    if (o.index > topStorey.index && o.rooms.Exists(x => x.name == r.name && x.rect == r.rect)) topStorey = o;
                if (!done.Add(r.name)) continue;
                AddVolumes(r.name, Strips(r.poly, null, 0.25f), s.y, topStorey.top - 0.05f, Access(r.zone));
            }
        }

        static ZoneAccess Access(string zone) => zone == "public" ? ZoneAccess.Public : zone == "secure" ? ZoneAccess.Secure : ZoneAccess.Staff;

        static void AddVolumes(string name, List<Rect> rects, float floorY, float topY, ZoneAccess access)
        {
            if (rects.Count == 0) { problems.Add($"Room {name}: no area"); return; }
            Rect biggest = rects.OrderByDescending(r => r.width * r.height).First();
            foreach (Rect r in rects)
            {
                RoomVolume v = Volume(name, roomsGroup, new Vector3(r.xMin, floorY - 0.05f, r.yMin), new Vector3(r.xMax, topY, r.yMax),
                    new Vector3(biggest.center.x, floorY, biggest.center.y));
                v.access = access;
                if (!firstVolume.ContainsKey(name)) firstVolume[name] = v;
            }
        }

        // Each room's anchor: a free standing point on its floor, nearest its largest part's centre.
        static void PlaceAnchors()
        {
            var byName = new Dictionary<string, List<RoomVolume>>();
            foreach (RoomVolume v in roomsGroup.GetComponentsInChildren<RoomVolume>())
            {
                if (!byName.TryGetValue(v.roomName, out var list)) byName[v.roomName] = list = new List<RoomVolume>();
                list.Add(v);
            }

            foreach (var pair in byName)
            {
                if (pair.Key == "Fire Escape") continue;     // one anchor per part, set with its volumes
                Vector3 want = pair.Value[0].anchor;
                Vector3? best = null;
                float bestDistance = float.MaxValue;
                foreach (RoomVolume v in pair.Value)
                {
                    Bounds b = v.bounds;
                    float floorY = want.y;
                    for (float x = b.min.x + 0.45f; x <= b.max.x - 0.45f + 1e-4f; x += 0.25f)
                    for (float z = b.min.z + 0.45f; z <= b.max.z - 0.45f + 1e-4f; z += 0.25f)
                    {
                        float d = (new Vector2(x, z) - new Vector2(want.x, want.z)).sqrMagnitude;
                        if (d >= bestDistance) continue;
                        if (!Physics.Raycast(new Vector3(x, floorY + 1.2f, z), Vector3.down, out RaycastHit hit, 1.6f, ~0, QueryTriggerInteraction.Ignore)) continue;
                        if (Mathf.Abs(hit.point.y - floorY) > 0.13f) continue;
                        Vector3 feet = hit.point;
                        if (Physics.CheckCapsule(feet + Vector3.up * 0.42f, feet + Vector3.up * 1.5f, 0.36f, ~(1 << PlayerFactory.PlayerLayer), QueryTriggerInteraction.Ignore)) continue;
                        best = feet;
                        bestDistance = d;
                    }
                }

                if (best == null) { problems.Add($"Room {pair.Key}: no free floor for its anchor"); continue; }
                foreach (RoomVolume v in pair.Value) v.anchor = best.Value;
            }
        }

        // The plan board (PR #177) makes a sheet per storey from RoomVolume.All: a volume starts at most 0.25 m below its
        // floor, its anchor stands on that floor, and no walkable volume is named Roof.
        static void CheckVolumesForTheBoard()
        {
            foreach (RoomVolume v in roomsGroup.GetComponentsInChildren<RoomVolume>())
            {
                Storey s = storeys.OrderBy(o => Mathf.Abs(o.y - (v.bounds.min.y + 0.05f))).First();
                float below = s.y - v.bounds.min.y;
                if (below > 0.25f + Eps || below < -0.05f - Eps) problems.Add($"Room volume {v.roomName}: starts {below:0.00} m below the {s.id} floor");
                if (Mathf.Abs(v.anchor.y - s.y) > 0.15f) problems.Add($"Room volume {v.roomName}: anchor at {v.anchor.y:0.00} m, not on the {s.id} floor");
                if (v.roomName.StartsWith("Roof")) problems.Add($"Room volume {v.roomName}: a walkable volume must not be named Roof");
            }
        }

        // ================================================================ outside: ground, quay, canal

        static void BuildGround()
        {
            Transform ground = Group("Ground", outside);
            foreach (L1Json g in J["ground"].Items)
            {
                string id = g["id"].S, kind = g["kind"].S;
                if (kind == "water") continue;
                List<Vector2> poly = CCW(g["polygon"].Polygon);
                float y = g["y"].F;
                bool far = IsFarBank(g);
                bool reach = g["access"].S != "see";
                Transform parent = far ? farBank : reach ? ground : ring;
                Material m = kind == "road" ? Road : kind == "bays" ? Bays : kind == "yard" ? Yard : kind == "works" ? WorksGround : Pavement;
                float bottom = far ? -2.25f : y - slab;
                // A bay marked inside a carriageway is paint on it: 3 mm proud and without a collider of its own.
                bool paint = kind == "bays" && OverlapsAnother(g, poly);
                Prism($"{id} {g["name"].S}", parent, poly, paint ? y + 0.003f : bottom, paint ? y + 0.006f : y, m, reach && !paint && !far);
            }

            // Under the playable ground, 2 cm below the carriageway: closes any gap the ground polygons leave.
            Prism("Ground fill", ground, CCW(BoundaryPolygon()), -0.35f, J["ground"].Items.Where(g => g["kind"].S == "road").Min(g => g["y"].F) - 0.02f, Road, true);
        }

        static bool OverlapsAnother(L1Json g, List<Vector2> poly)
        {
            Vector2 c = Centroid(poly);
            foreach (L1Json o in J["ground"].Items)
                if (o["id"].S != g["id"].S && o["kind"].S == "road" && Mathf.Abs(o["y"].F - g["y"].F) < 0.01f && InPolygon(CCW(o["polygon"].Polygon), c))
                    return true;
            return false;
        }

        static void BuildQuayAndCanal()
        {
            Transform quay = Group("Quay", outside);
            L1Json q = J["streets"]["quay"];
            float coping = q["coping_y"].F, water = q["water_y"].F, railH = q["railing_height"].F;
            List<Vector2> edge = q["coping_outer"].Polygon;
            List<Vector2> playable = BoundaryPolygon();
            for (int i = 0; i + 1 < edge.Count; i++)
            {
                Vector2 d = (edge[i + 1] - edge[i]).normalized, mid = (edge[i] + edge[i + 1]) * 0.5f;
                float land = InPolygon(playable, mid + new Vector2(-d.y, d.x) * 0.8f) ? 1f : -1f;
                // Under the walkway slab: the slab's own edge is the coping face from its underside up.
                OBox("Quay Wall", quay, edge[i], edge[i + 1], water - 0.3f, coping - slab, 0f, 0.6f * land, QuayWall);
            }

            List<Vector2> rail = q["railing"].Polygon;
            for (int i = 0; i + 1 < rail.Count; i++)
            {
                OBox("Railing Top", quay, rail[i], rail[i + 1], railH - 0.05f, railH, -0.025f, 0.025f, Rail, false);
                OBox("Railing Mid", quay, rail[i], rail[i + 1], railH * 0.5f - 0.02f, railH * 0.5f + 0.02f, -0.015f, 0.015f, Rail, false);
            }

            foreach (L1Json g in J["ground"].Items)
            {
                if (g["kind"].S != "water") continue;
                Transform parent = IsFarBank(g) ? farBank : Group("Canal", outside);
                Prism($"{g["id"].S} {g["name"].S}", parent, CCW(g["polygon"].Polygon), g["y"].F - 0.05f, g["y"].F, Water, false);
            }
        }

        static bool IsFarBank(L1Json item)
        {
            string id = item["id"].S, source = item.Get("source").Str();
            return farBankIds.Contains(id) || source.StartsWith("view_") || source.StartsWith("carried round");
        }

        // ================================================================ buildings

        static void BuildBuildings()
        {
            Transform built = Group("Buildings", outside);
            var parts = new HashSet<string>(J["jeweller"]["parts"].Items.Select(p => p.S));
            foreach (L1Json b in J["buildings"].Items)
            {
                string id = b["id"].S;
                if (parts.Contains(id)) continue;
                bool far = IsFarBank(b);
                bool playable = !far && TouchesBoundary(b);
                Transform parent = far ? farBank : playable ? built : ring;
                Transform group = Group($"{id} {b["name"].S}", parent);
                List<Vector2> fp = CCW(b["footprint"].Polygon);
                float baseY = b.Num("base_y", 0f), eaves = b["eaves"].F;
                Material m = MaterialOf(b["material"].S);

                if (b["roof"]["shape"].S.StartsWith("embankment")) Viaduct(b, group, fp, baseY, eaves, m);
                else
                {
                    Prism("Walls", group, fp, baseY, eaves, m, false);
                    BuildRoofOf(b, group, fp, eaves);
                    if (playable)
                        for (int i = 0; i < fp.Count; i++)
                            OBound("Collider", group, fp[i], fp[(i + 1) % fp.Count], baseY - 0.2f, eaves, 0f, 0.3f);
                }

                foreach (L1Json o in J["openings"].Items)
                {
                    if (o["building"].S != id || o["kind"].S == "arch" && id == "B15") continue;
                    Panel(o, far ? farBank : group, fp);
                }
            }
        }

        static bool TouchesBoundary(L1Json b)
        {
            List<Vector2> fp = b["footprint"].Polygon;
            foreach (L1Json s in J["boundary"]["segments"].Items)
            {
                Vector2 a = s["from"].XZ, c = s["to"].XZ;
                foreach (Vector2 p in fp)
                    if (DistanceToSegment(p, a, c) < 0.05f) return true;
                for (int i = 0; i < fp.Count; i++)
                    if (DistanceToSegment(a, fp[i], fp[(i + 1) % fp.Count]) < 0.05f) return true;
            }

            return false;
        }

        static Material MaterialOf(string description)
        {
            string d = description.ToLowerInvariant();
            if (d.StartsWith("ashlar") || d.StartsWith("pale ashlar")) return Ashlar;
            if (d.Contains("render") || d.StartsWith("white") || d.StartsWith("pale")) return Render;
            return Brick;
        }

        static void BuildRoofOf(L1Json b, Transform parent, List<Vector2> fp, float eaves)
        {
            L1Json roof = b["roof"];
            string shape = roof["shape"].S;
            float ridgeY = b["ridge"].F;
            Vector2 r0, r1;
            if (shape == "flat" || shape.StartsWith("humpback") || ridgeY <= eaves + Eps)
            {
                float top = roof.Num("top", eaves);
                if (top > eaves + Eps) Prism("Roof", parent, fp, eaves, top, RoofMat, false);
                return;
            }

            if (roof.Has("ridge")) { r0 = roof["ridge"][0].XZ; r1 = roof["ridge"][1].XZ; }
            else
            {
                // No ridge in the data: along the middle of the quad, between the midpoints of its two shorter sides.
                int k = (fp[1] - fp[0]).magnitude < (fp[2] - fp[1]).magnitude ? 0 : 1;
                r0 = (fp[k] + fp[k + 1]) * 0.5f;
                r1 = (fp[(k + 2) % 4] + fp[(k + 3) % 4]) * 0.5f;
            }

            RoofMesh("Roof", parent, fp, eaves, ridgeY, r0, r1);
            if (!roof.Has("chimneys")) return;
            foreach (L1Json c in roof["chimneys"].Items)
            {
                Vector2 p = c["pos"].XZ;
                Vector3 size = c["size"].V3;
                float top = c.Num("top", ridgeY + size.y);
                Box("Chimney", parent, new Vector3(p.x - size.x * 0.5f, eaves, p.y - size.z * 0.5f), new Vector3(p.x + size.x * 0.5f, top, p.y + size.z * 0.5f), Brick, false);
            }
        }

        // The railway viaduct: the embankment cut at its two arches into solid pieces (road arch and canal arch open to
        // their crowns, as rectangles), a parapet on the west face and the crest behind it.
        static void Viaduct(L1Json b, Transform group, List<Vector2> fp, float baseY, float eaves, Material m)
        {
            L1Json roof = b["roof"];
            float parapet = roof["parapet_top"].F;
            // The west face is the footprint edge nearest the block.
            Vector2 block = Centroid(CCW(BoundaryPolygon()));
            int west = 0;
            for (int i = 0; i < fp.Count; i++)
                if (DistanceToSegment(block, fp[i], fp[(i + 1) % fp.Count]) < DistanceToSegment(block, fp[west], fp[(west + 1) % fp.Count])) west = i;
            int i0 = west, i1 = (west + 1) % fp.Count;
            if (fp[i0].y > fp[i1].y) { int t = i0; i0 = i1; i1 = t; }
            Vector2 w0 = fp[i0], w1 = fp[i1];
            int beside = (i0 + 1) % fp.Count == i1 ? (i0 + fp.Count - 1) % fp.Count : (i0 + 1) % fp.Count;
            Vector2 depth = fp[beside] - w0;
            float XAt(float z) => Mathf.Lerp(w0.x, w1.x, Mathf.InverseLerp(w0.y, w1.y, z));

            var arches = new List<(float z0, float z1, float sill, float head)>();
            foreach (L1Json o in J["openings"].Items)
                if (o["building"].S == b["id"].S && o["kind"].S == "arch")
                    arches.Add((Mathf.Min(o["a"].XZ.y, o["b"].XZ.y), Mathf.Max(o["a"].XZ.y, o["b"].XZ.y), o["sill"].F, o["head"].F));
            arches.Sort((p, q) => p.z0.CompareTo(q.z0));

            float zPrev = w0.y;
            var pieces = new List<(float z0, float z1, float y0, float y1)>();
            foreach (var a in arches)
            {
                pieces.Add((zPrev, a.z0, Mathf.Min(baseY, -2.2f), eaves));
                pieces.Add((a.z0, a.z1, a.head, eaves));
                zPrev = a.z1;
            }

            pieces.Add((zPrev, w1.y, Mathf.Min(baseY, -2.2f), eaves));
            foreach (var p in pieces)
            {
                var quad = new List<Vector2>
                {
                    new Vector2(XAt(p.z0), p.z0), new Vector2(XAt(p.z0), p.z0) + depth, new Vector2(XAt(p.z1), p.z1) + depth, new Vector2(XAt(p.z1), p.z1),
                };
                Prism("Embankment", group, CCW(quad), p.y0, p.y1, m, true);
            }

            OBox("Parapet", group, w0, w1, eaves, parapet, 0f, 0.45f * Mathf.Sign(Cross(w1 - w0, depth)), m, false);
            Vector2 back = depth.normalized * 1.2f;
            var crest = new List<Vector2> { w0 + back, w0 + depth, w1 + depth, w1 + back };
            Prism("Crest", group, CCW(crest), eaves, b["ridge"].F, M("Ballast", new Color(0.36f, 0.34f, 0.32f)), false);
        }

        // An opening of a neighbour as a flat panel 5 mm proud of its facade.
        static void Panel(L1Json o, Transform parent, List<Vector2> fp)
        {
            Vector2 a = o["a"].XZ, b = o["b"].XZ;
            float y0 = o["sill"].F, y1 = o["head"].F;
            Vector2 c = Centroid(fp), mid = (a + b) * 0.5f;
            Vector2 n = new Vector2(-(b - a).normalized.y, (b - a).normalized.x);
            float side = Vector2.Dot(mid - c, n) > 0f ? 1f : -1f;
            string kind = o["kind"].S;
            Material m = kind.StartsWith("door") || kind.Contains("boarded") || kind == "arch" ? DoorPanel : kind.Contains("shop") ? ShopPanel : WindowPanel;
            OBox($"{o["id"].S} {o["name"].S}", parent, a, b, y0, y1, side > 0 ? 0.005f : -0.035f, side > 0 ? 0.035f : -0.005f, m, false);
        }

        // ================================================================ props and vehicles

        static readonly HashSet<string> Blocking = new HashSet<string>
        {
            "lamp post", "bus shelter", "bench", "litter bin", "bollard", "cycle stand", "pole", "table", "chair", "planter",
            "condenser", "bin 1100 l", "fence", "clutter", "excavator", "railing post",
        };

        static readonly HashSet<string> SetDressing = new HashSet<string> { "trench", "spoil", "pallet", "plank" };

        static void BuildProps()
        {
            Transform props = Group("Props", outside);
            foreach (L1Json p in J["props"].Items)
            {
                string kind = p["kind"].S, id = p["id"].S;
                if (kind == "stair" || kind == "landing" || kind == "gate") continue;    // the fire escape and its gate
                bool far = IsFarBank(p);
                Transform parent = far ? farBank : SetDressing.Contains(kind) ? ring : kind == "wall lamp" && p["pos"].V3.x > 18f ? ring : props;
                Vector3 pos = p["pos"].V3, size = p["size"].V3;
                float yaw = p["yaw"].F;
                bool collide = !far && Blocking.Contains(kind);
                string name = $"{id} {p["name"].S}";
                Transform g = Group(name, parent);
                if (size.y < 0f) { pos.y += size.y; size.y = -size.y; }

                switch (kind)
                {
                    case "lamp post":
                        Part(g, pos, yaw, new Vector3(0f, 0f, 0f), new Vector3(0.15f, size.y, 0.15f), Rail, collide);
                        Part(g, pos, yaw, new Vector3(0f, size.y - 0.3f, 0f), new Vector3(size.x, 0.3f, size.z), Lamp, false);
                        break;
                    case "bus shelter":
                        Part(g, pos, yaw, new Vector3(0f, size.y - 0.1f, 0f), new Vector3(size.x, 0.1f, size.z), MeshFence, false);
                        Part(g, pos, yaw, new Vector3(-size.x * 0.5f + 0.03f, 0f, 0f), new Vector3(0.06f, size.y - 0.1f, size.z), Glass, collide);
                        foreach (float e in new[] { -1f, 1f })
                            Part(g, pos, yaw, new Vector3(-size.x * 0.25f, 0f, e * (size.z * 0.5f - 0.03f)), new Vector3(size.x * 0.5f, size.y - 0.1f, 0.06f), Glass, collide);
                        break;
                    case "tree":
                        Part(g, pos, yaw, Vector3.zero, new Vector3(0.5f, size.y * 0.4f, 0.5f), DoorPanel, false);
                        Part(g, pos, yaw, new Vector3(0f, size.y * 0.3f, 0f), new Vector3(size.x, size.y * 0.7f, size.z), Tree, false);
                        break;
                    case "excavator":
                        Part(g, pos, yaw, Vector3.zero, new Vector3(size.x, size.y * 0.35f, size.z * 0.6f), Machine, collide);
                        Part(g, pos, yaw, new Vector3(0f, size.y * 0.35f, -size.z * 0.1f), new Vector3(size.x * 0.8f, size.y * 0.65f, size.z * 0.3f), Machine, collide);
                        Part(g, pos, yaw, new Vector3(0f, 0f, size.z * 0.35f), new Vector3(0.4f, size.y * 0.5f, size.z * 0.3f), Machine, collide);
                        break;
                    default:
                        Material m = kind == "wall lamp" ? Lamp : kind == "railing post" || kind == "fence" ? Rail : kind == "bin 1100 l" ? M("Bin", new Color(0.24f, 0.36f, 0.27f))
                            : kind == "wall" ? Brick : kind == "narrowboat" ? M("Boat", new Color(0.2f, 0.32f, 0.26f)) : kind == "awning" ? M("Awning", new Color(0.34f, 0.18f, 0.16f))
                            : kind == "trench" ? M("Trench", new Color(0.12f, 0.1f, 0.08f)) : Prop;
                        Part(g, pos, yaw, Vector3.zero, size, m, collide);
                        break;
                }
            }
        }

        // A box of a prop: offset is the base centre of the part in the prop's own frame, size its extent before the yaw.
        static GameObject Part(Transform parent, Vector3 basePos, float yaw, Vector3 offset, Vector3 size, Material m, bool collider)
        {
            Quaternion r = Quaternion.Euler(0f, yaw, 0f);
            GameObject box = Box("Part", parent, -size * 0.5f, size * 0.5f, m, collider);
            box.transform.SetPositionAndRotation(basePos + r * (offset + Vector3.up * size.y * 0.5f), r);
            return box;
        }

        static void BuildVehicles()
        {
            Transform group = Group("Vehicles", outside);
            foreach (L1Json v in J["vehicles"].Items)
            {
                Transform g = Group($"{v["id"].S} {v["name"].S}", group);
                Vector3 pos = v["pos"].V3, size = v["size"].V3;
                float yaw = v["yaw"].F;
                bool van = v["kind"].S == "van";
                float body = van ? size.y : size.y * 0.55f;
                Part(g, pos, yaw, new Vector3(0f, 0.15f, 0f), new Vector3(size.x, body - 0.15f, size.z), Vehicle, true);
                if (!van) Part(g, pos, yaw, new Vector3(0f, body, -size.z * 0.05f), new Vector3(size.x * 0.9f, size.y - body, size.z * 0.55f), WindowPanel, true);
            }
        }

        // ================================================================ boundary

        // LEVEL_L1 11: every segment of the playable polygon that is not one of the jeweller's own walls gets a collider
        // of its height on its line, outside the polygon; the visible barriers stand on it (railing, works, boom).
        static void BuildBoundary()
        {
            Transform group = Group("Boundary", outside);
            List<Vector2> poly = BoundaryPolygon();
            float winding = SignedArea(poly) > 0f ? 1f : -1f;      // +1: anticlockwise, the inside on the left
            int index = 0;
            foreach (L1Json s in J["boundary"]["segments"].Items)
            {
                index++;
                if (s["own_building"].B) continue;
                Vector2 a = s["from"].XZ, b = s["to"].XZ;
                float h = s["height"].F;
                string id = s.Get("boundary_id").Str("X");
                // Outside is on the right of an anticlockwise polygon: negative left-normal offsets.
                float n0 = winding > 0f ? -0.3f : 0f, n1 = winding > 0f ? 0f : 0.3f;
                OBound($"{id} {index:00} {s["barrier"].S}", group, a, b, -0.4f, h, n0, n1);
                string barrier = s["barrier"].S;
                if (barrier.StartsWith("water-filled") || barrier.StartsWith("mesh panel")) Works(group, a, b, barrier, n0 + n1);
                else if (barrier.StartsWith("boom")) Boom(group, a, b, -(n0 + n1) * 0.5f / 0.15f);
            }
        }

        static List<Vector2> BoundaryPolygon()
        {
            var poly = new List<Vector2>();
            foreach (L1Json s in J["boundary"]["segments"].Items) poly.Add(s["from"].XZ);
            return poly;
        }

        // Roadworks on the barrier line: water-filled barriers in front, mesh panels behind (2.0 m) on the outer side.
        static void Works(Transform parent, Vector2 a, Vector2 b, string barrier, float outward)
        {
            float o = Mathf.Sign(outward);
            if (barrier.StartsWith("water-filled"))
                OBox("Water-filled barriers", parent, a, b, -0.12f, 1.0f, -0.25f * o, 0.25f * o, Barrier, true);
            OBox("Mesh panels", parent, a, b, 0f, 2.0f, 0.3f * o, 0.34f * o, MeshFence, true);
            if (barrier.Contains("orange")) OBox("Orange mesh", parent, a, b, 0.1f, 1.0f, 0.27f * o, 0.3f * o, M("Orange", new Color(0.95f, 0.45f, 0.1f)), false);
        }

        // The underpass barrier: two posts and a red and white boom at 0.95 m with guard-rail panels under it, 0.2 m in
        // front of the portal (LEVEL_L1 11, X04).
        static void Boom(Transform parent, Vector2 a, Vector2 b, float towardsInside)
        {
            L1Json x04 = null;
            foreach (L1Json x in J["boundaries"].Items) if (x["id"].S == "X04") x04 = x;
            float boomY = x04 != null ? x04["elements"].Num("boom_y", 0.95f) : 0.95f;
            Vector2 n = new Vector2(-(b - a).normalized.y, (b - a).normalized.x) * Mathf.Sign(towardsInside) * 0.2f;
            foreach (Vector2 p in new[] { a, b })
                Box("Boom Post", parent, new Vector3(p.x + n.x - 0.1f, -0.12f, p.y + n.y - 0.1f), new Vector3(p.x + n.x + 0.1f, boomY + 0.2f, p.y + n.y + 0.1f), MeshFence, true);
            OBox("Boom", parent, a + n, b + n, boomY - 0.06f, boomY + 0.06f, -0.06f, 0.06f, Barrier, true);
            OBox("Guard rail panels", parent, a + n * 1.1f, b + n * 1.1f, 0f, boomY - 0.15f, -0.03f, 0.03f, MeshFence, true);
        }

        // ================================================================ backdrop

        static void BuildBackdropItems()
        {
            foreach (L1Json k in J["backdrop"].Items)
            {
                Vector3 pos = k["pos"].V3, size = k["size"].V3;
                if (size.x <= 0f || size.y <= 0f) continue;         // the sky is the camera's clear colour
                bool far = IsFarBank(k);
                string name = $"{k["id"].S} {k["name"].S}";
                string what = (k["name"].S + " " + k.Get("material").Str()).ToLowerInvariant();
                Material m = what.Contains("tree") || what.Contains("oak") || what.Contains("hedge") || what.Contains("foliage") ? Tree
                    : what.Contains("church") ? QuayWall : Haze;
                Box(name, far ? farBank : ring, new Vector3(pos.x - size.x * 0.5f, pos.y, pos.z - size.z * 0.5f), new Vector3(pos.x + size.x * 0.5f, pos.y + size.y, pos.z + size.z * 0.5f), m, false);
            }

            // No collision anywhere in the backdrop.
            foreach (Collider c in level.Find("Backdrop").GetComponentsInChildren<Collider>(true)) UnityEngine.Object.DestroyImmediate(c);
        }

        // ================================================================ outside volumes

        // Street: the playable polygon less the yard; Yard: the yard less the fire escape's foot; Fire Escape: the stair
        // inside its gate and cage, and the landing (above the yard).
        static void BuildOutsideVolumes()
        {
            L1Json yard = J["ground"].Items.First(g => g["kind"].S == "yard");
            Rect yardRect = Bounds2(yard["polygon"].Polygon);
            L1Json gate = PropOf("gate"), cage = PropOf("fence"), landing = PropOf("landing");
            float cageX = cage["pos"].V3.x + cage["size"].V3.x * 0.5f;
            float gateZ = gate["pos"].V3.z;
            Vector3 lp = landing["pos"].V3, ls = landing["size"].V3;
            float landingZ0 = lp.z - ls.z * 0.5f;
            var escape = Rect.MinMaxRect(cageX, gateZ, yardRect.xMax, landingZ0);
            var deck = Rect.MinMaxRect(lp.x - ls.x * 0.5f, landingZ0, lp.x + ls.x * 0.5f, yardRect.yMax);

            // The street's volumes start at the carriageway (the plan board reads a storey from where its rooms start).
            float road = J["ground"].Items.Where(g => g["kind"].S == "road" && g["access"].S != "see").Min(g => g["y"].F);
            AddVolumes("Street", Strips(CCW(BoundaryPolygon()), new List<Rect> { yardRect }, 0.25f), road, 9f, ZoneAccess.Public);
            AddVolumes("Yard", Strips(RectPoly(yardRect), new List<Rect> { escape }, 0.25f), 0f, lp.y - 0.25f, ZoneAccess.Public);
            AddVolumes("Fire Escape", new List<Rect> { escape }, 0f, 9f, ZoneAccess.Staff);
            AddVolumes("Fire Escape", new List<Rect> { deck }, lp.y, 9f, ZoneAccess.Staff);
            // Fire Escape spans two storeys: each part keeps an anchor on its own floor (the stair's foot inside the gate,
            // the landing's middle), so the plan board puts each on its sheet.
            Vector3 foot = J["jeweller"]["traversals"].Items.First(t => t["kind"].S.StartsWith("stair"))["start"].V3;
            foreach (RoomVolume v in roomsGroup.GetComponentsInChildren<RoomVolume>())
                if (v.roomName == "Fire Escape")
                    v.anchor = v.bounds.min.y < lp.y - 1f ? new Vector3(foot.x, foot.y, (gateZ + foot.z) * 0.5f) : new Vector3(deck.center.x, lp.y, deck.center.y);
        }

        // ================================================================ layout, scouting, starts, entries, getaway

        static L1Layout BuildLayout(string text)
        {
            var layout = new GameObject("Layout").AddComponent<L1Layout>();
            layout.transform.SetParent(level, false);
            layout.sourceHash = L1Layout.Hash(text);

            var segments = new List<L1Layout.Segment>();
            foreach (L1Json s in J["boundary"]["segments"].Items)
                segments.Add(new L1Layout.Segment
                {
                    id = s.Get("boundary_id").Str(""), from = s["from"].XZ, to = s["to"].XZ, height = s["height"].F,
                    ownBuilding = s["own_building"].B, barrier = s["barrier"].S,
                });
            layout.boundary = segments.ToArray();

            L1Json st = J["starts"];
            layout.dayStart = new L1Layout.Stand { name = "Day Start", position = st["day"]["pos"].V3, yaw = st["day"]["yaw"].F };
            layout.nightStart = new L1Layout.Stand { name = "Night Start", position = st["night"]["pos"].V3, yaw = st["night"]["yaw"].F };

            var ways = new List<L1Layout.Way>();
            foreach (Storey s in storeys)
            foreach (L1Json d in s.data["doors"].Items)
            {
                if (!d["exterior"].B) continue;
                Vector2 a = d["a"].XZ, b = d["b"].XZ, mid = (a + b) * 0.5f, u = (b - a).normalized, n = new Vector2(-u.y, u.x);
                string from = d["from"].S, into = d["to"].S;
                Vector2 toInside = SideOf(s, mid, n, into, d["name"].S);
                Vector2 o = mid - toInside * 0.7f;
                ways.Add(new L1Layout.Way { name = d["name"].S, outside = new Vector3(o.x, s.y, o.y), from = from, into = into });
            }

            foreach (L1Json t in J["jeweller"]["traversals"].Items)
            {
                string kind = t["kind"].S;
                if (kind != "gate" && kind != "window link") continue;
                ways.Add(new L1Layout.Way { name = t["name"].S, outside = t["start"].V3, from = t["from"].S, into = t["to"].S });
            }

            layout.waysIn = ways.ToArray();

            var stands = new List<L1Layout.Stand>();
            foreach (L1Json p in J["scouting"].Items) stands.Add(new L1Layout.Stand { name = p["name"].S, position = p["pos"].V3 });
            layout.scouting = stands.ToArray();

            var names = new List<string>();
            foreach (Storey s in storeys) foreach (RoomDef r in s.rooms) if (!names.Contains(r.name)) names.Add(r.name);
            layout.rooms = names.ToArray();
            layout.outsideAreas = new[] { "Street", "Yard", "Fire Escape" };

            L1Json floor = J["jeweller"].Get("showroom_floor");
            if (!floor.IsNull)
            {
                layout.showroomAreaMin = floor["area_min_m2"].F;
                layout.aisleMin = floor["aisle_min"].F;
                layout.pocketMin = floor["pocket_min"].F;
                layout.showroomLoops = floor["loops"].Items
                    .Select(l => new L1Layout.Loop { name = l["name"].S, points = l["points"].Items.Select(p => p.XZ).ToArray() }).ToArray();
            }

            return layout;
        }

        static void BuildScouting()
        {
            Transform group = Group("Scouting", level);
            foreach (L1Json p in J["scouting"].Items)
            {
                Transform stand = Group(p["name"].S, group);
                stand.position = p["pos"].V3;
            }
        }

        static void BuildStarts(L1Layout layout, PhaseLighting lighting)
        {
            Transform group = Group("Starts", level);
            Group(layout.dayStart.name, group).SetPositionAndRotation(layout.dayStart.position, Quaternion.Euler(0f, layout.dayStart.yaw, 0f));
            Group(layout.nightStart.name, group).SetPositionAndRotation(layout.nightStart.position, Quaternion.Euler(0f, layout.nightStart.yaw, 0f));
            var walk = group.gameObject.AddComponent<L1Walk>();
            walk.dayStart = layout.dayStart.position + Vector3.up * 0.02f;
            walk.nightStart = layout.nightStart.position + Vector3.up * 0.02f;
            walk.dayYaw = layout.dayStart.yaw;
            walk.nightYaw = layout.nightStart.yaw;
            walk.lighting = lighting;
        }

        static void AddEntryPoints()
        {
            foreach (L1Json e in J["entries"].Items)
            {
                string on = e["on"].S;
                Transform holder = doorsGroup.Find(on) ?? traversals.Find(on);
                if (holder == null) { problems.Add($"Entry {e["name"].S}: no door or link named {on}"); continue; }
                var entry = holder.gameObject.AddComponent<EntryPoint>();
                entry.spawn = e["spawn"].V3 + Vector3.up * 0.02f;
                entry.yaw = e["yaw"].F;
            }
        }

        static void BuildGetawaySpots()
        {
            Physics.SyncTransforms();
            Transform group = Group("Getaway Spots", level);
            foreach (L1Json g in J["getaway"].Items)
            {
                Vector2 c = g["van_centre"].XZ;
                float y = 0f;
                foreach (RaycastHit hit in Physics.RaycastAll(new Vector3(c.x, 5f, c.y), Vector3.down, 10f, ~0, QueryTriggerInteraction.Ignore))
                    if (hit.point.y < 0.3f && hit.collider.transform.IsChildOf(outside.Find("Ground"))) y = Mathf.Max(y == 0f ? -9f : y, hit.point.y);
                Transform spot = Group(g["name"].S, group);
                spot.SetPositionAndRotation(new Vector3(c.x, y, c.y), Quaternion.Euler(0f, g["yaw"].F, 0f));
                var data = spot.gameObject.AddComponent<GetawaySpot>();
                data.cost = g["cost"].I;
                data.vanPosition = spot.position;
                data.vanYaw = g["yaw"].F;
                float hx = JewellerBuilder.VanFootprint.x * 0.5f + 0.3f, hz = JewellerBuilder.VanFootprint.y * 0.5f + 0.3f;
                const float w = 0.05f, y0 = 0.004f, y1 = 0.012f;
                foreach (var (min, max) in new[]
                {
                    (new Vector3(-hx - w, y0, -hz - w), new Vector3(-hx + w, y1, hz + w)), (new Vector3(hx - w, y0, -hz - w), new Vector3(hx + w, y1, hz + w)),
                    (new Vector3(-hx + w, y0, -hz - w), new Vector3(hx - w, y1, -hz + w)), (new Vector3(-hx + w, y0, hz - w), new Vector3(hx - w, y1, hz + w)),
                })
                {
                    GameObject line = Box("Bay Line", spot, min, max, BayPaint, false);
                    line.transform.localPosition = (min + max) * 0.5f;
                    line.transform.localRotation = Quaternion.identity;
                }
            }
        }

        // ================================================================ lighting

        // Flat grey-box light, no bake (LEVEL_L1 13 in outline): an overcast day with a soft sun and a bright ambient;
        // a night that stays readable: a raised ambient, the street and wall lamps of the JSON, the tunnel lights and one
        // security downlight in the showroom. Fog (haze) from 60 m.
        static PhaseLighting BuildLighting()
        {
            Transform group = Group("Lighting", level);
            var sun = new GameObject("Sun").AddComponent<Light>();
            sun.transform.SetParent(group, false);
            sun.type = LightType.Directional;
            sun.color = new Color(0.95f, 0.95f, 0.97f);
            sun.shadows = LightShadows.Soft;
            sun.shadowStrength = 0.45f;
            sun.lightmapBakeType = LightmapBakeType.Realtime;
            sun.transform.rotation = Quaternion.Euler(55f, 160f, 0f);

            var night = new List<Light>();
            foreach (L1Json p in J["props"].Items)
            {
                string kind = p["kind"].S;
                if (kind != "lamp post" && kind != "wall lamp") continue;
                if (IsFarBank(p) && !p.Get("count").IsNull) continue;
                Vector3 pos = p["pos"].V3, size = p["size"].V3;
                bool post = kind == "lamp post";
                var light = new GameObject("Lamp " + p["id"].S).AddComponent<Light>();
                light.transform.SetParent(group, false);
                Vector3 front = Quaternion.Euler(0f, p["yaw"].F, 0f) * Vector3.forward * 0.4f;
                light.transform.position = post ? pos + Vector3.up * (size.y - 0.4f) : pos + Vector3.down * 0.25f + front;
                light.type = LightType.Point;
                light.color = new Color(1f, 0.8f, 0.55f);
                light.range = post ? 14f : 6f;
                light.intensity = post ? 3.5f : 1.6f;
                light.shadows = post || pos.y < 6f ? LightShadows.Hard : LightShadows.None;
                light.shadowBias = 0.03f;
                light.lightmapBakeType = LightmapBakeType.Realtime;
                night.Add(light);
            }

            RoomDef showroom = storeys.SelectMany(s => s.rooms).FirstOrDefault(r => r.zone == "public");
            if (showroom != null)
            {
                Rect biggest = Strips(showroom.poly, null, 0.25f).OrderByDescending(r => r.width * r.height).First();
                var down = new GameObject("Security Downlight " + showroom.name).AddComponent<Light>();
                down.transform.SetParent(group, false);
                down.transform.position = new Vector3(biggest.center.x, showroom.storey.WallTop - 0.15f, biggest.center.y);
                down.type = LightType.Point;
                down.color = new Color(0.9f, 0.95f, 1f);
                down.range = 6f;
                down.intensity = 1.2f;
                down.shadows = LightShadows.Hard;
                night.Add(down);
            }

            var phase = group.gameObject.AddComponent<PhaseLighting>();
            phase.sun = sun;
            phase.daySunIntensity = 0.9f;
            phase.nightSunIntensity = 0f;
            phase.dayAmbient = new Color(0.78f, 0.8f, 0.84f);
            phase.nightAmbient = new Color(0.17f, 0.19f, 0.25f);
            phase.daySky = JewellerBuilder.DaySky;
            phase.nightSky = JewellerBuilder.NightSky;
            phase.dayOnly = new Light[0];
            phase.nightOnly = night.ToArray();
            phase.ApplyLights(false);

            RenderSettings.fog = true;
            RenderSettings.fogMode = FogMode.Linear;
            RenderSettings.fogStartDistance = 60f;
            RenderSettings.fogEndDistance = 420f;
            RenderSettings.fogColor = JewellerBuilder.NightSky;
            return phase;
        }

        // ================================================================ checks

        // LEVEL_L1 7 asks for doors that can swing: every leaf is swept through its opening angle and must touch nothing
        // but its own frame, and no two open leaves may share floor.
        static void AuditDoorSwings()
        {
            foreach (Door door in builtDoors)
            {
                Transform root = door.transform;
                Vector3 leafLocal = root.InverseTransformPoint(door.leaf.transform.position);
                float hand = leafLocal.x < 0f ? -1f : 1f;
                float length = door.leaf.transform.lossyScale.x;
                for (int step = 1; step <= 6; step++)
                {
                    float angle = door.openAngle * step / 6f;
                    foreach (float f in new[] { 0.3f, 0.6f, 0.95f })
                    foreach (float h in new[] { 0.25f, 1.05f, 1.9f })
                    {
                        Vector3 local = Quaternion.AngleAxis(angle, Vector3.up) * new Vector3(hand * length * f, Mathf.Min(h, door.leaf.transform.lossyScale.y - 0.1f), 0f);
                        Vector3 world = root.TransformPoint(local);
                        foreach (Collider hit in Physics.OverlapSphere(world, 0.03f, ~(1 << PlayerFactory.PlayerLayer), QueryTriggerInteraction.Ignore))
                        {
                            if (hit == door.leaf || hit.transform.IsChildOf(root)) continue;
                            problems.Add($"Door {door.name}: its leaf hits {PathOf(hit.transform)} at {angle:0} degrees ({world.x:0.00}, {world.y:0.00}, {world.z:0.00})");
                            goto nextDoor;
                        }
                    }
                }

                foreach (Door other in builtDoors)
                {
                    if (other == door || Mathf.Abs(other.transform.position.y - door.transform.position.y) > 0.5f) continue;
                    float reach = other.leaf.transform.lossyScale.x;
                    Vector3 otherLocal = other.transform.InverseTransformPoint(other.leaf.transform.position);
                    float otherHand = otherLocal.x < 0f ? -1f : 1f;
                    foreach (float f in new[] { 0.2f, 0.5f, 0.8f, 1f })
                    {
                        Vector3 p = root.TransformPoint(Quaternion.AngleAxis(door.openAngle, Vector3.up) * new Vector3(hand * length * f, 1f, 0f));
                        Vector3 q = other.transform.InverseTransformPoint(p);
                        // Inside the other leaf's swept quarter disc: x towards its leaf, z towards where it opens (-z).
                        if (new Vector2(q.x, q.z).magnitude < reach && q.x * otherHand > 0.02f && q.z < -0.02f)
                        {
                            problems.Add($"Doors {door.name} and {other.name}: their open leaves share floor near ({p.x:0.00}, {p.z:0.00})");
                            goto nextDoor;
                        }
                    }
                }

                nextDoor: ;
            }
        }

        static string PathOf(Transform t)
        {
            string path = t.name;
            for (Transform p = t.parent; p != null; p = p.parent) path = p.name + "/" + path;
            return path;
        }

        static NavMeshData BakeNavMesh(Transform player)
        {
            Physics.SyncTransforms();
            var markups = new List<NavMeshBuildMarkup>
            {
                new NavMeshBuildMarkup { root = doorsGroup, ignoreFromBuild = true },
                new NavMeshBuildMarkup { root = level.Find("Backdrop"), ignoreFromBuild = true },
                new NavMeshBuildMarkup { root = player, ignoreFromBuild = true },
            };
            foreach (Transform t in HeistBakeIgnored()) markups.Add(new NavMeshBuildMarkup { root = t, ignoreFromBuild = true });
            foreach (Transform t in traversals)
                if (t.GetComponent<Door>() != null || t.GetComponent<TraversalLink>() != null)
                    markups.Add(new NavMeshBuildMarkup { root = t, ignoreFromBuild = true });

            List<Vector2> poly = BoundaryPolygon();
            Rect r = Bounds2(poly);
            var bounds = new Bounds(new Vector3(r.center.x, 2f, r.center.y), new Vector3(r.width + 4f, 12f, r.height + 4f));
            var sources = new List<NavMeshBuildSource>();
            UnityEngine.AI.NavMeshBuilder.CollectSources(bounds, ~(1 << PlayerFactory.PlayerLayer), NavMeshCollectGeometry.PhysicsColliders, 0, markups, sources);

            NavMeshBuildSettings settings = NavMesh.GetSettingsByID(0);
            settings.agentRadius = 0.35f;
            settings.agentHeight = 1.8f;
            settings.agentClimb = 0.3f;
            settings.agentSlope = 45f;
            settings.overrideVoxelSize = true;
            settings.voxelSize = 0.05f;
            settings.minRegionArea = 0.5f;
            NavMeshData data = UnityEngine.AI.NavMeshBuilder.BuildNavMeshData(settings, sources, bounds, Vector3.zero, Quaternion.identity);
            AssetDatabase.DeleteAsset(NavMeshPath);
            AssetDatabase.CreateAsset(data, NavMeshPath);
            var holder = new GameObject("NavMesh").AddComponent<NavMeshHolder>();
            holder.transform.SetParent(level, false);
            holder.data = data;
            holder.fingerprint = "";
            return data;
        }

        // Doors are left out of the bake: every room, the starts, the scouting stands and the outside of every way in must
        // be reached from the night start on the NavMesh.
        static void CheckReachability(NavMeshData data, L1Layout layout)
        {
            NavMeshDataInstance instance = NavMesh.AddNavMeshData(data);
            try
            {
                if (!NavMesh.SamplePosition(layout.nightStart.position, out NavMeshHit start, 0.6f, NavMesh.AllAreas))
                {
                    problems.Add($"Night start {layout.nightStart.position} is not on the NavMesh");
                    return;
                }

                // Within: how far the walkable floor may be from the point (a scouting stand can be a seat at a table).
                var targets = new List<(string, Vector3, float)>();
                foreach (RoomVolume v in roomsGroup.GetComponentsInChildren<RoomVolume>())
                    if (firstVolume.TryGetValue(v.roomName, out RoomVolume first) && first == v) targets.Add(("Room " + v.roomName, v.anchor, 0.6f));
                targets.Add(("Day start", layout.dayStart.position, 0.6f));
                foreach (L1Layout.Stand s in layout.scouting) targets.Add(("Scouting stand " + s.name, s.position, 1.2f));
                foreach (L1Layout.Way w in layout.waysIn) targets.Add(("Outside of " + w.name, w.outside, 0.6f));

                var path = new NavMeshPath();
                foreach (var (name, at, within) in targets)
                {
                    if (!NavMesh.SamplePosition(at, out NavMeshHit end, within, NavMesh.AllAreas)) { problems.Add($"{name}: {at} is not on the NavMesh within {within} m"); continue; }
                    NavMesh.CalculatePath(start.position, end.position, NavMesh.AllAreas, path);
                    if (path.status != NavMeshPathStatus.PathComplete) problems.Add($"{name}: no walkable path from the night start ({path.status})");
                }
            }
            finally
            {
                instance.Remove();
            }
        }

        // ================================================================ geometry helpers

        static float Cross(Vector2 a, Vector2 b) => a.x * b.y - a.y * b.x;

        static List<Vector2> RectPoly(Rect r) => new List<Vector2> { new Vector2(r.xMin, r.yMin), new Vector2(r.xMax, r.yMin), new Vector2(r.xMax, r.yMax), new Vector2(r.xMin, r.yMax) };

        static float SignedArea(List<Vector2> poly)
        {
            float area = 0f;
            for (int i = 0; i < poly.Count; i++) area += Cross(poly[i], poly[(i + 1) % poly.Count]);
            return area * 0.5f;
        }

        // Anticlockwise in plan (x right, z up), duplicate closing points removed.
        static List<Vector2> CCW(List<Vector2> poly)
        {
            var p = new List<Vector2>();
            foreach (Vector2 v in poly) if (p.Count == 0 || (p[p.Count - 1] - v).sqrMagnitude > 1e-8f) p.Add(v);
            if (p.Count > 1 && (p[0] - p[p.Count - 1]).sqrMagnitude < 1e-8f) p.RemoveAt(p.Count - 1);
            if (SignedArea(p) < 0f) p.Reverse();
            return p;
        }

        static Vector2 Centroid(List<Vector2> poly)
        {
            float a = 0f, cx = 0f, cz = 0f;
            for (int i = 0; i < poly.Count; i++)
            {
                Vector2 p = poly[i], q = poly[(i + 1) % poly.Count];
                float c = Cross(p, q);
                a += c;
                cx += (p.x + q.x) * c;
                cz += (p.y + q.y) * c;
            }

            if (Mathf.Abs(a) < 1e-6f) return poly[0];
            return new Vector2(cx / (3f * a), cz / (3f * a));
        }

        static bool InPolygon(List<Vector2> poly, Vector2 p)
        {
            bool inside = false;
            for (int i = 0, j = poly.Count - 1; i < poly.Count; j = i++)
                if ((poly[i].y > p.y) != (poly[j].y > p.y) && p.x < (poly[j].x - poly[i].x) * (p.y - poly[i].y) / (poly[j].y - poly[i].y) + poly[i].x)
                    inside = !inside;
            return inside;
        }

        static Rect Bounds2(List<Vector2> poly)
        {
            float x0 = poly.Min(p => p.x), x1 = poly.Max(p => p.x), z0 = poly.Min(p => p.y), z1 = poly.Max(p => p.y);
            return Rect.MinMaxRect(x0, z0, x1, z1);
        }

        static Vector2 Closest(Vector2 a, Vector2 b, Vector2 p)
        {
            Vector2 d = b - a;
            float t = Mathf.Clamp01(Vector2.Dot(p - a, d) / d.sqrMagnitude);
            return a + d * t;
        }

        static float DistanceToSegment(Vector2 p, Vector2 a, Vector2 b) => (Closest(a, b, p) - p).magnitude;

        // A polygon as axis-aligned boxes that never leave it: strips between every vertex height (and every `step` along
        // a slanted edge), each strip the x-intervals inside at both its edges, less the rectangles in `minus`.
        static List<Rect> Strips(List<Vector2> poly, List<Rect> minus, float step)
        {
            var levels = new List<float>();
            foreach (Vector2 v in poly) levels.Add(v.y);
            if (minus != null) foreach (Rect r in minus) { levels.Add(r.yMin); levels.Add(r.yMax); }
            for (int i = 0; i < poly.Count; i++)
            {
                Vector2 p = poly[i], q = poly[(i + 1) % poly.Count];
                if (Mathf.Abs(p.x - q.x) < Eps || Mathf.Abs(p.y - q.y) < Eps) continue;
                int n = Mathf.CeilToInt(Mathf.Abs(q.y - p.y) / step);
                for (int k = 1; k < n; k++) levels.Add(Mathf.Lerp(p.y, q.y, (float)k / n));
            }

            levels.Sort();
            var rects = new List<Rect>();
            for (int i = 0; i + 1 < levels.Count; i++)
            {
                float z0 = levels[i], z1 = levels[i + 1];
                if (z1 - z0 < 0.01f) continue;
                List<Vector2> a = Scan(poly, z0 + 0.001f), b = Scan(poly, z1 - 0.001f);
                var both = new List<Vector2>();
                foreach (Vector2 x in a)
                foreach (Vector2 y in b)
                {
                    float lo = Mathf.Max(x.x, y.x), hi = Mathf.Min(x.y, y.y);
                    if (hi - lo > 0.05f) both.Add(new Vector2(lo, hi));
                }

                if (minus != null)
                    foreach (Rect m in minus)
                        if (m.yMin <= z0 + Eps && m.yMax >= z1 - Eps) Subtract(both, m.xMin, m.xMax);
                foreach (Vector2 x in both) if (x.y - x.x > 0.05f) rects.Add(Rect.MinMaxRect(x.x, z0, x.y, z1));
            }

            // Stack strips with the same x-interval.
            rects.Sort((p, q) => p.xMin != q.xMin ? p.xMin.CompareTo(q.xMin) : p.xMax != q.xMax ? p.xMax.CompareTo(q.xMax) : p.yMin.CompareTo(q.yMin));
            for (int i = rects.Count - 1; i > 0; i--)
            {
                Rect u = rects[i - 1], v = rects[i];
                if (Mathf.Abs(u.xMin - v.xMin) < Eps && Mathf.Abs(u.xMax - v.xMax) < Eps && Mathf.Abs(u.yMax - v.yMin) < Eps)
                {
                    rects[i - 1] = Rect.MinMaxRect(u.xMin, u.yMin, u.xMax, v.yMax);
                    rects.RemoveAt(i);
                }
            }

            return rects;
        }

        static List<Vector2> Scan(List<Vector2> poly, float z)
        {
            var xs = new List<float>();
            for (int i = 0; i < poly.Count; i++)
            {
                Vector2 p = poly[i], q = poly[(i + 1) % poly.Count];
                if ((p.y > z) == (q.y > z)) continue;
                xs.Add(p.x + (z - p.y) / (q.y - p.y) * (q.x - p.x));
            }

            xs.Sort();
            var intervals = new List<Vector2>();
            for (int i = 0; i + 1 < xs.Count; i += 2) intervals.Add(new Vector2(xs[i], xs[i + 1]));
            return intervals;
        }

        // ================================================================ mesh helpers

        // A box along the plan line a to b, from y0 to y1, from n0 to n1 across it (left of a to b is positive).
        static GameObject OBox(string name, Transform parent, Vector2 a, Vector2 b, float y0, float y1, float n0, float n1, Material m, bool collider = true)
        {
            Vector2 d = b - a;
            float length = d.magnitude;
            if (length < Eps || y1 - y0 < Eps) return null;
            if (n1 < n0) { float t = n0; n0 = n1; n1 = t; }
            Vector2 u = d / length, n = new Vector2(-u.y, u.x);
            Vector2 c = (a + b) * 0.5f + n * ((n0 + n1) * 0.5f);
            var size = new Vector3(length, y1 - y0, n1 - n0);
            GameObject box = Box(name, parent, -size * 0.5f, size * 0.5f, m, collider);
            box.transform.SetPositionAndRotation(new Vector3(c.x, (y0 + y1) * 0.5f, c.y), Quaternion.Euler(0f, Mathf.Atan2(-u.y, u.x) * Mathf.Rad2Deg, 0f));
            return box;
        }

        // A collider only, laid out as OBox.
        static void OBound(string name, Transform parent, Vector2 a, Vector2 b, float y0, float y1, float n0, float n1)
        {
            GameObject box = OBox(name, parent, a, b, y0, y1, n0, n1, Wall);
            if (box == null) return;
            UnityEngine.Object.DestroyImmediate(box.GetComponent<MeshRenderer>());
            UnityEngine.Object.DestroyImmediate(box.GetComponent<MeshFilter>());
        }

        static GameObject MeshObject(string name, Transform parent, List<Vector3> v, List<int> t, Material m, bool collider)
        {
            var mesh = new UnityEngine.Mesh { name = "L1 " + name };
            if (v.Count > 65000) mesh.indexFormat = IndexFormat.UInt32;
            mesh.SetVertices(v);
            mesh.SetTriangles(t, 0);
            mesh.RecalculateNormals();
            mesh.RecalculateBounds();
            var go = new GameObject(name) { isStatic = true };
            go.transform.SetParent(parent, false);
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            go.AddComponent<MeshRenderer>().sharedMaterial = m;
            if (collider) go.AddComponent<MeshCollider>().sharedMesh = mesh;
            return go;
        }

        static void Tri(List<Vector3> v, List<int> t, Vector3 a, Vector3 b, Vector3 c, Vector3 facing)
        {
            Vector3 normal = Vector3.Cross(b - a, c - a);
            if (normal.sqrMagnitude < 1e-10f) return;
            if (Vector3.Dot(normal, facing) < 0f) { Vector3 s = b; b = c; c = s; }
            int i = v.Count;
            v.Add(a); v.Add(b); v.Add(c);
            t.Add(i); t.Add(i + 1); t.Add(i + 2);
        }

        // An upright prism on an anticlockwise plan polygon: top, bottom and sides, flat shaded.
        static GameObject Prism(string name, Transform parent, List<Vector2> poly, float y0, float y1, Material m, bool collider)
        {
            var v = new List<Vector3>();
            var t = new List<int>();
            foreach (int[] tri in Triangulate(poly))
            {
                Vector2 a = poly[tri[0]], b = poly[tri[1]], c = poly[tri[2]];
                Tri(v, t, new Vector3(a.x, y1, a.y), new Vector3(b.x, y1, b.y), new Vector3(c.x, y1, c.y), Vector3.up);
                Tri(v, t, new Vector3(a.x, y0, a.y), new Vector3(b.x, y0, b.y), new Vector3(c.x, y0, c.y), Vector3.down);
            }

            for (int i = 0; i < poly.Count; i++)
            {
                Vector2 p = poly[i], q = poly[(i + 1) % poly.Count];
                Vector2 d = (q - p).normalized;
                var outward = new Vector3(d.y, 0f, -d.x);    // right of an anticlockwise edge
                Vector3 p0 = new Vector3(p.x, y0, p.y), p1 = new Vector3(p.x, y1, p.y), q0 = new Vector3(q.x, y0, q.y), q1 = new Vector3(q.x, y1, q.y);
                Tri(v, t, p0, q0, q1, outward);
                Tri(v, t, p0, q1, p1, outward);
            }

            return MeshObject(name, parent, v, t, m, collider);
        }

        // A pitched roof: every eaves edge rises to its projection on the ridge (a slope, or a gable or hip end where an
        // edge projects onto one end of the ridge).
        static void RoofMesh(string name, Transform parent, List<Vector2> fp, float eaves, float ridgeY, Vector2 r0, Vector2 r1)
        {
            var v = new List<Vector3>();
            var t = new List<int>();
            for (int i = 0; i < fp.Count; i++)
            {
                Vector2 p = fp[i], q = fp[(i + 1) % fp.Count];
                Vector2 rp = Closest(r0, r1, p), rq = Closest(r0, r1, q);
                Vector2 d = (q - p).normalized;
                var outward = new Vector3(d.y, 0.0001f, -d.x);
                Vector3 P = new Vector3(p.x, eaves, p.y), Q = new Vector3(q.x, eaves, q.y), RP = new Vector3(rp.x, ridgeY, rp.y), RQ = new Vector3(rq.x, ridgeY, rq.y);
                Tri(v, t, P, Q, RQ, outward + Vector3.up * 0.5f);
                Tri(v, t, P, RQ, RP, outward + Vector3.up * 0.5f);
            }

            MeshObject(name, parent, v, t, RoofMat, false);
        }

        // Ear clipping on an anticlockwise polygon.
        static List<int[]> Triangulate(List<Vector2> poly)
        {
            var result = new List<int[]>();
            var idx = Enumerable.Range(0, poly.Count).ToList();
            int guard = 0;
            while (idx.Count > 3 && guard++ < 1000)
            {
                bool clipped = false;
                for (int i = 0; i < idx.Count; i++)
                {
                    int a = idx[(i + idx.Count - 1) % idx.Count], b = idx[i], c = idx[(i + 1) % idx.Count];
                    if (Cross(poly[b] - poly[a], poly[c] - poly[b]) <= 1e-7f) continue;
                    bool inside = false;
                    foreach (int k in idx)
                    {
                        if (k == a || k == b || k == c) continue;
                        if (InTriangle(poly[k], poly[a], poly[b], poly[c])) { inside = true; break; }
                    }

                    if (inside) continue;
                    result.Add(new[] { a, b, c });
                    idx.RemoveAt(i);
                    clipped = true;
                    break;
                }

                if (!clipped) break;
            }

            if (idx.Count == 3) result.Add(new[] { idx[0], idx[1], idx[2] });
            return result;
        }

        static bool InTriangle(Vector2 p, Vector2 a, Vector2 b, Vector2 c)
        {
            float d1 = Cross(b - a, p - a), d2 = Cross(c - b, p - b), d3 = Cross(a - c, p - c);
            return d1 > 1e-7f && d2 > 1e-7f && d3 > 1e-7f;
        }
    }
}
