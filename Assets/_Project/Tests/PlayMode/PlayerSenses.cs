using System.Collections.Generic;
using DryRun.Heist;
using DryRun.Player;
using UnityEngine;

namespace DryRun.Tests
{
    // M4.16 (#148): the one boundary between the prepared-run bot (PreparedPlayer) and the night. Every decision the
    // bot takes at night comes through here, from one of two sources:
    //   (a) Session.Intel as its own day visit left it: the rota's route, the checklist, the cameras' sweep ends;
    //   (b) what a player perceives at that moment: the guard's body in a clear line of sight (and the card on his
    //       belt), a camera whose head or lit beam footprint is in a clear line of sight (and so its current aim and
    //       the width of its lit cone), and the HUD (the awareness meter, the prompt under the crosshair, the siren,
    //       the beeping keypad, the take).
    // It never hands out the guard's position, route index or state while he is out of sight, a camera's phase, a
    // code or a lock state. The scene objects held here are used only to test a line of sight to them.
    public sealed class PlayerSenses
    {
        public const float SightRange = 20f;

        readonly Bot bot;
        readonly Guard guard;
        readonly Collider belt;
        readonly Interactor interactor;
        readonly Dictionary<string, SecurityCamera> cameras = new Dictionary<string, SecurityCamera>();

        public PlayerSenses(Bot bot)
        {
            this.bot = bot;
            interactor = bot.Player.GetComponent<Interactor>();
            GameObject found = GameObject.Find("Level/Security/Guard");
            guard = found != null ? found.GetComponent<Guard>() : null;
            Pickpocket card = guard != null ? guard.GetComponentInChildren<Pickpocket>() : null;
            belt = card != null ? card.GetComponent<Collider>() : null;
            foreach (SecurityCamera camera in Object.FindObjectsByType<SecurityCamera>(FindObjectsInactive.Exclude))
                cameras[camera.name] = camera;
        }

        Vector3 Eye => bot.Player.EyePosition;

        // ---- (a) What the day taught ----------------------------------------------------------------------------

        public static IntelRecord Record(string id) => Session.Intel.Get(id);

        // The rota's route (the night guard's record exists only once the rota was read).
        public static Vector3[] GuardRoute()
        {
            foreach (IntelRecord record in Session.Intel.OfKind(IntelKind.Guard))
                if (record.path != null && record.path.Length > 1) return record.path;
            return null;
        }

        // The checklist read by day: the keypad takes the code at night (GDD 13.3, 13.13 #13).
        public static bool KnowsAlarmCode()
        {
            foreach (IntelRecord record in Session.Intel.OfKind(IntelKind.Note))
                if (record.facts != null && record.facts.StartsWith("alarm code")) return true;
            return false;
        }

        // The card on the guard's belt, from the rota.
        public static bool KnowsBeltCard()
        {
            foreach (IntelRecord record in Session.Intel.OfKind(IntelKind.KeyCard))
                if (record.facts != null && record.facts.Contains("on a belt")) return true;
            return false;
        }

        // ---- (b) What a player perceives now ----------------------------------------------------------------------

        // The guard's body (chest or head) with nothing solid but glass in between, within sight range. A player looks
        // around; his torch announces him, so no view cone is applied.
        public bool SeesGuard(out Vector3 feet, out float yaw)
        {
            feet = Vector3.zero;
            yaw = 0f;
            if (guard == null || !guard.isActiveAndEnabled) return false;
            Vector3 chest = guard.transform.position + Vector3.up * 0.95f;
            if (Vector3.Distance(Eye, chest) > SightRange) return false;
            if (Physics.Linecast(Eye, chest, Sight.WatcherMask, QueryTriggerInteraction.Ignore) &&
                Physics.Linecast(Eye, guard.eye.position, Sight.WatcherMask, QueryTriggerInteraction.Ignore)) return false;
            feet = guard.transform.position;
            yaw = guard.transform.eulerAngles.y;
            return true;
        }

        // The card on his belt, to aim at: only while it is in a clear line of sight.
        public Collider BeltCard()
        {
            if (belt == null || !belt.gameObject.activeInHierarchy || !SeesGuard(out _, out _)) return null;
            Vector3 card = belt.bounds.center;
            return Physics.Linecast(Eye, card, Sight.WatcherMask, QueryTriggerInteraction.Ignore) ? null : belt;
        }

        // A camera's current aim (yaw), when its head or the footprint of its lit beam is in a clear line of sight
        // (GDD 4: the beam is the view cone). A dark camera (no power) shows nothing.
        public bool CameraAim(string name, out float yaw, out float pitch)
        {
            yaw = pitch = 0f;
            if (!cameras.TryGetValue(name, out SecurityCamera camera) || camera == null || !camera.isActiveAndEnabled) return false;
            if (HeistState.Instance != null && !HeistState.Instance.PowerOn) return false;
            Vector3 head = camera.head.position;
            bool seen = Vector3.Distance(Eye, head) <= SightRange &&
                        !Physics.Linecast(Eye, head, Sight.WatcherMask, QueryTriggerInteraction.Ignore);
            if (!seen && Physics.Raycast(head, camera.head.forward, out RaycastHit hit, camera.range, Sight.WatcherMask, QueryTriggerInteraction.Ignore))
            {
                Vector3 spot = hit.point + hit.normal * 0.05f;
                seen = Vector3.Distance(Eye, spot) <= SightRange &&
                       !Physics.Linecast(Eye, spot, Sight.WatcherMask, QueryTriggerInteraction.Ignore);
            }

            if (seen)
            {
                yaw = camera.head.eulerAngles.y;
                pitch = Mathf.DeltaAngle(0f, camera.head.eulerAngles.x);
            }
            return seen;
        }

        // The lit cone's width and reach, as the beam shows them (only once the camera has been seen).
        public bool CameraCone(string name, out Vector3 head, out float fov, out float range)
        {
            head = Vector3.zero;
            fov = range = 0f;
            if (!cameras.TryGetValue(name, out SecurityCamera camera) || camera == null || camera.beam == null) return false;
            head = camera.head.position;
            fov = camera.beam.spotAngle;
            range = camera.beam.range;
            return true;
        }

        // HUD
        public float Awareness => HeistState.Instance != null ? HeistState.Instance.Awareness : 0f;
        public string Prompt => interactor.Prompt;
        public int Take => HeistState.Instance != null ? HeistState.Instance.Loot : 0;
        public bool Siren => HeistState.Instance != null && HeistState.Instance.Current == HeistState.Phase.Alarm &&
                             HeistState.Instance.Kind == AlarmKind.Loud;
        public bool KeypadBeeping => AlarmPanel.Instance != null && AlarmPanel.Instance.EntryDelayRemaining > 0f;
        public float Load => Inventory.Of(bot.Player).Load;
        public int KeyLevel => Inventory.Of(bot.Player).KeyLevel;
    }
}