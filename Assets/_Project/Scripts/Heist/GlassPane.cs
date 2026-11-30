using System;
using System.Globalization;
using DryRun.Player;
using UnityEngine;

namespace DryRun.Heist
{
    // M4.10 (M4.11 smash-and-grab), GDD 8 and 13.3. A fixed laminated pane (L1: the two shop windows). Only the
    // crowbar gets through it: hold E for the crowbar's glazing seconds, then one 12 m burst as it gives. A glass cutter
    // cannot cut laminated glass. Smashed, its collider stops blocking reach and Smashed fires (a GlassBreak sensor
    // listens). The hole is visible damage (the guards' WorldState reads Broken). It is not a way in or out: the sill is
    // too high to step over.
    public sealed class GlassPane : MonoBehaviour, IHoldInteractable
    {
        public Collider pane;
        // M6-L1: the art's glass in front of this pane (wired by the L1 art import); hidden when the pane is smashed, so the
        // hole is seen in the art as well.
        public Renderer[] art = new Renderer[0];

        public bool Broken { get; private set; }

        public event Action<GlassPane> Smashed;

        Collider Body => pane != null ? pane : GetComponent<Collider>();

        public string Prompt(FirstPersonController by)
        {
            if (Broken || Session.Phase == LevelPhase.Day) return null;
            return "Laminated glass";
        }

        public void Interact(FirstPersonController by) { }

        public bool CanHold(FirstPersonController by, out float seconds, out string prompt)
        {
            seconds = 0f;
            prompt = null;
            ToolDef tool = Tool(by);
            if (tool == null) return false;
            seconds = tool.glazingSeconds;
            prompt = $"Hold E: {tool.name} ({seconds.ToString("0.#", CultureInfo.InvariantCulture)} s)";
            return true;
        }

        public void HoldTick(FirstPersonController by, float progress) { }

        public void HoldComplete(FirstPersonController by)
        {
            ToolDef tool = Tool(by);
            if (tool == null) return;
            Smash(tool.noiseRadius);
        }

        // Only the crowbar breaks laminated glazing, only at night, and only once.
        ToolDef Tool(FirstPersonController by)
        {
            if (Broken || Session.Phase == LevelPhase.Day || by == null) return null;
            Inventory inventory = Inventory.Of(by);
            ToolDef tool = inventory != null ? inventory.Equipped : null;
            return tool != null && tool.id == ToolId.Crowbar && tool.glazingSeconds > 0f ? tool : null;
        }

        void Smash(float noiseRadius)
        {
            Broken = true;
            Collider body = Body;
            Vector3 centre = body != null ? body.bounds.center : transform.position;
            if (body != null) body.enabled = false;
            if (art != null)
                foreach (Renderer r in art)
                    if (r != null) r.enabled = false;
            Noise.Emit(new NoiseEvent(centre, noiseRadius, NoiseSource.Glass, this, true));
            Smashed?.Invoke(this);
        }
    }
}
