using System.Collections;
using DryRun.Level;
using DryRun.Player;
using DryRun.UI;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.AI;

namespace DryRun.Tests
{
    // TDD 8e.6: a scripted source. With drivesUi it operates the screens (they stay open for it); without, every screen
    // that freezes the player yields to it at once (lesson 15), which is what every existing test relies on.
    public sealed class ScriptedInput : IUiInputSource
    {
        public InputFrame frame;
        public bool drivesUi;

        public bool DrivesUi => drivesUi;

        public InputFrame Read()
        {
            InputFrame result = frame;
            frame.interact = false;
            frame.restart = false;
            frame.plan = false;
            frame.equip = 0;
            frame.pause = false;
            frame.ui = null;
            frame.uiButton = 0;
            frame.uiDrag = Vector2.zero;
            frame.uiScroll = 0f;
            return result;
        }
    }

    // Plays the game through the same input the keyboard feeds: it steers, walks and presses interact.
    public sealed class Bot
    {
        public readonly FirstPersonController Player;
        public readonly ScriptedInput Input = new ScriptedInput();
        public int Frames;
        public int AirborneFrames;

        readonly Interactor interactor;
        const int Mask = ~(1 << PlayerFactory.PlayerLayer);

        public Bot(FirstPersonController player, bool drivesUi = false)
        {
            Player = player;
            Input.drivesUi = drivesUi;
            Player.InputSource = Input;
            interactor = player.GetComponent<Interactor>();
        }

        // ---- screens (TDD 8e.6): through InputFrame and UiInput, as a player's mouse would ----

        // Clicks the named element at its centre; fails the test when UiInput refuses it.
        public IEnumerator Click(string name)
        {
            int before = UiInput.Requests;
            Input.frame.ui = name;
            yield return null;
            yield return null;
            Assert.Greater(UiInput.Requests, before, $"Nothing handled the click on {name}");
            Assert.AreEqual(name, UiInput.LastHandled);
            Assert.IsNull(UiInput.LastRefusal, $"Click on {name} refused: {UiInput.LastRefusal}");
        }

        // Asks for the click and waits; the test reads UiInput.LastRefusal itself.
        public IEnumerator TryClick(string name)
        {
            Input.frame.ui = name;
            yield return null;
            yield return null;
        }

        // A press at a point in reference pixels: 1 left, 2 right, 3 middle.
        public IEnumerator ClickAt(Vector2 point, int button = 1)
        {
            Input.frame.uiPoint = point;
            Input.frame.uiButton = button;
            yield return null;
            yield return null;
        }

        public IEnumerator Drag(Vector2 from, Vector2 delta, int button)
        {
            Input.frame.uiPoint = from;
            Input.frame.uiButton = button;
            Input.frame.uiDrag = delta;
            yield return null;
            yield return null;
        }

        public IEnumerator Scroll(Vector2 point, float amount)
        {
            Input.frame.uiPoint = point;
            Input.frame.uiScroll = amount;
            yield return null;
            yield return null;
        }

        // Esc: opens the pause screen, or closes it when it is open.
        public IEnumerator Pause()
        {
            Input.frame.pause = true;
            yield return null;
            yield return null;
        }

        public string Room
        {
            get
            {
                RoomVolume room = RoomVolume.At(Player.transform.position);
                return room != null ? room.roomName : "(none)";
            }
        }

        public IEnumerator WalkTo(Vector3 target, float timeout = 60f)
        {
            Assert.IsTrue(NavMesh.SamplePosition(target, out NavMeshHit goal, 1f, NavMesh.AllAreas),
                $"Target {target} is not on the NavMesh");

            var path = new NavMeshPath();
            Vector3[] corners = null;
            int index = 0;
            float repath = 0f, elapsed = 0f, stuckTimer = 0f;
            Vector3 stuckAnchor = Player.transform.position;

            while (true)
            {
                Vector3 position = Player.transform.position;
                if (Flat(position, goal.position) < 0.3f && Mathf.Abs(position.y - goal.position.y) < 0.6f) break;

                if (corners == null || repath <= 0f)
                {
                    Assert.IsTrue(NavMesh.SamplePosition(position, out NavMeshHit here, 1f, NavMesh.AllAreas),
                        $"Bot left the NavMesh at {position} in {Room}");
                    NavMesh.CalculatePath(here.position, goal.position, NavMesh.AllAreas, path);
                    Assert.AreEqual(NavMeshPathStatus.PathComplete, path.status, $"No path from {position} to {target}");
                    corners = path.corners;
                    index = Mathf.Min(1, corners.Length - 1);
                    repath = 0.5f;
                }

                while (index < corners.Length - 1 && Flat(position, corners[index]) < 0.25f) index++;
                Vector3 aim = corners[index];

                Door blocking = null;
                if (Physics.Linecast(position + Vector3.up, aim + Vector3.up, out RaycastHit hit, Mask, QueryTriggerInteraction.Ignore)
                    && hit.distance < 1.6f)
                {
                    Door door = hit.collider.GetComponentInParent<Door>();
                    if (door != null && !door.IsOpen && !door.IsMoving) blocking = door;
                }

                if (blocking != null)
                {
                    LookAt(blocking.leaf.bounds.center);
                    Input.frame.interact = true;
                }
                else
                {
                    Vector3 to = aim - position;
                    to.y = 0f;
                    if (to.sqrMagnitude > 1e-6f) Player.SetLook(Mathf.Atan2(to.x, to.z) * Mathf.Rad2Deg, 0f);
                }

                Input.frame.move = Vector2.up;

                elapsed += Time.deltaTime;
                repath -= Time.deltaTime;
                stuckTimer += Time.deltaTime;
                if (stuckTimer > 2f)
                {
                    if ((position - stuckAnchor).magnitude < 0.2f)
                        Assert.Fail($"Bot stuck at {position} in {Room}, heading for {aim} (target {target})");
                    stuckAnchor = position;
                    stuckTimer = 0f;
                }

                Assert.Less(elapsed, timeout, $"Bot took too long to reach {target}, now at {position} in {Room}");
                Frames++;
                if (!Player.IsGrounded) AirborneFrames++;
                yield return null;
            }

            Input.frame.move = Vector2.zero;
            yield return null;
        }

        public IEnumerator Interact(Collider handle)
        {
            Input.frame.move = Vector2.zero;
            yield return null;
            LookAt(handle.bounds.center);
            yield return null;
            Assert.IsNotNull(interactor.Current,
                $"Nothing interactable in view when aiming at {handle.name} from {Player.transform.position}");

            Input.frame.interact = true;
            yield return null;
            yield return null;
        }

        // Aims at the handle and holds interact for the given time, then releases.
        public IEnumerator Hold(Collider handle, float seconds)
        {
            Input.frame.move = Vector2.zero;
            yield return null;
            LookAt(handle.bounds.center);
            yield return null;
            Input.frame.interactHeld = true;
            for (float t = 0f; t < seconds; t += Time.deltaTime) yield return null;
            Input.frame.interactHeld = false;
            yield return null;
        }

        public IEnumerator Use(Collider handle)
        {
            yield return Interact(handle);
            Assert.IsTrue(Player.IsTraversing, $"Using {handle.name} did not start a traversal");

            float elapsed = 0f;
            while (Player.IsTraversing)
            {
                elapsed += Time.deltaTime;
                Assert.Less(elapsed, 20f, $"Traversal from {handle.name} never finished");
                yield return null;
            }

            yield return null;
        }

        public IEnumerator Wait(float seconds)
        {
            for (float t = 0f; t < seconds; t += Time.deltaTime) yield return null;
        }

        public void LookAt(Vector3 point)
        {
            Vector3 to = point - Player.EyePosition;
            Player.SetLook(Mathf.Atan2(to.x, to.z) * Mathf.Rad2Deg, -Mathf.Asin(to.y / to.magnitude) * Mathf.Rad2Deg);
        }

        static float Flat(Vector3 a, Vector3 b)
        {
            a.y = b.y = 0f;
            return Vector3.Distance(a, b);
        }
    }
}
