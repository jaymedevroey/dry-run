using System.Collections.Generic;
using DryRun.Player;
using UnityEngine;

namespace DryRun.Heist
{
    // M4 contract stub, owned by the guards package (M4.06). GDD 13.7.
    // A place to hide: a locker, under a desk, behind the bins. The player is concealed while his feet are inside
    // `volume` (world space) and, for a Crouch spot, he is crouching. Sight then refuses every watcher except one whose
    // eye is within EscalationRules.HideExposure of `opening`, or one that is checking this spot.
    // A guard checks a spot only when his last known position of the player is within HideCheckReach of `opening`;
    // the police entry team checks every spot in each room it sweeps (police package, through Check).
    public sealed class HidingSpot : MonoBehaviour
    {
        public enum Stance { Crouch, Stand }

        public Stance stance = Stance.Crouch;
        public Bounds volume;
        public Vector3 opening;         // world space: where a searcher stands to look in
        public string room;

        static readonly List<HidingSpot> all = new List<HidingSpot>();
        public static IReadOnlyList<HidingSpot> All => all;

        void OnEnable() => all.Add(this);
        void OnDisable() => all.Remove(this);

        // True while the player is hidden in this spot. The guards package implements it.
        public bool Conceals(FirstPersonController player) => false;

        // The spot that conceals the player, or null.
        public static HidingSpot Hiding(FirstPersonController player)
        {
            foreach (HidingSpot spot in all)
                if (spot.Conceals(player)) return spot;
            return null;
        }

        // A searcher standing at `opening` looks in for HideCheckSeconds: true when it found the player. While a
        // check runs, Sight lets that searcher see into the spot. The guards package implements it.
        public bool Check(Transform searcher, FirstPersonController player) => false;
    }
}
