using System.Collections.Generic;
using System.Globalization;
using System.Text;
using DryRun.Level;
using UnityEngine;
using UnityEngine.Rendering;

namespace DryRun.EditorTools
{
    // Shared building blocks for generated levels. M6.03: Mat resolves a key through MaterialLibrary, and every Box and
    // Flap leaf gets a cube mesh with world-scaled UVs (metres over the material's tile size), cached per size. The
    // collider stays the primitive's BoxCollider of the size passed in: render meshes never collide.
    public static class LevelKit
    {
        public const string Root = "Assets/_Project";

        public static Vector3 V(float x, float y, float z) => new Vector3(x, y, z);

        public static Transform Group(string name, Transform parent)
        {
            var group = new GameObject(name).transform;
            group.SetParent(parent, false);
            return group;
        }

        public static Material Mat(string name, Color color) => MaterialLibrary.Resolve(name, color);

        public static GameObject Box(string name, Transform parent, Vector3 min, Vector3 max, Material material,
            bool collider = true, bool isStatic = true)
        {
            var box = GameObject.CreatePrimitive(PrimitiveType.Cube);
            box.name = name;
            box.transform.SetParent(parent, false);
            box.transform.position = (min + max) * 0.5f;
            box.transform.localScale = max - min;
            box.GetComponent<MeshFilter>().sharedMesh = BoxMesh(max - min, MaterialLibrary.TileOf(material));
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
            leaf.GetComponent<MeshFilter>().sharedMesh = BoxMesh(leafSize, MaterialLibrary.TileOf(material));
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
            door.doorway = swingAway;   // the builder's doorway doors are the ones it made two-way; DoorRefit makes them one-way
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

        // ---- World-UV box meshes (M6.03) ----

        // Face order of every box mesh: +X, -X, +Y, -Y, +Z, -Z. Tangent = the face's right as seen from outside it,
        // up = its up (north for the top face), so text and brick courses read the right way round.
        public static readonly Vector3[] FaceNormals = { Vector3.right, Vector3.left, Vector3.up, Vector3.down, Vector3.forward, Vector3.back };
        static readonly Vector3[] FaceRights = { Vector3.forward, Vector3.back, Vector3.right, Vector3.left, Vector3.left, Vector3.right };
        static readonly Vector3[] FaceUps = { Vector3.up, Vector3.up, Vector3.forward, Vector3.forward, Vector3.up, Vector3.up };

        static readonly Dictionary<string, Mesh> meshes = new Dictionary<string, Mesh>();

        public static Mesh BoxMesh(Vector3 size, float tile) => BoxMesh(size, new[] { tile, tile, tile, tile, tile, tile }, null);

        // A unit cube (the primitive's vertices, so scale and collider keep their meaning) whose UVs are the face's
        // metres from its corner divided by the face's tile size. groups: the submesh of each face (null: one).
        // printedFace: that face's UVs span 0..1 and every other face samples the sheet's blank corner.
        public static Mesh BoxMesh(Vector3 size, float[] tiles, int[] groups, int printedFace = -1)
        {
            var key = new StringBuilder();
            key.AppendFormat(CultureInfo.InvariantCulture, "{0:0.####}x{1:0.####}x{2:0.####}", size.x, size.y, size.z);
            for (int f = 0; f < 6; f++) key.AppendFormat(CultureInfo.InvariantCulture, " {0:0.###}/{1}", tiles[f], groups != null ? groups[f] : 0);
            key.Append(" p").Append(printedFace);
            string id = key.ToString();
            if (meshes.TryGetValue(id, out Mesh cached) && cached != null) return cached;

            int submeshes = 1;
            if (groups != null) foreach (int g in groups) submeshes = Mathf.Max(submeshes, g + 1);
            var vertices = new List<Vector3>(24);
            var normals = new List<Vector3>(24);
            var tangents = new List<Vector4>(24);
            var uvs = new List<Vector2>(24);
            var triangles = new List<int>[submeshes];
            for (int s = 0; s < submeshes; s++) triangles[s] = new List<int>();

            for (int f = 0; f < 6; f++)
            {
                Vector3 n = FaceNormals[f], t = FaceRights[f], b = FaceUps[f];
                float width = Mathf.Abs(Vector3.Dot(size, t)), height = Mathf.Abs(Vector3.Dot(size, b));
                float w = Vector3.Dot(Vector3.Cross(n, t), b) > 0f ? 1f : -1f;
                int start = vertices.Count;
                foreach (Vector2 corner in new[] { new Vector2(0f, 0f), new Vector2(0f, 1f), new Vector2(1f, 1f), new Vector2(1f, 0f) })
                {
                    vertices.Add(n * 0.5f + t * (corner.x - 0.5f) + b * (corner.y - 0.5f));
                    normals.Add(n);
                    tangents.Add(new Vector4(t.x, t.y, t.z, w));
                    if (f == printedFace) uvs.Add(corner);
                    else if (printedFace >= 0) uvs.Add(new Vector2(0.02f, 0.02f));
                    else uvs.Add(new Vector2(corner.x * width / tiles[f], corner.y * height / tiles[f]));
                }

                List<int> list = triangles[groups != null ? groups[f] : 0];
                list.Add(start); list.Add(start + 1); list.Add(start + 2);
                list.Add(start); list.Add(start + 2); list.Add(start + 3);
            }

            var mesh = new Mesh { name = "SM_Box " + id };
            mesh.SetVertices(vertices);
            mesh.SetNormals(normals);
            mesh.SetTangents(tangents);
            mesh.SetUVs(0, uvs);
            mesh.subMeshCount = submeshes;
            for (int s = 0; s < submeshes; s++) mesh.SetTriangles(triangles[s], s);
            mesh.RecalculateBounds();
            meshes[id] = mesh;
            return mesh;
        }

        // A 1 x 1 quad in its XY plane facing -Z (the side a decal is seen from), UVs 0..1.
        public static Mesh Quad()
        {
            const string id = "quad";
            if (meshes.TryGetValue(id, out Mesh cached) && cached != null) return cached;
            var mesh = new Mesh { name = "SM_Quad" };
            mesh.SetVertices(new List<Vector3> { V(-0.5f, -0.5f, 0f), V(-0.5f, 0.5f, 0f), V(0.5f, 0.5f, 0f), V(0.5f, -0.5f, 0f) });
            mesh.SetNormals(new List<Vector3> { Vector3.back, Vector3.back, Vector3.back, Vector3.back });
            var tangent = new Vector4(1f, 0f, 0f, Vector3.Dot(Vector3.Cross(Vector3.back, Vector3.right), Vector3.up) > 0f ? 1f : -1f);
            mesh.SetTangents(new List<Vector4> { tangent, tangent, tangent, tangent });
            mesh.SetUVs(0, new List<Vector2> { new Vector2(0f, 0f), new Vector2(0f, 1f), new Vector2(1f, 1f), new Vector2(1f, 0f) });
            mesh.SetTriangles(new[] { 0, 1, 2, 0, 2, 3 }, 0);
            mesh.RecalculateBounds();
            meshes[id] = mesh;
            return mesh;
        }
    }
}