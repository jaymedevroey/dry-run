using System;
using System.Collections;
using System.Collections.Generic;
using System.Text;
using DryRun.Feedback;
using DryRun.Heist;
using DryRun.Level;
using DryRun.Player;
using DryRun.UI;
using NUnit.Framework;
using Unity.Profiling;
using UnityEngine;
using UnityEngine.AI;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;
using UnityEngine.UIElements;
using Object = UnityEngine.Object;

namespace DryRun.Tests
{
    // M6.09 (#77): the feedback layer. Every overlay row of GDD 14.4, the silent alarm (GDD 13.2) and the modal rule
    // (TDD 8e.5). The level scene at night unless a test says otherwise.
    public class FeedbackTests
    {
        static readonly string[] Cameras = { "Camera Showroom", "Camera Corridor", "Camera Strong Room" };
        static readonly Vector3 CorridorStand = new Vector3(4.4f, 0.02f, 9.5f);
        static readonly Vector3 StreetSpot = new Vector3(-6f, 0.02f, -4f);
        static readonly Vector3 ShowroomSpot = new Vector3(3f, 0.02f, 3f);

        Bot bot;
        FirstPersonController player;
        HeistState heist;
        FeedbackLayer layer;
        DetectionFeedback detection;
        NoiseRing ring;
        InteractBrackets brackets;
        AlarmEdge edge;

        [SetUp]
        public void SetUp()
        {
            Time.captureFramerate = 50;
            Time.timeScale = 1f;
        }

        // Leave an empty scene behind, like AwarenessTests: later suites may build their own floor at the origin.
        [UnityTearDown]
        public IEnumerator TearDown()
        {
            Time.captureFramerate = 0;
            Time.timeScale = 1f;
            Scene level = SceneManager.GetActiveScene();
            if (level.name != "Jeweller") yield break;
            SceneManager.SetActiveScene(SceneManager.CreateScene("Feedback Empty"));
            yield return SceneManager.UnloadSceneAsync(level);
        }

        IEnumerator Load(LevelPhase phase, bool withBot = true)
        {
            Session.Begin(phase);
            SceneManager.LoadScene("Jeweller");
            yield return null;
            yield return null;
            player = GameObject.Find("Player").GetComponent<FirstPersonController>();
            heist = HeistState.Instance;
            layer = player.GetComponent<FeedbackLayer>();
            detection = player.GetComponent<DetectionFeedback>();
            ring = player.GetComponent<NoiseRing>();
            brackets = player.GetComponent<InteractBrackets>();
            edge = player.GetComponent<AlarmEdge>();
            Assert.IsNotNull(layer, "The level's player has no FeedbackLayer: rebuild the level");
            Assert.IsNotNull(detection);
            Assert.IsNotNull(ring);
            Assert.IsNotNull(brackets);
            Assert.IsNotNull(edge);
            if (!withBot) yield break;
            bot = new Bot(player);
            yield return null;
        }

        // Switches off every camera not named, and the night guard unless guardOn.
        static void Quiet(bool guardOn, params string[] keep)
        {
            foreach (string name in Cameras)
                if (Array.IndexOf(keep, name) < 0)
                {
                    GameObject camera = GameObject.Find("Level/Security/" + name);
                    if (camera != null) camera.SetActive(false);
                }

            if (guardOn) return;
            GameObject guard = GameObject.Find("Level/Security/Guard");
            if (guard != null) guard.SetActive(false);
        }

        static SecurityCamera SecurityCam(string name) => GameObject.Find("Level/Security/" + name).GetComponent<SecurityCamera>();
        static Guard NightGuard() => GameObject.Find("Level/Security/Guard").GetComponent<Guard>();
        static Door DoorNamed(string name) => GameObject.Find("Level/Doors/" + name).GetComponent<Door>();

        Indicator? For(Object watcher)
        {
            foreach (Indicator indicator in detection.Indicators)
                if (indicator.watcher == watcher) return indicator;
            return null;
        }

        List<ChevronElement> ShownChevrons()
        {
            var shown = new List<ChevronElement>();
            layer.Root.Query<ChevronElement>().ForEach(c =>
            {
                if (c.style.display.value == DisplayStyle.Flex) shown.Add(c);
            });
            return shown;
        }

        // The bearing the chevron is drawn at, from its position around the centre (0 up, 90 right).
        static float DrawnBearing(ChevronElement chevron)
        {
            float x = chevron.style.left.value.value + ChevronElement.Width * 0.5f;
            float y = chevron.style.top.value.value + ChevronElement.Height * 0.5f;
            return Mathf.Atan2(x, -y) * Mathf.Rad2Deg;
        }

        // Independent of the code under test: yaw to the point minus the player's yaw.
        float ExpectedBearing(Vector3 point)
        {
            Vector3 to = point - player.EyePosition;
            return Mathf.DeltaAngle(player.Yaw, Mathf.Atan2(to.x, to.z) * Mathf.Rad2Deg);
        }

        // GDD 14.4 and UI_STYLE_GUIDE 6.9, written out again for the guard.
        static IndicatorShape Expected(Guard guard)
        {
            if (guard.Meter >= 1f || guard.Current == Guard.State.Chase) return IndicatorShape.Alert;
            if (guard.Current == Guard.State.Search || guard.Current == Guard.State.Respond) return IndicatorShape.Search;
            if (guard.Meter >= 0.4f || guard.Current == Guard.State.Investigate) return IndicatorShape.Suspicious;
            return IndicatorShape.Outline;
        }

        static bool Shows(Guard guard) =>
            guard.Meter > 0.01f || guard.Current == Guard.State.Investigate || guard.Current == Guard.State.Search ||
            guard.Current == Guard.State.Respond || guard.Current == Guard.State.Chase;
        // The guard's indicator this frame against the rule; records the shapes seen.
        void CheckGuard(Guard guard, HashSet<IndicatorShape> seen)
        {
            Indicator? indicator = For(guard);
            string state = $"guard {guard.Current}, meter {guard.Meter:0.00}, layer visible {layer.Visible}";
            if (!layer.Visible)
            {
                Assert.IsFalse(indicator.HasValue, "An indicator on a hidden layer: " + state);
                return;
            }

            Assert.AreEqual(Shows(guard), indicator.HasValue, "Indicator presence: " + state);
            if (!indicator.HasValue) return;
            Assert.AreEqual(Expected(guard), indicator.Value.shape, "Indicator shape: " + state);
            Assert.AreEqual(Mathf.Clamp01(guard.Meter), indicator.Value.fill, 0.001f, "Indicator fill: " + state);
            seen.Add(indicator.Value.shape);
        }

        static IEnumerator Until(Func<bool> condition, float seconds, string what, Action everyFrame = null)
        {
            float elapsed = 0f;
            while (!condition() && elapsed < seconds)
            {
                everyFrame?.Invoke();
                elapsed += Time.deltaTime;
                yield return null;
            }

            everyFrame?.Invoke();
            Assert.IsTrue(condition(), $"{what} within {seconds:0.#} s");
        }

        static IEnumerator During(float seconds, Action everyFrame)
        {
            for (float t = 0f; t < seconds; t += Time.deltaTime)
            {
                everyFrame();
                yield return null;
            }
        }

        // A spot about 3 m in front of the guard's eye, on the NavMesh and on his side of any wall, facing away.
        IEnumerator PlaceInFrontOf(Guard guard)
        {
            Vector3 forward = guard.eye.forward;
            forward.y = 0f;
            forward.Normalize();
            float distance = 3f;
            if (Physics.Raycast(guard.eye.position, forward, out RaycastHit hit, distance, Sight.Mask, QueryTriggerInteraction.Ignore))
                distance = Mathf.Max(1.6f, hit.distance - 0.5f);
            Assert.IsTrue(NavMesh.SamplePosition(guard.transform.position + forward * distance, out NavMeshHit at, 1f, NavMesh.AllAreas),
                "No floor in front of the guard");
            player.Teleport(at.position + Vector3.up * 0.02f, Mathf.Atan2(forward.x, forward.z) * Mathf.Rad2Deg);
            yield return null;
        }

        // The layer's whole visible state: test API and every element's display, opacity, classes and place.
        string Snapshot()
        {
            var text = new StringBuilder();
            text.Append($"visible {layer.Visible}; indicators {detection.Indicators.Count}; ring {ring.Last.HasValue} ");
            text.Append($"{ring.Diameter}; edge {edge.Pulsing}; target {(brackets.Target != null ? brackets.Target.name : "none")}\n");
            layer.Root.Query<VisualElement>().ForEach(e =>
            {
                text.Append(e.name).Append(' ').Append(e.style.display.value).Append(' ').Append(e.resolvedStyle.display);
                text.Append(' ').Append(e.style.opacity.value.ToString("0.000")).Append(" [");
                text.Append(string.Join(",", e.GetClasses())).Append("] ");
                text.Append(e.style.left.value.value.ToString("0.0")).Append(',').Append(e.style.top.value.value.ToString("0.0"));
                text.Append(' ').Append(e.style.width.value.value.ToString("0.0")).Append('\n');
            });
            return text.ToString();
        }

        // Hides the HUD layer entirely: the IMGUI Hud component and any document on the HUD's panel order.
        void HideHud()
        {
            foreach (MonoBehaviour behaviour in player.GetComponents<MonoBehaviour>())
                if (behaviour.GetType() == typeof(Hud)) behaviour.enabled = false;
            foreach (UIDocument document in Object.FindObjectsByType<UIDocument>(FindObjectsInactive.Exclude))
                if (document.panelSettings != null && document.panelSettings.sortingOrder == UiLayer.Hud)
                    document.gameObject.SetActive(false);
        }

        static Lock AddLock(GameObject target, int tier)
        {
            Lock padlock = target.GetComponent<Lock>();
            if (padlock == null) padlock = target.AddComponent<Lock>();
            padlock.tier = tier;
            padlock.keyLevel = 0;
            padlock.glazing = false;
            padlock.Relock();
            return padlock;
        }

        // Stands the player in front of the door's leaf, at the given distance from the doorway, facing it: on the
        // side where that spot is floor and the eye has a clear line to the leaf (the corridor side is narrow).
        IEnumerator FaceDoor(Door door, float distance)
        {
            Vector3 normal = door.transform.forward;
            normal.y = 0f;
            normal.Normalize();
            Vector3 at = Vector3.zero;
            bool found = false;
            foreach (float side in new[] { -1f, 1f })
            {
                at = door.DoorwayCenter + normal * side * distance;
                at.y = door.transform.position.y + 0.02f;
                if (!NavMesh.SamplePosition(at, out NavMeshHit floor, 0.3f, NavMesh.AllAreas)) continue;
                Vector3 eye = at + Vector3.up * 1.65f;
                if (Physics.Linecast(eye, door.leaf.bounds.center, out RaycastHit hit, Sight.Mask, QueryTriggerInteraction.Collide) &&
                    hit.collider.GetComponentInParent<Door>() != door) continue;
                found = true;
                break;
            }

            Assert.IsTrue(found, $"No floor {distance} m from {door.name} with a clear view of its leaf");
            Vector3 to = door.DoorwayCenter - at;
            player.Teleport(at, Mathf.Atan2(to.x, to.z) * Mathf.Rad2Deg);
            yield return bot.Wait(0.1f);
            bot.LookAt(door.leaf.bounds.center);
            yield return null;
        }

        void AssertRing(float radius, string what)
        {
            Assert.IsTrue(ring.Last.HasValue, what + ": no ring");
            Assert.AreEqual(radius, ring.Last.Value.Radius, 0.001f, what + ": ring radius");
            Assert.AreEqual(radius * NoiseRing.PixelsPerMetre, ring.Diameter, 0.01f, what + ": ring diameter");
            Assert.AreEqual(radius * NoiseRing.PixelsPerMetre, ring.Ring.style.width.value.value, 0.01f, what + ": ring element width");
            Assert.AreEqual(DisplayStyle.Flex, ring.Ring.style.display.value, what + ": ring hidden");
        }
        // GDD 14.4 "A watcher's meter rising". Mutation caught: a bearing from the camera's yaw instead of its position
        // (the camera faces south, the player west: its yaw would put the chevron on the left, not on the right).
        [UnityTest]
        public IEnumerator Camera_Indicator_Points_At_The_Camera_And_Fills_With_Its_Meter()
        {
            yield return Load(LevelPhase.Night);
            Quiet(false, "Camera Corridor");
            TestWorld.DisarmAlarm();
            SecurityCamera camera = SecurityCam("Camera Corridor");
            player.Teleport(CorridorStand, 270f);
            yield return Until(() => camera.Meter > DetectionFeedback.MinMeter, 12f, "The corridor camera to make the player out");

            int counted = 0;
            float expected = 0f;
            yield return During(2f, () =>
            {
                expected = ExpectedBearing(camera.head.position);
                List<ChevronElement> shown = ShownChevrons();
                Assert.AreEqual(detection.Indicators.Count, shown.Count, "Chevrons on screen and indicators differ");
                if (camera.Meter <= DetectionFeedback.MinMeter)
                {
                    Assert.AreEqual(0, detection.Indicators.Count, $"Indicator with the meter at {camera.Meter:0.000}");
                    return;
                }

                Assert.AreEqual(1, detection.Indicators.Count, "One watcher, one indicator");
                Indicator indicator = detection.Indicators[0];
                Assert.AreSame(camera, indicator.watcher);
                Assert.LessOrEqual(Mathf.Abs(Mathf.DeltaAngle(indicator.bearing, expected)), 10f,
                    $"Bearing {indicator.bearing:0} against {expected:0} to the camera head");
                Assert.LessOrEqual(Mathf.Abs(Mathf.DeltaAngle(DrawnBearing(shown[0]), expected)), 10f,
                    $"Chevron drawn at {DrawnBearing(shown[0]):0} against {expected:0}");
                Assert.AreEqual(camera.Meter, indicator.fill, 0.05f, "Fill follows the meter");
                Assert.AreEqual(camera.Meter, shown[0].Fill, 0.05f, "The chevron draws the meter");
                counted++;
            });

            Assert.GreaterOrEqual(counted, 25, "The camera saw the player for under half a second: nothing was tested");
            Assert.Greater(Mathf.Abs(expected), 45f, "Control: the camera must stand well off the view axis");
        }

        // GDD 14.4 rows Investigate, Search, Chase. Mutation caught: the shape from the meter only (a guard drawn by a
        // noise has an empty meter and must still show a suspicious chevron).
        [UnityTest]
        public IEnumerator Indicator_Shape_Follows_The_Guard()
        {
            var seen = new HashSet<IndicatorShape>();

            // Investigate: a noise lures him; the player stays in the street, unseen.
            yield return Load(LevelPhase.Night);
            Quiet(true);
            TestWorld.DisarmAlarm();
            Guard guard = NightGuard();
            yield return During(0.5f, () => CheckGuard(guard, seen));
            Assert.AreEqual(Guard.State.Patrol, guard.Current);
            Assert.IsFalse(For(guard).HasValue, "A patrolling guard who has not seen the player shows nothing");
            Noise.Emit(new Vector3(8.5f, 0f, 3f), 9f);
            yield return null;
            Assert.AreEqual(Guard.State.Investigate, guard.Current, "Control: the noise must draw him");
            Assert.AreEqual(0f, guard.Meter, "Control: he has not seen the player");
            CheckGuard(guard, seen);
            Assert.IsTrue(seen.Contains(IndicatorShape.Suspicious), "Investigate must show a suspicious chevron in the same frame");
            yield return During(1f, () => CheckGuard(guard, seen));

            // Search: evidence (missing loot in his view, AwarenessTests). Then Chase: the player close in his cone.
            yield return Load(LevelPhase.Night);
            Quiet(true);
            TestWorld.DisarmAlarm();
            guard = NightGuard();
            yield return null;
            WorldState world = WorldState.Ensure();
            var thing = new GameObject("Test Loot");
            thing.transform.position = new Vector3(3f, 0.9f, 5.5f);
            world.Register(thing.AddComponent<Loot>());
            NavMeshAgent agent = guard.GetComponent<NavMeshAgent>();
            agent.Warp(new Vector3(3f, 0f, 1.4f));
            guard.transform.rotation = Quaternion.Euler(0f, 0f, 0f);
            agent.SetDestination(new Vector3(3f, 0f, 1.4f));
            yield return During(0.5f, () => CheckGuard(guard, seen));
            thing.SetActive(false);
            yield return Until(() => guard.Current == Guard.State.Search, 2f, "The guard to search on evidence", () => CheckGuard(guard, seen));
            Assert.IsTrue(seen.Contains(IndicatorShape.Search), "Search must show a filled chevron in the same frame");
            yield return During(0.5f, () => CheckGuard(guard, seen));

            yield return PlaceInFrontOf(guard);
            yield return Until(() => guard.Current == Guard.State.Chase, 5f, "The guard to chase the player", () => CheckGuard(guard, seen));
            Assert.IsTrue(seen.Contains(IndicatorShape.Alert), "Chase must show the alert chevron in the same frame");
        }
        // GDD 13.2 and 14.4 "Silent alarm: none". Mutation caught: an edge pulse (or any change) on any alarm.
        [UnityTest]
        public IEnumerator Silent_Alarm_Changes_No_Feedback()
        {
            yield return Load(LevelPhase.Night);
            Quiet(true);
            AlarmPanel panel = AlarmPanel.Instance;
            Assert.IsTrue(panel.IsSet, "Control: the panel is set at night");
            yield return bot.Wait(1f);
            Assert.AreEqual(0f, heist.Awareness, "Control: no watcher has the player");
            string before = Snapshot();

            heist.RaiseAlarm(AlarmKind.Silent, SecurityCamera.Reason, new Vector3(4.4f, 2.7f, 13.5f));
            Assert.AreEqual(HeistState.Phase.Alarm, heist.Current, "Control: the silent alarm was accepted");
            Assert.AreEqual(AlarmKind.Silent, heist.Kind);
            yield return During(3f, () =>
            {
                Assert.AreEqual(0f, heist.Awareness, "Control: a watcher found the player, so the test is not about the alarm");
                Assert.IsFalse(panel.Sounding, "Control: a silent alarm does not sound the panel");
                Assert.AreEqual(before, Snapshot(), "The feedback layer changed on a silent alarm");
            });
        }

        // GDD 14.4 "Loud alarm: edge pulse". Mutation caught: an edge independent of AlarmPanel.Sounding.
        [UnityTest]
        public IEnumerator Loud_Alarm_Pulses_The_Edge_Only_With_Power()
        {
            yield return Load(LevelPhase.Night);
            Quiet(false);
            AlarmPanel panel = AlarmPanel.Instance;
            yield return bot.Wait(0.2f);
            Assert.IsFalse(edge.Pulsing);
            Assert.AreEqual(DisplayStyle.None, edge.Edge.style.display.value);

            heist.RaiseAlarm(AlarmKind.Loud, "test sensor", new Vector3(8f, 0f, 4.8f));
            yield return null;
            Assert.IsTrue(panel.Sounding, "Control: a loud alarm with power sounds the panel");
            Assert.IsTrue(edge.Pulsing, "The edge must pulse in the frame the siren starts");
            Assert.AreEqual(DisplayStyle.Flex, edge.Edge.style.display.value);
            Assert.IsTrue(edge.Edge.ClassListContains(AlarmEdge.PulsingClass));

            float low = 1f, high = 0f;
            yield return During(1.2f, () =>
            {
                Assert.IsTrue(edge.Pulsing);
                low = Mathf.Min(low, edge.Edge.style.opacity.value);
                high = Mathf.Max(high, edge.Edge.style.opacity.value);
            });
            Assert.Greater(high - low, 0.4f, $"The edge does not pulse: opacity {low:0.00} to {high:0.00}");

            // The player cuts the power at the fuse box: the panel (no standby battery on L1) falls silent.
            FuseBox fuse = Object.FindAnyObjectByType<FuseBox>();
            Collider handle = fuse.GetComponentInChildren<Collider>();
            Vector3 stand = heist.fuseBoxStand;
            Vector3 to = handle.bounds.center - stand;
            player.Teleport(stand + Vector3.up * 0.02f, Mathf.Atan2(to.x, to.z) * Mathf.Rad2Deg);
            yield return bot.Wait(0.1f);
            yield return bot.Interact(handle);
            Assert.IsFalse(heist.PowerOn, "Control: the fuse box cut the power");
            Assert.IsFalse(panel.Sounding, "Control: the siren stops without power");
            Assert.IsFalse(edge.Pulsing, "The edge must stop with the siren");
            Assert.AreEqual(DisplayStyle.None, edge.Edge.style.display.value);
        }
        // GDD 14.4 "Noise the player made", GDD 5 and 8 radii. Mutation caught: a ring for a crouched step (radius 0).
        [UnityTest]
        public IEnumerator Noise_Ring_Shows_Each_Player_Noise_With_Its_Radius()
        {
            yield return Load(LevelPhase.Night);
            Quiet(false);
            TestWorld.DisarmAlarm();
            Assert.AreEqual(0f, Inventory.Of(player).Load, "Control: no load, so no stride bonus");

            player.Teleport(StreetSpot, 90f);
            yield return bot.Wait(0.8f);
            Assert.IsFalse(ring.Last.HasValue);
            bot.Input.frame.move = Vector2.up;
            yield return Until(() => ring.Last.HasValue, 2f, "A walking stride to show a ring");
            AssertRing(3.5f, "Walk");
            bot.Input.frame.move = Vector2.zero;
            yield return Until(() => !ring.Last.HasValue, NoiseRing.FadeSeconds + 0.3f, "The walk ring to fade");
            Assert.AreEqual(DisplayStyle.None, ring.Ring.style.display.value);

            player.Teleport(StreetSpot, 90f);
            yield return bot.Wait(0.8f);
            Assert.IsFalse(ring.Last.HasValue);
            bot.Input.frame.sprint = true;
            bot.Input.frame.move = Vector2.up;
            yield return Until(() => ring.Last.HasValue, 2f, "A sprinting stride to show a ring");
            AssertRing(9f, "Sprint");
            bot.Input.frame.move = Vector2.zero;
            bot.Input.frame.sprint = false;

            // Crouch walk without load: silent, no ring (and FirstPersonController emits nothing at all).
            player.Teleport(StreetSpot, 90f);
            bot.Input.frame.crouch = true;
            yield return bot.Wait(0.8f);
            Assert.IsTrue(player.IsCrouching, "Control: crouched");
            Assert.IsFalse(ring.Last.HasValue);
            Vector3 start = player.transform.position;
            bot.Input.frame.move = Vector2.up;
            yield return During(3f, () => Assert.IsFalse(ring.Last.HasValue, "A ring for a crouched step without load"));
            bot.Input.frame.move = Vector2.zero;
            Assert.Greater(Vector3.Distance(start, player.transform.position), 2f, "Control: the crouch walk covered ground");
            bot.Input.frame.crouch = false;

            // A radius of 0 is never a ring, and noises the player did not make are not his.
            Noise.Emit(new NoiseEvent(player.transform.position, 0f, NoiseSource.Footstep, player, true));
            yield return null;
            Assert.IsFalse(ring.Last.HasValue, "A ring for a noise of radius 0");
            Noise.Emit(new NoiseEvent(player.transform.position, 6f, NoiseSource.Footstep, null, false));
            yield return null;
            Assert.IsFalse(ring.Last.HasValue, "A ring for a noise the player did not make");

            // The crowbar's one 12 m burst when the lock gives (GDD 8).
            Door door = DoorNamed("Office Door");
            Lock padlock = AddLock(door.gameObject, 1);
            Inventory.Of(player).SetLoadout(new[] { ToolId.Crowbar });
            yield return FaceDoor(door, 1f);
            bot.Input.frame.interactHeld = true;
            yield return Until(() => !padlock.IsLocked, 4f, "The crowbar to force the office door",
                () => Assert.IsFalse(ring.Last.HasValue && ring.Last.Value.Radius < 12f, "A ring while the crowbar is silent"));
            AssertRing(12f, "Crowbar burst");
            bot.Input.frame.interactHeld = false;
        }

        // GDD 14.4 "Focused interactable". Mutation caught: brackets left on the last target after looking away.
        [UnityTest]
        public IEnumerator Brackets_Follow_The_Focused_Interactable()
        {
            yield return Load(LevelPhase.Night);
            Quiet(false);
            TestWorld.DisarmAlarm();
            Interactor interactor = player.GetComponent<Interactor>();
            Door door = DoorNamed("Office Door");

            yield return FaceDoor(door, 2f);
            Assert.AreSame(door, interactor.Current as Component, "Control: the door is in focus from 2 m");
            Assert.AreSame(door, brackets.Target, "The brackets must frame the focused door");
            Assert.AreEqual(DisplayStyle.Flex, brackets.Frame.style.display.value);
            Rect panelRect = layer.Root.layout;
            Assert.Greater(panelRect.height, 0f, "The layer does not cover the screen");
            Assert.Greater(brackets.Box.width, 2f * InteractBrackets.Corner, "Brackets with no size");
            Assert.IsTrue(brackets.Box.Contains(panelRect.center),
                $"The brackets {brackets.Box} miss the door at the screen centre {panelRect.center}");
            Assert.IsFalse(brackets.Frame.ClassListContains(InteractBrackets.HoldingClass));

            // Look a little aside: the door stays on screen but is no longer in focus.
            float yaw = player.Yaw;
            UnityEngine.Camera view = player.cameraPivot.GetComponent<UnityEngine.Camera>();
            bool aside = false;
            foreach (float turn in new[] { 30f, -30f, 40f, -40f, 50f, -50f })
            {
                player.SetLook(yaw + turn, player.Pitch);
                yield return null;
                Vector3 onScreen = view.WorldToViewportPoint(door.leaf.bounds.center);
                if (interactor.Current == null && onScreen.z > 0f && onScreen.x > 0.05f && onScreen.x < 0.95f) { aside = true; break; }
            }

            Assert.IsTrue(aside, "Control: no view with the door on screen and out of focus");
            Assert.IsNull(brackets.Target, "Brackets left on the door after looking away");
            Assert.AreEqual(DisplayStyle.None, brackets.Frame.style.display.value);

            AddLock(door.gameObject, 1);
            Inventory.Of(player).SetLoadout(new[] { ToolId.LockPick });
            yield return FaceDoor(door, 1f);
            bot.Input.frame.interactHeld = true;
            yield return bot.Wait(0.3f);
            Assert.IsTrue(interactor.IsHolding, "Control: picking the lock");
            Assert.AreSame(door, brackets.Target);
            Assert.IsTrue(brackets.Frame.ClassListContains(InteractBrackets.HoldingClass), "Brackets must turn brass while holding");
            bot.Input.frame.interactHeld = false;
            yield return null;
            yield return null;
            Assert.IsFalse(interactor.IsHolding);
            Assert.IsFalse(brackets.Frame.ClassListContains(InteractBrackets.HoldingClass), "Brass left on after the hold");
        }
        // GDD 12 and the brief's day rule. Mutation caught: watchers indicated in a public zone (customers, or the
        // showroom camera that sees every customer) or watchers that do not report.
        [UnityTest]
        public IEnumerator Day_Indicators_Only_From_Reporters_Outside_Public_Zones()
        {
            yield return Load(LevelPhase.Day);
            Recon recon = Recon.Instance;
            Assert.IsNotNull(recon, "Control: the day has a visit");
            foreach (IWatcher watcher in heist.Watchers)
                Assert.IsFalse(watcher is Civilian c && c.role == Civilian.Role.Customer, "A customer is a watcher");

            player.Teleport(ShowroomSpot, 60f);
            yield return null;
            Assert.AreEqual(ZoneAccess.Public, Recon.ZoneOf(player.transform.position), "Control: the showroom is public");
            // GDD 12: in a public zone nobody counts him, the showroom camera included (M6-start-capture: it used to build
            // a meter there that only this layer kept off the screen). Control: the camera had him in view.
            SecurityCamera showroomCamera = SecurityCam("Camera Showroom");
            float inView = 0f;
            yield return During(9f, () =>
            {
                if (Sight.CanSee(showroomCamera.head.position, showroomCamera.head.forward, showroomCamera.fov, showroomCamera.range, player, out _))
                    inView += Time.deltaTime;
                foreach (IWatcher watcher in heist.Watchers)
                    Assert.LessOrEqual(watcher.Meter, 0f, $"{((Component)watcher).name} built a meter in a public zone by day");
                Assert.AreEqual(0, detection.Indicators.Count, "An indicator in a public zone by day");
                Assert.AreEqual(0, ShownChevrons().Count, "A chevron on screen in a public zone by day");
            });
            Assert.Greater(inView, 2.5f, "Control: the showroom camera never had him in view, so the public rule was not tested");
            Assert.IsFalse(recon.Over);

            SecurityCamera corridorCamera = SecurityCam("Camera Corridor");
            player.Teleport(CorridorStand, 0f);
            yield return null;
            Assert.AreEqual(ZoneAccess.Staff, Recon.ZoneOf(player.transform.position), "Control: the corridor is a staff zone");
            bool cameraShown = false;
            var staffShown = new HashSet<string>();
            yield return Until(() => cameraShown || recon.Over, 12f, "The corridor camera to be indicated", () =>
            {
                if (!layer.Visible) return;
                var expected = new HashSet<Object>();
                foreach (IWatcher watcher in heist.Watchers)
                {
                    var component = (Component)watcher;
                    bool reporter = component is SecurityCamera || (component is Civilian c && c.role != Civilian.Role.Customer);
                    if (reporter && watcher.Meter > DetectionFeedback.MinMeter) expected.Add(component);
                }

                var shown = new HashSet<Object>();
                foreach (Indicator indicator in detection.Indicators) shown.Add(indicator.watcher);
                Assert.IsTrue(expected.SetEquals(shown), $"Indicated {shown.Count} watchers, {expected.Count} report the player");
                cameraShown |= shown.Contains(corridorCamera);
                foreach (Object watcher in shown)
                    if (watcher is Civilian) staffShown.Add(watcher.name);
            });
            Assert.IsTrue(cameraShown, "The corridor camera was never indicated in the staff corridor");
            Debug.Log($"[DryRun] Day corridor: camera indicated; staff indicated: {(staffShown.Count > 0 ? string.Join(", ", staffShown) : "none in view")}");
        }

        // GDD 14.4 acceptance: every state that has an overlay signal reads with the HUD gone. Mutation caught: a state
        // whose only cue is on the HUD.
        [UnityTest]
        public IEnumerator Readable_Without_Hud_Text()
        {
            yield return Load(LevelPhase.Night);
            HideHud();
            Quiet(true, "Camera Corridor");
            Guard guard = NightGuard();
            SecurityCamera camera = SecurityCam("Camera Corridor");
            yield return null;
            Assert.IsTrue(layer.Visible, "The feedback layer must not depend on the HUD");

            // Camera sight: a chevron toward the camera.
            player.Teleport(CorridorStand, 270f);
            yield return Until(() => For(camera).HasValue, 12f, "Camera sight to show an indicator without the HUD");
            camera.gameObject.SetActive(false);
            player.Teleport(StreetSpot, 90f);
            yield return bot.Wait(0.5f);

            // Guard investigate: a suspicious chevron.
            Noise.Emit(guard.transform.position + Vector3.up * 0.1f, 9f);
            yield return null;
            Assert.AreEqual(Guard.State.Investigate, guard.Current, "Control: the noise drew the guard");
            Assert.AreEqual(IndicatorShape.Suspicious, For(guard)?.shape, "Investigate without the HUD");

            // Chase and the loud alarm it raises (his pendant): the alert chevron and the edge pulse.
            yield return PlaceInFrontOf(guard);
            yield return Until(() => guard.Current == Guard.State.Chase, 5f, "The guard to chase the player");
            Assert.AreEqual(IndicatorShape.Alert, For(guard)?.shape, "Chase without the HUD");
            Assert.AreEqual(AlarmKind.Loud, heist.Kind, "Control: sight is a loud alarm");
            Assert.IsTrue(AlarmPanel.Instance.Sounding, "Control: the siren sounds");
            Assert.IsTrue(edge.Pulsing, "Loud alarm without the HUD");
            Assert.AreEqual(DisplayStyle.Flex, edge.Edge.style.display.value);
        }
        // TDD 8e.5 "Another layer knows a modal screen is up". Mutation caught: indicators over the plan board, the
        // loadout, the end screen or a paused world.
        [UnityTest]
        public IEnumerator Layer_Hides_Behind_Modal_Screens()
        {
            // Loadout: a night without a plan opens it for the keyboard player; a scripted source closes it (lesson 15).
            yield return Load(LevelPhase.Night, withBot: false);
            var loadout = player.GetComponent<LoadoutScreen>();
            Assert.IsTrue(loadout.IsOpen, "Control: the loadout screen opens at night without a plan");
            Assert.IsFalse(layer.Visible, "The feedback layer showed over the loadout screen");
            Assert.AreEqual(DisplayStyle.None, layer.Root.style.display.value);
            bot = new Bot(player);
            yield return null;
            yield return null;
            Assert.IsFalse(loadout.IsOpen, "Control: scripted input closes the loadout");
            Assert.IsTrue(layer.Visible, "The layer must come back once the loadout is shut");
            Assert.IsFalse(player.Frozen, "The layer must never hold the player");

            // Paused: an investigating guard shows, timeScale 0 hides him and the layer.
            Quiet(true);
            Guard guard = NightGuard();
            Noise.Emit(guard.transform.position + Vector3.up * 0.1f, 9f);
            yield return null;
            Assert.IsTrue(For(guard).HasValue, "Control: an investigating guard is indicated");
            Time.timeScale = 0f;
            yield return null;
            Assert.IsFalse(layer.Visible, "The layer showed with the world paused");
            Assert.AreEqual(0, detection.Indicators.Count, "Indicators while paused");
            Assert.AreEqual(DisplayStyle.None, layer.Root.style.display.value);
            Time.timeScale = 1f;
            yield return null;
            Assert.IsTrue(layer.Visible, "Control: the layer comes back after the pause");

            // End screen.
            heist.Fail("Test over.");
            yield return null;
            Assert.AreEqual(HeistState.Phase.Ended, heist.Current, "Control: the run ended");
            Assert.IsFalse(layer.Visible, "The layer showed over the end screen");
            Assert.AreEqual(0, detection.Indicators.Count);
            Assert.AreEqual(DisplayStyle.None, layer.Root.style.display.value);

            // Plan board: the phase has no layer at all.
            yield return Load(LevelPhase.Planning);
            Assert.IsFalse(layer.enabled && layer.Visible, "The feedback layer showed over the plan board");
            foreach (UIDocument document in Object.FindObjectsByType<UIDocument>(FindObjectsInactive.Exclude))
                Assert.IsFalse(document.panelSettings != null && document.panelSettings.sortingOrder == UiLayer.Feedback,
                    "A feedback document exists in the Planning phase");

            // Day, visit over: the outcome screen.
            yield return Load(LevelPhase.Day);
            Assert.IsTrue(layer.Visible, "Control: the layer shows during the visit");
            Recon.Instance.Leave();
            yield return null;
            Assert.IsTrue(Recon.Instance.Over, "Control: the visit is over");
            Assert.IsFalse(layer.Visible, "The layer showed over the visit outcome");
        }

        // The layer is built in code on UiLayer.Feedback, never takes the pointer, and its colours come from the style
        // sheet's tokens or their fallbacks (the theme may not be merged).
        [UnityTest]
        public IEnumerator Layer_Builds_Its_Elements_On_Its_Own_Panel_With_Token_Colours()
        {
            yield return Load(LevelPhase.Night);
            Quiet(true);
            TestWorld.DisarmAlarm();
            Assert.AreEqual(UiLayer.Feedback, layer.Document.panelSettings.sortingOrder);
            Assert.IsTrue(layer.Document.rootVisualElement.styleSheets.count > 0, "The layer's style sheet did not load");
            foreach (string name in new[] { "fb-indicators", "fb-ring", "fb-brackets", "fb-corner-tl", "fb-corner-br", "fb-edge" })
                Assert.IsNotNull(layer.Root.Q(name), "Missing element " + name);
            yield return null;
            Rect screen = layer.Document.rootVisualElement.panel.visualTree.layout;
            Assert.AreEqual(screen.width, layer.Root.layout.width, 1f, "The layer is not as wide as the screen");
            Assert.AreEqual(screen.height, layer.Root.layout.height, 1f, "The layer is not as tall as the screen");
            layer.Document.rootVisualElement.Query<VisualElement>().ForEach(e =>
                Assert.AreEqual(PickingMode.Ignore, e.pickingMode, e.name + " takes the pointer"));

            Guard guard = NightGuard();
            Noise.Emit(guard.transform.position + Vector3.up * 0.1f, 9f);
            yield return bot.Wait(0.2f);
            List<ChevronElement> shown = ShownChevrons();
            Assert.AreEqual(1, shown.Count, "Control: one suspicious chevron");
            Assert.AreEqual(IndicatorShape.Suspicious, shown[0].Shape);
            Assert.IsTrue(shown[0].Styled, "The chevron's colours did not resolve from the style sheet");
            Color warn = new Color32(0xF5, 0xA5, 0x24, 0xFF);
            Assert.Less(Distance(warn, shown[0].Stroke), 0.01f, $"Suspicious stroke {shown[0].Stroke} is not --dr-warn");
            Assert.Less(Distance(new Color32(0xC9, 0xC4, 0xB8, 0xFF), ring.Ring.resolvedStyle.borderTopColor), 0.01f,
                $"Ring colour {ring.Ring.resolvedStyle.borderTopColor} is not --dr-paper-300");
        }

        static float Distance(Color a, Color b) => Mathf.Max(Mathf.Abs(a.r - b.r), Mathf.Abs(a.g - b.g), Mathf.Abs(a.b - b.b));

        // TDD 8e.2 part rules: nothing to show in an empty world, and nothing that holds the player.
        [UnityTest]
        public IEnumerator Parts_Switch_Off_In_An_Empty_World()
        {
            yield return TestWorld.Empty();
            FirstPersonController lone = PlayerFactory.Create(new Vector3(0f, 0.5f, 0f), 0f);
            yield return null;
            yield return null;
            Assert.IsFalse(lone.GetComponent<FeedbackLayer>().enabled);
            Assert.IsFalse(lone.GetComponent<DetectionFeedback>().enabled);
            Assert.IsFalse(lone.GetComponent<NoiseRing>().enabled);
            Assert.IsFalse(lone.GetComponent<InteractBrackets>().enabled);
            Assert.IsFalse(lone.GetComponent<AlarmEdge>().enabled);
            Assert.IsNull(lone.GetComponent<FeedbackLayer>().Document, "A document in an empty world");
            Assert.IsFalse(lone.Frozen);
            Object.Destroy(lone.gameObject);
            yield return null;
        }

        // The brief's report item: main-thread cost of the layer's scripts at night with indicators, measured through
        // the layer's profiler marker (UI Toolkit layout and rendering are not in it).
        [UnityTest]
        public IEnumerator Layer_Frame_Cost_At_Night()
        {
            yield return Load(LevelPhase.Night);
            Quiet(true, "Camera Corridor");
            TestWorld.DisarmAlarm();
            player.Teleport(CorridorStand, 270f);
            Guard guard = NightGuard();
            Noise.Emit(guard.transform.position + Vector3.up * 0.1f, 9f);
            var samples = new List<long>();
            using (ProfilerRecorder recorder = ProfilerRecorder.StartNew(ProfilerCategory.Scripts, FeedbackLayer.MarkerName))
            {
                yield return null;
                yield return null;
                for (int i = 0; i < 250; i++)
                {
                    yield return null;
                    samples.Add(recorder.LastValue);
                }

                Assert.IsTrue(recorder.Valid, "The profiler recorder for the layer's marker is not valid");
            }

            samples.Sort();
            double mean = 0;
            foreach (long s in samples) mean += s;
            mean /= samples.Count;
            double p95 = samples[(int)(samples.Count * 0.95)], max = samples[samples.Count - 1];
            Debug.Log($"[DryRun] Feedback layer main thread: mean {mean / 1e6:0.000} ms, p95 {p95 / 1e6:0.000} ms, max {max / 1e6:0.000} ms over {samples.Count} frames");
            Assert.Greater(mean, 0, "The marker recorded nothing: the measurement did not run");
            Assert.Less(mean / 1e6, 0.5, "The feedback layer costs more than 0.5 ms a frame on the main thread");
        }
        // Not part of the suite (Explicit): run by name to write a PNG of each state to Builds/FeedbackCaptures, the
        // world camera and the feedback panel composited (the brief's report). The HUD is not in the pictures.
        [UnityTest, Explicit("Writes captures for the report; run by name")]
        public IEnumerator Capture_Feedback_States()
        {
            const int width = 1280, height = 720;
            string folder = System.IO.Path.GetFullPath(System.IO.Path.Combine(Application.dataPath, "..", "Builds", "FeedbackCaptures"));
            System.IO.Directory.CreateDirectory(folder);
            var world = new RenderTexture(width, height, 24);
            var ui = new RenderTexture(width, height, 0);
            PanelSettings settings = UiPanels.Get(UiLayer.Feedback);
            try
            {
                yield return Load(LevelPhase.Night);
                Quiet(true, "Camera Corridor");
                TestWorld.DisarmAlarm();
                Aim(world, ui, settings);
                SecurityCamera camera = SecurityCam("Camera Corridor");
                player.Teleport(CorridorStand, 270f);
                yield return Until(() => camera.Meter > 0.25f, 12f, "camera meter");
                yield return Shot(folder, "1-camera-meter-outline", world, ui);
                yield return Until(() => camera.Meter > 0.6f, 12f, "camera meter");
                yield return Shot(folder, "2-camera-meter-suspicious", world, ui);
                camera.gameObject.SetActive(false);
                player.Teleport(StreetSpot, 90f);
                yield return bot.Wait(1f);

                Guard guard = NightGuard();
                Noise.Emit(guard.transform.position + Vector3.up * 0.1f, 9f);
                yield return Shot(folder, "3-guard-investigate-and-ring", world, ui);

                Door door = DoorNamed("Office Door");
                yield return FaceDoor(door, 2f);
                yield return Shot(folder, "4-brackets", world, ui);
                AddLock(door.gameObject, 1);
                Inventory.Of(player).SetLoadout(new[] { ToolId.LockPick });
                yield return FaceDoor(door, 1f);
                bot.Input.frame.interactHeld = true;
                yield return bot.Wait(0.3f);
                yield return Shot(folder, "5-brackets-holding", world, ui);
                bot.Input.frame.interactHeld = false;

                yield return Load(LevelPhase.Night);
                Quiet(true);
                TestWorld.DisarmAlarm();
                Aim(world, ui, settings);
                guard = NightGuard();
                yield return null;
                WorldState state = WorldState.Ensure();
                var thing = new GameObject("Test Loot");
                thing.transform.position = new Vector3(3f, 0.9f, 5.5f);
                state.Register(thing.AddComponent<Loot>());
                NavMeshAgent agent = guard.GetComponent<NavMeshAgent>();
                agent.Warp(new Vector3(3f, 0f, 1.4f));
                guard.transform.rotation = Quaternion.identity;
                agent.SetDestination(new Vector3(3f, 0f, 1.4f));
                yield return bot.Wait(0.5f);
                thing.SetActive(false);
                yield return Until(() => guard.Current == Guard.State.Search, 2f, "search");
                yield return bot.Wait(0.3f);
                yield return Shot(folder, "6-guard-search", world, ui);
                yield return PlaceInFrontOf(guard);
                player.SetLook(player.Yaw + 150f, 0f);
                yield return Until(() => guard.Current == Guard.State.Chase, 5f, "chase");
                yield return Shot(folder, "7-guard-chase-and-alarm-edge", world, ui);
                Debug.Log("[DryRun] Feedback captures written to " + folder);
            }
            finally
            {
                settings.targetTexture = null;
                settings.clearColor = false;
                if (player != null) player.cameraPivot.GetComponent<UnityEngine.Camera>().targetTexture = null;
                world.Release();
                ui.Release();
            }
        }

        void Aim(RenderTexture world, RenderTexture ui, PanelSettings settings)
        {
            player.cameraPivot.GetComponent<UnityEngine.Camera>().targetTexture = world;
            settings.targetTexture = ui;
            settings.clearColor = true;
            settings.colorClearValue = Color.clear;
        }

        static IEnumerator Shot(string folder, string name, RenderTexture world, RenderTexture ui)
        {
            yield return null;
            yield return null;
            Texture2D a = Read(world), b = Read(ui);
            Color[] w = a.GetPixels(), u = b.GetPixels();
            for (int i = 0; i < w.Length; i++)
            {
                Color c = u[i];
                w[i] = new Color(c.r + w[i].r * (1f - c.a), c.g + w[i].g * (1f - c.a), c.b + w[i].b * (1f - c.a), 1f);
            }

            a.SetPixels(w);
            a.Apply();
            System.IO.File.WriteAllBytes(System.IO.Path.Combine(folder, name + ".png"), a.EncodeToPNG());
            Object.Destroy(a);
            Object.Destroy(b);
        }

        static Texture2D Read(RenderTexture source)
        {
            RenderTexture previous = RenderTexture.active;
            RenderTexture.active = source;
            var texture = new Texture2D(source.width, source.height, TextureFormat.RGBA32, false);
            texture.ReadPixels(new Rect(0, 0, source.width, source.height), 0, 0);
            texture.Apply();
            RenderTexture.active = previous;
            return texture;
        }
    }
}