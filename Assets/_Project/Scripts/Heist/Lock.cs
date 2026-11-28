using System.Globalization;
using DryRun.Player;
using UnityEngine;

namespace DryRun.Heist
{
    // M4 contract: what last unlocked a lock. A forced-door sensor trips on Tool; Card, Code and Hand are valid openings.
    public enum LockOpener { None, Hand, Card, Tool, Code }

    // Sits on anything that can be locked: a door root, a hatch, a window, the safe.
    public sealed class Lock : MonoBehaviour
    {
        public int tier = 1;              // 1..3
        public int keyLevel;              // 0: no card opens it; N: a card of level >= N opens it at once
        public bool glazing;              // glass: cut or smashed, never picked
        public bool laminated;            // glazing of laminated safety glass: the cutter cannot cut it (GlassPane.Cuts)
        public Collider evidence;         // where its damage shows, when that is not the lock's own first collider (a pane)
        public bool startsLocked = true;
        public bool openByDay;            // unlocked while the shop is open (the front door)
        public bool checkedAtClosing;     // staff lock it again when the shop closes: unlatching it by day gains nothing

        // Mechanical locks are one-sided: keyed outside, a thumb turn inside. Card and code locks hold both ways.
        public bool oneSided;
        public Vector3 insidePoint;       // world space, mirrored across the lock from outsidePoint
        public Vector3 outsidePoint;

        public bool IsLocked { get; private set; }
        public bool WasForced { get; private set; }
        public LockOpener UnlockedBy { get; private set; }
        // The tool that last defeated it (meaningful when UnlockedBy is Tool): a cut pane and a smashed one look apart.
        public ToolId LastTool { get; private set; }

        public string LockedLabel => glazing ? "Locked (glazing)" : $"Locked (tier {tier})";

        // Stable across phases and scene loads: the path of the object under the level root.
        public string Id
        {
            get
            {
                if (id != null) return id;
                id = name;
                for (Transform t = transform.parent; t != null && t.parent != null; t = t.parent) id = t.name + "/" + id;
                return id;
            }
        }

        string id;

        void Awake()
        {
            bool openShop = openByDay && Session.Phase == LevelPhase.Day;
            bool leftOpen = Session.Phase == LevelPhase.Night && Session.Unlatched.Contains(Id);
            IsLocked = startsLocked && !openShop && !leftOpen;
            if (leftOpen) UnlockedBy = LockOpener.Hand;
        }

        public float SecondsWith(ToolDef tool)
        {
            if (tool == null || !IsLocked) return 0f;
            if (glazing) return GlassPane.Cuts(tool, !laminated) ? tool.glazingSeconds : 0f;
            return tool.SecondsFor(tier);
        }

        public bool OpensWithCard(int cardLevel) => keyLevel > 0 && cardLevel >= keyLevel;

        // From its inside a one-sided lock opens by hand: no tool, no time, no damage.
        public bool OpensFromInside(Vector3 position) =>
            oneSided && (position - insidePoint).sqrMagnitude < (position - outsidePoint).sqrMagnitude;

        // Forced means it leaves visible damage that security can notice.
        public void Unlock(bool forced) => Unlock(forced, forced ? LockOpener.Tool : LockOpener.Hand);

        public void Unlock(bool forced, LockOpener by)
        {
            IsLocked = false;
            WasForced |= forced;
            UnlockedBy = by;
        }

        // Back to a fresh locked lock: for tests and for a run restart that keeps the object.
        public void DefeatedWith(ToolDef tool)
        {
            Unlock(tool.forces, LockOpener.Tool);
            LastTool = tool.id;
        }

        public void Relock()
        {
            IsLocked = true;
            WasForced = false;
            UnlockedBy = LockOpener.None;
        }
    }

    // The timed part of defeating a lock with the equipped tool, shared by everything that can be locked.
    // Continuous noise is paced by an accumulator fed by the calls, so it never depends on the global clock.
    public sealed class LockHold
    {
        public const float NoiseInterval = 0.5f;

        float accumulator;
        float lastProgress = 1f;

        public static bool CanHold(Lock target, FirstPersonController by, out float seconds, out string prompt)
        {
            // By day the player is a customer: no tool use.
            ToolDef tool = Session.Phase != LevelPhase.Day ? Inventory.Of(by).Equipped : null;
            seconds = target != null ? target.SecondsWith(tool) : 0f;
            prompt = seconds > 0f ? $"Hold E: {tool.name} ({seconds.ToString("0.#", CultureInfo.InvariantCulture)} s)" : null;
            return seconds > 0f;
        }

        public void Tick(Lock target, Vector3 at, FirstPersonController by, float progress, float deltaTime)
        {
            ToolDef tool = Inventory.Of(by).Equipped;
            if (tool == null || target == null || target.SecondsWith(tool) <= 0f || !tool.continuousNoise) return;

            // A new hold starts again from the beginning: the first sound comes the moment the work starts.
            if (progress < lastProgress) accumulator = NoiseInterval;
            lastProgress = progress;

            accumulator += deltaTime;
            while (accumulator >= NoiseInterval)
            {
                accumulator -= NoiseInterval;
                Noise.Emit(new NoiseEvent(at, tool.noiseRadius, NoiseSource.Tool, Inventory.Of(by), true));
            }
        }

        // Returns false when the equipped tool cannot defeat the lock any more (swapped away mid-hold).
        public bool Complete(Lock target, Vector3 at, FirstPersonController by)
        {
            ToolDef tool = Inventory.Of(by).Equipped;
            accumulator = 0f;
            lastProgress = 1f;
            if (target == null || target.SecondsWith(tool) <= 0f) return false;

            target.DefeatedWith(tool);
            if (!tool.continuousNoise) Noise.Emit(new NoiseEvent(at, tool.noiseRadius, NoiseSource.Tool, Inventory.Of(by), true));
            return true;
        }
    }
}
