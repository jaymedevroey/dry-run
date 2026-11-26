using System.Collections.Generic;
using DryRun.Heist;
using DryRun.Level;
using UnityEngine;
using static DryRun.EditorTools.LevelKit;

namespace DryRun.EditorTools
{
    // M4.08, L1 escape pass (GDD 13.5, 13.7), with the placement for M4.05 (police) and M4.06 (hiding). Called by
    // JewellerBuilder.Build right after SecurityPass. Places the HidingSpots and the furniture the new ones need, the
    // PolicePosts of each stage and the stand points of the police cars. The ESCAPE audit (EscapeAudit) runs in
    // EncounterAudit once the room graph exists. Behaviour is the guards' and the police package's.
    public static class EscapePass
    {
        const float B = SecurityPass.BasementY;

        // GDD 13.7. volume: where the player's feet must be. opening: where a searcher stands to look in (on the NavMesh).
        // The office desk and the consultation table are 0.72 m high under the top: the 1.1 m crouch capsule does not fit
        // under them, so they get a clearance and hold the player in their own posture (HidingSpot.NeedsPose); the volumes
        // are the real knee-hole and the space under the cloth. A volume's floor is 0.05 m below the floor it stands on.
        public static readonly (string name, string room, HidingSpot.Stance stance, Vector3 min, Vector3 max, Vector3 opening)[] HideTable =
        {
            ("Office Desk Knee-hole", "Office", HidingSpot.Stance.Crouch, V(0.45f, -0.05f, 10.05f), V(1.2f, 0.72f, 10.98f), V(1.65f, 0f, 10.5f)),
            ("Staff Locker", "Storage", HidingSpot.Stance.Stand, V(6.05f, B - 0.05f, 5.15f), V(6.75f, B + 1.9f, 5.83f), V(6.4f, B, 6.35f)),
            ("Consultation Table", "Consultation", HidingSpot.Stance.Crouch, V(1.22f, -0.05f, 8.22f), V(2.28f, 0.72f, 8.98f), V(2.75f, 0f, 8.6f)),
            ("Storage Racking", "Storage", HidingSpot.Stance.Crouch, V(3.66f, B - 0.05f, 7.25f), V(4.4f, B + 1.2f, 8.93f), V(4.9f, B, 8.1f)),
            ("Bins", "Alley", HidingSpot.Stance.Crouch, V(-3.2f, -0.05f, 17.32f), V(-1.8f, 1.1f, 17.98f), V(-1.25f, 0f, 17.6f)),
        };

        // GDD 13.5. Perimeter posts per stage, then the stage 3 entry team at the front door. car: where the officer
        // gets out (PolicePost.carStand): on the street, or for the alley officers at the side passage mouth, so the
        // walk to the post goes through the passage and never through a door of the shop.
        // The stage 1 alley officer stands opposite the back door, 2.3 m out, facing south-west: the back door (and
        // through it the corridor when it opens) and the roof ladder in his sweep, the light-well grate 15 degrees
        // beyond its east edge. That is the stage-1 gap of GDD 13.5. He stands on the alley getaway bay: a van parked
        // there takes his spot (reported for the police package). That is the stage-1 gap of GDD 13.5; with a +-45 sweep any post across the alley
        // would also see the grate.
        static readonly Vector3 FirstCarFront = V(7.1f, 0f, -2.6f), PassageMouth = V(10.8f, 0f, 0.5f),
            SecondCar = V(15f, 0f, -2.6f), VanStand = V(-1f, 0f, -4.4f);

        public static readonly (string name, int stage, PolicePost.Role role, Vector3 at, float yaw, float sweep, string watches, Vector3 car)[] PostTable =
        {
            ("Front", 1, PolicePost.Role.Perimeter, V(2.5f, 0f, -2.5f), 60f, 45f, "Front Door, shop windows, the street", FirstCarFront),
            ("Alley Back Door", 1, PolicePost.Role.Perimeter, V(4.4f, 0f, 16.4f), 235f, 45f, "Back Door, Roof Ladder foot", PassageMouth),
            ("Side Passage Mouth", 2, PolicePost.Role.Perimeter, V(10.8f, 0f, -0.7f), 0f, 45f, "Side Passage, the street", SecondCar),
            ("Alley East", 2, PolicePost.Role.Perimeter, V(10.4f, 0f, 16.4f), 250f, 45f, "Light-well grate, Basement Window, Back Door, Roof Ladder foot", PassageMouth),
            ("Entry 1", 3, PolicePost.Role.Entry, V(4.3f, 0f, -1.6f), 0f, 30f, "Front Door (entry team)", VanStand),
            ("Entry 2", 3, PolicePost.Role.Entry, V(5f, 0f, -2.1f), 0f, 30f, "Front Door (entry team)", VanStand),
            ("Entry 3", 3, PolicePost.Role.Entry, V(5.7f, 0f, -1.6f), 0f, 30f, "Front Door (entry team)", VanStand),
        };

        // Where each stage's vehicle stops on the street: centre of its footprint at ground level, yaw 0 points it north.
        // Clear of the getaway bays and the spawn.
        public static readonly (string name, Vector3 at, float yaw)[] CarTable =
        {
            ("Stage 1 Patrol Car", V(8.5f, 0f, -4.3f), 0f),
            ("Stage 2 Patrol Car", V(16.3f, 0f, -5f), 0f),
            ("Stage 3 Van", V(-3f, 0f, -5.8f), 90f),
        };

        public static void Apply(Transform level, List<string> problems)
        {
            Material prop = Mat("Prop", new Color(0.44f, 0.5f, 0.46f));
            Material door = Mat("Door", new Color(0.85f, 0.52f, 0.2f));
            Material bin = Mat("Bin", new Color(0.18f, 0.3f, 0.2f));

            BuildLocker(level.Find("Basement/Props"), prop, door);
            Transform outside = level.Find("Outside");
            Box("Bin", outside, V(-3.2f, 0f, 16.6f), V(-2.52f, 1.2f, 17.3f), bin);
            Box("Bin", outside, V(-2.48f, 0f, 16.6f), V(-1.8f, 1.2f, 17.3f), bin);

            Transform hiding = Group("Hiding Spots", level);
            foreach (var row in HideTable)
            {
                var spot = new GameObject(row.name).AddComponent<HidingSpot>();
                spot.transform.SetParent(hiding, false);
                var bounds = new Bounds();
                bounds.SetMinMax(row.min, row.max);
                spot.transform.position = bounds.center;
                spot.volume = bounds;
                spot.opening = row.opening;
                spot.room = row.room;
                spot.stance = row.stance;
                float height = row.max.y - (row.min.y + 0.05f);
                if (row.stance == HidingSpot.Stance.Crouch && height < HidingSpot.CrouchHeight) spot.clearance = height;
            }

            Transform police = Group("Police", level);
            Transform posts = Group("Posts", police);
            foreach (var row in PostTable)
            {
                var post = new GameObject(row.name).AddComponent<PolicePost>();
                post.transform.SetParent(posts, false);
                post.transform.SetPositionAndRotation(row.at, Quaternion.Euler(0f, row.yaw, 0f));
                post.stage = row.stage;
                post.role = row.role;
                post.position = row.at;
                post.yaw = row.yaw;
                post.sweep = row.sweep;
                post.watches = row.watches;
                post.carStand = row.car;
            }

            Transform cars = Group("Cars", police);
            foreach (var row in CarTable)
            {
                Transform car = Group(row.name, cars);
                car.SetPositionAndRotation(row.at, Quaternion.Euler(0f, row.yaw, 0f));
            }
        }

        // A full-height double staff locker against the storage room's south wall, door hinged on the east and opening
        // north into the room. Inside 0.74 x 0.72 m: a standing body fits with the door shut.
        static void BuildLocker(Transform parent, Material material, Material doorMaterial)
        {
            Transform locker = Group("Staff Locker", parent);
            const float x0 = 6f, x1 = 6.8f, z0 = 5.1f, z1 = 5.86f, top = 1.98f, wall = 0.03f;
            Box("Side West", locker, V(x0, B, z0), V(x0 + wall, B + top, z1), material);
            Box("Side East", locker, V(x1 - wall, B, z0), V(x1, B + top, z1), material);
            Box("Back", locker, V(x0 + wall, B, z0), V(x1 - wall, B + top, z0 + wall), material);
            Box("Top", locker, V(x0 + wall, B + top - wall, z0 + wall), V(x1 - wall, B + top, z1), material);
            float width = x1 - x0 - 2f * wall - 0.02f, height = top - wall - 0.03f;
            Door leaf = Flap("Locker Door", locker, V(x1 - wall - 0.01f, B, z1 + 0.02f), Quaternion.identity,
                V(-width * 0.5f, 0.01f + height * 0.5f, 0f), V(width, height, 0.03f), Vector3.up, 90f, false, doorMaterial);
            leaf.label = "locker";
        }
    }
}
