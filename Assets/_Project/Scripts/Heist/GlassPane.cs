using System;
using System.Globalization;
using DryRun.Level;
using DryRun.Player;
using UnityEngine;

namespace DryRun.Heist
{
    // M4.10 (M4.11 smash-and-grab), GDD 8 and 13.3. A fixed laminated pane (L1: the two shop windows and the front door's
    // upper pane, batch 06). Only the crowbar gets through it: hold E for the crowbar's glazing seconds, then one 12 m
    // burst as it gives. A glass cutter cannot cut laminated glass: it scores one ply of several (Cuts). Halfway through
    // the hold the pane cracks (the white star of a blow on laminated glass, which stays), smashed its collider stops
    // blocking reach and Smashed fires (a GlassBreak sensor listens). Cracked and smashed are visible damage (the guards'
    // WorldState reads both). It is not a way in or out: the sill is too high to step over, and a door's pane gives no
    // reach to its thumb turn (batch 06 review, question 1).
    public sealed class GlassPane : MonoBehaviour, IHoldInteractable
    {
        public const float CrackAt = 0.5f;

        public Collider pane;
        // A door's own pane: aimed at without a tool that defeats glass, the door answers (open it, pick its lock).
        public Door door;
        // Annealed float glass (an old basement window) instead of laminated: the cutter cuts it too.
        public bool annealed;

        public bool Broken { get; private set; }
        public bool Cracked { get; private set; }

        public event Action<GlassPane> Smashed;

        Collider Body => pane != null ? pane : GetComponent<Collider>();

        // The glass rule shared by every pane and every glazing lock: the crowbar breaks any glass; the cutter cuts only
        // annealed glass. Laminated safety glass (P6B) refuses it.
        public static bool Cuts(ToolDef tool, bool annealed) =>
            tool != null && tool.glazingSeconds > 0f && (tool.id == ToolId.Crowbar || (annealed && tool.id == ToolId.GlassCutter));

        public string Prompt(FirstPersonController by)
        {
            if (door != null && Tool(by) == null) return door.Prompt(by);
            if (Broken || Session.Phase == LevelPhase.Day) return null;
            return annealed ? "Glass" : "Laminated glass";
        }

        public void Interact(FirstPersonController by)
        {
            if (door != null) door.Interact(by);
        }

        public bool CanHold(FirstPersonController by, out float seconds, out string prompt)
        {
            seconds = 0f;
            prompt = null;
            ToolDef tool = Tool(by);
            if (tool == null) return door != null && door.CanHold(by, out seconds, out prompt);
            seconds = tool.glazingSeconds;
            prompt = $"Hold E: {tool.name} ({seconds.ToString("0.#", CultureInfo.InvariantCulture)} s)";
            return true;
        }

        public void HoldTick(FirstPersonController by, float progress)
        {
            if (Tool(by) == null)
            {
                if (door != null) door.HoldTick(by, progress);
                return;
            }

            if (progress >= CrackAt) Cracked = true;
        }

        public void HoldComplete(FirstPersonController by)
        {
            ToolDef tool = Tool(by);
            if (tool == null)
            {
                if (door != null) door.HoldComplete(by);
                return;
            }

            Smash(tool.noiseRadius);
        }

        // A tool that defeats this glass, at night, once.
        ToolDef Tool(FirstPersonController by)
        {
            if (Broken || Session.Phase == LevelPhase.Day || by == null) return null;
            Inventory inventory = Inventory.Of(by);
            ToolDef tool = inventory != null ? inventory.Equipped : null;
            return Cuts(tool, annealed) ? tool : null;
        }

        void Smash(float noiseRadius)
        {
            Broken = true;
            Cracked = true;
            Collider body = Body;
            Vector3 centre = body != null ? body.bounds.center : transform.position;
            if (body != null) body.enabled = false;
            Noise.Emit(new NoiseEvent(centre, noiseRadius, NoiseSource.Glass, this, true));
            Smashed?.Invoke(this);
        }
    }
}
