using System.Collections.Generic;
using DryRun.Heist;
using DryRun.Player;
using UnityEngine;

namespace DryRun.UI
{
    // The plan board: a blueprint drawn from Session.Intel and nothing else, on which the player picks an entry, a
    // getaway spot and a loadout within PlanRules.Budget, and draws a route. On the player; opens itself when the
    // scene loads in the Planning phase. "Start" stores Session.Plan and calls Session.Load(LevelPhase.Night);
    // "Scout again" calls Session.Load(LevelPhase.Day). M3.05, M3.07.
    // Logic lives in PlanBoardModel; this class lays it out in IMGUI (placeholder look until the UI pass) and forwards clicks.
    [DefaultExecutionOrder(30)]
    public sealed class PlanBoard : MonoBehaviour
    {
        public bool IsOpen { get; private set; }
        public PlanBoardModel Model { get; private set; }

        public bool Drawing;            // route tool: clicks on the plan add route points instead of selecting
        public bool HoverLocked;        // automated captures set the hover through the model; the mouse is ignored

        const float PanelWidth = 392f;
        const float Pad = 16f;

        static readonly Color Back = new Color(0.035f, 0.05f, 0.08f, 1f);
        static readonly Color Paper = new Color(0.07f, 0.16f, 0.29f, 1f);
        static readonly Color GridMinor = new Color(1f, 1f, 1f, 0.05f);
        static readonly Color GridMajor = new Color(1f, 1f, 1f, 0.12f);
        static readonly Color Wall = new Color(0.78f, 0.9f, 1f, 0.95f);
        static readonly Color RoomFill = new Color(0.55f, 0.75f, 1f, 0.07f);
        static readonly Color RoomText = new Color(0.78f, 0.9f, 1f, 0.85f);
        static readonly Color DoorColor = new Color(1f, 0.62f, 0.25f);
        static readonly Color EntryColor = new Color(0.32f, 0.88f, 0.45f);
        static readonly Color CameraColor = new Color(1f, 0.32f, 0.3f);
        static readonly Color GuardColor = new Color(0.86f, 0.5f, 1f);
        static readonly Color LootColor = new Color(1f, 0.8f, 0.28f);
        static readonly Color CardColor = new Color(0.42f, 0.72f, 1f);
        static readonly Color FuseColor = new Color(1f, 0.95f, 0.4f);
        static readonly Color NoteColor = new Color(0.92f, 0.92f, 0.92f);
        static readonly Color GetawayColor = new Color(0.25f, 0.85f, 0.85f);
        static readonly Color AlarmColor = new Color(1f, 0.42f, 0.62f);      // M4: sensors, the panel and keypad
        static readonly Color MaglockColor = new Color(0.62f, 0.62f, 1f);
        static readonly Color HideColor = new Color(0.55f, 0.85f, 0.55f);
        static readonly Color RouteColor = new Color(1f, 1f, 1f, 0.95f);
        static readonly Color Problem = new Color(1f, 0.45f, 0.4f);
        static readonly Color Muted = new Color(0.7f, 0.76f, 0.84f);

        FirstPersonController controller;
        bool dragged;
        GUIStyle hint, title, heading, body, small, smallCentre, glyph, mapLabel, roomLabel, button, tab, tabOn, tipTitle, problemStyle;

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

        // Opens the board on the current Session.Intel, with the draft (or the last stored plan) for editing.
        public void Open()
        {
            Model = new PlanBoardModel(Session.Intel);
            IsOpen = true;
            enabled = true;
            if (controller != null) controller.Frozen = true;

            // The board is the whole Planning phase; the pre-heist loadout picker has no place in it.
            var loadout = GetComponent<LoadoutScreen>();
            if (loadout != null) loadout.enabled = false;
            KeyboardMouseInput.SetCursorLocked(false);
        }

        void Update()
        {
            // The keyboard source re-locks the cursor on a click; the board needs it free.
            if (IsOpen) KeyboardMouseInput.SetCursorLocked(false);
        }

        void OnGUI()
        {
            if (!IsOpen || Model == null) return;
            Styles();
            GUI.depth = -100;

            float scale = Screen.height / 720f;
            GUI.matrix = Matrix4x4.Scale(new Vector3(scale, scale, 1f));
            float width = Screen.width / scale;
            float height = Screen.height / scale;

            BoardDraw.Fill(new Rect(0f, 0f, width, height), Back);
            GUI.Label(new Rect(Pad, 10f, 600f, 36f), "PLAN BOARD", title);
            GUI.Label(new Rect(Pad + 190f, 18f, 600f, 24f), Session.Level + "  ·  drawn only from what you have seen", small);

            var map = new Rect(Pad, 96f, width - PanelWidth - Pad * 3f, height - 96f - 58f);
            Model.SetBoardRect(new Rect(map.x + 8f, map.y + 8f, map.width - 16f, map.height - 16f));
            Tabs(new Rect(map.x, 54f, map.width, 34f));
            HandleMouse(map);

            BoardDraw.Fill(map, Paper);
            BoardDraw.Clip = map;
            Grid(map);
            DrawStorey();
            BoardDraw.Clip = null;
            ViewControls(map);
            if (Drawing) GUI.Label(new Rect(map.x + 10f, map.y + 8f, map.width - 20f, 20f), "Route tool: click to add a point, right click removes the last one.", small);
            if (Model.On(Model.Tab).Count == 0)
                GUI.Label(new Rect(map.x, map.center.y - 14f, map.width, 28f), "Nothing seen on this floor yet.", smallCentre);
            ScaleBar(map);
            Legend(new Rect(map.x, map.yMax + 6f, map.width, 44f));

            Panel(new Rect(width - PanelWidth - Pad, 54f, PanelWidth, height - 54f - Pad));
            Tooltip(width, height);
        }

        void HandleMouse(Rect map)
        {
            Event e = Event.current;
            bool inside = Model.BoardRect.Contains(e.mousePosition);
            if (e.type == EventType.ScrollWheel && inside)
            {
                Model.ZoomAt(e.mousePosition, e.delta.y < 0f ? 1.25f : 0.8f);
                e.Use();
            }
            else if (e.type == EventType.MouseDown && inside)
            {
                if (e.button == 0)
                {
                    if (Drawing) Model.AddRoutePoint(e.mousePosition);
                    else Model.Click(e.mousePosition);
                }

                dragged = false;
                e.Use();
            }
            else if (e.type == EventType.MouseDrag && inside && (e.button == 2 || (e.button == 1 && !Drawing) || (e.button == 1 && dragged)))
            {
                Model.PanBy(e.delta);
                dragged = true;
                e.Use();
            }
            else if (e.type == EventType.MouseDrag && inside && e.button == 1 && Drawing && e.delta.sqrMagnitude > 4f)
            {
                Model.PanBy(e.delta);
                dragged = true;
                e.Use();
            }
            else if (e.type == EventType.MouseUp && inside && e.button == 1)
            {
                if (Drawing && !dragged) Model.RemoveLastRoutePoint();
                dragged = false;
                e.Use();
            }

            if (e.type == EventType.Repaint && !HoverLocked)
            {
                IntelRecord hit = inside ? Model.HitTest(e.mousePosition) : null;
                Model.HoveredId = hit != null ? hit.id : null;
            }
        }

        // Zoom controls sit in the tab row, right of the storey tabs, so they never cover the plan.
        void ViewControls(Rect map)
        {
            float x = map.xMax - 200f;
            float y = 58f;
            GUI.Label(new Rect(map.xMax - 420f, 22f, 420f, 20f), "Mouse wheel: zoom   Right-drag: pan   Click: select", hint);
            if (GUI.Button(new Rect(x, y, 32f, 26f), "-", button)) Model.ZoomAt(Model.BoardRect.center, 0.8f);
            if (GUI.Button(new Rect(x + 36f, y, 32f, 26f), "+", button)) Model.ZoomAt(Model.BoardRect.center, 1.25f);
            if (GUI.Button(new Rect(x + 72f, y, 60f, 26f), "Fit", button)) Model.FitAll();
            GUI.Label(new Rect(x + 140f, y + 5f, 60f, 20f), Mathf.RoundToInt(Model.Zoom * 100f) + "%", small);
        }

        bool Detailed => Model.PixelsPerMetre >= 34f;

        void Glyph(Vector2 p, string text)
        {
            if (!string.IsNullOrEmpty(text) && BoardDraw.Shows(p)) GUI.Label(new Rect(p.x - 10f, p.y - 10f, 20f, 20f), text, glyph);
        }

        // ---- the plan ----

        void Tabs(Rect area)
        {
            float x = area.x;
            foreach (BoardStorey storey in new[] { BoardStorey.Basement, BoardStorey.Ground, BoardStorey.Roof })
            {
                int count = Model.On(storey).Count;
                string label = storey + (count > 0 ? "  (" + count + ")" : "  (nothing seen)");
                if (GUI.Button(new Rect(x, area.y, 190f, area.height), label, Model.Tab == storey ? tabOn : tab))
                {
                    Model.Tab = storey;
                    Model.HoveredId = null;
                }

                x += 196f;
            }
        }

        void Grid(Rect map)
        {
            Rect world = Model.WorldRect;
            for (int x = Mathf.CeilToInt(world.xMin); x <= Mathf.FloorToInt(world.xMax); x++)
            {
                float bx = Model.WorldToBoard(new Vector3(x, 0f, 0f)).x;
                if (bx < map.x || bx > map.xMax) continue;
                BoardDraw.Fill(new Rect(bx, map.y, 1f, map.height), x % 5 == 0 ? GridMajor : GridMinor);
            }

            for (int z = Mathf.CeilToInt(world.yMin); z <= Mathf.FloorToInt(world.yMax); z++)
            {
                float by = Model.WorldToBoard(new Vector3(0f, 0f, z)).y;
                if (by < map.y || by > map.yMax) continue;
                BoardDraw.Fill(new Rect(map.x, by, map.width, 1f), z % 5 == 0 ? GridMajor : GridMinor);
            }
        }

        void DrawStorey()
        {
            IReadOnlyList<IntelRecord> records = Model.On(Model.Tab);
            foreach (IntelRecord record in records)
                if (record.kind == IntelKind.Room && PlanBoardModel.IsRoomShape(record)) DrawRoom(record);
            foreach (IntelRecord record in records)
                if (record.kind == IntelKind.Camera) Wedge(record);
            foreach (IntelRecord record in records)
                if (record.kind == IntelKind.Guard) GuardRoute(record);
            RouteLines();
            foreach (IntelRecord record in records)
                if (record.kind != IntelKind.Room && record.kind != IntelKind.Guard) Marker(record);
            foreach (IntelRecord record in records)
                if (record.kind == IntelKind.Guard) Marker(record);
            Highlights();
            RoutePoints();
        }

        void DrawRoom(IntelRecord room)
        {
            Rect rect = Model.RoomRect(room);
            BoardDraw.Fill(rect, RoomFill);
            BoardDraw.Outline(rect, 2f, Wall);
            if (room.id == Model.SelectedId || room.id == Model.HoveredId)
                BoardDraw.Outline(new Rect(rect.x - 2f, rect.y - 2f, rect.width + 4f, rect.height + 4f), 2f, room.id == Model.SelectedId ? Color.white : new Color(1f, 1f, 1f, 0.5f));

            // The name goes in the visible top-left corner, and only where it fits inside the outline.
            Rect map = BoardDraw.Clip ?? rect;
            Rect seen = Rect.MinMaxRect(Mathf.Max(rect.xMin, map.xMin), Mathf.Max(rect.yMin, map.yMin), Mathf.Min(rect.xMax, map.xMax), Mathf.Min(rect.yMax, map.yMax));
            if (seen.width <= 0f || seen.height <= 0f || string.IsNullOrEmpty(room.label)) return;
            float textWidth = roomLabel.CalcSize(new GUIContent(room.label)).x;
            float longestWord = 0f;
            foreach (string word in room.label.Split(' ')) longestWord = Mathf.Max(longestWord, roomLabel.CalcSize(new GUIContent(word)).x);
            float lines = textWidth + 8f <= seen.width ? 1f : 2f;
            if (longestWord + 8f > seen.width || seen.height < 18f * lines + 4f) return;
            GUI.Label(new Rect(seen.x + 4f, seen.y + 3f, seen.width - 8f, 18f * lines), room.label, roomLabel);
        }

        void Wedge(IntelRecord camera)
        {
            if (camera.path == null || camera.path.Length < 2) return;
            Vector2 centre = Model.WorldToBoard(camera.position);
            Vector2 a = Model.WorldToBoard(camera.path[0]) - centre;
            Vector2 b = Model.WorldToBoard(camera.path[camera.path.Length - 1]) - centre;
            float from = Mathf.Atan2(a.y, a.x);
            float span = Mathf.DeltaAngle(from * Mathf.Rad2Deg, Mathf.Atan2(b.y, b.x) * Mathf.Rad2Deg) * Mathf.Deg2Rad;
            float ra = a.magnitude, rb = b.magnitude;
            int steps = Mathf.Clamp(Mathf.CeilToInt(Mathf.Abs(span) * Mathf.Max(ra, rb) / 2.5f), 2, 240);
            var fill = new Color(CameraColor.r, CameraColor.g, CameraColor.b, 0.07f);
            Vector2 previous = centre + a;
            for (int i = 0; i <= steps; i++)
            {
                float t = i / (float)steps;
                float angle = from + span * t;
                Vector2 edge = centre + new Vector2(Mathf.Cos(angle), Mathf.Sin(angle)) * Mathf.Lerp(ra, rb, t);
                BoardDraw.Line(centre, edge, 3f, fill);
                if (i > 0) BoardDraw.Line(previous, edge, 1.5f, new Color(CameraColor.r, CameraColor.g, CameraColor.b, 0.7f));
                previous = edge;
            }

            var side = new Color(CameraColor.r, CameraColor.g, CameraColor.b, 0.7f);
            BoardDraw.Line(centre, centre + a, 1.5f, side);
            BoardDraw.Line(centre, centre + b, 1.5f, side);
        }

        void GuardRoute(IntelRecord guard)
        {
            if (guard.path == null || guard.path.Length < 2) return;
            for (int i = 0; i < guard.path.Length; i++)
            {
                Vector3 wa = guard.path[i], wb = guard.path[(i + 1) % guard.path.Length];
                if (PlanBoardModel.StoreyOf(wa.y) != Model.Tab || PlanBoardModel.StoreyOf(wb.y) != Model.Tab) continue;
                Vector2 a = Model.WorldToBoard(wa), b = Model.WorldToBoard(wb);
                bool closing = i == guard.path.Length - 1;
                if (closing) BoardDraw.Dashed(a, b, 2.5f, 6f, GuardColor);
                else BoardDraw.Line(a, b, 2.5f, GuardColor);
                BoardDraw.Arrow(a, Vector2.Lerp(a, b, 0.55f), 9f, 2.5f, GuardColor);
            }

            for (int i = 0; i < guard.path.Length; i++)
                if (PlanBoardModel.StoreyOf(guard.path[i].y) == Model.Tab) BoardDraw.Dot(Model.WorldToBoard(guard.path[i]), 4f, GuardColor);
        }

        void RouteLines()
        {
            List<Vector3> route = Model.Draft.route;
            for (int i = 0; i + 1 < route.Count; i++)
                if (PlanBoardModel.StoreyOf(route[i].y) == Model.Tab && PlanBoardModel.StoreyOf(route[i + 1].y) == Model.Tab)
                {
                    BoardDraw.Line(Model.WorldToBoard(route[i]), Model.WorldToBoard(route[i + 1]), 6f, new Color(0f, 0f, 0f, 0.55f));
                    BoardDraw.Line(Model.WorldToBoard(route[i]), Model.WorldToBoard(route[i + 1]), 3f, RouteColor);
                }
        }

        void RoutePoints()
        {
            List<Vector3> route = Model.Draft.route;
            for (int i = 0; i < route.Count; i++)
            {
                if (PlanBoardModel.StoreyOf(route[i].y) != Model.Tab) continue;
                Vector2 p = Model.WorldToBoard(route[i]);
                BoardDraw.Dot(p, 8f, RouteColor);
                Glyph(p, (i + 1).ToString());
            }
        }

        void Marker(IntelRecord record)
        {
            Vector2 p = Model.WorldToBoard(record.position);
            if (record.kind == IntelKind.Guard && record.path != null && record.path.Length > 0 && PlanBoardModel.StoreyOf(record.path[0].y) == Model.Tab)
                p = Model.WorldToBoard(record.path[0]);
            switch (record.kind)
            {
                case IntelKind.Door:
                    var square = new Rect(p.x - 5f, p.y - 5f, 10f, 10f);
                    if (record.facts != null) BoardDraw.Fill(square, DoorColor);
                    else { BoardDraw.Fill(square, Paper); BoardDraw.Outline(square, 2f, DoorColor); }
                    break;
                case IntelKind.Safe:
                    BoardDraw.Fill(new Rect(p.x - 8f, p.y - 8f, 16f, 16f), LootColor);
                    Glyph(p, "S");
                    if (Detailed) Tag(p, record.label, 10f);
                    break;
                case IntelKind.FuseBox:
                    BoardDraw.Fill(new Rect(p.x - 7f, p.y - 7f, 14f, 14f), FuseColor);
                    Glyph(p, "F");
                    if (Detailed) Tag(p, record.label, 9f);
                    break;
                default:
                    Disc(p, record);
                    break;
            }
        }

        void Disc(Vector2 p, IntelRecord record)
        {
            float radius = record.kind == IntelKind.Entry || record.kind == IntelKind.Getaway ? 10f : 8f;
            BoardDraw.Dot(p, radius + 1.5f, new Color(0f, 0f, 0f, 0.6f));
            BoardDraw.Dot(p, radius, KindColor(record.kind));
            Glyph(p, GlyphOf(record.kind));
            switch (record.kind)
            {
                case IntelKind.Entry:
                case IntelKind.Guard:
                    Tag(p, record.label, radius + 1f);
                    break;
                case IntelKind.KeyCard:
                case IntelKind.Note:
                case IntelKind.Sensor:
                case IntelKind.Panel:
                case IntelKind.Maglock:
                case IntelKind.HidingSpot:
                    if (Detailed) Tag(p, record.label, radius + 1f);
                    break;
                case IntelKind.Getaway:
                    Tag(p, record.label + (PlanRules.TryGetawayCost(record, out int price) ? "  " + HeistState.Money(price) : "  price unknown"), radius + 1f);
                    break;
                case IntelKind.Loot:
                    if (Detailed) Tag(p, string.IsNullOrEmpty(record.facts) ? record.label : record.facts, radius + 1f);
                    break;
            }
        }

        void Tag(Vector2 p, string text, float offset)
        {
            if (string.IsNullOrEmpty(text) || !BoardDraw.Shows(p)) return;
            var rect = new Rect(p.x + offset + 3f, p.y - 9f, 170f, 18f);
            var shadow = new Rect(rect.x + 1f, rect.y + 1f, rect.width, rect.height);
            Color previous = mapLabel.normal.textColor;
            mapLabel.normal.textColor = new Color(0f, 0f, 0f, 0.8f);
            GUI.Label(shadow, text, mapLabel);
            mapLabel.normal.textColor = previous;
            GUI.Label(rect, text, mapLabel);
        }

        void Highlights()
        {
            // Tags go above the marker, unless the other choice sits right above it: then they split up and down.
            IntelRecord entry = Model.Entry, getaway = Model.Getaway;
            float entrySide = -1f, getawaySide = -1f;
            if (entry != null && getaway != null && PlanBoardModel.StoreyOf(entry) == PlanBoardModel.StoreyOf(getaway))
            {
                Vector2 e = Model.WorldToBoard(entry.position), g = Model.WorldToBoard(getaway.position);
                if (Mathf.Abs(e.x - g.x) < 90f && Mathf.Abs(e.y - g.y) < 70f)
                {
                    entrySide = e.y >= g.y ? 1f : -1f;
                    getawaySide = -entrySide;
                }
            }

            Mark(entry, EntryColor, "ENTRY", entrySide);
            Mark(getaway, GetawayColor, "GETAWAY", getawaySide);
            IntelRecord selected = Model.Selected;
            if (selected != null && selected.kind != IntelKind.Room && PlanBoardModel.StoreyOf(selected) == Model.Tab)
                BoardDraw.Circle(MarkerPoint(selected), 16f, Color.white);
            IntelRecord hovered = Model.Hovered;
            if (hovered != null && hovered.kind != IntelKind.Room && hovered.id != Model.SelectedId && PlanBoardModel.StoreyOf(hovered) == Model.Tab)
                BoardDraw.Circle(MarkerPoint(hovered), 15f, new Color(1f, 1f, 1f, 0.6f));
        }

        Vector2 MarkerPoint(IntelRecord record) =>
            record.kind == IntelKind.Guard && record.path != null && record.path.Length > 0 && PlanBoardModel.StoreyOf(record.path[0].y) == Model.Tab
                ? Model.WorldToBoard(record.path[0])
                : Model.WorldToBoard(record.position);

        // A ring and a tag over the chosen entry (tag above) or getaway (tag below).
        void Mark(IntelRecord record, Color color, string text, float side)
        {
            if (record == null || PlanBoardModel.StoreyOf(record) != Model.Tab) return;
            Vector2 p = Model.WorldToBoard(record.position);
            if (!BoardDraw.Shows(p)) return;
            BoardDraw.Circle(p, 18f, color);
            float y = side < 0f ? p.y - 38f : p.y + 21f;
            Rect map = BoardDraw.Clip ?? Model.BoardRect;
            if (y < map.y + 2f) y = p.y + 21f;
            else if (y + 18f > map.yMax - 2f) y = p.y - 38f;
            BoardDraw.Fill(new Rect(p.x - 34f, y + 1f, 68f, 16f), new Color(color.r * 0.3f, color.g * 0.3f, color.b * 0.3f, 0.92f));
            Color previous = smallCentre.normal.textColor;
            smallCentre.normal.textColor = color;
            GUI.Label(new Rect(p.x - 50f, y, 100f, 18f), text, smallCentre);
            smallCentre.normal.textColor = previous;
        }

        void ScaleBar(Rect map)
        {
            float metres = 5f;
            float length = metres * Model.PixelsPerMetre;
            var at = new Vector2(map.x + 16f, map.yMax - 18f);
            BoardDraw.Fill(new Rect(at.x - 8f, at.y - 14f, length + 62f, 26f), new Color(Paper.r * 0.7f, Paper.g * 0.7f, Paper.b * 0.7f, 0.9f));
            BoardDraw.Fill(new Rect(at.x, at.y, length, 3f), Wall);
            BoardDraw.Fill(new Rect(at.x, at.y - 5f, 2f, 8f), Wall);
            BoardDraw.Fill(new Rect(at.x + length - 2f, at.y - 5f, 2f, 8f), Wall);
            GUI.Label(new Rect(at.x + length + 6f, at.y - 9f, 60f, 18f), "5 m", small);
        }

        void Legend(Rect area)
        {
            float x = area.x;
            float y = area.y + 10f;
            void Item(Color color, string g, string text, bool square = false)
            {
                float w = 20f + small.CalcSize(new GUIContent(text)).x + 12f;
                if (x + w > area.xMax) { x = area.x; y += 20f; }
                var p = new Vector2(x + 8f, y);
                if (square) BoardDraw.Fill(new Rect(p.x - 6f, p.y - 6f, 12f, 12f), color);
                else BoardDraw.Dot(p, 8f, color);
                Glyph(p, g);
                GUI.Label(new Rect(x + 20f, y - 9f, w, 20f), text, small);
                x += w;
            }

            Item(EntryColor, "E", "Entry");
            Item(DoorColor, null, "Door, lock read", true);
            Item(CameraColor, "C", "Camera sweep");
            Item(GuardColor, "P", "Guard patrol");
            Item(LootColor, "$", "Loot");
            Item(LootColor, "S", "Safe", true);
            Item(CardColor, "K", "Key card");
            Item(FuseColor, "F", "Fuse box", true);
            Item(NoteColor, "N", "Note");
            Item(GetawayColor, "V", "Getaway");
            Item(RouteColor, "1", "Your route");
        }

        // ---- the decisions ----

        void Panel(Rect area)
        {
            BoardDraw.Fill(area, new Color(0.08f, 0.1f, 0.14f, 1f));
            float x = area.x + 14f;
            float w = area.width - 28f;
            float y = area.y + 10f;

            y = Section(x, y, w, "SELECTED");
            IntelRecord shown = Model.Selected ?? Model.Hovered;
            if (shown == null)
            {
                GUI.Label(new Rect(x, y, w, 40f), "Hover over or click a marker on the plan to read what you know about it.", body);
                y += 58f;
            }
            else
            {
                GUI.Label(new Rect(x, y, w, 22f), shown.label, heading);
                GUI.Label(new Rect(x, y + 22f, w, 20f), KindName(shown.kind) + (string.IsNullOrEmpty(shown.room) ? "" : "  ·  " + shown.room), small);
                GUI.Label(new Rect(x, y + 40f, w - 120f, 20f), string.IsNullOrEmpty(shown.facts) ? "No details read yet." : shown.facts, small);
                if (shown.kind == IntelKind.Entry && Model.Draft.entryId != shown.id && GUI.Button(new Rect(x + w - 116f, y + 34f, 116f, 26f), "Use as entry", button))
                    Model.ChooseEntry(shown.id);
                if (shown.kind == IntelKind.Getaway && Model.Draft.getawayId != shown.id && GUI.Button(new Rect(x + w - 116f, y + 34f, 116f, 26f), "Use as getaway", button))
                    Model.ChooseGetaway(shown.id);
                y += 66f;
            }

            y = Section(x, y, w, "ENTRY  ·  the night starts outside it");
            y = Choices(x, y, w, IntelKind.Entry, "No entry seen yet: scout the outside of the building.");

            y = Section(x, y, w, "GETAWAY  ·  the van waits there");
            y = Choices(x, y, w, IntelKind.Getaway, "No getaway spot seen yet: scout the streets around it.");

            y = Section(x, y, w, $"LOADOUT  ·  slots {Model.SlotsUsed} / {ToolCatalog.SlotBudget}");
            foreach (ToolDef tool in ToolCatalog.All)
            {
                bool has = Model.Has(tool.id);
                GUI.enabled = Model.Fits(tool.id);
                string text = (has ? "[x]  " : "[  ]  ") + tool.name;
                if (GUI.Button(new Rect(x, y, w - 150f, 24f), text, button)) Model.ToggleTool(tool.id);
                GUI.enabled = true;
                GUI.Label(new Rect(x + w - 142f, y + 2f, 70f, 20f), tool.slots + (tool.slots == 1 ? " slot" : " slots"), small);
                GUI.Label(new Rect(x + w - 70f, y + 2f, 70f, 20f), HeistState.Money(PlanRules.ToolCost(tool.id)), small);
                y += 28f;
            }

            y += 4f;
            y = Section(x, y, w, $"ROUTE  ·  {Model.Draft.route.Count} points, a note to self");
            if (GUI.Button(new Rect(x, y, 132f, 26f), Drawing ? "Stop drawing" : "Draw route", Drawing ? tabOn : button)) Drawing = !Drawing;
            GUI.enabled = Model.Draft.route.Count > 0;
            if (GUI.Button(new Rect(x + 140f, y, 104f, 26f), "Undo point", button)) Model.RemoveLastRoutePoint();
            if (GUI.Button(new Rect(x + 252f, y, w - 252f, 26f), "Clear", button)) Model.ClearRoute();
            GUI.enabled = true;
            y += 36f;

            y = Section(x, y, w, "BUDGET");
            int cost = Model.Cost;
            int left = Model.Left;
            float fraction = Mathf.Clamp01(cost / (float)PlanRules.Budget);
            BoardDraw.Fill(new Rect(x, y, w, 10f), new Color(1f, 1f, 1f, 0.1f));
            BoardDraw.Fill(new Rect(x, y, w * fraction, 10f), left < 0 ? Problem : EntryColor);
            y += 14f;
            GUI.Label(new Rect(x, y, w, 22f), $"Cost {HeistState.Money(cost)} of {HeistState.Money(PlanRules.Budget)}", body);
            Color before = body.normal.textColor;
            if (left < 0) body.normal.textColor = Problem;
            GUI.Label(new Rect(x + w * 0.55f, y, w * 0.45f, 22f), left >= 0 ? $"Left {HeistState.Money(left)}" : $"Over by {HeistState.Money(-left)}", body);
            body.normal.textColor = before;
            y += 26f;

            List<string> problems = Model.Problems;
            float buttonsY = area.yMax - 54f;
            if (problems.Count > 0)
            {
                string text = "Cannot start yet:\n" + string.Join("\n", problems);
                GUI.Label(new Rect(x, y, w, buttonsY - y - 4f), text, problemStyle);
            }
            else GUI.Label(new Rect(x, y, w, 22f), "The plan is ready.", body);

            if (GUI.Button(new Rect(x, buttonsY, 140f, 42f), "Scout again", button)) Model.ScoutAgain();
            GUI.enabled = problems.Count == 0;
            if (GUI.Button(new Rect(x + 150f, buttonsY, w - 150f, 42f), "Start the heist", problems.Count == 0 ? tabOn : tab)) Model.Start();
            GUI.enabled = true;
        }

        float Section(float x, float y, float w, string text)
        {
            GUI.Label(new Rect(x, y, w, 20f), text, small);
            BoardDraw.Fill(new Rect(x, y + 20f, w, 1f), new Color(1f, 1f, 1f, 0.15f));
            return y + 26f;
        }

        float Choices(float x, float y, float w, IntelKind kind, string none)
        {
            var known = new List<IntelRecord>(Model.Known(kind));
            if (known.Count == 0)
            {
                GUI.Label(new Rect(x, y, w, 22f), none, small);
                return y + 28f;
            }

            float half = (w - 8f) * 0.5f;
            for (int i = 0; i < known.Count; i++)
            {
                IntelRecord record = known[i];
                bool chosen = kind == IntelKind.Entry ? Model.Draft.entryId == record.id : Model.Draft.getawayId == record.id;
                string text = record.label;
                if (kind == IntelKind.Getaway) text += PlanRules.TryGetawayCost(record, out int price) ? "  " + HeistState.Money(price) : "  ?";
                var rect = new Rect(x + (i % 2) * (half + 8f), y + (i / 2) * 28f, half, 24f);
                if (GUI.Button(rect, (chosen ? "> " : "") + text, chosen ? tabOn : button))
                {
                    if (kind == IntelKind.Entry) Model.ChooseEntry(record.id);
                    else Model.ChooseGetaway(record.id);
                    Model.SelectedId = record.id;
                    Model.Tab = PlanBoardModel.StoreyOf(record);
                }
            }

            return y + ((known.Count + 1) / 2) * 28f + 4f;
        }

        void Tooltip(float width, float height)
        {
            IntelRecord record = Model.Hovered;
            if (record == null || PlanBoardModel.StoreyOf(record) != Model.Tab) return;
            Vector2 p = record.kind == IntelKind.Room && PlanBoardModel.IsRoomShape(record) ? Model.RoomRect(record).center : MarkerPoint(record);
            string detail = KindName(record.kind) + (string.IsNullOrEmpty(record.room) ? "" : "  ·  " + record.room);
            string facts = string.IsNullOrEmpty(record.facts) ? "No details read yet." : record.facts;
            float w = Mathf.Max(200f, Mathf.Max(tipTitle.CalcSize(new GUIContent(record.label)).x, small.CalcSize(new GUIContent(facts)).x) + 20f);
            var rect = new Rect(p.x + 20f, p.y + 14f, w, 66f);
            if (rect.xMax > width - PanelWidth - Pad * 2f) rect.x = p.x - 20f - w;
            if (rect.yMax > height - 8f) rect.y = p.y - 14f - rect.height;
            BoardDraw.Fill(rect, new Color(0.02f, 0.03f, 0.05f, 0.94f));
            BoardDraw.Outline(rect, 1f, KindColor(record.kind));
            GUI.Label(new Rect(rect.x + 10f, rect.y + 6f, w - 20f, 20f), record.label, tipTitle);
            GUI.Label(new Rect(rect.x + 10f, rect.y + 26f, w - 20f, 18f), detail, small);
            GUI.Label(new Rect(rect.x + 10f, rect.y + 44f, w - 20f, 18f), facts, small);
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
                case IntelKind.KeyCard: return "K";
                case IntelKind.Note: return "N";
                case IntelKind.Getaway: return "V";
                case IntelKind.Sensor: return "A";
                case IntelKind.Panel: return "#";
                case IntelKind.Maglock: return "M";
                case IntelKind.HidingSpot: return "H";
                default: return "";
            }
        }

        public static Color KindColor(IntelKind kind)
        {
            switch (kind)
            {
                case IntelKind.Door: return DoorColor;
                case IntelKind.Entry: return EntryColor;
                case IntelKind.Camera: return CameraColor;
                case IntelKind.Guard: return GuardColor;
                case IntelKind.Loot:
                case IntelKind.Safe: return LootColor;
                case IntelKind.KeyCard: return CardColor;
                case IntelKind.FuseBox: return FuseColor;
                case IntelKind.Note: return NoteColor;
                case IntelKind.Getaway: return GetawayColor;
                case IntelKind.Sensor:
                case IntelKind.Panel: return AlarmColor;
                case IntelKind.Maglock: return MaglockColor;
                case IntelKind.HidingSpot: return HideColor;
                default: return Wall;
            }
        }

        void Styles()
        {
            if (title != null) return;
            Color text = new Color(0.92f, 0.95f, 1f);
            GUIStyle Label(int size, FontStyle style = FontStyle.Normal, TextAnchor anchor = TextAnchor.UpperLeft, bool wrap = false)
            {
                var s = new GUIStyle(GUI.skin.label) { fontSize = size, fontStyle = style, alignment = anchor, wordWrap = wrap, clipping = TextClipping.Overflow };
                s.normal.textColor = text;
                s.padding = new RectOffset(0, 0, 0, 0);
                return s;
            }

            title = Label(26, FontStyle.Bold);
            hint = Label(12, FontStyle.Normal, TextAnchor.UpperRight);
            hint.normal.textColor = Muted;
            heading = Label(17, FontStyle.Bold);
            body = Label(15, FontStyle.Normal, TextAnchor.UpperLeft, true);
            small = Label(13);
            small.normal.textColor = Muted;
            smallCentre = Label(12, FontStyle.Bold, TextAnchor.MiddleCenter);
            smallCentre.normal.textColor = Muted;
            glyph = Label(11, FontStyle.Bold, TextAnchor.MiddleCenter);
            glyph.normal.textColor = new Color(0.05f, 0.06f, 0.1f);
            mapLabel = Label(12, FontStyle.Bold, TextAnchor.MiddleLeft);
            roomLabel = Label(12, FontStyle.Normal, TextAnchor.UpperLeft, true);
            roomLabel.normal.textColor = RoomText;
            tipTitle = Label(15, FontStyle.Bold);
            problemStyle = Label(14, FontStyle.Normal, TextAnchor.UpperLeft, true);
            problemStyle.normal.textColor = Problem;
            button = new GUIStyle(GUI.skin.button) { fontSize = 14 };
            tab = new GUIStyle(GUI.skin.button) { fontSize = 15 };
            tabOn = new GUIStyle(GUI.skin.button) { fontSize = 15, fontStyle = FontStyle.Bold };
            tabOn.normal.textColor = new Color(0.55f, 1f, 0.65f);
            tabOn.hover.textColor = tabOn.normal.textColor;
        }
    }
}
