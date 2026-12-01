using System.Collections.Generic;
using System.IO;
using System.Linq;
using DryRun.Heist;
using DryRun.Level;
using DryRun.Player;
using UnityEngine;
using UnityEngine.AI;
using UnityEngine.Rendering;
using static DryRun.EditorTools.LevelKit;

namespace DryRun.EditorTools
{
    // M6-L1 hook-up: makes the L1 grey-box a heist. Everything is placed from docs/level/L1_block.json (jeweller.security,
    // loot, guard, day, hiding, police; entries, getaway), with the components the Jeweller uses and the same rules as
    // JewellerBuilder, SecurityPass, EscapePass and IntelPass. What is typed here is rule and grey-box furniture sizes, not
    // layout: positions come from the JSON. LEVEL_L1 sections 6 to 9 and 20.6.
    public static partial class L1Builder
    {
        static Transform heistGroup, lootGroup, securityGroup, alarmGroup, pickupsGroup, dayGroup, hidingGroup, policeGroup, vanObject;
        static HeistState state;

        public const float GuardPostYaw = 230f;

        static Material DeviceMat => M("Device", new Color(0.24f, 0.25f, 0.3f));
        static Material ContactMat => M("Contact", new Color(0.93f, 0.93f, 0.9f));
        static Material ReleaseMat => M("BreakGlass", new Color(0.15f, 0.7f, 0.3f));
        static Material LootMat => M("Loot", new Color(0.95f, 0.75f, 0.2f));
        static Material PaperMat => M("Paper", new Color(0.95f, 0.94f, 0.85f));
        static Material SafeMat => M("Safe", new Color(0.24f, 0.25f, 0.3f));
        static Material GuardMat => M("Guard", new Color(0.16f, 0.22f, 0.42f));
        static Material StaffMat => M("Staff", new Color(0.26f, 0.46f, 0.36f));
        static Material CustomerMat => M("Customer", new Color(0.66f, 0.55f, 0.44f));
        static Material Card1Mat => M("KeyCard1", new Color(0.2f, 0.75f, 0.35f));
        static Material Card2Mat => M("KeyCard2", new Color(0.85f, 0.2f, 0.2f));
        static Material ShutterMat => M("Shutter", new Color(0.5f, 0.52f, 0.54f));
        static Material VanMat => M("Van", new Color(0.62f, 0.64f, 0.66f));

        static Storey Floor(string id) => storeys.First(s => s.id == id);

        // Everything that makes the building a heist. Called after the geometry, the doors, links, starts, entries and
        // getaway spots, before the NavMesh bake (which leaves these groups out) and the reachability check.
        static void BuildHeist()
        {
            heistGroup = Group("Heist", level);
            lootGroup = Group("Loot", level);
            securityGroup = Group("Security", level);
            alarmGroup = Group("Alarm", securityGroup);
            pickupsGroup = Group("Pickups", level);

            state = new GameObject("Heist State").AddComponent<HeistState>();
            state.transform.SetParent(heistGroup, false);
            Vector3 fuse = J["jeweller"]["security"]["fuse_box"]["pos"].V3;
            state.fuseBoxStand = new Vector3(fuse.x - 0.7f, Floor("basement").y, fuse.z);

            FrontPair();
            BuildVan();
            BuildFittings();
            Safe safe = BuildSafeAndLoot();
            BuildKeysAndNotes(out IntelSubject rota);
            BuildCameras();
            Transform guard = BuildGuard();
            BuildAlarm(safe, guard);
            BuildHiding();
            BuildPolice();
            BuildDayPeople();
            BuildRoomGraph();

            RoomSubjects();
            IntelPass.Apply(level, problems);
            IntelSubject guardSubject = guard.GetComponent<IntelSubject>();
            rota.reveals = guardSubject != null ? new[] { guardSubject } : new IntelSubject[0];
            if (guardSubject == null) problems.Add("Heist: the night guard has no IntelSubject for the rota");
        }

        // L1 is the game's level: first in the build (a fresh game starts its day visit); the Jeweller stays loadable by
        // name for its own suites until it is retired.
        static void SetBuildScenes()
        {
            var scenes = new List<UnityEditor.EditorBuildSettingsScene> { new UnityEditor.EditorBuildSettingsScene(ScenePath, true) };
            if (System.IO.File.Exists(JewellerBuilder.ScenePath)) scenes.Add(new UnityEditor.EditorBuildSettingsScene(JewellerBuilder.ScenePath, true));
            UnityEditor.EditorBuildSettings.scenes = scenes.ToArray();
        }

        // A room is looked for at its centre at standing eye height (IntelPlacement). L1's strips and stairwells can have
        // their centre inside a stair spine, a ramp or a showcase: there the focus moves to the nearest free point of the
        // same volume. Rooms whose centre is free get exactly IntelPlacement's subject.
        static void RoomSubjects()
        {
            Physics.SyncTransforms();
            int mask = Sight.Mask;
            foreach (RoomVolume v in roomsGroup.GetComponentsInChildren<RoomVolume>(true))
            {
                Bounds b = v.bounds;
                float y = Mathf.Clamp(v.anchor.y + 1.5f, b.min.y, b.max.y);
                Vector3 centre = new Vector3(b.center.x, y, b.center.z);
                bool Free(Vector3 p) => !Physics.CheckSphere(p, 0.05f, mask, QueryTriggerInteraction.Ignore);
                if (Free(centre)) continue;
                Vector3? best = null;
                for (float r = 0.1f; r < Mathf.Max(b.size.x, b.size.z) && best == null; r += 0.1f)
                    for (int k = 0; k < 16 && best == null; k++)
                    {
                        float a = k * Mathf.PI / 8f;
                        Vector3 p = centre + new Vector3(Mathf.Cos(a), 0f, Mathf.Sin(a)) * r;
                        if (b.Contains(p) && Free(p)) best = p;
                    }

                if (best == null) { problems.Add($"Intel: room volume {v.roomName} has no free point for its focus"); continue; }
                var focus = new GameObject(IntelPlacement.FocusName).transform;
                focus.SetParent(v.transform, false);
                focus.position = best.Value;
                var subject = v.gameObject.AddComponent<IntelSubject>();
                subject.kind = IntelKind.Room;
                subject.label = v.roomName;
                subject.focus = focus;
                subject.range = IntelPlacement.RoomRange;
            }
        }

        // A laminated window is one pane: the wall builder cuts a window's glass where another opening on the same line
        // starts or ends (O03 by the basement grille O04 under it), so the pieces become one box over the whole opening.
        static void WholePane(Cut c)
        {
            if (c.glassPieces.Count <= 1) return;
            Transform parent = c.glass.transform.parent;
            var line = new Line { origin = c.a, dir = (c.b - c.a).normalized };
            foreach (GameObject piece in c.glassPieces) UnityEngine.Object.DestroyImmediate(piece);
            c.glassPieces.Clear();
            c.glass = OBox(c.name, parent, line.At(0f), line.At((c.b - c.a).magnitude), c.y0, c.y1, -0.01f, 0.01f, Glass);
            c.glassPieces.Add(c.glass);
        }

        // Bakes L1's NavMesh again on the scene as it stands (the art import calls it once the fit-out has its colliders,
        // so the guard and the people walk round the cases and chairs too), with the builder's settings and leave-outs,
        // and walks the guard's round, the people's stops, the hiding openings and the posts on it again.
        public static void Rebake(List<string> outProblems, List<string> report)
        {
            problems = new List<string>();
            J = L1Json.Parse(File.ReadAllText(L1Layout.SourcePath));
            level = GameObject.Find("Level").transform;
            doorsGroup = level.Find("Doors");
            traversals = level.Find("Traversals");
            lootGroup = level.Find("Loot");
            securityGroup = level.Find("Security");
            pickupsGroup = level.Find("Pickups");
            dayGroup = level.Find("Day");
            hidingGroup = level.Find("Hiding Spots");
            policeGroup = level.Find("Police");
            vanObject = level.Find("Heist/Getaway Van");
            state = level.GetComponentInChildren<HeistState>(true);
            Transform old = level.Find("NavMesh");
            if (old != null) UnityEngine.Object.DestroyImmediate(old.gameObject);
            GameObject player = GameObject.Find("Player");
            NavMeshData data = BakeNavMesh(player != null ? player.transform : level.Find("Starts"));
            CheckHeistReachability(data);
            report.Add($"navmesh: baked again with the art's colliders; {problems.Count} reachability problems");
            outProblems.AddRange(problems.Select(p => "After the NavMesh re-bake: " + p));
        }

        static IEnumerable<Transform> HeistBakeIgnored() =>
            new[] { lootGroup, securityGroup, pickupsGroup, dayGroup, vanObject, hidingGroup, policeGroup }.Where(t => t != null);

        // ---------------------------------------------------------------- the front door pair (LEVEL_L1 5, O01 O02)

        // The front door of the image is a glazed pair on two hinges. The builder hangs one leaf; here it becomes the
        // active leaf of the pair (half the opening, the lock, the contact and the entry stay on it) and a second leaf on
        // the far jamb turns with it (Door.pairPivot), mirrored, into the showroom.
        static void FrontPair()
        {
            Transform holder = doorsGroup.Find("Front Door");
            Door door = holder != null ? holder.GetComponent<Door>() : null;
            if (door == null) { problems.Add("Front door: no door to make a pair"); return; }
            Transform leaf = door.leaf.transform;
            float full = leaf.localScale.x;                // opening - 0.04
            float hand = Mathf.Sign(leaf.localPosition.x);
            float each = (full + 0.04f) * 0.5f - 0.03f;
            leaf.localScale = new Vector3(each, leaf.localScale.y, leaf.localScale.z);
            leaf.localPosition = new Vector3(hand * each * 0.5f, leaf.localPosition.y, leaf.localPosition.z);
            leaf.GetComponent<MeshFilter>().sharedMesh = BoxMesh(leaf.localScale, MaterialLibrary.TileOf(leaf.GetComponent<MeshRenderer>().sharedMaterial));

            var pairPivot = new GameObject("Pair Pivot").transform;
            pairPivot.SetParent(holder, false);
            pairPivot.localPosition = new Vector3(hand * full, 0f, 0f);
            GameObject pair = Object.Instantiate(leaf.gameObject, pairPivot, false);
            pair.name = "Pair Leaf";
            pair.transform.localPosition = new Vector3(-hand * each * 0.5f, leaf.localPosition.y, leaf.localPosition.z);
            door.pairPivot = pairPivot;
            door.pairLeaf = pair.GetComponent<Collider>();
        }

        // ---------------------------------------------------------------- the crew's van

        // The van V01 stands where the Street spot puts it. Its grey-box vehicle becomes the Getaway (not static: a plan can
        // park it on another bay); the root is the footprint centre at ground level, as HeistState.PlaceVan expects.
        static void BuildVan()
        {
            Transform vehicles = outside.Find("Vehicles");
            L1Json v = J["vehicles"].Items.FirstOrDefault(x => x["kind"].S == "van");
            if (v == null) { problems.Add("Heist: no van in vehicles"); return; }
            Transform old = vehicles != null ? vehicles.Find($"{v["id"].S} {v["name"].S}") : null;
            if (old != null) Object.DestroyImmediate(old.gameObject);
            Vector3 pos = v["pos"].V3, size = v["size"].V3;
            GameObject van = Box("Getaway Van", heistGroup, new Vector3(-size.x * 0.5f, 0f, -size.z * 0.5f), new Vector3(size.x * 0.5f, size.y, size.z * 0.5f), VanMat, true, false);
            GetawaySpot street = level.Find("Getaway Spots").GetComponentsInChildren<GetawaySpot>().FirstOrDefault(s => s.cost == 0);
            Vector3 at = street != null ? street.vanPosition : new Vector3(pos.x, 0f, pos.z);
            float yaw = street != null ? street.vanYaw : v["yaw"].F;
            van.transform.SetPositionAndRotation(at + Vector3.up * size.y * 0.5f, Quaternion.Euler(0f, yaw, 0f));
            van.AddComponent<Getaway>();
            vanObject = van.transform;
        }

        // ---------------------------------------------------------------- furniture the heist needs

        // Grey-box boxes for the pieces the hook-up places things on or in: the office desk (cash box, code note, the
        // knee-hole), the staff room counter (level 1 card) and locker, the strong room shelf, the cellar racking, the
        // notice board. Sizes are kit furniture; places follow the JSON points they carry.
        static void BuildFittings()
        {
            Storey first = Floor("first"), ground = Floor("ground"), basement = Floor("basement");
            Transform f1 = first.parent.Find("Furniture") ?? Group("Furniture", first.parent);
            Transform f0 = ground.parent.Find("Furniture") ?? Group("Furniture", ground.parent);
            Transform fb = basement.parent.Find("Furniture") ?? Group("Furniture", basement.parent);
            float y1 = first.y, y0 = basement.y;

            // Office desk on the footprint of the desk one sees (JSON hiding "desk", Batch43's single pedestal desk): top at
            // 0.74 m, the 0.45 m pedestal at its west end, the modesty panel on the window (south) side, the end panel at
            // the east end; the knee-hole between them open to the north, towards the manager's chair.
            Rect desk = OfficeDesk();
            Box("Office Desk Top", f1, new Vector3(desk.xMin, y1 + 0.70f, desk.yMin), new Vector3(desk.xMax, y1 + 0.74f, desk.yMax), FurnitureMat);
            Box("Office Desk Pedestal", f1, new Vector3(desk.xMin, y1, desk.yMin), new Vector3(desk.xMin + DeskPedestal, y1 + 0.70f, desk.yMax), FurnitureMat);
            Box("Office Desk Modesty", f1, new Vector3(desk.xMin + DeskPedestal, y1 + 0.3f, desk.yMin), new Vector3(desk.xMax, y1 + 0.70f, desk.yMin + 0.03f), FurnitureMat);
            Box("Office Desk End", f1, new Vector3(desk.xMax - 0.035f, y1, desk.yMin + 0.01f), new Vector3(desk.xMax, y1 + 0.70f, desk.yMax - 0.02f), FurnitureMat);

            // Staff room kitchen counter on the east wall under the card, 0.9 m high.
            Vector3 card = J["jeweller"]["security"]["key_cards"].Items.First(c => c["level"].I == 1)["pos"].V3;
            Box("Kitchen Counter", f1, new Vector3(12.25f, y1, card.z - 0.45f), new Vector3(12.7f, card.y - 0.02f, card.z + 0.5f), FurnitureMat);

            // Strong room shelf on the east wall, its board at 0.9 m.
            Vector3 gold = J["jeweller"]["loot"].Items.First(l => l["name"].S == "Gold bar case")["pos"].V3;
            Box("Strong Room Shelf", f0, new Vector3(12.25f, ground.y, 6.55f), new Vector3(12.7f, gold.y - 0.02f, 8.35f), FurnitureMat);
        }

        const float DeskPedestal = 0.45f;

        // The office desk's footprint (x, z) from the knee-hole's JSON entry.
        static Rect OfficeDesk()
        {
            L1Json d = J["jeweller"]["hiding"].Items.First(h => h["name"].S.StartsWith("Office Desk"))["desk"];
            return Rect.MinMaxRect(d[0].F, d[1].F, d[2].F, d[3].F);
        }

        // ---------------------------------------------------------------- the safe and the loot (LEVEL_L1 6)

        public const float PieceLoad = JewellerBuilder.PieceLoad;

        static GameObject MakeLoot(Transform parent, string label, int value, Vector3 centre, Vector3 size)
        {
            GameObject box = Box(label, parent, centre - size * 0.5f, centre + size * 0.5f, LootMat, true, false);
            var loot = box.AddComponent<Loot>();
            loot.label = label;
            loot.value = value;
            loot.load = PieceLoad;
            state.lootTotal += value;
            return box;
        }

        static Safe BuildSafeAndLoot()
        {
            L1Json s = J["jeweller"]["security"]["safe"];
            Vector3 pos = s["pos"].V3, size = s["size"].V3;
            Transform props = Floor("ground").parent.Find("Furniture") ?? Group("Furniture", Floor("ground").parent);
            // Door facing south (yaw 180): the front face at z - depth/2.
            float x0 = pos.x - size.x * 0.5f, x1 = pos.x + size.x * 0.5f, z0 = pos.z - size.z * 0.5f, z1 = pos.z + size.z * 0.5f;
            GameObject body = Box("Safe", props, new Vector3(x0, pos.y, z0), new Vector3(x1, pos.y + size.y, z1), SafeMat, true, false);
            JewellerBuilder.AddLock(body, s["tier"].I, 0, false);
            var safe = body.AddComponent<Safe>();

            var trays = new List<GameObject>();
            foreach (L1Json l in J["jeweller"]["loot"].Items)
            {
                string name = l["name"].S;
                Vector3 p = l["pos"].V3;
                if (name.StartsWith("Jewellery trays"))
                {
                    int count = Mathf.RoundToInt(l["value"].F / l["each"].F);
                    float w = 0.16f, span = count * w + (count - 1) * 0.01f;
                    for (int i = 0; i < count; i++)
                    {
                        float cx = pos.x - span * 0.5f + w * 0.5f + i * (w + 0.01f);
                        trays.Add(MakeLoot(lootGroup, "jewellery tray", l["each"].I, new Vector3(cx, 0.873f, z0 + 0.25f), new Vector3(w, 0.06f, 0.27f)));
                    }
                }
                else if (name.StartsWith("Gold bar"))
                    MakeLoot(lootGroup, "gold bar case", l["value"].I, new Vector3(p.x, p.y + 0.05f, p.z), new Vector3(0.3f, 0.1f, 0.45f));
                else if (name.StartsWith("Watch boxes"))
                {
                    int count = Mathf.RoundToInt(l["value"].F / l["each"].F);
                    for (int i = 0; i < count; i++)
                        MakeLoot(lootGroup, "watch box", l["each"].I, new Vector3(p.x, p.y + 0.075f, p.z - 0.25f + i * 0.5f), new Vector3(0.3f, 0.15f, 0.4f));
                }
                else if (name.StartsWith("Cash box"))
                    MakeLoot(lootGroup, "cash box", l["value"].I, new Vector3(p.x, p.y + 0.075f, p.z), new Vector3(0.3f, 0.15f, 0.3f));
                else if (name.StartsWith("Display watch")) { }    // placed with the showcase (BuildAlarm)
                else problems.Add($"Loot {name}: not placed");
            }

            safe.contents = trays.ToArray();
            SafeOpen(body, x0, x1, z0, z1, pos.y, pos.y + size.y);
            return safe;
        }

        // The open safe as a body (SafeDoor): shut, one box; open, the box shrinks to the back wall and the side walls, top,
        // plinth and shelves come on, so the trays are reached through the opening only. No gameplay leaf: the art swings it.
        static void SafeOpen(GameObject body, float x0, float x1, float z0, float z1, float y0, float y1)
        {
            Transform safe = body.transform;
            var open = new List<GameObject>();
            void Part(string name, Vector3 min, Vector3 max)
            {
                GameObject box = Box(name, safe.parent, min, max, SafeMat, true, false);
                Object.DestroyImmediate(box.GetComponent<MeshRenderer>());
                Object.DestroyImmediate(box.GetComponent<MeshFilter>());
                box.transform.SetParent(safe, true);
                box.SetActive(false);
                open.Add(box);
            }

            const float wall = 0.085f;
            Part("Safe Wall West", new Vector3(x0, y0, z0), new Vector3(x0 + wall, y1, z1));
            Part("Safe Wall East", new Vector3(x1 - wall, y0, z0), new Vector3(x1, y1, z1));
            Part("Safe Plinth", new Vector3(x0, y0, z0), new Vector3(x1, y0 + 0.12f, z1));
            Part("Safe Top", new Vector3(x0, y1 - 0.055f, z0), new Vector3(x1, y1, z1));
            foreach (float top in new[] { 0.473f, 0.843f, 1.193f })
                Part("Safe Shelf", new Vector3(x0 + wall, y0 + top - 0.02f, z0 + 0.03f), new Vector3(x1 - wall, y0 + top, z1));

            var door = body.AddComponent<SafeDoor>();
            door.body = body.GetComponent<BoxCollider>();
            door.openColliders = open.ToArray();
            door.closedCenter = door.body.center;
            door.closedSize = door.body.size;
            var b = new Bounds(safe.position, safe.lossyScale);
            Vector3 backMin = new Vector3(b.min.x, b.min.y, z1 - 0.13f), backMax = b.max;
            door.openCenter = safe.InverseTransformPoint((backMin + backMax) * 0.5f);
            door.openSize = Vector3.Scale(backMax - backMin, new Vector3(1f / safe.lossyScale.x, 1f / safe.lossyScale.y, 1f / safe.lossyScale.z));
        }

        // ---------------------------------------------------------------- keys, cards, notes (LEVEL_L1 7)

        static void BuildKeysAndNotes(out IntelSubject rota)
        {
            L1Json sec = J["jeweller"]["security"];
            foreach (L1Json c in sec["key_cards"].Items)
            {
                if (c["pos"].IsNull) continue;      // the level 2 card is on the guard's belt
                Vector3 p = c["pos"].V3;
                Box($"Key Card L{c["level"].I}", pickupsGroup, p + new Vector3(-0.07f, 0f, -0.045f), p + new Vector3(0.07f, 0.03f, 0.045f),
                    c["level"].I >= 2 ? Card2Mat : Card1Mat, true, false).AddComponent<KeyCard>().level = c["level"].I;
            }

            rota = null;
            foreach (L1Json n in sec["notes"].Items)
            {
                Vector3 p = n["pos"].V3;
                string name = n["name"].S;
                if (name.StartsWith("Safe code"))
                    Box("Safe Code Note", pickupsGroup, p + new Vector3(-0.1f, 0f, -0.1f), p + new Vector3(0.1f, 0.03f, 0.1f), PaperMat, true, false).AddComponent<SafeCodeNote>();
                else if (name == "Rota")
                {
                    // On the notice board of the staff room's east wall: a cork board, the rota pinned to it.
                    Transform board = Group("Notice Board", pickupsGroup);
                    Box("Board", board, new Vector3(12.68f, p.y - 0.35f, p.z - 0.3f), new Vector3(12.7f, p.y + 0.35f, p.z + 0.45f), M("Cork", new Color(0.56f, 0.42f, 0.27f)), false);
                    GameObject sheet = Box("Rota", board, new Vector3(12.665f, p.y - 0.15f, p.z - 0.1f), new Vector3(12.675f, p.y + 0.15f, p.z + 0.1f), PaperMat, true, false);
                    var subject = sheet.AddComponent<IntelSubject>();
                    subject.id = "Pickups/Notice Board/Rota";
                    subject.kind = IntelKind.Note;
                    subject.label = "Night guard rota";
                    subject.closeOnly = true;
                    subject.reveals = new IntelSubject[0];
                    rota = subject;
                }
            }

            if (rota == null) problems.Add("Heist: no rota in jeweller.security.notes");
        }

        // ---------------------------------------------------------------- cameras

        static void BuildCameras()
        {
            foreach (L1Json c in J["jeweller"]["security"]["cameras"].Items)
            {
                var camera = AddCamera(securityGroup, "Camera " + c["name"].S, c["pos"].V3, c["yaw"].F, c["pitch"].F, c["sweep"].F);
                camera.fov = c["fov"].F;
                camera.range = c["range"].F;
                camera.period = c["sweep_period_s"].F;
                camera.beam.spotAngle = camera.fov;
                camera.beam.innerSpotAngle = camera.fov * 0.8f;
                camera.beam.range = camera.range;
            }
        }

        static void Unlit(GameObject thing) => thing.GetComponent<MeshRenderer>().shadowCastingMode = ShadowCastingMode.Off;

        static SecurityCamera AddCamera(Transform parent, string name, Vector3 position, float yaw, float pitch, float sweep)
        {
            var camera = new GameObject(name).AddComponent<SecurityCamera>();
            camera.transform.SetParent(parent, false);
            camera.transform.position = position;
            Unlit(Box("Plate", camera.transform, position + new Vector3(-0.12f, 0.24f, -0.12f), position + new Vector3(0.12f, 0.3f, 0.12f), DeviceMat, false, false));
            Unlit(Box("Stem", camera.transform, position + new Vector3(-0.03f, 0f, -0.03f), position + new Vector3(0.03f, 0.24f, 0.03f), DeviceMat, false, false));
            var head = new GameObject("Head").transform;
            head.SetParent(camera.transform, false);
            head.rotation = Quaternion.Euler(pitch, yaw, 0f);
            GameObject housing = GameObject.CreatePrimitive(PrimitiveType.Cube);
            housing.name = "Housing";
            housing.transform.SetParent(head, false);
            housing.transform.localPosition = new Vector3(0f, 0f, -0.13f);
            housing.transform.localScale = new Vector3(0.12f, 0.12f, 0.26f);
            housing.GetComponent<MeshRenderer>().sharedMaterial = DeviceMat;
            Object.DestroyImmediate(housing.GetComponent<Collider>());
            Unlit(housing);
            var beam = head.gameObject.AddComponent<Light>();
            beam.type = LightType.Spot;
            beam.spotAngle = camera.fov;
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
            return camera;
        }

        // ---------------------------------------------------------------- the night guard (LEVEL_L1 6; GDD 13.6)

        // Unarmed. He carries the level 2 card on his belt (the office and strong room doors open to it) and the panic
        // pendant; his round is the JSON's route over both floors. On an alarm he takes his post in the showroom, at the
        // first point of his round, facing the front door the police come in by.
        static Transform BuildGuard()
        {
            L1Json g = J["jeweller"]["guard"];
            Vector3[] route = g["night_route"].Items.Select(p => p["pos"].V3).ToArray();
            var root = new GameObject("Guard") { layer = PlayerFactory.PlayerLayer };
            root.transform.SetParent(securityGroup, false);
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
            body.transform.localPosition = new Vector3(0f, 0.9f, 0f);
            body.transform.localScale = new Vector3(0.7f, 0.9f, 0.7f);
            body.GetComponent<MeshRenderer>().sharedMaterial = GuardMat;
            body.GetComponent<MeshRenderer>().shadowCastingMode = ShadowCastingMode.Off;

            var eye = new GameObject("Eye").transform;
            eye.SetParent(root.transform, false);
            eye.localPosition = new Vector3(0f, g["sight"]["eye"].F, 0.3f);

            var guard = root.AddComponent<Guard>();
            guard.fov = g["sight"]["fov"].F;
            guard.range = g["sight"]["range"].F;
            guard.patrolSpeed = g["speed"].F;
            guard.waitAtPoint = g["dwell_s"].F;
            guard.post = route[0];
            guard.postYaw = GuardPostYaw;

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
            GameObject stub = GameObject.CreatePrimitive(PrimitiveType.Cube);
            stub.name = "Torch";
            stub.layer = PlayerFactory.PlayerLayer;
            stub.transform.SetParent(eye, false);
            stub.transform.localPosition = new Vector3(0f, 0f, 0.04f);
            stub.transform.localScale = new Vector3(0.09f, 0.09f, 0.24f);
            stub.GetComponent<MeshRenderer>().sharedMaterial = DeviceMat;
            Object.DestroyImmediate(stub.GetComponent<Collider>());
            Unlit(stub);

            var belt = new GameObject("Belt Card") { layer = 0 };
            belt.transform.SetParent(root.transform, false);
            belt.transform.localPosition = new Vector3(0f, 1f, -0.3f);
            var trigger = belt.AddComponent<SphereCollider>();
            trigger.isTrigger = true;
            trigger.radius = 0.15f;
            var pickpocket = belt.AddComponent<Pickpocket>();
            pickpocket.owner = root.transform;
            pickpocket.level = 2;
            GameObject cardVisual = GameObject.CreatePrimitive(PrimitiveType.Cube);
            cardVisual.name = "Card";
            cardVisual.transform.SetParent(belt.transform, false);
            cardVisual.transform.localPosition = new Vector3(0f, 0f, -0.07f);
            cardVisual.transform.localScale = new Vector3(0.1f, 0.13f, 0.02f);
            cardVisual.GetComponent<MeshRenderer>().sharedMaterial = Card2Mat;
            Object.DestroyImmediate(cardVisual.GetComponent<Collider>());
            Unlit(cardVisual);

            guard.route = route;
            guard.eye = eye;
            return root.transform;
        }

        // ---------------------------------------------------------------- the alarm (LEVEL_L1 6; GDD 13.3, 13.4)

        static void BuildAlarm(Safe safe, Transform guard)
        {
            L1Json sec = J["jeweller"]["security"], alarm = sec["alarm"];
            Vector3 p = alarm["panel"]["pos"].V3;
            var panel = DeviceBox("Alarm Panel", alarmGroup, Free(p, 0.12f), new Vector3(0.12f, 0.5f, 0.4f), DeviceMat).AddComponent<AlarmPanel>();
            panel.code = alarm["panel"]["code"].I.ToString();
            panel.standbyBattery = alarm["panel"]["standbyBattery"].B;

            Vector3 f = sec["fuse_box"]["pos"].V3;
            DeviceBox("Fuse Box", alarmGroup, Free(f, 0.12f), new Vector3(0.12f, 0.5f, 0.4f), DeviceMat).AddComponent<FuseBox>();

            Vector3 k = alarm["keypad"]["pos"].V3;
            DeviceBox("Keypad", alarmGroup, Free(k, 0.04f), new Vector3(0.04f, 0.16f, 0.16f), DeviceMat).AddComponent<Keypad>().panel = panel;

            // The closing checklist exists by day only (it is taken down when the shop closes); its intel stays.
            Vector3 c = alarm["checklist"]["pos"].V3;
            Transform dayBoard = Group("Day Board", alarmGroup);
            if (alarm["checklist"].Get("day_only").IsNull || alarm["checklist"]["day_only"].B) dayBoard.gameObject.AddComponent<PhaseGroup>().phase = LevelPhase.Day;
            Box("Closing Checklist", dayBoard, new Vector3(12.665f, c.y - 0.15f, c.z - 0.1f), new Vector3(12.675f, c.y + 0.15f, c.z + 0.1f), PaperMat, true, false)
                .AddComponent<AlarmCodeNote>();

            // The bell box on the street face of the side passage: the alarm's outside tell, no behaviour of its own.
            Vector3 bell = alarm["bell_box"]["pos"].V3;
            Box("Bell Box", alarmGroup, bell + new Vector3(-0.2f, -0.25f, -0.08f), bell + new Vector3(0.2f, 0.25f, 0.0f), M("BellBox", new Color(0.62f, 0.62f, 0.6f)), false, false);

            GlassPane shopPane = FindShopPane(), canalPane = CanalPane();
            BuildShutter();
            Loot watch = BuildShowcase();

            foreach (L1Json z in alarm["zones"].Items)
            {
                string device = z["device"].S, target = z["target"].S, mode = z["mode"].S;
                if (device == "Panic Pendant")
                {
                    GameObject pendant = Box("Panic Pendant", guard, guard.position + new Vector3(0.1f, 1.3f, 0.3f), guard.position + new Vector3(0.16f, 1.38f, 0.33f), ReleaseMat, false, false);
                    pendant.layer = PlayerFactory.PlayerLayer;
                    pendant.AddComponent<PanicButton>().label = "panic pendant";
                    continue;
                }

                Vector3 at = Free(z["pos"].V3, 0.08f);
                GameObject box = DeviceBox(device, alarmGroup, at, new Vector3(0.08f, 0.06f, 0.08f), ContactMat);
                var sensor = box.AddComponent<Sensor>();
                sensor.zone = z["zone"].S;
                sensor.alarm = z["kind"].S == "silent" ? AlarmKind.Silent : AlarmKind.Loud;
                sensor.entryRoute = mode.StartsWith("entry route");
                if (device.StartsWith("Glass Break"))
                {
                    sensor.kind = SensorKind.GlassBreak;
                    sensor.pane = target.StartsWith("Canal") ? canalPane : shopPane;
                    if (sensor.pane == null) problems.Add($"Alarm: {device} has no pane");
                }
                else if (device.Contains("Seismic"))
                {
                    sensor.kind = SensorKind.Seismic;
                    sensor.safe = safe;
                }
                else
                {
                    sensor.kind = mode.Contains("tool-opened") ? SensorKind.ForcedDoor : SensorKind.Contact;
                    sensor.door = TargetDoor(target);
                    if (sensor.door == null) problems.Add($"Alarm: {device} has no door {target}");
                }
            }

            foreach (L1Json m in sec["maglocks"].Items)
            {
                Transform holder = doorsGroup.Find(m["door"].S);
                Door door = holder != null ? holder.GetComponent<Door>() : null;
                if (door == null) { problems.Add($"Alarm: no door {m["door"].S} for its maglock"); continue; }
                var maglock = holder.gameObject.AddComponent<Maglock>();
                maglock.door = door;
                // The magnet under the head on the approach side (away from the egress side), the bolt caps its tell.
                string egress = m["egress_side"].S;
                Vector3 centre = door.leaf.transform.position;
                Vector3 toEgress = EgressDirection(holder, egress);
                Vector3 along = Abs(Vector3.Cross(Vector3.up, toEgress));
                Vector3 mc = new Vector3(centre.x, holder.position.y + 2.15f, centre.z) - toEgress * (half + 0.04f);
                Vector3 extent = (along * 0.9f + Abs(toEgress) * 0.06f + Vector3.up * 0.08f) * 0.5f;
                GameObject magnet = Box(IntelPlacement.MagnetName, alarmGroup, mc - extent, mc + extent, DeviceMat, false, false);
                magnet.transform.SetParent(holder, true);
                var focus = new GameObject(IntelPlacement.FocusName).transform;
                focus.SetParent(magnet.transform, true);
                focus.position = mc - toEgress * 0.06f - Vector3.up * 0.1f;
                Vector3 g = m["break_glass"].V3;
                DeviceBox("Break Glass " + m["door"].S.Replace(" Door", ""), alarmGroup, Free(g, 0.06f), new Vector3(0.08f, 0.15f, 0.12f), ReleaseMat).AddComponent<BreakGlass>().maglock = maglock;
            }

            if (watch == null) problems.Add("Alarm: no display watch");
        }

        static Vector3 Abs(Vector3 v) => new Vector3(Mathf.Abs(v.x), Mathf.Abs(v.y), Mathf.Abs(v.z));

        // Unit direction from a door's line towards the named room (plan).
        static Vector3 EgressDirection(Transform holder, string room)
        {
            Vector3 f = holder.forward;
            Vector3 c = holder.position + Vector3.up;
            foreach (RoomVolume v in roomsGroup.GetComponentsInChildren<RoomVolume>())
            {
                if (v.roomName != room) continue;
                if (v.bounds.Contains(c + f * 0.6f)) return new Vector3(f.x, 0f, f.z).normalized;
                if (v.bounds.Contains(c - f * 0.6f)) return -new Vector3(f.x, 0f, f.z).normalized;
            }

            problems.Add($"Maglock on {holder.name}: neither side is {room}");
            return Vector3.zero;
        }

        static Door TargetDoor(string target)
        {
            Transform t = doorsGroup.Find(target);
            if (t != null) return t.GetComponent<Door>();
            TraversalLink link = traversals.Find(target)?.GetComponent<TraversalLink>();
            if (link == null || link.opens == null) return null;
            // The pane or sash: the glazing leaf of the link.
            return link.opens.FirstOrDefault(d => d.label == "pane" || d.label == "sash") ?? link.opens.LastOrDefault();
        }

        static GameObject DeviceBox(string name, Transform parent, Vector3 centre, Vector3 size, Material m) =>
            Box(name, parent, centre - size * 0.5f, centre + size * 0.5f, m, true, false);

        // The JSON puts a device on the line of the wall it is fixed to: move it to the nearest point where a small box is
        // clear of the building (the room side of that wall), at most 0.6 m away.
        static Vector3 Free(Vector3 p, float size)
        {
            Physics.SyncTransforms();
            int mask = ~(1 << PlayerFactory.PlayerLayer);
            bool Clear(Vector3 q) => !Physics.CheckBox(q, Vector3.one * size * 0.5f, Quaternion.identity, mask, QueryTriggerInteraction.Ignore);
            if (Clear(p)) return p;
            for (float d = 0.02f; d <= 0.6f; d += 0.02f)
                foreach (Vector3 dir in new[] { Vector3.forward, Vector3.back, Vector3.right, Vector3.left })
                    if (Clear(p + dir * d)) return p + dir * d;
            problems.Add($"Device at {p}: no free place within 0.6 m");
            return p;
        }

        static GlassPane FindShopPane()
        {
            Transform t = traversals.Find("Shop Window (smash)/Pane");
            GlassPane pane = t != null ? t.GetComponent<GlassPane>() : null;
            if (pane == null) problems.Add("Alarm: no shop window pane");
            return pane;
        }

        // The canal window O12, the second display: laminated like the shop window (crowbar only), reach to its open bed.
        static GlassPane CanalPane()
        {
            Cut cut = cuts.FirstOrDefault(c => c.id == "O12" && c.glass != null);
            if (cut == null) { problems.Add("Alarm: no glass in the canal window O12"); return null; }
            WholePane(cut);
            cut.glass.name = "Canal Pane";
            cut.glass.isStatic = false;
            var pane = cut.glass.AddComponent<GlassPane>();
            pane.pane = cut.glass.GetComponent<Collider>();
            return pane;
        }

        // The external roller shutter over the shop window O03 (LEVEL_L1 6, GDD 13.4): half raised day and night (bottom
        // lath at 2.15 m), down to the sill in 3 s on a loud alarm while powered (Shutter). No player means raises it.
        static void BuildShutter()
        {
            L1Json sh = J["jeweller"]["security"]["shutter"];
            L1Json o = J["openings"].Items.First(x => x["id"].S == sh["opening"].S);
            Vector2 a = o["a"].XZ, b = o["b"].XZ;
            float up = sh["day_night_bottom_y"].F, down = sh["down_bottom_y"].F, head = o["head"].F;
            float drop = up - down, height = head - down;
            var root = new GameObject("Shop Window Shutter");
            root.transform.SetParent(alarmGroup, false);
            root.transform.position = new Vector3((a.x + b.x) * 0.5f, 0f, (a.y + b.y) * 0.5f);
            var shutter = root.AddComponent<Shutter>();
            // Outside the facade (the wall's outer face is half a wall south of its line); the opening runs along x.
            float zf = a.y - half - 0.06f;
            GameObject leaf = Box("Leaf", root.transform, new Vector3(a.x, up, zf - 0.02f), new Vector3(b.x, up + height, zf + 0.02f), ShutterMat, true, false);
            Box("Housing", root.transform, new Vector3(a.x - 0.05f, head, zf - 0.12f), new Vector3(b.x + 0.05f, head + 0.3f, zf + 0.04f), ShutterMat, false, false);
            shutter.leaf = leaf.transform;
            shutter.upPosition = leaf.transform.localPosition;
            shutter.downPosition = leaf.transform.localPosition - new Vector3(0f, drop, 0f);
            if (drop <= 0f) problems.Add("Shutter: its night position is not above its down position");
        }

        // The showcase door in the closed back of the shop window display (O03): tier 1, card level 1, hinged at the
        // display's east end, opening into the showroom; the display watch on the bed behind it.
        static Loot BuildShowcase()
        {
            L1Json sc = J["jeweller"]["security"]["showcase"];
            Transform display = Floor("ground").parent.Find("Window Display");
            Transform back = display != null ? display.Find("Display Back") : null;
            if (back == null) { problems.Add("Showcase: no display back"); return null; }
            Vector3 hinge = sc["pos"].V3;
            Bounds bb = back.GetComponent<Renderer>().bounds;
            float z0 = bb.min.z, z1 = bb.max.z, y0 = bb.min.y, y1 = bb.max.y, x0 = bb.min.x, x1 = bb.max.x;
            const float width = 0.8f, doorHead = 2.0f;
            float door0 = Mathf.Max(x0, hinge.x - width), door1 = Mathf.Min(x1, hinge.x);
            Object.DestroyImmediate(back.gameObject);
            if (door0 > x0 + 0.01f) Box("Display Back", display, new Vector3(x0, y0, z0), new Vector3(door0, y1, z1), Prop);
            if (door1 < x1 - 0.01f) Box("Display Back", display, new Vector3(door1, y0, z0), new Vector3(x1, y1, z1), Prop);
            Box("Display Back Head", display, new Vector3(door0, doorHead, z0), new Vector3(door1, y1, z1), Prop);
            float w = door1 - door0 - 0.04f, h = doorHead - y0 - 0.04f;
            Door door = Flap("Showcase", display, new Vector3(door1 - 0.02f, y0, (z0 + z1) * 0.5f), Quaternion.identity,
                new Vector3(-w * 0.5f, 0.01f + h * 0.5f, 0f), new Vector3(w, h, z1 - z0), Vector3.up, 90f, false, DoorMat);
            door.label = "showcase";
            door.doorway = false;
            Lock showcase = JewellerBuilder.AddLock(door.gameObject, sc["tier"].I, sc["keyLevel"].I, false);

            L1Json wl = J["jeweller"]["loot"].Items.First(l => l["name"].S.StartsWith("Display watch"));
            Vector3 wp = wl["pos"].V3;
            GameObject watch = MakeLoot(lootGroup, "display watch", wl["value"].I, new Vector3(wp.x, y0 + 0.0375f, wp.z), new Vector3(0.1f, 0.075f, 0.09f));
            SecurityPass.Showcased[watch] = showcase;
            return watch.GetComponent<Loot>();
        }

        // ---------------------------------------------------------------- hiding (LEVEL_L1 9; GDD 13.7)

        static void BuildHiding()
        {
            hidingGroup = Group("Hiding Spots", level);
            Storey first = Floor("first"), basement = Floor("basement");
            foreach (L1Json h in J["jeweller"]["hiding"].Items)
            {
                string name = h["name"].S;
                Vector3 opening = h["opening"].V3;
                HidingSpot.Stance stance = h["stance"].S == "stand" ? HidingSpot.Stance.Stand : HidingSpot.Stance.Crouch;
                Bounds v;
                if (name.StartsWith("Office Desk"))
                {
                    // the knee-hole: between the pedestal and the end panel, behind the modesty panel, to the desk's front
                    Rect desk = OfficeDesk();
                    v = MinMax(new Vector3(desk.xMin + DeskPedestal + 0.02f, first.y - 0.05f, desk.yMin + 0.04f), new Vector3(desk.xMax - 0.05f, first.y + 0.69f, desk.yMax));
                    if (!desk.Contains(new Vector2(opening.x, opening.z))) problems.Add($"Hiding {name}: the opening is not at the desk");
                }
                else if (name.StartsWith("Staff Locker"))
                {
                    v = MinMax(new Vector3(12.05f, first.y - 0.05f, opening.z - 0.2f), new Vector3(12.67f, first.y + 1.95f, opening.z + 0.5f));
                    Locker(first.parent.Find("Furniture"), v, first.y);
                }
                else if (name.StartsWith("Cellar Racking"))
                {
                    // The west bay of the longspan racking on the cellar's north wall (Batch42): its foot is empty below
                    // 1.13 m, from the west wall to 0.45 m past the opening, behind the bay's front at the opening.
                    v = MinMax(new Vector3(3.75f, basement.y - 0.05f, opening.z + 0.02f), new Vector3(opening.x + 0.45f, basement.y + 1.13f, 9.27f));
                    Racking(basement.parent.Find("Furniture") ?? Group("Furniture", basement.parent), v, basement.y);
                }
                else if (!h["volume"].IsNull)
                {
                    L1Json r = h["volume"];
                    v = MinMax(new Vector3(r[0].F, opening.y - 0.05f, r[1].F), new Vector3(r[2].F, opening.y + 1.1f, r[3].F));
                }
                else { problems.Add($"Hiding {name}: no volume rule"); continue; }

                var spot = new GameObject(name).AddComponent<HidingSpot>();
                spot.transform.SetParent(hidingGroup, false);
                spot.transform.position = v.center;
                spot.volume = v;
                spot.opening = opening;
                spot.room = h["room"].S;
                spot.stance = stance;
                float height = v.max.y - (v.min.y + 0.05f);
                if (stance == HidingSpot.Stance.Crouch && height < HidingSpot.CrouchHeight) spot.clearance = height;
            }
        }

        static Bounds MinMax(Vector3 min, Vector3 max)
        {
            var b = new Bounds();
            b.SetMinMax(min, max);
            return b;
        }

        // A full-height staff locker against the staff room's east wall, its door on the west face, hinged at the south.
        static void Locker(Transform parent, Bounds v, float y)
        {
            Transform locker = Group("Staff Locker", parent);
            const float t = 0.03f, top = 2.0f;
            float x0 = v.min.x - 0.02f, x1 = 12.7f, z0 = v.min.z - t, z1 = v.max.z + t;
            Box("Side South", locker, new Vector3(x0, y, z0), new Vector3(x1, y + top, z0 + t), Prop);
            Box("Side North", locker, new Vector3(x0, y, z1 - t), new Vector3(x1, y + top, z1), Prop);
            Box("Top", locker, new Vector3(x0, y + top - t, z0), new Vector3(x1, y + top, z1), Prop);
            float width = z1 - z0 - 2f * t - 0.02f, height = top - t - 0.03f;
            // Leaf along +z from its south hinge (local +x after a -90 yaw), opening west into the room.
            Door leaf = Flap("Locker Door", locker, new Vector3(x0 + 0.015f, y, z0 + t + 0.01f), Quaternion.Euler(0f, -90f, 0f),
                new Vector3(width * 0.5f, 0.01f + height * 0.5f, 0f), new Vector3(width, height, 0.03f), Vector3.up, -90f, false, DoorMat);
            leaf.label = "locker";
            leaf.doorway = false;
        }

        static void Racking(Transform parent, Bounds v, float y)
        {
            Transform rack = Group("Cellar Racking", parent);
            const float post = 0.05f;
            foreach (float x in new[] { v.min.x - post, v.max.x })
                Box("Upright", rack, new Vector3(x, y, v.min.z), new Vector3(x + post, y + 2.3f, v.max.z), Prop);
            Box("Deck", rack, new Vector3(v.min.x, v.max.y, v.min.z), new Vector3(v.max.x, v.max.y + 0.11f, v.max.z), Prop);
            Box("Deck", rack, new Vector3(v.min.x, y + 1.74f, v.min.z), new Vector3(v.max.x, y + 1.78f, v.max.z), Prop);
        }

        // ---------------------------------------------------------------- police (LEVEL_L1 9; GDD 13.5)

        static void BuildPolice()
        {
            policeGroup = Group("Police", level);
            Transform posts = Group("Posts", policeGroup), cars = Group("Cars", policeGroup);
            L1Json pol = J["jeweller"]["police"];
            var carAt = new Dictionary<int, Vector3>();
            foreach (L1Json c in pol["cars"].Items)
            {
                Transform car = Group(c["name"].S, cars);
                car.SetPositionAndRotation(c["pos"].V3, Quaternion.Euler(0f, c["yaw"].F, 0f));
                string n = c["name"].S;
                int stage = n.Contains("1") ? 1 : n.Contains("2") ? 2 : 3;
                carAt[stage] = c["pos"].V3;
            }

            foreach (L1Json p in pol["posts"].Items)
            {
                int stage = p["stage"].I;
                string name = p["name"].S;
                Vector3 at = p["pos"].V3;
                bool team = name.StartsWith("Entry");
                int count = team ? 3 : 1;
                for (int i = 0; i < count; i++)
                {
                    // The entry team: three officers side by side, 0.7 m apart across the line they face.
                    Vector3 side = Quaternion.Euler(0f, p["yaw"].F, 0f) * Vector3.right;
                    Vector3 pos = team ? at + side * (0.7f * (i - 1)) : at;
                    var post = new GameObject(team ? $"Entry {i + 1}" : name).AddComponent<PolicePost>();
                    post.transform.SetParent(posts, false);
                    post.transform.SetPositionAndRotation(pos, Quaternion.Euler(0f, p["yaw"].F, 0f));
                    post.stage = stage;
                    post.role = team ? PolicePost.Role.Entry : PolicePost.Role.Perimeter;
                    post.position = pos;
                    post.yaw = p["yaw"].F;
                    post.sweep = p["sweep"].F;
                    post.watches = p["watches"].S;
                    post.carStand = carAt.TryGetValue(stage, out Vector3 car) ? car : pos;
                }
            }
        }

        // ---------------------------------------------------------------- the day (LEVEL_L1 8)

        static void BuildDayPeople()
        {
            dayGroup = Group("Day", level);
            dayGroup.gameObject.AddComponent<PhaseGroup>().phase = LevelPhase.Day;
            Transform people = Group("People", dayGroup);
            L1Json day = J["jeweller"]["day"];
            foreach (L1Json person in day["people"].Items)
            {
                string role = person["role"].S;
                Civilian.Role r = role == "customer" ? Civilian.Role.Customer : role == "guard" ? Civilian.Role.Guard : Civilian.Role.Staff;
                Material m = r == Civilian.Role.Customer ? CustomerMat : r == Civilian.Role.Guard ? GuardMat : StaffMat;
                L1Json[] stops = person["stops"].Items.ToArray();
                Civilian civilian = CivilianFactory.Create(person["name"].S, people, stops[0]["pos"].V3, r, m);
                civilian.transform.rotation = Quaternion.Euler(0f, stops[0]["facing"].F, 0f);
                civilian.fov = day["sight"]["fov"].F;
                civilian.range = day["sight"]["range"].F;
                civilian.routine = stops.Select(s => new Civilian.Stop { position = s["pos"].V3, facing = s["facing"].F, seconds = s["hold_s"].F }).ToArray();
            }
        }

        // ---------------------------------------------------------------- room graph (M4 contract)

        static void BuildRoomGraph()
        {
            var links = new List<RoomGraph.Link>();
            foreach (Storey s in storeys)
            foreach (L1Json d in s.data["doors"].Items)
                links.Add(new RoomGraph.Link { a = d["from"].S, b = d["to"].S, via = d["name"].S });
            foreach (L1Json t in J["jeweller"]["traversals"].Items)
            {
                string kind = t["kind"].S;
                if (kind == "reach only" || t["from"].S == t["to"].S) continue;
                links.Add(new RoomGraph.Link { a = t["from"].S, b = t["to"].S, via = t["name"].S });
            }

            foreach (L1Json l in J["jeweller"]["links"].Items)
                links.Add(new RoomGraph.Link { a = l["from"].S, b = l["to"].S, via = l["by"].S });

            var graph = new GameObject("Room Graph").AddComponent<RoomGraph>();
            graph.transform.SetParent(level, false);
            graph.links = links.ToArray();
            var known = new HashSet<string>(roomsGroup.GetComponentsInChildren<RoomVolume>().Select(v => v.roomName));
            foreach (RoomGraph.Link l in links)
                foreach (string room in new[] { l.a, l.b })
                    if (!known.Contains(room)) problems.Add($"Room graph: {room} (via {l.via}) has no room volume");
        }

        // ---------------------------------------------------------------- audit after the bake

        // The heist on the baked NavMesh: the guard's round, the day people's stops, the hiding openings and the police
        // posts stand on the NavMesh and are reached from where they start (doors are left out of the bake: gaps).
        static void CheckHeistReachability(NavMeshData data)
        {
            NavMeshDataInstance instance = NavMesh.AddNavMeshData(data);
            try
            {
                var path = new NavMeshPath();
                bool On(Vector3 p, float within, out Vector3 at)
                {
                    at = p;
                    if (!NavMesh.SamplePosition(p, out NavMeshHit hit, within, NavMesh.AllAreas)) return false;
                    at = hit.position;
                    return true;
                }

                void Walk(string what, Vector3 from, Vector3 to)
                {
                    string Near(Vector3 p) => NavMesh.SamplePosition(p, out NavMeshHit h, 1.5f, NavMesh.AllAreas) ? $" (nearest NavMesh point {h.position})" : "";
                    if (!On(from, 0.6f, out Vector3 a)) { problems.Add($"{what}: {from} is not on the NavMesh{Near(from)}"); return; }
                    if (!On(to, 0.6f, out Vector3 b)) { problems.Add($"{what}: {to} is not on the NavMesh{Near(to)}"); return; }
                    NavMesh.CalculatePath(a, b, NavMesh.AllAreas, path);
                    if (path.status != NavMeshPathStatus.PathComplete) problems.Add($"{what}: no path from {from} to {to} ({path.status})");
                }

                Guard guard = securityGroup.GetComponentInChildren<Guard>(true);
                for (int i = 0; i < guard.route.Length; i++)
                    Walk($"Guard leg {i}", guard.route[i], guard.route[(i + 1) % guard.route.Length]);
                foreach (Civilian c in dayGroup.GetComponentsInChildren<Civilian>(true))
                    for (int i = 0; i < c.routine.Length; i++)
                        Walk($"{c.name} stop {i}", c.routine[i].position, c.routine[(i + 1) % c.routine.Length].position);
                foreach (HidingSpot h in hidingGroup.GetComponentsInChildren<HidingSpot>(true))
                    Walk($"Hiding {h.name} opening", guard.route[0], h.opening);
                foreach (PolicePost p in policeGroup.GetComponentsInChildren<PolicePost>(true))
                    Walk($"Police post {p.name}", p.carStand, p.position);
                Walk("Fuse box stand", guard.route[0], state.fuseBoxStand);
            }
            finally
            {
                instance.Remove();
            }
        }
    }
}
