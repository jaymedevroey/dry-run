using System;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEngine;

namespace DryRun.EditorTools
{
    public static class BuildScript
    {
        public const string PlayerPath = "Builds/Windows/DryRun.exe";

        [MenuItem("Dry Run/Build Windows Player")]
        public static void BuildWindows()
        {
            var options = new BuildPlayerOptions
            {
                scenes = new[] { JewellerBuilder.ScenePath },
                locationPathName = PlayerPath,
                target = BuildTarget.StandaloneWindows64,
                options = BuildOptions.None,
            };

            BuildSummary summary = BuildPipeline.BuildPlayer(options).summary;
            if (summary.result != BuildResult.Succeeded)
                throw new InvalidOperationException($"Player build {summary.result}: {summary.totalErrors} errors");
            Debug.Log($"[DryRun] Player {PlayerSettings.bundleVersion} built: {summary.totalSize / 1048576} MB in {summary.totalTime.TotalSeconds:F0} s");
        }
    }
}
