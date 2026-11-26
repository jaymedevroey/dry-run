using System.Collections.Generic;
using DryRun.Player;
using UnityEngine;

namespace DryRun.Heist
{
    // A place to hide: a locker, under a desk, behind the bins (GDD 13.7). The player is concealed while his feet are
    // inside `volume` (world space) and, for a Crouch spot, he is crouching. Sight then refuses every watcher except one
    // whose eye is within EscalationRules.HideExposure of `opening`, or one that is checking this spot.
    // A guard checks a spot only when his last known position of the player is within HideCheckReach of `opening`;
    // the police entry team checks every spot in each room it sweeps (police package, through Check).
    // Once a check has found the occupant the spot no longer conceals him, until he leaves it. Found, he is within
    // reach of whoever stands at the opening: the line from there counts as clear (Sight.ClearLine), so a searcher who
    // found him under a desk can grab him.
    // A spot lower than the crouching capsule (clearance > 0: under the office desk, under the consultation table) holds
    // the player in its own posture: interact from the opening while crouched and he crawls in, lies in the spot with
    // his body and eye under its clearance and cannot move; interact again and he crawls back out to the opening.
    public sealed class HidingSpot : MonoBehaviour, IInteractable
    {
        public enum Stance { Crouch, Stand }

        // Crouching capsule height (FirstPersonController.crouchHeight): a crouch spot lower than this needs the pose.
        public const float CrouchHeight = 1.1f;
        // How close to the opening the player must be to crawl in.
        public const float EnterReach = 1.2f;

        public Stance stance = Stance.Crouch;
        public Bounds volume;
        public Vector3 opening;         // world space: where a searcher stands to look in
        public string room;
        public float clearance;         // height of the space under its top; 0: entered on foot or crouching as usual

        public bool NeedsPose => clearance > 0f;

        // Where the player's feet rest in the pose: the middle of the volume, at the floor the opening stands on.
        public Vector3 Inside => new Vector3(volume.center.x, opening.y, volume.center.z);

        // The occupant has been found by a check and not left since.
        public bool Found => found;

        static readonly List<HidingSpot> all = new List<HidingSpot>();
        public static IReadOnlyList<HidingSpot> All => all;

        // Searchers checking this spot: seconds looked so far and the last frame they looked.
        readonly Dictionary<Transform, (float seconds, int frame)> checks = new Dictionary<Transform, (float, int)>();
        bool found;

        // A trigger over the volume is what the player aims at to crawl in (the Interactor ray takes triggers). Sight,
        // reach, noise and the bot ignore triggers, so it hides nothing and blocks nothing.
        void Awake()
        {
            if (!NeedsPose || GetComponent<Collider>() != null) return;
            var box = gameObject.AddComponent<BoxCollider>();
            box.isTrigger = true;
            box.center = transform.InverseTransformPoint(volume.center);
            box.size = volume.size;
        }

        void OnEnable() => all.Add(this);

        void OnDisable()
        {
            all.Remove(this);
            checks.Clear();
            found = false;
        }

        void Update()
        {
            if (!found) return;
            HeistState heist = HeistState.Instance;
            if (heist == null || heist.Player == null || !Occupied(heist.Player)) found = false;
        }

        // Feet inside the volume, whatever the stance.
        public bool Occupied(FirstPersonController player) =>
            player != null && volume.Contains(player.transform.position + Vector3.up * 0.05f);

        // True while the player is hidden in this spot.
        public bool Conceals(FirstPersonController player) =>
            !found && Occupied(player) && (stance == Stance.Stand || player.IsCrouching);

        // The spot that conceals the player, or null.
        public static HidingSpot Hiding(FirstPersonController player)
        {
            foreach (HidingSpot spot in all)
                if (spot.Conceals(player)) return spot;
            return null;
        }

        public string Prompt(FirstPersonController by) => CanEnter(by) ? "E: crawl in and hide" : null;

        public void Interact(FirstPersonController by)
        {
            if (CanEnter(by)) by.HideIn(this);
        }

        bool CanEnter(FirstPersonController by) =>
            NeedsPose && by != null && Session.Phase != LevelPhase.Planning && by.HiddenIn == null && !by.IsTraversing &&
            by.IsCrouching && Flat(by.transform.position, opening) <= EnterReach;

        // The spot whose check found the player and that he is still in, or null.
        public static HidingSpot FoundIn(FirstPersonController player)
        {
            foreach (HidingSpot spot in all)
                if (spot.found && spot.Occupied(player)) return spot;
            return null;
        }

        // An eye standing at the opening (on the flat): the one who looks in from there.
        public bool AtOpening(Vector3 eye) => Flat(eye, opening) <= EscalationRules.HideExposure;

        // An eye that can see into the spot: close to its opening, or the eye of a searcher checking it now.
        public bool ExposedTo(Vector3 eye)
        {
            if (Vector3.Distance(eye, opening) <= EscalationRules.HideExposure) return true;
            foreach (KeyValuePair<Transform, (float seconds, int frame)> check in checks)
                if (check.Key != null && check.Value.frame >= Time.frameCount - 1 && Flat(check.Key.position, eye) <= EscalationRules.HideExposure)
                    return true;
            return false;
        }

        // A searcher standing at `opening` (within HideExposure, on the flat) looks in for HideCheckSeconds: true when
        // it found the player, from then on every frame of the check. Call it every frame of the check; a searcher that
        // steps away or misses a frame starts again.
        public bool Check(Transform searcher, FirstPersonController player)
        {
            if (searcher == null) return false;
            if (Flat(searcher.position, opening) > EscalationRules.HideExposure)
            {
                checks.Remove(searcher);
                return false;
            }

            float seconds = 0f;
            int frame = Time.frameCount;
            if (checks.TryGetValue(searcher, out (float seconds, int frame) last) && last.frame >= frame - 1)
                seconds = last.frame == frame ? last.seconds : last.seconds + Time.deltaTime;
            checks[searcher] = (seconds, frame);
            if (seconds < EscalationRules.HideCheckSeconds || !Occupied(player)) return false;
            found = true;
            return true;
        }

        static float Flat(Vector3 a, Vector3 b)
        {
            a.y = b.y = 0f;
            return Vector3.Distance(a, b);
        }
    }
}
