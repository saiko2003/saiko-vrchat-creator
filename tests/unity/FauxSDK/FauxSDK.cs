// Doublure de test : reproduit seulement les noms de types et de champs lus par SaikoAvatarAudit.
// Ce n'est pas le SDK VRChat. Ne pas copier dans un projet d'avatar.
using System;
using UnityEngine;

namespace VRC.SDK3.Avatars.ScriptableObjects
{
    public class VRCExpressionParameters : ScriptableObject
    {
        public enum ValueType { Int, Float, Bool }
        [Serializable] public class Parameter { public string name; public ValueType valueType; public bool networkSynced = true; }
        public Parameter[] parameters;
    }

    public class VRCExpressionsMenu : ScriptableObject
    {
        [Serializable] public class Control
        {
            public enum ControlType { Button = 101, Toggle = 102, SubMenu = 103 }
            [Serializable] public class Parameter { public string name; }
            public string name; public ControlType type; public Parameter parameter; public VRCExpressionsMenu subMenu;
        }
        public System.Collections.Generic.List<Control> controls = new System.Collections.Generic.List<Control>();
    }
}

namespace VRC.SDK3.Avatars.Components
{
    public class VRCAvatarDescriptor : MonoBehaviour
    {
        public enum LipSyncStyle { Default, JawFlapBone, JawFlapBlendShape, VisemeBlendShape, VisemeParameterOnly }
        public enum AnimLayerType { Base, Additive = 2, Gesture, Action, FX }
        [Serializable] public struct CustomAnimLayer { public AnimLayerType type; public RuntimeAnimatorController animatorController; }
        public Vector3 ViewPosition;
        public LipSyncStyle lipSync;
        public SkinnedMeshRenderer VisemeSkinnedMesh;
        public string[] VisemeBlendShapes;
        public bool customExpressions;
        public ScriptableObjects.VRCExpressionsMenu expressionsMenu;
        public ScriptableObjects.VRCExpressionParameters expressionParameters;
        public CustomAnimLayer[] baseAnimationLayers;
    }
}

namespace VRC.SDK3.Dynamics.PhysBone.Components
{
    public class VRCPhysBone : MonoBehaviour { public Transform rootTransform; public Vector3 endpointPosition; }
    public class VRCPhysBoneCollider : MonoBehaviour { }
}
