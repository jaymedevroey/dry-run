# Generates Assets/_Project/Shaders/L1/L1WeatherLit.shader and its two include files from the installed URP's Lit shader.
# python Tools/shaders/make_l1_shader.py Library/PackageCache/com.unity.render-pipelines.universal@<hash>/Shaders Assets/_Project/Shaders/L1
#
# URP Lit for the L1 art (docs/ART_PIPELINE.md 3, L1 batches 20 to 35), surface data adjusted after URP has sampled the
# slot's kit texture set (Art/Export/Batch20_L1_Kit/Textures: albedo, normal, mask R metallic, G occlusion, B wetness,
# A smoothness):
#   Vertex colour, chosen per material by _WeatherMode:
#     1 'Wet' (batch 25 streets, batch 32 yard ground, a float colour, linear): R wetness, G dirt or paint wear.
#     2 'Weather' (the kit and the zones built on it, a byte colour stored sRGB-encoded: decoded here): R soot and grime,
#       G moss and algae. With the kit's weathering maps (_WEATHERMAPS: _GrimeMap multiplies by R, _MossMap blends in by
#       G x its coverage) or, without them, as flat tints.
#     0 off: a mesh without colours reads white in Unity, which would be full weather.
#   _Wetness: rain on the whole surface (darker, towards _WetSmoothness, more where the mask's B says porous or low).
#   _PuddleStrength: standing water where the mask's B is high: dark, mirror smooth, flat normal.
#   _SlopeProject: roof slates projected along the roof plane in world metres (courses along the eaves, v up the slope),
#     the tangent frame with them; the exported box projection stretches slates on slopes under 45 degrees.
#   _TintVariation: a low-frequency world-space brightness variation against visible repeats on big walls and grounds.
#   _Saturation: the albedo's saturation (1 as authored; under 1 towards its luminance: a set too vivid for its slot).
#   _FootGrime: splash-back and soot at the foot of walls (vertical faces, the lowest metre above the street, y 0).
#   _WaterFlow: canal water, the normal map scrolled in two layers at two angles and speeds by time (0: off).
#   _PlanarReflection: canal water mirrors the planar reflection (L1PlanarReflection: a camera mirrored about the
#     water plane renders _L1PlanarReflectionTex while the canal is in view; _L1PlanarReflectionOn 0 otherwise). Its
#     colour replaces the reflection probe's in the surface's specular environment term, on fragments within 0.12 m of
#     _L1PlanarReflectionPlane only (roof puddles and the sump share the canal's material), shifted by the ripple's slope;
#     where its alpha is 0 (nothing drawn: the sky) the probe's colour stays.
#   _CoplanarFactor, _CoplanarUnits: a polygon offset in the camera's depth passes for an applied layer (L1ArtImport).
#   Globals _L1Enclosure*: an enclosed volume (the viaduct underpass) the open-sky ambient and the probes cannot see
#     into: indirect light (ambient and reflections) and the main light (the day's veiled sun, the night's moon: both stand
#     for the sky) fade with the depth past its mouth plane; the punctual lights (its lamps) still light it.
import io, re, sys
src, dst = sys.argv[1], sys.argv[2]
def read(n): return io.open(src + "/" + n, encoding="utf-8").read()
def write(n, t): io.open(dst + "/" + n, "w", encoding="utf-8", newline="\n").write(t.replace("\r\n", "\n"))
HEAD = ("// Dry Run L1 weathered lit shader. Generated from URP 17.4 %s by Tools/shaders/make_l1_shader.py:\n"
        "// URP Lit with the L1 weathering, wetness, puddles, slope-projected slates and world tint variation.\n"
        "// Regenerate it, do not edit it by hand.\n")
t = read("LitInput.hlsl")
props = """half4 _WeatherColorR;
half4 _WeatherColorG;
half _WeatherMode;
half _WeatherStrengthR;
half _WeatherStrengthG;
half _WetSmoothness;
half _PuddleStrength;
half _Wetness;
half _GrimeScale;
half _MossScale;
half _SlopeProject;
half _SlopeTile;
half _TintVariation;
half _Saturation;
half _FootGrime;
half _WaterFlow;
half _UVSwap;
half _PlanarReflection;
"""
t = t.replace("half _Surface;\n", "half _Surface;\n" + props, 1)
assert "_WeatherColorR" in t
fn = r"""
// ---- L1 weathering ----
TEXTURE2D(_GrimeMap);       SAMPLER(sampler_GrimeMap);
TEXTURE2D(_MossMap);        SAMPLER(sampler_MossMap);
TEXTURE2D(_MossMask);       SAMPLER(sampler_MossMask);

float L1Hash(float3 p)
{
    p = frac(p * 0.3183099 + 0.1);
    p *= 17.0;
    return frac(p.x * p.y * p.z * (p.x + p.y + p.z));
}

float L1Value(float3 p)
{
    float3 i = floor(p);
    float3 f = frac(p);
    f = f * f * (3.0 - 2.0 * f);
    return lerp(lerp(lerp(L1Hash(i), L1Hash(i + float3(1, 0, 0)), f.x), lerp(L1Hash(i + float3(0, 1, 0)), L1Hash(i + float3(1, 1, 0)), f.x), f.y),
                lerp(lerp(L1Hash(i + float3(0, 0, 1)), L1Hash(i + float3(1, 0, 1)), f.x), lerp(L1Hash(i + float3(0, 1, 1)), L1Hash(i + float3(1, 1, 1)), f.x), f.y), f.z);
}

// an enclosed volume (world box, mouth plane: depth = dot(xyz, p) + w; x fade metres, y occlusion at full depth)
float4 _L1EnclosureMin;
float4 _L1EnclosureMax;
float4 _L1EnclosurePlane;
float4 _L1EnclosurePlane2;   // a second mouth (xyz 0: none); the depth is the nearer mouth's
float4 _L1EnclosureParams;

// the planar reflection of the canal (L1PlanarReflection): rendered mirrored left to right, at the main camera's view
TEXTURE2D(_L1PlanarReflectionTex);  SAMPLER(sampler_L1PlanarReflectionTex);
float _L1PlanarReflectionOn;
float _L1PlanarReflectionPlane;
float _L1PlanarDistortion;
float4 _L1PlanarReflectionRect;   // the viewport rectangle the reflection covers (x, y min; width, height)

// 0 outside the enclosure or at its mouth, 1 at full depth
half L1EnclosureDepth(float3 p)
{
    if (_L1EnclosureParams.x <= 0.0 || any(p < _L1EnclosureMin.xyz) || any(p > _L1EnclosureMax.xyz)) return 0.0h;
    float d = dot(_L1EnclosurePlane.xyz, p) + _L1EnclosurePlane.w;
    if (dot(_L1EnclosurePlane2.xyz, _L1EnclosurePlane2.xyz) > 0.0) d = min(d, dot(_L1EnclosurePlane2.xyz, p) + _L1EnclosurePlane2.w);
    return (half)saturate(d / _L1EnclosureParams.x);
}

void ApplyWeather(half4 vertexColour, float2 uv, float3 positionWS, half3 normalWS, inout SurfaceData surface)
{
    half wetMask = SAMPLE_TEXTURE2D(_MetallicGlossMap, sampler_MetallicGlossMap, uv).b;

#if defined(_NORMALMAP)
    // calm canal water: the ripple map twice in world metres, a long swell (about 9 m) drifting one way and finer cat's
    // paws (about 2.7 m) at 37 degrees to it, faster; a slow gust field (about 16 m) lets the fine layer come and go
    if (_WaterFlow > 0.0h)
    {
        float2 wp = positionWS.xz;
        float wt = _Time.y;
        float2 uvA = wp * 0.11 + float2(0.021, 0.013) * wt;
        float2 uvB = float2(wp.x * 0.8 - wp.y * 0.6, wp.x * 0.6 + wp.y * 0.8) * 0.37 + float2(-0.045, 0.024) * wt;
        half3 na = UnpackNormalScale(SAMPLE_TEXTURE2D(_BumpMap, sampler_BumpMap, uvA), 1.0h);
        half3 nb = UnpackNormalScale(SAMPLE_TEXTURE2D(_BumpMap, sampler_BumpMap, uvB), 1.0h);
        half gust = (half)(0.35 + 1.1 * L1Value(float3(wp * 0.06 + wt * 0.02, wt * 0.03)));
        half2 slope = (na.xy * 0.7h + nb.xy * 0.5h * gust) * _WaterFlow;
        surface.normalTS = normalize(half3(slope, 1.0h));
    }
#endif

    // saturation as authored (1) or towards the albedo's luminance
    half luma = dot(surface.albedo, half3(0.2126h, 0.7152h, 0.0722h));
    surface.albedo = max(half3(0, 0, 0), lerp(half3(luma, luma, luma), surface.albedo, _Saturation));

    // splash-back and soot at the foot of a wall: vertical faces, the lowest metre above the street, broken up
    if (_FootGrime > 0.0h)
    {
        float h = positionWS.y;
        half foot = (1.0h - smoothstep(0.05h, 1.1h, (half)h)) * step(-0.3, h) * saturate(1.0h - abs(normalWS.y) * 2.0h);
        foot *= lerp(0.55h, 1.0h, (half)L1Value(positionWS * 1.7 + 5.0));
        surface.albedo *= 1.0h - _FootGrime * foot;
    }

    // low-frequency variation in world space (about 7 m and 2.5 m), against the repeat of a tile on big walls and grounds
    if (_TintVariation > 0.0h)
    {
        float v = L1Value(positionWS * 0.14) * 0.65 + L1Value(positionWS * 0.4 + 11.0) * 0.35;
        surface.albedo *= 1.0h + (half)(v - 0.5) * 2.0h * _TintVariation;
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
#if defined(_WEATHERMAPS)
        half3 grime = SAMPLE_TEXTURE2D(_GrimeMap, sampler_GrimeMap, uv * _GrimeScale).rgb;
        surface.albedo *= lerp(half3(1, 1, 1), grime, r);
        half3 moss = SAMPLE_TEXTURE2D(_MossMap, sampler_MossMap, uv * _MossScale).rgb;
        half cover = saturate(g * SAMPLE_TEXTURE2D(_MossMask, sampler_MossMask, uv * _MossScale).b * 1.6h);
        surface.albedo = lerp(surface.albedo, moss, cover);
        surface.smoothness = lerp(surface.smoothness, 0.12h, cover);
#else
        surface.albedo = lerp(surface.albedo, _WeatherColorR.rgb, r);
        surface.albedo = lerp(surface.albedo, _WeatherColorG.rgb, g);
        surface.smoothness = lerp(surface.smoothness, surface.smoothness * 0.7h, g);
#endif
    }
    else if (_WeatherMode > 0.5h)
    {
        // dirt (G) first, then wetness (R): darker and glossier towards standing water
        surface.albedo = lerp(surface.albedo, _WeatherColorG.rgb, g);
        surface.albedo *= 1.0h - r * _WeatherColorR.a;
        surface.smoothness = lerp(surface.smoothness, _WetSmoothness, r);
    }

    // rain on the whole surface: darker where the mask says porous, towards the wet smoothness
    if (_Wetness > 0.0h)
    {
        half w = _Wetness * lerp(0.6h, 1.0h, wetMask);
        surface.albedo *= 1.0h - 0.22h * w;
        surface.smoothness = lerp(surface.smoothness, _WetSmoothness, w);
    }

    // standing water in the low spots (mask B high): dark, mirror smooth, flat
    if (_PuddleStrength > 0.0h)
    {
        half p = smoothstep(0.45h, 0.75h, wetMask) * _PuddleStrength;
        surface.albedo *= 1.0h - 0.45h * p;
        surface.smoothness = lerp(surface.smoothness, 0.97h, p);
        surface.normalTS = normalize(lerp(surface.normalTS, half3(0, 0, 1), p));
        surface.occlusion = lerp(surface.occlusion, 1.0h, p);
    }

    // inside an enclosure the sky ambient and the reflections fade out with depth (last: the puddles above reset the
    // occlusion, and the underpass's puddles mirrored the open sky as pale blobs in the dark by day)
    surface.occlusion *= lerp(1.0h, (half)_L1EnclosureParams.y, L1EnclosureDepth(positionWS));
}
"""
idx = t.rstrip().rfind("#endif")
t = t[:idx] + fn + "\n#endif\n"
write("L1WeatherLitInput.hlsl", (HEAD % "Shaders/LitInput.hlsl") + t)

f = read("LitForwardPass.hlsl")
f = f.replace("#define UNIVERSAL_FORWARD_LIT_PASS_INCLUDED", "#define DRYRUN_L1_FORWARD_LIT_PASS_INCLUDED\n#define REQUIRES_WORLD_SPACE_POS_INTERPOLATOR", 1)
f = f.replace("UNIVERSAL_FORWARD_LIT_PASS_INCLUDED", "DRYRUN_L1_FORWARD_LIT_PASS_INCLUDED")
f = f.replace("    float2 dynamicLightmapUV  : TEXCOORD2;\n    UNITY_VERTEX_INPUT_INSTANCE_ID\n};",
              "    float2 dynamicLightmapUV  : TEXCOORD2;\n    half4 color               : COLOR;\n    UNITY_VERTEX_INPUT_INSTANCE_ID\n};", 1)
f = f.replace("    float4 positionCS               : SV_POSITION;\n    UNITY_VERTEX_INPUT_INSTANCE_ID\n    UNITY_VERTEX_OUTPUT_STEREO\n};",
              "    half4 weatherColour             : COLOR;\n\n    float4 positionCS               : SV_POSITION;\n    UNITY_VERTEX_INPUT_INSTANCE_ID\n    UNITY_VERTEX_OUTPUT_STEREO\n};", 1)
f = f.replace("    output.positionCS = vertexInput.positionCS;\n\n    return output;",
              "    output.weatherColour = input.color;\n    output.positionCS = vertexInput.positionCS;\n\n    return output;", 1)
slope = """#if defined(REQUIRES_WORLD_SPACE_TANGENT_INTERPOLATOR)
    // slates along the roof plane: u along the eaves, v up the slope, world metres; the tangent frame follows
    if (_SlopeProject > 0.5h)
    {
        float3 sn = normalize(input.normalWS.xyz);
        if (abs(sn.y) < 0.97 && sn.y > 0.05)
        {
            float3 st = normalize(cross(float3(0, 1, 0), sn));
            float3 sb = cross(sn, st);
            input.uv = float2(dot(input.positionWS, st), dot(input.positionWS, sb)) / _SlopeTile;
            input.tangentWS = half4(st, 1.0);
        }
    }
#endif
"""
uvswap = ("    // _UVSwap: the texture's V along the mesh's U (Floor_Boards: the shell's boards run along U, the set's along V)\n"
          "    output.uv = TRANSFORM_TEX(_UVSwap > 0.5 ? input.texcoord.yx : input.texcoord, _BaseMap);\n")
assert f.count("    output.uv = TRANSFORM_TEX(input.texcoord, _BaseMap);\n") == 1
f = f.replace("    output.uv = TRANSFORM_TEX(input.texcoord, _BaseMap);\n", uvswap, 1)
f = f.replace("    InitializeStandardLitSurfaceData(input.uv, surfaceData);\n",
              slope + "    InitializeStandardLitSurfaceData(input.uv, surfaceData);\n    if (_UVSwap > 0.5h) surfaceData.normalTS.xy = surfaceData.normalTS.yx;   // the swap mirrors the tangent frame\n    ApplyWeather(input.weatherColour, input.uv, input.positionWS, normalize(input.normalWS.xyz), surfaceData);\n", 1)
enclosure = """    half4 color = UniversalFragmentPBR(inputData, surfaceData);
    // inside an enclosure the main light (it stands for the sky) fades with depth, as the ambient does
    half l1Depth = L1EnclosureDepth(inputData.positionWS);
    if (l1Depth > 0.0h)
    {
        BRDFData l1Brdf;
        InitializeBRDFData(surfaceData, l1Brdf);
        Light l1Main = GetMainLight(inputData.shadowCoord, inputData.positionWS, inputData.shadowMask);
        half3 l1Direct = LightingPhysicallyBased(l1Brdf, l1Main, inputData.normalWS, inputData.viewDirectionWS);
        color.rgb = max(half3(0, 0, 0), color.rgb - l1Direct * l1Depth * (1.0h - (half)_L1EnclosureParams.y));
    }
    // the canal mirrors its surroundings: the planar reflection takes the place of the probe's reflection in URP's
    // environment specular term (GlossyEnvironmentReflection x EnvironmentBRDFSpecular x occlusion), the ripple's
    // slope shifting it, so the viaduct and the far bank waver in the water
    if (_PlanarReflection > 0.0h && _L1PlanarReflectionOn > 0.5 && abs(inputData.positionWS.y - _L1PlanarReflectionPlane) < 0.12)
    {
        BRDFData l1Water;
        InitializeBRDFData(surfaceData, l1Water);
        half3 l1Reflect = reflect(-inputData.viewDirectionWS, inputData.normalWS);
        half l1Fresnel = Pow4(1.0h - saturate(dot(inputData.normalWS, inputData.viewDirectionWS)));
        half3 l1Probe = GlossyEnvironmentReflection(l1Reflect, inputData.positionWS, l1Water.perceptualRoughness, 1.0h, inputData.normalizedScreenSpaceUV);
        float2 l1Uv = (inputData.normalizedScreenSpaceUV + inputData.normalWS.xz * _L1PlanarDistortion - _L1PlanarReflectionRect.xy) / _L1PlanarReflectionRect.zw;
        l1Uv.x = 1.0 - l1Uv.x;
        // alpha 0 where the reflection drew nothing (it clears to transparent and draws no sky): the probe's sky there,
        // the sky the water shows wherever the reflection is off, so both agree and the sky never goes black
        half4 l1Mirror = SAMPLE_TEXTURE2D_LOD(_L1PlanarReflectionTex, sampler_L1PlanarReflectionTex, saturate(l1Uv), 0);
        half3 l1Planar = lerp(l1Probe, l1Mirror.rgb, saturate(l1Mirror.a));
        half3 l1Spec = EnvironmentBRDFSpecular(l1Water, l1Fresnel) * surfaceData.occlusion * _PlanarReflection;
        color.rgb = max(half3(0, 0, 0), color.rgb + (l1Planar - l1Probe) * l1Spec);
    }
"""
f = f.replace("    half4 color = UniversalFragmentPBR(inputData, surfaceData);\n", enclosure, 1)
for k in ("L1EnclosureDepth(inputData.positionWS)", "_L1PlanarReflectionTex", "half4 color               : COLOR", "weatherColour             : COLOR", "output.weatherColour", "ApplyWeather(", "_SlopeProject", "#define REQUIRES_WORLD_SPACE_POS_INTERPOLATOR"):
    assert k in f, k
write("L1WeatherLitForwardPass.hlsl", (HEAD % "Shaders/LitForwardPass.hlsl") + f)

s = read("Lit.shader")
s = s.replace('Shader "Universal Render Pipeline/Lit"', 'Shader "DryRun/L1 Weather Lit"', 1)
s = s.replace("        [ToggleUI] _ReceiveShadows", """        // L1 weathering (L1ArtImport sets them per slot variant)
        _WeatherMode("Weather mode (0 off, 1 wet, 2 weather)", Float) = 0
        _WeatherColorR("Weather R colour (soot; wet: a = darkening)", Color) = (0.17, 0.15, 0.13, 0.35)
        _WeatherColorG("Weather G colour (moss; wet: dirt)", Color) = (0.29, 0.3, 0.2, 1)
        _WeatherStrengthR("Weather R strength", Range(0, 1)) = 0.75
        _WeatherStrengthG("Weather G strength", Range(0, 1)) = 0.8
        _WetSmoothness("Smoothness when wet", Range(0, 1)) = 0.9
        _PuddleStrength("Puddles from the mask's B channel", Range(0, 1)) = 0
        _Wetness("Rain on the whole surface", Range(0, 1)) = 0
        _GrimeMap("Weather grime (multiply)", 2D) = "white" {}
        _GrimeScale("Grime UV scale", Float) = 1
        _MossMap("Weather moss albedo", 2D) = "white" {}
        _MossMask("Weather moss mask (B coverage)", 2D) = "black" {}
        _MossScale("Moss UV scale", Float) = 1
        _SlopeProject("Slope projection (roof slates)", Float) = 0
        _SlopeTile("Slope projection metres per tile", Float) = 2
        _UVSwap("Swap U and V (texture V along mesh U)", Float) = 0
        _TintVariation("World tint variation", Range(0, 0.5)) = 0
        _Saturation("Albedo saturation", Range(0, 1.5)) = 1
        _FootGrime("Grime at the foot of walls", Range(0, 1)) = 0
        _WaterFlow("Animated water ripple (0 off)", Float) = 0
        _PlanarReflection("Planar reflection of the canal (0 off)", Range(0, 1)) = 0
        _CoplanarFactor("Depth offset factor of an applied layer (0 off, negative: nearer)", Float) = 0
        _CoplanarUnits("Depth offset units of an applied layer", Float) = 0

        [ToggleUI] _ReceiveShadows""", 1)
s = s.replace('#include "Packages/com.unity.render-pipelines.universal/Shaders/LitInput.hlsl"', '#include "L1WeatherLitInput.hlsl"')
s = s.replace('#include "Packages/com.unity.render-pipelines.universal/Shaders/LitForwardPass.hlsl"', '#include "L1WeatherLitForwardPass.hlsl"')
# the weathering maps are a forward keyword
s = s.replace("            #pragma shader_feature_local_fragment _EMISSION\n",
              "            #pragma shader_feature_local_fragment _EMISSION\n            #pragma shader_feature_local_fragment _WEATHERMAPS\n", 1)
assert "_WEATHERMAPS" in s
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
# coplanar layers: a polygon offset that pulls an applied layer (a threshold on the floor, a trim on felt, paper on a board)
# in front of the surface it lies on, in every pass that writes or tests the camera's depth alike (ShadowCaster keeps
# its own bias); L1ArtImport.CoplanarLayers sets it per material
for name, anchor in (("ForwardLit", "Cull[_Cull]"), ("DepthOnly", "Cull[_Cull]"), ("DepthNormals", "Cull[_Cull]"), ("MotionVectors", "ColorMask RG")):
    k = s.index('Name "%s"' % name)
    a = s.index(anchor, k)
    end = s.index("\n", a) + 1
    indent = s[s.rindex("\n", 0, a) + 1:a]
    s = s[:end] + indent + "Offset [_CoplanarFactor], [_CoplanarUnits]\n" + s[end:]
assert s.count("Offset [_CoplanarFactor], [_CoplanarUnits]") == 4
assert "GBuffer" not in s and "L1WeatherLitInput.hlsl" in s and "Packages/com.unity.render-pipelines.universal/Shaders/LitInput.hlsl" not in s
write("L1WeatherLit.shader", (HEAD % "Shaders/Lit.shader") + s)
print("ok")
