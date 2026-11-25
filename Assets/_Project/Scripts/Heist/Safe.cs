using DryRun.Player;
using UnityEngine;

namespace DryRun.Heist
{
    // Needs a Lock (tier 3) on the same object. Opens with the code at once, or with the drill over time.
    // Its contents stay inactive until it opens.
    [RequireComponent(typeof(Lock))]
    public sealed class Safe : MonoBehaviour, IHoldInteractable
    {
        public GameObject[] contents;

        public bool IsOpen { get; private set; }

        Lock safeLock;
        float nextNoise;

        void Awake()
        {
            safeLock = GetComponent<Lock>();
            foreach (GameObject item in contents) item.SetActive(false);
        }

        public string Prompt(FirstPersonController by)
        {
            if (IsOpen) return null;
            return Inventory.Of(by).KnowsSafeCode ? "Enter the safe code" : "Safe (needs the code or a drill)";
        }

        public void Interact(FirstPersonController by)
        {
            if (!IsOpen && Inventory.Of(by).KnowsSafeCode) Open(false);
        }

        public bool CanHold(FirstPersonController by, out float seconds, out string prompt)
        {
            ToolDef tool = Inventory.Of(by).Equipped;
            seconds = IsOpen || Inventory.Of(by).KnowsSafeCode ? 0f : safeLock.SecondsWith(tool);
            prompt = seconds > 0f ? $"Hold E: {tool.name} ({seconds:0} s)" : null;
            return seconds > 0f;
        }

        public void HoldTick(FirstPersonController by, float progress)
        {
            ToolDef tool = Inventory.Of(by).Equipped;
            if (tool == null || !tool.continuousNoise || Time.time < nextNoise) return;
            nextNoise = Time.time + 0.5f;
            Noise.Emit(transform.position, tool.noiseRadius);
        }

        public void HoldComplete(FirstPersonController by) => Open(true);

        void Open(bool forced)
        {
            IsOpen = true;
            safeLock.Unlock(forced);
            foreach (GameObject item in contents) item.SetActive(true);
        }
    }
}
