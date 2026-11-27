using System;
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
    //   Vertex colours: imported as they are (the 'Wear' mask of batch 08: R chips, G polish, B dust, A 1 - worn through).
    public sealed class ArtImport : AssetPostprocessor
    {
        public const string Folder = LevelKit.Root + "/Art/";
        public const int Version = 2;
        public const string NestedFolder = Folder + "Tools/";

        // A batch 08 model file (not its LODs): imported with its hierarchy.
        public static bool Nested(string path) =>
            path.StartsWith(NestedFolder, StringComparison.Ordinal) && !path.Contains("_LOD");

        public static bool Applies(string path) =>
            path.StartsWith(Folder, StringComparison.Ordinal) && path.EndsWith(".fbx", StringComparison.OrdinalIgnoreCase);

        public override uint GetVersion() => Version;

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
            if (!Applies(assetPath) || !Nested(assetPath)) return;
            Transform inner = root.transform.Find(root.name);
            if (inner == null) return;
            Quaternion exact = Quaternion.Euler(0f, 180f, 0f) * Quaternion.Euler(-90f, 0f, 0f);
            Quaternion turned = Quaternion.Euler(0f, 180f, 0f) * inner.localRotation;
            inner.localRotation = Quaternion.Angle(turned, exact) < 0.1f ? exact : turned;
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
