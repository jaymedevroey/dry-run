using UnityEngine;
using UnityEngine.AI;

namespace DryRun.Level
{
    public sealed class NavMeshHolder : MonoBehaviour
    {
        public NavMeshData data;
        NavMeshDataInstance instance;

        void OnEnable()
        {
            if (data != null) instance = NavMesh.AddNavMeshData(data);
        }

        void OnDisable() => instance.Remove();
    }
}
