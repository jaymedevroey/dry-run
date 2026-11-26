using DryRun.Heist;
using UnityEngine;

namespace DryRun.Level
{
    // M6.04: a light fitting or LED driven by the building's state (ART_BIBLE 5.2, 5.3). Everything on the mains goes
    // out with the power except the battery-backed exit signs. A silent alarm changes no light (GDD 13.2): nothing here
    // reads the alarm kind except through AlarmPanel.Sounding, which only a loud alarm sets.
    public sealed class Practical : MonoBehaviour
    {
        public enum Kind
        {
            Mains,      // a fitting on the building's power, on in the phases it is set for
            ExitSign,   // battery-backed: always on
            Standby,    // a standby LED (kettle, monitor): on while the power is on
            PanelLed,   // on while the alarm panel has power
            KeypadLed,  // on while the panel has power; blinks during the entry delay
            Strobe,     // the bell box strobe: flashes while the loud alarm sounds
            PoliceBar,  // the patrol car's light bar: two lights alternating from police stage 1
        }

        public const float BlinkHz = 2f;

        public Kind kind;
        public bool day = true, night = true;     // Mains: the phases it is switched on in (Planning counts as night)
        public Light[] lights;                    // PoliceBar: two, alternating
        public Renderer[] emitters;               // PoliceBar: one per light
        public Material onMaterial, offMaterial;

        // The condition the practical shows holds (power on, entry delay running, alarm sounding, police on site).
        public bool Active { get; private set; }
        // It shows light this frame (a blinking LED is Active and not always Lit).
        public bool Lit { get; private set; }
        public int Toggles { get; private set; }

        float clock;
        int shown = -1;

        void Start() => Refresh(0f);

        void Update() => Refresh(Time.deltaTime);

        void Refresh(float dt)
        {
            HeistState heist = HeistState.Instance;
            AlarmPanel panel = AlarmPanel.Instance;
            bool power = heist == null || heist.PowerOn;
            bool panelPower = panel != null ? panel.Powered : power;
            int state;

            switch (kind)
            {
                case Kind.ExitSign:
                    Active = true;
                    Lit = true;
                    break;
                case Kind.Mains:
                    Active = power && (Session.Phase == LevelPhase.Day ? day : night);
                    Lit = Active;
                    break;
                case Kind.Standby:
                    Active = power;
                    Lit = power;
                    break;
                case Kind.PanelLed:
                    Active = panelPower;
                    Lit = panelPower;
                    break;
                case Kind.KeypadLed:
                    Active = panel != null && panel.EntryDelayRemaining > 0f;
                    clock = Active ? clock + dt : 0f;
                    Lit = panelPower && (!Active || Blink(clock));
                    break;
                case Kind.Strobe:
                    Active = panel != null && panel.Sounding;
                    clock = Active ? clock + dt : 0f;
                    Lit = Active && Blink(clock);
                    break;
                case Kind.PoliceBar:
                    Active = PoliceResponse.Instance != null && PoliceResponse.Instance.Stage >= 1;
                    clock = Active ? clock + dt : 0f;
                    Lit = Active;
                    if (Active) AddTorchCones();
                    break;
            }

            // PoliceBar: state 1 or 2 is the light that shows; everything else: 1 lit, 0 dark.
            state = kind == Kind.PoliceBar ? (Lit ? (Blink(clock) ? 1 : 2) : 0) : (Lit ? 1 : 0);
            if (state == shown) return;
            if (shown >= 0) Toggles++;
            shown = state;
            Show(state);
        }

        static bool Blink(float t) => Mathf.Repeat(t * BlinkHz, 1f) < 0.5f;

        void Show(int state)
        {
            for (int i = 0; lights != null && i < lights.Length; i++)
                if (lights[i] != null) lights[i].enabled = kind == Kind.PoliceBar ? state == i + 1 : state == 1;
            for (int i = 0; emitters != null && i < emitters.Length; i++)
            {
                if (emitters[i] == null) continue;
                bool on = kind == Kind.PoliceBar ? state == i + 1 : state == 1;
                Material material = on ? onMaterial : offMaterial;
                if (material != null) emitters[i].sharedMaterial = material;
            }
        }

        // Police officers are spawned at runtime with a torch; their beams get a cone like the guard's.
        static void AddTorchCones()
        {
            PoliceResponse police = PoliceResponse.Instance;
            foreach (PoliceOfficer officer in police.Officers)
            {
                if (officer == null || officer.eye == null) continue;
                Light torch = officer.eye.GetComponent<Light>();
                if (torch != null && torch.GetComponent<BeamCone>() == null) torch.gameObject.AddComponent<BeamCone>();
            }
        }
    }
}