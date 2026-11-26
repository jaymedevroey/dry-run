// M6.04 beam cone (ART_BIBLE 5.2, 8: the SG_BeamCone role, written as HLSL): an additive, unlit cone along a camera
// beam or a torch. Brightest along the axis and near the source, fading to the rim and to the far end.
// SRP Batcher compatible: the only per-material property sits in UnityPerMaterial, every cone shares the one material
// asset (Lighting/Generated/M_BeamCone.mat), and each cone's own colour (its light's colour and strength, BeamCone)
// rides in its mesh's vertex colours, so no per-cone material instance or property block is needed.
Shader "DryRun/BeamCone"
{
    Properties
    {
        _BaseColor ("Colour", Color) = (1, 1, 1, 1)
    }

    SubShader
    {
        Tags { "RenderType" = "Transparent" "Queue" = "Transparent" "RenderPipeline" = "UniversalPipeline" "IgnoreProjector" = "True" }

        Pass
        {
            Name "BeamCone"
            Tags { "LightMode" = "UniversalForward" }
            Blend One One
            ZWrite Off
            Cull Off

            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            CBUFFER_START(UnityPerMaterial)
                half4 _BaseColor;
            CBUFFER_END

            struct Attributes
            {
                float4 positionOS : POSITION;
                float3 normalOS : NORMAL;
                float2 uv : TEXCOORD0;
                half4 color : COLOR;
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 normalWS : TEXCOORD0;
                float3 viewWS : TEXCOORD1;
                float along : TEXCOORD2;
                half4 color : COLOR;
            };

            Varyings Vert(Attributes input)
            {
                Varyings output;
                VertexPositionInputs position = GetVertexPositionInputs(input.positionOS.xyz);
                output.positionCS = position.positionCS;
                output.normalWS = TransformObjectToWorldNormal(input.normalOS);
                output.viewWS = GetWorldSpaceViewDir(position.positionWS);
                output.along = input.uv.y;
                output.color = input.color;
                return output;
            }

            half4 Frag(Varyings input) : SV_Target
            {
                float3 normal = normalize(input.normalWS);
                float3 view = normalize(input.viewWS);
                half facing = saturate(abs(dot(normal, view)));
                half fall = saturate(1.0 - input.along);
                half glow = facing * facing * fall * fall;
                return half4(_BaseColor.rgb * input.color.rgb * glow, 0.0);
            }
            ENDHLSL
        }
    }
}