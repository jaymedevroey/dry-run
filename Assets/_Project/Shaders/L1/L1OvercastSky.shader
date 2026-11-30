// Dry Run L1 overcast sky: a skybox for the L1 exterior (L1ArtImport makes a day and a night material). A zenith to
// horizon gradient under a cloud deck of value-noise fbm on a plane above the camera, thicker towards the horizon where
// it melts into the haze colour (the fog colour, so the far geometry and the sky meet). No textures, no sun disc.
Shader "DryRun/L1 Overcast Sky"
{
    Properties
    {
        _Zenith("Zenith", Color) = (0.45, 0.47, 0.5, 1)
        _Horizon("Horizon haze", Color) = (0.68, 0.68, 0.67, 1)
        _Ground("Below the horizon", Color) = (0.3, 0.3, 0.31, 1)
        _CloudLight("Cloud light", Color) = (0.72, 0.72, 0.72, 1)
        _CloudDark("Cloud dark", Color) = (0.42, 0.43, 0.46, 1)
        _Cover("Cloud cover", Range(0, 1)) = 0.75
        _Scale("Cloud scale", Float) = 1.6
        _Glow("Glow towards the horizon (night: town glow)", Color) = (0, 0, 0, 1)
        _Exposure("Exposure", Float) = 1
    }

    SubShader
    {
        Tags { "Queue" = "Background" "RenderType" = "Background" "PreviewType" = "Skybox" }
        Cull Off ZWrite Off

        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"

            half4 _Zenith, _Horizon, _Ground, _CloudLight, _CloudDark, _Glow;
            half _Cover, _Scale, _Exposure;

            struct appdata { float4 vertex : POSITION; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct v2f { float4 pos : SV_POSITION; float3 dir : TEXCOORD0; UNITY_VERTEX_OUTPUT_STEREO };

            v2f vert(appdata v)
            {
                v2f o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                o.pos = UnityObjectToClipPos(v.vertex);
                o.dir = v.vertex.xyz;
                return o;
            }

            float hash(float2 p)
            {
                p = frac(p * float2(123.34, 456.21));
                p += dot(p, p + 45.32);
                return frac(p.x * p.y);
            }

            float noise(float2 p)
            {
                float2 i = floor(p), f = frac(p);
                f = f * f * (3.0 - 2.0 * f);
                return lerp(lerp(hash(i), hash(i + float2(1, 0)), f.x), lerp(hash(i + float2(0, 1)), hash(i + float2(1, 1)), f.x), f.y);
            }

            float fbm(float2 p)
            {
                float s = 0, a = 0.5;
                for (int k = 0; k < 4; k++) { s += noise(p) * a; p = p * 2.03 + 17.1; a *= 0.45; }
                return s / 0.9;
            }

            half4 frag(v2f i) : SV_Target
            {
                float3 d = normalize(i.dir);
                float e = d.y;
                // high even overcast: zenith to a brighter horizon band, a soft deck of large gentle variation over it
                half3 sky = lerp(_Horizon.rgb, _Zenith.rgb, smoothstep(0.02, 0.6, e));
                if (e > 0.0)
                {
                    float2 uv = d.xz / (e + 0.25) * _Scale * 0.35;
                    float c = fbm(uv);                                   // large scale, 0..1 around 0.5
                    float fine = fbm(uv * 2.7 + 5.0);
                    float v = (c - 0.5) * 0.9 + (fine - 0.5) * 0.25;
                    half3 cloud = lerp(_CloudDark.rgb, _CloudLight.rgb, saturate(0.5 + v));
                    sky = lerp(sky, cloud, _Cover * smoothstep(0.03, 0.35, e) * 0.85);
                    sky += (_Horizon.rgb - _Zenith.rgb) * 0.12 * (1.0 - smoothstep(0.0, 0.18, e));   // the brighter band low down
                }
                else sky = lerp(_Horizon.rgb, _Ground.rgb, smoothstep(0.0, 0.08, -e));
                sky += _Glow.rgb * exp(-abs(e) * 9.0);
                return half4(sky * _Exposure, 1);
            }
            ENDCG
        }
    }
    Fallback Off
}
