// Dry Run L1 weathered lit shader. Generated from URP 17.4 Shaders/LitInput.hlsl by Tools/shaders/make_l1_shader.py:
// URP Lit with the L1 weathering, wetness, puddles, slope-projected slates and world tint variation.
// Regenerate it, do not edit it by hand.
#ifndef UNIVERSAL_LIT_INPUT_INCLUDED
#define UNIVERSAL_LIT_INPUT_INCLUDED

#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
#include "Packages/com.unity.render-pipelines.core/ShaderLibrary/CommonMaterial.hlsl"
#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/SurfaceInput.hlsl"
#include "Packages/com.unity.render-pipelines.core/ShaderLibrary/ParallaxMapping.hlsl"
#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DBuffer.hlsl"
#include "Packages/com.unity.render-pipelines.core/ShaderLibrary/DebugMipmapStreamingMacros.hlsl"

#if defined(_DETAIL_MULX2) || defined(_DETAIL_SCALED)
#define _DETAIL
#endif

// NOTE: Do not ifdef the properties here as SRP batcher can not handle different layouts.
CBUFFER_START(UnityPerMaterial)
float4 _BaseMap_ST;
float4 _BaseMap_TexelSize;
float4 _DetailAlbedoMap_ST;
half4 _BaseColor;
half4 _SpecColor;
half4 _EmissionColor;
half _Cutoff;
half _Smoothness;
half _Metallic;
half _BumpScale;
half _Parallax;
half _OcclusionStrength;
half _ClearCoatMask;
half _ClearCoatSmoothness;
half _DetailAlbedoMapScale;
half _DetailNormalMapScale;
half _Surface;
half4 _WeatherColorR;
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
UNITY_TEXTURE_STREAMING_DEBUG_VARS;
CBUFFER_END

// NOTE: Do not ifdef the properties for dots instancing, but ifdef the actual usage.
// Otherwise you might break CPU-side as property constant-buffer offsets change per variant.
// NOTE: Dots instancing is orthogonal to the constant buffer above.
#ifdef UNITY_DOTS_INSTANCING_ENABLED

UNITY_DOTS_INSTANCING_START(MaterialPropertyMetadata)
    UNITY_DOTS_INSTANCED_PROP(float4, _BaseColor)
    UNITY_DOTS_INSTANCED_PROP(float4, _SpecColor)
    UNITY_DOTS_INSTANCED_PROP(float4, _EmissionColor)
    UNITY_DOTS_INSTANCED_PROP(float , _Cutoff)
    UNITY_DOTS_INSTANCED_PROP(float , _Smoothness)
    UNITY_DOTS_INSTANCED_PROP(float , _Metallic)
    UNITY_DOTS_INSTANCED_PROP(float , _BumpScale)
    UNITY_DOTS_INSTANCED_PROP(float , _Parallax)
    UNITY_DOTS_INSTANCED_PROP(float , _OcclusionStrength)
    UNITY_DOTS_INSTANCED_PROP(float , _ClearCoatMask)
    UNITY_DOTS_INSTANCED_PROP(float , _ClearCoatSmoothness)
    UNITY_DOTS_INSTANCED_PROP(float , _DetailAlbedoMapScale)
    UNITY_DOTS_INSTANCED_PROP(float , _DetailNormalMapScale)
    UNITY_DOTS_INSTANCED_PROP(float , _Surface)
UNITY_DOTS_INSTANCING_END(MaterialPropertyMetadata)

// Here, we want to avoid overriding a property like e.g. _BaseColor with something like this:
// #define _BaseColor UNITY_ACCESS_DOTS_INSTANCED_PROP_WITH_DEFAULT(float4, _BaseColor0)
//
// It would be simpler, but it can cause the compiler to regenerate the property loading code for each use of _BaseColor.
//
// To avoid this, the property loads are cached in some static values at the beginning of the shader.
// The properties such as _BaseColor are then overridden so that it expand directly to the static value like this:
// #define _BaseColor unity_DOTS_Sampled_BaseColor
//
// This simple fix happened to improve GPU performances by ~10% on Meta Quest 2 with URP on some scenes.
static float4 unity_DOTS_Sampled_BaseColor;
static float4 unity_DOTS_Sampled_SpecColor;
static float4 unity_DOTS_Sampled_EmissionColor;
static float  unity_DOTS_Sampled_Cutoff;
static float  unity_DOTS_Sampled_Smoothness;
static float  unity_DOTS_Sampled_Metallic;
static float  unity_DOTS_Sampled_BumpScale;
static float  unity_DOTS_Sampled_Parallax;
static float  unity_DOTS_Sampled_OcclusionStrength;
static float  unity_DOTS_Sampled_ClearCoatMask;
static float  unity_DOTS_Sampled_ClearCoatSmoothness;
static float  unity_DOTS_Sampled_DetailAlbedoMapScale;
static float  unity_DOTS_Sampled_DetailNormalMapScale;
static float  unity_DOTS_Sampled_Surface;

void SetupDOTSLitMaterialPropertyCaches()
{
    unity_DOTS_Sampled_BaseColor            = UNITY_ACCESS_DOTS_INSTANCED_PROP_WITH_DEFAULT(float4, _BaseColor);
    unity_DOTS_Sampled_SpecColor            = UNITY_ACCESS_DOTS_INSTANCED_PROP_WITH_DEFAULT(float4, _SpecColor);
    unity_DOTS_Sampled_EmissionColor        = UNITY_ACCESS_DOTS_INSTANCED_PROP_WITH_DEFAULT(float4, _EmissionColor);
    unity_DOTS_Sampled_Cutoff               = UNITY_ACCESS_DOTS_INSTANCED_PROP_WITH_DEFAULT(float , _Cutoff);
    unity_DOTS_Sampled_Smoothness           = UNITY_ACCESS_DOTS_INSTANCED_PROP_WITH_DEFAULT(float , _Smoothness);
    unity_DOTS_Sampled_Metallic             = UNITY_ACCESS_DOTS_INSTANCED_PROP_WITH_DEFAULT(float , _Metallic);
    unity_DOTS_Sampled_BumpScale            = UNITY_ACCESS_DOTS_INSTANCED_PROP_WITH_DEFAULT(float , _BumpScale);
    unity_DOTS_Sampled_Parallax             = UNITY_ACCESS_DOTS_INSTANCED_PROP_WITH_DEFAULT(float , _Parallax);
    unity_DOTS_Sampled_OcclusionStrength    = UNITY_ACCESS_DOTS_INSTANCED_PROP_WITH_DEFAULT(float , _OcclusionStrength);
    unity_DOTS_Sampled_ClearCoatMask        = UNITY_ACCESS_DOTS_INSTANCED_PROP_WITH_DEFAULT(float , _ClearCoatMask);
    unity_DOTS_Sampled_ClearCoatSmoothness  = UNITY_ACCESS_DOTS_INSTANCED_PROP_WITH_DEFAULT(float , _ClearCoatSmoothness);
    unity_DOTS_Sampled_DetailAlbedoMapScale = UNITY_ACCESS_DOTS_INSTANCED_PROP_WITH_DEFAULT(float , _DetailAlbedoMapScale);
    unity_DOTS_Sampled_DetailNormalMapScale = UNITY_ACCESS_DOTS_INSTANCED_PROP_WITH_DEFAULT(float , _DetailNormalMapScale);
    unity_DOTS_Sampled_Surface              = UNITY_ACCESS_DOTS_INSTANCED_PROP_WITH_DEFAULT(float , _Surface);
}

#undef UNITY_SETUP_DOTS_MATERIAL_PROPERTY_CACHES
#define UNITY_SETUP_DOTS_MATERIAL_PROPERTY_CACHES() SetupDOTSLitMaterialPropertyCaches()

#define _BaseColor              unity_DOTS_Sampled_BaseColor
#define _SpecColor              unity_DOTS_Sampled_SpecColor
#define _EmissionColor          unity_DOTS_Sampled_EmissionColor
#define _Cutoff                 unity_DOTS_Sampled_Cutoff
#define _Smoothness             unity_DOTS_Sampled_Smoothness
#define _Metallic               unity_DOTS_Sampled_Metallic
#define _BumpScale              unity_DOTS_Sampled_BumpScale
#define _Parallax               unity_DOTS_Sampled_Parallax
#define _OcclusionStrength      unity_DOTS_Sampled_OcclusionStrength
#define _ClearCoatMask          unity_DOTS_Sampled_ClearCoatMask
#define _ClearCoatSmoothness    unity_DOTS_Sampled_ClearCoatSmoothness
#define _DetailAlbedoMapScale   unity_DOTS_Sampled_DetailAlbedoMapScale
#define _DetailNormalMapScale   unity_DOTS_Sampled_DetailNormalMapScale
#define _Surface                unity_DOTS_Sampled_Surface

#endif

TEXTURE2D(_ParallaxMap);        SAMPLER(sampler_ParallaxMap);
TEXTURE2D(_OcclusionMap);       SAMPLER(sampler_OcclusionMap);
TEXTURE2D(_DetailMask);         SAMPLER(sampler_DetailMask);
TEXTURE2D(_DetailAlbedoMap);    SAMPLER(sampler_DetailAlbedoMap);
TEXTURE2D(_DetailNormalMap);    SAMPLER(sampler_DetailNormalMap);
TEXTURE2D(_MetallicGlossMap);   SAMPLER(sampler_MetallicGlossMap);
TEXTURE2D(_SpecGlossMap);       SAMPLER(sampler_SpecGlossMap);
TEXTURE2D(_ClearCoatMap);       SAMPLER(sampler_ClearCoatMap);

#ifdef _SPECULAR_SETUP
    #define SAMPLE_METALLICSPECULAR(uv) SAMPLE_TEXTURE2D(_SpecGlossMap, sampler_SpecGlossMap, uv)
#else
    #define SAMPLE_METALLICSPECULAR(uv) SAMPLE_TEXTURE2D(_MetallicGlossMap, sampler_MetallicGlossMap, uv)
#endif

half4 SampleMetallicSpecGloss(float2 uv, half albedoAlpha)
{
    half4 specGloss;

#ifdef _METALLICSPECGLOSSMAP
    specGloss = half4(SAMPLE_METALLICSPECULAR(uv));
    #ifdef _SMOOTHNESS_TEXTURE_ALBEDO_CHANNEL_A
        specGloss.a = albedoAlpha * _Smoothness;
    #else
        specGloss.a *= _Smoothness;
    #endif
#else // _METALLICSPECGLOSSMAP
    #if _SPECULAR_SETUP
        specGloss.rgb = _SpecColor.rgb;
    #else
        specGloss.rgb = _Metallic.rrr;
    #endif

    #ifdef _SMOOTHNESS_TEXTURE_ALBEDO_CHANNEL_A
        specGloss.a = albedoAlpha * _Smoothness;
    #else
        specGloss.a = _Smoothness;
    #endif
#endif

    return specGloss;
}

half SampleOcclusion(float2 uv)
{
    #ifdef _OCCLUSIONMAP
        half occ = SAMPLE_TEXTURE2D(_OcclusionMap, sampler_OcclusionMap, uv).g;
        return LerpWhiteTo(occ, _OcclusionStrength);
    #else
        return half(1.0);
    #endif
}


// Returns clear coat parameters
// .x/.r == mask
// .y/.g == smoothness
half2 SampleClearCoat(float2 uv)
{
#if defined(_CLEARCOAT) || defined(_CLEARCOATMAP)
    half2 clearCoatMaskSmoothness = half2(_ClearCoatMask, _ClearCoatSmoothness);

#if defined(_CLEARCOATMAP)
    clearCoatMaskSmoothness *= SAMPLE_TEXTURE2D(_ClearCoatMap, sampler_ClearCoatMap, uv).rg;
#endif

    return clearCoatMaskSmoothness;
#else
    return half2(0.0, 1.0);
#endif  // _CLEARCOAT
}

void ApplyPerPixelDisplacement(half3 viewDirTS, inout float2 uv)
{
#if defined(_PARALLAXMAP)
    uv += ParallaxMapping(TEXTURE2D_ARGS(_ParallaxMap, sampler_ParallaxMap), viewDirTS, _Parallax, uv);
#endif
}

// Used for scaling detail albedo. Main features:
// - Depending if detailAlbedo brightens or darkens, scale magnifies effect.
// - No effect is applied if detailAlbedo is 0.5.
half3 ScaleDetailAlbedo(half3 detailAlbedo, half scale)
{
    // detailAlbedo = detailAlbedo * 2.0h - 1.0h;
    // detailAlbedo *= _DetailAlbedoMapScale;
    // detailAlbedo = detailAlbedo * 0.5h + 0.5h;
    // return detailAlbedo * 2.0f;

    // A bit more optimized
    return half(2.0) * detailAlbedo * scale - scale + half(1.0);
}

half3 ApplyDetailAlbedo(float2 detailUv, half3 albedo, half detailMask)
{
#if defined(_DETAIL)
    half3 detailAlbedo = SAMPLE_TEXTURE2D(_DetailAlbedoMap, sampler_DetailAlbedoMap, detailUv).rgb;

    // In order to have same performance as builtin, we do scaling only if scale is not 1.0 (Scaled version has 6 additional instructions)
#if defined(_DETAIL_SCALED)
    detailAlbedo = ScaleDetailAlbedo(detailAlbedo, _DetailAlbedoMapScale);
#else
    detailAlbedo = half(2.0) * detailAlbedo;
#endif

    return albedo * LerpWhiteTo(detailAlbedo, detailMask);
#else
    return albedo;
#endif
}

half3 ApplyDetailNormal(float2 detailUv, half3 normalTS, half detailMask)
{
#if defined(_DETAIL)
#if BUMP_SCALE_NOT_SUPPORTED
    half3 detailNormalTS = UnpackNormal(SAMPLE_TEXTURE2D(_DetailNormalMap, sampler_DetailNormalMap, detailUv));
#else
    half3 detailNormalTS = UnpackNormalScale(SAMPLE_TEXTURE2D(_DetailNormalMap, sampler_DetailNormalMap, detailUv), _DetailNormalMapScale);
#endif

    // With UNITY_NO_DXT5nm unpacked vector is not normalized for BlendNormalRNM
    // For visual consistancy we going to do in all cases
    detailNormalTS = normalize(detailNormalTS);

    return lerp(normalTS, BlendNormalRNM(normalTS, detailNormalTS), detailMask); // todo: detailMask should lerp the angle of the quaternion rotation, not the normals
#else
    return normalTS;
#endif
}

inline void InitializeStandardLitSurfaceData(float2 uv, out SurfaceData outSurfaceData)
{
    half4 albedoAlpha = SampleAlbedoAlpha(uv, TEXTURE2D_ARGS(_BaseMap, sampler_BaseMap));
    outSurfaceData.alpha = Alpha(albedoAlpha.a, _BaseColor, _Cutoff);

    half4 specGloss = SampleMetallicSpecGloss(uv, albedoAlpha.a);
    outSurfaceData.albedo = albedoAlpha.rgb * _BaseColor.rgb;
    outSurfaceData.albedo = AlphaModulate(outSurfaceData.albedo, outSurfaceData.alpha);

#if _SPECULAR_SETUP
    outSurfaceData.metallic = half(1.0);
    outSurfaceData.specular = specGloss.rgb;
#else
    outSurfaceData.metallic = specGloss.r;
    outSurfaceData.specular = half3(0.0, 0.0, 0.0);
#endif

    outSurfaceData.smoothness = specGloss.a;
    outSurfaceData.normalTS = SampleNormal(uv, TEXTURE2D_ARGS(_BumpMap, sampler_BumpMap), _BumpScale);
    outSurfaceData.occlusion = SampleOcclusion(uv);
    outSurfaceData.emission = SampleEmission(uv, _EmissionColor.rgb, TEXTURE2D_ARGS(_EmissionMap, sampler_EmissionMap));

#if defined(_CLEARCOAT) || defined(_CLEARCOATMAP)
    half2 clearCoat = SampleClearCoat(uv);
    outSurfaceData.clearCoatMask       = clearCoat.r;
    outSurfaceData.clearCoatSmoothness = clearCoat.g;
#else
    outSurfaceData.clearCoatMask       = half(0.0);
    outSurfaceData.clearCoatSmoothness = half(0.0);
#endif

#if defined(_DETAIL)
    half detailMask = SAMPLE_TEXTURE2D(_DetailMask, sampler_DetailMask, uv).a;
    float2 detailUv = uv * _DetailAlbedoMap_ST.xy + _DetailAlbedoMap_ST.zw;
    outSurfaceData.albedo = ApplyDetailAlbedo(detailUv, outSurfaceData.albedo, detailMask);
    outSurfaceData.normalTS = ApplyDetailNormal(detailUv, outSurfaceData.normalTS, detailMask);
#endif
}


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

#endif
