using DryRun.Heist;
using UnityEngine;

namespace DryRun.Gear
{
    // The batch 08 models the gear presenter shows in the world while the player works (GDD 8; docs/art-review/
    // Batch08_ToolsGear_UnityImport.md, "Not in the game yet"). The level builder's GearPass makes one prefab per model
    // (the imported hierarchy on its art materials) and wires them here, so a built player needs no path lookups.
    // Visual only: the prefabs carry no collider, no NavMesh data and no perception component.
    public sealed class GearKit : MonoBehaviour
    {
        public GameObject drill;      // SM_Tool_Drill_Mag_A, one LOD (its carriage and chuck move)
        public GameObject bitCase;    // SM_Tool_Drill_Bits_A
        public GameObject cutter;     // SM_Tool_GlassCutter_A, one LOD (its arm sweeps)
        public GameObject bagOpen;    // SM_Gear_Bag_Open (in-repo placeholder until batch 08b)
        public GameObject bagFull;    // SM_Gear_Bag_Full (in-repo placeholder until batch 08b)

        public GameObject lockPick;  // SM_Tool_LockPick_Set, the held view takes the pick and wrench out of the case
        public GameObject crowbar;   // SM_Tool_Crowbar_A, one LOD for the held view
        public GameObject arms;      // SK_Player_Arms_A with its ArmsRig (batch 11): the hands that hold the tools

        public GameObject HeldTool(ToolId tool) => tool switch
        {
            ToolId.LockPick => lockPick,
            ToolId.Crowbar => crowbar,
            ToolId.Drill => drill,
            ToolId.GlassCutter => cutter,
            _ => null,
        };

        public static GearKit Instance { get; private set; }

        void OnEnable() => Instance = this;

        void OnDisable()
        {
            if (Instance == this) Instance = null;
        }

        public bool Complete => drill != null && bitCase != null && cutter != null && bagOpen != null && bagFull != null;
    }
}
