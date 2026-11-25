using System;
using DryRun.Player;
using UnityEngine;

namespace DryRun.Heist
{
    // Day people: customers browse, staff work their posts, the day guard stands at the door. M3.03.
    // Staff and guards who make the player out in a zone he may not be in call Recon.ReportSeen; customers never do.
    public sealed class Civilian : MonoBehaviour
    {
        public enum Role { Customer, Staff, Guard }

        [Serializable]
        public struct Stop
        {
            public Vector3 position;
            public float facing;     // yaw in degrees while standing here
            public float seconds;    // how long before moving on
        }

        public Role role;
        public Stop[] routine;       // walked in order, then from the start again
        public float fov = 100f;
        public float range = 9f;
    }

    public static class CivilianFactory
    {
        // A standing body with a Civilian on it. Root and body sit on the player layer so sight lines pass through
        // people the way they do through guards.
        public static Civilian Create(string name, Transform parent, Vector3 position, Civilian.Role role, Material material)
        {
            var root = new GameObject(name) { layer = PlayerFactory.PlayerLayer };
            root.transform.SetParent(parent, false);
            root.transform.position = position;

            GameObject body = GameObject.CreatePrimitive(PrimitiveType.Capsule);
            body.name = "Body";
            body.layer = PlayerFactory.PlayerLayer;
            body.transform.SetParent(root.transform, false);
            body.transform.localPosition = new Vector3(0f, 0.9f, 0f);
            body.transform.localScale = new Vector3(0.6f, 0.9f, 0.6f);
            if (material != null) body.GetComponent<Renderer>().sharedMaterial = material;

            var civilian = root.AddComponent<Civilian>();
            civilian.role = role;
            return civilian;
        }
    }
}
