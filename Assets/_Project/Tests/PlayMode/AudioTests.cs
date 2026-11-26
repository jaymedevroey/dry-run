using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using DryRun.Audio;
using DryRun.Heist;
using DryRun.Level;
using DryRun.Player;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.AI;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace DryRun.Tests
{
    // M6.07 in-repo part (#75), GDD 14.5. The level as built, the player through the Bot. Nothing here needs an audio
    // device: each test checks what the audio package commanded (which clip, which source, where, roll-off and gain, on
    // which event), not what a speaker did. The batch-mode editor of the test run may have no device at all.
    public class AudioTests
    {
        static readonly Vector3 StreetEast = new Vector3(15f, 0f, -2f);
        static readonly Vector3 StreetWest = new Vector3(5f, 0f, -2f);
        static readonly Vector3 FrontDoorOutside = new Vector3(5f, 0f, -0.9f);
        static readonly Vector3 StreetAtWindow = new Vector3(7.8f, 0f, -0.5f);
        static readonly Vector3 BackDoorOutside = new Vector3(4.4f, 0f, 14.9f);
        static readonly Vector3 KeypadStand = new Vector3(4.75f, 0f, 13.3f);

        Bot bot;
        Inventory inventory;
        HeistState heist;
        AlarmPanel panel;
        readonly List<Action> cleanup = new List<Action>();

        [TearDown]
        public void TearDown()
        {
            foreach (Action undo in cleanup) undo();
            cleanup.Clear();
            GameOptions.ResetToDefaults();
            Time.captureFramerate = 0;
        }

        IEnumerator Load(LevelPhase phase, bool guardOnDuty = false)
        {
            Time.captureFramerate = 50;
            Session.Begin(phase);
            SceneManager.LoadScene("Jeweller");
            yield return null;
            yield return null;
            GameObject player = GameObject.Find("Player");
            if (player == null && phase == LevelPhase.Planning) yield break;   // the plan board alone
            bot = new Bot(player.GetComponent<FirstPersonController>());
            inventory = Inventory.Of(bot.Player);
            heist = HeistState.Instance;
            panel = AlarmPanel.Instance;
            if (!guardOnDuty) OffDuty();
            yield return null;
            Assert.IsNotNull(AudioDirector.Instance, "Control: the level's player carries the AudioDirector (rebuild the level)");
        }

        static void OffDuty()
        {
            GameObject guard = GameObject.Find("Level/Security/Guard");
            if (guard == null) return;
            guard.GetComponent<Guard>().enabled = false;
            guard.GetComponent<NavMeshAgent>().enabled = false;
            guard.SetActive(false);
        }

        static Door Door(string name) => GameObject.Find("Level/Doors/" + name).GetComponent<Door>();

        IEnumerator Arm(ToolId tool)
        {
            Assert.IsTrue(inventory.SetLoadout(new[] { tool }), "Loadout " + tool);
            if (inventory.Equipped == null || inventory.Equipped.id != tool)
            {
                bot.Input.frame.equip = 1;
                yield return null;
                yield return null;
            }

            Assert.AreEqual(tool, inventory.Equipped.id, "Control: the tool is in hand");
        }

        IEnumerator TeleportTo(Vector3 point, float yaw = 0f)
        {
            Assert.IsTrue(NavMesh.SamplePosition(point, out NavMeshHit hit, 1f, NavMesh.AllAreas), $"{point} is not on the NavMesh");
            bot.Player.Teleport(hit.position + Vector3.up * 0.02f, yaw);
            for (int i = 0; i < 5; i++) yield return null;
        }

        struct Play
        {
            public NoiseEvent e;
            public Vector3 at;
            public float maxDistance;
            public string clip;
            public AudioRolloffMode mode;
            public AnimationCurve curve;
            public float minDistance;
            public float spatialBlend;
        }

        // Records every Heard event and every Played sound, as they were at the moment of the event.
        (List<NoiseEvent> heard, List<Play> played) Record()
        {
            var heard = new List<NoiseEvent>();
            var played = new List<Play>();
            Action<NoiseEvent> onHeard = e => heard.Add(e);
            Action<NoiseEvent, AudioSource> onPlayed = (e, s) => played.Add(new Play
            {
                e = e, at = s.transform.position, maxDistance = s.maxDistance, clip = s.clip != null ? s.clip.name : null,
                mode = s.rolloffMode, curve = s.GetCustomCurve(AudioSourceCurveType.CustomRolloff),
                minDistance = s.minDistance, spatialBlend = s.spatialBlend,
            });
            Noise.Heard += onHeard;
            NoiseAudio.Played += onPlayed;
            cleanup.Add(() =>
            {
                Noise.Heard -= onHeard;
                NoiseAudio.Played -= onPlayed;
            });
            return (heard, played);
        }

        // The gain the source's roll-off gives at a distance, as Unity evaluates it for each mode.
        static float Attenuation(AudioRolloffMode mode, AnimationCurve curve, float minDistance, float maxDistance, float distance)
        {
            switch (mode)
            {
                case AudioRolloffMode.Custom:
                    return curve.Evaluate(Mathf.Clamp01(distance / maxDistance));
                case AudioRolloffMode.Linear:
                    return Mathf.Clamp01((maxDistance - distance) / Mathf.Max(1e-4f, maxDistance - minDistance));
                default:
                    return distance <= minDistance ? 1f : minDistance / distance;   // logarithmic: never 0 at the radius
            }
        }

        static float Attenuation(Play p, float distance) => Attenuation(p.mode, p.curve, p.minDistance, p.maxDistance, distance);

        // ------------------------------------------------------------------------------------------------------------

        [UnityTest]
        public IEnumerator Every_Noise_Event_Plays_One_Sound()
        {
            yield return Load(LevelPhase.Night);
            var (heard, played) = Record();

            // Walk 10 m along the street.
            yield return bot.WalkTo(StreetEast);
            heard.Clear();
            played.Clear();
            yield return bot.WalkTo(StreetWest);
            int steps = heard.Count(e => e.Source == NoiseSource.Footstep);
            Assert.GreaterOrEqual(steps, 5, "Control: 10 m of walking makes about six strides");

            // Pick the front door for 2 s, then finish the job and open it.
            yield return bot.WalkTo(FrontDoorOutside);
            Door front = Door("Front Door");
            yield return Arm(ToolId.LockPick);
            yield return bot.Hold(front.leaf, 2f);
            Assert.GreaterOrEqual(heard.Count(e => e.Source == NoiseSource.Tool), 3, "Control: 2 s of picking is heard every 0.5 s");
            yield return bot.Hold(front.leaf, front.Lock.SecondsWith(inventory.Equipped) + 0.3f);
            Assert.IsFalse(front.Lock.IsLocked, "Control: the pick opened the lock");
            yield return bot.Interact(front.leaf);
            Assert.IsTrue(front.IsOpen, "Control: the door opened");

            // Smash a shop pane with the crowbar.
            yield return bot.WalkTo(StreetAtWindow);
            yield return Arm(ToolId.Crowbar);
            GlassPane pane = GameObject.Find("Level/Security/Alarm/Shop Window East").GetComponent<GlassPane>();
            yield return bot.Hold(pane.pane, ToolCatalog.Get(ToolId.Crowbar).glazingSeconds + 0.1f);
            Assert.IsTrue(pane.Broken, "Control: the pane is smashed");
            yield return bot.Wait(0.5f);

            Assert.AreEqual(heard.Count, played.Count, "One sound per Noise event, no more, no less");
            for (int i = 0; i < heard.Count; i++)
            {
                NoiseEvent e = heard[i];
                Play p = played[i];
                Assert.AreEqual(e.Source, p.e.Source, $"Event {i}: played in order");
                Assert.Less((p.e.Position - e.Position).magnitude, 1e-5f, $"Event {i}: the same event");
                Assert.Less((p.at - e.Position).magnitude, 0.01f, $"Event {i} ({e.Source}): the source sits at the event");
                Assert.AreEqual(e.Radius, p.maxDistance, 1e-4f, $"Event {i} ({e.Source}): maxDistance is the radius");
                Assert.AreEqual(1f, p.spatialBlend, $"Event {i}: fully spatial");
                Assert.IsNotNull(p.clip, $"Event {i} ({e.Source}): a clip");
            }

            string Clips(NoiseSource source) => string.Join(", ", played.Where(p => p.e.Source == source).Select(p => p.clip).Distinct());
            Assert.IsTrue(played.Where(p => p.e.Source == NoiseSource.Footstep).All(p => p.clip.StartsWith("step.paving.")), "Street footsteps: " + Clips(NoiseSource.Footstep));
            Assert.IsTrue(played.Where(p => p.e.Source == NoiseSource.Tool).All(p => p.clip == "tool.pick"), "Picking: " + Clips(NoiseSource.Tool));
            Assert.AreEqual("door.open", played.Single(p => p.e.Source == NoiseSource.Door).clip);
            Assert.AreEqual("glass.smash", played.Single(p => p.e.Source == NoiseSource.Glass).clip);
            Debug.Log($"[DryRun] Audio 1:1: {heard.Count} events, {played.Count} sounds ({steps} steps over 10 m); " +
                      $"voices busy now {AudioDirector.Instance.Noise.Voices}, siren {AudioDirector.Instance.Alarm.SirenOn}");
        }

        [UnityTest]
        public IEnumerator Sound_Is_Silent_Beyond_The_Noise_Radius()
        {
            yield return Load(LevelPhase.Night);
            var (heard, played) = Record();

            // Player acts: walking strides (3.5 m) and lock picking (1 m) at the front door.
            yield return bot.WalkTo(FrontDoorOutside);
            yield return Arm(ToolId.LockPick);
            yield return bot.Hold(Door("Front Door").leaf, 1.2f);
            // The other radii of GDD 5 and 8 through the same path: sprint, cutter, drill, crowbar burst.
            foreach (float radius in new[] { 9f, 2f, 10f, 12f })
                Noise.Emit(new NoiseEvent(bot.Player.transform.position, radius, NoiseSource.Tool, null, true));
            yield return null;

            Assert.IsTrue(played.Any(p => p.e.Source == NoiseSource.Footstep), "Control: footsteps played");
            Assert.IsTrue(played.Any(p => p.e.Source == NoiseSource.Tool && Mathf.Approximately(p.e.Radius, 1f)), "Control: picking played");
            Assert.AreEqual(heard.Count, played.Count);
            foreach (Play p in played)
            {
                float r = p.e.Radius;
                Assert.AreEqual(AudioRolloffMode.Custom, p.mode, $"{p.clip} at radius {r}: custom roll-off");
                Assert.LessOrEqual(Attenuation(p, r), 1e-4f, $"{p.clip}: silent at the radius {r} m");
                Assert.LessOrEqual(Attenuation(p, r * 1.5f), 1e-4f, $"{p.clip}: silent beyond the radius {r} m");
                Assert.Greater(Attenuation(p, r * 0.5f), 0f, $"{p.clip}: audible at half the radius {r} m");
                Assert.AreEqual(1f, Attenuation(p, Mathf.Min(0.25f, r * 0.25f)), 1e-3f, $"{p.clip}: full right next to it");
                // Linear in between: the midpoint of the falling part is at half gain.
                float knee = Mathf.Min(NoiseAudio.FullWithin, r * 0.9f);
                Assert.AreEqual(0.5f, Attenuation(p, (knee + r) * 0.5f), 0.02f, $"{p.clip}: linear fall from {knee} m to {r} m");
            }
        }

        [UnityTest]
        public IEnumerator Footstep_Clip_Follows_The_Floor()
        {
            yield return Load(LevelPhase.Night);
            TestWorld.DisarmAlarm();
            var (_, played) = Record();

            var walks = new (string room, Vector3 from, Vector3 to, Surface surface)[]
            {
                ("Showroom", new Vector3(2f, 0f, 5.5f), new Vector3(8.5f, 0f, 5.5f), Surface.Tile),
                ("Corridor", new Vector3(4.4f, 0f, 7.6f), new Vector3(4.4f, 0f, 13.2f), Surface.Vinyl),
                ("Storage", new Vector3(4.2f, -2.6f, 6.2f), new Vector3(9.2f, -2.6f, 6.2f), Surface.Concrete),
            };

            foreach (var walk in walks)
            {
                yield return TeleportTo(walk.from);
                Assert.AreEqual(walk.room, bot.Room, "Control: the walk starts in " + walk.room);
                played.Clear();
                yield return bot.WalkTo(walk.to);
                Assert.AreEqual(walk.room, bot.Room, "Control: the walk ends in " + walk.room);
                List<string> steps = played.Where(p => p.e.Source == NoiseSource.Footstep).Select(p => p.clip).ToList();
                Assert.GreaterOrEqual(steps.Count, 2, $"Control: footsteps in {walk.room}");
                string prefix = "step." + SurfaceMap.Name(walk.surface) + ".";
                Assert.IsTrue(steps.All(c => c.StartsWith(prefix)), $"{walk.room}: {string.Join(", ", steps)} (want {prefix}*)");
                Assert.AreEqual(walk.surface, SurfaceMap.SurfaceAt(bot.Player.transform.position));
            }

            // The material decides, not the room: a steel plate (an art material, M_ prefix) laid on the showroom floor.
            yield return TeleportTo(new Vector3(5f, 0f, 5.5f));
            Assert.IsTrue(Physics.Raycast(bot.Player.transform.position + Vector3.up * 0.3f, Vector3.down, out RaycastHit hit, 1f,
                ~(1 << PlayerFactory.PlayerLayer), QueryTriggerInteraction.Ignore));
            Renderer floor = hit.collider.GetComponent<Renderer>();
            Assert.IsNotNull(floor, "Control: the showroom floor has a renderer");
            GameObject plate = GameObject.CreatePrimitive(PrimitiveType.Cube);
            cleanup.Add(() => { if (plate != null) UnityEngine.Object.Destroy(plate); });
            plate.transform.position = hit.point + new Vector3(2f, 0.005f, 0f);
            plate.transform.localScale = new Vector3(1.5f, 0.01f, 1.5f);
            plate.GetComponent<Renderer>().sharedMaterial = new Material(floor.sharedMaterial) { name = "M_Traversal" };
            Physics.SyncTransforms();
            Vector3 onPlate = hit.point + new Vector3(2f, 0.01f, 0f);
            Assert.AreEqual("Showroom", RoomVolume.At(onPlate).roomName, "Control: the plate lies in the showroom");
            Assert.AreEqual(Surface.Metal, SurfaceMap.SurfaceAt(onPlate), "A steel plate in the showroom sounds of steel");
            Assert.AreEqual(Surface.Tile, SurfaceMap.SurfaceAt(hit.point), "Beside it, the showroom tile");
        }

        [UnityTest]
        public IEnumerator Siren_Only_While_The_Panel_Sounds()
        {
            yield return Load(LevelPhase.Night);
            AlarmAudio alarm = AudioDirector.Instance.Alarm;
            Assert.IsFalse(alarm.SirenOn, "Control: quiet before any alarm");

            // A silent alarm: no new source at all for 3 s (GDD 13.2: no sound).
            int started = AudioDirector.SourcesStarted;
            heist.RaiseAlarm(AlarmKind.Silent, "test silent alarm", null);
            yield return bot.Wait(3f);
            Assert.AreEqual(HeistState.Phase.Alarm, heist.Current, "Control: the silent alarm was raised");
            Assert.IsFalse(alarm.SirenOn, "A silent alarm has no siren");
            Assert.AreEqual(started, AudioDirector.SourcesStarted, "A silent alarm starts no sound");

            // A loud alarm after it: the siren.
            heist.RaiseAlarm(AlarmKind.Loud, "test loud alarm", null);
            yield return null;
            yield return null;
            Assert.IsTrue(panel.Sounding, "Control: the panel sounds");
            Assert.IsTrue(alarm.SirenOn, "The siren plays while the panel sounds");
            Assert.AreEqual("alarm.siren", alarm.Siren.clip.name);
            Assert.IsTrue(alarm.Siren.loop);
            Keypad keypad = UnityEngine.Object.FindAnyObjectByType<Keypad>();
            Assert.Less((alarm.Siren.transform.position - keypad.transform.position).magnitude, 0.01f, "From the panel's sounder at the keypad");
            Assert.Greater(alarm.Siren.volume, 0f);
            Assert.AreEqual(Application.isBatchMode, alarm.Siren.mute, "Muted exactly when the editor runs in batch mode (the owner's PC)");
            double dsp = AudioSettings.dspTime;
            yield return bot.Wait(0.5f);
            Debug.Log($"[DryRun] Audio device check: siren isPlaying={alarm.Siren.isPlaying}, dspTime advanced " +
                      $"{AudioSettings.dspTime - dsp:0.000} s in 0.5 s game time, output {AudioSettings.outputSampleRate} Hz, " +
                      $"{AudioSettings.GetConfiguration().speakerMode}");

            // Power cut: the panel is dead, so is the siren (GDD 13.3).
            heist.SetPower(false);
            yield return null;
            yield return null;
            Assert.IsFalse(panel.Sounding, "Control: no power, no sounder");
            Assert.IsFalse(alarm.SirenOn, "The siren stops with the power");
        }

        [UnityTest]
        public IEnumerator Keypad_Beeps_During_The_Entry_Delay()
        {
            yield return Load(LevelPhase.Night);
            AlarmAudio alarm = AudioDirector.Instance.Alarm;
            Assert.IsTrue(panel.IsSet, "Control: the panel is set");
            Keypad keypad = UnityEngine.Object.FindAnyObjectByType<Keypad>();

            yield return TeleportTo(BackDoorOutside, 180f);
            Door back = Door("Back Door");
            yield return Arm(ToolId.Crowbar);
            yield return bot.Hold(back.leaf, back.Lock.SecondsWith(inventory.Equipped) + 0.3f);
            Assert.IsFalse(back.Lock.IsLocked, "Control: the crowbar opened the lock");
            Assert.IsFalse(alarm.BeepOn, "No beep before the door opens");
            yield return bot.Interact(back.leaf);
            Assert.IsTrue(back.IsOpen, "Control: the back door is open");
            yield return null;
            Assert.Greater(panel.EntryDelayRemaining, 0f, "Control: the entry delay runs");
            Assert.IsTrue(alarm.BeepOn, "The keypad beeps during the entry delay");
            Assert.AreEqual("alarm.keypad", alarm.Beep.clip.name);
            Assert.IsTrue(alarm.Beep.loop, "Once a second, looped");
            Assert.Less((alarm.Beep.transform.position - keypad.transform.position).magnitude, 0.01f, "At the keypad");
            Assert.AreEqual(1f, alarm.Beep.spatialBlend);

            inventory.KnowsAlarmCode = true;
            yield return bot.WalkTo(KeypadStand);
            Assert.IsTrue(alarm.BeepOn, "Control: still beeping on the way to the keypad");
            Collider pad = keypad.GetComponent<Collider>();
            if (pad == null) pad = keypad.GetComponentInChildren<Collider>();
            yield return bot.Interact(pad);
            yield return null;
            Assert.IsFalse(panel.IsSet, "Control: the code unset the panel");
            Assert.IsFalse(alarm.BeepOn, "The beep stops when the panel is disarmed");
            Assert.IsFalse(alarm.SirenOn, "Control: no siren");
        }

        [UnityTest]
        public IEnumerator Guard_Footsteps_Are_Audible_Within_12_m()
        {
            yield return Load(LevelPhase.Night, guardOnDuty: true);
            Guard guard = GameObject.Find("Level/Security/Guard").GetComponent<Guard>();
            var steps = new List<(Vector3 feet, Vector3 at, float max, string clip, AudioRolloffMode mode, AnimationCurve curve, float min)>();
            Action<Component, AudioSource> onStep = (npc, s) =>
            {
                if (npc == guard)
                    steps.Add((npc.transform.position, s.transform.position, s.maxDistance, s.clip != null ? s.clip.name : null,
                        s.rolloffMode, s.GetCustomCurve(AudioSourceCurveType.CustomRolloff), s.minDistance));
            };
            NpcFootsteps.Stepped += onStep;
            cleanup.Add(() => NpcFootsteps.Stepped -= onStep);

            for (float t = 0f; t < 12f && steps.Count < 3; t += Time.deltaTime) yield return null;
            Assert.GreaterOrEqual(steps.Count, 3, "A walking guard plays footsteps");
            foreach (var s in steps)
            {
                Assert.Less((s.at - s.feet).magnitude, 0.01f, "The step sounds at his feet");
                Assert.AreEqual(NpcFootsteps.Radius, s.max, 1e-4f);
                Assert.AreEqual(AudioRolloffMode.Custom, s.mode);
                Assert.Greater(Attenuation(s.mode, s.curve, s.min, s.max, 11.5f), 0f, "Audible within 12 m");
                Assert.LessOrEqual(Attenuation(s.mode, s.curve, s.min, s.max, 12f), 1e-4f, "Silent from 12 m");
                Assert.IsTrue(s.clip != null && s.clip.StartsWith("step."), "A footstep clip: " + s.clip);
            }
        }

        [UnityTest]
        public IEnumerator Ambience_Follows_The_Phase()
        {
            var level = new Dictionary<LevelPhase, (string street, string building, float loudness)>();
            foreach (LevelPhase phase in new[] { LevelPhase.Day, LevelPhase.Night })
            {
                yield return Load(phase);
                Ambience bed = Ambience.Instance;
                Assert.IsNotNull(bed, phase + ": ambience");
                Assert.AreEqual(phase, bed.Phase);
                Assert.IsTrue(bed.Street.loop && bed.Building.loop, phase + ": looped beds");
                Assert.Greater(bed.Street.volume, 0f, phase + ": the street bed is up");
                level[phase] = (bed.Street.clip.name, bed.Building.clip.name, Rms(bed.Street.clip.name) * bed.StreetGain);
            }

            Assert.AreNotEqual(level[LevelPhase.Day].street, level[LevelPhase.Night].street, "A street bed per phase");
            Assert.AreNotEqual(level[LevelPhase.Day].building, level[LevelPhase.Night].building, "A building bed per phase");
            Assert.Greater(level[LevelPhase.Day].loudness, level[LevelPhase.Night].loudness * 1.5f, "The street is louder by day");

            yield return Load(LevelPhase.Planning);
            Assert.IsNull(Ambience.Instance, "No ambience in the Planning phase");
            Assert.IsTrue(AudioDirector.Instance == null || !AudioDirector.Instance.Ambience.enabled, "The bed component is off");
        }

        static float Rms(string key)
        {
            double sum = 0.0;
            float[] samples = SynthBank.Samples(key);
            foreach (float s in samples) sum += s * s;
            return (float)Math.Sqrt(sum / samples.Length);
        }

        [Test]
        public void Synth_Bank_Is_Deterministic()
        {
            SynthBank.ClearCache();
            var first = new Dictionary<string, uint>();
            var watch = System.Diagnostics.Stopwatch.StartNew();
            foreach (string key in SynthBank.Keys) first[key] = SynthBank.Hash(key);
            double ms = watch.Elapsed.TotalMilliseconds;

            // Disturb every shared random state, then generate again from scratch, in the other order.
            UnityEngine.Random.InitState(12345);
            for (int i = 0; i < 1000; i++) UnityEngine.Random.Range(0f, 1f);
            SynthBank.ClearCache();
            foreach (string key in SynthBank.Keys.Reverse())
                Assert.AreEqual(first[key], SynthBank.Hash(key), key + ": the same samples twice");

            var lines = new List<string>();
            foreach (string key in SynthBank.Keys)
            {
                float[] samples = SynthBank.Samples(key);
                SynthPatch patch = SynthBank.Patch(key);
                float peak = samples.Max(Mathf.Abs);
                Assert.AreEqual(Mathf.RoundToInt(patch.seconds * SynthBank.SampleRate), samples.Length, key + ": length");
                Assert.AreEqual(patch.peak, peak, 1e-3f, key + ": normalised to its patch peak");
                Assert.LessOrEqual(peak, 0.6f + 1e-3f, key + ": conservative peak");
                lines.Add($"{key} {patch.seconds:0.00}s peak {peak:0.00} hash {first[key]:x8}: {patch.imitates}");
            }

            Assert.AreEqual(SynthBank.Keys.Count, first.Values.Distinct().Count(), "Every clip is different (footstep variations too)");
            AudioClip clip = SynthBank.Clip("alarm.siren");
            Assert.IsNotNull(clip, "Control: the audio system makes a clip");
            Assert.AreEqual(1, clip.channels);
            Assert.AreEqual(44100, clip.frequency);
            Debug.Log($"[DryRun] Synth bank: {SynthBank.Keys.Count} clips in {ms:0} ms (hash pass, fresh cache)\n" + string.Join("\n", lines));
        }

        [UnityTest]
        public IEnumerator Master_Volume_Follows_The_Option()
        {
            yield return TestWorld.Empty();
            FirstPersonController player = PlayerFactory.Create(new Vector3(0f, 50f, 0f), 0f);
            cleanup.Add(() => { if (player != null) UnityEngine.Object.DestroyImmediate(player.gameObject); });
            yield return null;
            Assert.IsNotNull(player.GetComponent<AudioDirector>(), "Every player gets the AudioDirector (PlayerPart 300)");
            Assert.AreEqual(GameOptions.MasterVolume, AudioListener.volume, 1e-4f, "Applied at once");

            GameOptions.MasterVolume = 0.3f;
            Assert.AreEqual(0.3f, AudioBus.Volume(Bus.Master), 1e-4f);
            Assert.AreEqual(0.3f, AudioListener.volume, 1e-4f, "AudioListener.volume follows GameOptions.MasterVolume");
            GameOptions.MasterVolume = 0.65f;
            Assert.AreEqual(0.65f, AudioListener.volume, 1e-4f);

            // An empty test world: no mission, no panel, no NPCs. Nothing throws, a noise still plays one sound.
            int played = 0;
            Action<NoiseEvent, AudioSource> count = (e, s) => played++;
            NoiseAudio.Played += count;
            cleanup.Add(() => NoiseAudio.Played -= count);
            Noise.Emit(Vector3.zero, 3f);
            for (int i = 0; i < 10; i++) yield return null;
            Assert.AreEqual(1, played);
            Assert.IsNull(Ambience.Instance, "No ambience without a mission");
            LogAssert.NoUnexpectedReceived();

            GameObject root = player.GetComponent<AudioDirector>().Root;
            GameOptions.ResetToDefaults();
            UnityEngine.Object.Destroy(player.gameObject);
            yield return null;
            yield return null;
            Assert.IsTrue(root == null, "The audio rig goes with the player");
        }
    }
}
