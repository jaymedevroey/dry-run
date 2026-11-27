# Generates Assets/_Project/Shaders/WearLit.shader and its two include files from the installed URP's Lit shader.
# python Tools/shaders/make_wear_shader.py Library/PackageCache/com.unity.render-pipelines.universal@<hash>/Shaders Assets/_Project/Shaders
import io, re, sys
src, dst = sys.argv[1], sys.argv[2]
def read(n): return io.open(src + "/" + n, encoding="utf-8").read()
def write(n, t): io.open(dst + "/" + n, "w", encoding="utf-8", newline="\n").write(t.replace("\r\n", "\n"))
HEAD = ("// Dry Run wear-aware lit shader (docs/ART_PIPELINE.md 3, batch 08). Generated from URP 17.4 %s by\n"
        "// Tools/shaders/make_wear_shader.py: URP Lit with the batch 08 'Wear' vertex colour mask applied to the surface data\n"
        "// (R chips, G hand polish, B dust, A 1 - worn through). Regenerate it, do not edit it by hand.\n")
# Input: URP LitInput plus the wear properties in the same UnityPerMaterial buffer, and the wear function.
t = read("LitInput.hlsl")
wear_props = """half4 _WearChipColor;
half4 _WearDustColor;
half _WearChipWeight;
half _WearChipMetallic;
half _WearChipSmoothness;
half _WearPolish;
half _WearDust;
half _WearScale;
"""
t = t.replace("half _Surface;\n", "half _Surface;\n" + wear_props, 1)
assert "_WearChipColor" in t
wear_fn = r"""
// ---- Batch 08 wear ----
// Blender writes the 'Wear' byte colour in sRGB (colors_type SRGB on a BYTE_COLOR attribute set in linear), so the mask
// is decoded to the values the builder's wear functions returned. The chip and dust patterns are value noise on the
// part's object coordinates in metres, as the review renders' noise nodes are (scale 420 and 900 per metre).
float WearHash(float3 p)
{
    p = frac(p * 0.3183099 + 0.1);
    p *= 17.0;
    return frac(p.x * p.y * p.z * (p.x + p.y + p.z));
}

float WearValue(float3 p)
{
    float3 i = floor(p);
    float3 f = frac(p);
    f = f * f * (3.0 - 2.0 * f);
    return lerp(lerp(lerp(WearHash(i), WearHash(i + float3(1, 0, 0)), f.x),
                     lerp(WearHash(i + float3(0, 1, 0)), WearHash(i + float3(1, 1, 0)), f.x), f.y),
                lerp(lerp(WearHash(i + float3(0, 0, 1)), WearHash(i + float3(1, 0, 1)), f.x),
                     lerp(WearHash(i + float3(0, 1, 1)), WearHash(i + float3(1, 1, 1)), f.x), f.y), f.z);
}

float WearNoise(float3 p)
{
    return (WearValue(p) * 0.5333 + WearValue(p * 2.03 + 7.1) * 0.2667 + WearValue(p * 4.01 + 3.3) * 0.1333 + WearValue(p * 8.05 + 1.7) * 0.0667);
}

// Chips gather on arrises (the review renders find them with a bevel node): the edge term is the surface's curvature,
// the change of the interpolated normal per metre across the pixel quad, 0 on flats and 1 from a 2.5 mm radius down.
half WearEdge(float3 positionOS, float3 normalWS)
{
    float bend = length(fwidth(normalWS));
    float step = max(length(fwidth(positionOS)), 1e-6);
    return saturate(bend / step / 400.0);
}

void ApplyWear(half4 vertexColour, float3 positionOS, float3 normalWS, inout SurfaceData surface)
{
    half3 c = vertexColour.rgb;
    half3 mask = c * (c * (c * 0.305306011h + 0.682171111h) + 0.012522878h);
    half through = saturate(1.0h - vertexColour.a);
    float coarse = WearNoise(positionOS * _WearScale);
    float fine = WearNoise(positionOS * _WearScale * 2.14 + 17.0);
    half zone = mask.r * (0.3h + 0.7h * WearEdge(positionOS, normalWS));
    half chips = saturate((coarse + zone * 0.85 - 0.96) / 0.06);
    chips = max(chips, saturate(through * 1.6 - (1.0 - fine) * 0.6));
    half w = chips * _WearChipWeight;
    surface.albedo = lerp(surface.albedo, _WearChipColor.rgb, w);
    surface.metallic = lerp(surface.metallic, _WearChipMetallic, w);
    surface.smoothness = lerp(surface.smoothness, _WearChipSmoothness, w);
    surface.smoothness = saturate(surface.smoothness + mask.g * _WearPolish);
    half dust = saturate(mask.b * saturate((fine - 0.35) / 0.3)) * _WearDust;
    surface.albedo = lerp(surface.albedo, _WearDustColor.rgb, dust);
    surface.smoothness = lerp(surface.smoothness, 0.08h, dust);
}

#endif // UNIVERSAL_INPUT_SURFACE_PBR_INCLUDED
"""
# LitInput ends with the closing #endif of its include guard: put the wear function before it.
idx = t.rstrip().rfind("#endif")
t = t[:idx] + wear_fn.replace("#endif // UNIVERSAL_INPUT_SURFACE_PBR_INCLUDED\n", "") + "\n#endif\n"
write("WearLitInput.hlsl", (HEAD % "Shaders/LitInput.hlsl") + t)
# Forward pass: the vertex colour and the object position to the fragment, the wear on the surface data.
f = read("LitForwardPass.hlsl")
f = f.replace("UNIVERSAL_FORWARD_LIT_PASS_INCLUDED", "DRYRUN_WEAR_FORWARD_LIT_PASS_INCLUDED")
f = f.replace("    float2 dynamicLightmapUV  : TEXCOORD2;\n    UNITY_VERTEX_INPUT_INSTANCE_ID\n};",
              "    float2 dynamicLightmapUV  : TEXCOORD2;\n    half4 color               : COLOR;\n    UNITY_VERTEX_INPUT_INSTANCE_ID\n};", 1)
f = f.replace("    float4 positionCS               : SV_POSITION;\n    UNITY_VERTEX_INPUT_INSTANCE_ID\n    UNITY_VERTEX_OUTPUT_STEREO\n};",
              "    half4 wearColour                : COLOR;\n    float3 wearPositionOS           : TEXCOORD11;\n\n    float4 positionCS               : SV_POSITION;\n    UNITY_VERTEX_INPUT_INSTANCE_ID\n    UNITY_VERTEX_OUTPUT_STEREO\n};", 1)
f = f.replace("    output.positionCS = vertexInput.positionCS;\n\n    return output;",
              "    output.wearColour = input.color;\n    output.wearPositionOS = input.positionOS.xyz;\n    output.positionCS = vertexInput.positionCS;\n\n    return output;", 1)
f = f.replace("    InitializeStandardLitSurfaceData(input.uv, surfaceData);\n",
              "    InitializeStandardLitSurfaceData(input.uv, surfaceData);\n    ApplyWear(input.wearColour, input.wearPositionOS, input.normalWS, surfaceData);\n", 1)
for k in ("half4 color               : COLOR", "wearColour                : COLOR", "output.wearColour", "ApplyWear("):
    assert k in f, k
write("WearLitForwardPass.hlsl", (HEAD % "Shaders/LitForwardPass.hlsl") + f)
# The shader: URP Lit with the wear properties, the two files above, no GBuffer pass (a forward-only material draws in
# the forward pass on a deferred renderer too, so the wear holds on every path), and no Lit inspector.
s = read("Lit.shader")
s = s.replace('Shader "Universal Render Pipeline/Lit"', 'Shader "DryRun/Wear Lit"', 1)
s = s.replace("        [ToggleUI] _ReceiveShadows", """        // Batch 08 wear (MaterialLibrary sets them per class)
        _WearChipColor("Wear chip colour", Color) = (0.5, 0.5, 0.5, 1)
        _WearChipWeight("Wear chip weight", Range(0, 1)) = 1
        _WearChipMetallic("Wear chip metallic", Range(0, 1)) = 0
        _WearChipSmoothness("Wear chip smoothness", Range(0, 1)) = 0.5
        _WearPolish("Wear polish", Range(0, 1)) = 0.28
        _WearDustColor("Wear dust colour", Color) = (0.49, 0.47, 0.43, 1)
        _WearDust("Wear dust", Range(0, 1)) = 1
        _WearScale("Wear noise per metre", Float) = 420

        [ToggleUI] _ReceiveShadows""", 1)
s = s.replace('#include "Packages/com.unity.render-pipelines.universal/Shaders/LitInput.hlsl"', '#include "WearLitInput.hlsl"')
s = s.replace('#include "Packages/com.unity.render-pipelines.universal/Shaders/LitForwardPass.hlsl"', '#include "WearLitForwardPass.hlsl"')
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
s = s.replace("#pragma target 2.0", "#pragma target 3.5")
assert "GBuffer" not in s and "WearLitInput.hlsl" in s and "Packages/com.unity.render-pipelines.universal/Shaders/LitInput.hlsl" not in s
write("WearLit.shader", (HEAD % "Shaders/Lit.shader") + s)
print("ok")