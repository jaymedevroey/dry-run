using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using DryRun.Heist;
using DryRun.Level;
using UnityEngine;

namespace DryRun.Tutorial
{
    // M6.12: the rules of TUTORIAL_L1 4 to 6, adapted to the #148 result (route A played live; GDD 13.14). Every rule
    // reads only the WorldView. Lines name only what Requires lists (checked by TutorialTests T3); action targets are
    // records the player knows or public places outside (the street, the side passage, the alley).
    public static class HintTable
    {
        // #148 played route A from the day visit to a clean getaway with everything live: A is taught, C is the fallback.
        public static HintRoute DefaultRoute = HintRoute.A;

        public const string BackDoor = "Doors/Back Door", FrontDoor = "Doors/Front Door", StaffDoor = "Doors/Staff Door";
        public const string StaffRoomDoor = "Doors/Staff Room Door", StairDoor = "Doors/Stair Door", OfficeDoor = "Doors/Office Door";
        public const string StockroomDoor = "Doors/Stockroom Door", StrongRoomDoor = "Doors/Strong Room Door";
        public const string Rota = "Ground/Props/Notice Board/Rota", CorridorCamera = "Security/Camera Corridor";

        // Public knowledge: Oskar drove past. The pavement at the east end of the west shop window, where the shop
        // floor and the staff door show through the glass (the slot #148 timed the guard from).
        public static readonly Vector3 WindowVantage = new Vector3(4f, 0f, -2.75f);

        static readonly string[] None = new string[0];

        public static Vector3 Anchor(string area)
        {
            RoomVolume volume = RoomVolume.Find(area);
            return volume != null ? volume.anchor : Vector3.zero;
        }

        // ---- What the player knows, by kind and facts (never by where the scene has it) ---------------------------

        public static IntelRecord GuardRecord(WorldView v) => v.OfKind(IntelKind.Guard).FirstOrDefault(r => r.path != null && r.path.Length > 1);
        public static IntelRecord Checklist(WorldView v) => v.OfKind(IntelKind.Note).FirstOrDefault(r => r.facts != null && r.facts.StartsWith("alarm code"));
        public static bool KnowsCode(WorldView v) => Checklist(v) != null;
        public static IntelRecord Keypad(WorldView v) => v.OfKind(IntelKind.Panel).FirstOrDefault(r => r.facts != null && r.facts.StartsWith("zones"));
        public static bool BatteryFault(WorldView v) { IntelRecord k = Keypad(v); return k != null && k.facts.Contains("BATTERY FAULT"); }
        public static IntelRecord FuseBox(WorldView v) => v.OfKind(IntelKind.FuseBox).FirstOrDefault();
        public static IntelRecord BeltCard(WorldView v) => v.OfKind(IntelKind.KeyCard).FirstOrDefault(r => r.facts != null && r.facts.Contains("on a belt"));
        public static IntelRecord LootLabelled(WorldView v, string part) => v.OfKind(IntelKind.Loot).FirstOrDefault(r => r.label != null && r.label.ToLowerInvariant().Contains(part));
        public static IntelRecord WindowPiece(WorldView v) => LootLabelled(v, "display");
        public static IntelRecord CashBox(WorldView v) => LootLabelled(v, "cash");
        public static IntelRecord Room(WorldView v, string name) => v.OfKind(IntelKind.Room).FirstOrDefault(r => r.room == name);

        public static string Entry(WorldView v) => Session.Plan != null && Session.Plan.entryId != null ? Session.Plan.entryId : BackDoor;

        // A way in other than the customers' front door whose lock was read.
        static bool BackEntryRead(WorldView v) => v.OfKind(IntelKind.Entry).Any(r => r.id != FrontDoor && r.facts != null);

        static IntelRecord EntryUnread(WorldView v, float within) =>
            v.OfKind(IntelKind.Entry).Where(r => r.id != FrontDoor && r.facts == null && v.FlatDistance(r.position) <= within)
                .OrderBy(r => v.FlatDistance(r.position)).FirstOrDefault();

        static bool RouteFacts(WorldView v) =>
            v.Store.Route == HintRoute.C
                ? GuardRecord(v) != null && BatteryFault(v) && FuseBox(v) != null
                : GuardRecord(v) != null && KnowsCode(v);

        // A point on the far side of a known door, seen from where the player stands.
        public static Vector3 Beyond(WorldView v, IntelRecord door, float distance)
        {
            Vector3 to = door.position - v.PlayerPosition;
            to.y = 0f;
            Vector3 p = door.position + (to.sqrMagnitude > 1e-4f ? to.normalized : Vector3.forward) * distance;
            p.y = v.PlayerPosition.y;
            return p;
        }

        // A point `distance` from a known thing, back towards where the player stands.
        public static Vector3 Toward(Vector3 thing, Vector3 from, float distance)
        {
            Vector3 to = from - thing;
            to.y = 0f;
            Vector3 p = thing + (to.sqrMagnitude > 1e-4f ? to.normalized : Vector3.back) * distance;
            p.y = from.y;
            return p;
        }

        // GDD 13.14: a camera is blind under its own bracket. The floor point `out` metres from the wall below it, along
        // the middle of the sweep the day read (the record's two sweep ends).
        public static Vector3? UnderBracket(IntelRecord camera, float outFromWall)
        {
            if (camera == null || camera.path == null || camera.path.Length < 2) return null;
            Vector3 head = camera.position, middle = (camera.path[0] + camera.path[1]) * 0.5f;
            Vector3 along = middle - head;
            along.y = 0f;
            if (along.sqrMagnitude < 1e-4f) return null;
            Vector3 p = head + along.normalized * outFromWall;
            p.y = camera.path[0].y;
            return p;
        }

        // The nearest known way out to a public place from where the player stands: an entry that opens by hand from
        // inside, or the customers' door.
        public static IntelRecord NearestWayOut(WorldView v) =>
            v.OfKind(IntelKind.Entry).Where(r => r.id == FrontDoor || (r.facts != null && r.facts.Contains("opens by hand from inside")))
                .OrderBy(r => v.FlatDistance(r.position)).FirstOrDefault();

        static string Tier(IntelRecord door)
        {
            if (door == null || door.facts == null) return null;
            foreach (string part in door.facts.Split(','))
                if (part.Trim().StartsWith("tier ")) return part.Trim();
            return null;
        }

        static string[] Ids(params IntelRecord[] records) => records.Where(r => r != null).Select(r => r.id).ToArray();
        // A fresh copy each call: a test may change its copy without touching the next run.
        public static List<HintRule> L1()
        {
            var rules = new List<HintRule>();
            rules.AddRange(Day());
            rules.AddRange(Planning());
            rules.AddRange(Night());
            return rules;
        }

        static bool Was(WorldView v, string id) => v.Store.Done.Contains(id);

        // ---- Day (TUTORIAL_L1 4) ---------------------------------------------------------------------------------

        static IEnumerable<HintRule> Day()
        {
            const LevelPhase day = LevelPhase.Day;
            yield return new HintRule
            {
                Id = "D0", Phase = day, Beat = 0, Stall = 3f, DoneOnShow = true,
                When = v => v.ReconState == Recon.State.Visiting,
                Line = _ => "I'm across the street. Take your time out front. Whatever you study, you'll have on the board tonight.",
            };
            yield return new HintRule
            {
                Id = "D1", Phase = day, Beat = 1, Stall = 12f,
                When = v => Was(v, "D0") && v.Outside,
                Done = v => v.Intel.Count >= 4,
                Line = _ => "Stand still and look. A door, a window, a camera: give each a second.",
                Action = _ => new GuidanceAction(GuidanceVerb.LookAround),
            };
            yield return new HintRule
            {
                Id = "D2", Phase = day, Beat = 2, Stall = 20f,
                When = v => Was(v, "D1") && v.Outside,
                Done = v => v.Count(IntelKind.Entry) >= 2,
                Line = _ => "Every shop has a back door. The side passage runs to the alley.",
                Action = _ => new GuidanceAction(GuidanceVerb.Go, null, Anchor("Alley")),
            };
            yield return new HintRule
            {
                Id = "D3", Phase = day, Beat = 3, Stall = 10f,
                When = v => EntryUnread(v, 8f) != null,
                Done = BackEntryRead,
                Requires = v => Ids(EntryUnread(v, 8f)),
                Line = _ => "Get within arm's length of that door. A lock tells you its make and how it opens.",
                Action = v => new GuidanceAction(GuidanceVerb.Study, EntryUnread(v, 8f)?.id),
            };
            yield return new HintRule
            {
                Id = "D4", Phase = day, Beat = 4, Stall = 15f, Settles = false,
                When = v => Was(v, "D2") && v.Outside,
                Done = v => v.Count(IntelKind.Getaway) >= 1,
                Line = _ => "Find where a van can wait. Look at the bays.",
                Action = _ => new GuidanceAction(GuidanceVerb.Go, null, Anchor("Alley")),
            };
            yield return new HintRule
            {
                Id = "D5", Phase = day, Beat = 5, Stall = 20f,
                When = v => Was(v, "D3") && Was(v, "D4"),
                Done = v => v.Store.VisitedShowroom && v.Count(IntelKind.Camera) >= 1,
                Line = _ => "Go in like a customer. Count the cameras before you count the stock.",
                Action = _ => new GuidanceAction(GuidanceVerb.Go, null, Anchor("Showroom")),
            };
            // Silent for a player already waiting by the staff door: he has the idea.
            yield return new HintRule
            {
                Id = "D6", Phase = day, Beat = 6, Stall = 25f,
                When = v => v.InRoom("Showroom") && v.Store.ShowroomSeconds >= 30f && !v.Store.VisitedStaff && v.Knows(StaffDoor) &&
                            v.FlatDistance(v.Record(StaffDoor).position) > 3f,
                Done = v => v.Store.VisitedStaff,
                Requires = _ => new[] { StaffDoor },
                Line = _ => "What we need is behind the staff door. Walk in behind someone, never in front. If they see you back there you get one warning: walk out.",
                Action = _ => new GuidanceAction(GuidanceVerb.Study, StaffDoor),
            };
            // #148: the tailgate that worked is behind the manager on his way out to the floor, through the door he
            // opened, 2 s after it opened. Oskar sees the door and the floor through the window.
            yield return new HintRule
            {
                Id = "D6n", Phase = day, Beat = 7, Stall = 0f, Transient = true,
                When = TailgateNow,
                Done = v => v.Store.VisitedStaff,
                Requires = _ => new[] { StaffDoor },
                Line = _ => "Door's open. Once he's past you, in behind him. Nobody's looking your way.",
                Action = _ => new GuidanceAction(GuidanceVerb.Tailgate, StaffDoor),
            };
            // Behind the staff door with nothing known of what is back there: staff rooms are at the back, by the back
            // door (trade knowledge; the back door is a record the alley gave).
            yield return new HintRule
            {
                Id = "D7d", Phase = day, Beat = 8, Stall = 0.5f,
                When = v => v.Zone != ZoneAccess.Public && v.Speed < 0.3f && GuardRecord(v) == null && !v.Knows(StaffRoomDoor) && Room(v, "Staff Room") == null && v.Knows(BackDoor),
                Done = v => v.Knows(StaffRoomDoor) || Room(v, "Staff Room") != null || GuardRecord(v) != null,
                Requires = _ => new[] { BackDoor },
                Line = _ => "Staff rooms are at the back, by the back door. Find it, quick.",
                Action = v => new GuidanceAction(GuidanceVerb.Go, BackDoor, Toward(v.Record(BackDoor).position, v.PlayerPosition, 1.4f)),
            };
            yield return new HintRule
            {
                Id = "D7r", Phase = day, Beat = 9, Stall = 0.5f,
                When = v => v.Zone != ZoneAccess.Public && v.Speed < 0.3f && GuardRecord(v) == null,
                Done = v => GuardRecord(v) != null,
                Requires = v => v.Knows(Rota) ? new[] { Rota } : None,
                Line = _ => "Staff rooms have a board. Rotas, notes. Read it from close.",
                Action = BoardAction,
            };
            yield return new HintRule
            {
                Id = "D7a", Phase = day, Beat = 10, Stall = 0.5f, Route = HintRoute.A,
                When = v => v.Zone != ZoneAccess.Public && GuardRecord(v) != null && !KnowsCode(v),
                Done = KnowsCode,
                Requires = v => v.Knows(Rota) ? new[] { Rota } : None,
                Line = _ => "Somebody sets the alarm at closing. Closers write the code down. Check that board again.",
                Action = BoardAction,
            };
            yield return new HintRule
            {
                Id = "D7c1", Phase = day, Beat = 11, Stall = 10f, Route = HintRoute.C,
                When = v => Keypad(v) == null && v.InRoom("Corridor"),
                Done = v => Keypad(v) != null,
                Line = _ => "That keypad by the back door. Read what it says.",
                Action = v => new GuidanceAction(GuidanceVerb.LookAround),
            };
            yield return new HintRule
            {
                Id = "D7c2", Phase = day, Beat = 12, Stall = 20f, Route = HintRoute.C,
                When = v => BatteryFault(v) && FuseBox(v) == null,
                Done = v => FuseBox(v) != null,
                Requires = v => Ids(Keypad(v)),
                Line = _ => "Fuse boards are always downstairs. If the alarm has no battery, that's our way.",
                Action = v => Room(v, "Basement Stairs") != null
                    ? new GuidanceAction(GuidanceVerb.Go, null, RoomVolume.Find("Basement Stairs").anchor)
                    : new GuidanceAction(GuidanceVerb.LookAround),
            };
            yield return new HintRule
            {
                Id = "D8", Phase = day, Beat = 13, Stall = 5f,
                When = RouteFacts,
                Done = v => v.ReconState == Recon.State.Left,
                Line = _ => "That's what we need. Out the nearest way and back to the van, no hurry.",
                Action = _ => new GuidanceAction(GuidanceVerb.Leave),
            };
            // #148: the warning comes from the corridor camera on the way to the staff room, and the rota and the
            // checklist are read inside the ten seconds. So the line waits while the board is in reach and the
            // timer has time left, then sends him out of the nearest door, not back the way he came.
            yield return new HintRule
            {
                Id = "DX1", Phase = day, Beat = 20, Stall = 0f, Danger = true,
                When = v => v.ReconState == Recon.State.Warned && (v.WarnTimer <= 2.5f || (RouteFacts(v) && v.SinceProgress >= 1.5f && v.Speed < 0.3f)),
                Done = v => v.ReconState != Recon.State.Warned,
                Requires = v => Ids(NearestWayOut(v)),
                Line = _ => "They've seen you. Out to a public place, now: the nearest door out.",
                Action = v =>
                {
                    IntelRecord door = NearestWayOut(v);
                    return door != null
                        ? new GuidanceAction(GuidanceVerb.Go, door.id, Beyond(v, door, 1.6f))
                        : new GuidanceAction(GuidanceVerb.Go, null, Anchor("Showroom"));
                },
            };
            yield return new HintRule
            {
                Id = "DX2", Phase = day, Beat = 21, Stall = 0f, Danger = true, MaxRepeats = 1,
                When = v => v.ReconState == Recon.State.Ejected,
                Line = _ => "You're out. What you saw, you keep. Heat's up: they'll lock up tighter tonight.",
            };
        }

        // Every condition is something Oskar sees through the window: the staff door open, a member of staff by it on
        // the shop floor, the day guard (when he is on the floor) turned away from it, the player close to it.
        static bool TailgateNow(WorldView v)
        {
            if (!v.InRoom("Showroom") || !v.StaffDoorOpen || !v.Knows(StaffDoor)) return false;
            Vector3 door = v.Record(StaffDoor).position;
            if (v.FlatDistance(door) > 4f) return false;
            bool staffByDoor = false;
            foreach (Sighting s in v.Seen)
            {
                Vector3 a = s.Position, b = door;
                a.y = b.y = 0f;
                if (s.Role == Civilian.Role.Staff && Vector3.Distance(a, b) <= 2.5f) staffByDoor = true;
                if (s.Role == Civilian.Role.Guard)
                {
                    Vector3 to = b - a;
                    float bearing = Mathf.Atan2(to.x, to.z) * Mathf.Rad2Deg;
                    if (Mathf.Abs(Mathf.DeltaAngle(s.Yaw, bearing)) <= 50f) return false;
                }
            }

            return staffByDoor;
        }

        // The board in the staff room: study the record once it is known; else the staff room, once it or its door is.
        static GuidanceAction BoardAction(WorldView v)
        {
            IntelRecord checklist = Checklist(v);
            if (GuardRecord(v) != null && checklist == null && v.Knows(Rota)) return new GuidanceAction(GuidanceVerb.Study, Rota);
            if (!v.Knows(Rota) || GuardRecord(v) == null)
            {
                if (v.Knows(Rota)) return new GuidanceAction(GuidanceVerb.Study, Rota);
                IntelRecord room = Room(v, "Staff Room");
                if (room != null && room.path != null && room.path.Length >= 2 && !v.InRoom("Staff Room"))
                {
                    Vector3 centre = (room.path[0] + room.path[1]) * 0.5f;
                    centre.y = v.PlayerPosition.y;
                    return new GuidanceAction(GuidanceVerb.Go, null, centre);
                }

                if (v.Knows(StaffRoomDoor) && !v.InRoom("Staff Room"))
                    return new GuidanceAction(GuidanceVerb.Go, StaffRoomDoor, Beyond(v, v.Record(StaffRoomDoor), 1.2f));
            }

            return new GuidanceAction(GuidanceVerb.LookAround);
        }
        // ---- Planning (TUTORIAL_L1 5) ----------------------------------------------------------------------------

        static bool Has(WorldView v, ToolId tool) => v.Board != null && v.Board.Draft.loadout.Contains(tool);

        // The getaway nearest the way out the night ends by: the front door when the window piece is known (it goes
        // out that way, last), else the entry.
        static IntelRecord LastExit(WorldView v)
        {
            if (WindowPiece(v) != null && v.Knows(FrontDoor)) return v.Record(FrontDoor);
            return v.Board != null ? v.Board.Entry : null;
        }

        static IntelRecord NearestGetaway(WorldView v)
        {
            IntelRecord exit = LastExit(v);
            if (exit == null) return v.OfKind(IntelKind.Getaway).FirstOrDefault();
            // The nearest of the bays that cost nothing, if there is one: a paid bay buys nothing on L1's short walk.
            return v.OfKind(IntelKind.Getaway).OrderBy(r => r.facts == "price 0" ? 0 : 1).ThenBy(r => Vector3.Distance(r.position, exit.position)).FirstOrDefault();
        }

        static IEnumerable<HintRule> Planning()
        {
            const LevelPhase plan = LevelPhase.Planning;
            yield return new HintRule
            {
                Id = "P0", Phase = plan, Beat = 0, Stall = 2f, DoneOnShow = true,
                When = v => v.Board != null,
                Line = _ => "Everything you saw is on that board. Nothing you didn't.",
            };
            yield return new HintRule
            {
                Id = "P1", Phase = plan, Beat = 1, Stall = 10f,
                When = v => v.Board != null && v.Board.Draft.entryId == null && v.Knows(BackDoor),
                Done = v => v.Board != null && v.Board.Draft.entryId != null,
                Requires = v => new[] { BackDoor },
                Focus = _ => BackDoor,
                Line = v => v.Store.Route == HintRoute.C
                    ? "Back door, then the fuse box inside thirty seconds."
                    : "You have the code. The back door gives you thirty seconds to use it.",
                Action = _ => new GuidanceAction(GuidanceVerb.Choose, BackDoor),
            };
            yield return new HintRule
            {
                Id = "P2", Phase = plan, Beat = 2, Stall = 10f,
                When = v => v.Board != null && v.Board.Draft.entryId != null && v.Board.Draft.getawayId == null && NearestGetaway(v) != null,
                Done = v => v.Board != null && v.Board.Draft.getawayId != null,
                Requires = v => Ids(NearestGetaway(v), LastExit(v)),
                Focus = v => NearestGetaway(v)?.id,
                Line = v =>
                {
                    IntelRecord spot = NearestGetaway(v);
                    string name = spot != null && spot.label != null ? spot.label.ToLowerInvariant() : "bay";
                    return LastExit(v) != null && LastExit(v).id == FrontDoor
                        ? $"Park where you come out last. The window piece goes out the front: the {name} is closest."
                        : $"Park where you come out. The {name} is closest to the back door.";
                },
                Action = v => new GuidanceAction(GuidanceVerb.Choose, NearestGetaway(v)?.id),
            };
            yield return new HintRule
            {
                Id = "P3", Phase = plan, Beat = 3, Stall = 10f,
                When = v => v.Board != null && v.Board.Draft.entryId != null && v.Board.Draft.getawayId != null && !Has(v, ToolId.LockPick) &&
                            Tier(v.Board.Entry) != null,
                Done = v => Has(v, ToolId.LockPick),
                Requires = v => Ids(v.Board != null ? v.Board.Entry : null),
                Focus = v => v.Board?.Draft.entryId,
                Line = v => $"The {(v.Board.Entry.label ?? "door").ToLowerInvariant()} is {Tier(v.Board.Entry)}. A pick does it quietly.",
                Action = _ => new GuidanceAction(GuidanceVerb.Toggle, null, null, ToolId.LockPick),
            };
            yield return new HintRule
            {
                Id = "P3d", Phase = plan, Beat = 4, Stall = 5f, Settles = false,
                When = v => v.Board != null && v.Intel.OfKind(IntelKind.Note).Any(r => r.facts == "safe code") && Has(v, ToolId.Drill),
                Done = v => !Has(v, ToolId.Drill),
                Line = _ => "You have the safe code. Leave the drill, it's loud and heavy.",
                Action = _ => new GuidanceAction(GuidanceVerb.Toggle, null, null, ToolId.Drill),
            };
            yield return new HintRule
            {
                Id = "P3b", Phase = plan, Beat = 5, Stall = 0f, Settles = false,
                When = v => v.Board != null && v.Board.Left < 0,
                Done = v => v.Board == null || v.Board.Left >= 0,
                Line = _ => "That's over budget. Drop something.",
            };
            yield return new HintRule
            {
                Id = "P4", Phase = plan, Beat = 6, Stall = 15f,
                When = v => v.Board != null && v.Board.Valid(out _),
                Line = _ => "Plan's good. When you're ready.",
                Action = _ => new GuidanceAction(GuidanceVerb.Start),
            };
        }
        // ---- Night (TUTORIAL_L1 6, as #148 played it) ----------------------------------------------------------------

        static bool Inside(WorldView v) => v.HasPlayer && v.Room != null && !v.Outside;
        static bool Stealth(WorldView v) => v.Heist == HeistState.Phase.Stealth;
        static IntelRecord CorridorCam(WorldView v) => v.Record(CorridorCamera);

        // Inside, in a room none of the rota's points is in.
        public static bool OffHisRound(WorldView v)
        {
            IntelRecord guard = GuardRecord(v);
            if (guard == null || !Inside(v) || v.Zone == ZoneAccess.Public) return false;
            foreach (Vector3 point in guard.path)
            {
                RoomVolume room = RoomVolume.At(point + Vector3.up * 0.1f);
                if (room != null && room.roomName == v.Room) return false;
            }

            return true;
        }
        static bool Lifted(WorldView v) => v.KeyLevel >= 2;
        // The secure wing is open to him: the guard's card, or the stockroom door picked (GDD 13.12 allows either).
        static bool WingOpen(WorldView v) => Lifted(v) || v.Unlocked(StockroomDoor);
        static bool WayInReady(WorldView v) => v.Store.Route == HintRoute.C ? FuseBox(v) != null : KnowsCode(v);

        // M6-start-capture. The planned entry by its own name: a short day knows only the front door, and the board then
        // starts the night there. The line used to say "Pick the back door" whatever the plan, and that its opening
        // starts the keypad's count, which holds for the back door's entry delay only; an entry with a contact read on
        // it alarms the moment it opens. Either way it is picked now and left shut until N1: opened at once it showed
        // the player to whoever was on the other side.
        static string EntryName(WorldView v)
        {
            string id = Entry(v);
            if (id == BackDoor) return "back door";
            IntelRecord record = v.Record(id);
            return record != null && !string.IsNullOrEmpty(record.label) ? record.label.ToLowerInvariant() : "door";
        }

        static string EntryLine(WorldView v)
        {
            string name = EntryName(v);
            if (Entry(v) == BackDoor)
                return "In position. Pick the back door, then leave it shut. The second it opens, the keypad starts counting.";
            IntelRecord record = v.Record(Entry(v));
            bool contact = record != null && record.facts != null && record.facts.Contains("contact");
            return contact
                ? $"In position. Pick the {name}, then leave it shut. It has a contact on it: the second it opens, the alarm goes."
                : $"In position. Pick the {name}, then leave it shut till you know his lap.";
        }

        static IEnumerable<HintRule> Night()
        {
            const LevelPhase night = LevelPhase.Night;
            yield return new HintRule
            {
                Id = "N0", Phase = night, Beat = 0, Stall = 3f,
                When = v => Stealth(v) && v.Outside && v.Locked(Entry(v)) == true,
                Done = v => v.Unlocked(Entry(v)),
                Requires = v => new[] { Entry(v) },
                Line = EntryLine,
                Action = v => new GuidanceAction(GuidanceVerb.Hold, Entry(v), null, ToolId.LockPick),
            };
            yield return new HintRule
            {
                Id = "N0f", Phase = night, Beat = 1, Stall = 6f,
                When = v => Stealth(v) && v.Outside && v.Unlocked(Entry(v)) && WindowPiece(v) != null && v.Locked(FrontDoor) == true,
                Done = v => v.Unlocked(FrontDoor) || Inside(v),
                Requires = v => Ids(WindowPiece(v), v.Record(FrontDoor)),
                Line = _ => "The front door too, while it's quiet. The window piece goes out that way, last.",
                Action = _ => new GuidanceAction(GuidanceVerb.Hold, FrontDoor, null, ToolId.LockPick),
            };
            yield return new HintRule
            {
                Id = "N2", Phase = night, Beat = 2, Stall = 6f,
                When = v => Stealth(v) && v.Outside && GuardRecord(v) != null && v.Unlocked(Entry(v)) &&
                            (WindowPiece(v) == null || !v.Locked(FrontDoor).GetValueOrDefault()) && v.FlatDistance(WindowVantage) > 1.5f,
                Done = v => Inside(v) || v.Store.WatchSeconds >= 50f,
                Requires = v => Ids(GuardRecord(v)),
                Line = _ => "He walks a loop. Watch him through the shop window till you've seen him leave the same spot twice. Then you know his lap.",
                Action = v => new GuidanceAction(GuidanceVerb.Study, GuardRecord(v).id, WindowVantage),
            };
            yield return new HintRule
            {
                Id = "N1", Phase = night, Beat = 3, Stall = 0f,
                When = v => Stealth(v) && v.Outside && v.Store.WatchSeconds >= 100f && v.Unlocked(Entry(v)) && WayInReady(v),
                Done = Inside,
                Requires = v => Ids(v.Record(Entry(v)), v.Record(StaffDoor)),
                Line = v => $"You've got his lap. In by the {EntryName(v)} when he's through the staff door to the shop floor. Code at the keypad, then under the corridor camera's bracket, then off his round before he's back up.",
                Action = v => new GuidanceAction(GuidanceVerb.Go, Entry(v)),
            };
            yield return new HintRule
            {
                Id = "N1a", Phase = night, Beat = 4, Stall = 4f, Route = HintRoute.A,
                When = v => v.EntryDelay > 0f && KnowsCode(v),
                Done = v => !v.PanelSet,
                Requires = v => Ids(Keypad(v), Checklist(v)),
                Line = _ => "Keypad, by the door. Code.",
                Action = v => Keypad(v) != null ? new GuidanceAction(GuidanceVerb.Use, Keypad(v).id) : new GuidanceAction(GuidanceVerb.LookAround),
            };
            yield return new HintRule
            {
                Id = "N1c", Phase = night, Beat = 4, Stall = 0f, Route = HintRoute.C,
                When = v => v.EntryDelay > 0f && FuseBox(v) != null,
                Done = v => !v.PowerOn,
                Requires = v => Ids(FuseBox(v)),
                Line = _ => "Fuse box, downstairs. You have thirty seconds.",
                Action = v => new GuidanceAction(GuidanceVerb.Use, FuseBox(v).id),
            };
            // #148: he comes back up the corridor 15.9 s after he went down it; the corridor camera is blind under its
            // bracket; the stairwell is off his round.
            yield return new HintRule
            {
                Id = "N3", Phase = night, Beat = 5, Stall = 6f,
                When = v => Stealth(v) && (!v.PanelSet || !v.PowerOn) && v.InRoom("Corridor") && !WingOpen(v) && CorridorCam(v) != null && GuardRecord(v) != null &&
                            UnderBracket(CorridorCam(v), 0.4f).HasValue && v.FlatDistance(UnderBracket(CorridorCam(v), 0.4f).Value) > 0.6f,
                Done = v => OffHisRound(v) || WingOpen(v),
                Requires = v => Ids(CorridorCam(v), GuardRecord(v)),
                Line = _ => "He comes back up this corridor every lap. Under the camera's bracket it can't see you: read its sweep from there, then get off his round, a room he doesn't walk through, door shut, till he's in his office.",
                Action = v => new GuidanceAction(GuidanceVerb.Hide, GuardRecord(v).id, UnderBracket(CorridorCam(v), 0.4f)),
            };
            // Taught first: the card lift (#148 played it; the fiction: a guard carries the card, and one act opens
            // every secure door). Picking the secure doors is the other valid way: WingOpen accepts it.
            yield return new HintRule
            {
                Id = "N4", Phase = night, Beat = 6, Stall = 35f,
                When = v => Stealth(v) && !WingOpen(v) && GuardRecord(v) != null && OffHisRound(v) && CorridorCam(v) != null,
                Done = WingOpen,
                Requires = v => Ids(GuardRecord(v), BeltCard(v), CorridorCam(v)),
                Line = _ => "He stops in his office every lap. When he comes out and walks away, the card on his belt is yours: wait under the camera's bracket and lift it from behind.",
                Action = v => new GuidanceAction(GuidanceVerb.Use, (BeltCard(v) ?? GuardRecord(v)).id, UnderBracket(CorridorCam(v), 1.25f)),
            };            yield return new HintRule
            {
                Id = "N5", Phase = night, Beat = 7, Stall = 5f,
                When = v => Stealth(v) && WingOpen(v) && !v.KnowsSafeCode && v.InRoom("Corridor", "Stairwell", "Staff Room") && v.Knows(OfficeDoor) && !v.IsOpen(OfficeDoor),
                Done = v => v.KnowsSafeCode || v.InRoom("Stockroom"),
                Requires = v => Ids(v.Record(OfficeDoor)),
                Line = _ => "He's on his way down. Managers keep the safe code by the desk: his office first, then through the workshop into the stock room before he's back.",
                Action = v => new GuidanceAction(GuidanceVerb.Go, OfficeDoor, Beyond(v, v.Record(OfficeDoor), 1.2f)),
            };
            yield return new HintRule
            {
                Id = "N6", Phase = night, Beat = 8, Stall = 3f,
                When = v => Stealth(v) && v.InRoom("Stockroom") && !v.SafeOpen() && v.Knows(StrongRoomDoor) && !v.IsOpen(StrongRoomDoor),
                Done = v => v.SafeOpen() && v.InRoom("Stockroom", "Workshop", "Corridor", "Street", "Alley", "Side Passage"),
                Requires = v => Ids(v.Record(StrongRoomDoor)),
                Line = v => v.KnowsSafeCode
                    ? "Strong room. A camera sweeps the safe: read it through the door, then work from where it can't see you, under its bracket. You have the code: dial it, no drill."
                    : "Strong room. A camera sweeps the safe: read it through the door, then work from where it can't see you, under its bracket.",
                Action = _ => new GuidanceAction(GuidanceVerb.Use, StrongRoomDoor),
            };
            // #148: the cash box (his office stop) and the window piece (the shop floor) lie on his round and go last,
            // in one lap: the cash box while he is on the floor, out by the back, round to the front.
            yield return new HintRule
            {
                Id = "N7", Phase = night, Beat = 9, Stall = 50f,
                When = v => Stealth(v) && v.SafeOpen() && v.InRoom("Stockroom", "Workshop") && (CashBox(v) != null || WindowPiece(v) != null),
                Done = v => v.Outside && v.Take > 0,
                Requires = v => Ids(CashBox(v), WindowPiece(v)),
                Line = v => CashBox(v) != null && WindowPiece(v) != null
                    ? "The cash box and the window piece are both on his round. They go last, in one lap: the cash box while he's down on the floor, out the back, round to the front for the window."
                    : "What's left is on his round. Take it while he's on the far side, then out.",
                Action = v => new GuidanceAction(GuidanceVerb.Use, (CashBox(v) ?? WindowPiece(v)).id),
            };
            yield return new HintRule
            {
                Id = "N8", Phase = night, Beat = 10, Stall = 20f,
                When = v => Stealth(v) && v.Outside && v.Take > 0,
                Done = v => v.Heist == HeistState.Phase.Ended,
                Line = _ => "Bags slow you. Walk to the van, don't run.",
                Action = _ => new GuidanceAction(GuidanceVerb.Leave),
            };
            yield return new HintRule
            {
                Id = "NX1", Phase = night, Beat = 20, Danger = true,
                When = v => v.GuardAlert == AlertLevel.Suspicious,
                Done = v => v.GuardAlert == AlertLevel.Unaware,
                Line = _ => "Stop. Get low.",
                Action = _ => new GuidanceAction(GuidanceVerb.Hide),
            };
            yield return new HintRule
            {
                Id = "NX2", Phase = night, Beat = 21, Danger = true,
                When = v => v.GuardAlert == AlertLevel.Search,
                Done = v => v.GuardAlert < AlertLevel.Search,
                Line = _ => "He's looking for you. Break his line, find somewhere low.",
                Action = _ => new GuidanceAction(GuidanceVerb.Hide),
            };
            yield return new HintRule
            {
                Id = "NX3", Phase = night, Beat = 22, Danger = true,
                When = v => v.GuardAlert >= AlertLevel.Alarm && !v.Loud,
                Done = v => v.GuardAlert < AlertLevel.Alarm,
                Line = _ => "Run. The van.",
                Action = _ => new GuidanceAction(GuidanceVerb.Run),
            };
            yield return new HintRule
            {
                Id = "NX4", Phase = night, Beat = 23, Danger = true, MaxRepeats = 1,
                When = v => v.Loud && v.Heist != HeistState.Phase.Ended,
                Line = _ => "That's the alarm. Police in about a minute. Take what you have and go.",
                Action = _ => new GuidanceAction(GuidanceVerb.Run),
            };
            yield return new HintRule
            {
                Id = "NX5", Phase = night, Beat = 24, Danger = true, MaxRepeats = 1,
                When = v => v.PoliceStage >= 1 && v.Heist != HeistState.Phase.Ended,
                Line = _ => "Car's pulled up out front. Not that way.",
                Action = _ => new GuidanceAction(GuidanceVerb.Run),
            };
        }
    }
}