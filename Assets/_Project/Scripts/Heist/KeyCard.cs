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

        public string Prompt(FirstPersonController by) => Session.Phase != LevelPhase.Day ? $"Take key card (level {level})" : null;

        public void Interact(FirstPersonController by)
        {
            if (Session.Phase == LevelPhase.Day) return;
            Inventory.Of(by).AddKeyCard(level);
            gameObject.SetActive(false);
        }
    }
}
