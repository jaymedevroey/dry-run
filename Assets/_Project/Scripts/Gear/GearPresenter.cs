using System;
using DryRun.Heist;
using DryRun.Level;
using DryRun.Player;
using UnityEngine;

namespace DryRun.Gear
{
    // The runtime counterpart of the editor's GearPass: the player's tools and loot bag shown in the world while they are
    // used (GDD 8). Visual only. It reads the state the systems already keep (the Interactor's hold, the equipped tool,
    // the lock, Inventory.Load, the player's position) after they have updated, and poses the batch 08 models from it; it
    // keeps no timer of its own and changes no gameplay value. Its models have no colliders and sit on the default layer:
    // no raycast, sight line, NavMesh or noise sees them (GDD 13.6 lists no tool or bag as something a guard notices).
    //
    // Drill: on the safe door at the drill point while the drill hold runs, fed by the hold's progress; gone on completion
    // (the scar decal stays) and on release (a released hold keeps no progress: Interactor). The bit case lies open on
    // the floor beside it. Cutter: on the pane by its cup while the cut hold runs, the head swept round by progress; on
    // completion the disc comes out on the cup and the cutter is set down on the floor below the hole (the hole decal
    // shows); when the player goes, the cutter goes with him and the disc stays. Bag: open on the floor beside the player
    // where he takes loot, full once the load is a full bag; carried when he moves on, and not drawn then: the player has
    // no body, shadow or reflection to carry it on.
    [PlayerPart(700)]
    public sealed class GearPresenter : MonoBehaviour
    {
        public enum BagState { None, Open, Full, Carried }
        public enum CutState { None, Cutting, Done }

        public const float FullBag = 1f;           // GDD 8 load counts bags (13.13 #17: a piece is an eighth)
        public const float LeaveDistance = 3f;      // flat metres from the work spot: he has moved on
        public const float BagRing = 0.75f;         // the bag goes down this far from the player's centre

        // Off for a whole run with the command line switch -no-gear (to prove the package is visual only); tests may set it.
        public static bool Off = Array.IndexOf(Environment.GetCommandLineArgs(), "-no-gear") >= 0;
        public static bool OffByCommandLine => Array.IndexOf(Environment.GetCommandLineArgs(), "-no-gear") >= 0;

        FirstPersonController controller;
        Interactor interactor;
        Inventory inventory;
        GearKit kit;
        Transform holder;

        GameObject drillObject, bitCaseObject, cutterObject, bagOpenObject, bagFullObject, discObject;

        public DrillRig Drill { get; private set; }
        public CutterRig Cutter { get; private set; }
        public Safe DrillTarget { get; private set; }
        public Mount DrillMount { get; private set; }
        public Mount CutMount { get; private set; }
        public TraversalLink CutTarget { get; private set; }
        public CutState Cut { get; private set; }
        public BagState Bag { get; private set; }
        public Vector3 BagSpot { get; private set; }
        public Vector3 CutterRestSpot { get; private set; }

        public bool DrillShown => drillObject != null && drillObject.activeSelf;
        public bool BitCaseShown => bitCaseObject != null && bitCaseObject.activeSelf;
        public bool CutterShown => cutterObject != null && cutterObject.activeSelf;
        public GameObject BitCase => bitCaseObject;
        public GameObject LeftDisc => discObject;
        public GameObject BagModel => Bag == BagState.Open ? bagOpenObject : Bag == BagState.Full ? bagFullObject : null;
        public static GearPresenter Of(FirstPersonController player) => player != null ? player.GetComponent<GearPresenter>() : null;

        float lastLoad;

        void Awake()
        {
            controller = GetComponent<FirstPersonController>();
            interactor = GetComponent<Interactor>();
            inventory = GetComponent<Inventory>();
            if (Off || controller == null || interactor == null || inventory == null) enabled = false;
        }

        void Start() => lastLoad = inventory != null ? inventory.Load : 0f;

        void LateUpdate()
        {
            if (Off) { Clear(); return; }
            if (kit == null)
            {
                kit = GearKit.Instance != null ? GearKit.Instance : FindAnyObjectByType<GearKit>();
                if (kit == null || !kit.Complete) { kit = null; return; }
            }

            UpdateDrill();
            UpdateCutter();
            UpdateBag();
        }

        void OnDisable() => Clear();

        void OnDestroy()
        {
            if (holder != null) Destroy(holder.gameObject);
        }

        void Clear()
        {
            Show(drillObject, false);
            Show(bitCaseObject, false);
            Show(cutterObject, false);
            Show(bagOpenObject, false);
            Show(bagFullObject, false);
            if (Bag != BagState.None) Bag = BagState.Carried;
            Cut = CutState.None;
        }

        // ---- Drill ----

        void UpdateDrill()
        {
            ToolDef tool = inventory.Equipped;
            var safe = interactor.Current as Safe;
            bool working = interactor.IsHolding && safe != null && tool != null && tool.id == ToolId.Drill;
            if (!working)
            {
                if (DrillShown) { Show(drillObject, false); Show(bitCaseObject, false); }
                DrillTarget = null;
                return;
            }

            if (Drill == null)
            {
                drillObject = Spawn(kit.drill);
                Drill = new DrillRig(drillObject);
                bitCaseObject = Spawn(kit.bitCase);
                BitCaseRig.Pose(bitCaseObject);
            }

            if (safe != DrillTarget || !DrillShown)
            {
                DrillTarget = safe;
                DrillMount = GearMounts.DrillPoint(safe, controller.EyePosition);
                Drill.Place(DrillMount);
                PlaceBitCase(DrillMount);
                Show(drillObject, true);
            }

            Lock target = safe.GetComponent<Lock>();
            float seconds = target != null ? target.SecondsWith(tool) : 0f;
            Drill.Pose(interactor.HoldProgress, seconds);
        }

        void PlaceBitCase(Mount mount)
        {
            bool found = BitCasePlace(mount, controller.transform.position.y, out Vector3 at, out Quaternion rotation);
            if (found) bitCaseObject.transform.SetPositionAndRotation(at, rotation);
            Show(bitCaseObject, found);
        }

        // On the floor in front of the door, beside the drill, lid hinge toward the door.
        public static bool BitCasePlace(Mount mount, float floorY, out Vector3 at, out Quaternion rotation)
        {
            Vector3 along = Vector3.Cross(Vector3.up, mount.Normal).normalized;
            Vector3 half = new Vector3(0.09f, 0.02f, 0.04f);
            rotation = Quaternion.LookRotation(mount.Normal, Vector3.up) * Quaternion.Euler(0f, 180f, 0f);
            foreach (float side in new[] { 1f, -1f })
                foreach (float off in new[] { 0.35f, 0.5f, 0.65f })
                {
                    Vector3 probe = mount.Point + mount.Normal * 0.3f + along * side * off;
                    if (Floor(probe, floorY, half, rotation, out at)) return true;
                }

            at = mount.Point;
            return false;
        }

        // ---- Cutter ----

        void UpdateCutter()
        {
            ToolDef tool = inventory.Equipped;
            var end = interactor.Current as TraversalEnd;
            TraversalLink link = end != null ? end.link : null;
            bool working = interactor.IsHolding && link != null && link.Lock != null && link.Lock.glazing && tool != null && tool.id == ToolId.GlassCutter;

            if (working)
            {
                if (Cutter == null)
                {
                    cutterObject = Spawn(kit.cutter);
                    Cutter = new CutterRig(cutterObject);
                }

                if (Cut != CutState.Cutting || link != CutTarget)
                {
                    if (!GearMounts.CutPoint(link, controller.EyePosition, out Mount mount)) { Show(cutterObject, false); Cut = CutState.None; return; }
                    CutTarget = link;
                    CutMount = mount;
                    Cutter.Place(mount);
                    Show(cutterObject, true);
                    Cut = CutState.Cutting;
                }

                Cutter.Pose(interactor.HoldProgress);
                return;
            }

            if (Cut == CutState.Cutting)
            {
                // The hold ended: through (the lock gave to the cutter) or let go (the cut keeps nothing).
                bool through = CutTarget != null && CutTarget.Lock != null && !CutTarget.Lock.IsLocked && CutTarget.Lock.WasForced;
                if (through && SetDown()) Cut = CutState.Done;
                else { Show(cutterObject, false); Cut = CutState.None; }
                return;
            }

            if (Cut == CutState.Done && (controller.IsTraversing || Flat(controller.transform.position, CutterRestSpot) > LeaveDistance))
            {
                // He goes, the cutter with him; the disc stays where it was put down.
                LeaveDisc();
                Show(cutterObject, false);
                Cut = CutState.None;
            }
        }

        // The disc out of the pane on the cup, the cutter set down on the floor below the hole, cup and disc flat.
        bool SetDown()
        {
            if (!SetDownPlace(CutMount, out Vector3 floor, out Quaternion lay)) return false;
            Cutter.Pose(0f);
            Cutter.ShowDisc(true);
            cutterObject.transform.SetPositionAndRotation(floor, lay);
            CutterRestSpot = floor;
            return true;
        }

        public static bool SetDownPlace(Mount cut, out Vector3 floor, out Quaternion lay)
        {
            Vector3 along = Vector3.Cross(Vector3.up, cut.Normal).normalized;
            lay = Quaternion.LookRotation(along, Vector3.up);
            Vector3 half = new Vector3(0.04f, 0.04f, 0.13f);
            foreach (float reach in new[] { 0.3f, 0.45f, 0.2f })
            {
                Vector3 probe = cut.Point + cut.Normal * reach;
                if (Floor(probe, probe.y - 3f, half, lay, out floor, 3.5f, new Vector3(0f, 0f, 0.09f))) return true;
            }

            floor = cut.Point;
            return false;
        }

        void LeaveDisc()
        {
            if (Cutter == null || Cutter.Disc == null) return;
            if (discObject == null)
            {
                discObject = Instantiate(Cutter.Disc.gameObject, holder);
                discObject.name = "Cut Disc";
            }

            discObject.transform.SetPositionAndRotation(Cutter.Disc.position, Cutter.Disc.rotation);
            foreach (Renderer r in discObject.GetComponentsInChildren<Renderer>(true)) r.enabled = true;
            discObject.SetActive(true);
        }

        // ---- Bag ----

        void UpdateBag()
        {
            float load = inventory.Load;
            Vector3 feet = controller.transform.position;
            if (load > lastLoad)
            {
                bool here = (Bag == BagState.Open || Bag == BagState.Full) && Flat(feet, BagSpot) <= LeaveDistance;
                if (!here)
                {
                    Vector3 toward = interactor.Current is Loot loot ? loot.transform.position : feet + controller.transform.forward;
                    if (BagPlace(feet, toward, out Vector3 spot, out Quaternion rotation))
                    {
                        if (bagOpenObject == null)
                        {
                            bagOpenObject = Spawn(kit.bagOpen);
                            bagFullObject = Spawn(kit.bagFull);
                        }

                        BagSpot = spot;
                        bagOpenObject.transform.SetPositionAndRotation(spot, rotation);
                        bagFullObject.transform.SetPositionAndRotation(spot, rotation);
                        Bag = BagState.Open;
                    }
                    else Bag = BagState.Carried;
                }

                if (Bag == BagState.Open || Bag == BagState.Full) Bag = load >= FullBag ? BagState.Full : BagState.Open;
            }
            else if ((Bag == BagState.Open || Bag == BagState.Full) && (controller.IsTraversing || Flat(feet, BagSpot) > LeaveDistance))
                Bag = BagState.Carried;

            lastLoad = load;
            Show(bagOpenObject, Bag == BagState.Open);
            Show(bagFullObject, Bag == BagState.Full);
        }

        // A clear patch of floor on a ring round the player, first to the sides of the line to the loot (he stands at the
        // loot facing it), then behind, never on the spot he stands on.
        public static bool BagPlace(Vector3 feet, Vector3 toward, out Vector3 spot, out Quaternion rotation)
        {
            Vector3 dir = toward - feet;
            dir.y = 0f;
            if (dir.sqrMagnitude < 1e-4f) dir = Vector3.forward;
            dir.Normalize();
            Vector3 half = new Vector3(0.34f, 0.23f, 0.5f);
            foreach (float angle in new[] { 70f, -70f, 110f, -110f, 40f, -40f, 150f, -150f, 180f })
            {
                Vector3 radial = Quaternion.AngleAxis(angle, Vector3.up) * dir;
                Vector3 probe = feet + radial * BagRing;
                // The bag's long side along the ring, its mouth up.
                Quaternion yaw = Quaternion.LookRotation(Vector3.Cross(Vector3.up, radial), Vector3.up);
                if (Floor(probe, feet.y, half, yaw, out Vector3 floor, 1.5f, new Vector3(0.05f, 0f, 0f)))
                {
                    spot = floor;
                    rotation = yaw;
                    return true;
                }
            }

            spot = feet;
            rotation = Quaternion.identity;
            return false;
        }

        // Floor under probe near the expected height, level, with a box of half extents clear of every solid collider above
        // it (triggers and the player ignored).
        static bool Floor(Vector3 probe, float expectedY, Vector3 half, Quaternion rotation, out Vector3 floor, float drop = 1.5f, Vector3 centre = default)
        {
            floor = probe;
            int mask = ~(1 << PlayerFactory.PlayerLayer);
            Vector3 from = new Vector3(probe.x, Mathf.Max(probe.y, expectedY) + 0.5f, probe.z);
            if (!Physics.Raycast(from, Vector3.down, out RaycastHit hit, drop + 1f, mask, QueryTriggerInteraction.Ignore)) return false;
            if (hit.normal.y < 0.95f || Mathf.Abs(hit.point.y - expectedY) > drop) return false;
            floor = hit.point;
            Vector3 c = floor + rotation * centre + Vector3.up * (half.y + 0.02f);
            return !Physics.CheckBox(c, half, rotation, mask, QueryTriggerInteraction.Ignore);
        }

        // ---- Shared ----

        GameObject Spawn(GameObject prefab)
        {
            if (holder == null) holder = new GameObject("Gear (presenter)").transform;
            GameObject go = Instantiate(prefab, holder);
            go.name = prefab.name;
            go.SetActive(false);
            return go;
        }

        static void Show(GameObject go, bool show)
        {
            if (go != null && go.activeSelf != show) go.SetActive(show);
        }

        static float Flat(Vector3 a, Vector3 b)
        {
            a.y = b.y = 0f;
            return Vector3.Distance(a, b);
        }
    }
}
