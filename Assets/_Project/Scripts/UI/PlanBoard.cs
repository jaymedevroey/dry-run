using System.Collections.Generic;
using DryRun.Heist;
using DryRun.Player;
using UnityEngine;
using UnityEngine.UIElements;

namespace DryRun.UI
{
    // The plan board (UI_STYLE_GUIDE 6.4): a print of the floor plan drawn from Session.Intel and nothing else, on which
    // the player picks an entry, a getaway spot and a loadout within PlanRules.Budget, and draws a route. On the player;
    // opens itself when the scene loads in the Planning phase. "Start" stores Session.Plan and calls
    // Session.Load(LevelPhase.Night); "Scout again" calls Session.Load(LevelPhase.Day). M3.05, M3.07, M6.08.
    // Logic lives in PlanBoardModel; this class lays it out on UiLayer.Screen and forwards clicks. The Planning phase is
    // the board, so it stays open for every input source (a scripted source reads and drives Model directly).
    [DefaultExecutionOrder(30)]
    public sealed class PlanBoard : MonoBehaviour
    {
        public bool IsOpen { get; private set; }
        public PlanBoardModel Model { get; private set; }

        public bool Drawing;            // route tool: clicks on the plan add route points instead of selecting
        public bool HoverLocked;        // automated captures set the hover through the model; the pointer is ignored

        public VisualElement Root { get; private set; }
        public PlanMap Map { get; private set; }

        FirstPersonController controller;
        int builtCount = -1;
        VisualElement focusRing;

        Label zoomLabel, selTitle, selKind, selFacts, selNone, loadoutHeader, routeHeader, cost, left, ready;
        Button useEntry, useGetaway, drawButton, undoButton, clearButton, startButton;
        VisualElement entryList, getawayList, problems, budget, budgetFill, tabRow;
        StoreyLayout builtStoreys;
        readonly Dictionary<BoardStorey, Button> tabs = new Dictionary<BoardStorey, Button>();
        readonly Dictionary<BoardStorey, Label> tabCounts = new Dictionary<BoardStorey, Label>();
        readonly Dictionary<string, Button> choices = new Dictionary<string, Button>();
        readonly Dictionary<ToolId, Button> tools = new Dictionary<ToolId, Button>();
        readonly List<string> shownProblems = new List<string>();

        void Awake() => controller = GetComponent<FirstPersonController>();

        void Start()
        {
            if (Session.Phase != LevelPhase.Planning)
            {
                enabled = false;
                return;
            }

            Open();
        }

        // Opens the board on the current Session.Intel, with the draft (or the last stored plan) for editing. The sheets
        // are the storeys of the loaded level (StoreyLayout.FromLevel); with no room volume loaded, the default layout.
        public void Open() => Open(StoreyLayout.FromLevel());

        public void Open(StoreyLayout storeys)
        {
            Model = new PlanBoardModel(Session.Intel, storeys);
            IsOpen = true;
            enabled = true;
            if (controller != null) controller.Frozen = true;

            // The board is the whole Planning phase; the pre-heist loadout picker has no place in it.
            var loadout = GetComponent<LoadoutScreen>();
            if (loadout != null) loadout.enabled = false;
            KeyboardMouseInput.SetCursorLocked(false);

            if (Root == null) Build();
            builtCount = -1;
            Ui.Show(Root, true);
            Present();
        }

        void Update()
        {
            if (!IsOpen || Model == null) return;
            // The keyboard source re-locks the cursor on a click; the board holds it free.
            Ui.HoldCursor(controller);
            Present();
            Ui.Focus(Root, ref focusRing);
        }

        // ---- the tree ----

        void Build()
        {
            Ui.Document("Plan Board", transform, UiLayer.Screen, out VisualElement root);
            Root = root;
            root.AddToClassList("plan");
            root.pickingMode = PickingMode.Position;
            Ui.Box("dr-desk", null, root).pickingMode = PickingMode.Ignore;

            VisualElement frame = Ui.Box("plan-frame", "plan-frame", root);

            VisualElement header = Ui.Box("plan-header", "plan-header", frame);
            VisualElement titles = Ui.Box("plan-titles", null, header);
            Ui.Text("dr-title", "PLAN BOARD", "plan-title", titles);
            Ui.Text("dr-body-s dr-text-2 plan-subtitle", Session.Level + "  \u00B7  drawn only from what you have seen", "plan-subtitle", titles);
            Ui.Text("dr-caption dr-text-3 plan-controls", "Wheel zoom  \u00B7  Right-drag pan  \u00B7  Click select", "plan-controls", header);

            VisualElement body = Ui.Box("plan-body", "plan-body", frame);
            VisualElement left = Ui.Box("plan-left", "plan-left", body);

            VisualElement toolbar = Ui.Box("plan-toolbar", "plan-toolbar", left);
            tabRow = Ui.Box("plan-tabs", "plan-tabs", toolbar);

            VisualElement view = Ui.Box("plan-view", "plan-view", toolbar);
            Ui.Btn("plan-zoom-out", "\u2212", "dr-btn dr-btn--ghost plan-view__button", () => Model.ZoomAt(Model.BoardRect.center, 0.8f), view);
            Ui.Btn("plan-zoom-in", "+", "dr-btn dr-btn--ghost plan-view__button", () => Model.ZoomAt(Model.BoardRect.center, 1.25f), view);
            Ui.Btn("plan-fit", "Fit", "dr-btn dr-btn--ghost", () => Model.FitAll(), view);
            zoomLabel = Ui.Text("dr-mono-s dr-text-2 plan-zoom", "100%", "plan-zoom", view);

            Map = new PlanMap(this);
            left.Add(Map);
            BuildLegend(Ui.Box("plan-legend", "plan-legend", left));

            BuildPanel(Ui.Box("dr-panel plan-panel", "plan-panel", body));
        }

        // One tab per sheet, bottom up (the M3 order: Basement, Ground, Roof), named plan-tab-<storey name>. Rebuilt
        // when the board opens on a building with other storeys.
        void BuildTabs()
        {
            if (builtStoreys == Model.Storeys) return;
            builtStoreys = Model.Storeys;
            tabRow.Clear();
            tabs.Clear();
            tabCounts.Clear();
            foreach (BoardStorey storey in Model.Storeys.Storeys)
            {
                BoardStorey s = storey;
                Button tab = Ui.Btn("plan-tab-" + s.Name, "", "dr-tab", () => { Model.Tab = s; Model.HoveredId = null; }, tabRow);
                Ui.Text("plan-tab__name", s.Name, null, tab);
                tabCounts[s] = Ui.Text("dr-mono-s plan-tab__count", "", null, tab);
                tabs[s] = tab;
            }
        }

        void BuildLegend(VisualElement legend)
        {
            void Item(IntelKind kind, string word)
            {
                VisualElement item = Ui.Box("plan-legend__item", null, legend);
                var marker = new Marker(kind);
                marker.AddToClassList("plan-legend__marker");
                item.Add(marker);
                Ui.Text("dr-caption dr-text-2", word, null, item);
            }

            Item(IntelKind.Entry, "Entry");
            Item(IntelKind.Door, "Door");
            Item(IntelKind.Camera, "Camera and sweep");
            Item(IntelKind.Guard, "Guard patrol");
            Item(IntelKind.Sensor, "Alarm sensor");
            Item(IntelKind.Panel, "Alarm panel");
            Item(IntelKind.Maglock, "Maglock");
            Item(IntelKind.Loot, "Loot");
            Item(IntelKind.Safe, "Safe");
            Item(IntelKind.KeyCard, "Key card");
            Item(IntelKind.FuseBox, "Fuse box");
            Item(IntelKind.Note, "Note");
            Item(IntelKind.Getaway, "Getaway");
            Item(IntelKind.HidingSpot, "Hiding spot");

            VisualElement route = Ui.Box("plan-legend__item", null, legend);
            Ui.Box("plan-legend__route", null, route);
            Ui.Text("dr-caption dr-text-2", "Your route", null, route);
            VisualElement unknown = Ui.Box("plan-legend__item", null, legend);
            Ui.Box("plan-legend__unknown", null, unknown);
            Ui.Text("dr-caption dr-text-2", "Not seen", null, unknown);
        }
        // The side panel, in the order of the M3 board: selected, entry, getaway, loadout, route, budget, problems,
        // buttons.
        void BuildPanel(VisualElement panel)
        {
            VisualElement sections = Ui.Box("plan-sections", "plan-sections", panel);

            VisualElement selected = Section(sections, "SELECTED", "plan-selected");
            VisualElement selBody = Ui.Box("plan-selected__body", "plan-selected-body", selected);
            selNone = Ui.Text("dr-body-s dr-text-2 plan-selected__none", "Hover over or click a marker on the plan to read what you know about it.", "plan-selected-none", selBody);
            selTitle = Ui.Text("dr-heading", "", "plan-selected-title", selBody);
            selKind = Ui.Text("dr-caption dr-text-3", "", "plan-selected-kind", selBody);
            selFacts = Ui.Text("dr-body-s dr-text-2 plan-selected__facts", "", "plan-selected-facts", selBody);
            VisualElement useRow = Ui.Box("plan-row", null, selBody);
            useEntry = Ui.Btn("plan-use-entry", "Use as entry", "dr-btn dr-btn--small", () => { if (Model.Selected != null) Model.ChooseEntry(Model.Selected.id); }, useRow);
            useGetaway = Ui.Btn("plan-use-getaway", "Use as getaway", "dr-btn dr-btn--small", () => { if (Model.Selected != null) Model.ChooseGetaway(Model.Selected.id); }, useRow);

            entryList = Ui.Box("plan-grid", "plan-entries", Section(sections, "ENTRY  \u00B7  THE NIGHT STARTS OUTSIDE IT", "plan-entry"));
            getawayList = Ui.Box("plan-grid", "plan-getaways", Section(sections, "GETAWAY  \u00B7  THE VAN WAITS THERE", "plan-getaway"));

            VisualElement loadout = Section(sections, "LOADOUT", "plan-loadout", out loadoutHeader);
            VisualElement toolGrid = Ui.Box("plan-grid", "plan-tools", loadout);
            foreach (ToolDef tool in ToolCatalog.All)
            {
                ToolId id = tool.id;
                Button chip = Ui.Btn("plan-tool-" + id, "", "dr-chip plan-chip", () => Model.ToggleTool(id), toolGrid);
                Ui.Box("dr-check", null, chip);
                Ui.Text("dr-body-s plan-chip__name", tool.name, null, chip);
                Ui.Text("dr-mono-s dr-text-2 plan-chip__slots", tool.slots.ToString(), null, chip);
                Ui.Text("dr-mono-s dr-text-2 plan-chip__price", HeistState.Money(PlanRules.ToolCost(id)), null, chip);
                tools[id] = chip;
            }

            VisualElement route = Section(sections, "ROUTE", "plan-route", out routeHeader);
            VisualElement routeRow = Ui.Box("plan-row", null, route);
            drawButton = Ui.Btn("plan-route-draw", "Draw route", "dr-btn dr-btn--small", () => Drawing = !Drawing, routeRow);
            undoButton = Ui.Btn("plan-route-undo", "Undo point", "dr-btn dr-btn--small", () => Model.RemoveLastRoutePoint(), routeRow);
            clearButton = Ui.Btn("plan-route-clear", "Clear", "dr-btn dr-btn--small", () => Model.ClearRoute(), routeRow);

            VisualElement money = Section(sections, "BUDGET", "plan-budget");
            budget = Ui.Box("dr-budget", "plan-budget-bar", money);
            budgetFill = Ui.Box("dr-budget__fill", null, budget);
            VisualElement figures = Ui.Box("plan-figures", null, money);
            cost = Ui.Text("dr-mono", "", "plan-cost", figures);
            left = Ui.Text("dr-mono", "", "plan-left", figures);

            problems = Ui.Box("dr-problems plan-problems", "plan-problems", sections);
            ready = Ui.Text("dr-body-s dr-text-2", "The plan is ready.", "plan-ready", sections);

            VisualElement buttons = Ui.Box("plan-buttons", "plan-buttons", panel);
            Ui.Btn("plan-scout", "Scout again", "dr-btn", () => Model.ScoutAgain(), buttons);
            startButton = Ui.Btn("plan-start", "Start the heist", "dr-btn dr-btn--primary plan-start", () => Model.Start(), buttons);
        }

        static VisualElement Section(VisualElement parent, string title, string name) => Section(parent, title, name, out _);

        static VisualElement Section(VisualElement parent, string title, string name, out Label header)
        {
            VisualElement section = Ui.Box("plan-section", name, parent);
            header = Ui.Text("dr-section", title, name + "-header", section);
            return section;
        }

        // Entry and getaway rows: rebuilt when the records change (not every frame, so a press is never cut short).
        void BuildChoices()
        {
            entryList.Clear();
            getawayList.Clear();
            choices.Clear();
            Fill(entryList, IntelKind.Entry, "plan-entry:", "No entry seen yet: scout the outside of the building.");
            Fill(getawayList, IntelKind.Getaway, "plan-getaway:", "No getaway spot seen yet: scout the streets around it.");
        }

        void Fill(VisualElement list, IntelKind kind, string prefix, string none)
        {
            bool any = false;
            foreach (IntelRecord record in Model.Known(kind))
            {
                any = true;
                string id = record.id;
                Button row = Ui.Btn(prefix + id, "", "dr-choice plan-choice", () => Choose(kind, id), list);
                Ui.Box("dr-radio", null, row);
                Ui.Text("dr-body-s dr-choice__label", record.label, null, row);
                if (kind == IntelKind.Getaway)
                    Ui.Text("dr-mono-s dr-text-2 plan-choice__price", PlanRules.TryGetawayCost(record, out int price) ? HeistState.Money(price) : "?", null, row);
                choices[id] = row;
            }

            if (!any) Ui.Text("dr-body-s dr-text-3 plan-none", none, null, list);
        }

        void Choose(IntelKind kind, string id)
        {
            if (kind == IntelKind.Entry) Model.ChooseEntry(id);
            else Model.ChooseGetaway(id);
            Model.SelectedId = id;
            IntelRecord record = Model.Intel.Get(id);
            if (record != null) Model.Tab = Model.SheetOf(record);
        }
        // ---- per frame: the panel shows the model; nothing is rebuilt unless the records changed ----

        void Present()
        {
            if (Root == null || Model == null) return;
            BuildTabs();
            if (builtCount != Model.Intel.Count)
            {
                if (builtCount >= 0) Model.Refresh();
                builtCount = Model.Intel.Count;
                BuildChoices();
            }

            foreach (KeyValuePair<BoardStorey, Button> pair in tabs)
            {
                int count = Model.On(pair.Key).Count;
                Ui.Set(tabCounts[pair.Key], count > 0 ? count.ToString() : "nothing seen");
                pair.Value.EnableInClassList("is-selected", Model.Tab == pair.Key);
                Ui.Enable(pair.Value, count > 0 || Model.Tab == pair.Key || Model.LinksOn(pair.Key).Count > 0);
            }

            Ui.Set(zoomLabel, Mathf.RoundToInt(Model.Zoom * 100f) + "%");

            IntelRecord shown = Model.Selected ?? Model.Hovered;
            Ui.Show(selNone, shown == null);
            Ui.Show(selTitle, shown != null);
            Ui.Show(selKind, shown != null);
            Ui.Show(selFacts, shown != null);
            if (shown != null)
            {
                Ui.Set(selTitle, shown.label);
                Ui.Set(selKind, KindName(shown.kind) + (string.IsNullOrEmpty(shown.room) ? "" : "  \u00B7  " + shown.room));
                Ui.Set(selFacts, string.IsNullOrEmpty(shown.facts) ? "No details read yet." : shown.facts);
            }

            IntelRecord sel = Model.Selected;
            Ui.Show(useEntry, sel != null && sel.kind == IntelKind.Entry && Model.Draft.entryId != sel.id);
            Ui.Show(useGetaway, sel != null && sel.kind == IntelKind.Getaway && Model.Draft.getawayId != sel.id);

            foreach (KeyValuePair<string, Button> pair in choices)
                pair.Value.EnableInClassList("is-selected", pair.Key == Model.Draft.entryId || pair.Key == Model.Draft.getawayId);

            Ui.Set(loadoutHeader, $"LOADOUT  \u00B7  SLOTS {Model.SlotsUsed} / {ToolCatalog.SlotBudget}");
            foreach (KeyValuePair<ToolId, Button> pair in tools)
            {
                pair.Value.EnableInClassList("is-checked", Model.Has(pair.Key));
                bool fits = Model.Fits(pair.Key);
                Ui.Enable(pair.Value, fits);
                int slotsLeft = ToolCatalog.SlotBudget - Model.SlotsUsed;
                pair.Value.tooltip = fits ? null : $"Does not fit: {slotsLeft} {(slotsLeft == 1 ? "slot" : "slots")} left";
            }

            int points = Model.Draft.route.Count;
            Ui.Set(routeHeader, $"ROUTE  \u00B7  {points} {(points == 1 ? "POINT" : "POINTS")}, A NOTE TO SELF");
            Ui.Set(drawButton, Drawing ? "Stop drawing" : "Draw route");
            drawButton.EnableInClassList("is-active", Drawing);
            Ui.Enable(undoButton, points > 0);
            Ui.Enable(clearButton, points > 0);

            int spent = Model.Cost;
            int remaining = Model.Left;
            budgetFill.style.width = new Length(Mathf.Clamp01(spent / (float)PlanRules.Budget) * 100f, LengthUnit.Percent);
            budget.EnableInClassList("is-over", remaining < 0);
            Ui.Set(cost, $"Cost {HeistState.Money(spent)} of {HeistState.Money(PlanRules.Budget)}");
            Ui.Set(left, remaining >= 0 ? $"Left {HeistState.Money(remaining)}" : $"Over by {HeistState.Money(-remaining)}");
            left.EnableInClassList("dr-text-alert", remaining < 0);

            List<string> now = Model.Problems;
            bool same = now.Count == shownProblems.Count;
            for (int i = 0; same && i < now.Count; i++) same = now[i] == shownProblems[i];
            if (!same)
            {
                shownProblems.Clear();
                shownProblems.AddRange(now);
                problems.Clear();
                if (now.Count > 0) Ui.Text("dr-caption dr-text-alert plan-problems__head", "Cannot start yet", null, problems);
                foreach (string problem in now)
                {
                    VisualElement line = Ui.Box("dr-problem", null, problems);
                    Ui.Box("dr-problem__mark", null, line);
                    Ui.Text("dr-body-s", problem, null, line);
                }
            }

            Ui.Show(problems, now.Count > 0);
            Ui.Show(ready, now.Count == 0);
            Ui.Enable(startButton, now.Count == 0);

            Map.Sync();
        }

        // ---- names and looks ----

        public static string KindName(IntelKind kind)
        {
            switch (kind)
            {
                case IntelKind.Room: return "Room";
                case IntelKind.Door: return "Door";
                case IntelKind.Entry: return "Entry";
                case IntelKind.Camera: return "Camera";
                case IntelKind.Guard: return "Night guard";
                case IntelKind.Loot: return "Loot";
                case IntelKind.Safe: return "Safe";
                case IntelKind.KeyCard: return "Key card";
                case IntelKind.FuseBox: return "Fuse box";
                case IntelKind.Note: return "Note";
                case IntelKind.Getaway: return "Getaway spot";
                case IntelKind.Sensor: return "Alarm sensor";
                case IntelKind.Panel: return "Alarm panel";
                case IntelKind.Maglock: return "Magnetic lock";
                case IntelKind.HidingSpot: return "Hiding spot";
                default: return kind.ToString();
            }
        }

        public static string GlyphOf(IntelKind kind)
        {
            switch (kind)
            {
                case IntelKind.Entry: return "E";
                case IntelKind.Camera: return "C";
                case IntelKind.Guard: return "P";
                case IntelKind.Loot: return "$";
                case IntelKind.Safe: return "S";
                case IntelKind.KeyCard: return "K";
                case IntelKind.FuseBox: return "F";
                case IntelKind.Note: return "N";
                case IntelKind.Getaway: return "V";
                case IntelKind.Sensor: return "A";
                case IntelKind.Panel: return "#";
                case IntelKind.Maglock: return "M";
                case IntelKind.HidingSpot: return "H";
                default: return "";
            }
        }

        // The four inks of the print (UI_STYLE_GUIDE 3.1, 6.4): red security, blue access, ochre value, graphite
        // structure; rooms and walls in the board ink.
        public static Color KindColor(IntelKind kind)
        {
            switch (kind)
            {
                case IntelKind.Door:
                case IntelKind.Entry:
                case IntelKind.KeyCard:
                case IntelKind.Getaway: return Tokens.BoardBlue;
                case IntelKind.Camera:
                case IntelKind.Guard:
                case IntelKind.Sensor:
                case IntelKind.Panel:
                case IntelKind.Maglock: return Tokens.BoardRed;
                case IntelKind.Loot:
                case IntelKind.Safe: return Tokens.BoardOchre;
                case IntelKind.FuseBox:
                case IntelKind.Note:
                case IntelKind.HidingSpot: return Tokens.BoardGraphite;
                default: return Tokens.BoardInk;
            }
        }
    }
}