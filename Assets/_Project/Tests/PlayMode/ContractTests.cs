using System.Collections;
using System.IO;
using System.Text.RegularExpressions;
using DryRun.Heist;
using DryRun.Player;
using DryRun.UI;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;
using UnityEngine.UIElements;

namespace DryRun.Tests
{
    // A part outside the runtime assembly: PlayerParts must never find or add it.
    [PlayerPart(1)]
    public sealed class TestAssemblyPart : MonoBehaviour { }

    // M6 contract step (TDD 8e.2): the shared hooks wave 1 builds on.
    public class ContractTests
    {
        [Test]
        public void PlayerParts_Come_From_The_Runtime_Assembly_Only()
        {
            CollectionAssert.DoesNotContain(PlayerParts.Types, typeof(TestAssemblyPart));
            foreach (System.Type type in PlayerParts.Types)
            {
                Assert.AreSame(typeof(Session).Assembly, type.Assembly, type.FullName);
                Assert.IsTrue(typeof(MonoBehaviour).IsAssignableFrom(type), type.FullName);
            }
        }

        [Test]
        public void PlayerParts_Are_Sorted_By_Order_Then_Name()
        {
            Assert.AreSame(PlayerParts.Types, PlayerParts.Types, "Types is not cached");
            for (int i = 1; i < PlayerParts.Types.Count; i++)
            {
                System.Type a = PlayerParts.Types[i - 1], b = PlayerParts.Types[i];
                int orderA = Order(a), orderB = Order(b);
                Assert.IsTrue(orderA < orderB || (orderA == orderB && string.CompareOrdinal(a.FullName, b.FullName) < 0),
                    $"{a.FullName} ({orderA}) is listed before {b.FullName} ({orderB})");
            }
        }

        static int Order(System.Type type) =>
            ((PlayerPartAttribute)System.Attribute.GetCustomAttribute(type, typeof(PlayerPartAttribute), false)).Order;

        [UnityTest]
        public IEnumerator PlayerFactory_Still_Builds_A_Working_Player_In_An_Empty_World()
        {
            yield return TestWorld.Empty();
            Time.captureFramerate = 50;
            GameObject floor = GameObject.CreatePrimitive(PrimitiveType.Cube);
            floor.transform.position = new Vector3(0f, -0.5f, 0f);
            floor.transform.localScale = new Vector3(20f, 1f, 20f);
            Bot bot = null;
            try
            {
                bot = new Bot(PlayerFactory.Create(new Vector3(0f, 0.02f, 0f), 0f));
                GameObject root = bot.Player.gameObject;
                Assert.IsTrue(root.activeSelf);
                Assert.IsNotNull(root.GetComponent<CharacterController>());
                Assert.IsNotNull(root.GetComponent<Inventory>());
                Assert.IsNotNull(root.GetComponent<Interactor>());
                Assert.IsNotNull(root.GetComponent<Observer>());
                Assert.IsNotNull(root.GetComponent<Hud>());
                Assert.IsNotNull(root.GetComponent<LoadoutScreen>());
                Assert.IsNotNull(root.GetComponent<PlanBoard>());
                Assert.IsNotNull(root.GetComponentInChildren<Camera>());
                Assert.IsNotNull(root.GetComponentInChildren<AudioListener>());
                Assert.IsNull(root.GetComponent<TestAssemblyPart>(), "A part outside the runtime assembly was added");
                foreach (System.Type type in PlayerParts.Types)
                    Assert.AreEqual(1, root.GetComponents(type).Length, $"{type.FullName} not added exactly once");

                yield return bot.Wait(0.2f);
                float start = bot.Player.transform.position.z;
                bot.Input.frame.move = Vector2.up;
                yield return bot.Wait(1.5f);
                bot.Input.frame.move = Vector2.zero;
                Assert.Greater(bot.Player.transform.position.z - start, 1f, "The player did not walk 1 m");
            }
            finally
            {
                Time.captureFramerate = 0;
                if (bot != null) Object.Destroy(bot.Player.gameObject);
                Object.Destroy(floor);
            }
        }

        [Test]
        public void UiPanels_Give_One_Settings_Per_Order_At_The_Reference_Resolution()
        {
            PanelSettings feedback = UiPanels.Get(UiLayer.Feedback);
            Assert.AreSame(feedback, UiPanels.Get(10));
            PanelSettings guidance = UiPanels.Get(UiLayer.Guidance);
            Assert.AreNotSame(feedback, guidance);
            Assert.AreSame(guidance, UiPanels.Get(20));

            foreach ((PanelSettings settings, int order) in new[] { (feedback, 10), (guidance, 20) })
            {
                Assert.AreEqual(PanelScaleMode.ScaleWithScreenSize, settings.scaleMode);
                Assert.AreEqual(new Vector2Int(1920, 1080), settings.referenceResolution);
                Assert.AreEqual(PanelScreenMatchMode.MatchWidthOrHeight, settings.screenMatchMode);
                Assert.AreEqual(1f, settings.match);
                Assert.AreEqual((float)order, settings.sortingOrder);
            }

            var parent = new GameObject("Contract UI Parent");
            try
            {
                UIDocument document = UiPanels.Create("Contract Layer", parent.transform, UiLayer.Guidance);
                Assert.AreSame(parent.transform, document.transform.parent);
                Assert.AreEqual("Contract Layer", document.gameObject.name);
                Assert.AreSame(guidance, document.panelSettings);
                Assert.IsNull(document.visualTreeAsset);
            }
            finally
            {
                Object.Destroy(parent);
            }
        }

        [Test]
        public void Noise_Emit_Raises_Emitted_And_Heard_Once_Each()
        {
            var p = new Vector3(1f, 2f, 3f);
            int emitted = 0, heard = 0;
            Vector3 emittedAt = default;
            float emittedRadius = 0f;
            NoiseEvent last = default;
            System.Action<Vector3, float> onEmitted = (at, radius) => { emitted++; emittedAt = at; emittedRadius = radius; };
            System.Action<NoiseEvent> onHeard = e => { heard++; last = e; };
            Noise.Emitted += onEmitted;
            Noise.Heard += onHeard;
            try
            {
                Noise.Emit(p, 4f);
            }
            finally
            {
                Noise.Emitted -= onEmitted;
                Noise.Heard -= onHeard;
            }

            Assert.AreEqual(1, emitted, "Emitted");
            Assert.AreEqual(p, emittedAt);
            Assert.AreEqual(4f, emittedRadius);
            Assert.AreEqual(1, heard, "Heard");
            Assert.AreEqual(p, last.Position);
            Assert.AreEqual(4f, last.Radius);
            Assert.AreEqual(NoiseSource.Unknown, last.Source);
            Assert.IsNull(last.Emitter);
            Assert.IsTrue(last.ByPlayer);
        }

        [Test]
        public void GameOptions_Defaults_And_Changed_Only_On_A_Real_Change()
        {
            GameOptions.ResetToDefaults();
            Assert.IsTrue(GameOptions.Guidance);
            Assert.AreEqual(0.8f, GameOptions.MasterVolume);
            Assert.AreEqual(0.12f, GameOptions.MouseSensitivity);

            int changed = 0;
            System.Action onChanged = () => changed++;
            GameOptions.Changed += onChanged;
            try
            {
                GameOptions.MasterVolume = 0.5f;
                Assert.AreEqual(1, changed, "Changed after a new volume");
                GameOptions.MasterVolume = 0.5f;
                Assert.AreEqual(1, changed, "Changed on the same volume");
                GameOptions.Guidance = false;
                Assert.AreEqual(2, changed, "Changed after guidance off");
                GameOptions.Guidance = false;
                Assert.AreEqual(2, changed, "Changed on the same guidance");
                GameOptions.MouseSensitivity = 0.2f;
                Assert.AreEqual(3, changed, "Changed after a new sensitivity");
                GameOptions.MouseSensitivity = 0.2f;
                Assert.AreEqual(3, changed, "Changed on the same sensitivity");
            }
            finally
            {
                GameOptions.Changed -= onChanged;
                GameOptions.ResetToDefaults();
            }
        }

        [Test]
        public void JewellerBuilder_Calls_The_Three_Hooks_In_Their_Places()
        {
            string source = File.ReadAllText(Path.Combine(Application.dataPath, "_Project", "Editor", "JewellerBuilder.cs"));
            foreach (string hook in new[] { "ArtPass.Apply(", "LightingPass.Apply(", "LightingPass.AfterSave(" })
                Assert.AreEqual(1, Regex.Matches(source, Regex.Escape(hook)).Count, $"{hook} is not called exactly once");
            StringAssert.IsMatch(
                @"WireRota\(rota, security\);\s*ArtPass\.Apply\(level, problems\);\s*LightingPass\.Apply\(level, problems\);",
                source, "ArtPass.Apply then LightingPass.Apply do not follow WireRota");
            StringAssert.IsMatch(@"EditorSceneManager\.SaveScene\(scene, ScenePath\);\s*LightingPass\.AfterSave\(scene, problems\);",
                source, "LightingPass.AfterSave does not follow EditorSceneManager.SaveScene");
        }
    }
}
