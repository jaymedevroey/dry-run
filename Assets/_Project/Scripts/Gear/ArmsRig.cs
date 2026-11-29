using System;
using System.Collections.Generic;
using DryRun.Heist;
using UnityEngine;

namespace DryRun.Gear
{
    // Which way a stance's side offset is measured along the face (TDD 8e.14.4).
    public enum SideRef { None, Hinge, Capstan }

    // Where the view goes for a hold, relative to the target (TDD 8e.14.4): eye height over the player's floor, distance
    // off the face along its normal, side offset along the face, pitch (or aimed at the target).
    [Serializable]
    public struct ArmsStance
    {
        public bool crouched;
        public float eyeHeight, distance, side;
        public SideRef sideRef;
        public bool aim;       // true: pitched to look at the target; false: pitch below
        public float pitch;    // degrees, negative looks down
    }

    // A held item's rest transform in camera space at the held view's field of view (HeldGearView Place: anchor at, axes
    // dir and up).
    [Serializable]
    public struct ArmsItemRest
    {
        public Vector3 at, dir, up;
    }

    // One tool's clips and data, from SK_Player_Arms_A and its metrics.json (Editor/ArmsPass). Only rest and work are
    // required; a missing clip falls back as TDD 8e.14.1 says.
    [Serializable]
    public sealed class ArmsTool
    {
        public ToolId tool;
        public string restAction, workAction;           // the clip names the data came from (reports)
        public AnimationClip rest, restIdle, equip, unequip, toWork, work, workLoop, workProgress, toRest;
        public ArmsItemRest[] items = new ArmsItemRest[0]; // the rest transform of each held item (metrics.json)
        // A rigid correction of the rest (camera space, x' = rotation x + offset). Identity: the rest is the art's output
        // (integrator's ruling of 29-11-2026), the clip as solved.
        public Quaternion restRotation = Quaternion.identity;
        public Vector3 restOffset;
        public ArmsStance stance;
        // The rest is a low carry out of the view when looking level (poses.<Tool>_Rest.out_of_frame_when_level): the
        // framing rule checks it is out of the frame instead of in it.
        public bool restOutOfFrame;
        // The work clip's sockets as metrics.json gives them (camera space of the work stance: at = origin, the grip;
        // dir and up = the tool's axes): where the clip puts the tool.
        public ArmsItemRest workR, workL;
    }

    // On the arms prefab (Generated/Gear/SK_Player_Arms_A.prefab): the model, its frame and the per-tool data. The prefab
    // is laid out root (this) > "Base" (the model's measured frame: model space to camera space) > the imported model
    // (its Animator, its skinned mesh, the skeleton with Root at the eye).
    public sealed class ArmsRig : MonoBehaviour
    {
        public const string RightSocket = "Grip_R_Socket", LeftSocket = "Grip_L_Socket";
        public const string RightHand = "Hand_R", LeftHand = "Hand_L";

        public int round;
        public Animator model;
        public AnimationClip empty;
        public float calibrationMm;      // RMS distance of the sockets to metrics.json over every action, after the frame fit
        public List<ArmsTool> tools = new List<ArmsTool>();

        public ArmsTool For(ToolId id)
        {
            foreach (ArmsTool t in tools)
                if (t.tool == id) return t;
            return null;
        }

        public bool Complete
        {
            get
            {
                if (model == null) return false;
                foreach (ToolId id in (ToolId[])Enum.GetValues(typeof(ToolId)))
                {
                    ArmsTool t = For(id);
                    if (t == null || t.rest == null || t.work == null || t.items.Length == 0) return false;
                }

                return true;
            }
        }

        public static Transform Find(Transform root, string name) => GearPart.Find(root, name);
    }
}
