using UnityEngine;
using UnityEngine.InputSystem;

namespace DryRun.Player
{
    public struct InputFrame
    {
        public Vector2 move;
        public Vector2 look;
        public bool sprint;
        public bool crouch;
        public bool interact;      // pressed this frame
        public bool interactHeld;  // held down
        public int equip;          // 0: no change; 1..4: loadout slot
        public bool restart;
        public bool plan;          // end screen: back to the plan board
    }

    public interface IInputSource
    {
        InputFrame Read();
    }

    // Keys are read by physical position, so WASD is ZQSD on an AZERTY keyboard.
    public sealed class KeyboardMouseInput : IInputSource
    {
        public InputFrame Read()
        {
            var frame = new InputFrame();
            var keyboard = Keyboard.current;
            var mouse = Mouse.current;

            if (keyboard != null)
            {
                if (keyboard.escapeKey.wasPressedThisFrame) SetCursorLocked(false);
                frame.move = new Vector2(
                    (keyboard.dKey.isPressed ? 1f : 0f) - (keyboard.aKey.isPressed ? 1f : 0f),
                    (keyboard.wKey.isPressed ? 1f : 0f) - (keyboard.sKey.isPressed ? 1f : 0f));
                frame.sprint = keyboard.leftShiftKey.isPressed;
                frame.crouch = keyboard.leftCtrlKey.isPressed || keyboard.cKey.isPressed;
                frame.interact = keyboard.eKey.wasPressedThisFrame;
                frame.interactHeld = keyboard.eKey.isPressed;
                frame.equip = keyboard.digit1Key.wasPressedThisFrame ? 1 : keyboard.digit2Key.wasPressedThisFrame ? 2
                    : keyboard.digit3Key.wasPressedThisFrame ? 3 : keyboard.digit4Key.wasPressedThisFrame ? 4 : 0;
                frame.restart = keyboard.rKey.wasPressedThisFrame;
                frame.plan = keyboard.pKey.wasPressedThisFrame;
            }

            if (mouse != null)
            {
                if (Cursor.lockState == CursorLockMode.Locked) frame.look = mouse.delta.ReadValue();
                else if (mouse.leftButton.wasPressedThisFrame) SetCursorLocked(true);
            }

            return frame;
        }

        public static void SetCursorLocked(bool locked)
        {
            Cursor.lockState = locked ? CursorLockMode.Locked : CursorLockMode.None;
            Cursor.visible = !locked;
        }
    }
}
