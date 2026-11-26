using System;
using System.Collections.Generic;
using UnityEngine;

namespace DryRun.Player
{
    // M6 contract (TDD 8e.2): marks a component every player gets. PlayerFactory.Create adds it through PlayerParts.
    // Order bands: 100 ui, 200 feedback, 300 audio, 400 tutorial, 500 lighting, 600 perf, 900 qa.
    [AttributeUsage(AttributeTargets.Class, Inherited = false)]
    public sealed class PlayerPartAttribute : Attribute
    {
        public PlayerPartAttribute(int order) { Order = order; }
        public int Order { get; }
    }

    public static class PlayerParts
    {
        static IReadOnlyList<Type> types;

        // Every MonoBehaviour type in the DryRun runtime assembly marked [PlayerPart], sorted by Order, then FullName.
        // Found once per domain.
        public static IReadOnlyList<Type> Types => types ??= Find();

        // Adds each type not already on root. PlayerFactory.Create calls it while root is still inactive, after the
        // existing components and before root.SetActive(true).
        public static void AddTo(GameObject root)
        {
            if (root == null) throw new ArgumentNullException(nameof(root));
            foreach (Type type in Types)
                if (root.GetComponent(type) == null) root.AddComponent(type);
        }

        static IReadOnlyList<Type> Find()
        {
            var found = new List<(int order, Type type)>();
            foreach (Type type in typeof(PlayerPartAttribute).Assembly.GetTypes())
            {
                if (type.IsAbstract || type.IsGenericTypeDefinition || !typeof(MonoBehaviour).IsAssignableFrom(type)) continue;
                var part = (PlayerPartAttribute)Attribute.GetCustomAttribute(type, typeof(PlayerPartAttribute), false);
                if (part != null) found.Add((part.Order, type));
            }

            found.Sort((a, b) => a.order != b.order
                ? a.order.CompareTo(b.order)
                : string.CompareOrdinal(a.type.FullName, b.type.FullName));
            var result = new Type[found.Count];
            for (int i = 0; i < found.Count; i++) result[i] = found[i].type;
            return Array.AsReadOnly(result);
        }
    }
}
