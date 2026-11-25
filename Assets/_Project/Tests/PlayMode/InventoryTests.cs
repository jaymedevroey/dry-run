using System.Collections;
using System.Collections.Generic;
using DryRun.Heist;
using DryRun.Player;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace DryRun.Tests
{
    public sealed class FakeHold : MonoBehaviour, IHoldInteractable
    {
        public float seconds = 1f;
        public bool canHold = true;
        public int interacts;
        public int ticks;
        public int completes;
        public float lastProgress;
        public float completedAt;

        public string Prompt(FirstPersonController by) => "Fake";
        public void Interact(FirstPersonController by) => interacts++;

        public bool CanHold(FirstPersonController by, out float duration, out string prompt)
        {
            duration = seconds;
            prompt = "do the thing";
            return canHold;
        }

        public void HoldTick(FirstPersonController by, float progress)
        {
            ticks++;
            lastProgress = progress;
        }

        public void HoldComplete(FirstPersonController by)
        {
            completes++;
            completedAt = Time.time;
        }
    }

    public class InventoryTests
    {
        GameObject floor;
        GameObject cube;
        Bot bot;
        Inventory inventory;
        Interactor interactor;
        readonly List<float> radii = new List<float>();

        void OnNoise(Vector3 position, float radius) => radii.Add(radius);

        [UnitySetUp]
        public IEnumerator SetUp()
        {
            // Level tests leave the Jeweller scene loaded; these tests need an empty world.
            Scene empty = SceneManager.GetSceneByName("InventoryTests");
            if (!empty.IsValid()) empty = SceneManager.CreateScene("InventoryTests");
            SceneManager.SetActiveScene(empty);
            for (int i = SceneManager.sceneCount - 1; i >= 0; i--)
            {
                Scene scene = SceneManager.GetSceneAt(i);
                if (scene.name == "Jeweller") yield return SceneManager.UnloadSceneAsync(scene);
            }

            yield return null;
            Time.captureFramerate = 50;
            floor = GameObject.CreatePrimitive(PrimitiveType.Cube);
            floor.transform.position = new Vector3(0f, -0.5f, 0f);
            floor.transform.localScale = new Vector3(60f, 1f, 60f);
            bot = new Bot(PlayerFactory.Create(new Vector3(0f, 0.02f, 0f), 0f));
            inventory = bot.Player.GetComponent<Inventory>();
            interactor = bot.Player.GetComponent<Interactor>();
            radii.Clear();
            Noise.Emitted += OnNoise;
            yield return null;
        }

        [TearDown]
        public void TearDown()
        {
            Noise.Emitted -= OnNoise;
            Time.captureFramerate = 0;
            Object.DestroyImmediate(bot.Player.gameObject);
            Object.DestroyImmediate(floor);
            if (cube != null) Object.DestroyImmediate(cube);
        }

        FakeHold MakeHold(float seconds)
        {
            cube = GameObject.CreatePrimitive(PrimitiveType.Cube);
            cube.transform.position = new Vector3(0f, 1.2f, 2f);
            cube.transform.localScale = Vector3.one * 0.5f;
            FakeHold hold = cube.AddComponent<FakeHold>();
            hold.seconds = seconds;
            return hold;
        }

        static float Max(List<float> values)
        {
            float max = 0f;
            foreach (float value in values) max = Mathf.Max(max, value);
            return max;
        }

        static float Min(List<float> values)
        {
            float min = float.MaxValue;
            foreach (float value in values) min = Mathf.Min(min, value);
            return min;
        }

        IEnumerator WalkFor(float seconds)
        {
            bot.Player.Teleport(new Vector3(0f, 0.02f, 0f), 0f);
            yield return bot.Wait(0.2f);
            radii.Clear();
            bot.Input.frame.move = Vector2.up;
            yield return bot.Wait(seconds);
            bot.Input.frame.move = Vector2.zero;
        }

        [Test]
        public void Over_Budget_Loadout_Is_Rejected_And_Previous_Kept()
        {
            Assert.IsTrue(inventory.SetLoadout(new[] { ToolId.LockPick, ToolId.Crowbar }));
            Assert.IsFalse(inventory.SetLoadout(new[] { ToolId.Drill, ToolId.Crowbar }));
            Assert.AreEqual(2, inventory.Loadout.Count);
            Assert.AreEqual(ToolId.LockPick, inventory.Loadout[0].id);
            Assert.AreEqual(ToolId.Crowbar, inventory.Loadout[1].id);
            Assert.AreEqual(ToolId.LockPick, inventory.Equipped.id);
            Assert.IsFalse(inventory.SetLoadout(new[] { ToolId.LockPick, ToolId.Crowbar, ToolId.Drill, ToolId.GlassCutter }));
        }

        [Test]
        public void Exact_Budget_Loadout_Is_Accepted()
        {
            Assert.IsTrue(inventory.SetLoadout(new[] { ToolId.LockPick, ToolId.Drill }));
            Assert.AreEqual(ToolCatalog.SlotBudget, Inventory.SlotsUsed(new[] { ToolId.LockPick, ToolId.Drill }));
            Assert.AreEqual(2, inventory.Loadout.Count);
            Assert.IsTrue(inventory.SetLoadout(new[] { ToolId.LockPick, ToolId.Crowbar, ToolId.GlassCutter }));
            Assert.AreEqual(3, inventory.Loadout.Count);
        }

        [UnityTest]
        public IEnumerator Equip_Through_Input_And_Toggle_Off()
        {
            inventory.SetLoadout(new[] { ToolId.LockPick, ToolId.Drill });
            yield return null;
            Assert.AreEqual(ToolId.LockPick, inventory.Equipped.id);

            bot.Input.frame.equip = 2;
            yield return null;
            yield return null;
            Assert.AreEqual(ToolId.Drill, inventory.Equipped.id);

            bot.Input.frame.equip = 2;
            yield return null;
            yield return null;
            Assert.IsNull(inventory.Equipped, "Pressing the equipped slot again should put the tool away");

            bot.Input.frame.equip = 1;
            yield return null;
            yield return null;
            Assert.AreEqual(ToolId.LockPick, inventory.Equipped.id);

            bot.Input.frame.equip = 4;
            yield return null;
            yield return null;
            Assert.IsNull(inventory.Equipped, "An empty slot puts the tool away");
        }

        [UnityTest]
        public IEnumerator Hold_Progress_Only_While_Held_And_Aimed()
        {
            FakeHold hold = MakeHold(5f);
            yield return null;
            bot.LookAt(cube.GetComponent<Collider>().bounds.center);
            for (int i = 0; i < 5; i++) yield return null;
            Assert.AreEqual(0f, interactor.HoldProgress);
            Assert.IsFalse(interactor.IsHolding);
            Assert.AreEqual(0, hold.ticks, "Aimed but not held must not tick");
            Assert.AreEqual("do the thing", interactor.HoldPrompt);

            bot.Input.frame.interactHeld = true;
            for (int i = 0; i < 10; i++) yield return null;
            Assert.IsTrue(interactor.IsHolding);
            Assert.AreEqual(10 * 0.02f / 5f, interactor.HoldProgress, 0.01f);
            Assert.AreEqual(10, hold.ticks, "One HoldTick per frame held");

            bot.Input.frame.interactHeld = false;
            yield return null;
            Assert.IsFalse(interactor.IsHolding);
            Assert.AreEqual(0f, interactor.HoldProgress);
            int ticksAfterRelease = hold.ticks;
            for (int i = 0; i < 5; i++) yield return null;
            Assert.AreEqual(ticksAfterRelease, hold.ticks);
            Assert.AreEqual(0, hold.completes);

            bot.Input.frame.interactHeld = true;
            for (int i = 0; i < 5; i++) yield return null;
            Assert.AreEqual(5 * 0.02f / 5f, interactor.HoldProgress, 0.01f, "Progress restarts from zero after a release");
        }

        [UnityTest]
        public IEnumerator Looking_Away_Cancels_And_Resets_Hold()
        {
            FakeHold hold = MakeHold(5f);
            yield return null;
            bot.LookAt(cube.GetComponent<Collider>().bounds.center);
            bot.Input.frame.interactHeld = true;
            for (int i = 0; i < 20; i++) yield return null;
            Assert.Greater(interactor.HoldProgress, 0.05f);

            bot.Player.SetLook(bot.Player.Yaw + 90f, 0f);
            yield return null;
            Assert.IsFalse(interactor.IsHolding);
            Assert.AreEqual(0f, interactor.HoldProgress);
            int ticks = hold.ticks;
            for (int i = 0; i < 5; i++) yield return null;
            Assert.AreEqual(ticks, hold.ticks, "No ticks while looking away");

            bot.LookAt(cube.GetComponent<Collider>().bounds.center);
            for (int i = 0; i < 5; i++) yield return null;
            Assert.AreEqual(5 * 0.02f / 5f, interactor.HoldProgress, 0.01f, "Progress starts over after looking back");
            Assert.AreEqual(0, hold.completes);
        }

        [UnityTest]
        public IEnumerator Hold_Cancels_When_CanHold_Turns_False()
        {
            FakeHold hold = MakeHold(5f);
            yield return null;
            bot.LookAt(cube.GetComponent<Collider>().bounds.center);
            bot.Input.frame.interactHeld = true;
            for (int i = 0; i < 10; i++) yield return null;
            Assert.IsTrue(interactor.IsHolding);

            hold.canHold = false;
            yield return null;
            Assert.IsFalse(interactor.IsHolding);
            Assert.AreEqual(0f, interactor.HoldProgress);
            Assert.IsNull(interactor.HoldPrompt);
        }

        [UnityTest]
        public IEnumerator Hold_Completes_Once_After_The_Duration()
        {
            FakeHold hold = MakeHold(0.5f);
            yield return null;
            bot.LookAt(cube.GetComponent<Collider>().bounds.center);
            yield return null;
            float start = Time.time;
            bot.Input.frame.interactHeld = true;
            for (int i = 0; i < 60; i++) yield return null;
            bot.Input.frame.interactHeld = false;
            yield return null;

            Assert.AreEqual(1, hold.completes, "Holding past the duration must complete exactly once");
            Assert.AreEqual(0.5f, hold.completedAt - start, 0.03f);
            Assert.AreEqual(0, hold.interacts, "A hold must not fire the press path");

            bot.Input.frame.interactHeld = true;
            for (int i = 0; i < 40; i++) yield return null;
            bot.Input.frame.interactHeld = false;
            yield return null;
            Assert.AreEqual(2, hold.completes, "A new hold after releasing can complete again");
        }

        [UnityTest]
        public IEnumerator Bot_Hold_Helper_Completes_A_Hold()
        {
            FakeHold hold = MakeHold(0.6f);
            yield return bot.Hold(cube.GetComponent<Collider>(), 1f);
            Assert.AreEqual(1, hold.completes);
        }

        [UnityTest]
        public IEnumerator Press_Still_Interacts_With_A_Hold_Target()
        {
            FakeHold hold = MakeHold(1f);
            yield return bot.Interact(cube.GetComponent<Collider>());
            Assert.AreEqual(1, hold.interacts);
            Assert.AreEqual(0, hold.completes);
        }

        [UnityTest]
        public IEnumerator Load_Slows_Walking_By_Twelve_Percent_Per_Unit()
        {
            yield return bot.Wait(0.2f);
            inventory.AddLoad(2f);
            Assert.AreEqual(0.76f, inventory.SpeedMultiplier, 0.001f);
            float start = bot.Player.transform.position.z;
            bot.Input.frame.move = Vector2.up;
            yield return bot.Wait(2f);
            float distance = bot.Player.transform.position.z - start;
            Assert.AreEqual(bot.Player.walkSpeed * 0.76f * 2f, distance, 0.3f);
        }

        [UnityTest]
        public IEnumerator Stride_Noise_Grows_By_One_And_A_Half_Per_Unit_Load()
        {
            yield return WalkFor(2.5f);
            Assert.Greater(radii.Count, 0);
            Assert.AreEqual(3.5f, Min(radii), 0.001f);
            Assert.AreEqual(3.5f, Max(radii), 0.001f);

            inventory.AddLoad(1f);
            yield return WalkFor(3f);
            Assert.Greater(radii.Count, 0);
            Assert.AreEqual(5f, Min(radii), 0.001f);
            Assert.AreEqual(5f, Max(radii), 0.001f);

            inventory.AddLoad(1f);
            yield return WalkFor(3f);
            Assert.Greater(radii.Count, 0);
            Assert.AreEqual(6.5f, Min(radii), 0.001f);
            Assert.AreEqual(6.5f, Max(radii), 0.001f);
        }

        [UnityTest]
        public IEnumerator Crouch_Is_Silent_Without_Load_And_Audible_With_Load()
        {
            bot.Input.frame.crouch = true;
            yield return WalkFor(4f);
            Assert.IsTrue(bot.Player.IsCrouching);
            Assert.AreEqual(0, radii.Count, "Crouch-walking without load must be silent");

            inventory.AddLoad(1f);
            yield return WalkFor(4f);
            Assert.Greater(radii.Count, 0, "Crouch-walking with load must emit noise");
            Assert.AreEqual(1.5f, Min(radii), 0.001f);
            Assert.AreEqual(1.5f, Max(radii), 0.001f);
        }

        [UnityTest]
        public IEnumerator Taking_Loot_Adds_Its_Load()
        {
            cube = GameObject.CreatePrimitive(PrimitiveType.Cube);
            cube.transform.position = new Vector3(0f, 1.2f, 2f);
            cube.transform.localScale = Vector3.one * 0.5f;
            Loot loot = cube.AddComponent<Loot>();
            Assert.AreEqual(1f, loot.load, "Default load is one unit");
            loot.load = 2f;
            loot.value = 100;

            yield return bot.Interact(cube.GetComponent<Collider>());
            Assert.AreEqual(2f, inventory.Load, 0.001f);
            Assert.AreEqual(0.76f, inventory.SpeedMultiplier, 0.001f);
        }
    }
}
