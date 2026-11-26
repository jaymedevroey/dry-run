using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using System.Text.RegularExpressions;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace DryRun.Tests
{
    // TDD 8e.7, the M6.08 acceptance: no IMGUI left in the runtime. All three failed on the M5 code (Hud, LoadoutScreen,
    // PlanBoard and BoardDraw drew with it).
    public sealed class NoImguiTests
    {
        [SetUp]
        public void SetUp() => Time.captureFramerate = 50;

        [TearDown]
        public void TearDown() => Time.captureFramerate = 0;

        [Test]
        public void Runtime_Assembly_Declares_No_OnGUI()
        {
            var found = new List<string>();
            const BindingFlags flags = BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.DeclaredOnly;
            foreach (System.Type type in typeof(Session).Assembly.GetTypes())
                if (type.GetMethod("OnGUI", flags) != null) found.Add(type.FullName);
            Assert.IsEmpty(found, "Types declaring OnGUI: " + string.Join(", ", found));
        }

        [Test]
        public void Runtime_Sources_Use_No_GUI_Api()
        {
            string root = Path.Combine(Application.dataPath, "_Project", "Scripts");
            var pattern = new Regex(@"\bOnGUI\b|\bGUI(Layout|Utility|Style|Skin|Content)?\.|\bGUIStyle\b|\bGUISkin\b");
            var found = new List<string>();
            string[] files = Directory.GetFiles(root, "*.cs", SearchOption.AllDirectories);
            Assert.Greater(files.Length, 20, "Control: the runtime sources are where the test looks");
            foreach (string file in files)
            {
                string[] lines = File.ReadAllLines(file);
                for (int i = 0; i < lines.Length; i++)
                    if (pattern.IsMatch(lines[i])) found.Add($"{Path.GetFileName(file)}:{i + 1}: {lines[i].Trim()}");
            }

            Assert.IsEmpty(found, "IMGUI calls in the runtime sources:\n" + string.Join("\n", found));
        }

        [UnityTest]
        public IEnumerator No_Live_Behaviour_Has_OnGUI_In_Any_Phase()
        {
            const BindingFlags flags = BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic;
            foreach (LevelPhase phase in new[] { LevelPhase.Day, LevelPhase.Planning, LevelPhase.Night })
            {
                Session.Begin(phase);
                SceneManager.LoadScene("Jeweller");
                for (int i = 0; i < 10; i++) yield return null;
                Assert.IsNotNull(GameObject.Find("Player"), "Control: the level loaded in " + phase);

                var found = new List<string>();
                int checkedCount = 0;
                foreach (MonoBehaviour behaviour in Object.FindObjectsByType<MonoBehaviour>(FindObjectsInactive.Exclude))
                {
                    if (!behaviour.isActiveAndEnabled) continue;
                    checkedCount++;
                    for (System.Type type = behaviour.GetType(); type != null && type != typeof(MonoBehaviour); type = type.BaseType)
                        if (type.GetMethod("OnGUI", flags | BindingFlags.DeclaredOnly) != null)
                        {
                            found.Add(behaviour.GetType().FullName + " on " + behaviour.name);
                            break;
                        }
                }

                Assert.Greater(checkedCount, 10, "Control: live behaviours were checked in " + phase);
                Assert.IsEmpty(found, $"{phase}: live behaviours with OnGUI: " + string.Join(", ", found));
            }
        }
    }
}