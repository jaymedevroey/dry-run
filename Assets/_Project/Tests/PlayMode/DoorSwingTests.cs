using System;
using System.Collections;
using System.Collections.Generic;
using System.Reflection;
using DryRun.Heist;
using DryRun.Level;
using DryRun.Player;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.AI;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace DryRun.Tests
{
    // One-way doors (batch 02 refit, docs/art-review/Batch02_Doors.md rulings): a real door with stops opens one way; it
    // is pushed from its stop side and pulled from the other, and whoever pulls it stands clear of the leaf. The door data
    // comes from Art/Export/level_door_refit.json through the editor's DoorRefit, reached by reflection (the test assembly
    // does not reference the editor one).
    public class DoorSwingTests
    {
        sealed class Refit
        {
            public string name, opensInto, stopSide;
            public Vector3 hinge;
            public float yaw, openAngle;
            public bool swingAway;
        }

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

        static List<Refit> Doors()
        {
            Type t = Type.GetType("DryRun.EditorTools.DoorRefit, DryRun.Editor");
            Assert.IsNotNull(t, "Editor type DoorRefit not found");
            var list = new List<Refit>();
            foreach (object o in (IEnumerable)t.GetProperty("Doors", BindingFlags.Public | BindingFlags.Static).GetValue(null))
            {
                Type e = o.GetType();
                T F<T>(string name) => (T)e.GetField(name).GetValue(o);
                list.Add(new Refit
                {
                    name = F<string>("name"), opensInto = F<string>("opensInto"), stopSide = F<string>("stopSide"),
                    hinge = F<Vector3>("hinge"), yaw = F<float>("yaw"), openAngle = F<float>("openAngle"), swingAway = F<bool>("swingAway"),
                });
            }

            Assert.AreEqual(11, list.Count, "Control: the refit file lists the eleven doors");
            return list;
        }

        static Door DoorNamed(string name)
        {
            GameObject go = GameObject.Find("Level/Doors/" + name);
            Assert.IsNotNull(go, name);
            return go.GetComponent<Door>();
        }

        static IEnumerator Settle(Door door)
        {
            for (int i = 0; i < 60 && door.IsMoving; i++) yield return null;
            Assert.IsFalse(door.IsMoving, door.name + " never came to rest");
        }

        // The room a point a metre out from the leaf's centre lies in, on the given side of the closed leaf (+1: +z, the stops).
        static string RoomOn(Door door, float side)
        {
            Vector3 p = door.transform.TransformPoint(new Vector3(0.53f, 1f, side * 1.0f));
            RoomVolume room = RoomVolume.At(p);
            return room != null ? room.roomName : "outside";
        }

        [UnityTest]
        public IEnumerator Every_Door_Hangs_As_The_Refit_File_Says_And_Swings_One_Way()
        {
            yield return Load(LevelPhase.Night);
            foreach (Refit r in Doors())
            {
                Door door = DoorNamed(r.name);
                Assert.Less((door.transform.position - r.hinge).magnitude, 0.001f, $"{r.name}: hinge root {door.transform.position:F3}, file {r.hinge:F3}");
                Assert.Less(Quaternion.Angle(door.transform.rotation, Quaternion.Euler(0f, r.yaw, 0f)), 0.05f, r.name + ": yaw");
                Assert.IsFalse(r.swingAway, r.name + ": the file has the door swing both ways");
                Assert.IsFalse(door.swingAway, r.name + ": still swings away from whoever opens it");
                Assert.IsTrue(door.doorway, r.name + ": not a doorway for NPCs");
                Assert.AreEqual(r.openAngle, door.openAngle, r.name + ": open angle");
                string stopRoom = r.stopSide == "Street" || r.stopSide == "Alley" ? r.stopSide : r.stopSide;
                StringAssert.AreEqualIgnoringCase(r.stopSide.Replace(" ", ""), RoomOn(door, 1f).Replace(" ", ""), $"{r.name}: the stops face {RoomOn(door, 1f)}, the file says {stopRoom}");
                StringAssert.AreEqualIgnoringCase(r.opensInto.Replace(" ", ""), RoomOn(door, -1f).Replace(" ", ""), $"{r.name}: it opens into {RoomOn(door, -1f)}, the file says {r.opensInto}");
            }
        }

        [UnityTest]
        public IEnumerator Each_Door_Opens_Only_Its_Way_From_Both_Sides()
        {
            yield return Load(LevelPhase.Night);
            GameObject.Find("Level/Security").SetActive(false);
            foreach (Refit r in Doors())
            {
                Door door = DoorNamed(r.name);
                foreach (float side in new[] { 1f, -1f })
                {
                    Vector3 from = door.transform.TransformPoint(new Vector3(0.53f, 0f, side * 1.5f));
                    Assert.AreEqual(side < 0f, door.OpensTowards(from), $"{r.name}: pulled from the {(side < 0f ? r.opensInto : r.stopSide)} side");
                    door.Open(from);
                    yield return Settle(door);
                    Assert.IsTrue(door.IsOpen, r.name);
                    Vector3 leaf = door.transform.InverseTransformPoint(door.leaf.transform.position);
                    Assert.Less(leaf.z, -0.4f, $"{r.name} opened from the {(side > 0f ? r.stopSide : r.opensInto)} side swung into its stops (leaf at z {leaf.z:F2})");
                    StringAssert.AreEqualIgnoringCase(r.opensInto.Replace(" ", ""), (RoomVolume.At(door.leaf.transform.position)?.roomName ?? "outside").Replace(" ", ""),
                        r.name + ": the open leaf stands in the wrong room");
                    Assert.IsTrue(door.Close(), r.name + ": would not close");
                    yield return Settle(door);
                }
            }
        }

        // The review's finding: the staff room door, hung into the corridor, met the open back door. Rehung into the staff
        // room it never meets it, at any pair of angles.
        [UnityTest]
        public IEnumerator Staff_Room_Door_And_Back_Door_Never_Meet()
        {
            yield return Load(LevelPhase.Night);
            Door staff = DoorNamed("Staff Room Door"), back = DoorNamed("Back Door");
            Assert.AreEqual("Staff Room", RoomOn(staff, -1f), "The staff room door opens into the staff room");
            BoxCollider a = (BoxCollider)staff.leaf, b = (BoxCollider)back.leaf;
            for (float i = 0f; i <= staff.openAngle; i += 5f)
            for (float j = 0f; j <= back.openAngle; j += 5f)
            {
                staff.pivot.localRotation = Quaternion.AngleAxis(i, staff.axis);
                back.pivot.localRotation = Quaternion.AngleAxis(j, back.axis);
                Physics.SyncTransforms();
                bool meet = Physics.ComputePenetration(a, a.transform.position, a.transform.rotation, b, b.transform.position, b.transform.rotation,
                    out Vector3 _, out float depth);
                Assert.IsFalse(meet, $"Staff room door at {i} deg meets the back door at {j} deg ({depth * 1000f:0} mm)");
            }

            staff.pivot.localRotation = Quaternion.identity;
            back.pivot.localRotation = Quaternion.identity;
        }

        // Which side a lock holds did not move with the hinges: the back door's thumb turn is on the corridor side, the
        // front door's on the showroom side, card doors hold both ways.
        [UnityTest]
        public IEnumerator Locks_Hold_The_Same_Sides_As_Before()
        {
            yield return Load(LevelPhase.Night);
            Lock back = DoorNamed("Back Door").Lock, front = DoorNamed("Front Door").Lock;
            Assert.IsTrue(back.OpensFromInside(new Vector3(4.4f, 0f, 13.2f)), "Back door: thumb turn from the corridor");
            Assert.IsFalse(back.OpensFromInside(new Vector3(4.4f, 0f, 15.0f)), "Back door: not from the alley");
            Assert.IsTrue(front.OpensFromInside(new Vector3(5f, 0f, 1.0f)), "Front door: from the showroom");
            Assert.IsFalse(front.OpensFromInside(new Vector3(5f, 0f, -1.0f)), "Front door: not from the street");
            foreach (string name in new[] { "Staff Door", "Office Door", "Workshop Door", "Stockroom Door", "Strong Room Door" })
            {
                Door door = DoorNamed(name);
                foreach (float side in new[] { 1f, -1f })
                    Assert.IsFalse(door.Lock.OpensFromInside(door.transform.TransformPoint(new Vector3(0.53f, 0f, side))), name + ": a card lock holds both ways");
            }
        }

        // The player pulls a door that opens towards him and takes the step back: the leaf never passes through him.
        [UnityTest]
        public IEnumerator Player_Pulling_A_Door_Steps_Back_Clear_Of_The_Leaf()
        {
            yield return Load(LevelPhase.Night);
            GameObject.Find("Level/Security").SetActive(false);
            var bot = new Bot(GameObject.Find("Player").GetComponent<FirstPersonController>());
            Door door = DoorNamed("Consultation Door");   // opens into the showroom: pulled from there
            Vector3 stand = door.transform.TransformPoint(new Vector3(0.6f, 0.02f, -0.8f));
            bot.Player.Teleport(stand, door.transform.eulerAngles.y);
            yield return bot.Wait(0.2f);
            Assert.IsTrue(door.OpensTowards(bot.Player.transform.position), "Control: the player stands on the pull side");
            yield return bot.Interact(door.leaf);
            float worst = float.MaxValue;
            CharacterController body = bot.Player.GetComponent<CharacterController>();
            for (int i = 0; i < 40; i++)
            {
                // Distance in plan from the player's axis to the leaf (the segment from the hinge axis to the tip), less the
                // half thickness and his radius: below zero the leaf is inside him.
                Vector3 p = door.pivot.InverseTransformPoint(bot.Player.transform.position);
                var q = new Vector2(Mathf.Clamp(p.x, 0f, 1.06f), 0f);
                if (door.IsMoving) worst = Mathf.Min(worst, (new Vector2(p.x, p.z) - q).magnitude - 0.025f - body.radius);
                yield return null;
            }

            Assert.IsTrue(door.IsOpen, "Control: the door opened");
            Assert.Greater(worst, -0.03f, $"The leaf passed {-worst * 1000f:0} mm into the player who pulled it");
            Assert.Greater(Vector3.Distance(bot.Player.transform.position, stand), 0.05f, "The player did not step back");
        }

        // An NPC on the pull side steps back out of the leaf's sweep before it pulls, then walks through; from the push
        // side it pushes as before.
        [UnityTest]
        public IEnumerator Npc_Pulls_From_Clear_Of_The_Leaf_And_Pushes_Through_From_The_Stops()
        {
            yield return Load(LevelPhase.Night);
            GameObject.Find("Level/Security").SetActive(false);
            Door door = DoorNamed("Office Door");   // opens into the corridor
            door.Lock.Unlock(false);
            Vector3 corridor = door.transform.TransformPoint(new Vector3(0.53f, 0f, -0.6f));
            Vector3 office = door.transform.TransformPoint(new Vector3(0.53f, 0f, 1.4f));
            foreach (var (from, to, pull) in new[] { (corridor, office, true), (office, corridor, false) })
            {
                Assert.IsFalse(door.IsOpen && !door.Close(), "Control: shut");
                yield return Settle(door);
                var go = new GameObject("Test Walker");
                Assert.IsTrue(NavMesh.SamplePosition(from, out NavMeshHit hit, 1f, NavMesh.AllAreas), "Control: on the NavMesh");
                go.transform.position = hit.position;
                NavMeshAgent agent = go.AddComponent<NavMeshAgent>();
                agent.radius = 0.35f;
                agent.height = 1.8f;
                var walker = new AgentWalker(agent);
                walker.GoTo(to, 1.4f);
                float worst = float.MaxValue, elapsed = 0f;
                bool opened = false;
                while (elapsed < 12f && Vector3.Distance(go.transform.position, to) > 0.4f)
                {
                    agent.isStopped = walker.UseDoors(false);
                    opened |= door.IsOpen;
                    if (door.IsMoving && door.IsOpen)
                    {
                        Vector3 p = door.pivot.InverseTransformPoint(go.transform.position);
                        var q = new Vector2(Mathf.Clamp(p.x, 0f, 1.06f), 0f);
                        worst = Mathf.Min(worst, (new Vector2(p.x, p.z) - q).magnitude - 0.025f - agent.radius);
                    }

                    elapsed += Time.deltaTime;
                    yield return null;
                }

                Assert.IsTrue(opened, $"The walker never opened the door ({(pull ? "pull" : "push")})");
                Assert.Less(Vector3.Distance(go.transform.position, to), 0.6f, $"The walker did not get through ({(pull ? "pull" : "push")}), at {go.transform.position:F2}");
                if (pull) Assert.Greater(worst, -0.02f, $"The leaf swept {-worst * 1000f:0} mm into the walker that pulled it");
                UnityEngine.Object.Destroy(go);
                yield return null;
                door.Close();
                yield return Settle(door);
            }
        }
    }
}
