using System;
using System.Collections.Generic;
using System.IO;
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
    // Generates the greybox jeweller from layout data. Edit the data here, never the scene.
    // Axes: x = east, z = north. The street is south of the shop, the alley north of it.
    public static class JewellerBuilder
    {
        public const string ScenePath = Root + "/Scenes/Jeweller.unity";
        const string NavMeshPath = Root + "/Scenes/Jeweller_NavMesh.asset";

        const float Half = 0.1f;
        const float Eps = 0.0005f;
        const float SlabThickness = 0.2f;
        const float DoorWidth = 1.1f;
        const float DoorHead = 2.1f;
        const float BasementY = -2.6f;
        const float CeilingY = 3f;
        const float RoofY = 3.2f;
        const float ParapetTop = 3.7f;
        const float HatchUpstandTop = 3.53f;   // batch 06: SM_Roof_Hatch_A's upstand, 330 mm on the roof slab
        const float HatchHinge = 3.536f;       // the lid's hinge line on the upstand

        public static readonly Vector3 Spawn = new Vector3(5f, 0.02f, -3f);

        enum Kind { Door, Portal, Glass, Gap }

        sealed class Storey
        {
            public string name;
            public float floorY;
            public float wallTop;
            public float volumeHeight;
            public Transform parent;
        }

        sealed class Room
        {
            public string name;
            public int storey;
            public float x0, z0, x1, z1;
            public Material floor;
            public Rect? ceilingHole;
            public Vector3? anchor;
            public ZoneAccess access;
        }

        sealed class Opening
        {
            public string name;
            public int storey;
            public bool alongX;
            public float line, a, b, sill, head;
            public Kind kind;
            public bool placed;
        }

        [MenuItem("Dry Run/Rebuild Jeweller")]
        public static void Build()
        {
            RouteSolver.SelfTest();
            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var problems = new List<string>();
            var roomVolumes = new List<RoomVolume>();

            Material wall = Mat("Wall", new Color(0.78f, 0.78f, 0.76f));
            Material ceiling = Mat("Ceiling", new Color(0.86f, 0.86f, 0.86f));
            Material floorPublic = Mat("FloorPublic", new Color(0.52f, 0.61f, 0.72f));
            Material floorStaff = Mat("FloorStaff", new Color(0.68f, 0.62f, 0.52f));
            Material floorSecure = Mat("FloorSecure", new Color(0.72f, 0.48f, 0.46f));
            Material floorBasement = Mat("FloorBasement", new Color(0.42f, 0.43f, 0.46f));
            Material pavement = Mat("Pavement", new Color(0.36f, 0.37f, 0.39f));
            Material neighbour = Mat("Neighbour", new Color(0.55f, 0.53f, 0.52f));
            Material doorMaterial = Mat("Door", new Color(0.85f, 0.52f, 0.2f));
            Material traversal = Mat("Traversal", new Color(0.92f, 0.8f, 0.18f));
            Material prop = Mat("Prop", new Color(0.44f, 0.5f, 0.46f));
            Material safe = Mat("Safe", new Color(0.24f, 0.25f, 0.3f));
            Material stairs = Mat("Stairs", new Color(0.6f, 0.6f, 0.63f));
            Material glass = Mat("Glass", new Color(0.6f, 0.82f, 0.9f, 0.3f));
            Material gold = Mat("Loot", new Color(0.95f, 0.75f, 0.2f));
            Material guardMaterial = Mat("Guard", new Color(0.16f, 0.22f, 0.42f));
            Material van = Mat("Van", new Color(0.2f, 0.2f, 0.22f));
            Material card1 = Mat("KeyCard1", new Color(0.2f, 0.75f, 0.35f));
            Material card2 = Mat("KeyCard2", new Color(0.85f, 0.2f, 0.2f));
            Material paper = Mat("Paper", new Color(0.95f, 0.94f, 0.85f));

            Transform level = Group("Level", null);
            Transform outside = Group("Outside", level);
            Transform ceilings = Group("Ceilings", level);
            Transform roof = Group("Roof", level);
            Transform doors = Group("Doors", level);
            Transform traversals = Group("Traversals", level);
            Transform volumes = Group("Rooms", level);

            var storeys = new[]
            {
                new Storey { name = "Basement", floorY = BasementY, wallTop = -0.02f, volumeHeight = 2.55f, parent = Group("Basement", level) },
                new Storey { name = "Ground", floorY = 0f, wallTop = CeilingY, volumeHeight = 2.95f, parent = Group("Ground", level) },
            };

            // Zones per GDD section 12: who may be here while the shop is open.
            var rooms = new List<Room>
            {
                new Room { name = "Showroom", access = ZoneAccess.Public, storey = 1, x0 = 0f, z0 = 0f, x1 = 10f, z1 = 7f, floor = floorPublic, anchor = V(5f, 0f, 1.5f) },
                new Room { name = "Consultation", access = ZoneAccess.Public, storey = 1, x0 = 0f, z0 = 7f, x1 = 3.5f, z1 = 9.5f, floor = floorPublic, anchor = V(1.75f, 0f, 7.6f) },
                new Room { name = "Office", access = ZoneAccess.Staff, storey = 1, x0 = 0f, z0 = 9.5f, x1 = 3.5f, z1 = 12f, floor = floorStaff },
                new Room { name = "Staff Room", access = ZoneAccess.Staff, storey = 1, x0 = 0f, z0 = 12f, x1 = 3.5f, z1 = 14f, floor = floorStaff,
                    ceilingHole = new Rect(0.3f, 12.6f, 0.9f, 0.9f), anchor = V(2.4f, 0f, 13.3f) },
                new Room { name = "Corridor", access = ZoneAccess.Staff, storey = 1, x0 = 3.5f, z0 = 7f, x1 = 5.3f, z1 = 14f, floor = floorStaff },
                new Room { name = "Workshop", access = ZoneAccess.Staff, storey = 1, x0 = 5.3f, z0 = 7f, x1 = 10f, z1 = 9.5f, floor = floorStaff },
                new Room { name = "Stairwell", access = ZoneAccess.Staff, storey = 1, x0 = 5.3f, z0 = 9.5f, x1 = 6.7f, z1 = 14f, anchor = V(6f, 0f, 13.3f) },
                new Room { name = "Stockroom", access = ZoneAccess.Secure, storey = 1, x0 = 6.7f, z0 = 9.5f, x1 = 10f, z1 = 11.5f, floor = floorSecure },
                new Room { name = "Strong Room", access = ZoneAccess.Secure, storey = 1, x0 = 6.7f, z0 = 11.5f, x1 = 10f, z1 = 14f, floor = floorSecure },
                new Room { name = "Basement Stairs", access = ZoneAccess.Staff, storey = 0, x0 = 5.3f, z0 = 9.5f, x1 = 6.7f, z1 = 14f, floor = floorBasement, anchor = V(6f, -2.1f, 10.2f) },
                new Room { name = "Storage", access = ZoneAccess.Staff, storey = 0, x0 = 3.5f, z0 = 5f, x1 = 10f, z1 = 9.5f, floor = floorBasement },
                new Room { name = "Utility", access = ZoneAccess.Staff, storey = 0, x0 = 6.7f, z0 = 9.5f, x1 = 10f, z1 = 14f, floor = floorBasement },
            };

            var openings = new List<Opening>
            {
                DoorAt("Front Door", 1, true, 0f, 5f),
                new Opening { name = "Shop Window West", storey = 1, alongX = true, line = 0f, a = 0.8f, b = 3.8f, sill = 0.6f, head = 2.5f, kind = Kind.Glass },
                new Opening { name = "Shop Window East", storey = 1, alongX = true, line = 0f, a = 6.2f, b = 9.2f, sill = 0.6f, head = 2.5f, kind = Kind.Glass },
                DoorAt("Staff Door", 1, true, 7f, 4.4f),
                DoorAt("Consultation Door", 1, true, 7f, 1.75f),
                DoorAt("Workshop Door", 1, false, 5.3f, 8.25f),
                DoorAt("Office Door", 1, false, 3.5f, 10.75f),
                DoorAt("Staff Room Door", 1, false, 3.5f, 13f),
                DoorAt("Stair Door", 1, false, 5.3f, 13.3f),
                DoorAt("Back Door", 1, true, 14f, 4.4f),
                DoorAt("Stockroom Door", 1, true, 9.5f, 8.35f),
                DoorAt("Strong Room Door", 1, true, 11.5f, 8.35f),
                new Opening { name = "Stair Foot", storey = 0, alongX = true, line = 9.5f, a = 5.4f, b = 6.6f, head = 99f, kind = Kind.Portal },
                DoorAt("Utility Door", 0, true, 9.5f, 8.35f),
                new Opening { name = "Basement Window", storey = 0, alongX = true, line = 14f, a = 7.85f, b = 8.85f, sill = 1.5f, head = 2.3f, kind = Kind.Gap },
            };

            foreach (Room room in rooms)
            {
                Storey storey = storeys[room.storey];
                if (room.floor != null)
                    Slab("Floor " + room.name, storey.parent, room.x0, room.z0, room.x1, room.z1,
                        storey.floorY - SlabThickness, storey.floorY, null, room.floor);
                if (room.storey == 1)
                    Slab("Ceiling " + room.name, ceilings, room.x0, room.z0, room.x1, room.z1,
                        CeilingY, RoofY, room.ceilingHole, ceiling);

                Vector3 anchor = room.anchor ?? V((room.x0 + room.x1) * 0.5f, storey.floorY, (room.z0 + room.z1) * 0.5f);
                RoomVolume volume = Volume(room.name, volumes,
                    V(room.x0, storey.floorY - 0.05f, room.z0),
                    V(room.x1, storey.floorY + storey.volumeHeight, room.z1), anchor);
                volume.access = room.access;
                roomVolumes.Add(volume);
            }

            for (int i = 0; i < storeys.Length; i++)
                BuildWalls(i, storeys[i], rooms, openings, wall, glass, problems);

            foreach (Opening opening in openings)
            {
                if (!opening.placed) problems.Add($"{opening.name}: no wall found on its line");
                if (opening.kind == Kind.Door) BuildDoor(opening, storeys[opening.storey], doors, doorMaterial);
            }
            DoorRefit.Hang(doors, problems);

            BuildStairs(storeys[0].parent, storeys[1].parent, floorStaff, stairs);
            BuildRoof(roof, wall);
            BuildOutside(outside, volumes, roomVolumes, pavement, neighbour);
            BuildProps(Group("Props", storeys[1].parent), Group("Props", storeys[0].parent), prop, safe);
            BuildTraversals(traversals, storeys[0].parent, traversal, glass, prop);
            AddLocks(doors, traversals, rooms, problems);
            // The basement window's cut or smashed pane is where its damage shows (WorldState), seen from the utility and
            // the well, not the grate in the alley.
            Lock windowLock = traversals.Find("Basement Window")?.GetComponent<Lock>();
            Transform windowPane = traversals.Find("Basement Window/Window Pane/Pivot/Leaf");
            if (windowLock != null && windowPane != null) windowLock.evidence = windowPane.GetComponent<Collider>();
            else problems.Add("Lock table: the basement window has no lock or pane for its damage");
            AddEntryPoints(doors, traversals, problems);
            BuildLighting(level);

            Transform loot = Group("Loot", level);
            Transform security = Group("Security", level);
            Transform pickups = Group("Pickups", level);
            Vector3[] route = BuildHeist(level, loot, security, pickups, storeys[1].parent, storeys[0].parent,
                gold, guardMaterial, safe, van, card1, card2, paper);
            IntelSubject rota = BuildRota(Group("Notice Board", storeys[1].parent.Find("Props")), paper);
            BuildGetawaySpots(level);
            Transform day = BuildDay(level, guardMaterial);
            SecurityPass.Apply(level, problems);
            EscapePass.Apply(level, problems);
            IntelPass.Apply(level, problems);
            WireRota(rota, security);
            ArtPass.Apply(level, problems);
            LightingPass.Apply(level, problems);
            ModelPass.Apply(level, problems);

            FirstPersonController player = PlayerFactory.Create(Spawn, 0f);
            player.GetComponentInChildren<Camera>().backgroundColor = NightSky;

            NavMeshData navMesh = BakeNavMesh(level, doors, traversals, loot, security, pickups, day, player.transform);
            LevelFingerprint.Record(level, navMesh, problems);
            CheckReachability(navMesh, roomVolumes, route, problems);
            List<EncounterAudit.Doorway> doorways = Doorways(rooms, openings, storeys);
            AddRoomGraph(level, doorways);
            EncounterAudit.Run(navMesh, level, doorways, TraversalLinks, p => RoomName(rooms, p.y < -0.5f ? 0 : 1, p.x, p.z),
                Spawn, route, Posts(), problems);
            RouteSolver.Run(RouteLayout(doorways, rooms, route, level), problems);

            Directory.CreateDirectory("Builds");
            File.WriteAllLines("Builds/audit.txt", problems);
            if (problems.Count > 0)
                throw new InvalidOperationException("Jeweller layout problems:\n" + string.Join("\n", problems));

            Directory.CreateDirectory(Path.GetDirectoryName(ScenePath));
            EditorSceneManager.SaveScene(scene, ScenePath);
            LightingPass.AfterSave(scene, problems);
            EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(ScenePath, true) };
            AssetDatabase.SaveAssets();
            Debug.Log($"[DryRun] Jeweller built: {rooms.Count} rooms, {openings.Count} openings, audit clean.");
        }

        // M4 contract: the room graph the guard search and the police sweep walk, from the doorway and link tables.
        static void AddRoomGraph(Transform level, List<EncounterAudit.Doorway> doorways)
        {
            var links = new List<RoomGraph.Link>();
            foreach (EncounterAudit.Doorway d in doorways)
                if (d.from != d.to) links.Add(new RoomGraph.Link { a = d.from, b = d.to, via = d.name });
            foreach (EncounterAudit.Link l in TraversalLinks)
                links.Add(new RoomGraph.Link { a = l.from, b = l.to, via = l.name });

            var graph = new GameObject("Room Graph").AddComponent<RoomGraph>();
            graph.transform.SetParent(level, false);
            graph.links = links.ToArray();
        }

        // The lock pass: one row per lockable door or traversal link. Anything not listed is unlocked.
        // Tier 1 opens with a pick or crowbar, tier 2 with a pick (slow) or crowbar, tier 3 only with the drill or the code.
        // keyLevel N: a key card of level N or higher opens it at once.
        // inside: the room a mechanical lock opens from by hand (thumb turn, window handle). Card locks hold both ways.
        // openByDay: unlocked while the shop is open (GDD section 12: only the front door).
        static readonly (string name, int tier, int keyLevel, bool glazing, string inside, bool openByDay)[] LockTable =
        {
            ("Front Door", 2, 0, false, "Showroom", true),
            ("Back Door", 2, 0, false, "Corridor", false),
            ("Roof Hatch", 1, 0, false, "Staff Room", false),
            ("Basement Window", 1, 0, true, "Utility", false),
            ("Staff Door", 1, 1, false, null, false),
            ("Office Door", 1, 2, false, null, false),
            ("Workshop Door", 1, 1, false, null, false),
            ("Stockroom Door", 2, 2, false, null, false),
            ("Strong Room Door", 2, 2, false, null, false),
        };

        static readonly string[] EntryGates = { "Front Door", "Back Door", "Roof Hatch", "Basement Window" };

        internal static Lock AddLock(GameObject target, int tier, int keyLevel, bool glazing)
        {
            var padlock = target.AddComponent<Lock>();
            padlock.tier = tier;
            padlock.keyLevel = keyLevel;
            padlock.glazing = glazing;
            return padlock;
        }

        static void AddLocks(Transform doors, Transform traversals, List<Room> rooms, List<string> problems)
        {
            foreach (var row in LockTable)
            {
                Transform holder = doors.Find(row.name) ?? traversals.Find(row.name);
                if (holder == null) { problems.Add($"Lock table: no door or link named {row.name}"); continue; }
                Lock padlock = AddLock(holder.gameObject, row.tier, row.keyLevel, row.glazing);
                padlock.openByDay = row.openByDay;
                if (row.inside == null) continue;
                if (row.keyLevel > 0) problems.Add($"Lock table: {row.name} is a card lock, so it cannot be one-sided");

                // The two sides of the lock: either side of a door leaf, or the two ends of a link.
                Vector3 a, b;
                string roomA, roomB;
                Door door = holder.GetComponent<Door>();
                if (door != null)
                {
                    Vector3 centre = door.leaf.transform.position;
                    a = centre + holder.forward;
                    b = centre - holder.forward;
                    roomA = RoomName(rooms, a.y < -0.5f ? 0 : 1, a.x, a.z);
                    roomB = RoomName(rooms, b.y < -0.5f ? 0 : 1, b.x, b.z);
                }
                else
                {
                    TraversalLink link = holder.GetComponent<TraversalLink>();
                    EncounterAudit.Link ends = TraversalLinks.Find(l => l.name == row.name);
                    if (link == null || ends == null) { problems.Add($"Lock table: {row.name} has no sides to be one-sided about"); continue; }
                    a = link.StartPoint;
                    b = link.EndPoint;
                    roomA = ends.from;
                    roomB = ends.to;
                }

                if (roomA == roomB || (roomA != row.inside && roomB != row.inside))
                {
                    problems.Add($"Lock table: {row.name} is between {roomA} and {roomB}, not inside {row.inside}");
                    continue;
                }

                padlock.oneSided = true;
                padlock.checkedAtClosing = door != null;   // staff lock the doors when they leave; not the hatch or the window
                padlock.insidePoint = roomA == row.inside ? a : b;
                padlock.outsidePoint = roomA == row.inside ? b : a;
            }
        }

        static string InsideOf(string gate)
        {
            foreach (var row in LockTable)
                if (row.name == gate) return row.inside;
            return null;
        }

        // The route solver reads what was actually built: locks from the components, pickups and loot from the scene.
        static RouteSolver.Layout RouteLayout(List<EncounterAudit.Doorway> doorways, List<Room> rooms, Vector3[] route, Transform level)
        {
            var layout = new RouteSolver.Layout { start = "Street", approachChecks = true };

            RouteSolver.LockSpec SpecOf(Transform holder)
            {
                Lock found = holder != null ? holder.GetComponent<Lock>() : null;
                if (found == null) return null;
                return new RouteSolver.LockSpec
                {
                    tier = found.tier, keyLevel = found.keyLevel, glazing = found.glazing,
                    freeFrom = found.oneSided ? InsideOf(holder.name) : null,
                };
            }

            string RoomOf(Vector3 p) => RoomName(rooms, 1, p.x, p.z);

            foreach (EncounterAudit.Doorway d in doorways)
                layout.gates.Add(new RouteSolver.Gate
                {
                    name = d.name, a = d.from, b = d.to, lockSpec = SpecOf(level.Find("Doors/" + d.name)),
                    entry = Array.IndexOf(EntryGates, d.name) >= 0,
                });
            foreach (EncounterAudit.Link l in TraversalLinks)
                layout.gates.Add(new RouteSolver.Gate
                {
                    name = l.name, a = l.from, b = l.to, lockSpec = SpecOf(level.Find("Traversals/" + l.name)),
                    entry = Array.IndexOf(EntryGates, l.name) >= 0,
                });

            // M4.13: the alarm zone on each gate, from the security pass's zone table.
            foreach (var row in SecurityPass.ZoneTable)
            {
                string gate = row.target.Substring(row.target.LastIndexOf('/') + 1);
                if (row.target.StartsWith("Traversals/")) gate = row.target.Split('/')[1];
                RouteSolver.Gate found = layout.gates.Find(x => x.name == gate);
                if (found == null) continue;
                found.zone = row.kind == SensorKind.ForcedDoor ? RouteSolver.Zone.ForcedDoor
                    : row.entryRoute ? RouteSolver.Zone.EntryDelay : RouteSolver.Zone.Contact;
            }

            // The window displays (M4.11): reached from the street through the laminated pane (crowbar, Z5) or from the
            // showroom through the showcase lock. Neither is a way on: the sill is too high, the bed is a dead end.
            foreach (var d in SecurityPass.Displays)
            {
                string node = d.name + " Window Display";
                Transform showcase = level.Find($"Ground/Props/Window {d.name}/Showcase {d.name}");
                layout.gates.Add(new RouteSolver.Gate
                {
                    name = "Shop Window " + d.name, a = "Street", b = node, oneWay = true, zone = RouteSolver.Zone.GlassBreak,
                    lockSpec = new RouteSolver.LockSpec { glazing = true, laminated = true },
                });
                layout.gates.Add(new RouteSolver.Gate { name = "Showcase " + d.name, a = "Showroom", b = node, oneWay = true, lockSpec = SpecOf(showcase) });
            }

            foreach (Vector3 point in route)
            {
                string room = RoomOf(point);
                if (!layout.guardRooms.Contains(room)) layout.guardRooms.Add(room);
            }

            foreach (KeyCard card in level.GetComponentsInChildren<KeyCard>())
                layout.pickups.Add(new RouteSolver.Pickup { name = $"key card L{card.level}", room = RoomOf(card.transform.position), cardLevel = card.level });
            foreach (Pickpocket belt in level.GetComponentsInChildren<Pickpocket>())
                layout.pickups.Add(new RouteSolver.Pickup { name = $"guard card L{belt.level}", onGuard = true, cardLevel = belt.level });
            foreach (SafeCodeNote note in level.GetComponentsInChildren<SafeCodeNote>())
                layout.pickups.Add(new RouteSolver.Pickup { name = "safe code note", room = RoomOf(note.transform.position), grantsCode = true });
            // The closing checklist is day only (GDD 13.3): the closer takes it at closing, so it is no night pickup.

            // M4.13 day resources (GDD 12, 13.9): what a visit can carry into the night.
            const RouteSolver.Origin Day = RouteSolver.Origin.Day;
            if (level.GetComponentInChildren<SafeCodeNote>() != null)
                layout.pickups.Add(new RouteSolver.Pickup { name = "safe code (day)", grantsCode = true, origin = Day });
            if (level.GetComponentInChildren<AlarmCodeNote>() != null)
                layout.pickups.Add(new RouteSolver.Pickup { name = "alarm code (day)", grantsAlarmCode = true, origin = Day });
            foreach (Lock padlock in level.GetComponentsInChildren<Lock>())
                if (padlock.oneSided && !padlock.openByDay && !padlock.checkedAtClosing && layout.gates.Exists(x => x.name == padlock.name && x.entry))
                    layout.pickups.Add(new RouteSolver.Pickup { name = padlock.name.ToLowerInvariant() + " left ajar (day)", unlatches = padlock.name, origin = Day });
            foreach (KeyCard card in level.GetComponentsInChildren<KeyCard>())
                layout.pickups.Add(new RouteSolver.Pickup { name = $"key card L{card.level} (day)", cardLevel = card.level, origin = Day });
            FuseBox fuseBox = level.GetComponentInChildren<FuseBox>();
            AlarmPanel panel = level.GetComponentInChildren<AlarmPanel>(true);
            if (fuseBox != null && panel != null && !panel.standbyBattery)
            {
                Vector3 f = fuseBox.transform.position;
                layout.fuseBoxRoom = RoomName(rooms, f.y < -0.5f ? 0 : 1, f.x, f.z);
                layout.pickups.Add(new RouteSolver.Pickup { name = "battery fault + fuse box (day)", powerRoute = true, origin = Day });
            }

            Safe safe = level.GetComponentInChildren<Safe>();
            var groups = new SortedDictionary<string, RouteSolver.Target>();
            var counts = new Dictionary<string, int>();
            foreach (Loot item in level.Find("Loot").GetComponentsInChildren<Loot>())
            {
                bool inSafe = safe != null && Array.IndexOf(safe.contents, item.gameObject) >= 0;
                SecurityPass.Showcased.TryGetValue(item.gameObject, out Lock showcase);
                string room = RoomOf(item.transform.position);
                string key = $"{item.label}|{room}|{inSafe}|{(showcase != null ? showcase.name : "")}";
                if (!groups.TryGetValue(key, out RouteSolver.Target target))
                {
                    groups[key] = target = new RouteSolver.Target { room = room };
                    counts[key] = 0;
                    if (inSafe)
                    {
                        target.containerName = "Safe";
                        target.container = SpecOf(safe.transform);
                        if (target.container != null) target.container.codeOpens = true;
                        target.seismic = true;
                    }
                    else if (showcase != null)
                        target.room = showcase.name.Replace("Showcase ", "") + " Window Display";
                }

                counts[key]++;
                target.value += item.value;
                target.name = $"{counts[key]} x {item.label}{(inSafe ? " in the safe" : showcase != null ? " in the " + showcase.name.ToLowerInvariant() : "")}";
            }

            layout.targets.AddRange(groups.Values);
            return layout;
        }

        // Which way in each traversal leads, for the encounter audit's access graph.
        static readonly List<EncounterAudit.Link> TraversalLinks = new List<EncounterAudit.Link>
        {
            new EncounterAudit.Link { name = "Side Passage", from = "Street", to = "Alley" },
            new EncounterAudit.Link { name = "Roof Ladder", from = "Alley", to = "Roof" },
            new EncounterAudit.Link { name = "Roof Hatch", from = "Roof", to = "Staff Room" },
            new EncounterAudit.Link { name = "Basement Window", from = "Alley", to = "Utility" },
            new EncounterAudit.Link { name = "Stairs", from = "Stairwell", to = "Basement Stairs" },
        };

        static string RoomName(List<Room> rooms, int storey, float x, float z)
        {
            foreach (Room room in rooms)
                if (room.storey == storey && x > room.x0 && x < room.x1 && z > room.z0 && z < room.z1) return room.name;
            if (z < 0f) return "Street";
            if (z > 14f) return "Alley";
            return "Side Passage";
        }

        static List<EncounterAudit.Doorway> Doorways(List<Room> rooms, List<Opening> openings, Storey[] storeys)
        {
            var doorways = new List<EncounterAudit.Doorway>();
            foreach (Opening o in openings)
            {
                if (o.kind != Kind.Door && o.kind != Kind.Portal) continue;
                float mid = (o.a + o.b) * 0.5f;
                float y = storeys[o.storey].floorY;
                Vector3 center = o.alongX ? V(mid, y, o.line) : V(o.line, y, mid);
                Vector3 side = o.alongX ? V(0f, 0f, 0.6f) : V(0.6f, 0f, 0f);
                doorways.Add(new EncounterAudit.Doorway
                {
                    name = o.name, center = center, across = side / 0.6f,
                    from = RoomName(rooms, o.storey, (center - side).x, (center - side).z),
                    to = RoomName(rooms, o.storey, (center + side).x, (center + side).z),
                });
            }

            return doorways;
        }

        static Opening DoorAt(string name, int storey, bool alongX, float line, float center) => new Opening
        {
            name = name, storey = storey, alongX = alongX, line = line,
            a = center - DoorWidth * 0.5f, b = center + DoorWidth * 0.5f, head = DoorHead, kind = Kind.Door,
        };

        // Walls are the union of all room edges. Where two walls meet a square post takes the corner,
        // so no two wall faces ever overlap in the same plane.
        static void BuildWalls(int index, Storey storey, List<Room> rooms, List<Opening> openings,
            Material wall, Material glass, List<string> problems)
        {
            var xLines = new SortedDictionary<float, List<Vector2>>();
            var zLines = new SortedDictionary<float, List<Vector2>>();
            foreach (Room room in rooms)
            {
                if (room.storey != index) continue;
                AddInterval(xLines, room.z0, room.x0, room.x1);
                AddInterval(xLines, room.z1, room.x0, room.x1);
                AddInterval(zLines, room.x0, room.z0, room.z1);
                AddInterval(zLines, room.x1, room.z0, room.z1);
            }

            foreach (float key in new List<float>(xLines.Keys)) xLines[key] = Merge(xLines[key]);
            foreach (float key in new List<float>(zLines.Keys)) zLines[key] = Merge(zLines[key]);

            var posts = new List<Vector2>();
            foreach (var xLine in xLines)
            foreach (Vector2 xi in xLine.Value)
            foreach (var zLine in zLines)
            foreach (Vector2 zi in zLine.Value)
            {
                if (zLine.Key < xi.x - Eps || zLine.Key > xi.y + Eps) continue;
                if (xLine.Key < zi.x - Eps || xLine.Key > zi.y + Eps) continue;
                var post = new Vector2(zLine.Key, xLine.Key);
                if (!posts.Contains(post)) posts.Add(post);
            }

            foreach (Vector2 post in posts)
                Box("Post", storey.parent, V(post.x - Half, storey.floorY, post.y - Half),
                    V(post.x + Half, storey.wallTop, post.y + Half), wall);

            foreach (var line in xLines)
            foreach (Vector2 interval in line.Value)
                BuildWallLine(true, line.Key, interval, index, storey, posts, openings, wall, glass, problems);

            foreach (var line in zLines)
            foreach (Vector2 interval in line.Value)
                BuildWallLine(false, line.Key, interval, index, storey, posts, openings, wall, glass, problems);
        }

        static void BuildWallLine(bool alongX, float line, Vector2 interval, int index, Storey storey,
            List<Vector2> posts, List<Opening> openings, Material wall, Material glass, List<string> problems)
        {
            var cuts = new List<Vector2>();
            foreach (Vector2 post in posts)
            {
                float along = alongX ? post.x : post.y;
                float across = alongX ? post.y : post.x;
                if (Mathf.Abs(across - line) > Eps || along < interval.x - Eps || along > interval.y + Eps) continue;
                cuts.Add(new Vector2(along - Half, along + Half));
            }

            float height = storey.wallTop - storey.floorY;
            foreach (Opening o in openings)
            {
                if (o.storey != index || o.alongX != alongX || Mathf.Abs(o.line - line) > Eps) continue;
                if (o.b <= interval.x || o.a >= interval.y) continue;

                foreach (Vector2 cut in cuts)
                    if (o.a < cut.y - Eps && o.b > cut.x + Eps)
                        problems.Add($"{o.name}: overlaps a wall post or another opening");

                o.placed = true;
                if (o.sill > 0f)
                    WallBox("Sill " + o.name, storey.parent, alongX, line, o.a, o.b, storey.floorY, storey.floorY + o.sill, Half, wall);
                if (o.head < height - Eps)
                    WallBox("Lintel " + o.name, storey.parent, alongX, line, o.a, o.b, storey.floorY + o.head, storey.wallTop, Half, wall);
                if (o.kind == Kind.Glass)
                    WallBox(o.name, storey.parent, alongX, line, o.a, o.b, storey.floorY + o.sill, storey.floorY + o.head, 0.02f, glass);
                cuts.Add(new Vector2(o.a, o.b));
            }

            cuts.Sort((p, q) => p.x.CompareTo(q.x));
            float cursor = interval.x;
            foreach (Vector2 cut in cuts)
            {
                if (cut.x > cursor + Eps)
                    WallBox("Wall", storey.parent, alongX, line, cursor, cut.x, storey.floorY, storey.wallTop, Half, wall);
                cursor = Mathf.Max(cursor, cut.y);
            }

            if (interval.y > cursor + Eps)
                WallBox("Wall", storey.parent, alongX, line, cursor, interval.y, storey.floorY, storey.wallTop, Half, wall);
        }

        static void WallBox(string name, Transform parent, bool alongX, float line, float from, float to,
            float y0, float y1, float half, Material material)
        {
            if (alongX) Box(name, parent, V(from, y0, line - half), V(to, y1, line + half), material);
            else Box(name, parent, V(line - half, y0, from), V(line + half, y1, to), material);
        }

        static void AddInterval(SortedDictionary<float, List<Vector2>> lines, float key, float from, float to)
        {
            if (!lines.TryGetValue(key, out List<Vector2> list)) lines[key] = list = new List<Vector2>();
            list.Add(new Vector2(from, to));
        }

        static List<Vector2> Merge(List<Vector2> intervals)
        {
            intervals.Sort((p, q) => p.x.CompareTo(q.x));
            var merged = new List<Vector2>();
            foreach (Vector2 interval in intervals)
            {
                if (merged.Count > 0 && interval.x <= merged[merged.Count - 1].y + Eps)
                {
                    Vector2 last = merged[merged.Count - 1];
                    merged[merged.Count - 1] = new Vector2(last.x, Mathf.Max(last.y, interval.y));
                }
                else merged.Add(interval);
            }

            return merged;
        }

        static void BuildDoor(Opening o, Storey storey, Transform parent, Material material)
        {
            float width = o.b - o.a - 0.04f;
            float height = o.head - 0.04f;
            Vector3 hinge = o.alongX ? V(o.a + 0.02f, storey.floorY, o.line) : V(o.line, storey.floorY, o.a + 0.02f);
            Quaternion rotation = o.alongX ? Quaternion.identity : Quaternion.Euler(0f, -90f, 0f);
            Door door = Flap(o.name, parent, hinge, rotation, V(width * 0.5f, 0.01f + height * 0.5f, 0f),
                V(width, height, 0.05f), Vector3.up, 90f, true, material);
            door.label = "door";
        }

        // The stairs are a smooth ramp collider with visual steps on top, so walking them never bumps.
        static void BuildStairs(Transform basement, Transform ground, Material landing, Material stairs)
        {
            const float top = 12.6f, bottom = 9.5f, west = 5.4f, east = 6.6f;
            const int count = 14;
            float going = (top - bottom) / count;
            float rise = -BasementY / count;

            Box("Stair Landing", ground, V(5.3f, -SlabThickness, top), V(6.7f, 0f, 14f), landing);
            for (int i = 0; i < count - 1; i++)
                Box("Step", basement, V(west, BasementY, top - (i + 1) * going), V(east, -(i + 1) * rise, top - i * going), stairs, false);

            Vector3 high = V((west + east) * 0.5f, -rise * 0.5f, top);
            Vector3 low = V((west + east) * 0.5f, BasementY - rise * 0.5f, bottom);
            Quaternion rotation = Quaternion.LookRotation((low - high).normalized, Vector3.up);
            var ramp = new GameObject("Stair Ramp") { isStatic = true };
            ramp.transform.SetParent(basement, false);
            ramp.transform.SetPositionAndRotation((high + low) * 0.5f - rotation * Vector3.up * 0.1f, rotation);
            ramp.AddComponent<BoxCollider>().size = V(east - west, 0.2f, (low - high).magnitude);
        }

        static void BuildRoof(Transform roof, Material wall)
        {
            Box("Parapet South", roof, V(-Half, CeilingY, -Half), V(10f + Half, ParapetTop, Half), wall);
            Box("Parapet North", roof, V(-Half, CeilingY, 14f - Half), V(10f + Half, ParapetTop, 14f + Half), wall);
            Box("Parapet West", roof, V(-Half, CeilingY, Half), V(Half, ParapetTop, 14f - Half), wall);
            Box("Parapet East", roof, V(10f - Half, CeilingY, Half), V(10f + Half, ParapetTop, 14f - Half), wall);
        }

        static void BuildOutside(Transform outside, Transform volumes, List<RoomVolume> roomVolumes, Material pavement, Material neighbour)
        {
            Slab("Street", outside, -8f, -8f, 18f, 0f, -SlabThickness, 0f, null, pavement);
            Slab("Ground West", outside, -8f, 0f, 0f, 14f, -SlabThickness, 0f, null, pavement);
            Slab("Ground East", outside, 10f, 0f, 18f, 14f, -SlabThickness, 0f, null, pavement);
            Slab("Alley", outside, -8f, 14f, 18f, 18.3f, -SlabThickness, 0f, new Rect(7.6f, 14.1f, 1.5f, 0.9f), pavement);

            Box("Neighbour West", outside, V(-8f, 0f, 0f), V(-Half, 7f, 14f), neighbour);
            Box("Neighbour East", outside, V(11.6f, 0f, 0f), V(18f, 7f, 14f), neighbour);
            Box("Alley Wall", outside, V(-8f, 0f, 18f), V(18f, 3f, 18.3f), neighbour);

            Box("Well Floor", outside, V(7.6f, -1.6f, 14.1f), V(9.1f, -1.4f, 15f), pavement);
            Box("Well North", outside, V(7.6f, -1.4f, 15f), V(9.1f, -SlabThickness, 15.1f), pavement);
            Box("Well West", outside, V(7.5f, -1.6f, 14.1f), V(7.6f, -SlabThickness, 15.1f), pavement);
            Box("Well East", outside, V(9.1f, -1.6f, 14.1f), V(9.2f, -SlabThickness, 15.1f), pavement);

            Bound("Bound West", outside, V(-8.3f, 0f, -8.3f), V(-8f, 10f, 18.3f));
            Bound("Bound East", outside, V(18f, 0f, -8.3f), V(18.3f, 10f, 18.3f));
            Bound("Bound South", outside, V(-8f, 0f, -8.3f), V(18f, 10f, -8f));

            foreach (var area in OutsideAreas)
            {
                RoomVolume volume = Volume(area.name, volumes, area.min, area.max, area.anchor);
                volume.access = area.access;
                if (area.walkCheck) roomVolumes.Add(volume);
            }
        }

        // Areas around the building. walkCheck: part of the reachability check from the street.
        // The light well is the shop's own, behind a grate: a staff zone (not in the GDD table; level choice).
        static readonly (string name, Vector3 min, Vector3 max, Vector3 anchor, ZoneAccess access, bool walkCheck)[] OutsideAreas =
        {
            ("Light Well", V(7.6f, -1.5f, 14.1f), V(9.1f, -0.05f, 15f), V(8.35f, -1.4f, 14.55f), ZoneAccess.Staff, false),
            ("Roof", V(0f, RoofY - 0.1f, 0f), V(10f, 9f, 14f), V(5f, RoofY, 7f), ZoneAccess.Staff, false),
            ("Street", V(-8f, -0.05f, -8f), V(18f, 9f, 0f), V(5f, 0f, -3f), ZoneAccess.Public, true),
            ("Side Passage", V(10f, -0.05f, 0f), V(11.6f, 9f, 14f), V(10.85f, 0f, 7f), ZoneAccess.Public, true),
            ("Alley", V(-8f, -0.05f, 14f), V(18f, 9f, 18.3f), V(4.4f, 0f, 16f), ZoneAccess.Public, true),
        };

        static void Bound(string name, Transform parent, Vector3 min, Vector3 max)
        {
            var bound = new GameObject(name) { isStatic = true };
            bound.transform.SetParent(parent, false);
            bound.transform.position = (min + max) * 0.5f;
            bound.AddComponent<BoxCollider>().size = max - min;
        }

        static void BuildProps(Transform ground, Transform basement, Material prop, Material safe)
        {
            Box("Counter West", ground, V(0.6f, 0f, 1.5f), V(1.3f, 0.95f, 5.5f), prop);
            Box("Counter East", ground, V(8.7f, 0f, 1.5f), V(9.4f, 0.95f, 5.5f), prop);
            Box("Counter Till", ground, V(5.6f, 0f, 5.4f), V(9f, 0.95f, 6.1f), prop);
            Box("Display Island", ground, V(4f, 0f, 2.8f), V(6f, 1.3f, 4f), prop);
            Box("Display Tower", ground, V(7f, 0f, 3.4f), V(7.6f, 1.5f, 4f), prop);
            DrapedTable("Consultation Table", ground, prop);
            PedestalDesk("Office Desk", ground, prop);
            Box("Kitchen Counter", ground, V(1.5f, 0f, 12.1f), V(2.5f, 0.9f, 12.7f), prop);
            Box("Workbench", ground, V(9.2f, 0f, 7.3f), V(9.9f, 0.9f, 9.2f), prop);
            Box("Parts Cabinet", ground, V(6.6f, 0f, 7.1f), V(7.6f, 1.8f, 7.6f), prop);
            Shelf("Stock Shelves", ground, V(6.8f, 0f, 9.9f), V(7.3f, 2f, 11.1f), prop);
            Shelf("Strong Room Shelves", ground, V(6.8f, 0f, 12f), V(7.3f, 2f, 13.6f), prop);
            // Batch 05 (docs/art-review/Batch05_SafeLoot.md, ruling 1): the box is the model's footprint, a Grade III value
            // safe of 750 x 1600 x 630 mm (with its hardware 0.695 m deep), front face at x 9.0, south face at z 12.8. The
            // tray stand is gone (ruling 2): the trays spend the night on the safe's middle shelf (BuildHeist).
            Box("Safe", ground, V(9f, 0f, 12.8f), V(9.63f, 1.6f, 13.55f), safe);

            Racking("Storage Shelves", basement, prop);
            Box("Storage Crates", basement, V(8.5f, BasementY, 5.3f), V(9.5f, BasementY + 1f, 6.3f), prop);
            Box("Fuse Box", basement, V(9.75f, BasementY + 1.1f, 11f), V(9.9f, BasementY + 1.9f, 11.6f), safe);
        }

        // The manager's pedestal desk (GDD 13.7 hiding spot): top 0.75 m, a pedestal at the north end, a modesty panel
        // on the wall side and an end panel at the south, so the knee-hole opens east, towards his chair.
        static void PedestalDesk(string name, Transform parent, Material material)
        {
            Transform desk = Group(name, parent);
            Box("Top", desk, V(0.4f, 0.72f, 10f), V(1.2f, 0.75f, 11.6f), material);
            Box("Pedestal", desk, V(0.4f, 0f, 11f), V(1.2f, 0.72f, 11.6f), material);
            Box("Modesty Panel", desk, V(0.4f, 0.1f, 10.03f), V(0.43f, 0.72f, 11f), material);
            Box("End Panel", desk, V(0.4f, 0f, 10f), V(1.2f, 0.72f, 10.03f), material);
        }

        // The consultation table with its cloth to the floor on the door side, the west and the north; the east side
        // (the assistant's chair) is where the cloth is lifted, so it has no collider.
        static void DrapedTable(string name, Transform parent, Material material)
        {
            Transform table = Group(name, parent);
            Box("Top", table, V(1.2f, 0.72f, 8.2f), V(2.3f, 0.75f, 9f), material);
            Box("Cloth South", table, V(1.2f, 0.02f, 8.2f), V(2.3f, 0.72f, 8.21f), material);
            Box("Cloth West", table, V(1.2f, 0.02f, 8.21f), V(1.21f, 0.72f, 8.99f), material);
            Box("Cloth North", table, V(1.2f, 0.02f, 8.99f), V(2.3f, 0.72f, 9f), material);
            Box("Cloth East", table, V(2.29f, 0.3f, 8.21f), V(2.3f, 0.72f, 8.99f), material, false);
        }

        // Pallet-style storage racking against the storage room's west wall: two bays, the bottom board 1.2 m up, so the
        // bottom of the north bay takes a crouching body (GDD 13.7 hiding spot).
        static void Racking(string name, Transform parent, Material material)
        {
            Transform rack = Group(name, parent);
            const float x0 = 3.6f, x1 = 4.45f, z0 = 5.4f, z1 = 9f, post = 0.05f;
            foreach (float z in new[] { z0, 7.175f, z1 - post })
            foreach (float x in new[] { x0, x1 - post })
                Box("Upright", rack, V(x, BasementY, z), V(x + post, BasementY + 2.4f, z + post), material);
            foreach (float top in new[] { 1.24f, 1.79f, 2.34f })
                Box("Board", rack, V(x0, BasementY + top - 0.04f, z0), V(x1, BasementY + top, z1), material);
        }

        // An open-fronted shelf unit with boards every 0.45 m, backed against the west wall. Loot sits on the 0.9 m board.
        static void Shelf(string name, Transform parent, Vector3 min, Vector3 max, Material material)
        {
            Transform shelf = Group(name, parent);
            const float panel = 0.04f;
            Box("Back", shelf, min, V(min.x + panel, max.y, max.z), material);
            Box("End South", shelf, min, V(max.x, max.y, min.z + panel), material);
            Box("End North", shelf, V(min.x, min.y, max.z - panel), max, material);
            for (float top = 0.45f; top < max.y; top += 0.45f)
                Box("Board", shelf, V(min.x, top - panel, min.z), V(max.x, top, max.z), material);
        }

        static void BuildTraversals(Transform parent, Transform basement, Material traversal, Material glass, Material prop)
        {
            TraversalLink ladder = Link("Roof Ladder", parent, -1f,
                V(1.8f, 0f, 14.7f), V(1.8f, 0f, 14.5f), V(1.8f, ParapetTop + 0.05f, 14.5f),
                V(1.8f, ParapetTop + 0.05f, 13.6f), V(1.8f, RoofY, 13.4f));
            End(Box("Ladder", ladder.transform, V(1.55f, 0.2f, 14.1f), V(2.05f, 3.9f, 14.16f), traversal, true, false),
                ladder, TraversalEnd.Side.Start, "Climb ladder to roof");
            End(Box("Ladder Top", ladder.transform, V(1.5f, ParapetTop, 13.97f), V(2.1f, ParapetTop + 0.12f, 14.03f), traversal, true, false),
                ladder, TraversalEnd.Side.End, "Climb down ladder");

            // Batch 06: the lid sits on a 330 mm insulated upstand round the 0.9 m hole (SM_Roof_Hatch_A), not flush on the
            // roof. The upstand is solid on the roof (a person walks round it, not over it); the climb steps over it.
            TraversalLink hatch = Link("Roof Hatch", parent, -1f,
                V(2f, RoofY, 13.05f), V(1.4f, RoofY, 13.05f), V(1.4f, HatchUpstandTop + 0.12f, 13.05f),
                V(0.75f, HatchUpstandTop + 0.12f, 13.05f), V(0.75f, 0f, 13.05f));
            Box("Hatch Upstand", hatch.transform, V(0.26f, RoofY, 12.56f), V(1.24f, HatchUpstandTop, 13.54f), traversal);
            Door lid = Flap("Hatch Lid", hatch.transform, V(0.25f, HatchHinge, 13.05f), Quaternion.identity,
                V(0.5f, 0.035f, 0f), V(1f, 0.07f, 1f), Vector3.forward, 90f, false, traversal);
            End(lid.leaf.gameObject, hatch, TraversalEnd.Side.Start, "Open hatch and climb down");
            End(Box("Hatch Ladder", hatch.transform, V(0.1f, 0f, 12.8f), V(0.16f, CeilingY, 13.3f), traversal, true, false),
                hatch, TraversalEnd.Side.End, "Climb ladder to roof");
            hatch.opens = new[] { lid };

            TraversalLink window = Link("Basement Window", parent, 0.45f,
                V(7f, 0f, 14.6f), V(8f, 0f, 14.6f), V(8f, -1.4f, 14.6f), V(8.35f, -1.1f, 14.05f),
                V(8.35f, -1.1f, 13.6f), V(8.35f, BasementY, 12.6f));
            // Batch 06: a walkable galvanised grating flush in the alley slab's hole, hinged on its north edge (the model's
            // Grate_Grate pivot), 88 degrees open (90 hits the frame's north leg). It is lifted by hand before the pane
            // below can be worked (TraversalLink.gate): there is no reach through 31 mm bars. L1 ships it unpadlocked.
            Door grate = Flap("Well Grate", window.transform, V(8.35f, -0.008f, 14.988f), Quaternion.identity,
                V(0f, -0.008f, -0.438f), V(1.476f, 0.03f, 0.876f), Vector3.right, 88f, false, traversal);
            End(grate.leaf.gameObject, window, TraversalEnd.Side.Start, "Climb through window");
            window.gate = grate;
            Door pane = Flap("Window Pane", window.transform, V(8.35f, -1.08f, 14f), Quaternion.identity,
                V(0f, 0.38f, 0f), V(0.96f, 0.76f, 0.04f), Vector3.left, 90f, false, glass);
            End(pane.leaf.gameObject, window, TraversalEnd.Side.ByNormal, "Climb through window");
            End(Box("Window Crate", basement, V(7.95f, BasementY, 13.3f), V(8.75f, BasementY + 0.8f, 13.9f), prop),
                window, TraversalEnd.Side.End, "Climb out through window");
            window.opens = new[] { grate, pane };
        }

        // Night and day keys of ART_BIBLE 5.2 and 5.3. The scene is saved in its night state; PhaseLighting holds both
        // sets and the day-only lights start disabled. LightingPass adds the practicals, the probes and the post volume
        // on the final geometry and bakes the Day and Night probe scenarios.
        static void BuildLighting(Transform level)
        {
            RenderSettings.ambientMode = AmbientMode.Flat;
            RenderSettings.ambientLight = NightAmbient;
            RenderSettings.fog = false;

            // Moon fill: very low, baked into the probes only (no real-time shadow map, no leak through the roof).
            var moon = new GameObject("Moon").AddComponent<Light>();
            moon.type = LightType.Directional;
            moon.color = Hex(0x6E86B8);
            moon.intensity = 0.08f;
            moon.shadows = LightShadows.Soft;
            moon.lightmapBakeType = LightmapBakeType.Baked;
            moon.transform.rotation = Quaternion.Euler(52f, -35f, 0f);

            Transform group = Group("Lighting", level);
            var sun = new GameObject("Sun").AddComponent<Light>();
            sun.transform.SetParent(group, false);
            sun.type = LightType.Directional;
            sun.color = Hex(0xF3EDE2);
            sun.intensity = 0f;
            sun.shadows = LightShadows.Soft;
            sun.lightmapBakeType = LightmapBakeType.Mixed;
            sun.transform.rotation = Quaternion.Euler(48f, 160f, 0f);
            sun.enabled = false;

            var dayOnly = new List<Light> { sun };
            foreach (var row in DayLights)
            {
                var light = new GameObject("Day Light " + row.name).AddComponent<Light>();
                light.transform.SetParent(group, false);
                light.transform.position = row.at;
                light.intensity = row.intensity;
                light.range = row.range;
                if (row.spot)
                {
                    light.type = LightType.Spot;
                    light.spotAngle = 60f;
                    light.innerSpotAngle = 40f;
                    light.transform.rotation = Quaternion.Euler(90f, 0f, 0f);
                    light.color = Hex(0xFFF1DC);
                }
                else
                {
                    light.type = LightType.Point;
                    light.color = Hex(0xF4F7FF);
                }

                // Real-time with shadows over the counters; everything else is carried by the baked Day probes.
                light.shadows = LightShadows.Soft;
                light.shadowBias = 0.02f;
                light.shadowNormalBias = 0.3f;
                light.lightmapBakeType = row.shadows ? LightmapBakeType.Mixed : LightmapBakeType.Baked;
                light.enabled = false;
                dayOnly.Add(light);
            }

            var phase = group.gameObject.AddComponent<PhaseLighting>();
            phase.sun = sun;
            phase.daySunIntensity = DaySunIntensity;
            phase.nightSunIntensity = 0f;
            phase.dayAmbient = DayAmbient;
            phase.nightAmbient = NightAmbient;
            phase.daySky = DaySky;
            phase.nightSky = NightSky;
            phase.dayOnly = dayOnly.ToArray();
            phase.nightOnly = new[] { moon };
        }

        static Color Hex(int rgb) => new Color(((rgb >> 16) & 255) / 255f, ((rgb >> 8) & 255) / 255f, (rgb & 255) / 255f);

        // ART_BIBLE 3.1: sky #0A0D16 at night, overcast #9EADBD by day; night ambient #1A2030.
        public static readonly Color NightSky = new Color(0.039f, 0.051f, 0.086f);
        public static readonly Color NightAmbient = new Color(0.102f, 0.125f, 0.188f);
        public static readonly Color DaySky = new Color(0.62f, 0.678f, 0.741f);
        public static readonly Color DayAmbient = new Color(1.2f, 1.24f, 1.3f);
        public const float DaySunIntensity = 1.2f;

        // Interior lights while the shop is open (ART_BIBLE 5.3): six showroom downlights at 2.9 m (the two over the
        // counters real-time with shadows, four baked) and one fluorescent batten per staff room, baked. The stockroom,
        // strong room, stairs and basement stay dark by day: staff switch those on when they go in.
        static readonly (string name, Vector3 at, float intensity, float range, bool spot, bool shadows)[] DayLights =
        {
            ("Showroom Counter West", V(1.9f, 2.9f, 3.5f), 12f, 6f, true, true),
            ("Showroom Counter East", V(8.4f, 2.9f, 3.5f), 12f, 6f, true, true),
            ("Showroom South West", V(3.6f, 2.6f, 1.9f), 2.8f, 6f, false, false),
            ("Showroom South East", V(6.4f, 2.6f, 1.9f), 2.8f, 6f, false, false),
            ("Showroom North West", V(3.6f, 2.6f, 5.3f), 2.8f, 6f, false, false),
            ("Showroom North East", V(6.4f, 2.6f, 5.3f), 2.8f, 6f, false, false),
            ("Consultation", V(1.75f, 2.8f, 8.25f), 1.9f, 5f, false, false),
            ("Corridor South", V(4.4f, 2.8f, 8.8f), 2.0f, 5f, false, false),
            ("Corridor North", V(4.4f, 2.8f, 12.2f), 2.0f, 5f, false, false),
            ("Office", V(1.75f, 2.8f, 10.75f), 1.6f, 5f, false, false),
            ("Staff Room", V(2.4f, 2.8f, 13f), 1.9f, 5f, false, false),
            ("Workshop", V(7.65f, 2.8f, 8.25f), 2.8f, 6f, false, false),
            ("Stairwell", V(6f, 2.8f, 13.3f), 3.1f, 4f, false, false),
        };
        // Everything that makes the building a heist: loot, the guard, cameras, the fuse box and the van.
        static Vector3[] BuildHeist(Transform level, Transform loot, Transform security, Transform pickups,
            Transform ground, Transform basement, Material gold, Material guardMaterial, Material device, Material van,
            Material card1, Material card2, Material paper)
        {
            Transform heist = Group("Heist", level);
            var state = new GameObject("Heist State").AddComponent<HeistState>();
            state.transform.SetParent(heist, false);
            state.fuseBoxStand = V(9.2f, BasementY, 11.3f);

            // The trays spend the night inside the safe, side by side on its middle shelf (felt top y 0.843), 270 mm into
            // the safe and 160 mm wide, south to north earrings, chains, rings (Batch05 metrics tray_positions), and appear
            // when the safe opens. The pick-up boxes are 60 mm high, so the focus brackets frame the 38 to 48 mm trays
            // (GDD 14.4; review round 1, ruling 3).
            GameObject[] trays =
            {
                MakeLoot(loot, "jewellery tray", 12000, V(9.15f, 0.843f, 12.925f), V(9.42f, 0.903f, 13.085f), gold),
                MakeLoot(loot, "jewellery tray", 12000, V(9.15f, 0.843f, 13.095f), V(9.42f, 0.903f, 13.255f), gold),
                MakeLoot(loot, "jewellery tray", 12000, V(9.15f, 0.843f, 13.265f), V(9.42f, 0.903f, 13.425f), gold),
            };
            foreach (GameObject tray in trays) state.lootTotal += tray.GetComponent<Loot>().value;
            state.lootTotal += AddLoot(loot, "gold bar case", 8000, V(6.95f, 0.9f, 12.3f), V(7.25f, 1.0f, 12.75f), gold);
            state.lootTotal += AddLoot(loot, "watch box", 4000, V(6.95f, 0.9f, 10f), V(7.25f, 1.05f, 10.4f), gold);
            state.lootTotal += AddLoot(loot, "watch box", 4000, V(6.95f, 0.9f, 10.6f), V(7.25f, 1.05f, 11f), gold);
            state.lootTotal += AddLoot(loot, "cash box", 1500, V(0.65f, 0.75f, 10.65f), V(0.95f, 0.9f, 10.95f), gold);

            GameObject safeBody = ground.Find("Props/Safe").gameObject;
            AddLock(safeBody, 3, 0, false);
            safeBody.AddComponent<Safe>().contents = trays;
            SafeOpenColliders(safeBody, ground.Find("Props"));

            Box("Key Card L1", pickups, V(1.95f, 0.9f, 12.3f), V(2.09f, 0.93f, 12.39f), card1, true, false).AddComponent<KeyCard>().level = 1;
            Box("Safe Code Note", pickups, V(0.5f, 0.75f, 11.2f), V(0.7f, 0.78f, 11.4f), paper, true, false).AddComponent<SafeCodeNote>();

            basement.Find("Props/Fuse Box").gameObject.AddComponent<FuseBox>();
            // Not static: a plan can park it on another bay.
            Box("Getaway Van", heist, V(12.5f, 0f, -6.5f), V(14.5f, 1.9f, -2.5f), van, true, false).AddComponent<Getaway>();

            AddCamera(security, "Camera Showroom", V(9.5f, 2.7f, 6.5f), 225f, 22f, 32f, device);
            AddCamera(security, "Camera Corridor", V(4.4f, 2.7f, 13.5f), 180f, 20f, 38f, device);
            AddCamera(security, "Camera Strong Room", V(9.5f, 2.7f, 13.5f), 225f, 30f, 32f, device);

            var route = new[]
            {
                V(5f, 0f, 1.4f), V(2.6f, 0f, 5.9f), V(4.4f, 0f, 10.5f), V(7.6f, 0f, 8.25f), V(4.4f, 0f, 13f), V(1.9f, 0f, 10.75f),
            };
            AddGuard(security, route, guardMaterial, device, card2);
            return route;
        }

        // The open safe as a body (SafeDoor): the box shrinks to the back wall (x 9.5 to 9.63; 380 mm inside behind a
        // 118 mm door), the walls round the 580 x 1425 mm opening come on, and the leaf stands on its hinge axis (8.977,
        // 13.518; Batch05 metrics door_swing) at 105 degrees, 63 mm thick and 630 mm wide, where it lies at x 8.31 to 8.94,
        // z 13.39 to 13.67. It carves the NavMesh, so no one walks through it either. All inactive while the safe is shut.
        public static readonly Vector3 SafeHinge = V(8.977f, 0f, 13.518f);
        public const float SafeOpenAngle = 105f;

        static void SafeOpenColliders(GameObject safeBody, Transform props)
        {
            Transform safe = safeBody.transform;
            var open = new List<GameObject>();
            GameObject Part(string name, Vector3 min, Vector3 max, Transform parent)
            {
                GameObject box = Box(name, props, min, max, LevelKit.Mat("Safe", Color.grey), true, false);
                UnityEngine.Object.DestroyImmediate(box.GetComponent<MeshRenderer>());
                UnityEngine.Object.DestroyImmediate(box.GetComponent<MeshFilter>());
                box.transform.SetParent(parent, true);
                box.SetActive(false);
                open.Add(box);
                return box;
            }

            Part("Safe Wall South", V(9f, 0f, 12.8f), V(9.5f, 1.6f, 12.885f), safe);
            Part("Safe Wall North", V(9f, 0f, 13.465f), V(9.5f, 1.6f, 13.55f), safe);
            Part("Safe Plinth", V(9f, 0f, 12.885f), V(9.5f, 0.12f, 13.465f), safe);
            Part("Safe Top", V(9f, 1.545f, 12.885f), V(9.5f, 1.6f, 13.465f), safe);
            // The three felted shelves (tops 0.473, 0.843, 1.193; the model's), 30 mm behind the rebate: the trays sit on the middle one.
            foreach (float top in new[] { 0.473f, 0.843f, 1.193f })
                Part("Safe Shelf", V(9.148f, top - 0.02f, 12.885f), V(9.5f, top, 13.465f), safe);

            var pivot = new GameObject("Safe Leaf").transform;
            pivot.SetParent(props, false);
            pivot.position = SafeHinge;
            GameObject leaf = Box("Leaf", props, V(9f, 0.123f, 12.86f), V(9.118f, 1.542f, 13.49f), LevelKit.Mat("Safe", Color.grey), true, false);
            UnityEngine.Object.DestroyImmediate(leaf.GetComponent<MeshRenderer>());
            UnityEngine.Object.DestroyImmediate(leaf.GetComponent<MeshFilter>());
            leaf.transform.SetParent(pivot, true);
            var carve = leaf.AddComponent<UnityEngine.AI.NavMeshObstacle>();
            carve.shape = UnityEngine.AI.NavMeshObstacleShape.Box;
            carve.center = Vector3.zero;
            carve.size = Vector3.one;
            carve.carving = true;
            pivot.gameObject.SetActive(false);
            open.Add(pivot.gameObject);

            var door = safeBody.AddComponent<SafeDoor>();
            door.body = safeBody.GetComponent<BoxCollider>();
            door.leafPivot = pivot;
            door.openAngle = SafeOpenAngle;
            door.openColliders = open.ToArray();
            // From the transform, not body.bounds: a collider made this frame has no bounds until physics syncs.
            var b = new Bounds(safe.position, safe.lossyScale);
            Vector3 backMin = V(9.5f, b.min.y, b.min.z), backMax = b.max;
            door.closedCenter = door.body.center;
            door.closedSize = door.body.size;
            door.openCenter = safe.InverseTransformPoint((backMin + backMax) * 0.5f);
            door.openSize = Vector3.Scale(backMax - backMin, V(1f / safe.lossyScale.x, 1f / safe.lossyScale.y, 1f / safe.lossyScale.z));
        }

        // GDD 8 counts load in bags; GDD 13.13 #17: a bag takes eight pieces of jewellery, watches, cash or a small
        // bullion case, so every L1 piece is an eighth of a bag and the whole take (eight pieces) is one bag.
        public const float PieceLoad = 0.125f;

        static GameObject MakeLoot(Transform parent, string label, int value, Vector3 min, Vector3 max, Material material)
        {
            GameObject box = Box(label, parent, min, max, material, true, false);
            var loot = box.AddComponent<Loot>();
            loot.label = label;
            loot.value = value;
            loot.load = PieceLoad;
            return box;
        }

        static int AddLoot(Transform parent, string label, int value, Vector3 min, Vector3 max, Material material)
        {
            MakeLoot(parent, label, value, min, max, material);
            return value;
        }

        static void AddCamera(Transform parent, string name, Vector3 position, float yaw, float pitch, float sweep, Material material)
        {
            var camera = new GameObject(name).AddComponent<SecurityCamera>();
            camera.transform.SetParent(parent, false);
            camera.transform.position = position;

            Unlit(Box("Plate", camera.transform, position + V(-0.12f, 0.24f, -0.12f), position + V(0.12f, 0.3f, 0.12f), material, false, false));
            Unlit(Box("Stem", camera.transform, position + V(-0.03f, 0f, -0.03f), position + V(0.03f, 0.24f, 0.03f), material, false, false));

            var head = new GameObject("Head").transform;
            head.SetParent(camera.transform, false);
            head.rotation = Quaternion.Euler(pitch, yaw, 0f);

            // The housing trails the pivot, so the beam leaves from its front face.
            GameObject housing = GameObject.CreatePrimitive(PrimitiveType.Cube);
            housing.name = "Housing";
            housing.transform.SetParent(head, false);
            housing.transform.localPosition = V(0f, 0f, -0.13f);
            housing.transform.localScale = V(0.12f, 0.12f, 0.26f);
            housing.GetComponent<MeshRenderer>().sharedMaterial = material;
            UnityEngine.Object.DestroyImmediate(housing.GetComponent<Collider>());
            Unlit(housing);

            var beam = head.gameObject.AddComponent<Light>();
            beam.type = LightType.Spot;
            beam.spotAngle = camera.fov;
            beam.innerSpotAngle = camera.fov * 0.8f;
            beam.range = camera.range;
            beam.intensity = 14f;
            beam.shadows = LightShadows.Hard;
            beam.shadowBias = 0.02f;
            beam.shadowNormalBias = 0.2f;

            camera.head = head;
            camera.beam = beam;
            camera.baseYaw = yaw;
            camera.pitch = pitch;
            camera.sweep = sweep;
        }

        static void Unlit(GameObject thing) => thing.GetComponent<MeshRenderer>().shadowCastingMode = ShadowCastingMode.Off;

        static void AddGuard(Transform parent, Vector3[] route, Material material, Material device, Material cardMaterial)
        {
            var root = new GameObject("Guard") { layer = PlayerFactory.PlayerLayer };
            root.transform.SetParent(parent, false);
            root.transform.position = route[0];
            root.AddComponent<Rigidbody>().isKinematic = true;
            root.AddComponent<PhaseGroup>().phase = LevelPhase.Night;

            var agent = root.AddComponent<NavMeshAgent>();
            agent.radius = 0.35f;
            agent.height = 1.8f;
            agent.angularSpeed = 360f;
            agent.acceleration = 20f;
            agent.stoppingDistance = 0.05f;
            agent.obstacleAvoidanceType = ObstacleAvoidanceType.NoObstacleAvoidance;
            agent.enabled = false;

            GameObject body = GameObject.CreatePrimitive(PrimitiveType.Capsule);
            body.name = "Body";
            body.layer = PlayerFactory.PlayerLayer;
            body.transform.SetParent(root.transform, false);
            body.transform.localPosition = V(0f, 0.9f, 0f);
            body.transform.localScale = V(0.7f, 0.9f, 0.7f);
            var renderer = body.GetComponent<MeshRenderer>();
            renderer.sharedMaterial = material;
            renderer.shadowCastingMode = ShadowCastingMode.Off;

            var eye = new GameObject("Eye").transform;
            eye.SetParent(root.transform, false);
            eye.localPosition = V(0f, 1.6f, 0.3f);

            var guard = root.AddComponent<Guard>();

            // The torch cone is the view cone: the light takes its angle and range from the guard's sight.
            var torch = eye.gameObject.AddComponent<Light>();
            torch.type = LightType.Spot;
            torch.spotAngle = guard.fov;
            torch.innerSpotAngle = guard.fov * 0.85f;
            torch.range = guard.range;
            torch.intensity = 8f;
            torch.color = new Color(1f, 0.93f, 0.75f);
            torch.shadows = LightShadows.Hard;
            torch.shadowBias = 0.02f;
            torch.shadowNormalBias = 0.2f;

            // A stub of torch sticking out of the chest, so the beam has a visible source.
            GameObject stub = GameObject.CreatePrimitive(PrimitiveType.Cube);
            stub.name = "Torch";
            stub.layer = PlayerFactory.PlayerLayer;
            stub.transform.SetParent(eye, false);
            stub.transform.localPosition = V(0f, 0f, 0.04f);
            stub.transform.localScale = V(0.09f, 0.09f, 0.24f);
            stub.GetComponent<MeshRenderer>().sharedMaterial = device;
            UnityEngine.Object.DestroyImmediate(stub.GetComponent<Collider>());
            Unlit(stub);

            // The level 2 key card on his belt, at the back. The trigger sits on the Default layer because the
            // guard and his body are on the layer the interactor ignores.
            var belt = new GameObject("Belt Card") { layer = 0 };
            belt.transform.SetParent(root.transform, false);
            belt.transform.localPosition = V(0f, 1f, -0.3f);
            var beltTrigger = belt.AddComponent<SphereCollider>();
            beltTrigger.isTrigger = true;
            beltTrigger.radius = 0.15f;
            var pickpocket = belt.AddComponent<Pickpocket>();
            pickpocket.owner = root.transform;
            pickpocket.level = 2;

            GameObject cardVisual = GameObject.CreatePrimitive(PrimitiveType.Cube);
            cardVisual.name = "Card";
            cardVisual.transform.SetParent(belt.transform, false);
            cardVisual.transform.localPosition = V(0f, 0f, -0.07f);
            cardVisual.transform.localScale = V(0.1f, 0.13f, 0.02f);
            cardVisual.GetComponent<MeshRenderer>().sharedMaterial = cardMaterial;
            UnityEngine.Object.DestroyImmediate(cardVisual.GetComponent<Collider>());
            Unlit(cardVisual);

            guard.route = route;
            guard.eye = eye;
        }

        // Where the night run starts when the plan names this entry: outside it, facing it. On the entry object itself,
        // so it sits next to the entry's IntelSubject.
        static readonly (string gate, Vector3 spawn, float yaw)[] EntryTable =
        {
            ("Front Door", V(5f, 0.02f, -1.2f), 0f),
            ("Back Door", V(4.4f, 0.02f, 15.2f), 180f),
            ("Roof Hatch", V(1.8f, 0.02f, 15.4f), 180f),        // alley, at the foot of the roof ladder
            ("Basement Window", V(6.4f, 0.02f, 14.6f), 90f),    // alley, beside the light well grate
        };

        static void AddEntryPoints(Transform doors, Transform traversals, List<string> problems)
        {
            foreach (var row in EntryTable)
            {
                Transform holder = doors.Find(row.gate) ?? traversals.Find(row.gate);
                if (holder == null) { problems.Add($"Entry table: no door or link named {row.gate}"); continue; }
                if (Array.IndexOf(EntryGates, row.gate) < 0) problems.Add($"Entry table: {row.gate} is not an entry gate");
                var entry = holder.gameObject.AddComponent<EntryPoint>();
                entry.spawn = row.spawn;
                entry.yaw = row.yaw;
            }
        }

        // Where the van can wait. vanPosition is the centre of its footprint at ground level; yaw 0 points it north.
        // The street spot is where the default van stands. The side street is the mouth of the side passage (the
        // level has no side street of its own). The alley is 4 m wide: the van fits against its north wall,
        // opposite the back door, between the roof ladder and the light well.
        static readonly (string name, int cost, Vector3 van, float yaw)[] GetawayTable =
        {
            ("Street", 0, V(13.5f, 0f, -4.5f), 0f),
            ("Side Street", 800, V(10.8f, 0f, -2.6f), 0f),
            ("Alley", 1500, V(5f, 0f, 16.9f), 90f),
        };

        public static readonly Vector2 VanFootprint = new Vector2(2f, 4f);

        static void BuildGetawaySpots(Transform level)
        {
            Material paint = Mat("BayPaint", new Color(0.86f, 0.8f, 0.42f));
            Transform group = Group("Getaway Spots", level);
            foreach (var row in GetawayTable)
            {
                Transform spot = Group(row.name, group);
                spot.SetPositionAndRotation(row.van, Quaternion.Euler(0f, row.yaw, 0f));
                var data = spot.gameObject.AddComponent<GetawaySpot>();
                data.cost = row.cost;
                data.vanPosition = row.van;
                data.vanYaw = row.yaw;

                // A painted bay 0.3 m wider and longer than the van, lines 0.1 m wide, 1 cm proud of the pavement.
                float hx = VanFootprint.x * 0.5f + 0.3f, hz = VanFootprint.y * 0.5f + 0.3f;
                const float w = 0.05f, y0 = 0.002f, y1 = 0.012f;
                foreach (var (min, max) in new[]
                {
                    (V(-hx - w, y0, -hz - w), V(-hx + w, y1, hz + w)),
                    (V(hx - w, y0, -hz - w), V(hx + w, y1, hz + w)),
                    (V(-hx + w, y0, -hz - w), V(hx - w, y1, -hz + w)),
                    (V(-hx + w, y0, hz - w), V(hx - w, y1, hz + w)),
                })
                {
                    GameObject line = Box("Bay Line", spot, min, max, paint, false);
                    line.transform.localPosition = (min + max) * 0.5f;
                    line.transform.localRotation = Quaternion.identity;
                    Unlit(line);
                }
            }
        }

        // The night guard's rota, pinned to a notice board on the staff room's north wall. Reading it (close up)
        // teaches the night guard's route: `reveals` holds the guard's IntelSubject once IntelPass has placed it.
        static IntelSubject BuildRota(Transform board, Material paper)
        {
            Material cork = Mat("Cork", new Color(0.56f, 0.42f, 0.27f));
            Box("Board", board, V(1.6f, 1.2f, 13.87f), V(2.6f, 1.8f, 13.9f), cork, false);
            GameObject sheet = Box("Rota", board, V(1.95f, 1.33f, 13.855f), V(2.16f, 1.63f, 13.865f), paper, false, false);
            Unlit(sheet);
            var subject = sheet.AddComponent<IntelSubject>();
            subject.id = "Ground/Props/Notice Board/Rota";
            subject.kind = IntelKind.Note;
            subject.label = "Night guard rota";
            subject.closeOnly = true;
            subject.reveals = new IntelSubject[0];
            return subject;
        }

        public static readonly Vector3 RotaFocus = V(2.055f, 1.48f, 13.85f);

        // The night guard's subject comes from IntelPass (M3.04). Until that lands there is none and reveals stays empty.
        static void WireRota(IntelSubject rota, Transform security)
        {
            Transform guard = security.Find("Guard");
            IntelSubject subject = guard != null ? guard.GetComponent<IntelSubject>() : null;
            rota.reveals = subject != null ? new[] { subject } : new IntelSubject[0];
            Debug.Log(subject != null
                ? "[DryRun] Rota reveals the night guard's IntelSubject."
                : "[DryRun] Rota: the night guard has no IntelSubject yet (IntelPass is empty); reveals left empty.");
        }

        // Day people, walked in order and then from the start. Stops are (room, position, facing yaw, seconds).
        // Reasoning, timings and sightlines: docs/LEVEL_JEWELLER.md, Day pass. Checked by EncounterAudit (DAY PEOPLE).
        public static readonly (string name, Civilian.Role role, (string room, Vector3 at, float facing, float seconds)[] routine)[] PeopleTable =
        {
            ("Shop Assistant", Civilian.Role.Staff, new[]
            {
                ("Showroom", V(7.3f, 0f, 6.5f), 180f, 50f),          // behind the till, facing the floor
                ("Consultation", V(2.8f, 0f, 8.6f), 270f, 60f),      // across the table from the consultation chair
            }),
            ("Jeweller", Civilian.Role.Staff, new[]
            {
                ("Workshop", V(8.75f, 0f, 8.25f), 90f, 90f),         // at the bench, back to the workshop door
                ("Stockroom", V(8f, 0f, 10.5f), 270f, 20f),          // fetching stock from the shelves: opens the stockroom door
                ("Workshop", V(7.1f, 0f, 8.1f), 180f, 15f),          // at the parts cabinet
            }),
            ("Manager", Civilian.Role.Staff, new[]
            {
                ("Office", V(1.7f, 0f, 10.8f), 270f, 120f),          // at the desk, back to the office door
                ("Showroom", V(3f, 0f, 5.8f), 135f, 45f),            // on the floor by the staff door, watching the sales floor
            }),
            ("Day Guard", Civilian.Role.Guard, new[]
            {
                ("Showroom", V(6.3f, 0f, 0.7f), 180f, 25f),          // beside the front door, watching who comes in
                ("Showroom", V(6.3f, 0f, 0.7f), 330f, 25f),          // same post, watching the floor and the staff door
            }),
            ("Customer A", Civilian.Role.Customer, new[]
            {
                ("Showroom", V(5f, 0f, 2.3f), 0f, 25f),              // display island, south face
                ("Showroom", V(1.8f, 0f, 3.5f), 270f, 20f),          // west counter
                ("Showroom", V(7.3f, 0f, 4.6f), 180f, 15f),          // display tower, north face
                ("Showroom", V(8.2f, 0f, 2.5f), 90f, 20f),           // east counter
            }),
            ("Customer B", Civilian.Role.Customer, new[]
            {
                ("Consultation", V(0.7f, 0f, 8.6f), 90f, 90f),       // consultation chair
                ("Showroom", V(1.8f, 0f, 5f), 270f, 25f),            // west counter, north end
                ("Showroom", V(5f, 0f, 4.5f), 180f, 20f),            // display island, north face
            }),
        };

        public static List<EncounterAudit.Post> Posts()
        {
            var posts = new List<EncounterAudit.Post>();
            foreach (var person in PeopleTable)
                foreach (var stop in person.routine)
                    posts.Add(new EncounterAudit.Post
                    {
                        person = person.name, role = person.role, room = stop.room,
                        position = stop.at, facing = stop.facing, seconds = stop.seconds,
                    });
            return posts;
        }

        // Everything that exists only while the shop is open.
        static Transform BuildDay(Transform level, Material guardMaterial)
        {
            Transform day = Group("Day", level);
            day.gameObject.AddComponent<PhaseGroup>().phase = LevelPhase.Day;
            Transform people = Group("People", day);
            Material staff = Mat("Staff", new Color(0.26f, 0.46f, 0.36f));
            Material customer = Mat("Customer", new Color(0.66f, 0.55f, 0.44f));

            foreach (var person in PeopleTable)
            {
                Material material = person.role == Civilian.Role.Customer ? customer
                    : person.role == Civilian.Role.Guard ? guardMaterial : staff;
                var first = person.routine[0];
                Civilian civilian = CivilianFactory.Create(person.name, people, first.at, person.role, material);
                civilian.transform.rotation = Quaternion.Euler(0f, first.facing, 0f);
                var stops = new Civilian.Stop[person.routine.Length];
                for (int i = 0; i < stops.Length; i++)
                    stops[i] = new Civilian.Stop { position = person.routine[i].at, facing = person.routine[i].facing, seconds = person.routine[i].seconds };
                civilian.routine = stops;
            }

            return day;
        }

        static NavMeshData BakeNavMesh(Transform level, params Transform[] ignored)
        {
            Physics.SyncTransforms();
            var markups = new List<NavMeshBuildMarkup>();
            foreach (Transform root in ignored)
                markups.Add(new NavMeshBuildMarkup { root = root, ignoreFromBuild = true });

            var bounds = new Bounds(V(5f, 1f, 5f), V(32f, 14f, 32f));
            var sources = new List<NavMeshBuildSource>();
            UnityEngine.AI.NavMeshBuilder.CollectSources(bounds, ~(1 << PlayerFactory.PlayerLayer),
                NavMeshCollectGeometry.PhysicsColliders, 0, markups, sources);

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
            Directory.CreateDirectory(Path.GetDirectoryName(NavMeshPath));
            AssetDatabase.CreateAsset(data, NavMeshPath);

            var holder = new GameObject("NavMesh").AddComponent<NavMeshHolder>();
            holder.transform.SetParent(level, false);
            holder.data = data;
            return data;
        }

        // Doors are left out of the bake, so every room must connect to the spawn on the NavMesh.
        static void CheckReachability(NavMeshData data, List<RoomVolume> rooms, Vector3[] route, List<string> problems)
        {
            NavMeshDataInstance instance = NavMesh.AddNavMeshData(data);
            try
            {
                if (!NavMesh.SamplePosition(Spawn, out NavMeshHit start, 1f, NavMesh.AllAreas))
                {
                    problems.Add("Spawn is not on the NavMesh");
                    return;
                }

                var path = new NavMeshPath();
                foreach (RoomVolume room in rooms)
                {
                    if (!NavMesh.SamplePosition(room.anchor, out NavMeshHit end, 1f, NavMesh.AllAreas))
                    {
                        problems.Add($"{room.roomName}: anchor {room.anchor} is not on the NavMesh");
                        continue;
                    }

                    NavMesh.CalculatePath(start.position, end.position, NavMesh.AllAreas, path);
                    if (path.status != NavMeshPathStatus.PathComplete)
                        problems.Add($"{room.roomName}: no walkable path from the street ({path.status})");
                }

                for (int i = 0; i < route.Length; i++)
                {
                    if (!NavMesh.SamplePosition(route[i], out NavMeshHit point, 0.3f, NavMesh.AllAreas))
                    {
                        problems.Add($"Guard waypoint {i} at {route[i]} is not on the NavMesh");
                        continue;
                    }

                    NavMesh.CalculatePath(start.position, point.position, NavMesh.AllAreas, path);
                    if (path.status != NavMeshPathStatus.PathComplete)
                        problems.Add($"Guard waypoint {i} at {route[i]} cannot be reached");
                }
            }
            finally
            {
                instance.Remove();
            }
        }
    }
}
