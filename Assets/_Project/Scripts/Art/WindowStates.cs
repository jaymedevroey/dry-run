using DryRun.Heist;
using UnityEngine;

namespace DryRun.Art
{
    // Batch 06: the basement window's annealed pane follows the lock of its link. Intact while nothing has forced it; Cut
    // (a round hole by the fastener) once the glass cutter has defeated it; Broken (shards in the putty, splinters on the
    // sill) once the crowbar has. A cut hole is visible damage: the lock reads WasForced, which a guard notices
    // (WorldState) at the pane itself (Lock.evidence).
    public sealed class WindowStates : MonoBehaviour
    {
        public enum State { Intact, Cut, Broken }

        public Lock glass;
        public GameObject intact, cut, broken, splinters;

        public State Shown { get; private set; } = (State)(-1);

        public State Current => glass == null || !glass.WasForced ? State.Intact : glass.LastTool == ToolId.GlassCutter ? State.Cut : State.Broken;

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
            if (cut != null) cut.SetActive(state == State.Cut);
            if (broken != null) broken.SetActive(state == State.Broken);
            if (splinters != null) splinters.SetActive(state == State.Broken);
        }
    }
}
