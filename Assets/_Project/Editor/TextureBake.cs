using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using System.Threading.Tasks;
using UnityEditor;
using UnityEngine;

namespace DryRun.EditorTools
{
    // M6.03 in-repo placeholder textures (ART_BIBLE 4, 7, 9). Every map is generated from code, deterministic and
    // tileable: 1024 x 1024 base colour (BC, sRGB), normal (N) and mask (MS: metallic R, occlusion G, smoothness A) per
    // surface class, plus the alpha-tested damage masks and the printed paper sheets. Clean procedural patterns at the
    // right scale and roughness; not photographic detail (ART_BIBLE 10). Written to Generated/Textures, never committed.
    public static class TextureBake
    {
        public const int Size = 1024;
        public const string Folder = LevelKit.Root + "/Generated/Textures";
        const string ManifestPath = "Library/DryRun/texture-bake.manifest";

        public enum MapKind { BaseColor, Normal, Mask }

        public sealed class Map
        {
            public string name;
            public MapKind kind;
            public int width = Size, height = Size;
            public Color32[] pixels;
            public string Path => Folder + "/" + name + ".png";
        }

        struct Texel
        {
            public float r, g, b, a, h, metal, smooth, ao;
        }

        delegate Texel Pattern(float u, float v);

        sealed class Surface
        {
            public string name;
            public float bump;      // height to normal gain baked into the map; the material scales it again
            public Pattern pattern;
        }

        // Surface classes of ART_BIBLE 4. Tile sizes live with the materials (MaterialLibrary); a pattern is laid out
        // for its material's tile: plaster scuff band at 0.9 to 1.1 m of a 2 m tile, 3 x 3 ceiling tiles of 600 mm in
        // 1.8 m, 4 x 4 paving slabs of 600 mm in 2.4 m, 10 x 30 bricks of 225 x 75 mm pitch in 2.25 m.
        static readonly Surface[] Surfaces =
        {
            new Surface { name = "PlasterFront", bump = 1f, pattern = (u, v) => Plaster(u, v, Hex(0xDFD9CE), 11u, false) },
            new Surface { name = "PlasterBack", bump = 1f, pattern = (u, v) => Plaster(u, v, Hex(0xC9C4BA), 13u, true) },
            new Surface { name = "CeilingTile", bump = 3f, pattern = CeilingTile },
            new Surface { name = "Terrazzo", bump = 1f, pattern = Terrazzo },
            new Surface { name = "Vinyl", bump = 1f, pattern = Vinyl },
            new Surface { name = "Concrete", bump = 2.5f, pattern = (u, v) => Concrete(u, v, 21u) },
            new Surface { name = "Veneer", bump = 1.5f, pattern = Veneer },
            new Surface { name = "SteelPainted", bump = 1f, pattern = SteelPainted },
            new Surface { name = "SteelPaintedWorn", bump = 1f, pattern = SteelPaintedWorn },
            new Surface { name = "Stainless", bump = 1f, pattern = Stainless },
            new Surface { name = "Galvanised", bump = 2f, pattern = Galvanised },
            new Surface { name = "Brick", bump = 6f, pattern = Brick },
            new Surface { name = "Asphalt", bump = 3f, pattern = Asphalt },
            new Surface { name = "Paving", bump = 4f, pattern = Paving },
            new Surface { name = "Fabric", bump = 2f, pattern = (u, v) => Felt(u, v, Hex(0x2E3A4A), 111u) },
            new Surface { name = "Cloth", bump = 2f, pattern = (u, v) => Felt(u, v, Hex(0xB8B8B8), 115u) },
            new Surface { name = "Paint", bump = 0.6f, pattern = Paint },
            new Surface { name = "Plastic", bump = 0.4f, pattern = Plastic },
            new Surface { name = "Paper", bump = 0.5f, pattern = Paper },
            // Batch 08 tools and gear: neutral 64-thread textile and rubber patterns, tinted and scaled to the builder's
            // pitch by their materials (MaterialLibrary uvScale).
            new Surface { name = "Weave", bump = 2f, pattern = Weave },
            new Surface { name = "Rib", bump = 2f, pattern = (u, v) => Rib(v, u, 153u) },
            new Surface { name = "RibU", bump = 2f, pattern = (u, v) => Rib(u, v, 155u) },
            new Surface { name = "Stipple", bump = 0.6f, pattern = Stipple },
        };

        // Alpha-tested damage masks (GDD 8 visible damage): RGB is the mark, A cuts it out.
        static readonly (string name, Pattern pattern)[] Decals =
        {
            ("TG_Damage_Splinter_BC", Splinter),
            ("TG_Damage_GlassCut_BC", GlassCut),
            ("TG_Damage_GlassSmash_BC", GlassSmash),
            ("TG_Damage_Drill_BC", Drill),
        };

        public static IEnumerable<string> SurfaceNames
        {
            get { foreach (Surface s in Surfaces) yield return s.name; }
        }

        // Every class map and decal, in a fixed order. Pure: no assets touched.
        public static List<Map> BakeAll()
        {
            var maps = new List<Map>();
            foreach (Surface s in Surfaces) maps.AddRange(BakeSurface(s));
            foreach (var d in Decals) maps.Add(BakeColour(d.name, d.pattern));
            return maps;
        }

        static Map[] BakeSurface(Surface s)
        {
            const int n = Size;
            var height = new float[n * n];
            var bc = new Color32[n * n];
            var ms = new Color32[n * n];
            Parallel.For(0, n, y =>
            {
                float v = (y + 0.5f) / n;
                for (int x = 0; x < n; x++)
                {
                    Texel t = s.pattern((x + 0.5f) / n, v);
                    int i = y * n + x;
                    height[i] = t.h;
                    bc[i] = new Color32(B(t.r), B(t.g), B(t.b), 255);
                    ms[i] = new Color32(B(t.metal), B(t.ao), 0, B(t.smooth));
                }
            });

            var nm = new Color32[n * n];
            float gain = s.bump * n / 256f;
            Parallel.For(0, n, y =>
            {
                int up = (y + 1) % n, down = (y + n - 1) % n;
                for (int x = 0; x < n; x++)
                {
                    int right = (x + 1) % n, left = (x + n - 1) % n;
                    float dx = (height[y * n + right] - height[y * n + left]) * 0.5f * gain;
                    float dy = (height[up * n + x] - height[down * n + x]) * 0.5f * gain;
                    float len = (float)Math.Sqrt(dx * dx + dy * dy + 1f);
                    nm[y * n + x] = new Color32(B((-dx / len) * 0.5f + 0.5f), B((-dy / len) * 0.5f + 0.5f), B((1f / len) * 0.5f + 0.5f), 255);
                }
            });

            return new[]
            {
                new Map { name = "TG_" + s.name + "_BC", kind = MapKind.BaseColor, pixels = bc },
                new Map { name = "TG_" + s.name + "_N", kind = MapKind.Normal, pixels = nm },
                new Map { name = "TG_" + s.name + "_MS", kind = MapKind.Mask, pixels = ms },
            };
        }

        static Map BakeColour(string name, Pattern pattern)
        {
            const int n = Size;
            var bc = new Color32[n * n];
            Parallel.For(0, n, y =>
            {
                float v = (y + 0.5f) / n;
                for (int x = 0; x < n; x++)
                {
                    Texel t = pattern((x + 0.5f) / n, v);
                    bc[y * n + x] = new Color32(B(t.r), B(t.g), B(t.b), B(t.a));
                }
            });
            return new Map { name = name, kind = MapKind.BaseColor, pixels = bc };
        }

        // FNV-1a over the pixels: what the determinism test and the write-if-changed manifest compare.
        public static ulong Hash(Color32[] pixels)
        {
            ulong h = 14695981039346656037ul;
            unchecked
            {
                foreach (Color32 p in pixels)
                {
                    h = (h ^ p.r) * 1099511628211ul;
                    h = (h ^ p.g) * 1099511628211ul;
                    h = (h ^ p.b) * 1099511628211ul;
                    h = (h ^ p.a) * 1099511628211ul;
                }
            }

            return h;
        }

        // Writes the maps whose pixels changed since the last bake and imports them (GeneratedTextureImporter sets the
        // type and compression). Returns the number written.
        public static int Write(IEnumerable<Map> maps)
        {
            Directory.CreateDirectory(Folder);
            Directory.CreateDirectory(System.IO.Path.GetDirectoryName(ManifestPath));
            var manifest = new Dictionary<string, string>();
            if (File.Exists(ManifestPath))
                foreach (string line in File.ReadAllLines(ManifestPath))
                {
                    string[] parts = line.Split(' ');
                    if (parts.Length == 2) manifest[parts[0]] = parts[1];
                }

            var changed = new List<string>();
            foreach (Map map in maps)
            {
                string hash = Hash(map.pixels).ToString("x16");
                if (File.Exists(map.Path) && manifest.TryGetValue(map.name, out string old) && old == hash) continue;
                var texture = new Texture2D(map.width, map.height, TextureFormat.RGBA32, false, map.kind != MapKind.BaseColor);
                texture.SetPixels32(map.pixels);
                File.WriteAllBytes(map.Path, texture.EncodeToPNG());
                UnityEngine.Object.DestroyImmediate(texture);
                manifest[map.name] = hash;
                changed.Add(map.Path);
            }

            var lines = new List<string>();
            foreach (var pair in manifest) lines.Add(pair.Key + " " + pair.Value);
            lines.Sort(StringComparer.Ordinal);
            File.WriteAllLines(ManifestPath, lines);

            if (changed.Count > 0)
            {
                AssetDatabase.StartAssetEditing();
                try
                {
                    foreach (string path in changed) AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceUpdate);
                }
                finally
                {
                    AssetDatabase.StopAssetEditing();
                }
            }

            return changed.Count;
        }

        public static Texture2D Load(string name) => AssetDatabase.LoadAssetAtPath<Texture2D>(Folder + "/" + name + ".png");
        // ---- Printed sheets: a 5 x 7 bitmap face, no font files (ART_BIBLE 4 "Paper") ----

        public sealed class PrintSpec
        {
            public string name;
            public int sx, sy;        // texels per glyph dot: sx / sy undoes the sheet's aspect, so the dots are square
            public int left, top;     // texels from the left and top edge to the first glyph
            public int Columns => (Size - 2 * left + sx) / (6 * sx);
        }

        // A 210 x 300 mm sheet (rota, checklist): 7 x 5 texel dots are square on it, 22 characters a line.
        public static readonly PrintSpec Sheet = new PrintSpec { name = "Sheet", sx = 7, sy = 5, left = 56, top = 64 };
        // A 200 x 200 mm slip (the safe code note).
        public static readonly PrintSpec Slip = new PrintSpec { name = "Slip", sx = 7, sy = 7, left = 56, top = 64 };
        // A 300 x 100 mm door plate: one line of up to ten characters, centred.
        public static readonly PrintSpec Plate = new PrintSpec { name = "Plate", sx = 12, sy = 36, left = 158, top = 386 };

        static readonly PrintSpec[] Specs = { Sheet, Slip, Plate };

        public static readonly Color32 Ink = new Color32(38, 41, 52, 255);

        // Word-wraps the text to the spec's line length; every line in upper case (the face has no lower case).
        public static List<string> Wrap(string text, PrintSpec spec)
        {
            var lines = new List<string>();
            var line = new StringBuilder();
            foreach (string word in text.ToUpperInvariant().Split(new[] { ' ' }, StringSplitOptions.RemoveEmptyEntries))
            {
                if (line.Length > 0 && line.Length + 1 + word.Length > spec.Columns)
                {
                    lines.Add(line.ToString());
                    line.Clear();
                }

                if (line.Length > 0) line.Append(' ');
                line.Append(word);
            }

            if (line.Length > 0) lines.Add(line.ToString());
            return lines;
        }

        // The given lines printed on a surface class (Paper for notes, Plastic for a plate); the first line is a
        // heading with a rule under it.
        public static Map Print(string name, IList<string> lines, PrintSpec spec, string surface)
        {
            Surface paper = Array.Find(Surfaces, s => s.name == surface) ?? Array.Find(Surfaces, s => s.name == "Paper");
            Map map = BakeColour(name, paper.pattern);
            Color32[] px = map.pixels;
            int lineHeight = 9 * spec.sy;
            for (int i = 0; i < lines.Count; i++)
            {
                string text = lines[i].ToUpperInvariant();
                for (int j = 0; j < text.Length && j < spec.Columns; j++)
                {
                    ulong bits = GlyphBits(text[j]);
                    for (int r = 0; r < 7; r++)
                    for (int c = 0; c < 5; c++)
                        if ((bits & (1ul << (34 - (r * 5 + c)))) != 0)
                            Fill(px, spec.left + (j * 6 + c) * spec.sx, spec.top + i * lineHeight + r * spec.sy, spec.sx, spec.sy, Ink);
                }

                if (i == 0 && lines.Count > 1)
                    Fill(px, spec.left, spec.top + 8 * spec.sy, (text.Length * 6 - 1) * spec.sx, Math.Max(2, spec.sy / 2), Ink);
            }

            return map;
        }

        // Fills a rectangle given from the top-left of the image (rows are stored bottom-up).
        static void Fill(Color32[] px, int x0, int top0, int w, int h, Color32 colour)
        {
            for (int t = top0; t < top0 + h; t++)
            {
                int y = Size - 1 - t;
                if (y < 0 || y >= Size) continue;
                for (int x = x0; x < x0 + w; x++)
                    if (x >= 0 && x < Size) px[y * Size + x] = colour;
            }
        }

        // Reads a printed sheet back with the same glyph table: lines joined by a newline, '?' for an unknown cell.
        // Tries each print spec and keeps the reading with the most recognised characters.
        public static string ReadText(Color32[] px, int width, int height)
        {
            string best = "";
            int bestScore = int.MinValue;
            foreach (PrintSpec spec in Specs)
            {
                string text = Read(px, width, height, spec, out int known, out int unknown);
                int score = known - 20 * unknown;
                if (score > bestScore) { bestScore = score; best = text; }
            }

            return best;
        }

        static string Read(Color32[] px, int width, int height, PrintSpec spec, out int known, out int unknown)
        {
            known = unknown = 0;
            var lines = new List<string>();
            int lineHeight = 9 * spec.sy;
            for (int i = 0; spec.top + i * lineHeight + 7 * spec.sy <= height; i++)
            {
                var line = new StringBuilder();
                for (int j = 0; j < spec.Columns; j++)
                {
                    ulong bits = 0;
                    for (int r = 0; r < 7; r++)
                    for (int c = 0; c < 5; c++)
                    {
                        int x = spec.left + (j * 6 + c) * spec.sx + spec.sx / 2;
                        int y = height - 1 - (spec.top + i * lineHeight + r * spec.sy + spec.sy / 2);
                        if (x < 0 || x >= width || y < 0 || y >= height) continue;
                        Color32 p = px[y * width + x];
                        if (p.r + p.g + p.b < 3 * 110) bits |= 1ul << (34 - (r * 5 + c));
                    }

                    if (bits == 0) { line.Append(' '); continue; }
                    if (Reverse.TryGetValue(bits, out char ch)) { line.Append(ch); known++; }
                    else { line.Append('?'); unknown++; }
                }

                lines.Add(line.ToString().TrimEnd());
            }

            while (lines.Count > 0 && lines[lines.Count - 1].Length == 0) lines.RemoveAt(lines.Count - 1);
            return string.Join("\n", lines);
        }

        static ulong GlyphBits(char ch)
        {
            if (ch == ' ') return 0;
            if (!Glyphs.TryGetValue(ch, out string rows)) rows = Glyphs['?'];
            ulong bits = 0;
            int k = 0;
            foreach (char d in rows)
            {
                if (d != '0' && d != '1') continue;
                if (d == '1') bits |= 1ul << (34 - k);
                k++;
            }

            return bits;
        }

        static readonly Dictionary<char, string> Glyphs = new Dictionary<char, string>
        {
            ['A'] = "01110 10001 10001 11111 10001 10001 10001",
            ['B'] = "11110 10001 10001 11110 10001 10001 11110",
            ['C'] = "01110 10001 10000 10000 10000 10001 01110",
            ['D'] = "11100 10010 10001 10001 10001 10010 11100",
            ['E'] = "11111 10000 10000 11110 10000 10000 11111",
            ['F'] = "11111 10000 10000 11110 10000 10000 10000",
            ['G'] = "01110 10001 10000 10111 10001 10001 01111",
            ['H'] = "10001 10001 10001 11111 10001 10001 10001",
            ['I'] = "01110 00100 00100 00100 00100 00100 01110",
            ['J'] = "00111 00010 00010 00010 00010 10010 01100",
            ['K'] = "10001 10010 10100 11000 10100 10010 10001",
            ['L'] = "10000 10000 10000 10000 10000 10000 11111",
            ['M'] = "10001 11011 10101 10101 10001 10001 10001",
            ['N'] = "10001 10001 11001 10101 10011 10001 10001",
            ['O'] = "01110 10001 10001 10001 10001 10001 01110",
            ['P'] = "11110 10001 10001 11110 10000 10000 10000",
            ['Q'] = "01110 10001 10001 10001 10101 10010 01101",
            ['R'] = "11110 10001 10001 11110 10100 10010 10001",
            ['S'] = "01111 10000 10000 01110 00001 00001 11110",
            ['T'] = "11111 00100 00100 00100 00100 00100 00100",
            ['U'] = "10001 10001 10001 10001 10001 10001 01110",
            ['V'] = "10001 10001 10001 10001 10001 01010 00100",
            ['W'] = "10001 10001 10001 10101 10101 10101 01010",
            ['X'] = "10001 10001 01010 00100 01010 10001 10001",
            ['Y'] = "10001 10001 10001 01010 00100 00100 00100",
            ['Z'] = "11111 00001 00010 00100 01000 10000 11111",
            ['0'] = "01110 10001 10011 10101 11001 10001 01110",
            ['1'] = "00100 01100 00100 00100 00100 00100 01110",
            ['2'] = "01110 10001 00001 00010 00100 01000 11111",
            ['3'] = "11111 00010 00100 00010 00001 10001 01110",
            ['4'] = "00010 00110 01010 10010 11111 00010 00010",
            ['5'] = "11111 10000 11110 00001 00001 10001 01110",
            ['6'] = "00110 01000 10000 11110 10001 10001 01110",
            ['7'] = "11111 00001 00010 00100 01000 01000 01000",
            ['8'] = "01110 10001 10001 01110 10001 10001 01110",
            ['9'] = "01110 10001 10001 01111 00001 00010 01100",
            ['-'] = "00000 00000 00000 11111 00000 00000 00000",
            [':'] = "00000 01100 01100 00000 01100 01100 00000",
            [','] = "00000 00000 00000 00000 01100 00100 01000",
            ['.'] = "00000 00000 00000 00000 00000 01100 01100",
            [';'] = "00000 01100 01100 00000 01100 00100 01000",
            ['('] = "00010 00100 01000 01000 01000 00100 00010",
            [')'] = "01000 00100 00010 00010 00010 00100 01000",
            ['/'] = "00000 00001 00010 00100 01000 10000 00000",
            ['\''] = "01100 00100 01000 00000 00000 00000 00000",
            ['?'] = "01110 10001 00001 00010 00100 00000 00100",
        };

        static readonly Dictionary<ulong, char> Reverse = BuildReverse();

        static Dictionary<ulong, char> BuildReverse()
        {
            var reverse = new Dictionary<ulong, char>();
            foreach (var pair in Glyphs)
            {
                ulong bits = GlyphBits(pair.Key);
                if (reverse.ContainsKey(bits)) throw new InvalidOperationException("TextureBake: two glyphs share a bitmap: " + pair.Key);
                reverse[bits] = pair.Key;
            }

            return reverse;
        }
        // ---- Surface patterns. u, v in [0, 1) over one tile; every term is periodic in both ----

        static Texel Plaster(float u, float v, Vector3 colour, uint seed, bool scuffed)
        {
            float mottle = Fbm(u, v, 6, 6, 5, seed);
            float roller = Fbm(u, v, 64, 4, 3, seed + 7);
            float stipple = Value(u, v, 512, 512, seed + 3);
            float k = 1f + (mottle - 0.5f) * 0.06f + (roller - 0.5f) * 0.025f + (stipple - 0.5f) * 0.04f;
            float h = mottle * 0.3f + roller * 0.3f + stipple * 0.4f;
            if (scuffed)
            {
                // Back of house: scuffs and trolley marks in the 0.9 to 1.1 m band of a 2 m tile.
                float band = Mathf.Clamp01(1f - Mathf.Abs(v - 0.5f) / 0.06f);
                float scuff = Fbm(u, v, 48, 6, 4, seed + 11);
                if (scuff > 0.6f) k *= 1f - band * (scuff - 0.6f) * 0.6f;
            }

            return T(colour * k, h, 0f, 0.88f + 0.12f * (1f - stipple), 1f);
        }

        static Texel CeilingTile(float u, float v)
        {
            float x = u * 3f, y = v * 3f;
            float fx = x - (float)Math.Floor(x), fy = y - (float)Math.Floor(y);
            bool bar = fx < 0.02f || fx > 0.98f || fy < 0.02f || fy > 0.98f;
            if (bar) return T(Hex(0xE8E8E4), 1f, 0f, 1f, 1f);
            float mottle = Fbm(u, v, 9, 9, 4, 101u);
            float fissure = Fbm(u, v, 90, 90, 2, 102u);
            float k = 1f + (mottle - 0.5f) * 0.03f;
            float h = 0.6f;
            if (fissure < 0.34f) { k *= 0.84f; h = 0.35f; }
            return T(Hex(0xDCDCD7) * k, h, 0f, 1f, 1f);
        }

        static Texel Terrazzo(float u, float v)
        {
            Cells(u, v, 150, 31u, out float f1, out float f2, out int cx, out int cy);
            float pick = Rand(cx, cy, 33u), tone = Rand(cx, cy, 34u);
            Vector3 c = Hex(0xB9B3A8);
            if (f2 - f1 > 0.12f)
            {
                if (pick < 0.3f) c = Hex(0x7A7368) * (0.92f + 0.16f * tone);
                else if (pick > 0.7f) c = Hex(0xE2DCCF) * (0.95f + 0.05f * tone);
            }

            float grain = Value(u, v, 700, 700, 35u);
            c *= 1f + (grain - 0.5f) * 0.04f;
            return T(c, 0.5f + grain * 0.1f, 0f, 0.94f + 0.06f * grain, 1f);
        }

        static Texel Vinyl(float u, float v)
        {
            float mottle = Fbm(u, v, 8, 8, 4, 41u);
            float fleck = Rand((int)(u * 640f), (int)(v * 640f), 42u);
            float k = 1f + (mottle - 0.5f) * 0.08f;
            if (fleck < 0.08f) k *= 0.72f;
            else if (fleck > 0.93f) k *= 1.3f;
            float h = 0.5f;
            if (u < 1.5f / Size || u > 1f - 1.5f / Size) { k *= 0.55f; h = 0f; }   // the 2 m sheet seam
            return T(Hex(0x7A7972) * k, h, 0f, 0.9f + 0.1f * mottle, 1f);
        }

        static Texel Concrete(float u, float v, uint seed)
        {
            float mottle = Fbm(u, v, 4, 4, 6, seed);
            float stain = Fbm(u, v, 3, 3, 4, seed + 5);
            float trowel = Fbm(u, v, 2, 24, 3, seed + 13);
            float pore = Value(u, v, 900, 900, seed + 9);
            float k = 1f + (mottle - 0.5f) * 0.12f + (trowel - 0.5f) * 0.05f;
            if (stain > 0.62f) k *= 1f - (stain - 0.62f) * 0.5f;
            float pit = pore > 0.93f ? 1f : 0f;
            k *= 1f - pit * 0.25f;
            return T(Hex(0x9A9893) * k, 0.2f + mottle * 0.5f + trowel * 0.3f - pit * 0.4f, 0f,
                0.8f + 0.2f * (1f - stain), 1f - pit * 0.5f - Mathf.Clamp01(0.5f - mottle) * 0.3f);
        }

        static Texel Veneer(float u, float v)
        {
            float warp = Fbm(u, v, 2, 6, 3, 51u);
            float grain = Fbm(u, v + warp * 0.08f, 3, 90, 3, 52u);
            float rings = (float)Math.Sin((v * 24f + warp * 3f) * 2f * Math.PI);
            float k = 1f + (grain - 0.5f) * 0.35f + rings * 0.06f;
            return T(Hex(0x7A563B) * k, grain, 0f, 0.9f + 0.1f * grain, 1f);
        }

        static Texel SteelPainted(float u, float v)
        {
            float peel = Fbm(u, v, 64, 64, 3, 61u);
            return T(Hex(0x4A4F55) * (1f + (peel - 0.5f) * 0.05f), peel, 0f, 0.92f + 0.08f * peel, 1f);
        }

        // Back-of-house door paint with its wear (batch 02, ART_PIPELINE 3 Steel_Painted_Worn; review round 1: wear where use
        // makes it, never blotches). Not a tiling class: the map spans one door's own coordinates, as the pipeline's box UVs
        // give them in metres (the face of a leaf or frame: u = +-x along the leaf from the hinge axis, v = height), over
        // WornDoor (u -1.2..1.2, v -0.2..2.2; the material's base map scale and offset). Wear: primer chips 2 to 5 mm deep
        // along the arrises the latch side meets (the leaf's latch edge, the latch stop, the latch architrave) at the
        // hand band (0.8 to 1.3 m) and the kick zone (below 0.3 m), and along the leaf's foot; short horizontal scuffs,
        // at most 30 mm long, below 0.22 m; a smoothness-only polished zone round the lever. The alpha of the mask is the
        // smoothness over the material's 0.63 (0.38 painted, up to 0.63 where hands polish it).
        public static readonly Rect WornDoor = new Rect(-1.2f, -0.2f, 2.4f, 2.4f);

        static Texel SteelPaintedWorn(float u, float v)
        {
            float x = Math.Abs(WornDoor.x + u * WornDoor.width), z = WornDoor.y + v * WornDoor.height;
            float peel = Fbm(u, v, 154, 154, 3, 61u);
            Vector3 colour = Hex(0x4A4F55) * (1f + (peel - 0.5f) * 0.05f);
            float smooth = (0.38f / 0.63f) * (0.92f + 0.08f * peel), h = peel;

            bool hand = z >= 0.8f && z <= 1.3f, kick = z <= 0.3f;
            float chip = 0f;
            if (hand || kick)
            {
                chip = Math.Max(chip, Chip(1.06f - x, z, 1));     // the leaf's latch edge, in from the arris
                chip = Math.Max(chip, Chip(x - 1.045f, z, 2));    // the latch stop's arris, the leaf closes against it
                chip = Math.Max(chip, Chip(1.1145f - x, z, 3));   // the latch architrave's outer arris
            }

            if (x <= 1.06f) chip = Math.Max(chip, Chip(z - 0.01f, x, 4));   // the leaf's foot, kicked along its length

            // Short horizontal scuffs: 4 mm rows, 30 mm cells, a few cells scuffed for 10 to 30 mm of their length.
            float scuff = 0f;
            if (z > 0.03f && z < 0.22f)
            {
                int row = (int)Math.Floor(z / 0.004f), cell = (int)Math.Floor((x + 0.37f * row) / 0.03f);
                float along = (x + 0.37f * row) / 0.03f - cell, across = z / 0.004f - row;
                if (Rand(cell, row, 91u) > 0.965f && along < 0.33f + 0.67f * Rand(cell, row, 92u) && across < 0.45f) scuff = 1f;
            }

            float dx = (x - 1.0f) / 0.075f, dz = (z - 0.96f) / 0.125f;
            float polish = Mathf.Clamp01(2f - 2f * (dx * dx + dz * dz));

            colour = Vector3.Lerp(colour, Hex(0x3E4247), scuff);
            colour = Vector3.Lerp(colour, Hex(0x7C8084) * (0.96f + 0.08f * peel), chip);
            smooth = Mathf.Lerp(smooth, 1f, polish * (1f - chip));
            smooth = Mathf.Lerp(smooth, 0.25f / 0.63f, chip);
            h -= 0.35f * chip + 0.05f * scuff;
            return T(colour, h, 0f, smooth, 1f);
        }

        // A chipped strip along an arris: d is the distance in from the arris (m), along the position along it. Chips come
        // in 5 mm cells, about four in ten chipped, each 2 to 5 mm deep.
        static float Chip(float d, float along, int edge)
        {
            if (d < 0f || d > 0.005f) return 0f;
            int cell = (int)Math.Floor(along / 0.005f);
            if (Rand(cell, edge, 93u) < 0.6f) return 0f;
            float depth = 0.002f + 0.003f * Rand(cell, edge, 94u);
            return d <= depth ? 1f : 0f;
        }

        static Texel Stainless(float u, float v)
        {
            float brush = Fbm(u, v, 2, 256, 3, 65u);
            return T(Hex(0xB8BBBE) * (1f + (brush - 0.5f) * 0.12f), brush, 1f, 0.9f + 0.1f * brush, 1f);
        }

        static Texel Galvanised(float u, float v)
        {
            Cells(u, v, 20, 67u, out float f1, out float f2, out int cx, out int cy);
            float tone = Rand(cx, cy, 68u);
            float edge = Mathf.Clamp01((f2 - f1) / 0.08f);
            float k = (0.92f + 0.16f * tone) * (0.94f + 0.06f * edge);
            return T(Hex(0xA9ACAD) * k, tone * 0.5f + edge * 0.5f, 1f, 0.85f + 0.15f * tone, 0.85f + 0.15f * edge);
        }

        static Texel Brick(float u, float v)
        {
            const int courses = 30, bricks = 10;   // 225 x 75 mm pitch, 10 mm joints, stretcher bond
            float y = v * courses;
            int row = (int)Math.Floor(y);
            float fy = y - row;
            float x = u * bricks + ((row & 1) == 1 ? 0.5f : 0f);
            int col = (int)Math.Floor(x);
            float fx = x - col;
            float noise = Fbm(u, v, 32, 32, 4, 71u);
            const float jx = 10f / 225f, jy = 10f / 75f;
            if (fx < jx || fy < jy)
                return T(Hex(0xB7AFA3) * (0.94f + 0.12f * noise), 0.1f + noise * 0.1f, 0f, 0.8f, 0.7f);

            float tone = Rand(Wrap(col, bricks), Wrap(row, courses), 72u);
            float edge = Mathf.Min(Mathf.Min(fx - jx, 1f - fx) * 225f, Mathf.Min(fy - jy, 1f - fy) * 75f);   // mm to the joint
            float round = Mathf.Clamp01(edge / 6f);
            Vector3 c = Vector3.Lerp(Hex(0x7A4636), Hex(0x925644), tone) * (0.92f + 0.16f * noise);
            return T(c, 0.6f + 0.3f * round + noise * 0.1f, 0f, 0.85f + 0.15f * noise, 1f);
        }

        static Texel Asphalt(float u, float v)
        {
            float stone = Rand((int)(u * 700f), (int)(v * 700f), 81u);
            float mottle = Fbm(u, v, 6, 6, 4, 82u);
            float k = 1f + (mottle - 0.5f) * 0.12f;
            if (stone < 0.15f) k *= 0.75f;
            else if (stone > 0.85f) k *= 1.3f;
            return T(Hex(0x424244) * k, stone * 0.6f + mottle * 0.4f, 0f, 0.8f + 0.2f * mottle, stone < 0.15f ? 0.7f : 1f);
        }

        static Texel Paving(float u, float v)
        {
            float x = u * 4f, y = v * 4f;
            int sx = (int)Math.Floor(x), sy = (int)Math.Floor(y);
            float fx = x - sx, fy = y - sy;
            if (fx < 0.005f || fx > 0.995f || fy < 0.005f || fy > 0.995f)
                return T(Hex(0x6E6B66), 0f, 0f, 0.7f, 0.6f);

            float tone = Rand(Wrap(sx, 4), Wrap(sy, 4), 91u);
            float grain = Fbm(u, v, 24, 24, 4, 93u);
            Vector3 c = Vector3.Lerp(Hex(0x908D87), Hex(0x9F9B94), tone) * (1f + (grain - 0.5f) * 0.1f);
            float edge = Mathf.Min(Mathf.Min(fx, 1f - fx), Mathf.Min(fy, 1f - fy));
            float h = 0.7f + grain * 0.3f;
            if (edge < 0.025f && Fbm(u, v, 40, 40, 3, 92u) > 0.6f) { c *= 0.82f; h = 0.3f; }
            return T(c, h, 0f, 0.85f + 0.15f * grain, 1f);
        }

        static Texel Felt(float u, float v, Vector3 colour, uint seed)
        {
            float fibre = Value(u, v, 600, 600, seed);
            float fuzz = Fbm(u, v, 16, 16, 3, seed + 1);
            return T(colour * (1f + (fibre - 0.5f) * 0.12f + (fuzz - 0.5f) * 0.06f), fibre * 0.5f + fuzz * 0.5f, 0f, 0.8f + 0.2f * fuzz, 1f);
        }

        static Texel Paint(float u, float v)
        {
            float peel = Fbm(u, v, 96, 96, 2, 121u);
            return T(Hex(0xE0E0E0) * (1f + (peel - 0.5f) * 0.03f), peel, 0f, 0.95f + 0.05f * peel, 1f);
        }

        static Texel Plastic(float u, float v)
        {
            float speck = Value(u, v, 256, 256, 131u);
            return T(Hex(0xE6E6E6) * (1f + (speck - 0.5f) * 0.02f), speck, 0f, 0.97f + 0.03f * speck, 1f);
        }

        const int Threads = 64;

        // A 2 x 2 basket weave: in alternate cells the warp or the weft lies on top.
        static Texel Weave(float u, float v)
        {
            float x = u * Threads, y = v * Threads;
            float warp = Mathf.Abs(Mathf.Sin(x * Mathf.PI)), weft = Mathf.Abs(Mathf.Sin(y * Mathf.PI));
            bool top = ((((int)Math.Floor(x / 2f)) + ((int)Math.Floor(y / 2f))) & 1) == 0;
            float h = top ? weft : warp;
            float fuzz = Value(u, v, 512, 512, 151u);
            return T(Hex(0xB8B8B8) * (1f + (h - 0.64f) * 0.1f + (fuzz - 0.5f) * 0.03f), h, 0f, 0.85f + 0.15f * h, 1f);
        }

        // Ribs across along (webbing: along v; a zip coil: along u, the chain's length on the model's UVs).
        static Texel Rib(float along, float across, uint seed)
        {
            float h = Mathf.Abs(Mathf.Sin(along * Threads * Mathf.PI));
            float fuzz = Value(along, across, 512, 512, seed);
            return T(Hex(0xB8B8B8) * (1f + (h - 0.64f) * 0.1f + (fuzz - 0.5f) * 0.03f), h, 0f, 0.85f + 0.15f * h, 1f);
        }

        // Moulded rubber stipple: one low dome per cell.
        static Texel Stipple(float u, float v)
        {
            Cells(u, v, Threads, 157u, out float f1, out float f2, out int cx, out int cy);
            float h = Mathf.Clamp01(1f - f1 * 2.2f);
            return T(Hex(0xB8B8B8) * (1f + (h - 0.3f) * 0.04f), h, 0f, 0.9f + 0.1f * (1f - h), 1f);
        }

        static Texel Paper(float u, float v)
        {
            float fibre = Fbm(u, v, 128, 512, 2, 141u);
            return T(Hex(0xE4E1D7) * (1f + (fibre - 0.5f) * 0.05f), fibre, 0f, 1f, 1f);
        }
        // ---- Damage masks (alpha-tested) ----

        // Raw timber torn out of a door edge at the lock: grain runs up the quad (v).
        static Texel Splinter(float u, float v)
        {
            float edge = Fbm(0.5f, v, 1, 14, 3, 151u);
            float width = (0.18f + 0.3f * edge) * Mathf.Clamp01((1f - Mathf.Abs(v - 0.5f) * 2f) * 3f);
            float sliver = Fbm(u, v, 12, 3, 3, 152u);
            float d = Mathf.Abs(u - 0.5f);
            bool inside = d < width || (d < width + 0.18f && sliver > 0.62f && Mathf.Abs(v - 0.5f) < 0.42f);
            if (!inside) return Clear();
            float grain = Fbm(u, v, 40, 3, 3, 153u);
            Vector3 c = Hex(0xC9A57A) * (0.8f + 0.4f * grain);
            if (d > width) c *= 0.85f;
            if (Value(u, v, 30, 60, 154u) > 0.8f) c = Hex(0x3A2C20);   // gouges
            return Opaque(c);
        }

        // A clean circle scored by a cutter: the frosted edge ring is what reads; the disc itself is gone.
        static Texel GlassCut(float u, float v)
        {
            float r = Radius(u, v);
            float ring = Mathf.Abs(r - 0.4f);
            if (ring < 0.012f) return Opaque(Hex(0xDCE6E1) * (0.92f + 0.08f * Value(u, v, 64, 64, 161u)));
            if (r < 0.46f && r > 0.4f && Value(u, v, 200, 200, 162u) > 0.97f) return Opaque(Hex(0xC8D2CE));   // chips
            return Clear();
        }

        // A smashed hole: jagged edge and radial cracks.
        static Texel GlassSmash(float u, float v)
        {
            float r = Radius(u, v);
            float a = (float)(Math.Atan2(v - 0.5f, u - 0.5f) / (2.0 * Math.PI)) + 0.5f;
            if (a >= 1f) a -= 1f;
            float hole = 0.2f + 0.12f * Value(a, 0.5f, 18, 1, 171u) + 0.04f * Value(a, 0.5f, 90, 1, 172u);
            if (Mathf.Abs(r - hole) < 0.01f) return Opaque(Hex(0xE2EAE6));
            if (r < hole) return Clear();
            int spoke = (int)Math.Floor(a * 28f);
            float reach = hole + 0.06f + 0.3f * Rand(Wrap(spoke, 28), 0, 173u);
            float wobble = (Value(Mathf.Clamp01(r), a, 4, 28, 174u) - 0.5f) * 0.4f;
            float across = Mathf.Abs(a * 28f - spoke - 0.5f - wobble) * (2f * (float)Math.PI * r / 28f);
            if (Rand(Wrap(spoke, 28), 1, 175u) > 0.35f && r < reach && across < 0.0035f) return Opaque(Hex(0xD6E0DC));
            float ringR = hole + 0.14f;
            if (Mathf.Abs(r - ringR) < 0.003f && Value(a, 0.5f, 40, 1, 176u) > 0.45f) return Opaque(Hex(0xD6E0DC));
            return Clear();
        }

        // Drill scars round the dial: five bores with bright swarf rings and swirl scratches.
        static Texel Drill(float u, float v)
        {
            float best = 9f;
            for (int i = 0; i < 5; i++)
            {
                float cx = 0.5f + 0.22f * (float)Math.Cos(i * 1.3 + 0.4), cy = 0.5f + 0.22f * (float)Math.Sin(i * 1.3 + 0.4);
                float d = (float)Math.Sqrt((u - cx) * (u - cx) + (v - cy) * (v - cy));
                if (d < 0.04f) return Opaque(Hex(0x161616));
                if (d < 0.06f) return Opaque(Hex(0xB9BCC0) * (0.85f + 0.15f * Value(u, v, 80, 80, 181u)));
                best = Mathf.Min(best, d);
            }

            if (best < 0.13f)
            {
                float swirl = (float)Math.Sin(best * 260f + Math.Atan2(v - 0.5f, u - 0.5f) * 3f);
                if (swirl > 0.86f && Value(u, v, 50, 50, 182u) > 0.4f) return Opaque(Hex(0xA8ABAF));
            }

            return Clear();
        }

        // ---- Noise ----

        static Texel T(Vector3 c, float h, float metal, float smooth, float ao) =>
            new Texel { r = c.x, g = c.y, b = c.z, a = 1f, h = h, metal = metal, smooth = smooth, ao = ao };

        static Texel Opaque(Vector3 c) => new Texel { r = c.x, g = c.y, b = c.z, a = 1f, h = 0.5f, smooth = 0.5f, ao = 1f };

        static Texel Clear() => new Texel { r = 0.5f, g = 0.5f, b = 0.5f, a = 0f, h = 0.5f, smooth = 0.5f, ao = 1f };

        static float Radius(float u, float v) => (float)Math.Sqrt((u - 0.5f) * (u - 0.5f) + (v - 0.5f) * (v - 0.5f));

        static Vector3 Hex(int rgb) => new Vector3(((rgb >> 16) & 255) / 255f, ((rgb >> 8) & 255) / 255f, (rgb & 255) / 255f);

        static byte B(float f)
        {
            int i = (int)Math.Round(f * 255f);
            return (byte)(i < 0 ? 0 : i > 255 ? 255 : i);
        }

        static uint Hash(int x, int y, uint seed)
        {
            unchecked
            {
                uint h = seed * 0x9E3779B1u ^ (uint)x * 0x85EBCA77u ^ (uint)y * 0xC2B2AE3Du;
                h ^= h >> 15;
                h *= 0x2C1B3C6Du;
                h ^= h >> 12;
                h *= 0x297A2D39u;
                h ^= h >> 15;
                return h;
            }
        }

        static float Rand(int x, int y, uint seed) => (Hash(x, y, seed) >> 8) * (1f / 16777216f);

        static int Wrap(int i, int n)
        {
            int r = i % n;
            return r < 0 ? r + n : r;
        }

        static float Lerp(float a, float b, float t) => a + (b - a) * t;

        static float Value(float u, float v, int nu, int nv, uint seed)
        {
            float x = u * nu, y = v * nv;
            int x0 = (int)Math.Floor(x), y0 = (int)Math.Floor(y);
            float fx = x - x0, fy = y - y0;
            fx = fx * fx * (3f - 2f * fx);
            fy = fy * fy * (3f - 2f * fy);
            int xa = Wrap(x0, nu), xb = Wrap(x0 + 1, nu), ya = Wrap(y0, nv), yb = Wrap(y0 + 1, nv);
            return Lerp(Lerp(Rand(xa, ya, seed), Rand(xb, ya, seed), fx), Lerp(Rand(xa, yb, seed), Rand(xb, yb, seed), fx), fy);
        }

        static float Fbm(float u, float v, int nu, int nv, int octaves, uint seed)
        {
            float sum = 0f, amp = 0.5f, norm = 0f;
            for (int i = 0; i < octaves; i++)
            {
                sum += amp * Value(u, v, nu << i, nv << i, seed + (uint)i * 101u);
                norm += amp;
                amp *= 0.5f;
            }

            return sum / norm;
        }

        // Periodic Worley noise on an n x n grid: distances in cell units, and the nearest cell.
        static void Cells(float u, float v, int n, uint seed, out float f1, out float f2, out int cellX, out int cellY)
        {
            float x = u * n, y = v * n;
            int cx = (int)Math.Floor(x), cy = (int)Math.Floor(y);
            f1 = f2 = 9f;
            cellX = cellY = 0;
            for (int dy = -1; dy <= 1; dy++)
            for (int dx = -1; dx <= 1; dx++)
            {
                int gx = cx + dx, gy = cy + dy, wx = Wrap(gx, n), wy = Wrap(gy, n);
                float px = gx + Rand(wx, wy, seed), py = gy + Rand(wx, wy, seed + 1u);
                float d = (float)Math.Sqrt((px - x) * (px - x) + (py - y) * (py - y));
                if (d < f1) { f2 = f1; f1 = d; cellX = wx; cellY = wy; }
                else if (d < f2) f2 = d;
            }
        }
    }

    // Import settings for everything TextureBake writes (ART_BIBLE 7: BC7 colour, BC5 normal; the packed MS mask is BC7
    // because it carries metallic, occlusion and smoothness).
    sealed class GeneratedTextureImporter : AssetPostprocessor
    {
        public override uint GetVersion() => 1;

        void OnPreprocessTexture()
        {
            if (!assetPath.StartsWith(TextureBake.Folder + "/", StringComparison.Ordinal)) return;
            var importer = (TextureImporter)assetImporter;
            string file = System.IO.Path.GetFileNameWithoutExtension(assetPath);
            bool normal = file.EndsWith("_N", StringComparison.Ordinal);
            bool mask = file.EndsWith("_MS", StringComparison.Ordinal);
            bool decal = file.StartsWith("TG_Damage_", StringComparison.Ordinal);
            bool printed = file.StartsWith("TG_Note_", StringComparison.Ordinal) || file.StartsWith("TG_Sign_", StringComparison.Ordinal);

            importer.textureType = normal ? TextureImporterType.NormalMap : TextureImporterType.Default;
            importer.sRGBTexture = !normal && !mask;
            importer.alphaSource = decal || mask ? TextureImporterAlphaSource.FromInput : TextureImporterAlphaSource.None;
            importer.alphaIsTransparency = decal;
            importer.mipmapEnabled = true;
            importer.wrapMode = decal || printed ? TextureWrapMode.Clamp : TextureWrapMode.Repeat;
            importer.filterMode = FilterMode.Trilinear;
            importer.anisoLevel = 4;
            importer.isReadable = false;
            importer.maxTextureSize = 1024;
            importer.textureCompression = TextureImporterCompression.Compressed;

            TextureImporterPlatformSettings standalone = importer.GetPlatformTextureSettings("Standalone");
            standalone.overridden = true;
            standalone.maxTextureSize = 1024;
            standalone.format = normal ? TextureImporterFormat.BC5 : TextureImporterFormat.BC7;
            standalone.compressionQuality = 0;   // fast: placeholder maps, and the builder must stay quick
            importer.SetPlatformTextureSettings(standalone);
        }
    }
}