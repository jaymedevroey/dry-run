using DryRun.Art;
using DryRun.Heist;
using DryRun.Level;
using UnityEngine;

namespace DryRun.Gear
{
    // Where a tool goes on the thing it works on: the one place the presenter, the snapshots and the tests read it from.
    // A point on the surface, the surface's outward normal and the up of the work. Today both are the damage marks the art
    // pass put there (ArtPass.Damage); when the safe art batch brings its own Mount_Point, DrillPoint reads that instead.
    public readonly struct Mount
    {
        public readonly Vector3 Point;    // on the surface
        public readonly Vector3 Normal;   // out of the surface, toward the worker
        public readonly float Radius;     // the cut's radius (cutter); 0 when it does not apply

        public Mount(Vector3 point, Vector3 normal, float radius = 0f)
        {
            Point = point;
            Normal = normal.normalized;
            Radius = radius;
        }
    }

    public static class GearMounts
    {
        // The decal quads stand off their surface by these (ArtPass: drill scars 3 mm, a cut hole 2 mm).
        public const float ScarOffset = 0.003f;
        public const float CutOffset = 0.002f;

        // The scored ring of the cut-hole decal lies at this fraction of the quad's side (TextureBake.GlassCut, r 0.4).
        public const float CutRingOfQuad = 0.4f;

        // The drill point on a safe: the drill-scar decal (ArtPass.DrillScars). Without one (a test safe): the middle of
        // the face that looks toward from, at 1.25 m above its base, as the art pass would put it.
        public static Mount DrillPoint(Safe safe, Vector3 from)
        {
            DamageMarks damage = safe.GetComponent<DamageMarks>();
            if (damage != null && damage.marks != null && damage.marks.Length > 0 && damage.marks[0] != null)
            {
                Transform scar = damage.marks[0].transform;
                Vector3 n = -scar.forward;
                return new Mount(scar.position - n * ScarOffset, n);
            }

            Bounds b = Body(safe.gameObject);
            Vector3 to = from - b.center;
            Vector3 normal = Mathf.Abs(to.x) > Mathf.Abs(to.z) ? new Vector3(Mathf.Sign(to.x), 0f, 0f) : new Vector3(0f, 0f, Mathf.Sign(to.z));
            Vector3 at = b.center + Vector3.Scale(normal, b.extents);
            at.y = Mathf.Min(b.min.y + 1.25f, b.max.y - 0.2f);
            return new Mount(at, normal);
        }

        // The cut on a glazed traversal (L1: the basement window): the centre of the cut-hole decal on the face toward from,
        // its ring's radius. False when the link has no cut mark (nothing the cutter works on).
        public static bool CutPoint(TraversalLink link, Vector3 from, out Mount mount)
        {
            mount = default;
            DamageMarks damage = link != null ? link.GetComponent<DamageMarks>() : null;
            if (damage == null || damage.marks == null) return false;
            float best = float.NegativeInfinity;
            foreach (GameObject mark in damage.marks)
            {
                if (mark == null) continue;
                Transform t = mark.transform;
                Vector3 n = -t.forward;
                float facing = Vector3.Dot(n, from - t.position);
                if (facing <= best) continue;
                best = facing;
                mount = new Mount(t.position - n * CutOffset, n, CutRingOfQuad * Mathf.Abs(t.lossyScale.x));
            }

            return best > float.NegativeInfinity;
        }

        static Bounds Body(GameObject go)
        {
            Renderer r = go.GetComponent<Renderer>();
            if (r != null) return r.bounds;
            Collider c = go.GetComponent<Collider>();
            return c != null ? c.bounds : new Bounds(go.transform.position, Vector3.one);
        }
    }
}
