using System.Collections.Generic;
using DryRun.Heist;
using UnityEngine;
using UnityEngine.UIElements;

namespace DryRun.UI
{
    // plan-map (UI_STYLE_GUIDE 6.4): the print of the floor plan on drafting paper. One Painter2D layer draws the
    // paper, the hatch of unknown space, the grid, walls, doors, camera wedges, guard routes, the van footprint and the
    // drawn route; markers and labels are child elements on top. Board units are this element's local pixels; the
    // model maps them to the world. The map takes every pointer event itself and asks the model what is under it, so
    // a mouse and UiInput's synthesised events go through the same code (PlanBoard.HandleMouse of M3).
    public sealed class PlanMap : VisualElement
    {
        const float Inset = 8f;
        const float HatchSpacing = 12f;
        const float DoorWidth = 0.9f;

        readonly PlanBoard board;
        readonly VisualElement ink, labelLayer, markerLayer, focus, tip, scale, scaleBar;
        readonly Label empty, hint, tipTitle, tipKind, tipFacts, scaleLabel;
        readonly Dictionary<string, Marker> markers = new Dictionary<string, Marker>();
        readonly Dictionary<string, Label> tags = new Dictionary<string, Label>();
        readonly Dictionary<string, Label> roomLabels = new Dictionary<string, Label>();
        readonly List<Label> routeLabels = new List<Label>();
        readonly Dictionary<string, Marker> linkMarkers = new Dictionary<string, Marker>();
        readonly List<Label> linkTags = new List<Label>();
        readonly Label entryTag, getawayTag;

        BoardStorey? builtTab;
        int builtCount = -1;
        string signature;
        bool pressed;
        int pressedButton;
        bool dragged;
        Vector2 last;

        PlanBoardModel Model => board.Model;

        public PlanMap(PlanBoard board)
        {
            this.board = board;
            name = "plan-map";
            AddToClassList("plan-map");
            pickingMode = PickingMode.Position;

            ink = Layer("plan-ink");
            ink.generateVisualContent += Draw;
            labelLayer = Layer("plan-labels");
            markerLayer = Layer("plan-markers");

            focus = new VisualElement { name = "plan-focus", pickingMode = PickingMode.Ignore };
            focus.AddToClassList("plan-focus");
            focus.generateVisualContent += DrawFocus;
            Add(focus);

            entryTag = Tag("plan-tag plan-tag--choice", "ENTRY");
            getawayTag = Tag("plan-tag plan-tag--choice", "GETAWAY");

            empty = Ui.Text("dr-body-s plan-empty", "Nothing seen on this floor yet.", "plan-empty", this);
            empty.pickingMode = PickingMode.Ignore;
            hint = Ui.Text("dr-caption plan-hint", "Route tool: click to add a point, right click removes the last one.", "plan-hint", this);
            hint.pickingMode = PickingMode.Ignore;

            scale = Ui.Box("plan-scale", "plan-scale", this);
            scale.pickingMode = PickingMode.Ignore;
            scaleBar = Ui.Box("plan-scale__bar", null, scale);
            scaleBar.pickingMode = PickingMode.Ignore;
            scaleBar.generateVisualContent += DrawScale;
            scaleLabel = Ui.Text("dr-mono-s plan-scale__label", "5 m", null, scale);

            tip = Ui.Box("dr-tip plan-tip", "plan-tip", this);
            tip.pickingMode = PickingMode.Ignore;
            tipTitle = Ui.Text("dr-body dr-strong", "", "plan-tip-title", tip);
            tipKind = Ui.Text("dr-caption dr-text-3", "", "plan-tip-kind", tip);
            tipFacts = Ui.Text("dr-body-s dr-text-2", "", "plan-tip-facts", tip);
            foreach (VisualElement child in tip.Children()) child.pickingMode = PickingMode.Ignore;

            RegisterCallback<GeometryChangedEvent>(_ => Resize());
            RegisterCallback<PointerDownEvent>(OnDown);
            RegisterCallback<PointerMoveEvent>(OnMove);
            RegisterCallback<PointerUpEvent>(OnUp);
            RegisterCallback<PointerLeaveEvent>(_ => { if (!board.HoverLocked && Model != null) Model.HoveredId = null; });
            RegisterCallback<WheelEvent>(OnWheel);
        }

        VisualElement Layer(string layerName)
        {
            var layer = new VisualElement { name = layerName, pickingMode = PickingMode.Ignore };
            layer.StretchToParentSize();
            Add(layer);
            return layer;
        }

        Label Tag(string classes, string text)
        {
            Label label = Ui.Text("dr-caption " + classes, text, null, labelLayer);
            label.pickingMode = PickingMode.Ignore;
            label.style.position = Position.Absolute;
            return label;
        }

        // The panel point (reference pixels) of a world point drawn on the current tab: what a test clicks.
        public Vector2 PanelPoint(Vector3 world) => this.LocalToWorld(Model.WorldToBoard(world));

        public Vector2 PanelPoint(Vector2 boardPoint) => this.LocalToWorld(boardPoint);

        void Resize()
        {
            if (Model == null) return;
            Rect r = contentRect;
            if (r.width <= 2f * Inset || r.height <= 2f * Inset) return;
            Model.SetBoardRect(new Rect(Inset, Inset, r.width - 2f * Inset, r.height - 2f * Inset));
            signature = null;
        }

        // ---- input: as PlanBoard.HandleMouse in M3 (wheel zoom at the pointer, right or middle drag pan, left click
        // select or add a route point, right click without a drag removes the last point while drawing) ----

        void OnDown(PointerDownEvent evt)
        {
            if (Model == null) return;
            Vector2 at = this.WorldToLocal(evt.position);
            if (!Model.BoardRect.Contains(at)) return;
            if (evt.button == 0)
            {
                if (board.Drawing) Model.AddRoutePoint(at);
                else Model.Click(at);
            }

            pressed = true;
            pressedButton = evt.button;
            dragged = false;
            last = at;
            this.CapturePointer(evt.pointerId);
            evt.StopPropagation();
        }

        void OnMove(PointerMoveEvent evt)
        {
            if (Model == null) return;
            Vector2 at = this.WorldToLocal(evt.position);
            if (pressed && (pressedButton == 1 || pressedButton == 2))
            {
                Vector2 delta = at - last;
                bool pan = pressedButton == 2 || !board.Drawing || dragged || delta.sqrMagnitude > 4f;
                if (pan && delta != Vector2.zero)
                {
                    Model.PanBy(delta);
                    dragged = true;
                }
            }

            last = at;
            if (!board.HoverLocked)
            {
                IntelRecord hit = Model.BoardRect.Contains(at) ? Model.HitTest(at) : null;
                Model.HoveredId = hit != null ? hit.id : null;
            }
        }

        void OnUp(PointerUpEvent evt)
        {
            if (Model == null) return;
            if (pressed && evt.button == 1 && board.Drawing && !dragged) Model.RemoveLastRoutePoint();
            pressed = false;
            dragged = false;
            if (this.HasPointerCapture(evt.pointerId)) this.ReleasePointer(evt.pointerId);
            evt.StopPropagation();
        }

        void OnWheel(WheelEvent evt)
        {
            if (Model == null) return;
            Vector2 at = this.WorldToLocal(evt.mousePosition);
            if (!Model.BoardRect.Contains(at) || evt.delta.y == 0f) return;
            Model.ZoomAt(at, evt.delta.y < 0f ? 1.25f : 0.8f);
            evt.StopPropagation();
        }
        // ---- per frame: rebuild the children when the tab or the records change, move them when the view changes ----

        public void Sync()
        {
            if (Model == null) return;
            if (Model.BoardRect.width < 1f || Model.BoardRect.height < 1f || Model.BoardRect.xMax > contentRect.width + 1f) Resize();
            IReadOnlyList<IntelRecord> records = Model.On(Model.Tab);
            if (builtTab != Model.Tab || builtCount != Model.Intel.Count)
            {
                Rebuild(records);
                builtTab = Model.Tab;
                builtCount = Model.Intel.Count;
                signature = null;
            }

            string now = Signature();
            if (now != signature)
            {
                signature = now;
                Place(records);
                ink.MarkDirtyRepaint();
                scaleBar.MarkDirtyRepaint();
            }

            Tooltip();
            PlaceFocus();
        }

        string Signature()
        {
            Vector2 o = Model.WorldToBoard(Vector3.zero);
            List<Vector3> route = Model.Draft.route;
            Vector3 end = route.Count > 0 ? route[route.Count - 1] : Vector3.zero;
            return $"{Model.PixelsPerMetre:0.###}|{o.x:0.#}|{o.y:0.#}|{Model.BoardRect}|{Model.Tab}|{route.Count}|{end}|"
                + $"{Model.SelectedId}|{Model.HoveredId}|{Model.Draft.entryId}|{Model.Draft.getawayId}|{board.Drawing}";
        }

        void Rebuild(IReadOnlyList<IntelRecord> records)
        {
            foreach (Marker marker in markers.Values) marker.RemoveFromHierarchy();
            foreach (Label label in tags.Values) label.RemoveFromHierarchy();
            foreach (Label label in roomLabels.Values) label.RemoveFromHierarchy();
            foreach (Marker marker in linkMarkers.Values) marker.RemoveFromHierarchy();
            markers.Clear();
            tags.Clear();
            roomLabels.Clear();
            linkMarkers.Clear();

            // A record drawn on another sheet whose path ends on this one (a link's far end, a guard who comes up
            // the stairs): its marker again, faded, at that end. Clicking it selects the record.
            foreach (LinkEnd end in Model.LinksOn(Model.Tab))
            {
                if (end.Record == null || Model.SheetOf(end.Record) == Model.Tab || linkMarkers.ContainsKey(end.Record.id)) continue;
                var ghost = new Marker(end.Record.kind, "plan-link-marker:" + end.Record.id);
                ghost.style.position = Position.Absolute;
                ghost.style.opacity = 0.55f;
                ghost.DrawShape = DrawsMarkerShape(end.Record);
                markerLayer.Add(ghost);
                linkMarkers[end.Record.id] = ghost;
            }

            foreach (IntelRecord record in records)
            {
                if (record.kind == IntelKind.Room)
                {
                    if (!PlanBoardModel.IsRoomShape(record) || string.IsNullOrEmpty(record.label)) continue;
                    Label room = Ui.Text("dr-caption plan-room-name", record.label, "plan-room:" + record.id, labelLayer);
                    room.pickingMode = PickingMode.Ignore;
                    room.style.position = Position.Absolute;
                    roomLabels[record.id] = room;
                    continue;
                }

                var marker = new Marker(record.kind, "plan-marker:" + record.id);
                marker.style.position = Position.Absolute;
                marker.DrawShape = DrawsMarkerShape(record);
                if (record.kind == IntelKind.Getaway) marker.SetGlyph("V", Tokens.BoardBlue);
                markerLayer.Add(marker);
                markers[record.id] = marker;

                string text = TagText(record);
                if (text == null) continue;
                Label tag = Tag("plan-tag", text);
                tag.style.color = PlanBoard.KindColor(record.kind) == Tokens.BoardGraphite ? Tokens.BoardInk : PlanBoard.KindColor(record.kind);
                tags[record.id] = tag;
            }

            entryTag.BringToFront();
            getawayTag.BringToFront();
        }

        // A traversal link (a Door or Entry record with the link's ends as its path): drawn as its marker and a dashed
        // line to its ends, never as a door in a wall.
        static bool IsLink(IntelRecord record) =>
            (record.kind == IntelKind.Door || record.kind == IntelKind.Entry) && record.path != null && record.path.Length >= 2;

        // Doors and the van are drawn to scale by the map itself; a door that is a link gets its marker instead.
        static bool DrawsMarkerShape(IntelRecord record) =>
            record.kind == IntelKind.Door ? IsLink(record) : record.kind != IntelKind.Getaway;

        static string TagText(IntelRecord record)
        {
            switch (record.kind)
            {
                case IntelKind.Entry:
                case IntelKind.Guard:
                case IntelKind.KeyCard:
                case IntelKind.Note:
                case IntelKind.Sensor:
                case IntelKind.Panel:
                case IntelKind.Maglock:
                case IntelKind.HidingSpot:
                case IntelKind.Safe:
                case IntelKind.FuseBox:
                    return record.label;
                case IntelKind.Getaway:
                    return record.label + (PlanRules.TryGetawayCost(record, out int price) ? "  " + HeistState.Money(price) : "  price unknown");
                case IntelKind.Loot:
                    return string.IsNullOrEmpty(record.facts) ? record.label : record.facts;
                default:
                    return null;
            }
        }

        // Kinds whose tag shows at any zoom; the others only once the plan is drawn large enough to read (as in M3).
        static bool AlwaysTagged(IntelKind kind) => kind == IntelKind.Entry || kind == IntelKind.Guard || kind == IntelKind.Getaway;

        bool Detailed => Model.PixelsPerMetre >= 34f;

        public Vector2 MarkerPoint(IntelRecord record)
        {
            if (record.kind == IntelKind.Guard && record.path != null && record.path.Length > 0 && Model.SheetOf(record.path[0].y) == Model.Tab)
                return Model.WorldToBoard(record.path[0]);
            return Model.PointOn(record, Model.Tab, out Vector3 point) ? Model.WorldToBoard(point) : Model.WorldToBoard(record.position);
        }

        void Place(IReadOnlyList<IntelRecord> records)
        {
            Rect area = contentRect;
            foreach (IntelRecord record in records)
            {
                if (record.kind == IntelKind.Room)
                {
                    if (!roomLabels.TryGetValue(record.id, out Label room)) continue;
                    Rect rect = Model.RoomRect(record);
                    bool fits = rect.width >= 64f && rect.height >= 30f;
                    Ui.Show(room, fits);
                    if (!fits) continue;
                    room.style.left = rect.x + 7f;
                    room.style.top = rect.y + 5f;
                    room.style.maxWidth = rect.width - 14f;
                    continue;
                }

                if (!markers.TryGetValue(record.id, out Marker marker)) continue;
                Vector2 p = MarkerPoint(record);
                marker.style.left = p.x - Marker.Size * 0.5f;
                marker.style.top = p.y - Marker.Size * 0.5f;
                if (record.kind == IntelKind.Camera && record.path != null && record.path.Length >= 2)
                {
                    Vector2 mid = (Model.WorldToBoard(record.path[0]) + Model.WorldToBoard(record.path[record.path.Length - 1])) * 0.5f - p;
                    float yaw = Mathf.Atan2(mid.y, mid.x) * Mathf.Rad2Deg;
                    if (Mathf.Abs(Mathf.DeltaAngle(yaw, marker.Yaw)) > 0.5f) { marker.Yaw = yaw; marker.MarkDirtyRepaint(); }
                }

                if (!tags.TryGetValue(record.id, out Label tag)) continue;
                bool show = (AlwaysTagged(record.kind) || Detailed) && area.Contains(p);
                Ui.Show(tag, show);
                if (!show) continue;
                tag.style.left = p.x + Marker.Size * 0.5f + 4f;
                tag.style.top = p.y - 10f;
            }

            foreach (KeyValuePair<string, Marker> pair in linkMarkers)
            {
                Vector2 p = MarkerPoint(Model.Intel.Get(pair.Key));
                pair.Value.style.left = p.x - Marker.Size * 0.5f;
                pair.Value.style.top = p.y - Marker.Size * 0.5f;
            }

            PlaceChoiceTag(entryTag, Model.Entry, Model.Getaway, -1f);
            PlaceChoiceTag(getawayTag, Model.Getaway, Model.Entry, 1f);
            PlaceRouteLabels();
            PlaceLinkTags();

            bool nothing = records.Count == 0 && linkMarkers.Count == 0;
            Ui.Show(empty, nothing);
            Ui.Show(hint, board.Drawing);

            float length = 5f * Model.PixelsPerMetre;
            scaleBar.style.width = length;
        }

        // The chosen entry's tag goes above its marker and the getaway's below, unless the map edge is in the way.
        void PlaceChoiceTag(Label tag, IntelRecord record, IntelRecord other, float side)
        {
            bool show = record != null && Model.ShowsOn(record, Model.Tab);
            Ui.Show(tag, show);
            if (!show) return;
            Vector2 p = MarkerPoint(record);
            float y = side < 0f ? p.y - 42f : p.y + 22f;
            if (y < 4f) y = p.y + 22f;
            else if (y > contentRect.height - 24f) y = p.y - 42f;
            tag.style.left = p.x - 34f;
            tag.style.top = y;
        }

        void PlaceRouteLabels()
        {
            List<Vector3> route = Model.Draft.route;
            while (routeLabels.Count < route.Count)
            {
                Label label = Ui.Text("dr-mono-b plan-route-number", (routeLabels.Count + 1).ToString(), null, labelLayer);
                label.pickingMode = PickingMode.Ignore;
                label.style.position = Position.Absolute;
                routeLabels.Add(label);
            }

            for (int i = 0; i < routeLabels.Count; i++)
            {
                bool show = i < route.Count && Model.SheetOf(route[i].y) == Model.Tab;
                Ui.Show(routeLabels[i], show);
                if (!show) continue;
                Vector2 p = Model.WorldToBoard(route[i]);
                routeLabels[i].style.left = p.x - 10f;
                routeLabels[i].style.top = p.y - 10f;
            }
        }

        // Every end on this sheet of something that goes to another one says where it goes: "Stairs: up to First".
        // The tags are named plan-link:<LinkEnd.Key>.
        void PlaceLinkTags()
        {
            List<LinkEnd> ends = Model.LinksOn(Model.Tab);
            var placed = new List<Vector2>();
            while (linkTags.Count < ends.Count)
            {
                Label label = Tag("plan-tag plan-link-tag", "");
                linkTags.Add(label);
            }

            for (int i = 0; i < linkTags.Count; i++)
            {
                bool show = i < ends.Count;
                Ui.Show(linkTags[i], show);
                if (!show) { linkTags[i].name = null; continue; }
                LinkEnd end = ends[i];
                linkTags[i].name = "plan-link:" + end.Key;
                Ui.Set(linkTags[i], LinkText(end));
                linkTags[i].style.color = end.Record == null ? Tokens.BoardRoute : PlanBoard.KindColor(end.Record.kind) == Tokens.BoardGraphite ? Tokens.BoardInk : PlanBoard.KindColor(end.Record.kind);
                // Ends that share a spot (a stair foot and a route point on it) stack their tags, one line each.
                Vector2 p = Model.WorldToBoard(end.Here) + new Vector2(Marker.Size * 0.5f + 16f, 4f);
                while (placed.Exists(q => Mathf.Abs(q.x - p.x) < 140f && Mathf.Abs(q.y - p.y) < 15f)) p.y += 15f;
                placed.Add(p);
                linkTags[i].style.left = p.x;
                linkTags[i].style.top = p.y;
            }
        }

        public static string LinkText(LinkEnd end)
        {
            string what = end.Record == null ? "Route" : end.Record.kind == IntelKind.Guard ? "Patrol" : end.Record.label;
            return what + (end.Up ? ": up to " : ": down to ") + end.Other.Name;
        }
        // .dr-tip follows the hovered record and flips at the map edges.
        void Tooltip()
        {
            IntelRecord record = Model.Hovered;
            bool show = record != null && Model.ShowsOn(record, Model.Tab);
            Ui.Show(tip, show);
            if (!show) return;
            Ui.Set(tipTitle, record.label);
            Ui.Set(tipKind, PlanBoard.KindName(record.kind) + (string.IsNullOrEmpty(record.room) ? "" : "  \u00B7  " + record.room));
            Ui.Set(tipFacts, string.IsNullOrEmpty(record.facts) ? "No details read yet." : record.facts);
            Color edge = record.kind == IntelKind.Room ? Tokens.Ink600 : PlanBoard.KindColor(record.kind);
            tip.style.borderTopColor = tip.style.borderBottomColor = tip.style.borderLeftColor = tip.style.borderRightColor = edge;

            Vector2 p = record.kind == IntelKind.Room && PlanBoardModel.IsRoomShape(record) ? Model.RoomRect(record).center : MarkerPoint(record);
            float w = float.IsNaN(tip.resolvedStyle.width) ? 240f : tip.resolvedStyle.width;
            float h = float.IsNaN(tip.resolvedStyle.height) ? 90f : tip.resolvedStyle.height;
            float x = p.x + 20f, y = p.y + 16f;
            if (x + w > contentRect.width - 8f) x = p.x - 20f - w;
            if (y + h > contentRect.height - 8f) y = p.y - 16f - h;
            tip.style.left = Mathf.Max(4f, x);
            tip.style.top = Mathf.Max(4f, y);
        }

        // GuidanceFocus.BoardIntelId: a brass halo round that record's marker, pulsing at 1 Hz.
        void PlaceFocus()
        {
            IntelRecord record = string.IsNullOrEmpty(GuidanceFocus.BoardIntelId) ? null : Model.Intel.Get(GuidanceFocus.BoardIntelId);
            bool show = record != null && Model.ShowsOn(record, Model.Tab);
            Ui.Show(focus, show);
            if (!show) return;
            Vector2 p = record.kind == IntelKind.Room && PlanBoardModel.IsRoomShape(record) ? Model.RoomRect(record).center : MarkerPoint(record);
            const float size = 44f;
            focus.style.left = p.x - size * 0.5f;
            focus.style.top = p.y - size * 0.5f;
            focus.style.width = size;
            focus.style.height = size;
            focus.style.opacity = 0.35f + 0.65f * (0.5f + 0.5f * Mathf.Cos(Time.unscaledTime * Mathf.PI * 2f));
        }

        public bool FocusShown => Ui.Shown(focus);

        static void DrawFocus(MeshGenerationContext context)
        {
            Painter2D p = context.painter2D;
            Rect r = context.visualElement.contentRect;
            p.strokeColor = Tokens.BoardSelect;
            p.lineWidth = 3f;
            p.BeginPath();
            p.Arc(r.center, Mathf.Min(r.width, r.height) * 0.5f - 2f, Angle.Degrees(0f), Angle.Degrees(360f));
            p.Stroke();
        }

        void DrawScale(MeshGenerationContext context)
        {
            Painter2D p = context.painter2D;
            Rect r = context.visualElement.contentRect;
            p.strokeColor = Tokens.BoardInk;
            p.lineWidth = 2f;
            p.BeginPath();
            p.MoveTo(new Vector2(1f, r.height - 4f));
            p.LineTo(new Vector2(r.width - 1f, r.height - 4f));
            p.MoveTo(new Vector2(1f, r.height - 10f));
            p.LineTo(new Vector2(1f, r.height));
            p.MoveTo(new Vector2(r.width - 1f, r.height - 10f));
            p.LineTo(new Vector2(r.width - 1f, r.height));
            p.Stroke();
            p.lineWidth = 1f;
            for (int i = 1; i < 5; i++)
            {
                float x = r.width * i / 5f;
                p.BeginPath();
                p.MoveTo(new Vector2(x, r.height - 8f));
                p.LineTo(new Vector2(x, r.height - 4f));
                p.Stroke();
            }
        }

        // ---- the print ----

        void Draw(MeshGenerationContext context)
        {
            if (Model == null) return;
            Painter2D p = context.painter2D;
            Rect area = contentRect;
            IReadOnlyList<IntelRecord> records = Model.On(Model.Tab);

            // Unknown space: a 45 degree graphite hatch over everything, then the rooms that are known on clean paper.
            p.strokeColor = Tokens.WithAlpha(Tokens.BoardGraphite, 0.28f);
            p.lineWidth = 1f;
            p.BeginPath();
            for (float d = -area.height; d < area.width; d += HatchSpacing)
            {
                p.MoveTo(new Vector2(d, area.height));
                p.LineTo(new Vector2(d + area.height, 0f));
            }

            p.Stroke();

            var rooms = new List<Rect>();
            foreach (IntelRecord record in records)
                if (record.kind == IntelKind.Room && PlanBoardModel.IsRoomShape(record)) rooms.Add(Model.RoomRect(record));
            p.fillColor = Tokens.BoardPaper;
            foreach (Rect room in rooms) FillRect(p, room);

            Grid(p, area);

            // Camera wedges, guard routes and traversal links under the walls' ink. A guard or link drawn on another
            // sheet shows here too where its path comes onto this one.
            List<LinkEnd> ends = Model.LinksOn(Model.Tab);
            var routed = new List<IntelRecord>();
            foreach (IntelRecord record in records)
                if (record.path != null && record.kind != IntelKind.Room && record.kind != IntelKind.Camera) routed.Add(record);
            foreach (LinkEnd end in ends)
                if (end.Record != null && !routed.Contains(end.Record)) routed.Add(end.Record);

            foreach (IntelRecord record in records)
                if (record.kind == IntelKind.Camera) Wedge(p, record);
            foreach (IntelRecord record in routed)
                if (record.kind == IntelKind.Guard) GuardRoute(p, record);
                else Traversal(p, record);

            // Walls: 3 px ink outlines.
            p.strokeColor = Tokens.BoardInk;
            p.lineWidth = 3f;
            p.lineJoin = LineJoin.Miter;
            foreach (Rect room in rooms) StrokeRect(p, room);

            foreach (IntelRecord record in records)
            {
                if (record.kind == IntelKind.Door && !IsLink(record)) Door(p, record, records);
                else if (record.kind == IntelKind.Getaway) Van(p, record);
            }

            // Selection on rooms: a brass outline; hover: graphite.
            foreach (IntelRecord record in records)
            {
                if (record.kind != IntelKind.Room || !PlanBoardModel.IsRoomShape(record)) continue;
                bool selected = record.id == Model.SelectedId, hovered = record.id == Model.HoveredId;
                if (!selected && !hovered) continue;
                Rect r = Model.RoomRect(record);
                p.strokeColor = selected ? Tokens.BoardSelect : Tokens.WithAlpha(Tokens.BoardGraphite, 0.8f);
                p.lineWidth = selected ? 3f : 2f;
                StrokeRect(p, new Rect(r.x - 4f, r.y - 4f, r.width + 8f, r.height + 8f));
            }

            Route(p);
            foreach (LinkEnd end in ends) Stairs(p, end);
            Halos(p);
        }

        // A traversal link: a dashed blue line from its barrier (the record's position) to each of its ends on this sheet.
        void Traversal(Painter2D p, IntelRecord link)
        {
            if (link.path == null || link.path.Length < 2) return;
            Color ink = PlanBoard.KindColor(link.kind);
            p.strokeColor = Tokens.WithAlpha(ink, 0.85f);
            p.lineWidth = 2f;
            p.lineCap = LineCap.Butt;
            bool here = Model.SheetOf(link) == Model.Tab;
            for (int i = 0; i < link.path.Length; i++)
            {
                Vector3 end = link.path[i];
                if (Model.SheetOf(end.y) != Model.Tab) continue;
                if (here) Dashed(p, Model.WorldToBoard(link.position), Model.WorldToBoard(end), 5f, 4f);
                if (i + 1 < link.path.Length && Model.SheetOf(link.path[i + 1].y) == Model.Tab)
                    Dashed(p, Model.WorldToBoard(end), Model.WorldToBoard(link.path[i + 1]), 5f, 4f);
            }
        }

        // Where something leaves this sheet for another: an arrow beside the point, up the board for a storey above,
        // down it for one below, in the ink of what goes there.
        void Stairs(Painter2D p, LinkEnd end)
        {
            Color ink = end.Record == null ? Tokens.BoardRoute : PlanBoard.KindColor(end.Record.kind);
            Vector2 c = Model.WorldToBoard(end.Here) + new Vector2(Marker.Size * 0.5f + 8f, 0f);
            float d = end.Up ? -1f : 1f;
            p.fillColor = ink;
            p.BeginPath();
            p.MoveTo(c + new Vector2(0f, 7f * d));
            p.LineTo(c + new Vector2(-6f, -3f * d));
            p.LineTo(c + new Vector2(6f, -3f * d));
            p.ClosePath();
            p.Fill();
            p.strokeColor = ink;
            p.lineWidth = 2f;
            p.BeginPath();
            p.MoveTo(c + new Vector2(0f, -3f * d));
            p.LineTo(c + new Vector2(0f, -9f * d));
            p.Stroke();
        }

        void Grid(Painter2D p, Rect area)
        {
            float ppm = Model.PixelsPerMetre;
            if (ppm < 4f) return;
            Vector3 a = Model.BoardToWorld(new Vector2(area.xMin, area.yMax), Model.Tab);
            Vector3 b = Model.BoardToWorld(new Vector2(area.xMax, area.yMin), Model.Tab);
            for (int major = 0; major < 2; major++)
            {
                p.strokeColor = major == 1 ? Tokens.BoardGridMajor : Tokens.BoardGrid;
                p.lineWidth = 1f;
                p.BeginPath();
                for (int x = Mathf.CeilToInt(a.x); x <= Mathf.FloorToInt(b.x); x++)
                {
                    if ((x % 5 == 0) != (major == 1)) continue;
                    float bx = Model.WorldToBoard(new Vector3(x, 0f, 0f)).x;
                    p.MoveTo(new Vector2(bx, area.yMin));
                    p.LineTo(new Vector2(bx, area.yMax));
                }

                for (int z = Mathf.CeilToInt(a.z); z <= Mathf.FloorToInt(b.z); z++)
                {
                    if ((z % 5 == 0) != (major == 1)) continue;
                    float by = Model.WorldToBoard(new Vector3(0f, 0f, z)).y;
                    p.MoveTo(new Vector2(area.xMin, by));
                    p.LineTo(new Vector2(area.xMax, by));
                }

                p.Stroke();
            }
        }
        // A camera's sweep: the floor area between the ends of its sweep, red ink at 12 %, its edges in red line.
        void Wedge(Painter2D p, IntelRecord camera)
        {
            if (camera.path == null || camera.path.Length < 2) return;
            Vector2 centre = Model.WorldToBoard(camera.position);
            Vector2 a = Model.WorldToBoard(camera.path[0]) - centre;
            Vector2 b = Model.WorldToBoard(camera.path[camera.path.Length - 1]) - centre;
            float from = Mathf.Atan2(a.y, a.x);
            float span = Mathf.DeltaAngle(from * Mathf.Rad2Deg, Mathf.Atan2(b.y, b.x) * Mathf.Rad2Deg) * Mathf.Deg2Rad;
            float ra = a.magnitude, rb = b.magnitude;
            int steps = Mathf.Clamp(Mathf.CeilToInt(Mathf.Abs(span) * Mathf.Max(ra, rb) / 4f), 2, 120);
            var edge = new List<Vector2>();
            for (int i = 0; i <= steps; i++)
            {
                float t = i / (float)steps;
                float angle = from + span * t;
                edge.Add(centre + new Vector2(Mathf.Cos(angle), Mathf.Sin(angle)) * Mathf.Lerp(ra, rb, t));
            }

            p.fillColor = Tokens.WithAlpha(Tokens.BoardRed, 0.12f);
            p.BeginPath();
            p.MoveTo(centre);
            foreach (Vector2 e in edge) p.LineTo(e);
            p.ClosePath();
            p.Fill();

            p.strokeColor = Tokens.WithAlpha(Tokens.BoardRed, 0.85f);
            p.lineWidth = 1.5f;
            p.lineJoin = LineJoin.Round;
            p.BeginPath();
            p.MoveTo(centre);
            foreach (Vector2 e in edge) p.LineTo(e);
            p.ClosePath();
            p.Stroke();
        }

        // A guard's patrol: a dashed red loop with a filled circle at each waypoint.
        void GuardRoute(Painter2D p, IntelRecord guard)
        {
            if (guard.path == null || guard.path.Length < 2) return;
            p.strokeColor = Tokens.BoardRed;
            p.lineWidth = 2f;
            p.lineCap = LineCap.Butt;
            for (int i = 0; i < guard.path.Length; i++)
            {
                Vector3 wa = guard.path[i], wb = guard.path[(i + 1) % guard.path.Length];
                if (Model.SheetOf(wa.y) != Model.Tab || Model.SheetOf(wb.y) != Model.Tab) continue;
                Dashed(p, Model.WorldToBoard(wa), Model.WorldToBoard(wb), 7f, 5f);
            }

            p.fillColor = Tokens.BoardRed;
            for (int i = 0; i < guard.path.Length; i++)
            {
                if (Model.SheetOf(guard.path[i].y) != Model.Tab) continue;
                p.BeginPath();
                p.Arc(Model.WorldToBoard(guard.path[i]), 3.5f, Angle.Degrees(0f), Angle.Degrees(360f));
                p.ClosePath();
                p.Fill();
            }
        }

        static void Dashed(Painter2D p, Vector2 a, Vector2 b, float dash, float gap)
        {
            float length = Vector2.Distance(a, b);
            if (length < 0.5f) return;
            Vector2 d = (b - a) / length;
            p.BeginPath();
            for (float s = 0f; s < length; s += dash + gap)
            {
                p.MoveTo(a + d * s);
                p.LineTo(a + d * Mathf.Min(length, s + dash));
            }

            p.Stroke();
        }

        // The architectural door symbol at the opening: a gap in the wall, the leaf and its swing. The wall is the
        // nearest room edge; the leaf swings into the room whose edge it is.
        void Door(Painter2D p, IntelRecord door, IReadOnlyList<IntelRecord> records)
        {
            Vector3 w = door.position;
            float best = 0.8f;
            bool alongZ = false;
            float wallCoord = 0f, inward = 1f;
            foreach (IntelRecord room in records)
            {
                if (room.kind != IntelKind.Room || !PlanBoardModel.IsRoomShape(room)) continue;
                float minX = Mathf.Min(room.path[0].x, room.path[1].x), maxX = Mathf.Max(room.path[0].x, room.path[1].x);
                float minZ = Mathf.Min(room.path[0].z, room.path[1].z), maxZ = Mathf.Max(room.path[0].z, room.path[1].z);
                bool inZ = w.z > minZ - 0.3f && w.z < maxZ + 0.3f, inX = w.x > minX - 0.3f && w.x < maxX + 0.3f;
                if (inZ && Mathf.Abs(w.x - minX) < best) { best = Mathf.Abs(w.x - minX); alongZ = true; wallCoord = minX; inward = 1f; }
                if (inZ && Mathf.Abs(w.x - maxX) < best) { best = Mathf.Abs(w.x - maxX); alongZ = true; wallCoord = maxX; inward = -1f; }
                if (inX && Mathf.Abs(w.z - minZ) < best) { best = Mathf.Abs(w.z - minZ); alongZ = false; wallCoord = minZ; inward = 1f; }
                if (inX && Mathf.Abs(w.z - maxZ) < best) { best = Mathf.Abs(w.z - maxZ); alongZ = false; wallCoord = maxZ; inward = -1f; }
            }

            float half = DoorWidth * 0.5f;
            Vector3 hingeW, otherW, leafW;
            if (best >= 0.8f)
            {
                // No known wall near it: a small blue leaf symbol on the spot.
                hingeW = new Vector3(w.x - half, w.y, w.z);
                otherW = new Vector3(w.x + half, w.y, w.z);
                leafW = new Vector3(w.x - half, w.y, w.z + DoorWidth);
            }
            else if (alongZ)
            {
                hingeW = new Vector3(wallCoord, w.y, w.z - half);
                otherW = new Vector3(wallCoord, w.y, w.z + half);
                leafW = new Vector3(wallCoord + inward * DoorWidth, w.y, w.z - half);
            }
            else
            {
                hingeW = new Vector3(w.x - half, w.y, wallCoord);
                otherW = new Vector3(w.x + half, w.y, wallCoord);
                leafW = new Vector3(w.x - half, w.y, wallCoord + inward * DoorWidth);
            }

            Vector2 hinge = Model.WorldToBoard(hingeW), other = Model.WorldToBoard(otherW), leaf = Model.WorldToBoard(leafW);
            if (best < 0.8f)
            {
                p.strokeColor = Tokens.BoardPaper;
                p.lineWidth = 5f;
                p.lineCap = LineCap.Butt;
                p.BeginPath();
                p.MoveTo(hinge);
                p.LineTo(other);
                p.Stroke();
            }

            p.strokeColor = Tokens.BoardBlue;
            p.lineWidth = 2f;
            p.BeginPath();
            p.MoveTo(hinge);
            p.LineTo(leaf);
            p.Stroke();

            float radius = Vector2.Distance(hinge, leaf);
            float a0 = Mathf.Atan2(leaf.y - hinge.y, leaf.x - hinge.x) * Mathf.Rad2Deg;
            float a1 = Mathf.Atan2(other.y - hinge.y, other.x - hinge.x) * Mathf.Rad2Deg;
            float sweep = Mathf.DeltaAngle(a0, a1);
            p.lineWidth = 1f;
            p.BeginPath();
            p.Arc(hinge, radius, Angle.Degrees(a0), Angle.Degrees(a0 + sweep), sweep >= 0f ? ArcDirection.Clockwise : ArcDirection.CounterClockwise);
            p.Stroke();

            // A read lock shows as a filled dot on the leaf.
            if (!string.IsNullOrEmpty(door.facts))
            {
                p.fillColor = Tokens.BoardBlue;
                p.BeginPath();
                p.Arc(Vector2.Lerp(hinge, leaf, 0.55f), 3f, Angle.Degrees(0f), Angle.Degrees(360f));
                p.ClosePath();
                p.Fill();
            }
        }

        // The van: a 2 x 4 m footprint to scale, long side along the street (world x).
        void Van(Painter2D p, IntelRecord getaway)
        {
            Vector2 c = Model.WorldToBoard(getaway.position);
            float ppm = Model.PixelsPerMetre;
            float w = Mathf.Max(22f, 4f * ppm) * 0.5f, h = Mathf.Max(12f, 2f * ppm) * 0.5f;
            p.fillColor = Tokens.WithAlpha(Tokens.BoardBlue, 0.10f);
            p.strokeColor = Tokens.BoardBlue;
            p.lineWidth = 2f;
            var r = new Rect(c.x - w, c.y - h, 2f * w, 2f * h);
            FillRect(p, r);
            StrokeRect(p, r);
        }

        // The player's route: a 4 px marker line with round joints and a numbered disc at each point.
        void Route(Painter2D p)
        {
            List<Vector3> route = Model.Draft.route;
            p.strokeColor = Tokens.BoardRoute;
            p.lineWidth = 4f;
            p.lineJoin = LineJoin.Round;
            p.lineCap = LineCap.Round;
            bool open = false;
            p.BeginPath();
            for (int i = 0; i < route.Count; i++)
            {
                bool here = Model.SheetOf(route[i].y) == Model.Tab;
                if (!here) { open = false; continue; }
                Vector2 b = Model.WorldToBoard(route[i]);
                if (!open) p.MoveTo(b);
                else p.LineTo(b);
                open = true;
            }

            p.Stroke();
            p.fillColor = Tokens.BoardRoute;
            foreach (Vector3 point in route)
            {
                if (Model.SheetOf(point.y) != Model.Tab) continue;
                p.BeginPath();
                p.Arc(Model.WorldToBoard(point), 10f, Angle.Degrees(0f), Angle.Degrees(360f));
                p.ClosePath();
                p.Fill();
            }
        }

        // Rings: the chosen entry and getaway in blue; the selection in brass 3 px, 4 px off the marker; hover graphite.
        void Halos(Painter2D p)
        {
            Ring(p, Model.Entry, Tokens.BoardBlue, 2f, 18f);
            Ring(p, Model.Getaway, Tokens.BoardBlue, 2f, 18f);
            IntelRecord selected = Model.Selected;
            if (selected != null && selected.kind != IntelKind.Room) Ring(p, selected, Tokens.BoardSelect, 3f, Marker.Size * 0.5f + 5.5f);
            IntelRecord hovered = Model.Hovered;
            if (hovered != null && hovered.kind != IntelKind.Room && hovered.id != Model.SelectedId)
                Ring(p, hovered, Tokens.WithAlpha(Tokens.BoardGraphite, 0.8f), 1.5f, Marker.Size * 0.5f + 5f);
        }

        void Ring(Painter2D p, IntelRecord record, Color colour, float width, float radius)
        {
            if (record == null || !Model.ShowsOn(record, Model.Tab)) return;
            p.strokeColor = colour;
            p.lineWidth = width;
            p.BeginPath();
            p.Arc(MarkerPoint(record), radius, Angle.Degrees(0f), Angle.Degrees(360f));
            p.Stroke();
        }

        static void FillRect(Painter2D p, Rect r)
        {
            p.BeginPath();
            p.MoveTo(new Vector2(r.xMin, r.yMin));
            p.LineTo(new Vector2(r.xMax, r.yMin));
            p.LineTo(new Vector2(r.xMax, r.yMax));
            p.LineTo(new Vector2(r.xMin, r.yMax));
            p.ClosePath();
            p.Fill();
        }

        static void StrokeRect(Painter2D p, Rect r)
        {
            p.BeginPath();
            p.MoveTo(new Vector2(r.xMin, r.yMin));
            p.LineTo(new Vector2(r.xMax, r.yMin));
            p.LineTo(new Vector2(r.xMax, r.yMax));
            p.LineTo(new Vector2(r.xMin, r.yMax));
            p.ClosePath();
            p.Stroke();
        }
    }
}