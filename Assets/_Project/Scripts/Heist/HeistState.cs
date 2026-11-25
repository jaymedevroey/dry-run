using System.Collections.Generic;
using System.Globalization;
using DryRun.Player;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace DryRun.Heist
{
    public interface IWatcher
    {
        float Meter { get; }
    }

    [DefaultExecutionOrder(-100)]
    public sealed class HeistState : MonoBehaviour
    {
        public enum Phase { Stealth, Alarm, Ended }

        public static HeistState Instance { get; private set; }

        public float policeSeconds = 45f;
        public int lootTotal;
        public Vector3 fuseBoxStand;

        public Phase Current { get; private set; }
        public bool Won { get; private set; }
        public string Outcome { get; private set; }
        public string AlarmReason { get; private set; }
        public int Loot { get; private set; }
        public bool PowerOn { get; private set; } = true;
        public float PoliceTimer { get; private set; }

        public readonly List<IWatcher> Watchers = new List<IWatcher>();
        public readonly List<Guard> Guards = new List<Guard>();

        FirstPersonController player;

        public FirstPersonController Player
        {
            get
            {
                if (player == null) player = GameObject.Find("Player").GetComponent<FirstPersonController>();
                return player;
            }
        }

        public float Awareness
        {
            get
            {
                float highest = 0f;
                foreach (IWatcher watcher in Watchers) highest = Mathf.Max(highest, watcher.Meter);
                return highest;
            }
        }

        void Awake() => Instance = this;

        void Update()
        {
            if (Current == Phase.Alarm)
            {
                PoliceTimer -= Time.deltaTime;
                if (PoliceTimer <= 0f) End(false, "The police arrived before you got out.");
            }
            else if (Current == Phase.Ended && Player.LastInput.restart)
            {
                SceneManager.LoadScene(SceneManager.GetActiveScene().buildIndex);
            }
        }

        public void RaiseAlarm(string reason)
        {
            if (Current != Phase.Stealth) return;
            Current = Phase.Alarm;
            AlarmReason = reason;
            PoliceTimer = policeSeconds;
        }

        public void AddLoot(int value) => Loot += value;

        public void SetPower(bool on)
        {
            if (PowerOn == on) return;
            PowerOn = on;
            if (on) return;
            foreach (Guard guard in Guards) guard.OnPowerCut(fuseBoxStand);
        }

        public void Leave()
        {
            if (Loot > 0) End(true, $"You got away with {Money(Loot)} of {Money(lootTotal)}.");
            else End(false, "You left empty-handed.");
        }

        public void Fail(string outcome) => End(false, outcome);

        public static string Money(int value) => "€" + value.ToString("N0", CultureInfo.InvariantCulture);

        void End(bool won, string outcome)
        {
            if (Current == Phase.Ended) return;
            Current = Phase.Ended;
            Won = won;
            Outcome = outcome;
            Player.Frozen = true;
        }
    }
}
