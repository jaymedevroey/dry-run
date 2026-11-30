using System.Collections.Generic;
using System.Linq;
using DryRun.Heist;
using DryRun.Level;
using UnityEngine;
using UnityEngine.AI;

namespace DryRun.EditorTools
{
    // M6-L1 proof (5): the Jeweller's two build audits run on L1 after the bake. EncounterAudit.RunL1: the guard's route
    // against armed doors, loot and pickup reach, camera coverage of every doorway and the access check (no loot room
    // behind a doorway a camera covers at every sweep angle), the observability of every security asset by day.
    // RouteSolver: two or more solutions per target, approach classes, no quiet blind full take. Reports go to
    // Builds/L1/encounter.txt and Builds/L1/routes.txt; failures join the build's problems.
    public static partial class L1Builder
    {
        public const string EncounterPath = "Builds/L1/encounter.txt";
        public const string RoutesPath = "Builds/L1/routes.txt";

        static void RunAudits(NavMeshData navMesh, L1Layout layout)
        {
            RoomVolume[] volumes = roomsGroup.GetComponentsInChildren<RoomVolume>(true);
            string RoomOfPoint(Vector3 p)
            {
                Vector3 probe = p + Vector3.up * 0.3f;
                foreach (RoomVolume v in volumes)
                    if (v.bounds.Contains(probe)) return v.roomName;
                return "Street";
            }

            var doorways = new List<EncounterAudit.Doorway>();
            foreach (Storey s in storeys)
            foreach (L1Json d in s.data["doors"].Items)
            {
                Vector2 a = d["a"].XZ, b = d["b"].XZ, mid = (a + b) * 0.5f, u = (b - a).normalized;
                doorways.Add(new EncounterAudit.Doorway
                {
                    name = d["name"].S, from = d["from"].S, to = d["to"].S,
                    center = new Vector3(mid.x, s.y, mid.y), across = new Vector3(-u.y, 0f, u.x),
                });
            }

            var links = new List<EncounterAudit.Link>();
            foreach (L1Json t in J["jeweller"]["traversals"].Items)
            {
                if (t["kind"].S == "reach only" || t["from"].S == t["to"].S) continue;
                links.Add(new EncounterAudit.Link { name = t["name"].S, from = t["from"].S, to = t["to"].S });
            }

            foreach (L1Json l in J["jeweller"]["links"].Items)
                links.Add(new EncounterAudit.Link { name = l["by"].S, from = l["from"].S, to = l["to"].S });

            Vector3[] route = J["jeweller"]["guard"]["night_route"].Items.Select(w => w["pos"].V3).ToArray();
            Rect area = Bounds2(BoundaryPolygon());
            EncounterAudit.RunL1(navMesh, level, doorways, links, RoomOfPoint, layout.nightStart.position, route, area,
                storeys.Select(s => s.y).ToArray(), EncounterPath, problems);

            RouteSolver.Layout routes = RouteLayout(RoomOfPoint, route);
            RouteSolver.Run(routes, problems, RoutesPath);
            // L1 also holds its prepared routes to it: each takes everything quietly with its day resources.
            foreach (var prepared in RouteSolver.Analyse(routes).prepared)
                if (prepared.quiet == null) problems.Add($"Route solver: prepared route {prepared.name} has no quiet full take");
        }

        // The lock graph of L1 for the route solver: rooms and the street as nodes, doors and links as gates with their lock,
        // the alarm zone on each gate from its sensor, the shop window and the showcase into the window display, the
        // pickups by night and the resources a day visit can carry in, and the loot as targets.
        static RouteSolver.Layout RouteLayout(System.Func<Vector3, string> roomOf, Vector3[] route)
        {
            // LEVEL_L1 14: A the code (side door), B the stair window left ajar, C power from below (basement pane left
            // ajar, then the fuse box), D power inside the side door's 30 s; each with the safe code from the office.
            var layout = new RouteSolver.Layout
            {
                start = "Street", approachChecks = true,
                prepared = new List<(string, string, ToolId[], System.Func<RouteSolver.Pickup, bool>)>
                {
                    ("A Code", "Side Door", new[] { ToolId.LockPick }, p => p.grantsAlarmCode || p.grantsCode),
                    ("B Window ajar", "Sash", new[] { ToolId.LockPick }, p => p.unlatches == "Sash" || p.grantsCode),
                    ("C Power from below", "Basement Pane", new[] { ToolId.LockPick }, p => p.unlatches == "Basement Pane" || p.powerRoute || p.grantsCode),
                    ("D Power in 30 s", "Side Door", new[] { ToolId.LockPick }, p => p.powerRoute || p.grantsCode),
                },
            };

            RouteSolver.LockSpec Spec(Lock found)
            {
                if (found == null) return null;
                return new RouteSolver.LockSpec
                {
                    tier = found.tier, keyLevel = found.keyLevel, glazing = found.glazing,
                    freeFrom = found.oneSided ? roomOf(found.insidePoint - Vector3.up) : null,
                };
            }

            var entries = new HashSet<string>(J["entries"].Items.Select(e => e["on"].S));
            foreach (Storey s in storeys)
            foreach (L1Json d in s.data["doors"].Items)
            {
                string name = d["name"].S;
                Transform holder = doorsGroup.Find(name);
                layout.gates.Add(new RouteSolver.Gate
                {
                    name = name, a = d["from"].S, b = d["to"].S, lockSpec = Spec(holder != null ? holder.GetComponent<Lock>() : null),
                    entry = d["exterior"].B,
                });
            }

            // The fire escape: the gate onto it (padlock, a panic latch on the stair side); the stair window off its landing.
            // The basement window is two barriers in a row: the grille's padlock into the light shaft, then the pane.
            foreach (L1Json t in J["jeweller"]["traversals"].Items)
            {
                string name = t["name"].S, kind = t["kind"].S;
                if (kind == "reach only" || t["from"].S == t["to"].S) continue;
                Transform holder = traversals.Find(name);
                TraversalLink link = holder != null ? holder.GetComponent<TraversalLink>() : null;
                if (link != null && link.barriers != null && link.barriers.Length > 1)
                {
                    string shaft = name + " Light Shaft";
                    layout.gates.Add(new RouteSolver.Gate { name = name, a = t["from"].S, b = shaft, lockSpec = Spec(link.barriers[0]) });
                    layout.gates.Add(new RouteSolver.Gate { name = link.barriers[1].name, a = shaft, b = t["to"].S, lockSpec = Spec(link.barriers[1]), entry = true });
                    continue;
                }

                Lock own = holder == null ? null : link != null && link.barriers != null && link.barriers.Length == 1 ? link.barriers[0] : holder.GetComponent<Lock>();
                // The perimeter is where the zones are: the stair window is an entry, the stair gate (no sensor) a gate
                // outside it, as the grille is outside the basement pane. The solver checks the zone of the entry it uses.
                bool intoBuilding = t["from"].S == "Street" || t["from"].S == "Fire Escape" ? t["to"].S != "Fire Escape" : false;
                layout.gates.Add(new RouteSolver.Gate { name = own != null && link != null ? own.name : name, a = t["from"].S, b = t["to"].S, lockSpec = Spec(own), entry = intoBuilding });
            }

            foreach (L1Json l in J["jeweller"]["links"].Items)
                layout.gates.Add(new RouteSolver.Gate { name = l["by"].S, a = l["from"].S, b = l["to"].S });

            // The zone on each gate, from the sensors the hook-up placed.
            foreach (Sensor sensor in level.GetComponentsInChildren<Sensor>(true))
            {
                if (sensor.door == null) continue;
                RouteSolver.Gate gate = layout.gates.Find(g => g.name == sensor.door.name);
                if (gate == null && sensor.door.GetComponentInParent<TraversalLink>() is TraversalLink link)
                    gate = layout.gates.Find(g => g.name == link.name);
                if (gate == null) continue;
                gate.zone = sensor.kind == SensorKind.ForcedDoor ? RouteSolver.Zone.ForcedDoor
                    : sensor.entryRoute ? RouteSolver.Zone.EntryDelay : RouteSolver.Zone.Contact;
            }

            // The shop window display: through the laminated pane from the street (crowbar, Z5), or the showcase from the showroom.
            const string display = "Window Display";
            layout.gates.Add(new RouteSolver.Gate
            {
                name = "Shop Window", a = "Street", b = display, oneWay = true, zone = RouteSolver.Zone.GlassBreak,
                lockSpec = new RouteSolver.LockSpec { glazing = true, laminated = true },
            });
            Transform showcase = jeweller.Find("Ground/Window Display/Showcase");
            layout.gates.Add(new RouteSolver.Gate { name = "Showcase", a = "Showroom", b = display, oneWay = true, lockSpec = Spec(showcase != null ? showcase.GetComponent<Lock>() : null) });

            foreach (Vector3 point in route)
            {
                string room = roomOf(point);
                if (!layout.guardRooms.Contains(room)) layout.guardRooms.Add(room);
            }

            foreach (KeyCard card in level.GetComponentsInChildren<KeyCard>(true))
                layout.pickups.Add(new RouteSolver.Pickup { name = $"key card L{card.level}", room = roomOf(card.transform.position), cardLevel = card.level });
            foreach (Pickpocket belt in level.GetComponentsInChildren<Pickpocket>(true))
                layout.pickups.Add(new RouteSolver.Pickup { name = $"guard card L{belt.level}", onGuard = true, cardLevel = belt.level });
            foreach (SafeCodeNote note in level.GetComponentsInChildren<SafeCodeNote>(true))
                layout.pickups.Add(new RouteSolver.Pickup { name = "safe code note", room = roomOf(note.transform.position), grantsCode = true });

            const RouteSolver.Origin Day = RouteSolver.Origin.Day;
            if (level.GetComponentInChildren<SafeCodeNote>(true) != null)
                layout.pickups.Add(new RouteSolver.Pickup { name = "safe code (day)", grantsCode = true, origin = Day });
            if (level.GetComponentInChildren<AlarmCodeNote>(true) != null)
                layout.pickups.Add(new RouteSolver.Pickup { name = "alarm code (day)", grantsAlarmCode = true, origin = Day });
            foreach (Lock padlock in level.GetComponentsInChildren<Lock>(true))
                if (padlock.oneSided && !padlock.openByDay && !padlock.checkedAtClosing && layout.gates.Exists(g => g.name == padlock.name))
                    layout.pickups.Add(new RouteSolver.Pickup { name = padlock.name.ToLowerInvariant() + " left ajar (day)", unlatches = padlock.name, origin = Day });
            foreach (KeyCard card in level.GetComponentsInChildren<KeyCard>(true))
                layout.pickups.Add(new RouteSolver.Pickup { name = $"key card L{card.level} (day)", cardLevel = card.level, origin = Day });
            FuseBox fuseBox = level.GetComponentInChildren<FuseBox>(true);
            AlarmPanel panel = level.GetComponentInChildren<AlarmPanel>(true);
            if (fuseBox != null && panel != null && !panel.standbyBattery)
            {
                layout.fuseBoxRoom = J["jeweller"]["security"]["fuse_box"]["room"].S;
                layout.pickups.Add(new RouteSolver.Pickup { name = "battery fault + fuse box (day)", powerRoute = true, origin = Day });
            }

            Safe safe = level.GetComponentInChildren<Safe>(true);
            var groups = new SortedDictionary<string, RouteSolver.Target>();
            var counts = new Dictionary<string, int>();
            foreach (Loot item in level.Find("Loot").GetComponentsInChildren<Loot>(true))
            {
                bool inSafe = safe != null && System.Array.IndexOf(safe.contents, item.gameObject) >= 0;
                bool inDisplay = item.label == "display watch";
                string room = inDisplay ? display : roomOf(item.transform.position);
                string key = $"{item.label}|{room}|{inSafe}";
                if (!groups.TryGetValue(key, out RouteSolver.Target target))
                {
                    groups[key] = target = new RouteSolver.Target { room = room };
                    counts[key] = 0;
                    if (inSafe)
                    {
                        target.containerName = "Safe";
                        target.container = Spec(safe.GetComponent<Lock>());
                        if (target.container != null) target.container.codeOpens = true;
                        target.seismic = true;
                    }
                }

                counts[key]++;
                target.value += item.value;
                target.name = $"{counts[key]} x {item.label}{(inSafe ? " in the safe" : inDisplay ? " in the window display" : "")}";
            }

            layout.targets.AddRange(groups.Values);
            return layout;
        }
    }
}