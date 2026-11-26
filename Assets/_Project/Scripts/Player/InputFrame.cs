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

        // TDD 8e.6: everything a player does on a screen. A real mouse reaches UI Toolkit directly; a scripted source
        // sets these and UiInput turns them into pointer events.
        public bool pause;         // Esc this frame (keyboard and scripted)
        public string ui;          // scripted: activate the named element this frame (a left click at its centre)
        public Vector2 uiPoint;    // scripted: pointer in reference pixels (1920 x 1080, origin top-left)
        public int uiButton;       // scripted: 0 none, 1 left, 2 right, 3 middle click at uiPoint
        public Vector2 uiDrag;     // scripted: drag by this delta from uiPoint with uiButton held
        public float uiScroll;     // scripted: wheel at uiPoint, positive zooms in
    }

    public interface IInputSource
    {
        InputFrame Read();
    }

    // A scripted source that may operate the screens. A screen that freezes the player yields to every scripted source
    // except one with DrivesUi true (lesson 15, TDD 8e.6).
    public interface IUiInputSource : IInputSource
    {
        bool DrivesUi { get; }
    }

    public static class InputSources
    {
        // True for the keyboard and for a scripted source that drives the screens: a screen may stay open for it.
        public static bool CanOperateScreens(IInputSource source) =>
            source is KeyboardMouseInput || (source is IUiInputSource ui && ui.DrivesUi);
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
                // Esc pauses; the pause screen frees the cursor (UI_STYLE_GUIDE 6.7).
                frame.pause = keyboard.escapeKey.wasPressedThisFrame;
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
                else if (mouse.leftButton.wasPressedThisFrame && Time.frameCount > screenFreeUntil) SetCursorLocked(true);
            }

            return frame;
        }

        // A screen that wants the pointer calls this every frame it is open: the cursor is freed and a click no longer
        // locks it (the click belongs to the screen).
        public static void HoldCursorFree()
        {
            screenFreeUntil = Time.frameCount + 1;
            SetCursorLocked(false);
        }

        static int screenFreeUntil = -1;

        public static void SetCursorLocked(bool locked)
        {
            Cursor.lockState = locked ? CursorLockMode.Locked : CursorLockMode.None;
            Cursor.visible = !locked;
        }
    }
}