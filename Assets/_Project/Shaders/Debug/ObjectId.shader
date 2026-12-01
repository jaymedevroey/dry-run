// Measuring tool of the L1 render harness (ObjectIdBuffer): every renderer drawn in one flat colour that encodes its
// index, so each pixel of a captured frame can be named after the object and material under it. Never on a game
// material.
Shader "Hidden/DryRun/Object Id"
{
    Properties
    {
        _IdColor("Id", Color) = (0, 0, 0, 1)
    }
    SubShader
    {
        Tags { "RenderType" = "Opaque" }
        Pass
        {
            Cull Off
            ZWrite On
            ZTest LEqual
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"

            float4 _IdColor;

            struct v2f
            {
                float4 pos : SV_POSITION;
                float depth : TEXCOORD0;
            };

            v2f vert(float4 vertex : POSITION)
            {
                v2f o;
                o.pos = UnityObjectToClipPos(vertex);
                o.depth = -UnityObjectToViewPos(vertex.xyz).z;
                return o;
            }

            // rgb: the id; a: the distance along the view axis (metres), for reprojection between frames
            float4 frag(v2f i) : SV_Target
            {
                return float4(_IdColor.rgb, i.depth);
            }
            ENDCG
        }
    }
}
