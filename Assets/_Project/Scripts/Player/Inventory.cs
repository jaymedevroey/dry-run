using System.Collections.Generic;
using DryRun.Heist;
using UnityEngine;

namespace DryRun.Player
{
    // What the player carries: tools within the slot budget, key cards, knowledge and load.
    public sealed class Inventory : MonoBehaviour
    {
        readonly List<ToolDef> loadout = new List<ToolDef>();

        public IReadOnlyList<ToolDef> Loadout => loadout;
        public ToolDef Equipped { get; private set; }
        public int KeyLevel { get; private set; }
        public bool KnowsSafeCode { get; set; }
        public bool KnowsAlarmCode { get; set; }   // M4 contract: the keypad disarms the panel
        public float Load { get; private set; }

        public float SpeedMultiplier => Mathf.Max(0.4f, 1f - 0.12f * Load);
        public float StrideNoiseBonus => 1.5f * Load;

        public static Inventory Of(FirstPersonController by) => by.GetComponent<Inventory>();

        public static int SlotsUsed(IEnumerable<ToolId> ids)
        {
            int slots = 0;
            foreach (ToolId id in ids) slots += ToolCatalog.Get(id).slots;
            return slots;
        }

        // Rejects a loadout over the slot budget and leaves the current one untouched.
        public bool SetLoadout(IEnumerable<ToolId> ids)
        {
            var picked = new List<ToolId>(ids);
            if (SlotsUsed(picked) > ToolCatalog.SlotBudget) return false;
            loadout.Clear();
            foreach (ToolId id in picked) loadout.Add(ToolCatalog.Get(id));
            Equipped = loadout.Count > 0 ? loadout[0] : null;
            return true;
        }

        // Slot numbers start at 1; 0 or an empty slot puts the tool away.
        public void Equip(int slot) => Equipped = slot >= 1 && slot <= loadout.Count ? loadout[slot - 1] : null;

        // Pressing the slot of the equipped tool puts it away.
        public void ToggleEquip(int slot)
        {
            if (slot >= 1 && slot <= loadout.Count && Equipped == loadout[slot - 1]) Equipped = null;
            else Equip(slot);
        }

        public void AddKeyCard(int level) => KeyLevel = Mathf.Max(KeyLevel, level);

        public void AddLoad(float amount) => Load += amount;
    }
}
