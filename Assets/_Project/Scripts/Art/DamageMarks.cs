using DryRun.Heist;
using UnityEngine;

namespace DryRun.Art
{
    // M6.03, GDD 8 (visible damage). The hidden marks the art pass put on a forceable lock or a pane: a splintered
    // edge on a door, a cut or smashed hole in glass, drill scars on the safe. They show once the lock was forced
    // (Lock.WasForced: a tool that forces) or the pane is broken, and never for a pick, a card, a code or a hand.
    // In-repo placeholder art: alpha-tested quads with generated masks.
    public sealed class DamageMarks : MonoBehaviour
    {
        public Lock target;
        public GlassPane pane;
        public GameObject[] marks;

        public bool Shown { get; private set; }

        public bool Damaged => (target != null && target.WasForced) || (pane != null && pane.Broken);

        void Awake() => Show(Damaged);

        void LateUpdate()
        {
            bool damaged = Damaged;
            if (damaged != Shown) Show(damaged);
        }

        void Show(bool show)
        {
            Shown = show;
            if (marks == null) return;
            foreach (GameObject mark in marks)
                if (mark != null) mark.SetActive(show);
        }
    }
}