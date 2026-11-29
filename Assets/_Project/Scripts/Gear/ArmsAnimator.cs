using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Animations;
using UnityEngine.Playables;

namespace DryRun.Gear
{
    // Plays the arms' clips (TDD 8e.14.1): one PlayableGraph, one mixer over a clip playable per clip, updated by hand.
    // The caller sets each frame which clips count, with what weight and at what time (the clock, the raise, the work
    // weight or the hold's progress), then Evaluate writes the blended pose to the skeleton at once. No Animator
    // Controller, no IK, no root motion: the bones get exactly the blend of the clips' values.
    public sealed class ArmsAnimator : IDisposable
    {
        PlayableGraph graph;
        AnimationMixerPlayable mixer;
        readonly Dictionary<AnimationClip, int> index = new Dictionary<AnimationClip, int>();
        readonly List<AnimationClipPlayable> inputs = new List<AnimationClipPlayable>();
        readonly List<float> weights = new List<float>();

        public ArmsAnimator(Animator animator, IEnumerable<AnimationClip> clips)
        {
            graph = PlayableGraph.Create("Held Arms");
            graph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
            var output = AnimationPlayableOutput.Create(graph, "Arms", animator);
            var unique = new List<AnimationClip>();
            foreach (AnimationClip clip in clips)
                if (clip != null && !index.ContainsKey(clip)) { index[clip] = unique.Count; unique.Add(clip); }
            mixer = AnimationMixerPlayable.Create(graph, unique.Count);
            for (int i = 0; i < unique.Count; i++)
            {
                AnimationClipPlayable playable = AnimationClipPlayable.Create(graph, unique[i]);
                playable.SetApplyFootIK(false);
                playable.SetApplyPlayableIK(false);
                playable.Pause();
                graph.Connect(playable, 0, mixer, i);
                inputs.Add(playable);
                weights.Add(0f);
            }

            output.SetSourcePlayable(mixer);
            graph.Play();
        }

        public bool Valid => graph.IsValid();

        public void Clear()
        {
            for (int i = 0; i < weights.Count; i++) weights[i] = 0f;
        }

        // Adds weight to a clip at a time in seconds (a clip may be added twice: the weights add).
        public void Add(AnimationClip clip, float weight, float time)
        {
            if (clip == null || weight <= 0f || !index.TryGetValue(clip, out int i)) return;
            weights[i] += weight;
            inputs[i].SetTime(time);
        }

        // Writes the pose. The weights are normalised: a Generic mixer under a total of 1 blends toward the bind pose.
        public void Evaluate()
        {
            float total = 0f;
            foreach (float w in weights) total += w;
            for (int i = 0; i < weights.Count; i++) mixer.SetInputWeight(i, total > 0f ? weights[i] / total : 0f);
            if (total > 0f) graph.Evaluate(0f);
        }

        // One clip alone at a time (used to read a pose, e.g. the work sockets, before the frame's blend).
        public void Sample(AnimationClip clip, float time)
        {
            Clear();
            Add(clip, 1f, time);
            Evaluate();
        }

        public static float Loop(AnimationClip clip, float seconds) => clip != null && clip.length > 0f ? Mathf.Repeat(seconds, clip.length) : 0f;

        public static float At(AnimationClip clip, float normalized) => clip != null ? Mathf.Clamp01(normalized) * clip.length : 0f;

        public void Dispose()
        {
            if (graph.IsValid()) graph.Destroy();
        }
    }
}
