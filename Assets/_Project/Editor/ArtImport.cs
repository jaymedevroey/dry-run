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
    public sealed class ArtImport : AssetPostprocessor
    {
        public const string Folder = LevelKit.Root + "/Art/";
        public const int Version = 1;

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
            importer.bakeAxisConversion = true;
            importer.addCollider = false;
            importer.importCameras = false;
            importer.importLights = false;
            importer.importVisibility = false;
            importer.importBlendShapes = false;
            importer.importAnimation = false;
            importer.animationType = ModelImporterAnimationType.None;
            importer.importConstraints = false;
            importer.preserveHierarchy = false;
            importer.sortHierarchyByName = true;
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

        // The embedded placeholder of a slot: Unity's error shader, so a slot ModelPass did not map shows magenta.
        void OnPostprocessMaterial(Material material)
        {
            if (!Applies(assetPath)) return;
            Shader error = Shader.Find("Hidden/InternalErrorShader");
            if (error != null) material.shader = error;
        }
    }
}
