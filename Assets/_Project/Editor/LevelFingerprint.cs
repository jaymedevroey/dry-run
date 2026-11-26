using System;
using System.Collections.Generic;
using System.IO;
using DryRun.Level;
using UnityEngine;
using UnityEngine.AI;

namespace DryRun.EditorTools
{
    // M6.11 (#79): a rebuild of the level from the same code must give the same level. Called by JewellerBuilder.Build
    // right after the NavMesh bake. It stamps the bake's fingerprint and a hash of the code that built it on the NavMesh
    // holder, where DeterminismTests reads them back in play, and it fails the build (through the audit's problem
    // list) when the code is the same as at the last build in this folder but the NavMesh is not.
    public static class LevelFingerprint
    {
        public const string RecordPath = "Builds/level-fingerprint.txt";

        public static void Record(Transform level, NavMeshData data, List<string> problems)
        {
            NavMeshHolder holder = level.GetComponentInChildren<NavMeshHolder>(true);
            if (holder == null)
            {
                problems.Add("LevelFingerprint: no NavMesh holder under the level");
                return;
            }

            NavMeshDataInstance instance = NavMesh.AddNavMeshData(data);
            string fingerprint;
            try
            {
                fingerprint = NavMeshHolder.Fingerprint(NavMesh.CalculateTriangulation());
            }
            finally
            {
                instance.Remove();
            }

            string code = NavMeshHolder.CodeHash();
            holder.fingerprint = fingerprint;
            holder.builtFrom = code;

            string previousCode = null, previousNavMesh = null;
            if (File.Exists(RecordPath))
                foreach (string line in File.ReadAllLines(RecordPath))
                {
                    if (line.StartsWith("code ")) previousCode = line.Substring(5);
                    else if (line.StartsWith("navmesh ")) previousNavMesh = line.Substring(8);
                }

            if (previousCode == code && previousNavMesh != fingerprint)
            {
                // The record is kept: the next build of this code is checked against it again.
                problems.Add($"NavMesh not reproducible: code {code} baked '{fingerprint}', the last build of the same code '{previousNavMesh}'");
                return;
            }

            string verdict = previousCode == null ? "first build here" : previousCode == code ? "same code, same NavMesh as the last build" : "code changed since the last build";
            Directory.CreateDirectory(Path.GetDirectoryName(RecordPath));
            File.WriteAllText(RecordPath, $"code {code}\nnavmesh {fingerprint}\n");
            Debug.Log($"[DryRun] Determinism: built navmesh {fingerprint}, code {code} ({verdict})");
        }
    }
}