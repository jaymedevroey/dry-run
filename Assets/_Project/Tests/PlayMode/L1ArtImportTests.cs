using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using DryRun.Level;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace DryRun.Tests
{
    // M6 L1 art import (L1ArtImport, Dry Run > L1 Art > Import and Place): the scene L1 holds the art of every zone that
    // has a placement.json, every model has its mesh and every slot a working material, and the art switches between its
    // day and night state. Batch20_L1_Kit's single sample house is not placed (the terrace, batch 31, builds that plot).
    public class L1ArtImportTests
    {
        const string ScenePath = "Assets/_Project/Scenes/L1.unity";
        static int teardowns;

#pragma warning disable CS0649     // filled by JsonUtility
        [Serializable] class Placement { public Instance[] instances; }

        [Serializable]
        class Instance
        {
            public string model, id, inventory_id, instance;
            public string[] ids;
        }
#pragma warning restore CS0649

        L1ArtLighting art;

        IEnumerator Load(LevelPhase phase)
        {
            Time.captureFramerate = 50;
            Session.Begin(phase);
#if UNITY_EDITOR
            yield return UnityEditor.SceneManagement.EditorSceneManager.LoadSceneAsyncInPlayMode(ScenePath, new LoadSceneParameters(LoadSceneMode.Single));
#else
            SceneManager.LoadScene("L1");
#endif
            yield return null;
            L1Quiet.Mission();
            art = UnityEngine.Object.FindAnyObjectByType<L1ArtLighting>(FindObjectsInactive.Include);
            Assert.IsNotNull(art, "No L1_Art in the L1 scene: run Dry Run > L1 Art > Import and Place (or Rebuild L1)");
        }

        [UnityTearDown]
        public IEnumerator TearDown()
        {
            Time.captureFramerate = 0;
            L1ArtLighting.Override = L1ArtLighting.Mode.FollowPhase;
            Scene l1 = SceneManager.GetSceneByName("L1");
            if (!l1.IsValid() || !l1.isLoaded) yield break;
            Scene empty = SceneManager.CreateScene("After L1 art " + ++teardowns);
            SceneManager.SetActiveScene(empty);
            yield return SceneManager.UnloadSceneAsync(l1);
        }

        IEnumerable<GameObject> ArtObjects() =>
            art.GetComponentsInChildren<Transform>(true).Select(t => t.gameObject).Concat(art.attached.Where(g => g != null)
                .SelectMany(g => g.GetComponentsInChildren<Transform>(true).Select(t => t.gameObject)));

        [UnityTest]
        public IEnumerator Every_Placement_Row_Has_Its_Model()
        {
            yield return Load(LevelPhase.Night);
            var names = new HashSet<string>(ArtObjects().Select(g => g.name));
            var missing = new List<string>();
            int rows = 0;
            foreach (string path in Directory.GetFiles("Art/Export", "placement.json", SearchOption.AllDirectories))
            {
                if (path.Replace('\\', '/').Contains("/Batch20_L1_Kit/")) continue;
                Placement p = JsonUtility.FromJson<Placement>(File.ReadAllText(path));
                for (int k = 0; k < p.instances.Length; k++)
                {
                    Instance i = p.instances[k];
                    string id = !string.IsNullOrEmpty(i.id) ? i.id : !string.IsNullOrEmpty(i.inventory_id) ? i.inventory_id
                        : i.ids != null && i.ids.Length > 0 ? i.ids[0] : !string.IsNullOrEmpty(i.instance) ? i.instance : "None";
                    rows++;
                    if (!names.Contains($"{i.model}|{id}|{k}")) missing.Add($"{path}: {i.model}|{id}|{k}");
                }
            }

            Assert.Greater(rows, 500, "The L1 zones list over 500 instances");
            Assert.IsEmpty(missing, "Placement rows without a model in the scene (re-run the import)");
            Assert.Greater(art.transform.Find("trees").childCount, 100, "Library trees in place of the zones' stand-ins");
        }

        [UnityTest]
        public IEnumerator Every_Model_Has_Its_Mesh_And_A_Working_Material_In_Both_States()
        {
            yield return Load(LevelPhase.Night);
            var bad = new List<string>();
            foreach (bool day in new[] { true, false })
            {
                art.Apply(day);
                foreach (GameObject g in ArtObjects())
                {
                    MeshFilter f = g.GetComponent<MeshFilter>();
                    if (f != null && f.sharedMesh == null) bad.Add($"{g.name}: no mesh");
                    Renderer r = g.GetComponent<Renderer>();
                    if (r == null) continue;
                    foreach (Material m in r.sharedMaterials)
                        if (m == null || m.shader == null || m.shader.name == "Hidden/InternalErrorShader" || !m.shader.isSupported)
                            bad.Add($"{g.name}: {(m == null ? "empty slot" : m.name + " on " + (m.shader != null ? m.shader.name : "no shader"))} ({(day ? "day" : "night")})");
                }
            }

            Assert.IsEmpty(bad.Take(20), $"{bad.Count} broken renderers");
        }

        [UnityTest]
        public IEnumerator Night_Lights_And_Emitters_Follow_The_State()
        {
            L1ArtLighting.Override = L1ArtLighting.Mode.Day;
            yield return Load(LevelPhase.Night);
            Assert.IsTrue(art.IsDay, "The runtime setting forces day whatever the phase");
            Assert.Greater(art.nightLights.Length, 5);
            Assert.IsTrue(art.nightLights.All(l => !l.enabled), "No night light by day");
            Assert.Greater(art.swaps.Length, 10, "Emitters with a day and a night material");
            art.Apply(false);
            Assert.IsTrue(art.nightLights.All(l => l.enabled), "Every night light on at night");
            Assert.IsTrue(art.swaps.All(s => s.renderer == null || s.renderer.sharedMaterials.SequenceEqual(s.night)), "Night materials at night");
            float night = RenderSettings.ambientSkyColor.grayscale;
            art.Apply(true);
            Assert.Less(night, RenderSettings.ambientSkyColor.grayscale * 0.6f, "The night ambient is well below the day's");
        }
    }
}
