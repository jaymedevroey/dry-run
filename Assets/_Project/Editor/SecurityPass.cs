using System.Collections.Generic;
using DryRun.Heist;
using DryRun.Level;
using DryRun.Player;
using UnityEngine;
using static DryRun.EditorTools.LevelKit;

namespace DryRun.EditorTools
{
    // M4.11, L1 security pass (GDD 13.3, 13.4, 13.11). Called by JewellerBuilder.Build after the day pass and before
    // IntelPass, so IntelPass gives what it places a subject in the same build.
    // Places: the shop window displays (closed-back beds with a lockable showcase door, the grille housing), the display
    // watch, and under Level/Security/Alarm the AlarmPanel, one Sensor per device of the zone table, the Keypad, the
    // closing checklist, the grilles, the break-glass releases and the two shop window panes with their GlassPane.
    // A Maglock goes on each secure door (it must sit on its door); the PanicButton goes on the night guard.
    // Behaviour is the alarm package's; this pass only places and wires the data.
    public static class SecurityPass
    {
        public const float BasementY = -2.6f;
        public const float BedTop = 0.9f;          // display bed, behind the glass
        public const float BedBack = 0.9f;         // z of the partition's showroom face
        public const float HousingBottom = 1.95f;  // the grille housing (pelmet) under the ceiling
        public const float GrilleZ = 0.145f;       // grille plane, between the glass (z 0) and the bed front

        // Zone table, GDD 13.3. One row per device: Z5 and Z6 have two devices each (a glass-break detector inside each
        // closed window display; an access contact on each secure door). Z8 is the guard's pendant (PanicButton).
        public static readonly (string obj, string zone, SensorKind kind, AlarmKind alarm, bool entryRoute, string target, Vector3 min, Vector3 max)[] ZoneTable =
        {
            ("Front Door Contact", "Z1 Front door", SensorKind.Contact, AlarmKind.Loud, false, "Doors/Front Door", V(4.9f, 2.13f, 0.1f), V(5.1f, 2.19f, 0.13f)),
            ("Back Door Contact", "Z2 Back door", SensorKind.Contact, AlarmKind.Loud, true, "Doors/Back Door", V(4.3f, 2.13f, 13.87f), V(4.5f, 2.19f, 13.9f)),
            ("Roof Hatch Contact", "Z3 Roof hatch", SensorKind.Contact, AlarmKind.Loud, false, "Traversals/Roof Hatch/Hatch Lid", V(1.2f, 2.94f, 13.0f), V(1.28f, 3.0f, 13.1f)),
            ("Basement Window Contact", "Z4 Basement window", SensorKind.Contact, AlarmKind.Loud, false, "Traversals/Basement Window/Window Pane", V(8.87f, BasementY + 1.75f, 13.87f), V(8.95f, BasementY + 1.85f, 13.9f)),
            ("Glass Break West", "Z5 Shop windows", SensorKind.GlassBreak, AlarmKind.Loud, false, "Shop Window West", V(0.9f, 1.7f, 0.83f), V(1.02f, 1.82f, 0.85f)),
            ("Glass Break East", "Z5 Shop windows", SensorKind.GlassBreak, AlarmKind.Loud, false, "Shop Window East", V(9.0f, 1.7f, 0.83f), V(9.12f, 1.82f, 0.85f)),
            ("Stockroom Door Contact", "Z6 Secure doors", SensorKind.ForcedDoor, AlarmKind.Loud, false, "Doors/Stockroom Door", V(8.25f, 2.13f, 9.6f), V(8.45f, 2.19f, 9.63f)),
            ("Strong Room Door Contact", "Z6 Secure doors", SensorKind.ForcedDoor, AlarmKind.Loud, false, "Doors/Strong Room Door", V(8.25f, 2.13f, 11.6f), V(8.45f, 2.19f, 11.63f)),
            ("Safe Seismic Detector", "Z7 Safe", SensorKind.Seismic, AlarmKind.Silent, false, "Ground/Props/Safe", V(9.3f, 0.5f, 12.77f), V(9.45f, 0.62f, 12.8f)),
        };

        // Maglocks (GDD 13.4): the door, the magnet on its frame head (on the side it is approached from), and the green
        // break-glass on its egress side (fire code).
        public static readonly (string door, Vector3 magnetMin, Vector3 magnetMax, string breakGlass, Vector3 glassMin, Vector3 glassMax)[] MaglockTable =
        {
            ("Stockroom Door", V(7.9f, 2.12f, 9.37f), V(8.8f, 2.2f, 9.4f), "Break Glass Stockroom", V(9.0f, 1.1f, 9.6f), V(9.12f, 1.25f, 9.63f)),
            ("Strong Room Door", V(7.9f, 2.12f, 11.37f), V(8.8f, 2.2f, 11.4f), "Break Glass Strong Room", V(9.0f, 1.1f, 11.6f), V(9.12f, 1.25f, 11.63f)),
        };

        // Window displays: closed-back beds behind each shop window. x0..x1 is the bed; side is the free end's panel;
        // door0..door1 the showcase door in the partition (hinged at door1, opens into the showroom).
        public static readonly (string name, float x0, float x1, float side0, float side1, float door0, float door1, float glass0, float glass1)[] Displays =
        {
            ("West", 0.1f, 3.25f, 3.25f, 3.3f, 1.8f, 2.6f, 0.8f, 3.25f),
            ("East", 6.75f, 9.9f, 6.7f, 6.75f, 7.4f, 8.2f, 6.75f, 9.2f),
        };

        // On the north wall, on the latch side of the back door (GDD 13.3): the hinge side is where the leaf, opened into
        // the corridor, stands. The box is the keypad model's, as the door refit measured it.
        public static readonly Vector3 KeypadCentre = Refit("Level/Security/Alarm/Keypad", V(5.08f, 1.4f, 13.88f));

        // The centre of a device box the door refit gives (Art/Export/level_door_refit.json), else the table's.
        static Vector3 Refit(string path, Vector3 fallback) => DoorRefit.Device(path, out Bounds box) ? box.center : fallback;

        // The device boxes sit where the installed hardware is (the batch 02 models): the door contacts on the frame next
        // to their magnets, the maglocks under the head on the secure (push) side, the keypad on the wall. Read from the
        // door refit file at every build, so the level and the art cannot drift apart.
        static void Refit(string path, ref Vector3 min, ref Vector3 max)
        {
            if (!DoorRefit.Device(path, out Bounds box)) return;
            min = box.min;
            max = box.max;
        }

        // The point the maglock is read at from its approach (pull) side: the armature's two bolt caps on the leaf face,
        // the only part of a maglock a real installation shows on that side (batch 02 review, Secure change 4).
        static readonly Vector3 BoltCapsLocal = V(0.8f, 2.02f, -0.045f);
        public const int DisplayWatchValue = 1500;

        // Loot that sits behind a showcase lock, for the route solver (filled by Apply, read in the same build).
        public static readonly Dictionary<GameObject, Lock> Showcased = new Dictionary<GameObject, Lock>();

        public static void Apply(Transform level, List<string> problems)
        {
            Showcased.Clear();
            Material device = Mat("Device", new Color(0.24f, 0.25f, 0.3f));
            Material contact = Mat("Contact", new Color(0.93f, 0.93f, 0.9f));
            Material release = Mat("BreakGlass", new Color(0.15f, 0.7f, 0.3f));
            Material fitting = Mat("Fitting", new Color(0.36f, 0.34f, 0.32f));
            Material grille = Mat("Grille", new Color(0.55f, 0.56f, 0.58f));
            Material paper = Mat("Paper", new Color(0.95f, 0.94f, 0.85f));
            Material gold = Mat("Loot", new Color(0.95f, 0.75f, 0.2f));
            Material doorMaterial = Mat("Door", new Color(0.85f, 0.52f, 0.2f));

            Transform ground = level.Find("Ground");
            Transform props = ground.Find("Props");
            Transform security = level.Find("Security");
            Transform alarm = Group("Alarm", security);
            HeistState state = level.GetComponentInChildren<HeistState>(true);

            var panel = Box("Alarm Panel", alarm, V(9.72f, BasementY + 1.0f, 11.8f), V(9.9f, BasementY + 1.5f, 12.2f), device, true, false)
                .AddComponent<AlarmPanel>();
            panel.code = EscalationRules.L1AlarmCode;
            panel.standbyBattery = false;

            var panes = new Dictionary<string, GlassPane>();
            foreach (var d in Displays)
            {
                Transform display = Group("Window " + d.name, props);
                Lock showcase = BuildDisplay(display, d, fitting, doorMaterial);

                Transform glass = ground.Find("Shop Window " + d.name);
                if (glass == null) { problems.Add($"Security pass: no Shop Window {d.name} glass"); continue; }
                // The pane is alarm hardware: under Level/Security/Alarm like the rest (TDD 8d placement rule), so a
                // suite that switches security off has no glass-break to trip. Not static: smashing disables it.
                glass.SetParent(alarm, true);
                glass.gameObject.isStatic = false;
                var pane = glass.gameObject.AddComponent<GlassPane>();
                pane.pane = glass.GetComponent<Collider>();
                panes["Shop Window " + d.name] = pane;

                AddGrille(alarm, d, grille);

                if (d.name == "East")
                {
                    // The pick-up box is the watch on its cuff (batch 05: SM_Loot_Watch_Display_A on SM_Prop_WatchStand_A at
                    // (7.8, 0.9, 0.5)), 100 x 75 x 90 mm; it was a 300 x 80 x 200 mm block.
                    GameObject watch = Box("display watch", level.Find("Loot"), V(7.75f, BedTop, 0.45f), V(7.85f, BedTop + 0.075f, 0.54f), gold, true, false);
                    var loot = watch.AddComponent<Loot>();
                    loot.label = "display watch";
                    loot.load = JewellerBuilder.PieceLoad;
                    loot.value = DisplayWatchValue;
                    if (state != null) state.lootTotal += DisplayWatchValue;
                    Showcased[watch] = showcase;
                }
            }

            foreach (var row in ZoneTable)
            {
                Vector3 min = row.min, max = row.max;
                Refit("Level/Security/Alarm/" + row.obj, ref min, ref max);
                GameObject box = Box(row.obj, alarm, min, max, contact, true, false);
                var sensor = box.AddComponent<Sensor>();
                sensor.zone = row.zone;
                sensor.kind = row.kind;
                sensor.alarm = row.alarm;
                sensor.entryRoute = row.entryRoute;
                switch (row.kind)
                {
                    case SensorKind.Contact:
                    case SensorKind.ForcedDoor:
                        Transform holder = level.Find(row.target);
                        sensor.door = holder != null ? holder.GetComponent<Door>() : null;
                        if (sensor.door == null) problems.Add($"Security pass: {row.zone} has no door at {row.target}");
                        break;
                    case SensorKind.GlassBreak:
                        panes.TryGetValue(row.target, out sensor.pane);
                        if (sensor.pane == null) problems.Add($"Security pass: {row.zone} has no pane at {row.target}");
                        break;
                    case SensorKind.Seismic:
                        Transform body = level.Find(row.target);
                        sensor.safe = body != null ? body.GetComponent<Safe>() : null;
                        if (sensor.safe == null) problems.Add($"Security pass: {row.zone} has no safe at {row.target}");
                        break;
                }
            }

            Vector3 k = KeypadCentre, keyMin = k + V(-0.08f, -0.08f, -0.02f), keyMax = k + V(0.08f, 0.08f, 0.02f);
            Refit("Level/Security/Alarm/Keypad", ref keyMin, ref keyMax);
            var keypad = Box("Keypad", alarm, keyMin, keyMax, device, true, false).AddComponent<Keypad>();
            keypad.panel = panel;

            // On the staff room notice board, beside the rota (x 1.95..2.16).
            Box("Closing Checklist", alarm, V(2.25f, 1.33f, 13.85f), V(2.46f, 1.63f, 13.865f), paper, true, false).AddComponent<AlarmCodeNote>();

            foreach (var row in MaglockTable)
            {
                Transform holder = level.Find("Doors/" + row.door);
                Door door = holder != null ? holder.GetComponent<Door>() : null;
                if (door == null) { problems.Add($"Security pass: no door {row.door} for its maglock"); continue; }
                var maglock = holder.gameObject.AddComponent<Maglock>();
                maglock.door = door;
                // The magnet is fixed to the frame, so it is a child of the door root, not of the swinging leaf.
                Vector3 magnetMin = row.magnetMin, magnetMax = row.magnetMax;
                Refit("Doors/" + row.door + "/Maglock", ref magnetMin, ref magnetMax);
                GameObject magnet = Box("Maglock", holder, magnetMin, magnetMax, device, false, false);
                var focus = new GameObject(IntelPlacement.FocusName).transform;
                focus.SetParent(magnet.transform, true);
                focus.position = holder.TransformPoint(BoltCapsLocal);

                // The break-glass box stays where it was (the file: "unchanged"); its model projects 3.5 mm proud of it.
                var glass = Box(row.breakGlass, alarm, row.glassMin, row.glassMax, release, true, false).AddComponent<BreakGlass>();
                glass.maglock = maglock;
            }

            Transform guard = security.Find("Guard");
            if (guard == null) problems.Add("Security pass: no night guard for the panic pendant");
            else
            {
                GameObject pendant = Box("Panic Pendant", guard, guard.position + V(0.1f, 1.3f, 0.3f), guard.position + V(0.16f, 1.38f, 0.33f), release, false, false);
                pendant.layer = PlayerFactory.PlayerLayer;
                pendant.AddComponent<PanicButton>().label = "panic pendant";
            }
        }

        // A closed-back window display: bed, side panel, partition up to the ceiling with the showcase door, and the
        // housing the grille rolls up into. Returns the showcase lock (tier 1, card level 1).
        static Lock BuildDisplay(Transform parent, (string name, float x0, float x1, float side0, float side1, float door0, float door1, float glass0, float glass1) d,
            Material fitting, Material doorMaterial)
        {
            const float front = 0.1f, partition = 0.85f, top = 3f;
            Box("Bed", parent, V(d.x0, 0f, front), V(d.x1, BedTop, BedBack), fitting);
            Box("Side Panel", parent, V(d.side0, 0f, front), V(d.side1, top, BedBack), fitting);

            float left = Mathf.Min(d.x0, d.side0), right = Mathf.Max(d.x1, d.side1);
            Box("Partition", parent, V(left, BedTop, partition), V(d.door0, top, BedBack), fitting);
            Box("Partition", parent, V(d.door1, BedTop, partition), V(right, top, BedBack), fitting);
            Box("Partition Head", parent, V(d.door0, HousingBottom, partition), V(d.door1, top, BedBack), fitting);
            Box("Grille Housing", parent, V(d.x0, HousingBottom, front), V(d.x1, top, 0.3f), fitting);

            // Hinged at its east end, so a +90 degree swing turns the leaf north, into the showroom.
            float width = d.door1 - d.door0 - 0.04f, height = HousingBottom - BedTop - 0.04f;
            Door door = Flap("Showcase " + d.name, parent, V(d.door1 - 0.02f, BedTop, (partition + BedBack) * 0.5f), Quaternion.identity,
                V(-width * 0.5f, 0.01f + height * 0.5f, 0f), V(width, height, 0.04f), Vector3.up, 90f, false, doorMaterial);
            door.label = "showcase";
            return JewellerBuilder.AddLock(door.gameObject, 1, 1, false);
        }

        // The grille drops from the housing to the bed top, between the glass and the bed (GDD 13.4).
        static void AddGrille(Transform alarm, (string name, float x0, float x1, float side0, float side1, float door0, float door1, float glass0, float glass1) d, Material material)
        {
            var root = new GameObject("Grille " + d.name);
            root.transform.SetParent(alarm, false);
            root.transform.position = V((d.glass0 + d.glass1) * 0.5f, BedTop, GrilleZ);
            var shutter = root.AddComponent<Shutter>();

            float height = HousingBottom - BedTop;
            GameObject leaf = Box("Leaf", root.transform, V(d.glass0 + 0.01f, HousingBottom, GrilleZ - 0.015f),
                V(d.glass1 - 0.01f, HousingBottom + height, GrilleZ + 0.015f), material, true, false);
            shutter.leaf = leaf.transform;
            shutter.upPosition = leaf.transform.localPosition;
            shutter.downPosition = leaf.transform.localPosition - V(0f, height, 0f);
        }
    }
}
