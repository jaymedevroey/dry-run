using System.IO;
using DryRun.Level;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace DryRun.EditorTools
{
    // Shared building blocks for generated greybox levels.
    public static class LevelKit
    {
        public const string Root = "Assets/_Project";
        const string MaterialFolder = Root + "/Materials/Greybox";

        public static Vector3 V(float x, float y, float z) => new Vector3(x, y, z);

        public static Transform Group(string name, Transform parent)
        {
            var group = new GameObject(name).transform;
            group.SetParent(parent, false);
            return group;
        }

        public static Material Mat(string name, Color color)
        {
            Directory.CreateDirectory(MaterialFolder);
            string path = $"{MaterialFolder}/{name}.mat";
            var material = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (material == null)
            {
                material = new Material(Shader.Find("Universal Render Pipeline/Lit"));
                AssetDatabase.CreateAsset(material, path);
            }

            material.SetColor("_BaseColor", color);
            material.SetFloat("_Smoothness", 0.1f);
            if (color.a < 1f)
            {
                material.SetFloat("_Surface", 1f);
                material.SetFloat("_Blend", 0f);
                material.SetFloat("_SrcBlend", (float)BlendMode.SrcAlpha);
                material.SetFloat("_DstBlend", (float)BlendMode.OneMinusSrcAlpha);
                material.SetFloat("_ZWrite", 0f);
                material.SetOverrideTag("RenderType", "Transparent");
                material.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");
                material.renderQueue = (int)RenderQueue.Transparent;
            }

            EditorUtility.SetDirty(material);
            return material;
        }

        public static GameObject Box(string name, Transform parent, Vector3 min, Vector3 max, Material material,
            bool collider = true, bool isStatic = true)
        {
            var box = GameObject.CreatePrimitive(PrimitiveType.Cube);
            box.name = name;
            box.transform.SetParent(parent, false);
            box.transform.position = (min + max) * 0.5f;
            box.transform.localScale = max - min;
            var renderer = box.GetComponent<MeshRenderer>();
            renderer.sharedMaterial = material;
            if (material.color.a < 1f)
            {
                // Transparent means glass: no shadow, and on the layer a scouting player sees through.
                renderer.shadowCastingMode = ShadowCastingMode.Off;
                box.layer = DryRun.Heist.Sight.GlassLayer;
            }

            if (!collider) Object.DestroyImmediate(box.GetComponent<Collider>());
            box.isStatic = isStatic;
            return box;
        }

        public static void Slab(string name, Transform parent, float x0, float z0, float x1, float z1,
            float y0, float y1, Rect? hole, Material material)
        {
            if (hole == null)
            {
                Box(name, parent, V(x0, y0, z0), V(x1, y1, z1), material);
                return;
            }

            Rect h = hole.Value;
            Strip(name, parent, x0, z0, x1, h.yMin, y0, y1, material);
            Strip(name, parent, x0, h.yMax, x1, z1, y0, y1, material);
            Strip(name, parent, x0, h.yMin, h.xMin, h.yMax, y0, y1, material);
            Strip(name, parent, h.xMax, h.yMin, x1, h.yMax, y0, y1, material);
        }

        static void Strip(string name, Transform parent, float x0, float z0, float x1, float z1,
            float y0, float y1, Material material)
        {
            if (x1 - x0 < 0.001f || z1 - z0 < 0.001f) return;
            Box(name, parent, V(x0, y0, z0), V(x1, y1, z1), material);
        }

        // A hinged leaf under a pivot. The leaf extends from the hinge in the root's local space.
        public static Door Flap(string name, Transform parent, Vector3 hinge, Quaternion rotation,
            Vector3 leafCenter, Vector3 leafSize, Vector3 axis, float angle, bool swingAway, Material material)
        {
            var root = new GameObject(name);
            root.transform.SetParent(parent, false);
            root.transform.SetPositionAndRotation(hinge, rotation);

            var pivot = new GameObject("Pivot").transform;
            pivot.SetParent(root.transform, false);

            var leaf = GameObject.CreatePrimitive(PrimitiveType.Cube);
            leaf.name = "Leaf";
            leaf.transform.SetParent(pivot, false);
            leaf.transform.localPosition = leafCenter;
            leaf.transform.localScale = leafSize;
            var renderer = leaf.GetComponent<MeshRenderer>();
            renderer.sharedMaterial = material;
            if (material.color.a < 1f)
            {
                // Transparent means glass: no shadow, and on the layer a scouting player sees through.
                renderer.shadowCastingMode = ShadowCastingMode.Off;
                leaf.layer = DryRun.Heist.Sight.GlassLayer;
            }

            leaf.AddComponent<Rigidbody>().isKinematic = true;

            var door = root.AddComponent<Door>();
            door.pivot = pivot;
            door.leaf = leaf.GetComponent<Collider>();
            door.axis = axis;
            door.openAngle = angle;
            door.swingAway = swingAway;
            door.label = name.ToLowerInvariant();
            return door;
        }

        public static TraversalLink Link(string name, Transform parent, float eyeHeight, params Vector3[] waypoints)
        {
            var link = new GameObject(name).AddComponent<TraversalLink>();
            link.transform.SetParent(parent, false);
            link.waypoints = waypoints;
            link.eyeHeight = eyeHeight;
            link.opens = new Door[0];
            return link;
        }

        public static void End(GameObject handle, TraversalLink link, TraversalEnd.Side side, string prompt)
        {
            var end = handle.AddComponent<TraversalEnd>();
            end.link = link;
            end.side = side;
            end.prompt = prompt;
        }

        public static RoomVolume Volume(string name, Transform parent, Vector3 min, Vector3 max, Vector3 anchor)
        {
            var volume = new GameObject(name).AddComponent<RoomVolume>();
            volume.transform.SetParent(parent, false);
            volume.transform.position = (min + max) * 0.5f;
            volume.roomName = name;
            volume.bounds = new Bounds((min + max) * 0.5f, max - min);
            volume.anchor = anchor;
            return volume;
        }
    }
}
