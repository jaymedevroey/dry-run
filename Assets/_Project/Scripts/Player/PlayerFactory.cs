using DryRun.UI;
using UnityEngine;

namespace DryRun.Player
{
    public static class PlayerFactory
    {
        public const int PlayerLayer = 2;

        public static FirstPersonController Create(Vector3 position, float yaw)
        {
            // Built inactive so Awake runs after the references are wired up.
            var root = new GameObject("Player") { layer = PlayerLayer };
            root.SetActive(false);
            root.transform.SetPositionAndRotation(position, Quaternion.Euler(0f, yaw, 0f));

            var capsule = root.AddComponent<CharacterController>();
            capsule.height = 1.8f;
            capsule.radius = 0.3f;
            capsule.center = new Vector3(0f, 0.9f, 0f);
            capsule.stepOffset = 0.3f;
            capsule.slopeLimit = 46f;
            capsule.skinWidth = 0.03f;
            capsule.minMoveDistance = 0f;

            var pivot = new GameObject("CameraPivot") { layer = PlayerLayer, tag = "MainCamera" };
            pivot.transform.SetParent(root.transform, false);
            pivot.transform.localPosition = new Vector3(0f, 1.65f, 0f);

            var camera = pivot.AddComponent<Camera>();
            camera.nearClipPlane = 0.05f;
            camera.farClipPlane = 200f;
            camera.fieldOfView = 75f;
            camera.clearFlags = CameraClearFlags.SolidColor;
            camera.backgroundColor = new Color(0.62f, 0.68f, 0.74f);
            pivot.AddComponent<AudioListener>();

            var controller = root.AddComponent<FirstPersonController>();
            controller.cameraPivot = pivot.transform;
            root.AddComponent<Inventory>();
            root.AddComponent<Interactor>();
            root.AddComponent<Observer>();
            root.AddComponent<Hud>();
            root.AddComponent<LoadoutScreen>();
            root.AddComponent<PlanBoard>();
            PlayerParts.AddTo(root);
            root.SetActive(true);
            return controller;
        }
    }
}
