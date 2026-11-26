using System;
using System.Collections.Generic;
using DryRun.Heist;
using UnityEngine;
using UnityEngine.AI;

namespace DryRun.Audio
{
    // M6.07, GDD 14.9 #19: the guard is located by ear. Every Guard, PoliceOfficer and every Civilian who reports (staff
    // and the day guard; customers do not) plays footsteps at his pace from his NavMeshAgent velocity, on the surface
    // under his feet, from a source at his feet with a linear roll-off to Radius. No Noise event: guards do not hear
    // each other, and the player's hearing radius is not the guards' rule.
    public sealed class NpcFootsteps : MonoBehaviour
    {
        public const float Radius = 12f;
        public const float FullWithin = 1f;
        public const float Stride = 0.8f;          // metres per footfall (one foot); the player's 1.6 m stride is two
        public const float RunSpeed = 3f;          // m/s: above this a step plays at full gain
        public const float RescanSeconds = 0.5f;   // police arrive and leave at runtime

        // For tests: the NPC and the source of the step just played.
        public static event Action<Component, AudioSource> Stepped;

        sealed class Walker
        {
            public Component npc;
            public NavMeshAgent agent;
            public AudioSource source;
            public Vector3 last;
            public float stride;
        }

        readonly List<Walker> walkers = new List<Walker>();
        readonly HashSet<Component> known = new HashSet<Component>();
        NoiseAudio steps;
        float rescan;

        public int Count => walkers.Count;

        void Awake() => steps = GetComponent<NoiseAudio>();

        void Update()
        {
            rescan -= Time.deltaTime;
            if (rescan <= 0f)
            {
                Rescan();
                rescan = RescanSeconds;
            }

            float dt = Time.deltaTime;
            for (int i = walkers.Count - 1; i >= 0; i--)
            {
                Walker w = walkers[i];
                if (w.npc == null)
                {
                    if (w.source != null) Destroy(w.source.gameObject);
                    walkers.RemoveAt(i);
                    continue;
                }

                Vector3 feet = w.npc.transform.position;
                w.source.transform.position = feet;
                if (!w.npc.gameObject.activeInHierarchy || dt <= 0f)
                {
                    w.last = feet;
                    continue;
                }

                Vector3 velocity = w.agent != null && w.agent.enabled && w.agent.isOnNavMesh ? w.agent.velocity : (feet - w.last) / dt;
                velocity.y = 0f;
                w.last = feet;
                float speed = velocity.magnitude;
                w.stride += speed * dt;
                if (w.stride < Stride) continue;
                w.stride = 0f;
                w.source.clip = SynthBank.Clip(steps != null ? steps.Step(SurfaceMap.SurfaceAt(feet)) : SynthPatches.StepKey(SurfaceMap.Default, 0));
                w.source.volume = AudioBus.Volume(Bus.Sfx) * (speed >= RunSpeed ? 1f : 0.65f);
                AudioDirector.Play(w.source);
                Stepped?.Invoke(w.npc, w.source);
            }
        }

        void Rescan()
        {
            foreach (Guard guard in FindObjectsByType<Guard>(FindObjectsInactive.Exclude)) Track(guard);
            foreach (PoliceOfficer officer in FindObjectsByType<PoliceOfficer>(FindObjectsInactive.Exclude)) Track(officer);
            foreach (Civilian civilian in FindObjectsByType<Civilian>(FindObjectsInactive.Exclude))
                if (civilian.role != Civilian.Role.Customer) Track(civilian);
            known.RemoveWhere(c => c == null);
        }

        void Track(Component npc)
        {
            if (!known.Add(npc)) return;
            var go = new GameObject("Footsteps " + npc.name);
            go.transform.SetParent(transform, false);
            go.transform.position = npc.transform.position;
            AudioSource source = go.AddComponent<AudioSource>();
            source.playOnAwake = false;
            NoiseAudio.Spatialise(source, Radius, FullWithin);
            walkers.Add(new Walker { npc = npc, agent = npc.GetComponent<NavMeshAgent>(), source = source, last = npc.transform.position });
        }
    }
}
