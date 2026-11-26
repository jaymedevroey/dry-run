using System.Collections.Generic;
using DryRun.Heist;
using DryRun.Level;
using DryRun.Player;
using UnityEngine;
using UnityEngine.UIElements;

namespace DryRun.UI
{
    // The HUD on UiLayer.Hud (UI_STYLE_GUIDE 6.1, 6.2), by Session.Phase.
    // Day: crosshair, prompt, room and zone chip, the warning banner with its countdown and witness, and a toast for
    //      each new piece of intel. Planning: nothing (the plan board owns the screen). The visit-over screen is
    //      VisitOverScreen.
    // Night: crosshair, prompt and hold bar, room name, the status block (loot, load, card, power), the slot strip, the
    //      loud alarm banner and the keypad's entry beep. The end screen is EndScreen. Detection is the feedback layer's.
    // A silent alarm changes nothing (GDD 13.2). The text API below is what tests read; the tree shows exactly it.
    public sealed class Hud : MonoBehaviour
    {
        public float learnedSeconds = 3f;

        // What the day HUD shows, kept as text so it can be checked without drawing.
        public string ZoneLabel { get; private set; }
        public string WarningLine { get; private set; }
        public string LearnedLine { get; private set; }

        // What the night HUD shows, kept as text for the same reason. Null when the line is not on screen.
        public string AlarmLine { get; private set; }
        public string KeypadLine { get; private set; }
        public string EndTitle { get; private set; }
        public string EndText { get; private set; }
        public bool ShowsGameplay => Session.Phase != LevelPhase.Planning;

        // The intel store the Learned line listens to. Session.Begin replaces Session.Intel; this follows it.
        public Intel ListeningTo { get; private set; }

        // The HUD tree (null until built) and whether it is on screen this frame (TDD 8e.5 hide rules).
        public VisualElement Root { get; private set; }
        public bool Visible { get; private set; }

        float learnedTimer;
        FirstPersonController controller;
        Interactor interactor;
        Inventory inventory;
        LoadoutScreen loadoutScreen;

        Label room, zone, loot, load, card, power, alarmHead, alarmBody, keypad, warnHead, warnBody, promptKey, promptVerb,
            holdKey, holdVerb, noise, toastText;
        VisualElement top, status, alarm, warning, crosshair, prompt, hold, holdBar, holdFill, toast, slots;
        readonly List<ToolDef> slotTools = new List<ToolDef>();

        void Awake()
        {
            controller = GetComponent<FirstPersonController>();
            interactor = GetComponent<Interactor>();
            inventory = GetComponent<Inventory>();
            loadoutScreen = GetComponent<LoadoutScreen>();
            Build();
        }

        void OnEnable() => Listen(Session.Intel);

        void OnDisable() => Listen(null);

        void Update()
        {
            if (ListeningTo != Session.Intel) Listen(Session.Intel);

            if (learnedTimer > 0f)
            {
                learnedTimer -= Time.deltaTime;
                if (learnedTimer <= 0f) LearnedLine = null;
            }

            ZoneLabel = null;
            WarningLine = null;
            HeistState heist = HeistState.Instance;
            AlarmLine = Session.Phase == LevelPhase.Night ? AlarmText(heist) : null;
            AlarmPanel panel = AlarmPanel.Instance;
            KeypadLine = Session.Phase == LevelPhase.Night && heist != null && heist.Current != HeistState.Phase.Ended && panel != null
                ? KeypadText(panel.EntryDelayRemaining) : null;
            EndTitle = Session.Phase == LevelPhase.Night && heist != null && heist.Current == HeistState.Phase.Ended ? EndTitleFor(heist.Result) : null;
            EndText = EndTitle != null ? EndTextFor(heist) : null;
            if (Session.Phase == LevelPhase.Day && controller != null)
            {
                ZoneLabel = ZoneName(Recon.ZoneOf(controller.transform.position));
                Recon recon = Recon.Instance;
                if (recon != null && recon.Current == Recon.State.Warned)
                    WarningLine = $"Staff only. Back to a public area in {Mathf.CeilToInt(recon.WarnTimer)} s\nSeen by {Witness(recon)}";
            }

            Present(heist);
        }

        void Listen(Intel intel)
        {
            if (ListeningTo == intel) return;
            if (ListeningTo != null) ListeningTo.Learned -= OnLearned;
            ListeningTo = intel;
            if (ListeningTo != null) ListeningTo.Learned += OnLearned;
        }

        void OnLearned(IntelRecord record)
        {
            LearnedLine = "Learned: " + (string.IsNullOrEmpty(record.label) ? record.kind.ToString() : record.label);
            learnedTimer = learnedSeconds;
        }

        public static string ZoneName(ZoneAccess zone)
        {
            switch (zone)
            {
                case ZoneAccess.Staff: return "Staff only";
                case ZoneAccess.Secure: return "Restricted";
                default: return "Public";
            }
        }

        public static string Witness(Recon recon) => string.IsNullOrEmpty(recon.LastWitness) ? "someone" : recon.LastWitness;

        // GDD 13.2: only a loud alarm is shown. A silent one gives the player no cue.
        public static string AlarmText(HeistState heist)
        {
            if (heist == null || heist.Current != HeistState.Phase.Alarm || heist.Kind != AlarmKind.Loud) return null;
            return string.IsNullOrEmpty(heist.AlarmReason) ? "ALARM" : "ALARM\n" + heist.AlarmReason;
        }

        // GDD 13.3: the keypad beeps for the whole entry delay (an audible cue, written out until there is sound).
        public static string KeypadText(float entryDelayRemaining) => entryDelayRemaining > 0f ? "The keypad is beeping" : null;

        public static string EndTitleFor(RunOutcome result)
        {
            switch (result)
            {
                case RunOutcome.Clean: return "CLEAN GETAWAY";
                case RunOutcome.Hot:
                case RunOutcome.Pursued:
                case RunOutcome.Identified: return "GOT AWAY";
                case RunOutcome.Empty: return "NOTHING TAKEN";
                case RunOutcome.Arrested: return "ARRESTED";
                default: return "NIGHT OVER";
            }
        }

        public static string OutcomeLine(RunOutcome result)
        {
            switch (result)
            {
                case RunOutcome.Clean: return "Clean: no alarm all night.";
                case RunOutcome.Hot: return "Hot: an alarm went off; you were gone before the police arrived.";
                case RunOutcome.Pursued: return "Pursued: the police were on scene but never saw you.";
                case RunOutcome.Identified: return "Identified: an officer saw you drive off.";
                case RunOutcome.Empty: return "Empty: you drove off with nothing.";
                case RunOutcome.Arrested: return "Arrested.";
                default: return "";
            }
        }

        // Outcome line, take of total, heat gained and total (GDD 13.8).
        public static string EndTextFor(HeistState heist)
        {
            string outcome = heist.Result == RunOutcome.Arrested ? "Arrested: " + heist.Outcome : OutcomeLine(heist.Result);
            int take = heist.Result == RunOutcome.Arrested ? 0 : heist.Loot;
            return outcome
                + "\nTake " + HeistState.Money(take) + " of " + HeistState.Money(heist.lootTotal)
                + "\nHeat +" + heist.HeatGained + ", now " + Session.Heat + " of " + EscalationRules.HeatCap;
        }
        // ---- the tree (UI_STYLE_GUIDE 6.1, 6.2) ----

        void Build()
        {
            Ui.Document("HUD", transform, UiLayer.Hud, out VisualElement root);
            Root = root;
            root.AddToClassList("hud");

            VisualElement corner = Ui.Box("hud-corner", "hud-corner", root);
            room = Ui.Text("dr-label dr-text-2 hud-room", "", "hud-room", corner);
            zone = Ui.Text("dr-label hud-zone", "", "hud-zone", corner);

            status = Ui.Box("hud-status", "hud-status", root);
            loot = StatusRow("Loot", "hud-loot");
            load = StatusRow("Load", "hud-load");
            card = StatusRow("Card", "hud-card");
            power = Ui.Text("dr-label dr-text-warn hud-power", "POWER OUT", "hud-power", status);

            top = Ui.Box("hud-top", "hud-top", root);
            alarm = Ui.Box("dr-banner dr-banner--alert", "hud-alarm", top);
            alarmHead = Ui.Text("dr-heading", "", "hud-alarm-head", alarm);
            alarmBody = Ui.Text("dr-body-s", "", "hud-alarm-body", alarm);
            keypad = Ui.Text("dr-body dr-text-warn hud-keypad", "", "hud-keypad", top);
            warning = Ui.Box("dr-banner dr-banner--warn", "hud-warning", top);
            warnHead = Ui.Text("dr-heading", "", "hud-warning-head", warning);
            warnBody = Ui.Text("dr-body-s", "", "hud-warning-body", warning);

            crosshair = Ui.Box("hud-crosshair", "hud-crosshair", root);

            VisualElement centre = Ui.Box("hud-centre", "hud-centre", root);
            prompt = Ui.Box("dr-prompt", "hud-prompt", centre);
            promptKey = Ui.Text("dr-key", "E", "hud-prompt-key", prompt);
            promptVerb = Ui.Text("dr-body dr-prompt__verb", "", "hud-prompt-verb", prompt);
            hold = Ui.Box("dr-prompt hud-hold-prompt", "hud-hold-prompt", centre);
            holdKey = Ui.Text("dr-key", "E", "hud-hold-key", hold);
            holdVerb = Ui.Text("dr-body dr-prompt__verb", "", "hud-hold-verb", hold);
            holdBar = Ui.Box("dr-hold", "hud-hold", centre);
            holdFill = Ui.Box("dr-hold__fill", "hud-hold-fill", holdBar);
            noise = Ui.Text("dr-caption dr-text-2 hud-noise", "", "hud-noise", centre);

            toast = Ui.Box("dr-toast", "hud-toast", root);
            Ui.Box("dr-toast__bar", null, toast);
            toastText = Ui.Text("dr-body-s dr-toast__text", "", "hud-toast-text", toast);

            slots = Ui.Box("dr-slots hud-slots", "hud-slots", root);

            foreach (VisualElement e in new[] { zone, status, alarm, keypad, warning, prompt, hold, holdBar, noise, slots })
                Ui.Show(e, false);
            Ui.Show(root, false);
        }

        Label StatusRow(string key, string name)
        {
            VisualElement row = Ui.Box("hud-status-row", name + "-row", status);
            Ui.Text("dr-label dr-text-2 hud-status-key", key.ToUpperInvariant(), null, row);
            return Ui.Text("dr-mono hud-status-value", "", name, row);
        }

        void Present(HeistState heist)
        {
            if (Root == null) return;
            bool night = Session.Phase == LevelPhase.Night;
            bool day = Session.Phase == LevelPhase.Day;
            Recon recon = Recon.Instance;
            Visible = ShowsGameplay
                && !(heist != null && heist.Current == HeistState.Phase.Ended)
                && !(day && recon != null && recon.Over)
                && Time.timeScale > 0f
                && !(loadoutScreen != null && loadoutScreen.IsOpen);
            Ui.Show(Root, Visible);
            if (!Visible) return;

            RoomVolume here = controller != null ? RoomVolume.At(controller.transform.position) : null;
            Ui.Set(room, here != null ? here.roomName.ToUpperInvariant() : "");
            Ui.Show(room, here != null);

            Ui.Show(zone, day && ZoneLabel != null);
            if (day && ZoneLabel != null)
            {
                Ui.Set(zone, ZoneLabel.ToUpperInvariant());
                zone.EnableInClassList("is-staff", ZoneLabel == ZoneName(ZoneAccess.Staff));
                zone.EnableInClassList("is-restricted", ZoneLabel == ZoneName(ZoneAccess.Secure));
            }

            bool showStatus = night && heist != null;
            Ui.Show(status, showStatus);
            if (showStatus)
            {
                Ui.Set(loot, HeistState.Money(heist.Loot) + " / " + HeistState.Money(heist.lootTotal));
                Ui.Show(load.parent, inventory != null);
                Ui.Show(card.parent, inventory != null);
                if (inventory != null)
                {
                    Ui.Set(load, inventory.Load.ToString("0.#", System.Globalization.CultureInfo.InvariantCulture)
                        + " (" + Mathf.RoundToInt(inventory.SpeedMultiplier * 100f) + "%)");
                    Ui.Set(card, inventory.KeyLevel > 0 ? "Level " + inventory.KeyLevel : "None");
                }

                Ui.Show(power, !heist.PowerOn);
            }

            Banner(alarm, alarmHead, alarmBody, night ? AlarmLine : null);
            Ui.Show(keypad, KeypadLine != null);
            Ui.Set(keypad, KeypadLine);
            Banner(warning, warnHead, warnBody, day ? WarningLine : null);

            PresentPrompt();
            PresentSlots(night);

            bool learned = LearnedLine != null;
            if (learned) Ui.Set(toastText, LearnedLine);
            Ui.Reveal(toast, learned);
        }

        static void Banner(VisualElement banner, Label head, Label body, string line)
        {
            Ui.Show(banner, line != null);
            Ui.Reveal(banner, line != null);
            if (line == null) return;
            int split = line.IndexOf('\n');
            Ui.Set(head, split < 0 ? line : line.Substring(0, split));
            Ui.Set(body, split < 0 ? "" : line.Substring(split + 1));
            Ui.Show(body, split >= 0);
        }

        // The prompt under the crosshair: a key cap and the verb. Interactables write "E: ..." or "Hold E: ..."
        // themselves; the key cap carries the E, so the line keeps the verb.
        void PresentPrompt()
        {
            string text = interactor != null ? interactor.Prompt : null;
            string holdText = interactor != null ? interactor.HoldPrompt : null;
            Ui.Show(prompt, !string.IsNullOrEmpty(text));
            if (!string.IsNullOrEmpty(text))
            {
                Ui.Set(promptVerb, Verb(text));
                string lower = text.ToLowerInvariant();
                prompt.EnableInClassList("is-blocked", lower.Contains("locked") || lower.Contains("held shut"));
            }

            bool holding = !string.IsNullOrEmpty(holdText);
            Ui.Show(hold, holding);
            Ui.Show(holdBar, holding);
            ToolDef tool = inventory != null ? inventory.Equipped : null;
            Ui.Show(noise, holding && tool != null);
            if (!holding) return;
            Ui.Set(holdVerb, Verb(holdText));
            holdBar.EnableInClassList("is-holding", interactor.IsHolding);
            holdFill.style.width = new Length((interactor.IsHolding ? interactor.HoldProgress : 0f) * 100f, LengthUnit.Percent);
            if (tool == null) return;
            string reach = tool.noiseRadius.ToString("0", System.Globalization.CultureInfo.InvariantCulture);
            Ui.Set(noise, tool.continuousNoise ? $"Heard within {reach} m while you work" : $"One burst heard within {reach} m when it gives");
        }

        public static string Verb(string prompt)
        {
            if (string.IsNullOrEmpty(prompt)) return "";
            if (prompt.StartsWith("Hold E: ")) return "Hold: " + prompt.Substring(8);
            if (prompt.StartsWith("E: ")) prompt = prompt.Substring(3);
            return prompt.Length > 0 ? char.ToUpperInvariant(prompt[0]) + prompt.Substring(1) : prompt;
        }

        // Bottom centre: one cell per loadout slot, number key cap and tool name, the equipped one marked.
        void PresentSlots(bool night)
        {
            bool show = night && inventory != null && inventory.Loadout.Count > 0;
            Ui.Show(slots, show);
            if (!show) return;
            bool same = slotTools.Count == inventory.Loadout.Count;
            for (int i = 0; same && i < slotTools.Count; i++) same = slotTools[i] == inventory.Loadout[i];
            if (!same)
            {
                slots.Clear();
                slotTools.Clear();
                for (int i = 0; i < inventory.Loadout.Count; i++)
                {
                    ToolDef tool = inventory.Loadout[i];
                    slotTools.Add(tool);
                    VisualElement cell = Ui.Box("dr-slot", "hud-slot-" + (i + 1), slots);
                    Ui.Text("dr-key", (i + 1).ToString(), null, cell);
                    Ui.Text("dr-body-s", tool.name, null, cell);
                }
            }

            for (int i = 0; i < slotTools.Count; i++)
                slots[i].EnableInClassList("is-equipped", inventory.Equipped == slotTools[i]);
        }
    }
}