# Generates Assets/_Project/Shaders/L1/L1WeatherLit.shader and its two include files from the installed URP's Lit shader.
# python Tools/shaders/make_l1_shader.py Library/PackageCache/com.unity.render-pipelines.universal@<hash>/Shaders Assets/_Project/Shaders/L1
#
# URP Lit with the L1 art's vertex colour weathering applied to the surface data (docs/ART_PIPELINE.md 3, L1 batches 20
# to 35). Two conventions exist in the exports, chosen per material by _WeatherMode:
#   1 'Wet' (batch 25 streets, batch 32 yard ground): R wetness (0 dry, 1 standing water), G dirt or paint wear.
#   2 'Weather' (the batch 20 kit and the zones built on it): R soot and run-off, G moss and algae.
#   0 off: the vertex colour is ignored (a mesh without colours reads white in Unity, which would be full weather).
# The importer (Assets/_Project/Editor/L1ArtImport.cs) gives a mesh with a colour stream the variant of its slot.
# 'Weather' is a Blender byte colour (sRGB-encoded in the FBX): decoded here; 'Wet' is a float colour (linear): as read.
import io, re, sys
src, dst = sys.argv[1], sys.argv[2]
def read(n): return io.open(src + "/" + n, encoding="utf-8").read()
def write(n, t): io.open(dst + "/" + n, "w", encoding="utf-8", newline="\n").write(t.replace("\r\n", "\n"))
HEAD = ("// Dry Run L1 weathered lit shader. Generated from URP 17.4 %s by Tools/shaders/make_l1_shader.py:\n"
        "// URP Lit with the L1 vertex colour weathering (_WeatherMode 1 'Wet': R wet, G dirt; 2 'Weather': R soot, G moss).\n"
        "// Regenerate it, do not edit it by hand.\n")
t = read("LitInput.hlsl")
props = """half4 _WeatherColorR;
half4 _WeatherColorG;
half _WeatherMode;
half _WeatherStrengthR;
half _WeatherStrengthG;
half _WetSmoothness;
half _PuddleStrength;
"""
t = t.replace("half _Surface;\n", "half _Surface;\n" + props, 1)
assert "_WeatherColorR" in t
fn = r"""
// ---- L1 vertex colour weathering ----
void ApplyWeather(half4 vertexColour, float2 uv, inout SurfaceData surface)
{
    // Puddles from the kit mask's B channel (L1 kit texture sets: R metallic, G occlusion, B puddle and dirt, A smoothness):
    // darker and near mirror smooth where water stands. 0 on every material without a kit mask.
    if (_PuddleStrength > 0.0h)
    {
        half p = saturate(SAMPLE_TEXTURE2D(_MetallicGlossMap, sampler_MetallicGlossMap, uv).b * _PuddleStrength);
        surface.albedo *= 1.0h - 0.35h * p;
        surface.smoothness = lerp(surface.smoothness, 0.95h, p);
    }

    half r = saturate(vertexColour.r) * _WeatherStrengthR;
    half g = saturate(vertexColour.g) * _WeatherStrengthG;
    if (_WeatherMode > 1.5h)
    {
        // the 'Weather' layer is a byte colour, stored sRGB-encoded by Blender: decoded to the values the builder wrote
        half3 c = saturate(vertexColour.rgb);
        half3 lin = c * (c * (c * 0.305306011h + 0.682171111h) + 0.012522878h);
        r = lin.r * _WeatherStrengthR;
        g = lin.g * _WeatherStrengthG;
        // soot and run-off (R), then moss and algae (G), as tints over the class colour
        surface.albedo = lerp(surface.albedo, _WeatherColorR.rgb, r);
        surface.albedo = lerp(surface.albedo, _WeatherColorG.rgb, g);
        surface.smoothness = lerp(surface.smoothness, surface.smoothness * 0.7h, g);
    }
    else if (_WeatherMode > 0.5h)
    {
        // dirt (G) first, then wetness (R): darker and glossier towards standing water
        surface.albedo = lerp(surface.albedo, _WeatherColorG.rgb, g);
        surface.albedo *= 1.0h - r * _WeatherColorR.a;
        surface.smoothness = lerp(surface.smoothness, _WetSmoothness, r);
    }
}
"""
idx = t.rstrip().rfind("#endif")
t = t[:idx] + fn + "\n#endif\n"
write("L1WeatherLitInput.hlsl", (HEAD % "Shaders/LitInput.hlsl") + t)

f = read("LitForwardPass.hlsl")
f = f.replace("UNIVERSAL_FORWARD_LIT_PASS_INCLUDED", "DRYRUN_L1_FORWARD_LIT_PASS_INCLUDED")
f = f.replace("    float2 dynamicLightmapUV  : TEXCOORD2;\n    UNITY_VERTEX_INPUT_INSTANCE_ID\n};",
              "    float2 dynamicLightmapUV  : TEXCOORD2;\n    half4 color               : COLOR;\n    UNITY_VERTEX_INPUT_INSTANCE_ID\n};", 1)
f = f.replace("    float4 positionCS               : SV_POSITION;\n    UNITY_VERTEX_INPUT_INSTANCE_ID\n    UNITY_VERTEX_OUTPUT_STEREO\n};",
              "    half4 weatherColour             : COLOR;\n\n    float4 positionCS               : SV_POSITION;\n    UNITY_VERTEX_INPUT_INSTANCE_ID\n    UNITY_VERTEX_OUTPUT_STEREO\n};", 1)
f = f.replace("    output.positionCS = vertexInput.positionCS;\n\n    return output;",
              "    output.weatherColour = input.color;\n    output.positionCS = vertexInput.positionCS;\n\n    return output;", 1)
f = f.replace("    InitializeStandardLitSurfaceData(input.uv, surfaceData);\n",
              "    InitializeStandardLitSurfaceData(input.uv, surfaceData);\n    ApplyWeather(input.weatherColour, input.uv, surfaceData);\n", 1)
for k in ("half4 color               : COLOR", "weatherColour             : COLOR", "output.weatherColour", "ApplyWeather("):
    assert k in f, k
write("L1WeatherLitForwardPass.hlsl", (HEAD % "Shaders/LitForwardPass.hlsl") + f)

s = read("Lit.shader")
s = s.replace('Shader "Universal Render Pipeline/Lit"', 'Shader "DryRun/L1 Weather Lit"', 1)
s = s.replace("        [ToggleUI] _ReceiveShadows", """        // L1 vertex colour weathering (L1ArtImport sets them per slot variant)
        _WeatherMode("Weather mode (0 off, 1 wet, 2 weather)", Float) = 0
        _WeatherColorR("Weather R colour (soot; wet: a = darkening)", Color) = (0.17, 0.15, 0.13, 0.35)
        _WeatherColorG("Weather G colour (moss; wet: dirt)", Color) = (0.29, 0.3, 0.2, 1)
        _WeatherStrengthR("Weather R strength", Range(0, 1)) = 0.75
        _WeatherStrengthG("Weather G strength", Range(0, 1)) = 0.8
        _WetSmoothness("Smoothness of standing water", Range(0, 1)) = 0.9
        _PuddleStrength("Puddles from the mask's B channel", Range(0, 1)) = 0

        [ToggleUI] _ReceiveShadows""", 1)
s = s.replace('#include "Packages/com.unity.render-pipelines.universal/Shaders/LitInput.hlsl"', '#include "L1WeatherLitInput.hlsl"')
s = s.replace('#include "Packages/com.unity.render-pipelines.universal/Shaders/LitForwardPass.hlsl"', '#include "L1WeatherLitForwardPass.hlsl"')
i = s.index('Name "GBuffer"')
start = [m.start() for m in re.finditer(r"(?m)^[ \t]*Pass[ \t]*\r?\n", s[:i])][-1]
depth = 0; j = s.index("{", start)
while True:
    c = s[j]
    if c == "{": depth += 1
    elif c == "}":
        depth -= 1
        if depth == 0: break
    j += 1
s = s[:start] + s[j + 1:].lstrip("\r\n")
s = re.sub(r'\s*CustomEditor "[^"]*"', "", s)
assert "GBuffer" not in s and "L1WeatherLitInput.hlsl" in s and "Packages/com.unity.render-pipelines.universal/Shaders/LitInput.hlsl" not in s
write("L1WeatherLit.shader", (HEAD % "Shaders/Lit.shader") + s)
print("ok")
