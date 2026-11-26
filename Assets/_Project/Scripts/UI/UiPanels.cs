using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;

namespace DryRun.UI
{
    // M6 contract (TDD 8e.2): the sorting order of each UI Toolkit layer.
    public static class UiLayer
    {
        public const int Hud = 0, Feedback = 10, Guidance = 20, Screen = 100, Pause = 200;
    }

    public static class UiPanels
    {
        public const string ThemeResource = "UI/DryRunTheme";          // Resources path; may be absent until ui merges
        public static readonly Vector2Int ReferenceResolution = new Vector2Int(1920, 1080);

        static readonly Dictionary<int, PanelSettings> panels = new Dictionary<int, PanelSettings>();

        // One PanelSettings per sorting order, created once per domain: ScaleWithScreenSize, reference 1920 x 1080,
        // MatchWidthOrHeight with match 1, sortingOrder = the argument, theme from Resources.Load<ThemeStyleSheet>(ThemeResource)
        // when present.
        public static PanelSettings Get(int sortingOrder)
        {
            if (panels.TryGetValue(sortingOrder, out PanelSettings settings) && settings != null) return settings;

            settings = ScriptableObject.CreateInstance<PanelSettings>();
            settings.name = "DryRun Panel " + sortingOrder;
            settings.hideFlags = HideFlags.HideAndDontSave;   // survives scene loads and UnloadUnusedAssets
            settings.scaleMode = PanelScaleMode.ScaleWithScreenSize;
            settings.referenceResolution = ReferenceResolution;
            settings.screenMatchMode = PanelScreenMatchMode.MatchWidthOrHeight;
            settings.match = 1f;
            settings.sortingOrder = sortingOrder;
            var theme = Resources.Load<ThemeStyleSheet>(ThemeResource);
            if (theme != null) settings.themeStyleSheet = theme;
            panels[sortingOrder] = settings;
            return settings;
        }

        // A UIDocument on a new child of parent, on Get(sortingOrder), with tree (null: the caller builds in code).
        public static UIDocument Create(string name, Transform parent, int sortingOrder, VisualTreeAsset tree = null)
        {
            var holder = new GameObject(name);
            holder.SetActive(false);   // the document attaches to its panel once, when enabled with settings in place
            holder.transform.SetParent(parent, false);
            var document = holder.AddComponent<UIDocument>();
            document.panelSettings = Get(sortingOrder);
            document.visualTreeAsset = tree;
            holder.SetActive(true);
            return document;
        }
    }
}
