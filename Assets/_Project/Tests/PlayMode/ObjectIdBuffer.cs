using System.Collections.Generic;
using DryRun.Level;
using UnityEngine;
using UnityEngine.Rendering;

namespace DryRun.Tests
{
    // M6 L1 render pass: names the object under every pixel of a captured frame. Each visible mesh renderer's sub-mesh is
    // drawn with Hidden/DryRun/Object Id in a flat colour that encodes its index (5 bits a channel, the centre of each
    // step, into a linear target: no colour conversion), with the main camera's view and projection (no jitter), the
    // level of detail it shows and its static batch. Opaque pass: what stands behind glass; with transparent: the glass
    // itself when it is in front. Skinned meshes, particles and lines are not drawn (the capture turns the people off).
    public sealed class ObjectIdBuffer : System.IDisposable
    {
        public readonly int width, height;
        public readonly List<string> names = new List<string> { "(sky)" };
        public readonly List<Renderer> owners = new List<Renderer> { null };
        public readonly List<Material> materials = new List<Material> { null };
        readonly RenderTexture target;
        readonly Material material;
        readonly MaterialPropertyBlock block = new MaterialPropertyBlock();
        readonly CommandBuffer cmd = new CommandBuffer { name = "Object ids" };
        readonly Dictionary<(Renderer, int), int> ids = new Dictionary<(Renderer, int), int>();
        readonly Dictionary<Renderer, LODGroup> lodOf = new Dictionary<Renderer, LODGroup>();
        readonly Texture2D read;
        static readonly int IdColor = Shader.PropertyToID("_IdColor");

        public ObjectIdBuffer(int width, int height)
        {
            this.width = width;
            this.height = height;
            target = new RenderTexture(width, height, 24, RenderTextureFormat.ARGBFloat, RenderTextureReadWrite.Linear)
                { antiAliasing = 1, filterMode = FilterMode.Point, name = "Object ids" };
            target.Create();
            Shader shader = Shader.Find("Hidden/DryRun/Object Id");
            Assert(shader != null, "Hidden/DryRun/Object Id is missing");
            material = new Material(shader) { hideFlags = HideFlags.DontSave };
            read = new Texture2D(width, height, TextureFormat.RGBAFloat, false, true);
        }

        static void Assert(bool ok, string message)
        {
            if (!ok) throw new System.InvalidOperationException(message);
        }

        public void Dispose()
        {
            cmd.Release();
            target.Release();
            Object.Destroy(target);
            Object.Destroy(material);
            Object.Destroy(read);
        }

        public bool IsTransparent(int id) => id > 0 && materials[id] != null && materials[id].renderQueue >= 2450;

        int Id(Renderer r, int slot, Material m)
        {
            if (ids.TryGetValue((r, slot), out int id)) return id;
            id = names.Count;
            Assert(id < 32768, "more than 32767 object ids");
            ids[(r, slot)] = id;
            names.Add($"{r.name} [{m.name}]");
            owners.Add(r);
            materials.Add(m);
            return id;
        }

        // The ids of the frame the camera sees now, bottom row first (as ReadPixels gives a frame); depth (optional): the
        // distance along the view axis of each pixel (0 for the sky). skip: one id left out (to see what lies under it).
        public int[] Render(Camera view, bool transparent, int[] into = null, int skip = -1, float[] depth = null)
        {
            Plane[] planes = GeometryUtility.CalculateFrustumPlanes(view);
            cmd.Clear();
            cmd.SetRenderTarget(target);
            cmd.ClearRenderTarget(true, true, Color.clear);
            cmd.SetViewProjectionMatrices(view.worldToCameraMatrix, view.projectionMatrix);
            foreach (Renderer r in Object.FindObjectsByType<Renderer>(FindObjectsInactive.Exclude))
            {
                if (!(r is MeshRenderer) || !r.enabled || r.forceRenderingOff) continue;
                if ((view.cullingMask & (1 << r.gameObject.layer)) == 0) continue;
                if (r.shadowCastingMode == ShadowCastingMode.ShadowsOnly) continue;
                if (!GeometryUtility.TestPlanesAABB(planes, r.bounds)) continue;
                if (!lodOf.TryGetValue(r, out LODGroup g)) lodOf[r] = g = r.GetComponentInParent<LODGroup>();
                if (g != null && g.enabled && !RenderProbe.LodShown(g, r, view)) continue;
                MeshFilter mf = r.GetComponent<MeshFilter>();
                Mesh mesh = mf != null ? mf.sharedMesh : null;
                if (mesh == null) continue;
                Material[] mats = r.sharedMaterials;
                bool batched = r.isPartOfStaticBatch;
                int first = batched ? ((MeshRenderer)r).subMeshStartIndex : 0;
                Matrix4x4 m = batched ? Matrix4x4.identity : r.localToWorldMatrix;
                for (int i = 0; i < mats.Length; i++)
                {
                    Material mat = mats[i];
                    if (mat == null) continue;
                    if (!transparent && mat.renderQueue >= 2450) continue;
                    int sub = first + (batched ? i : Mathf.Min(i, mesh.subMeshCount - 1));
                    if (sub >= mesh.subMeshCount) continue;
                    int id = Id(r, i, mat);
                    if (id == skip) continue;
                    block.SetVector(IdColor, new Vector4(((id & 31) * 8 + 4) / 255f, (((id >> 5) & 31) * 8 + 4) / 255f, (((id >> 10) & 31) * 8 + 4) / 255f, 1f));
                    cmd.DrawMesh(mesh, m, material, sub, 0, block);
                }
            }

            Graphics.ExecuteCommandBuffer(cmd);
            RenderTexture before = RenderTexture.active;
            RenderTexture.active = target;
            read.ReadPixels(new Rect(0, 0, width, height), 0, 0);
            read.Apply();
            RenderTexture.active = before;
            Color[] px = read.GetPixels();
            if (into == null || into.Length != px.Length) into = new int[px.Length];
            for (int p = 0; p < px.Length; p++)
            {
                Color c = px[p];
                bool sky = c.r == 0f && c.g == 0f && c.b == 0f;
                into[p] = sky ? 0 : ((int)(c.r * 255f + 0.5f) >> 3) | ((int)(c.g * 255f + 0.5f) >> 3) << 5 | ((int)(c.b * 255f + 0.5f) >> 3) << 10;
                if (depth != null) depth[p] = sky ? 0f : c.a;
            }

            return into;
        }

        // A false-colour picture of an id frame (to check it lies over the captured frame).
        public static void Save(int[] ids, int width, int height, string path)
        {
            var image = new Texture2D(width, height, TextureFormat.RGB24, false);
            var px = new Color32[ids.Length];
            for (int p = 0; p < ids.Length; p++)
            {
                uint h = (uint)ids[p] * 2654435761u;
                px[p] = ids[p] == 0 ? new Color32(0, 0, 0, 255) : new Color32((byte)(h >> 24), (byte)(h >> 16), (byte)(h >> 8), 255);
            }
            image.SetPixels32(px);
            image.Apply();
            System.IO.File.WriteAllBytes(path, image.EncodeToJPG(90));
            Object.Destroy(image);
        }
    }
}
