using System;
using DryRun.Level;
using DryRun.Player;
using UnityEngine;

namespace DryRun.Heist
{
    // The day visit. The player is a customer until someone sees him where customers do not go (GDD section 12).
    // Lives in the Day phase only.
    [DefaultExecutionOrder(-90)]
    public sealed class Recon : MonoBehaviour
    {
        public enum State { Visiting, Warned, Ejected, Left }

        public static Recon Instance { get; private set; }

        public float warnSeconds = 10f;

        public State Current { get; private set; }
        public float WarnTimer { get; private set; }
        public string LastWitness { get; private set; }
        public string EjectReason { get; private set; }   // null, EjectedForZone or EjectedForTheft
        public const string EjectedForZone = "zone";
        public const string EjectedForTheft = "theft";
        public bool Over => Current == State.Ejected || Current == State.Left;

        public event Action<State> Changed;

        FirstPersonController player;
        bool warnedBefore;

        void Awake() => Instance = this;

        void OnDestroy()
        {
            if (Instance == this) Instance = null;
        }

        public static ZoneAccess ZoneOf(Vector3 feet)
        {
            RoomVolume room = RoomVolume.At(feet);
            return room != null ? room.access : ZoneAccess.Public;
        }

        // Called by whatever watches (staff, the day guard, a camera) once it has made the player out.
        // Staff zone: one warning and warnSeconds to get back among the customers; seen there again, or too slow: out.
        // Secure zone: out at once.
        public void ReportSeen(ZoneAccess zone, string by)
        {
            if (Over || zone == ZoneAccess.Public || Admin.On) return;   // admin mode: the visit goes anywhere
            LastWitness = by;
            if (zone == ZoneAccess.Secure || (warnedBefore && Current == State.Visiting))
            {
                Eject(by, EjectedForZone);
                return;
            }

            if (Current == State.Warned) return;
            warnedBefore = true;
            WarnTimer = warnSeconds;
            Set(State.Warned);
        }

        // The player ends the visit himself.
        public void Leave()
        {
            if (!Over) Set(State.Left);
        }

        void Update()
        {
            if (Current != State.Warned) return;
            if (player == null) player = FindAnyObjectByType<FirstPersonController>();
            if (player != null && ZoneOf(player.transform.position) == ZoneAccess.Public)
            {
                Set(State.Visiting);
                return;
            }

            WarnTimer -= Time.deltaTime;
            if (WarnTimer <= 0f) Eject(LastWitness, EjectedForZone);
        }

        // Thrown out at once: the visit ends, intel is kept, heat +1 (GDD 12). Also called for a theft seen (13.9).
        public void Eject(string by, string reason)
        {
            if (Over || Admin.On) return;
            if (!string.IsNullOrEmpty(by)) LastWitness = by;
            EjectReason = reason;
            Session.AddHeat(1);
            Set(State.Ejected);
        }

        void Set(State next)
        {
            Current = next;
            Changed?.Invoke(next);
        }
    }
}
