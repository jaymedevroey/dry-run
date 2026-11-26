using System.Collections;
using System.Collections.Generic;
using DryRun.Heist;
using DryRun.Level;
using UnityEngine;

namespace DryRun.Tests
{
    // The bot as a person who wants to get away (M4.09, M4.12). He reacts only to what a player perceives: a guard
    // making him out (the awareness meter on the HUD), being chased, an officer with him in sight, and the siren of a
    // loud alarm. A silent alarm he cannot know about. On a threat he drops what he is doing, sprints out the way he
    // came in and drives off; he never walks towards the guard to finish a job.
    public sealed class EscapingPlayer
    {
        public enum Way { Street, Front, Back }

        public static readonly Vector3 VanStand = new Vector3(11.2f, 0f, -4.5f);
        static readonly Vector3 FrontInside = new Vector3(5f, 0f, 0.9f), FrontOutside = new Vector3(5f, 0f, -0.9f);
        static readonly Vector3 BackInside = new Vector3(4.4f, 0f, 13.2f), BackOutside = new Vector3(4.4f, 0f, 15.2f);

        public readonly Bot Bot;
        readonly HeistState heist;
        readonly Guard guard;

        public Way CameIn = Way.Street;
        public bool Fleeing { get; private set; }
        public string FledFrom { get; private set; }
        public float FledAt { get; private set; } = -1f;

        public EscapingPlayer(Bot bot, HeistState heist)
        {
            Bot = bot;
            this.heist = heist;
            GameObject found = GameObject.Find("Level/Security/Guard");
            guard = found != null ? found.GetComponent<Guard>() : null;
        }

        public bool Over => heist.Current == HeistState.Phase.Ended;

        // What he perceives that makes him run.
        public string Threat()
        {
            if (guard != null && guard.isActiveAndEnabled)
            {
                if (guard.Current == Guard.State.Chase) return "chased by the guard";
                if (guard.Meter > 0.1f) return "the guard is making him out";
            }

            PoliceResponse police = heist.Police;
            if (police != null)
                foreach (PoliceOfficer officer in police.Officers)
                    if (officer != null && officer.SeesPlayer) return "an officer sees him";
            return null;
        }

        // The siren: a loud alarm is on the HUD; a silent one shows nothing (GDD 13.2).
        public bool HearsAlarm => heist.Current == HeistState.Phase.Alarm && heist.Kind == AlarmKind.Loud;

        // Runs a step unless the night is over or a threat makes him break off; input is released when he does.
        public IEnumerator Do(IEnumerator step)
        {
            if (Fleeing) yield break;
            var stack = new Stack<IEnumerator>();
            stack.Push(step);
            while (stack.Count > 0)
            {
                if (Over) yield break;
                string threat = Threat();
                if (threat != null)
                {
                    Fleeing = true;
                    FledFrom = threat;
                    FledAt = Time.time;
                    Release();
                    yield break;
                }

                IEnumerator top = stack.Peek();
                if (!top.MoveNext()) { stack.Pop(); continue; }
                if (top.Current is IEnumerator inner) stack.Push(inner);
                else yield return top.Current;
            }
        }

        void Release()
        {
            Bot.Input.frame.move = Vector2.zero;
            Bot.Input.frame.interact = false;
            Bot.Input.frame.interactHeld = false;
        }

        // Out the way he came in and away in the van: sprinting when he flees or hears the siren.
        public IEnumerator GetAway(bool sprint = false)
        {
            if (Over) yield break;
            Release();
            Bot.Input.frame.sprint = sprint || Fleeing || HearsAlarm;
            yield return Egress();
            string room = Bot.Room;
            bool outside = room == "Street" || room == "Side Passage" || room == "Alley" || room == "Roof";
            if (!outside && CameIn == Way.Back)
            {
                yield return Bot.WalkTo(BackInside);
                yield return Bot.WalkTo(BackOutside);
            }
            else if (!outside)
            {
                yield return Bot.WalkTo(FrontInside);
                yield return Bot.WalkTo(FrontOutside);
            }

            if (Bot.Room == "Alley" || Bot.Room == "Roof") yield return Bot.WalkTo(RoomVolume.Find("Side Passage").anchor);
            yield return Bot.WalkTo(VanStand);
            Bot.Input.frame.sprint = false;
            yield return Bot.Interact(GameObject.Find("Level/Heist/Getaway Van").GetComponent<Collider>());
        }

        // Out of the secure wing past a maglock holding a shut door: its green break-glass on the inside (GDD 13.4).
        public IEnumerator Egress()
        {
            foreach ((string room, string door, string glass) in new[]
                     {
                         ("Strong Room", "Strong Room Door", "Break Glass Strong Room"),
                         ("Stockroom", "Stockroom Door", "Break Glass Stockroom"),
                     })
            {
                Door held = GameObject.Find("Level/Doors/" + door).GetComponent<Door>();
                if (Bot.Room != room || !held.HeldShut) continue;
                GameObject releaseObject = GameObject.Find("Level/Security/Alarm/" + glass);
                if (releaseObject == null) continue;
                Collider release = releaseObject.GetComponent<Collider>();
                Vector3 stand = release.bounds.center + new Vector3(-0.35f, 0f, 0.45f);
                stand.y = 0f;
                yield return Bot.WalkTo(stand);
                yield return Bot.Interact(release);
                if (!held.IsOpen && !held.HeldShut)
                {
                    yield return Bot.Interact(held.leaf);
                    yield return Bot.Wait(0.3f);
                }
            }
        }

        // The get-away itself stops only for the end of the night (it is what he does under threat).
        public IEnumerator Run(IEnumerator step)
        {
            var stack = new Stack<IEnumerator>();
            stack.Push(step);
            while (stack.Count > 0)
            {
                if (Over) yield break;
                IEnumerator top = stack.Peek();
                if (!top.MoveNext()) { stack.Pop(); continue; }
                if (top.Current is IEnumerator inner) stack.Push(inner);
                else yield return top.Current;
            }
        }
    }
}
