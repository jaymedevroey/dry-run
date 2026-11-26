using DryRun.Level;
using DryRun.Player;
using UnityEngine;

namespace DryRun.Heist
{
    public sealed class KeyCard : MonoBehaviour, IInteractable
    {
        public int level = 1;
        public bool noticedAtClosing = true;   // M4 contract: a spare card staff collect at closing (GDD 13.9)

        // M4 contract. Stable across phases and scene loads: the path of the object under the level root, as Lock.Id.
        public string Id
        {
            get
            {
                if (id != null) return id;
                id = name;
                for (Transform t = transform.parent; t != null && t.parent != null; t = t.parent) id = t.name + "/" + id;
                return id;
            }
        }

        string id;

        // Night: picked up. Day (GDD 13.9): a spare card in a staff or secure zone can be taken during the visit.
        public string Prompt(FirstPersonController by)
        {
            if (Session.Phase == LevelPhase.Night) return $"Take key card (level {level})";
            if (Session.Phase != LevelPhase.Day || !CanTakeByDay) return null;
            return "Take key card";
        }

        public void Interact(FirstPersonController by)
        {
            if (Session.Phase == LevelPhase.Night)
            {
                Inventory.Of(by).AddKeyCard(level);
                gameObject.SetActive(false);
                return;
            }

            if (Session.Phase != LevelPhase.Day || !CanTakeByDay) return;
            string witness = Witness();
            if (witness != null)
            {
                Recon.Instance.Eject(witness, Recon.EjectedForTheft);
                return;
            }

            Session.DayCards.Add(Id);
            gameObject.SetActive(false);
        }

        bool CanTakeByDay => Recon.Instance != null && !Recon.Instance.Over && Recon.ZoneOf(transform.position) != ZoneAccess.Public;

        // Whoever reports has the player in view right now: staff, the day guard (customers never report), or a live
        // camera that has started to make him out.
        static string Witness()
        {
            foreach (Civilian person in FindObjectsByType<Civilian>(FindObjectsInactive.Exclude))
                if (person.role != Civilian.Role.Customer && person.InView) return person.name;
            foreach (SecurityCamera camera in FindObjectsByType<SecurityCamera>(FindObjectsInactive.Exclude))
                if (camera.Meter > 0f) return camera.name;
            return null;
        }
    }
}
