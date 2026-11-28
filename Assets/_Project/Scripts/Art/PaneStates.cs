using DryRun.Heist;
using UnityEngine;

namespace DryRun.Art
{
    // Batch 06: the state parts of a laminated pane follow its GlassPane. Intact until the crowbar's hold passes its
    // halfway point, Cracked from then on, Broken once smashed (metrics.json integration of the shop windows and the
    // front door's upper pane).
    public sealed class PaneStates : MonoBehaviour
    {
        public enum State { Intact, Cracked, Broken }

        public GlassPane pane;
        public GameObject intact, cracked, broken;

        public State Shown { get; private set; } = (State)(-1);

        public State Current => pane == null ? State.Intact : pane.Broken ? State.Broken : pane.Cracked ? State.Cracked : State.Intact;

        void Awake() => Show(Current);

        void LateUpdate()
        {
            State state = Current;
            if (state != Shown) Show(state);
        }

        void Show(State state)
        {
            Shown = state;
            if (intact != null) intact.SetActive(state == State.Intact);
            if (cracked != null) cracked.SetActive(state == State.Cracked);
            if (broken != null) broken.SetActive(state == State.Broken);
        }
    }
}
