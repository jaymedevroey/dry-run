// Dry Run L1 window interior: a fake room behind a window of a building the player never enters (interior mapping).
// L1ArtImport puts one quad per window just behind its glass; the quad shows a room box seen through the window with
// parallax (walls, floor, ceiling, a back wall with a doorway), a counter or table and a shelf as silhouettes, a
// ceiling lamp whose light falls off with depth, and per window a blind or curtains. No textures, no lights: emissive,
// fogged. Per vertex: uv0 0..1 over the window (x right, y up), uv1 its width and height in metres, uv2 (seed, lit 0/1,
// kind 0 house 1 shop 2 cafe, sill height above the room's floor). The material carries the state (day or night).
Shader "DryRun/L1 Window Interior"
{
    Properties
    {
        _Depth("Room depth (m)", Float) = 4
        _WallColor("Wall", Color) = (0.55, 0.48, 0.4, 1)
        _FloorColor("Floor", Color) = (0.28, 0.2, 0.14, 1)
        _CeilingColor("Ceiling", Color) = (0.62, 0.58, 0.52, 1)
        _LampColor("Lamp light", Color) = (1, 0.72, 0.42, 1)
        _LampIntensity("Lamp intensity (lit rooms)", Float) = 1.2
        _LitChance("Chance a room is lit when not marked lit", Range(0, 1)) = 0.3
        _Ambient("Light from outside (enters at the window)", Color) = (0.03, 0.035, 0.05, 1)
        _BlindColor("Blind cloth", Color) = (0.5, 0.42, 0.33, 1)
        _Exposure("Exposure", Float) = 1
    }

    SubShader
    {
        Tags { "RenderType" = "Opaque" "Queue" = "Geometry" "RenderPipeline" = "UniversalPipeline" }

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

        CBUFFER_START(UnityPerMaterial)
        float _Depth;
        half4 _WallColor, _FloorColor, _CeilingColor, _LampColor, _Ambient, _BlindColor;
        half _LampIntensity, _LitChance, _Exposure;
        CBUFFER_END
        ENDHLSL

        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode" = "UniversalForward" }
            Cull Back

            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_fog
            #pragma multi_compile_instancing

            struct Attributes
            {
                float4 positionOS : POSITION;
                float3 normalOS : NORMAL;
                float4 tangentOS : TANGENT;
                float2 uv : TEXCOORD0;
                float2 size : TEXCOORD1;
                float4 info : TEXCOORD2;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                float3 normalWS : TEXCOORD1;
                float3 tangentWS : TEXCOORD2;
                float2 uv : TEXCOORD3;
                float2 size : TEXCOORD4;
                float4 info : TEXCOORD5;
                float fog : TEXCOORD6;
                UNITY_VERTEX_OUTPUT_STEREO
            };

            Varyings vert(Attributes v)
            {
                Varyings o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                VertexPositionInputs p = GetVertexPositionInputs(v.positionOS.xyz);
                o.positionCS = p.positionCS;
                o.positionWS = p.positionWS;
                o.normalWS = TransformObjectToWorldNormal(v.normalOS);
                o.tangentWS = TransformObjectToWorldDir(v.tangentOS.xyz);
                o.uv = v.uv;
                o.size = v.size;
                o.info = v.info;
                o.fog = ComputeFogFactor(p.positionCS.z);
                return o;
            }

            float Hash(float x) { return frac(sin(x * 91.3458) * 47453.5453); }

            // ray (origin o, direction d) against an axis box: entry distance, or -1
            float Box(float3 o, float3 d, float3 lo, float3 hi)
            {
                float3 inv = 1.0 / d;
                float3 t0 = (lo - o) * inv, t1 = (hi - o) * inv;
                float3 tn = min(t0, t1), tf = max(t0, t1);
                float a = max(max(tn.x, tn.y), tn.z), b = min(min(tf.x, tf.y), tf.z);
                return (b > max(a, 0.0)) ? max(a, 0.0) : -1.0;
            }

            half4 frag(Varyings i) : SV_Target
            {
                float3 n = normalize(i.normalWS);
                float3 r = normalize(i.tangentWS - n * dot(i.tangentWS, n));
                float3 u = cross(n, r);
                float3 v = normalize(i.positionWS - GetCameraPositionWS());
                float3 d = float3(dot(v, r), dot(v, u), -dot(v, n));
                d = sign(d) * max(abs(d), 1e-4);

                float seed = i.info.x;
                float kind = i.info.z;
                float sill = i.info.w;
                float W = i.size.x, H = i.size.y;
                float D = _Depth * (kind > 0.5 ? 1.35 : 1.0) * lerp(0.8, 1.2, Hash(seed + 3.1));
                float roomH = kind > 0.5 ? max(H + sill + 0.35, 3.0) : max(H + sill + 0.45, 2.6);
                float mx = 0.6 + 0.8 * Hash(seed + 7.7);
                float3 lo = float3(-mx, -sill, 0.0), hi = float3(W + mx, roomH - sill, D);
                float3 o = float3(i.uv.x * W, i.uv.y * H, 0.0);

                // the room's walls, floor and ceiling
                float3 tf = ((d > 0 ? hi : lo) - o) / d;
                float t = min(min(tf.x, tf.y), tf.z);
                float3 h = o + d * t;
                bool lit = i.info.y > 0.5 || Hash(seed + 1.3) < _LitChance;
                half tint = (half)lerp(0.8, 1.15, Hash(seed + 5.9));
                half3 albedo;
                if (t == tf.y) albedo = d.y < 0 ? _FloorColor.rgb : _CeilingColor.rgb;
                else if (t == tf.z)
                {
                    albedo = _WallColor.rgb * tint;
                    // a doorway in the back wall, dark, and a picture beside it
                    float dx = lerp(0.2, 0.8, Hash(seed + 9.2)) * (hi.x - lo.x) + lo.x;
                    if (abs(h.x - dx) < 0.45 && h.y < -sill + 2.05) albedo *= 0.18;
                    float px = dx + (Hash(seed + 2.2) > 0.5 ? 1.2 : -1.2);
                    if (abs(h.x - px) < 0.3 && abs(h.y - (-sill + 1.55)) < 0.22) albedo = half3(0.22, 0.2, 0.18);
                }
                else albedo = _WallColor.rgb * tint * 0.85;

                // furniture: a counter, table or sideboard across the room, and a shelf on the back wall
                float tableH = kind > 1.5 ? 0.75 : 0.95;
                float3 bLo = float3(lerp(0.0, 0.3, Hash(seed + 4.4)) * W, -sill, D * 0.45);
                float3 bHi = float3(bLo.x + W * lerp(0.4, 0.7, Hash(seed + 6.6)), -sill + tableH, D * 0.45 + (kind > 1.5 ? 0.7 : 0.55));
                float tb = Box(o, d, bLo, bHi);
                if (tb >= 0.0 && tb < t) { t = tb; h = o + d * t; albedo = h.y > -sill + tableH - 0.02 ? _WallColor.rgb * 0.7 : half3(0.09, 0.07, 0.06); }
                float3 sLo = float3(lo.x + 0.3, -sill + 1.1, D - 0.35), sHi = float3(lo.x + 0.3 + (hi.x - lo.x) * 0.35, -sill + 1.9, D);
                float ts = Box(o, d, sLo, sHi);
                if (kind > 0.5 && ts >= 0.0 && ts < t) { t = ts; h = o + d * t; albedo = half3(0.16, 0.12, 0.1); }

                // light: a ceiling lamp over the room's middle (falls off with distance), and the street's light at the window
                float3 lamp = float3((lo.x + hi.x) * 0.5, hi.y - 0.35, D * 0.5);
                float dl = distance(h, lamp);
                half lampLight = lit ? (half)(_LampIntensity / (1.0 + dl * dl * 0.35)) * (half)lerp(0.7, 1.3, Hash(seed + 8.8)) * (kind > 0.5 ? 2.2h : 1.0h) : 0;
                half window = (half)(1.0 / (1.0 + h.z * h.z * 0.6));
                half3 col = albedo * (_LampColor.rgb * lampLight + _Ambient.rgb * (0.35 + window));

                // a blind (lowered part way) or curtains at the sides, at the glass
                float b = Hash(seed + 11.1);
                float blind = kind > 0.5 ? (b < 0.5 ? 0.12 : 0.0) : (b < 0.25 ? 0.0 : b < 0.5 ? 0.35 : b < 0.75 ? 0.6 : 0.95);
                bool curtains = kind < 0.5 && Hash(seed + 12.7) < 0.5;
                // slats or folds, faded to their mean where a period comes under about two pixels (walk 2: the 83 mm
                // slats stepped in and out of the pixels of a window 45 m off and the pane flashed); the derivatives
                // are taken here, outside the branch
                float folds = i.uv.x * W * 40.0 / 6.2832, slats = i.uv.y * H * 12.0;
                half fadeF = (half)saturate(fwidth(folds) * 2.0 - 0.5), fadeS = (half)saturate(fwidth(slats) * 2.0 - 0.5);
                if (i.uv.y > 1.0 - blind || (curtains && (i.uv.x < 0.14 || i.uv.x > 0.86)))
                {
                    half glow = lit ? (half)(_LampIntensity * 0.22) : 0;
                    col = _BlindColor.rgb * (_LampColor.rgb * glow + _Ambient.rgb * 1.2);
                    col *= curtains && blind == 0 ? (half)(0.8 + 0.2 * sin(folds * 6.2832) * (1.0h - fadeF)) : (half)(0.85 + 0.15 * lerp(step(0.5, frac(slats)), 0.5, fadeS));
                }

                col *= _Exposure;
                col = MixFog(col, i.fog);
                return half4(col, 1);
            }
            ENDHLSL
        }

        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode" = "DepthOnly" }
            ZWrite On
            ColorMask R

            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            float4 vert(float4 positionOS : POSITION) : SV_POSITION { return TransformObjectToHClip(positionOS.xyz); }
            half frag() : SV_Target { return 0; }
            ENDHLSL
        }

        Pass
        {
            Name "DepthNormals"
            Tags { "LightMode" = "DepthNormals" }
            ZWrite On

            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            struct A { float4 positionOS : POSITION; float3 normalOS : NORMAL; };
            struct V { float4 positionCS : SV_POSITION; float3 normalWS : TEXCOORD0; };
            V vert(A a) { V o; o.positionCS = TransformObjectToHClip(a.positionOS.xyz); o.normalWS = TransformObjectToWorldNormal(a.normalOS); return o; }
            half4 frag(V i) : SV_Target { return half4(normalize(i.normalWS), 0); }
            ENDHLSL
        }
    }
    Fallback Off
}
