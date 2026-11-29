using System;
using System.Collections.Generic;
using System.Globalization;
using System.Text;
using UnityEngine;

namespace DryRun.EditorTools
{
    // M6-L1: a small JSON reader for docs/level/L1_block.json, the single source of truth of the tutorial level. Objects
    // become Dictionary<string, object>, arrays List<object>, numbers double. The accessors throw with the path of the
    // missing or mistyped value, so a JSON the builder cannot read fails the build loudly.
    public sealed class L1Json
    {
        public readonly object Value;
        public readonly string Path;

        public L1Json(object value, string path)
        {
            Value = value;
            Path = path;
        }

        public static L1Json Parse(string text) => new L1Json(new Reader(text).Document(), "$");

        public bool IsNull => Value == null;
        public bool Has(string key) => Value is Dictionary<string, object> map && map.ContainsKey(key) && map[key] != null;

        public L1Json this[string key]
        {
            get
            {
                if (!(Value is Dictionary<string, object> map)) throw Fail("is not an object");
                if (!map.TryGetValue(key, out object v)) throw new InvalidOperationException($"L1 JSON: {Path}.{key} is missing");
                return new L1Json(v, Path + "." + key);
            }
        }

        public L1Json this[int index]
        {
            get
            {
                List<object> list = List;
                if (index < 0 || index >= list.Count) throw Fail($"has no element {index}");
                return new L1Json(list[index], $"{Path}[{index}]");
            }
        }

        public L1Json Get(string key) => Has(key) ? this[key] : new L1Json(null, Path + "." + key);

        List<object> List => Value as List<object> ?? throw Fail("is not an array");

        public int Count => List.Count;

        public IEnumerable<L1Json> Items
        {
            get
            {
                List<object> list = List;
                for (int i = 0; i < list.Count; i++) yield return new L1Json(list[i], $"{Path}[{i}]");
            }
        }

        public IEnumerable<string> Keys => (Value as Dictionary<string, object> ?? throw Fail("is not an object")).Keys;

        public float F => Value is double d ? (float)d : throw Fail("is not a number");
        public int I => Mathf.RoundToInt(F);
        public string S => Value as string ?? throw Fail("is not a string");
        public string Str(string fallback = "") => Value as string ?? fallback;
        public bool B => Value is bool b ? b : throw Fail("is not a boolean");
        public float Num(string key, float fallback) => Has(key) && this[key].Value is double d ? (float)d : fallback;

        // [x, z] as a plan point, [x, y, z] as a world point.
        public Vector2 XZ => Count >= 2 ? new Vector2(this[0].F, this[Count == 3 ? 2 : 1].F) : throw Fail("is not a point");
        public Vector3 V3 => Count == 3 ? new Vector3(this[0].F, this[1].F, this[2].F) : throw Fail("is not an [x, y, z] point");

        public List<Vector2> Polygon
        {
            get
            {
                var points = new List<Vector2>();
                foreach (L1Json p in Items) points.Add(p.XZ);
                return points;
            }
        }

        Exception Fail(string what) => new InvalidOperationException($"L1 JSON: {Path} {what}");

        sealed class Reader
        {
            readonly string text;
            int at;

            public Reader(string text) => this.text = text;

            public object Document()
            {
                object value = Value();
                Skip();
                if (at != text.Length) throw Error("trailing characters");
                return value;
            }

            Exception Error(string what) => new FormatException($"L1 JSON: {what} at character {at}");

            void Skip()
            {
                while (at < text.Length && char.IsWhiteSpace(text[at])) at++;
            }

            object Value()
            {
                Skip();
                if (at >= text.Length) throw Error("unexpected end");
                char c = text[at];
                if (c == '{') return Object();
                if (c == '[') return Array();
                if (c == '"') return String();
                if (Word("true")) return true;
                if (Word("false")) return false;
                if (Word("null")) return null;
                return Number();
            }

            bool Word(string word)
            {
                if (string.CompareOrdinal(text, at, word, 0, word.Length) != 0) return false;
                at += word.Length;
                return true;
            }

            Dictionary<string, object> Object()
            {
                var map = new Dictionary<string, object>();
                at++;
                Skip();
                if (text[at] == '}') { at++; return map; }
                while (true)
                {
                    Skip();
                    string key = String();
                    Skip();
                    if (text[at] != ':') throw Error("expected ':'");
                    at++;
                    map[key] = Value();
                    Skip();
                    if (text[at] == ',') { at++; continue; }
                    if (text[at] == '}') { at++; return map; }
                    throw Error("expected ',' or '}'");
                }
            }

            List<object> Array()
            {
                var list = new List<object>();
                at++;
                Skip();
                if (text[at] == ']') { at++; return list; }
                while (true)
                {
                    list.Add(Value());
                    Skip();
                    if (text[at] == ',') { at++; continue; }
                    if (text[at] == ']') { at++; return list; }
                    throw Error("expected ',' or ']'");
                }
            }

            string String()
            {
                if (text[at] != '"') throw Error("expected a string");
                at++;
                var s = new StringBuilder();
                while (true)
                {
                    if (at >= text.Length) throw Error("unterminated string");
                    char c = text[at++];
                    if (c == '"') return s.ToString();
                    if (c != '\\') { s.Append(c); continue; }
                    char e = text[at++];
                    switch (e)
                    {
                        case 'n': s.Append('\n'); break;
                        case 't': s.Append('\t'); break;
                        case 'r': s.Append('\r'); break;
                        case 'b': s.Append('\b'); break;
                        case 'f': s.Append('\f'); break;
                        case 'u': s.Append((char)int.Parse(text.Substring(at, 4), NumberStyles.HexNumber)); at += 4; break;
                        default: s.Append(e); break;
                    }
                }
            }

            double Number()
            {
                int start = at;
                while (at < text.Length && "+-0123456789.eE".IndexOf(text[at]) >= 0) at++;
                if (at == start) throw Error("unexpected character '" + text[at] + "'");
                return double.Parse(text.Substring(start, at - start), NumberStyles.Float, CultureInfo.InvariantCulture);
            }
        }
    }
}
