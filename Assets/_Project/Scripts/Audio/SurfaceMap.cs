using System.Collections.Generic;
using DryRun.Player;
using UnityEngine;

namespace DryRun.Audio
{
    public enum Surface { Concrete, Tile, Vinyl, Paving, Metal }

    // M6.07: the floor surface under a pair of feet, from the material of the floor actually there (a downward ray),
    // never from the room's name. The key is the material's name with an "M_" prefix removed: the materials package
    // names every art material M_<key> (ART_BIBLE 8); the greybox materials are named <key> already.
    public static class SurfaceMap
    {
        public const Surface Default = Surface.Concrete;
        public const float ProbeUp = 0.4f;     // the ray starts this far above the feet (a step up, a ramp)
        public const float ProbeDown = 1.2f;   // and reaches this far below them

        static readonly Dictionary<string, Surface> byKey = new Dictionary<string, Surface>
        {
            { "FloorPublic", Surface.Tile },
            { "FloorStaff", Surface.Vinyl },
            { "FloorSecure", Surface.Vinyl },
            { "FloorBasement", Surface.Concrete },
            { "Pavement", Surface.Paving },
            { "Stairs", Surface.Metal },
            { "Traversal", Surface.Metal },
        };

        static readonly int Mask = Physics.DefaultRaycastLayers & ~(1 << PlayerFactory.PlayerLayer);

        public static Surface SurfaceAt(Vector3 feet)
        {
            if (!Physics.Raycast(feet + Vector3.up * ProbeUp, Vector3.down, out RaycastHit hit, ProbeUp + ProbeDown, Mask,
                    QueryTriggerInteraction.Ignore))
                return Default;
            return ForCollider(hit.collider);
        }

        public static Surface ForCollider(Collider collider)
        {
            if (collider == null) return Default;
            Renderer renderer = collider.GetComponent<Renderer>();
            if (renderer == null) renderer = collider.GetComponentInParent<Renderer>();
            return renderer != null ? ForKey(MaterialKey(renderer.sharedMaterial)) : Default;
        }

        public static Surface ForKey(string key) => key != null && byKey.TryGetValue(key, out Surface s) ? s : Default;

        public static string MaterialKey(Material material)
        {
            if (material == null) return null;
            string name = material.name;
            const string instance = " (Instance)";
            if (name.EndsWith(instance)) name = name.Substring(0, name.Length - instance.Length);
            return name.StartsWith("M_") ? name.Substring(2) : name;
        }

        public static string Name(Surface surface)
        {
            switch (surface)
            {
                case Surface.Tile: return "tile";
                case Surface.Vinyl: return "vinyl";
                case Surface.Paving: return "paving";
                case Surface.Metal: return "metal";
                default: return "concrete";
            }
        }
    }
}
