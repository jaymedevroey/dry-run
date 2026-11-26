using System.Collections.Generic;
using UnityEngine;

namespace DryRun.EditorTools
{
    // M6 contract (TDD 8e.2): the lighting package's hooks in JewellerBuilder.Build. Apply runs after ArtPass on the
    // final geometry; AfterSave runs after the scene is saved (bakes need it). Empty until lighting lands.
    public static class LightingPass
    {
        public static void Apply(Transform level, List<string> problems) { }
        public static void AfterSave(UnityEngine.SceneManagement.Scene scene, List<string> problems) { }
    }
}
