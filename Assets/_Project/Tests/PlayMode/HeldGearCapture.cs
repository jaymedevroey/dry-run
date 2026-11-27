using System.Collections;
using System.IO;
using System.Text;
using DryRun.Gear;
using DryRun.Heist;
using DryRun.Level;
using DryRun.Player;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace DryRun.Tests
{
    // Capture tool for the held view, not a check: the player's own view at 1920 x 1080 (the world camera with its stack)
    // for each tool at rest and mid-switch by night at the back door and at the safe and by day in the showroom, and in
    // use at 0, 50 and 100 % (pick and crowbar at the back door, drill at the safe, cutter at the basement window). Writes
    // Builds/Snapshots/held/*.png and held-capture.txt: per image the share of the screen the held tool covers, its box,
    // whether it touches the crosshair, the prompt or the slot strip, and its nearest point to the eye. The HUD is UI
    // Toolkit and is not in a camera render: the text file checks its zones instead.
    //   Unity -runTests -testPlatform PlayMode -testFilter DryRun.Tests.HeldGearCapture
    [Explicit("Capture tool: run on its own with -testFilter DryRun.Tests.HeldGearCapture")]
    public class HeldGearCapture
    {
        const int Width = 1920, Height = 1080;
        static readonly ToolId[] Tools = { ToolId.LockPick, ToolId.Crowbar, ToolId.Drill, ToolId.GlassCutter };
        static readonly Vector3 WellStand = new Vector3(7f, 0.02f, 14.6f);
        const string GrateHandle = "Level/Traversals/Basement Window/Well Grate/Pivot/Leaf";

        string folder;
        readonly StringBuilder log = new StringBuilder();
        Bot bot;
        Inventory inventory;
        Interactor interactor;
        HeldGearView view;
        GearPresenter gear;

        [UnityTest, Timeout(3600000)]
        public IEnumerator Capture()
        {
            folder = Path.GetFullPath("Builds/Snapshots/held");
            Directory.CreateDirectory(folder);
            Time.captureFramerate = 50;
            HeldGearView.Off = false;
            GearPresenter.Off = false;
            log.AppendLine("image | covered % | box x0,y0-x1,y1 (px, top-left) | crosshair | prompt | slots | nearest m | tool in hands | raised | work | progress");

            yield return Load(LevelPhase.Night);
            Door back = GameObject.Find("Level/Doors/Back Door").GetComponent<Door>();
            HeldGearView.DoorPoints(back, back.Lock.outsidePoint + Vector3.up * 1.6f, out Vector3 keyway, out Vector3 gap, out Vector3 normal);
            foreach (ToolId tool in Tools)
            {
                Stand(keyway + normal * 0.85f, -normal);
                bot.LookAt(keyway + Vector3.up * 0.25f);
                yield return RestAndSwitch(tool, "night-backdoor");
            }

            // Right against the door, looking at it: the tool goes down out of the way.
            foreach (ToolId tool in Tools)
            {
                inventory.SetLoadout(new[] { tool });
                Stand(keyway + normal * 0.32f, -normal);
                bot.LookAt(keyway + Vector3.up * 0.62f);
                for (int i = 0; i < 40; i++) yield return null;
                Shot($"night-backdoor-{tool}-wall");
            }

            yield return Use(ToolId.LockPick, "night-backdoor", () => { Stand(keyway + normal * 0.45f, -normal); bot.LookAt(keyway); });
            yield return Load(LevelPhase.Night);
            // Aimed at the leaf by the lock (the gap itself is the frame's): the chisel goes to the gap.
            yield return Use(ToolId.Crowbar, "night-backdoor", () => { Stand(gap + normal * 0.45f, -normal); bot.LookAt(keyway); });

            Safe safe = Object.FindAnyObjectByType<Safe>();
            Mount scar = GearMounts.DrillPoint(safe, safe.transform.position + Vector3.left * 3f);
            foreach (ToolId tool in Tools)
            {
                Stand(scar.Point + scar.Normal * 1.0f, -scar.Normal);
                bot.LookAt(scar.Point + Vector3.up * 0.2f);
                yield return RestAndSwitch(tool, "night-safe");
            }

            yield return Use(ToolId.Drill, "night-safe", () => { Stand(scar.Point + scar.Normal * 1.0f, -scar.Normal); bot.LookAt(scar.Point); });
            Collider handle = GameObject.Find(GrateHandle).GetComponent<Collider>();
            yield return Use(ToolId.GlassCutter, "night-window", () => { bot.Player.Teleport(WellStand, 180f); bot.LookAt(handle.bounds.center); },
                () => { if (gear.CutterShown) bot.LookAt(Vector3.Lerp(handle.ClosestPoint(gear.CutMount.Point), handle.bounds.center, 0.15f)); });

            yield return Load(LevelPhase.Day);
            foreach (ToolId tool in Tools)
            {
                Stand(new Vector3(4.5f, 0f, 2.6f), Vector3.forward);
                bot.Player.SetLook(10f, 12f);
                yield return RestAndSwitch(tool, "day-showroom");
            }

            File.WriteAllText(Path.Combine(folder, "held-capture.txt"), log.ToString());
            Debug.Log("[DryRun] Held gear capture: " + folder + "\n" + log);
            Time.captureFramerate = 0;
        }

        IEnumerator Load(LevelPhase phase)
        {
            Session.Begin(phase);
            SceneManager.LoadScene("Jeweller");
            yield return null;
            yield return null;
            bot = new Bot(GameObject.Find("Player").GetComponent<FirstPersonController>());
            inventory = bot.Player.GetComponent<Inventory>();
            interactor = bot.Player.GetComponent<Interactor>();
            view = HeldGearView.Of(bot.Player);
            gear = GearPresenter.Of(bot.Player);
            GameObject security = GameObject.Find("Level/Security");
            if (security != null) security.SetActive(false);
            for (int i = 0; i < 200; i++) yield return null;   // the eye adaptation settles
        }

        void Stand(Vector3 at, Vector3 facing)
        {
            Assert.IsTrue(Physics.Raycast(at + Vector3.up * 0.8f, Vector3.down, out RaycastHit floor, 4f, ~(1 << PlayerFactory.PlayerLayer), QueryTriggerInteraction.Ignore), $"No floor at {at}");
            at.y = floor.point.y + 0.02f;
            bot.Player.Teleport(at, Mathf.Atan2(facing.x, facing.z) * Mathf.Rad2Deg);
        }

        static ToolId Partner(ToolId tool) => tool == ToolId.LockPick ? ToolId.GlassCutter : ToolId.LockPick;

        IEnumerator RestAndSwitch(ToolId tool, string place)
        {
            inventory.SetLoadout(new[] { tool, Partner(tool) });
            for (int i = 0; i < 40; i++) yield return null;
            Shot($"{place}-{tool}-rest");
            Reference($"{place}-{tool}-rest");
            bot.Input.frame.equip = 2;
            for (int i = 0; i < 3; i++) yield return null;   // a quarter of the way down
            Shot($"{place}-{tool}-switch");
            for (int i = 0; i < 30; i++) yield return null;
        }

        IEnumerator Use(ToolId tool, string place, System.Action stand, System.Action frame = null)
        {
            inventory.SetLoadout(new[] { tool });
            stand();
            for (int i = 0; i < 40; i++) yield return null;
            Shot($"{place}-{tool}-use000-before");
            bot.Input.frame.interactHeld = true;
            yield return null;
            yield return null;
            if (!interactor.IsHolding) Debug.LogWarning($"[DryRun] Held gear capture: no hold for {tool} at {place} (current {interactor.Current})");
            frame?.Invoke();
            for (int i = 0; i < 12; i++) yield return null;   // the tool has reached the work (0.22 s)
            if (!interactor.IsHolding) Debug.LogWarning($"[DryRun] Held gear capture: hold lost for {tool} at {place}");
            Shot($"{place}-{tool}-use000");
            while (interactor.IsHolding && interactor.HoldProgress < 0.5f) yield return null;
            Shot($"{place}-{tool}-use050");
            float last = 0f;
            while (interactor.IsHolding && interactor.HoldProgress >= last && interactor.HoldProgress < 0.995f)
            {
                last = interactor.HoldProgress;
                Component c = interactor.Current as Component;
                Lock l = c != null ? c.GetComponentInParent<Lock>() : null;
                float seconds = l != null ? l.SecondsWith(inventory.Equipped) : 8f;
                if (seconds > 0f && interactor.HoldProgress + 1.5f * Time.deltaTime / seconds >= 1f) break;
                yield return null;
            }

            Shot($"{place}-{tool}-use100");
            bot.Input.frame.interactHeld = false;
            for (int i = 0; i < 30; i++) yield return null;
            Shot($"{place}-{tool}-use-after");
        }

        void Shot(string name)
        {
            Camera cam = bot.Player.cameraPivot.GetComponent<Camera>();
            Color32[] picture = Render(cam);
            var image = new Texture2D(Width, Height, TextureFormat.RGBA32, false);
            image.SetPixels32(picture);
            image.Apply(false);
            File.WriteAllBytes(Path.Combine(folder, name + ".png"), image.EncodeToPNG());
            Object.Destroy(image);
            log.AppendLine(System.FormattableString.Invariant($"{name} | {Measure(cam)}") + System.FormattableString.Invariant($" | {view.InHands?.ToString() ?? "none"} | {view.Raised:0.00} | {view.Work:0.00} | {(interactor.IsHolding ? interactor.HoldProgress : 0f):0.000} | world drill {gear.DrillShown} cutter {gear.CutterShown}"));
        }

        // The lighting reference: a copy of the held tool where it is, drawn by the world camera as an ordinary world object
        // (every light, its shadows, the probes), at the view camera's field of view, the held one hidden. The held tool
        // should read the same, without the shadows.
        void Reference(string name)
        {
            Transform shown = view.InHands.HasValue && view.Rig != null ? view.Rig.Find("Held " + view.InHands.Value) : null;
            if (shown == null) return;
            Camera cam = bot.Player.cameraPivot.GetComponent<Camera>();
            GameObject copy = Object.Instantiate(shown.gameObject);
            copy.transform.SetPositionAndRotation(shown.position, shown.rotation);
            copy.transform.localScale = shown.lossyScale;
            foreach (Transform t in copy.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = 0;
            foreach (Renderer r in copy.GetComponentsInChildren<Renderer>(true))
            {
                r.forceRenderingOff = false;
                r.renderingLayerMask = 1;
                r.receiveShadows = true;
            }

            shown.gameObject.SetActive(false);
            float fov = cam.fieldOfView, near = cam.nearClipPlane;
            cam.fieldOfView = view.ViewCamera.fieldOfView;
            cam.nearClipPlane = 0.02f;
            Color32[] picture = Render(cam);
            cam.fieldOfView = fov;
            cam.nearClipPlane = near;
            shown.gameObject.SetActive(true);
            Object.DestroyImmediate(copy);
            var image = new Texture2D(Width, Height, TextureFormat.RGBA32, false);
            image.SetPixels32(picture);
            image.Apply(false);
            File.WriteAllBytes(Path.Combine(folder, name + "-worldref.png"), image.EncodeToPNG());
            Object.Destroy(image);
        }

        static Vector3[] Corners(Bounds b)
        {
            var c = new Vector3[8];
            for (int k = 0; k < 8; k++) c[k] = b.center + Vector3.Scale(b.extents, new Vector3((k & 1) == 0 ? -1 : 1, (k & 2) == 0 ? -1 : 1, (k & 4) == 0 ? -1 : 1));
            return c;
        }

        static Color32[] Render(Camera cam)
        {
            var target = new RenderTexture(Width, Height, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            RenderTexture previous = cam.targetTexture, active = RenderTexture.active;
            cam.targetTexture = target;
            cam.Render();
            cam.targetTexture = previous;
            RenderTexture.active = target;
            var read = new Texture2D(Width, Height, TextureFormat.RGBA32, false);
            read.ReadPixels(new Rect(0, 0, Width, Height), 0, 0);
            read.Apply(false);
            RenderTexture.active = active;
            Color32[] pixels = read.GetPixels32();
            Object.Destroy(read);
            target.Release();
            Object.Destroy(target);
            return pixels;
        }

        // The held tool's pixels: the stack rendered over a flat background with and without the tool drawn.
        string Measure(Camera cam)
        {
            Transform shown = view.InHands.HasValue && view.Rig != null ? view.Rig.Find("Held " + view.InHands.Value) : null;
            if (shown == null) return "0.00 | - | no | no | no | -";
            int mask = cam.cullingMask;
            CameraClearFlags flags = cam.clearFlags;
            Color background = cam.backgroundColor;
            cam.cullingMask = 0;
            cam.clearFlags = CameraClearFlags.SolidColor;
            cam.backgroundColor = new Color(1f, 0f, 1f);
            Color32[] with = Render(cam);
            shown.gameObject.SetActive(false);
            Color32[] without = Render(cam);
            shown.gameObject.SetActive(true);
            cam.cullingMask = mask;
            cam.clearFlags = flags;
            cam.backgroundColor = background;

            int count = 0, x0 = Width, y0 = Height, x1 = -1, y1 = -1;
            bool crosshair = false, prompt = false, slots = false;
            for (int i = 0; i < with.Length; i++)
            {
                Color32 a = with[i], b = without[i];
                if (Mathf.Abs(a.r - b.r) + Mathf.Abs(a.g - b.g) + Mathf.Abs(a.b - b.b) < 12) continue;
                count++;
                int x = i % Width, y = Height - 1 - i / Width;
                x0 = Mathf.Min(x0, x); x1 = Mathf.Max(x1, x); y0 = Mathf.Min(y0, y); y1 = Mathf.Max(y1, y);
                if ((x - 960) * (x - 960) + (y - 540) * (y - 540) <= 24 * 24) crosshair = true;
                if (x >= 700 && x <= 1220 && y >= 560 && y <= 665) prompt = true;
                if (x >= 620 && x <= 1300 && y >= 958 && y <= 1010) slots = true;   // four 160 px cells, 8 px gaps, centred at y 984
            }

            // Nearest vertex to the eye inside the view (the near plane is at 0.02 m); a mesh that is not readable counts
            // its box corners instead.
            float nearest = float.MaxValue;
            Camera viewCam = view.ViewCamera;
            foreach (MeshFilter f in shown.GetComponentsInChildren<MeshFilter>())
            {
                if (f.sharedMesh == null || !f.GetComponent<Renderer>().enabled) continue;
                Vector3[] points = f.sharedMesh.isReadable ? f.sharedMesh.vertices : Corners(f.sharedMesh.bounds);
                foreach (Vector3 p in points)
                {
                    Vector3 v = viewCam.WorldToViewportPoint(f.transform.TransformPoint(p));
                    if (v.x < 0f || v.x > 1f || v.y < 0f || v.y > 1f) continue;
                    nearest = Mathf.Min(nearest, v.z);
                }
            }

            if (nearest == float.MaxValue) nearest = -1f;
            string box = count > 0 ? $"{x0},{y0}-{x1},{y1}" : "-";
            return System.FormattableString.Invariant($"{100f * count / (Width * Height):0.00} | {box} | {(crosshair ? "YES" : "no")} | {(prompt ? "YES" : "no")} | {(slots ? "YES" : "no")} | {nearest:0.000}");
        }
    }
}
