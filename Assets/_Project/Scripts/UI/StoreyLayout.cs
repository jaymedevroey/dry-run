using System;
using System.Collections.Generic;
using System.Globalization;
using System.Text;
using DryRun.Heist;
using DryRun.Level;
using UnityEngine;

namespace DryRun.UI
{
    // One sheet of the plan board: a storey counted from the ground floor (0), up positive, down negative, or the roof.
    // Two storeys are the same sheet when both are the roof or both have the same number, so BoardStorey.Roof names
    // the roof of any building however many floors are under it.
    public readonly struct BoardStorey : IEquatable<BoardStorey>
    {
        public readonly int Number;
        public readonly bool IsRoof;

        public BoardStorey(int number, bool roof = false)
        {
            Number = roof ? 0 : number;
            IsRoof = roof;
        }

        public static readonly BoardStorey Basement = new BoardStorey(-1);
        public static readonly BoardStorey Ground = new BoardStorey(0);
        public static readonly BoardStorey First = new BoardStorey(1);
        public static readonly BoardStorey Second = new BoardStorey(2);
        public static readonly BoardStorey Roof = new BoardStorey(0, true);

        static readonly string[] Ordinals = { "Ground", "First", "Second", "Third", "Fourth", "Fifth" };

        // The sheet's name: its tab, its capture file and its element names ("plan-tab-" + Name).
        public string Name
        {
            get
            {
                if (IsRoof) return "Roof";
                if (Number == -1) return "Basement";
                if (Number < -1) return "Basement " + (-Number).ToString(CultureInfo.InvariantCulture);
                return Number < Ordinals.Length ? Ordinals[Number] : "Floor " + Number.ToString(CultureInfo.InvariantCulture);
            }
        }

        public bool Equals(BoardStorey other) => IsRoof == other.IsRoof && Number == other.Number;
        public override bool Equals(object obj) => obj is BoardStorey other && Equals(other);
        public override int GetHashCode() => IsRoof ? int.MaxValue : Number;
        public static bool operator ==(BoardStorey a, BoardStorey b) => a.Equals(b);
        public static bool operator !=(BoardStorey a, BoardStorey b) => !a.Equals(b);
        public override string ToString() => Name;
    }

    // The storeys of one building, bottom up, each with the height of its floor: the plan board's sheets. A point
    // belongs to the highest storey whose floor is at most BelowFloor above it, so a prop sunk into a slab or a room
    // bound drawn a few centimetres under its floor stays on its own sheet, and everything between two floors (a
    // ceiling camera, a half landing) belongs to the storey under it. Rooms go by their floor (bounds min).
    public sealed class StoreyLayout
    {
        public const float BelowFloor = 0.15f;       // m: a point this far under a floor still belongs to that floor
        public const float RoomFloorOffset = 0.1f;   // m: a room's bounds start up to this far under its floor
        public const float MinStoreyHeight = 1.8f;   // m: room floors closer than this are one storey (a light well, a step)

        readonly BoardStorey[] storeys;
        readonly float[] floors;

        StoreyLayout(BoardStorey[] storeys, float[] floors)
        {
            this.storeys = storeys;
            this.floors = floors;
        }

        public IReadOnlyList<BoardStorey> Storeys => storeys;
        public int Count => storeys.Length;
        public BoardStorey Bottom => storeys[0];
        public BoardStorey Top => storeys[storeys.Length - 1];

        public bool Has(BoardStorey storey) => IndexOf(storey) >= 0;

        public int IndexOf(BoardStorey storey) => Array.IndexOf(storeys, storey);

        // The floor of a storey; a storey this building does not have gets the floor of the nearest one it has.
        public float FloorOf(BoardStorey storey)
        {
            int i = IndexOf(storey);
            if (i >= 0) return floors[i];
            if (storey.IsRoof) return floors[floors.Length - 1];
            int best = 0;
            for (int k = 1; k < storeys.Length; k++)
                if (!storeys[k].IsRoof && Mathf.Abs(storeys[k].Number - storey.Number) < Mathf.Abs(storeys[best].Number - storey.Number)) best = k;
            return floors[best];
        }

        public BoardStorey Of(float y)
        {
            for (int i = storeys.Length - 1; i > 0; i--)
                if (y >= floors[i] - BelowFloor) return storeys[i];
            return storeys[0];
        }

        public BoardStorey Of(IntelRecord record)
        {
            bool room = record.kind == IntelKind.Room && PlanBoardModel.IsRoomShape(record);
            return Of(room ? Mathf.Min(record.path[0].y, record.path[1].y) + RoomFloorOffset : record.position.y);
        }

        // The storey one up (+1) or down (-1), or the same storey at the top or bottom.
        public BoardStorey Step(BoardStorey from, int by)
        {
            int i = IndexOf(from);
            if (i < 0) i = IndexOf(Of(FloorOf(from)));
            return storeys[Mathf.Clamp(i + by, 0, storeys.Length - 1)];
        }

        public bool IsAbove(BoardStorey a, BoardStorey b) => IndexOf(a) > IndexOf(b);

        public string Describe()
        {
            var text = new StringBuilder();
            for (int i = 0; i < storeys.Length; i++)
            {
                if (i > 0) text.Append(", ");
                text.Append(storeys[i].Name).Append(' ').Append(floors[i].ToString("0.00", CultureInfo.InvariantCulture));
            }

            return text.ToString();
        }

        // ---- sources ----

        // A board opened on records alone, with no level to read: the M3 jeweller's sheets (basement, ground, roof).
        public static readonly StoreyLayout Default = FromFloors(new[] { -2.6f, 0f, 3.2f }, true);

        // Storeys at the given floor heights. The storey whose floor is nearest 0 m is the ground floor; roofTop makes the
        // top one the roof.
        public static StoreyLayout FromFloors(IList<float> floorHeights, bool roofTop = false)
        {
            var heights = new List<float>(floorHeights);
            heights.Sort();
            if (heights.Count == 0) heights.Add(0f);
            var roof = new bool[heights.Count];
            if (roofTop && heights.Count > 1) roof[heights.Count - 1] = true;
            return Build(heights, roof);
        }

        // The level in the open scenes: RoomVolume.All. Null when no room volume is loaded.
        public static StoreyLayout FromLevel()
        {
            var rooms = new List<RoomVolume>();
            foreach (RoomVolume volume in RoomVolume.All)
                if (volume != null) rooms.Add(volume);
            return rooms.Count == 0 ? null : FromRooms(rooms);
        }

        // Room volumes grouped into storeys by the bottom of their bounds: sorted by it, a new storey starts where a room
        // starts MinStoreyHeight or more above the first room of the storey under it. A storey's floor is the anchor
        // height its rooms share most (RoomVolume.anchor is the room's standing point); a tie goes to the lower. A storey
        // whose every room is named Roof (or starts with it) is the roof.
        public static StoreyLayout FromRooms(IList<RoomVolume> rooms)
        {
            var sorted = new List<RoomVolume>(rooms);
            sorted.Sort((a, b) => a.bounds.min.y.CompareTo(b.bounds.min.y));
            var groups = new List<List<RoomVolume>>();
            float start = float.NegativeInfinity;
            foreach (RoomVolume room in sorted)
            {
                if (groups.Count == 0 || room.bounds.min.y - start >= MinStoreyHeight)
                {
                    groups.Add(new List<RoomVolume>());
                    start = room.bounds.min.y;
                }

                groups[groups.Count - 1].Add(room);
            }

            var heights = new List<float>();
            var roof = new bool[groups.Count];
            for (int g = 0; g < groups.Count; g++)
            {
                var votes = new Dictionary<int, int>();
                bool allRoof = true;
                foreach (RoomVolume room in groups[g])
                {
                    int cm = Mathf.RoundToInt(room.anchor.y * 100f);
                    votes[cm] = votes.TryGetValue(cm, out int n) ? n + 1 : 1;
                    allRoof &= room.roomName != null && room.roomName.StartsWith("Roof", StringComparison.OrdinalIgnoreCase);
                }

                int best = int.MaxValue, bestVotes = 0;
                foreach (KeyValuePair<int, int> vote in votes)
                    if (vote.Value > bestVotes || (vote.Value == bestVotes && vote.Key < best)) { best = vote.Key; bestVotes = vote.Value; }
                heights.Add(best / 100f);
                roof[g] = allRoof && g == groups.Count - 1 && groups.Count > 1;
            }

            return Build(heights, roof);
        }

        static StoreyLayout Build(List<float> heights, bool[] roof)
        {
            int ground = 0;
            for (int i = 1; i < heights.Count; i++)
                if (Mathf.Abs(heights[i]) < Mathf.Abs(heights[ground])) ground = i;
            var storeys = new BoardStorey[heights.Count];
            for (int i = 0; i < heights.Count; i++) storeys[i] = new BoardStorey(i - ground, roof[i]);
            return new StoreyLayout(storeys, heights.ToArray());
        }
    }
}
