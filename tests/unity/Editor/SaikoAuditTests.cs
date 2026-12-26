// Tests de SaikoAvatarAudit en mode batch. Lancés par tests/run_unity_tests.py dans un projet jetable.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using SaikoVRChatCreator;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

public static class SaikoAuditTests
{
    static readonly List<string> failures = new List<string>();
    static int count;

    static void Check(bool ok, string label)
    {
        count++;
        Debug.Log((ok ? "SAIKO OK " : "SAIKO ECHEC ") + label);
        if (!ok) failures.Add(label);
    }

    public static void Run()
    {
        try
        {
            bool sdk = SaikoAvatarAudit.FindType("VRC.SDK3.Avatars.Components.VRCAvatarDescriptor") != null;
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene);
            Clean(sdk);
            Broken();
            if (sdk) Descriptor();
        }
        catch (Exception e) { Debug.LogException(e); failures.Add(e.Message); }
        Debug.Log("SAIKO BILAN " + (count - failures.Count) + "/" + count);
        EditorApplication.Exit(failures.Count == 0 && count > 0 ? 0 : 1);
    }

    static GameObject Mannequin()
    {
        const string path = "Assets/mannequin.fbx";
        var importer = (ModelImporter)AssetImporter.GetAtPath(path);
        if (importer.animationType != ModelImporterAnimationType.Human || !importer.isReadable)
        {
            importer.animationType = ModelImporterAnimationType.Human;
            importer.avatarSetup = ModelImporterAvatarSetup.CreateFromThisModel;
            importer.isReadable = true;
            importer.SaveAndReimport();
        }
        return (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(path));
    }

    static void Clean(bool sdk)
    {
        var go = Mannequin();
        var animator = go.GetComponent<Animator>();
        Check(animator != null && animator.avatar != null && animator.avatar.isValid && animator.avatar.isHuman, "le FBX du mannequin donne un Avatar Humanoid valide");
        var scene = go.scene;
        EditorSceneManager.SaveScene(scene, "Assets/essai.unity");
        string before = File.ReadAllText("Assets/essai.unity"), state = Snapshot(go);
        var r = SaikoAvatarAudit.Run(go);
        Check(!scene.isDirty, "l'audit ne marque pas la scène comme modifiée");
        Check(state == Snapshot(go), "l'audit laisse les composants identiques");
        EditorSceneManager.SaveScene(scene);
        Check(before == File.ReadAllText("Assets/essai.unity"), "la scène enregistrée est identique après l'audit");
        var errors = r.alertes.Where(a => a.niveau == "erreur" && a.code != "DESCRIPTEUR_ABSENT").ToList();
        Check(errors.Count == 0, "aucune erreur sur le mannequin propre " + string.Join(" / ", errors.Select(e => e.code + " " + e.message)));
        Check(!r.Has("TAILLE_INHABITUELLE"), "l'échelle FBX est correcte");
        Check(r.sdk == (sdk ? "détecté" : "absent") && r.Has(sdk ? "DESCRIPTEUR_ABSENT" : "SDK_ABSENT"), "présence du SDK gérée : " + r.sdk);
        Check(r.mesures.First(m => m.nom == "Triangles").valeur > 1000, "triangles comptés");
        Check(r.ToMarkdown().Contains("# Audit Unity"), "rapport Markdown produit");
        File.WriteAllText("audit-mannequin.md", r.ToMarkdown());
        UnityEngine.Object.DestroyImmediate(go);
    }

    static string Snapshot(GameObject go)
    {
        return string.Join("\n", go.GetComponentsInChildren<Component>(true).Select(c => EditorJsonUtility.ToJson(c)));
    }

    static void Broken()
    {
        var empty = new GameObject("Vide");
        var r = SaikoAvatarAudit.Run(empty);
        Check(r.Has("ANIMATOR_ABSENT") && r.Has("AUCUN_RENDERER"), "objet vide signalé");
        var cube = GameObject.CreatePrimitive(PrimitiveType.Cube);
        cube.transform.SetParent(empty.transform);
        cube.transform.localScale = Vector3.one * 0.1f;
        cube.GetComponent<MeshRenderer>().sharedMaterials = new Material[] { null };
        r = SaikoAvatarAudit.Run(empty);
        Check(r.Has("MATERIAU_MANQUANT"), "matériau manquant signalé");
        Check(r.Has("TAILLE_INHABITUELLE"), "échelle anormale signalée");
        cube.GetComponent<MeshRenderer>().sharedMaterial = new Material(Shader.Find("Hidden/InternalErrorShader"));
        Check(SaikoAvatarAudit.Run(empty).Has("SHADER_ROSE"), "shader rose signalé");
        cube.GetComponent<MeshRenderer>().sharedMaterial = new Material(Shader.Find("Standard"));
        Check(SaikoAvatarAudit.Run(empty).Has("SHADERS_NON_MOBILES"), "shader refusé sur Android signalé");
        // Référence cassée : l'asset ciblé est supprimé après l'assignation.
        AssetDatabase.CreateAsset(new Material(Shader.Find("Standard")), "Assets/jetable.mat");
        cube.GetComponent<MeshRenderer>().sharedMaterial = AssetDatabase.LoadAssetAtPath<Material>("Assets/jetable.mat");
        AssetDatabase.DeleteAsset("Assets/jetable.mat");
        Check(SaikoAvatarAudit.Run(empty).Has("REFERENCE_MANQUANTE"), "référence vers un asset supprimé signalée");
        cube.GetComponent<MeshFilter>().sharedMesh = null;
        Check(SaikoAvatarAudit.Run(empty).Has("MAILLAGE_MANQUANT"), "maillage manquant signalé");
        UnityEngine.Object.DestroyImmediate(empty);
        bool threw = false;
        try { SaikoAvatarAudit.Run(null); } catch (ArgumentNullException) { threw = true; }
        Check(threw, "cible nulle refusée proprement");
    }

    static void Set(object o, string field, object value) { o.GetType().GetField(field).SetValue(o, value); }

    static void Descriptor()
    {
        // Champs remplis par réflexion pour que ce fichier compile avec ou sans doublure.
        var go = Mannequin();
        var d = go.AddComponent(SaikoAvatarAudit.FindType("VRC.SDK3.Avatars.Components.VRCAvatarDescriptor"));
        var lip = d.GetType().GetField("lipSync");
        lip.SetValue(d, Enum.Parse(lip.FieldType, "VisemeBlendShape"));
        Set(d, "customExpressions", true);
        var r = SaikoAvatarAudit.Run(go);
        Check(r.Has("POINT_DE_VUE") && r.Has("VISEMES_SANS_MAILLAGE") && r.Has("MENU_ABSENT") && r.Has("PARAMETRES_ABSENTS"), "descripteur incomplet signalé (doublure)");
        var pt = SaikoAvatarAudit.FindType("VRC.SDK3.Avatars.ScriptableObjects.VRCExpressionParameters");
        var mt = SaikoAvatarAudit.FindType("VRC.SDK3.Avatars.ScriptableObjects.VRCExpressionsMenu");
        var pars = ScriptableObject.CreateInstance(pt);
        EditorJsonUtility.FromJsonOverwrite("{\"MonoBehaviour\":{\"parameters\":[" + string.Join(",", Enumerable.Range(0, 33).Select(i => "{\"name\":\"P" + i + "\",\"valueType\":0,\"networkSynced\":true}")) + "]}}", pars);
        var menu = ScriptableObject.CreateInstance(mt);
        EditorJsonUtility.FromJsonOverwrite("{\"MonoBehaviour\":{\"controls\":[{\"name\":\"Sweat\",\"type\":102,\"parameter\":{\"name\":\"sweat\"}},{\"name\":\"Plus\",\"type\":103,\"parameter\":{\"name\":\"\"}}]}}", menu);
        Set(d, "expressionParameters", pars);
        Set(d, "expressionsMenu", menu);
        r = SaikoAvatarAudit.Run(go);
        Check(r.Has("PARAMETRES_TROP_LOURDS"), "budget de 256 bits dépassé signalé (doublure)");
        Check(r.Has("PARAMETRE_INCONNU") && r.Has("SOUS_MENU_ABSENT"), "menu incohérent signalé (doublure)");
        var hips = go.GetComponentsInChildren<Transform>().First(t => t.name == "Hips");
        hips.gameObject.AddComponent(SaikoAvatarAudit.FindType("VRC.SDK3.Dynamics.PhysBone.Components.VRCPhysBone"));
        Check(SaikoAvatarAudit.Run(go).Has("PHYSBONE_SUR_OS_HUMANOIDE"), "PhysBone sur Hips signalé (doublure)");
        UnityEngine.Object.DestroyImmediate(go);
    }
}
