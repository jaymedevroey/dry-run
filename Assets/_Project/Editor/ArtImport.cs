using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEngine;

namespace DryRun.EditorTools
{
    // Import rules for every model of the Blender pipeline (docs/ART_PIPELINE.md 2, 3), so each batch imports the same
    // way. Applies to every FBX under Assets/_Project/Art/.
    //   Scale and axes: the pipeline exports metres with FBX_SCALE_UNITS and a baked axis conversion (up Y, forward Z),
    //                   so the file scale is used as it is and Unity's axis conversion is baked into the vertices: the
    //                   root carries no rotation and Unity (x, y, z) = Blender (x, z, y).
    //   Colliders:      none (ART_BIBLE 7: render meshes never collide; the builder's boxes are the gameplay truth).
    //   Materials:      the slot names are the contract (ART_PIPELINE 3). They are kept only as embedded placeholders
    //                   that carry the slot name and render magenta (Unity's error shader); nothing is extracted, and
    //                   ModelPass replaces every slot with its MaterialLibrary art material when it places a model.
    //   Normals:        imported (the pipeline applies weighted normals); tangents imported (exported with use_tspace;
    //                   Unity computes MikkTSpace where a file has none).
    //   No cameras, lights, animation, rig, blend shapes or lightmap UVs (lighting is probe based, ART_BIBLE 5.5).
    //   Nested:         batch 08 (tools and gear, Art/Tools/) keeps its hierarchy: a root empty named after the model, each
    //                   part under the part it rides on with its pivot on the real axis, and the Grip_R, Grip_L, Use_Point
    //                   and Mount_Point empties as transforms (metrics.json integration). The axis conversion is on the
    //                   root object, so Unity's Bake Axis Conversion is off and the root's rotation carries it. The
    //                   _LOD1 and _LOD2 files are single static meshes exported with the batch 01 settings.
    //                   Batch 04 (security devices and light fittings, Art/Security/) is nested the same way, and so are
    //                   its _LOD1 and _LOD2 files (export_lods_nested): a door, lid, switch or camera head keeps its pivot
    //                   at a distance, so the LODs are moved with the parts.
    //                   Batch 05 (the safe and the loot, Art/SafeLoot/) is nested the same way: a root empty, the parts
    //                   on their pivots (the safe's door on its hinge, the lids), the Mount_Point, Drill_Scar, Dial_Point,
    //                   Handle_Point and Grip_R empties as transforms.
    //   Vertex colours: imported as they are (the 'Wear' mask of batch 08: R chips, G polish, B dust, A 1 - worn through).
    //   Unique maps:    batch 08b (the loot bag) carries a tangent-space normal map per model on its second UV set (UV1
    //                   'BakeUV'), T_<name without SM_>_N.png beside the FBX. Unity computes tangents from UV0 only (the
    //                   class detail normal), so a model with such a map gets the tangents of UV1 in UV channel 3
    //                   (TEXCOORD3, w the bitangent sign), the frame DryRun/Wear Lit's _BAGNORMALMAP reads. The map
    //                   imports as a normal map, linear, green as baked (OpenGL +Y, Blender's and Unity's convention).
    //                   Known limit: the map is baked against Blender's triangulation of the exported quads, and Unity
    //                   splits some quads along the other diagonal (BagNormalCheck counts them). Keep Quads is no way
    //                   out: it splits each slot into a quad and a triangle submesh and the slots no longer line up.
    //                   The fix is on the export side (a triangulated game mesh, baked and exported as such).
    public sealed class ArtImport : AssetPostprocessor
    {
        public const string Folder = LevelKit.Root + "/Art/";
        public const int Version = 7;
        public const int BakeTangentChannel = 3;
        public const string NestedFolder = Folder + "Tools/";
        public const string SecurityFolder = Folder + "Security/";
        public const string SafeLootFolder = Folder + "SafeLoot/";
        public const string L1VehiclesFolder = Folder + "L1/Batch24_L1_Vehicles/";

        // A batch 08 or batch 05 model file (not its LODs), any batch 04 file or an L1 vehicle (batch 24, drylib.rig
        // export_nested: doors and wheels on their pivots): imported with its hierarchy.
        // M6-L1 interior: the L1 import copies the reused batch 04, 05 and 08 models to Art/L1/<batch>/ (the same rules as
        // their own folders), and the back of house (42) and the first floor (43) are exported nested, LODs included.
        public static bool Nested(string path) =>
            ((path.StartsWith(NestedFolder, StringComparison.Ordinal) || path.StartsWith(SafeLootFolder, StringComparison.Ordinal)) && !path.Contains("_LOD")) ||
            path.StartsWith(SecurityFolder, StringComparison.Ordinal) || (path.StartsWith(L1VehiclesFolder, StringComparison.Ordinal) && !path.Contains("_LOD")) ||
            path.StartsWith(Folder + "L1/Batch04_", StringComparison.Ordinal) ||
            ((path.StartsWith(Folder + "L1/Batch05_", StringComparison.Ordinal) || path.StartsWith(Folder + "L1/Batch08_", StringComparison.Ordinal)) && !path.Contains("_LOD")) ||
            path.StartsWith(Folder + "L1/Batch42_", StringComparison.Ordinal) || path.StartsWith(Folder + "L1/Batch43_", StringComparison.Ordinal);

        public static bool Applies(string path) =>
            path.StartsWith(Folder, StringComparison.Ordinal) && path.EndsWith(".fbx", StringComparison.OrdinalIgnoreCase);

        public override uint GetVersion() => Version;

        // The unique normal map of a model file (its LODs share it), or null: T_<name without SM_>_N.png in its folder.
        public static string UniqueNormalMap(string modelPath)
        {
            if (!Applies(modelPath)) return null;
            string name = Path.GetFileNameWithoutExtension(modelPath);
            int lod = name.IndexOf("_LOD", StringComparison.Ordinal);
            if (lod > 0) name = name.Substring(0, lod);
            if (!name.StartsWith("SM_", StringComparison.Ordinal)) return null;
            string texture = Path.GetDirectoryName(modelPath).Replace('\\', '/') + "/T_" + name.Substring(3) + "_N.png";
            return File.Exists(texture) ? texture : null;
        }

        public static bool IsUniqueNormalMap(string path) =>
            path.StartsWith(NestedFolder, StringComparison.Ordinal) && Path.GetFileName(path).StartsWith("T_", StringComparison.Ordinal) &&
            path.EndsWith("_N.png", StringComparison.Ordinal);

        void OnPreprocessTexture()
        {
            if (!IsUniqueNormalMap(assetPath)) return;
            var importer = (TextureImporter)assetImporter;
            importer.textureType = TextureImporterType.NormalMap;
            importer.convertToNormalmap = false;
            importer.flipGreenChannel = false;
            importer.sRGBTexture = false;
            importer.mipmapEnabled = true;
            importer.wrapMode = TextureWrapMode.Clamp;
            importer.filterMode = FilterMode.Trilinear;
            importer.anisoLevel = 4;
            importer.maxTextureSize = 2048;
            importer.textureCompression = TextureImporterCompression.CompressedHQ;
            importer.isReadable = false;
        }

        void OnPreprocessModel()
        {
            if (!Applies(assetPath)) return;
            var importer = (ModelImporter)assetImporter;
            importer.globalScale = 1f;
            importer.useFileScale = true;
            importer.useFileUnits = true;
            bool nested = Nested(assetPath);
            importer.bakeAxisConversion = !nested;
            importer.addCollider = false;
            importer.importCameras = false;
            importer.importLights = false;
            importer.importVisibility = false;
            importer.importBlendShapes = false;
            importer.importAnimation = false;
            importer.animationType = ModelImporterAnimationType.None;
            importer.importConstraints = false;
            importer.preserveHierarchy = nested;
            importer.sortHierarchyByName = !nested;
            importer.importNormals = ModelImporterNormals.Import;
            importer.importTangents = ModelImporterTangents.Import;
            importer.weldVertices = true;
            importer.meshCompression = ModelImporterMeshCompression.Off;
            importer.isReadable = false;
            importer.generateSecondaryUV = false;
            importer.keepQuads = false;
            importer.materialImportMode = ModelImporterMaterialImportMode.ImportStandard;
            importer.materialLocation = ModelImporterMaterialLocation.InPrefab;
            importer.materialName = ModelImporterMaterialName.BasedOnMaterialName;
            importer.materialSearch = ModelImporterMaterialSearch.Local;
        }

        // Batch 08: imported without the baked conversion, Unity turns the file 180 degrees about y (an FBX faces -z in
        // Unity); the pipeline's Unity axes (metrics.json, the batch's _LOD files, batches 01 and 02) face +z. The inner
        // root, the model's own root empty, carries the file's -90 degree x conversion: it becomes exactly
        // y 180 after x -90, so every part, pivot and empty lands where metrics.json has it in the model's root space.
        void OnPostprocessModel(GameObject root)
        {
            if (UniqueNormalMap(assetPath) != null)
                foreach (MeshFilter filter in root.GetComponentsInChildren<MeshFilter>(true))
                    if (filter.sharedMesh != null) AddBakeTangents(filter.sharedMesh, assetPath);
            if (!Applies(assetPath) || !Nested(assetPath)) return;
            Transform inner = root.transform.Find(root.name);
            if (inner == null) return;
            Quaternion exact = Quaternion.Euler(0f, 180f, 0f) * Quaternion.Euler(-90f, 0f, 0f);
            Quaternion turned = Quaternion.Euler(0f, 180f, 0f) * inner.localRotation;
            inner.localRotation = Quaternion.Angle(turned, exact) < 0.1f ? exact : turned;
        }

        // The tangents of UV1 into UV channel BakeTangentChannel: Unity's own tangent pass run on a copy whose UV0 is UV1.
        // GearImportTests checks the frame this gives against Blender's MikkTSpace frame of the bake at sampled points.
        static void AddBakeTangents(Mesh mesh, string path)
        {
            var uv1 = new List<Vector2>();
            mesh.GetUVs(1, uv1);
            if (uv1.Count != mesh.vertexCount)
            {
                Debug.LogError($"[DryRun] {path}: {mesh.name} has a unique normal map but no UV1");
                return;
            }

            Mesh copy = UnityEngine.Object.Instantiate(mesh);
            copy.SetUVs(0, uv1);
            copy.RecalculateTangents();
            var tangents = new List<Vector4>();
            copy.GetTangents(tangents);
            UnityEngine.Object.DestroyImmediate(copy);
            mesh.SetUVs(BakeTangentChannel, tangents);
        }

        // The embedded placeholder of a slot: Unity's error shader, so a slot ModelPass did not map shows magenta.
        void OnPostprocessMaterial(Material material)
        {
            if (!Applies(assetPath)) return;
            Shader error = Shader.Find("Hidden/InternalErrorShader");
            if (error != null) material.shader = error;
        }
    }
}
