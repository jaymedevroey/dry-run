using System;
using System.Collections.Generic;
using System.Security.Cryptography;
using System.Text;
using UnityEngine;

namespace DryRun.Level
{
    // M6-L1 grey-box: what the L1 builder read from docs/level/L1_block.json, kept in the scene for the shell tests and
    // the hook-up wave. sourceHash is the hash of the JSON the scene was built from: a scene older than the JSON fails
    // L1ShellTests (rebuild with Dry Run > Rebuild L1).
    public sealed class L1Layout : MonoBehaviour
    {
        public const string SourcePath = "docs/level/L1_block.json";

        [Serializable]
        public struct Segment
        {
            public string id;
            public Vector2 from, to;
            public float height;
            public bool ownBuilding;
            public string barrier;
        }

        [Serializable]
        public struct Way
        {
            public string name;       // the door or link it goes through
            public Vector3 outside;   // where a player stands outside it
            public string from, into;
        }

        [Serializable]
        public struct Stand
        {
            public string name;
            public Vector3 position;
            public float yaw;
        }

        [Serializable]
        public struct Loop
        {
            public string name;
            public Vector2[] points;  // plan (x, z): a closed walking loop on the centre lines of the showroom's aisles
        }

        public string sourceHash;
        public Segment[] boundary = new Segment[0];
        public Stand dayStart, nightStart;
        public Way[] waysIn = new Way[0];
        public Stand[] scouting = new Stand[0];
        public string[] rooms = new string[0];          // every room of the jeweller, as the JSON names them
        public string[] outsideAreas = new string[0];   // Street, Yard, Fire Escape
        // The showroom's floor rules of the 30-11 enlargement (LEVEL_L1 4): clear floor, aisle width on the loops, the
        // narrowest dead-end pocket.
        public float showroomAreaMin, aisleMin, pocketMin;
        public Loop[] showroomLoops = new Loop[0];

        // The JSON text's hash, line ends ignored: the same on every checkout.
        public static string Hash(string text)
        {
            using (SHA256 sha = SHA256.Create())
            {
                byte[] hash = sha.ComputeHash(Encoding.UTF8.GetBytes(text.Replace("\r\n", "\n")));
                return BitConverter.ToString(hash, 0, 12).Replace("-", "");
            }
        }

        public List<Vector2> Polygon
        {
            get
            {
                var points = new List<Vector2>(boundary.Length);
                foreach (Segment s in boundary) points.Add(s.from);
                return points;
            }
        }

        // Inside the playable outdoor polygon (plan, x and z).
        public bool Inside(Vector2 p)
        {
            bool inside = false;
            for (int i = 0, j = boundary.Length - 1; i < boundary.Length; j = i++)
            {
                Vector2 a = boundary[i].from, b = boundary[j].from;
                if ((a.y > p.y) != (b.y > p.y) && p.x < (b.x - a.x) * (p.y - a.y) / (b.y - a.y) + a.x) inside = !inside;
            }

            return inside;
        }

        // +1 anticlockwise in plan (x right, z up), -1 clockwise: which side of each segment is outside.
        public float Winding
        {
            get
            {
                float area = 0f;
                foreach (Segment s in boundary) area += s.from.x * s.to.y - s.to.x * s.from.y;
                return Mathf.Sign(area);
            }
        }

        public Vector2 Outward(Segment s)
        {
            Vector2 d = (s.to - s.from).normalized;
            // Anticlockwise: the interior is on the left, so outward is the right-hand normal.
            return Winding > 0f ? new Vector2(d.y, -d.x) : new Vector2(-d.y, d.x);
        }

        public static L1Layout Find() => FindAnyObjectByType<L1Layout>(FindObjectsInactive.Include);
    }
}
