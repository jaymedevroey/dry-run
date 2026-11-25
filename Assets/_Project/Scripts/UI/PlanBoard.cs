using UnityEngine;

namespace DryRun.UI
{
    // The plan board: a blueprint drawn from Session.Intel and nothing else, on which the player picks an entry, a
    // getaway spot and a loadout within PlanRules.Budget, and draws a route. On the player; opens itself when the
    // scene loads in the Planning phase. "Start" stores Session.Plan and calls Session.Load(LevelPhase.Night);
    // "Scout again" calls Session.Load(LevelPhase.Day). M3.05, M3.07.
    public sealed class PlanBoard : MonoBehaviour
    {
        public bool IsOpen { get; private set; }
    }
}
