using System.Collections.Generic;
using DryRun.Heist;
using UnityEngine;

namespace DryRun.UI
{
    // One end of something that leaves a sheet for another: a traversal link's end (the record's path), a leg of a
    // guard's route, or a leg of the drawn route. Sheet is where Here is drawn; Other is where it goes.
    public readonly struct LinkEnd
    {
        public readonly string Id;            // the record id, or PlanBoardModel.RouteId for the drawn route
        public readonly IntelRecord Record;   // null for the drawn route
        public readonly int Leg;              // index of Here in the record's path (or the route)
        public readonly Vector3 Here, There;
        public readonly BoardStorey Sheet, Other;
        public readonly bool Up;              // Other is above Sheet

        public LinkEnd(string id, IntelRecord record, int leg, Vector3 here, Vector3 there, BoardStorey sheet, BoardStorey other, bool up)
        {
            Id = id;
            Record = record;
            Leg = leg;
            Here = here;
            There = there;
            Sheet = sheet;
            Other = other;
            Up = up;
        }

        // The element key of this end on the map: plan-link:<Key>.
        public string Key => Id + "#" + Leg + (Up ? "up" : "down");
    }

    // Everything the plan board knows and decides, without drawing it: the records per storey, the world to board
    // mapping, hit testing, the selection and the draft plan with its cost and validity. Built from an Intel store and a
    // StoreyLayout and nothing else, so it works with no level loaded. The sheets are the layout's storeys, bottom up.
    public sealed class PlanBoardModel
    {
        public const float MarkerRadius = 10f;         // board units: how close a click or hover has to be to a marker
        public const float Margin = 1.5f;              // metres of empty board around what is known
        public const float MinimumSpan = 12f;          // metres: a board with one record still has a sensible scale
        public const float MaxZoom = 6f;
        public const string RouteId = "route";

        // The draft survives scene loads for as long as the run's Intel does: Session.Begin starts a new store and
        // with it a fresh draft.
        static Intel draftIntel;
        static Plan draft;

        readonly Intel intel;
        readonly Dictionary<BoardStorey, List<IntelRecord>> byStorey = new Dictionary<BoardStorey, List<IntelRecord>>();
        readonly Dictionary<BoardStorey, List<LinkEnd>> linksByStorey = new Dictionary<BoardStorey, List<LinkEnd>>();
        static readonly List<IntelRecord> NoRecords = new List<IntelRecord>();
        Rect world;                                    // x: world x, y: world z
        Rect board;
        float scale;
        Vector2 centre;                                // world x and z at the centre of the board

        public Plan Draft { get; }
        public StoreyLayout Storeys { get; }
        public BoardStorey Tab = BoardStorey.Ground;
        public string SelectedId;
        public string HoveredId;
        public float Zoom { get; private set; } = 1f;   // 1: everything known fits the board

        // Requests a scene load. Session.Load in the game; tests put a recorder here.
        public System.Action<LevelPhase> Load = Session.Load;

        public PlanBoardModel(Intel intel, StoreyLayout storeys = null)
        {
            this.intel = intel ?? new Intel();
            Storeys = storeys ?? StoreyLayout.Default;
            if (!Storeys.Has(Tab)) Tab = Storeys.Of(0f);
            if (draftIntel != this.intel || draft == null)
            {
                draft = Session.Plan != null ? Session.Plan.Copy() : new Plan();
                draftIntel = this.intel;
            }

            Draft = draft;
            Refresh();
            SetBoardRect(new Rect(0f, 0f, 800f, 600f));
        }

        public Intel Intel => intel;
        public Rect BoardRect => board;
        public Rect WorldRect => world;
        public float PixelsPerMetre => scale;

        public IntelRecord Selected => intel.Get(SelectedId);
        public IntelRecord Hovered => intel.Get(HoveredId);
        public IntelRecord Entry => intel.Get(Draft.entryId);
        public IntelRecord Getaway => intel.Get(Draft.getawayId);

        // Regroups the records by storey and recomputes the board extents. Call after the Intel changes.
        public void Refresh()
        {
            byStorey.Clear();
            linksByStorey.Clear();
            foreach (BoardStorey storey in Storeys.Storeys)
            {
                byStorey[storey] = new List<IntelRecord>();
                linksByStorey[storey] = new List<LinkEnd>();
            }

            bool any = false;
            float minX = 0f, maxX = 0f, minZ = 0f, maxZ = 0f;
            void Grow(Vector3 p)
            {
                if (!any) { minX = maxX = p.x; minZ = maxZ = p.z; any = true; return; }
                minX = Mathf.Min(minX, p.x); maxX = Mathf.Max(maxX, p.x);
                minZ = Mathf.Min(minZ, p.z); maxZ = Mathf.Max(maxZ, p.z);
            }

            var all = new List<IntelRecord>(intel.Records);
            all.Sort((a, b) => string.CompareOrdinal(a.id, b.id));
            foreach (IntelRecord record in all)
            {
                byStorey[SheetOf(record)].Add(record);
                AddLinks(record);
                if (record.kind == IntelKind.Room && !IsRoomShape(record)) continue;
                if (record.kind != IntelKind.Room) Grow(record.position);
                if (record.path != null) foreach (Vector3 p in record.path) Grow(p);
            }

            if (!any) { minX = -MinimumSpan * 0.5f; maxX = MinimumSpan * 0.5f; minZ = -MinimumSpan * 0.5f; maxZ = MinimumSpan * 0.5f; }
            minX -= Margin; maxX += Margin; minZ -= Margin; maxZ += Margin;
            float growX = Mathf.Max(0f, MinimumSpan - (maxX - minX)) * 0.5f;
            float growZ = Mathf.Max(0f, MinimumSpan - (maxZ - minZ)) * 0.5f;
            world = Rect.MinMaxRect(minX - growX, minZ - growZ, maxX + growX, maxZ + growZ);
            if (Zoom <= 1f) centre = world.center;
            Fit();
        }

        // The records drawn on a sheet (a storey this building does not have holds none).
        public IReadOnlyList<IntelRecord> On(BoardStorey storey) => byStorey.TryGetValue(storey, out List<IntelRecord> list) ? list : NoRecords;

        // ---- storeys ----

        public static bool IsRoomShape(IntelRecord record) => record.path != null && record.path.Length >= 2;

        // The sheet a record is drawn on: rooms by their floor (bounds min), everything else by its position.
        public BoardStorey SheetOf(IntelRecord record) => Storeys.Of(record);

        public BoardStorey SheetOf(float y) => Storeys.Of(y);

        public float FloorOf(BoardStorey storey) => Storeys.FloorOf(storey);

        // The same on StoreyLayout.Default, the layout of a board built on records alone (M3 API, kept for its callers).
        public static BoardStorey StoreyOf(IntelRecord record) => StoreyLayout.Default.Of(record);

        public static BoardStorey StoreyOf(float y) => StoreyLayout.Default.Of(y);

        public static float FloorHeight(BoardStorey storey) => StoreyLayout.Default.FloorOf(storey);

        // Moves the tab one sheet up (+1) or down (-1); stays at the top or bottom sheet.
        public BoardStorey StepTab(int by)
        {
            Tab = Storeys.Step(Tab, by);
            HoveredId = null;
            return Tab;
        }

        // ---- links between sheets ----

        // Paths that leave a sheet: a guard's patrol (a loop), a traversal link's ends, anything else with a path. Rooms
        // (bounds) and cameras (sweep ends on the floor) have paths that are not routes.
        static bool HasRoute(IntelRecord record) =>
            record.path != null && record.path.Length >= 2 && record.kind != IntelKind.Room && record.kind != IntelKind.Camera;

        void AddLinks(IntelRecord record)
        {
            if (!HasRoute(record)) return;
            Vector3[] path = record.path;
            bool loop = record.kind == IntelKind.Guard;
            int legs = loop ? path.Length : path.Length - 1;
            for (int i = 0; i < legs; i++)
                AddLeg(linksByStorey, record.id, record, i, (i + 1) % path.Length, path[i], path[(i + 1) % path.Length]);
        }

        void AddLeg(Dictionary<BoardStorey, List<LinkEnd>> into, string id, IntelRecord record, int ia, int ib, Vector3 a, Vector3 b)
        {
            BoardStorey sa = SheetOf(a.y), sb = SheetOf(b.y);
            if (sa == sb) return;
            bool up = Storeys.IsAbove(sb, sa);
            into[sa].Add(new LinkEnd(id, record, ia, a, b, sa, sb, up));
            into[sb].Add(new LinkEnd(id, record, ib, b, a, sb, sa, !up));
        }

        // Every end on a sheet of something that goes to another sheet, the drawn route included.
        public List<LinkEnd> LinksOn(BoardStorey storey)
        {
            var list = new List<LinkEnd>();
            if (linksByStorey.TryGetValue(storey, out List<LinkEnd> records)) list.AddRange(records);
            List<Vector3> route = Draft.route;
            var ofRoute = new Dictionary<BoardStorey, List<LinkEnd>>();
            foreach (BoardStorey s in Storeys.Storeys) ofRoute[s] = new List<LinkEnd>();
            for (int i = 0; i + 1 < route.Count; i++) AddLeg(ofRoute, RouteId, null, i, i + 1, route[i], route[i + 1]);
            if (ofRoute.TryGetValue(storey, out List<LinkEnd> legs)) list.AddRange(legs);
            return list;
        }

        // Where a record is drawn on a sheet: its marker on its own sheet, else the end of its path on that sheet (a
        // guard's route on another floor, a link's far end). False when it does not show on that sheet.
        public bool PointOn(IntelRecord record, BoardStorey storey, out Vector3 point)
        {
            point = record != null ? record.position : Vector3.zero;
            if (record == null) return false;
            if (SheetOf(record) == storey) return true;
            if (!linksByStorey.TryGetValue(storey, out List<LinkEnd> ends)) return false;
            foreach (LinkEnd end in ends)
                if (end.Record == record) { point = end.Here; return true; }
            return false;
        }

        public bool ShowsOn(IntelRecord record, BoardStorey storey) => PointOn(record, storey, out _);

        // Route points on a sheet, by index.
        public List<int> RouteOn(BoardStorey storey)
        {
            var list = new List<int>();
            for (int i = 0; i < Draft.route.Count; i++)
                if (SheetOf(Draft.route[i].y) == storey) list.Add(i);
            return list;
        }

        // ---- mapping: plan view, world +x to the right, world +z up the board, one scale for both axes ----

        public void SetBoardRect(Rect rect)
        {
            board = rect;
            Fit();
        }

        void Fit()
        {
            float fit = world.width > 0f && world.height > 0f && board.width > 0f && board.height > 0f
                ? Mathf.Min(board.width / world.width, board.height / world.height)
                : 1f;
            scale = fit * Zoom;
            ClampCentre();
        }

        // Keeps the view over what is known: the board centre never leaves the known extent.
        void ClampCentre()
        {
            centre.x = Mathf.Clamp(centre.x, world.xMin, world.xMax);
            centre.y = Mathf.Clamp(centre.y, world.yMin, world.yMax);
        }

        public Vector2 WorldToBoard(Vector3 point) =>
            new Vector2(board.center.x + (point.x - centre.x) * scale, board.center.y + (centre.y - point.z) * scale);

        public Vector3 BoardToWorld(Vector2 point, BoardStorey storey) =>
            new Vector3(centre.x + (point.x - board.center.x) / scale, FloorOf(storey), centre.y - (point.y - board.center.y) / scale);

        // Zooms by factor, keeping the world point under the board point where it is (the mouse wheel).
        public void ZoomAt(Vector2 at, float factor)
        {
            Vector3 held = BoardToWorld(at, Tab);
            Zoom = Mathf.Clamp(Zoom * factor, 1f, MaxZoom);
            Fit();
            centre = new Vector2(held.x - (at.x - board.center.x) / scale, held.z + (at.y - board.center.y) / scale);
            ClampCentre();
        }

        // Moves the plan with the pointer (a drag of delta board units).
        public void PanBy(Vector2 delta)
        {
            centre += new Vector2(-delta.x / scale, delta.y / scale);
            ClampCentre();
        }

        // Centres the board on a world point at the given zoom.
        public void Focus(Vector3 point, float zoom)
        {
            Zoom = Mathf.Clamp(zoom, 1f, MaxZoom);
            centre = new Vector2(point.x, point.z);
            Fit();
        }

        public void FitAll()
        {
            Zoom = 1f;
            centre = world.center;
            Fit();
        }

        // The outline of a Room record on the board: x and z of its bounds.
        public Rect RoomRect(IntelRecord room)
        {
            Vector2 a = WorldToBoard(room.path[0]);
            Vector2 b = WorldToBoard(room.path[1]);
            return Rect.MinMaxRect(Mathf.Min(a.x, b.x), Mathf.Min(a.y, b.y), Mathf.Max(a.x, b.x), Mathf.Max(a.y, b.y));
        }

        // ---- hit testing on the current tab ----

        // The nearest marker within MarkerRadius (a guard is hit anywhere along his route on this sheet, a link at its
        // end on this sheet); otherwise the smallest room outline under the point; otherwise null.
        public IntelRecord HitTest(Vector2 point)
        {
            IntelRecord best = null;
            float bestDistance = MarkerRadius;
            IntelRecord room = null;
            float roomArea = float.MaxValue;
            foreach (IntelRecord record in On(Tab))
            {
                if (record.kind == IntelKind.Room)
                {
                    if (!IsRoomShape(record)) continue;
                    Rect rect = RoomRect(record);
                    if (rect.Contains(point) && rect.width * rect.height < roomArea) { room = record; roomArea = rect.width * rect.height; }
                    continue;
                }

                float distance = Vector2.Distance(point, WorldToBoard(record.position));
                if (record.kind == IntelKind.Guard && record.path != null) distance = Mathf.Min(distance, RouteDistance(point, record));
                if (distance <= bestDistance) { best = record; bestDistance = distance; }
            }

            if (linksByStorey.TryGetValue(Tab, out List<LinkEnd> ends))
                foreach (LinkEnd end in ends)
                {
                    if (end.Record == null) continue;
                    float distance = Vector2.Distance(point, WorldToBoard(end.Here));
                    if (end.Record.kind == IntelKind.Guard) distance = Mathf.Min(distance, RouteDistance(point, end.Record));
                    if (distance <= bestDistance) { best = end.Record; bestDistance = distance; }
                }

            return best ?? room;
        }

        float RouteDistance(Vector2 point, IntelRecord guard)
        {
            float distance = float.MaxValue;
            for (int i = 0; i < guard.path.Length; i++)
            {
                Vector3 a = guard.path[i], b = guard.path[(i + 1) % guard.path.Length];
                if (SheetOf(a.y) != Tab || SheetOf(b.y) != Tab) continue;
                distance = Mathf.Min(distance, DistanceToSegment(point, WorldToBoard(a), WorldToBoard(b)));
            }

            return distance;
        }

        public static float DistanceToSegment(Vector2 p, Vector2 a, Vector2 b)
        {
            Vector2 ab = b - a;
            float t = ab.sqrMagnitude > 1e-6f ? Mathf.Clamp01(Vector2.Dot(p - a, ab) / ab.sqrMagnitude) : 0f;
            return Vector2.Distance(p, a + ab * t);
        }

        // Selects what is under the point (null clears the selection). Returns the record.
        public IntelRecord Click(Vector2 point)
        {
            IntelRecord hit = HitTest(point);
            SelectedId = hit != null ? hit.id : null;
            return hit;
        }

        // ---- decisions ----

        public IEnumerable<IntelRecord> Known(IntelKind kind)
        {
            var list = new List<IntelRecord>(intel.OfKind(kind));
            list.Sort((a, b) => string.CompareOrdinal(a.label ?? a.id, b.label ?? b.id));
            return list;
        }

        public bool ChooseEntry(string id) => Choose(id, IntelKind.Entry, ref Draft.entryId);

        public bool ChooseGetaway(string id) => Choose(id, IntelKind.Getaway, ref Draft.getawayId);

        bool Choose(string id, IntelKind kind, ref string field)
        {
            IntelRecord record = intel.Get(id);
            if (record == null || record.kind != kind) return false;
            field = id;
            return true;
        }

        public bool Has(ToolId tool) => Draft.loadout.Contains(tool);

        public bool Fits(ToolId tool) => Has(tool) || SlotsUsed + ToolCatalog.Get(tool).slots <= ToolCatalog.SlotBudget;

        // Adds the tool, or takes it out again. Refuses a tool that does not fit in the slots left.
        public bool ToggleTool(ToolId tool)
        {
            if (Draft.loadout.Remove(tool)) return true;
            if (!Fits(tool)) return false;
            Draft.loadout.Add(tool);
            return true;
        }

        public int SlotsUsed => Player.Inventory.SlotsUsed(Draft.loadout);
        public int Cost => PlanRules.Cost(Draft, intel);
        public int Left => PlanRules.Budget - Cost;
        public List<string> Problems => PlanRules.Problems(Draft, intel);
        public bool Valid(out string problem) => PlanRules.Valid(Draft, intel, out problem);

        // The route is a note to self: points on the plan, in world space at the floor of the storey they were drawn on.
        public Vector3 AddRoutePoint(Vector2 boardPoint)
        {
            Vector3 point = BoardToWorld(boardPoint, Tab);
            Draft.route.Add(point);
            return point;
        }

        public void AddRoutePoint(Vector3 worldPoint) => Draft.route.Add(worldPoint);

        public bool RemoveLastRoutePoint()
        {
            if (Draft.route.Count == 0) return false;
            Draft.route.RemoveAt(Draft.route.Count - 1);
            return true;
        }

        public void ClearRoute() => Draft.route.Clear();

        // Stores the plan and requests the night. Refused, with nothing stored or loaded, while the plan is invalid.
        public bool Start()
        {
            if (!Valid(out _)) return false;
            Session.Plan = Draft.Copy();
            Load(LevelPhase.Night);
            return true;
        }

        // Back to the day visit. Intel and the draft stay; the stored plan is left as it was.
        public void ScoutAgain() => Load(LevelPhase.Day);
    }
}
