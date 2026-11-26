using System.IO;
using UnityEditor;
using UnityEngine;
using UnityEngine.TextCore.Text;

namespace DryRun.EditorTools
{
    // UI_STYLE_GUIDE 2: one dynamic SDF TextCore FontAsset per font file copied from the Unity 6000.4.8f1 install.
    // Batch: -executeMethod DryRun.EditorTools.UiFontAssets.Build. Rerun only when a font file changes.
    public static class UiFontAssets
    {
        public const string Folder = "Assets/_Project/UI/Fonts";
        public static readonly string[] Files = { "Inter-Regular", "Inter-SemiBold", "Inter-Italic", "RobotoMono-Regular", "RobotoMono-Bold" };

        [MenuItem("Dry Run/Build UI Font Assets")]
        public static void Build()
        {
            foreach (string file in Files)
            {
                string ttf = Folder + "/" + file + ".ttf";
                string path = Folder + "/" + file + ".asset";
                var font = AssetDatabase.LoadAssetAtPath<Font>(ttf);
                if (font == null) throw new FileNotFoundException("[DryRun] UI font missing: " + ttf);
                if (File.Exists(path)) AssetDatabase.DeleteAsset(path);

                FontAsset asset = FontAsset.CreateFontAsset(font);
                if (asset == null) throw new IOException("[DryRun] FontAsset.CreateFontAsset failed for " + ttf);
                asset.name = file;
                AssetDatabase.CreateAsset(asset, path);
                if (asset.atlasTextures != null)
                    foreach (Texture2D texture in asset.atlasTextures)
                    {
                        if (texture == null) continue;
                        texture.name = file + " Atlas";
                        AssetDatabase.AddObjectToAsset(texture, asset);
                    }

                if (asset.material != null)
                {
                    asset.material.name = file + " Material";
                    AssetDatabase.AddObjectToAsset(asset.material, asset);
                }

                EditorUtility.SetDirty(asset);
                Debug.Log("[DryRun] UI font asset written: " + path);
            }

            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();
        }
    }
}