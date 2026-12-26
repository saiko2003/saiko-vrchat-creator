// Audit d'avatar en lecture seule pour l'éditeur Unity (2022.3).
// Installation : copier ce fichier dans Assets/Editor/ du projet. Menu : Tools > Saiko > Auditer l'avatar.
// L'outil fonctionne sans le SDK VRChat : il le détecte par réflexion. Il ne modifie, ne construit et
// n'envoie rien. Il n'écrit un rapport que dans le fichier choisi par la personne.
// Seuils : https://creators.vrchat.com/avatars/avatar-performance-ranking-system/ relevés le 2026-12-26.
#if UNITY_EDITOR
using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using UnityEditor;
using UnityEngine;

namespace SaikoVRChatCreator
{
    public enum Level { Erreur, Avertissement, Info }

    [Serializable]
    public class Alert
    {
        public string niveau, code, objet, message, correction;
    }

    [Serializable]
    public class Measure
    {
        public string nom;
        public int valeur;
        public string pc, android;
    }

    [Serializable]
    public class AuditReport
    {
        public string outil = "SaikoAvatarAudit", unity, avatar, sdk;
        public List<Alert> alertes = new List<Alert>();
        public List<Measure> mesures = new List<Measure>();

        public void Add(Level level, string code, string obj, string message, string fix)
        {
            alertes.Add(new Alert { niveau = level.ToString().ToLowerInvariant(), code = code, objet = obj, message = message, correction = fix });
        }

        public bool Has(string code) { return alertes.Any(a => a.code == code); }

        static string Cell(string s) { return (s ?? "").Replace("&", "&amp;").Replace("<", "&lt;").Replace("|", "\\|").Replace("\n", " "); }

        public string ToMarkdown()
        {
            var b = new StringBuilder();
            b.Append("# Audit Unity : ").Append(Cell(avatar)).Append("\n\nUnity ").Append(unity).Append(". SDK VRChat Avatars : ").Append(sdk).Append(".\n\n");
            b.Append("Estimation locale. Le panneau Builder du SDK VRChat fait foi.\n\n| Mesure | Valeur | PC | Android/Quest |\n| --- | --- | --- | --- |\n");
            foreach (var m in mesures) b.Append("| ").Append(m.nom).Append(" | ").Append(m.valeur).Append(" | ").Append(m.pc).Append(" | ").Append(m.android).Append(" |\n");
            b.Append("\n| Niveau | Objet | Constat | Correction proposée |\n| --- | --- | --- | --- |\n");
            foreach (var a in alertes)
                b.Append("| ").Append(a.niveau).Append(" | ").Append(Cell(a.objet)).Append(" | ").Append(Cell(a.message)).Append(" `").Append(a.code).Append("` | ").Append(Cell(a.correction)).Append(" |\n");
            return b.ToString();
        }
    }

    public static class SaikoAvatarAudit
    {
        static readonly string[] Ranks = { "Excellent", "Good", "Medium", "Poor" };
        // Ordre : Excellent, Good, Medium, Poor. Doit rester identique à assets/limits.json (vérifié par les tests).
        static readonly Dictionary<string, int[][]> Limits = new Dictionary<string, int[][]>
        {
            { "triangles", new[] { new[] { 32000, 70000, 70000, 70000 }, new[] { 7500, 10000, 15000, 20000 } } },
            { "skinned_meshes", new[] { new[] { 1, 2, 8, 16 }, new[] { 1, 1, 2, 2 } } },
            { "basic_meshes", new[] { new[] { 4, 8, 16, 24 }, new[] { 1, 1, 2, 2 } } },
            { "material_slots", new[] { new[] { 4, 8, 16, 32 }, new[] { 1, 1, 2, 4 } } },
            { "bones", new[] { new[] { 75, 150, 256, 400 }, new[] { 75, 90, 150, 150 } } },
            { "physbone_components", new[] { new[] { 4, 8, 16, 32 }, new[] { 0, 4, 6, 8 } } },
            { "physbone_colliders", new[] { new[] { 4, 8, 16, 32 }, new[] { 0, 4, 8, 16 } } },
        };

        static readonly HumanBodyBones[] Required =
        {
            HumanBodyBones.Hips, HumanBodyBones.Spine, HumanBodyBones.Chest, HumanBodyBones.Neck, HumanBodyBones.Head,
            HumanBodyBones.LeftShoulder, HumanBodyBones.RightShoulder, HumanBodyBones.LeftUpperArm, HumanBodyBones.RightUpperArm,
            HumanBodyBones.LeftLowerArm, HumanBodyBones.RightLowerArm, HumanBodyBones.LeftHand, HumanBodyBones.RightHand,
            HumanBodyBones.LeftUpperLeg, HumanBodyBones.RightUpperLeg, HumanBodyBones.LeftLowerLeg, HumanBodyBones.RightLowerLeg,
            HumanBodyBones.LeftFoot, HumanBodyBones.RightFoot
        };

        public static Type FindType(string fullName)
        {
            return AppDomain.CurrentDomain.GetAssemblies().Select(a => a.GetType(fullName, false)).FirstOrDefault(t => t != null);
        }

        static string Rank(string key, int platform, int value)
        {
            var max = Limits[key][platform];
            for (int i = 0; i < 4; i++) if (value <= max[i]) return Ranks[i];
            return "Very Poor";
        }

        static string PathOf(Transform t, Transform root)
        {
            var parts = new List<string>();
            for (var c = t; c != null; c = c.parent) { parts.Insert(0, c.name); if (c == root) break; }
            return string.Join("/", parts);
        }

        /// <summary>Analyse un avatar sans le modifier.</summary>
        public static AuditReport Run(GameObject root)
        {
            if (root == null) throw new ArgumentNullException("root");
            var sdk = FindType("VRC.SDK3.Avatars.Components.VRCAvatarDescriptor");
            var r = new AuditReport { unity = Application.unityVersion, avatar = root.name, sdk = sdk == null ? "absent" : "détecté" };
            if (Application.unityVersion != "2022.3.22f1")
                r.Add(Level.Info, "VERSION_UNITY", root.name, "Unity " + Application.unityVersion + ", alors que VRChat indique 2022.3.22f1.", "Ouvrir le projet avec la version proposée par VCC.");
            var animator = CheckRig(r, root);
            CheckReferences(r, root);
            CheckRenderers(r, root);
            CheckPhysBones(r, root, animator);
            if (sdk == null)
                r.Add(Level.Info, "SDK_ABSENT", root.name, "SDK Avatars non installé : descripteur, menus et paramètres non contrôlés.", "Ajouter « VRChat SDK - Avatars » au projet avec VCC.");
            else CheckDescriptor(r, root, sdk, animator);
            r.alertes = r.alertes.OrderBy(a => a.niveau == "erreur" ? 0 : a.niveau == "avertissement" ? 1 : 2).ThenBy(a => a.objet, StringComparer.Ordinal).ToList();
            return r;
        }

        static Animator CheckRig(AuditReport r, GameObject root)
        {
            var animator = root.GetComponent<Animator>();
            if (animator == null)
            {
                r.Add(Level.Erreur, "ANIMATOR_ABSENT", root.name, "Aucun Animator sur l'objet racine.", "Sélectionner la racine de l'avatar, ou réimporter le FBX avec Rig > Animation Type > Humanoid.");
                return null;
            }
            if (animator.avatar == null || !animator.avatar.isValid)
            {
                r.Add(Level.Erreur, "AVATAR_INVALIDE", root.name, "L'Animator n'a pas d'Avatar valide.", "Dans le FBX : Rig > Humanoid > Configure, corriger les os en rouge, puis Apply.");
                return null;
            }
            if (!animator.avatar.isHuman)
            {
                r.Add(Level.Avertissement, "RIG_GENERIC", root.name, "Rig Generic : pas d'IK humanoïde.", "Choisir Humanoid, sauf créature volontairement non humanoïde.");
                return null;
            }
            // GetBoneTransform exige un objet actif selon le contexte : on lit plutôt la description de l'Avatar.
            var mapped = new HashSet<string>(animator.avatar.humanDescription.human.Select(h => h.humanName.Replace(" ", "")));
            var missing = Required.Where(b => !mapped.Contains(b.ToString())).Select(b => b.ToString()).ToArray();
            if (missing.Length > 0)
                r.Add(Level.Erreur, "OS_NON_ASSIGNES", root.name, "Os humanoïdes non assignés : " + string.Join(", ", missing) + ".", "Rig > Configure : assigner ces os. VRChat demande aussi Chest et Neck, facultatifs dans Unity.");
            return animator;
        }

        static void CheckReferences(AuditReport r, GameObject root)
        {
            foreach (var t in root.GetComponentsInChildren<Transform>(true))
            {
                int scripts = GameObjectUtility.GetMonoBehavioursWithMissingScriptCount(t.gameObject);
                if (scripts > 0)
                    r.Add(Level.Erreur, "SCRIPT_MANQUANT", PathOf(t, root.transform), scripts + " script(s) manquant(s).", "Installer le package attendu avec VCC, ou retirer le composant sur une copie.");
                foreach (var c in t.GetComponents<Component>())
                {
                    if (c == null || c is Transform) continue;
                    using (var so = new SerializedObject(c))
                    {
                        var p = so.GetIterator();
                        while (p.NextVisible(true))
                            if (p.propertyType == SerializedPropertyType.ObjectReference && p.objectReferenceValue == null && p.objectReferenceInstanceIDValue != 0)
                                r.Add(Level.Erreur, "REFERENCE_MANQUANTE", PathOf(t, root.transform), c.GetType().Name + "." + p.propertyPath + " pointe vers un élément supprimé.", "Réassigner la référence dans l'Inspector.");
                    }
                }
            }
        }

        static void CheckRenderers(AuditReport r, GameObject root)
        {
            int triangles = 0, slots = 0, skinned = 0, basic = 0;
            var bones = new HashSet<Transform>();
            var mobileIssues = new List<string>();
            var bounds = new Bounds();
            bool any = false;
            foreach (var rend in root.GetComponentsInChildren<Renderer>(true))
            {
                var smr = rend as SkinnedMeshRenderer;
                var filter = rend.GetComponent<MeshFilter>();
                if (smr == null && !(rend is MeshRenderer)) continue;
                string where = PathOf(rend.transform, root.transform);
                var mesh = smr != null ? smr.sharedMesh : filter != null ? filter.sharedMesh : null;
                if (mesh == null)
                {
                    r.Add(Level.Erreur, "MAILLAGE_MANQUANT", where, "Renderer sans maillage.", "Réassigner le maillage du FBX.");
                    continue;
                }
                if (smr != null)
                {
                    skinned++;
                    if (smr.bones.Any(b => b == null))
                        r.Add(Level.Erreur, "OS_SUPPRIME", where, smr.bones.Count(b => b == null) + " os référencé(s) par la peau n'existent plus.", "Restaurer l'armature depuis le FBX ou refaire la fusion du vêtement.");
                    foreach (var b in smr.bones) if (b != null) bones.Add(b);
                    CheckBlendShapes(r, mesh, where);
                }
                else basic++;
                if (!any) { bounds = rend.bounds; any = true; } else bounds.Encapsulate(rend.bounds);
                for (int i = 0; i < mesh.subMeshCount; i++) triangles += (int)(mesh.GetIndexCount(i) / 3);
                if (!mesh.isReadable)
                    r.Add(Level.Avertissement, "READ_WRITE_DESACTIVE", where, "Read/Write désactivé : VRChat classe alors l'avatar Very Poor.", "FBX > Model > cocher Read/Write, puis Apply.");
                var mats = rend.sharedMaterials;
                slots += mats.Length;
                if (mats.Length == 0) r.Add(Level.Erreur, "MATERIAU_MANQUANT", where, "Aucun matériau.", "Assigner un matériau par sous-maillage.");
                for (int i = 0; i < mats.Length; i++)
                {
                    var m = mats[i];
                    if (m == null) { r.Add(Level.Erreur, "MATERIAU_MANQUANT", where, "Slot de matériau " + i + " vide.", "Assigner un matériau."); continue; }
                    if (m.shader == null || m.shader.name == "Hidden/InternalErrorShader" || ShaderUtil.ShaderHasError(m.shader))
                    {
                        r.Add(Level.Erreur, "SHADER_ROSE", where, "Le matériau « " + m.name + " » a un shader absent ou en erreur : rendu rose.", "Installer le shader d'origine, ou choisir un shader disponible.");
                        continue;
                    }
                    if (!m.shader.name.StartsWith("VRChat/Mobile/", StringComparison.Ordinal)) mobileIssues.Add(m.name + " (" + m.shader.name + ")");
                }
            }
            if (!any) r.Add(Level.Erreur, "AUCUN_RENDERER", root.name, "Aucun maillage affichable.", "Sélectionner la racine de l'avatar.");
            if (mobileIssues.Count > 0)
                r.Add(Level.Info, "SHADERS_NON_MOBILES", root.name, "Refusés sur Android/Quest : " + string.Join(", ", mobileIssues.Distinct().Take(8)) + ".", "Pour la variante Android seulement : dupliquer ces matériaux et choisir un shader VRChat/Mobile.");
            if (any && (bounds.size.y < 0.5f || bounds.size.y > 5f))
                r.Add(Level.Avertissement, "TAILLE_INHABITUELLE", root.name, "Hauteur d'environ " + bounds.size.y.ToString("0.00", System.Globalization.CultureInfo.InvariantCulture) + " m, hors de la plage 0,5 à 5 m conseillée par VRChat.", "Vérifier l'export FBX (Apply Scalings > FBX All) et l'échelle de la racine.");
            Add(r, "triangles", "Triangles", triangles);
            Add(r, "skinned_meshes", "Skinned Meshes", skinned);
            Add(r, "basic_meshes", "Basic Meshes", basic);
            Add(r, "material_slots", "Slots de matériaux", slots);
            Add(r, "bones", "Os utilisés par les peaux", bones.Count);
        }

        static void Add(AuditReport r, string key, string label, int value)
        {
            r.mesures.Add(new Measure { nom = label, valeur = value, pc = Rank(key, 0, value), android = Rank(key, 1, value) });
        }

        static void CheckBlendShapes(AuditReport r, Mesh mesh, string where)
        {
            var names = Enumerable.Range(0, mesh.blendShapeCount).Select(i => mesh.GetBlendShapeName(i).ToLowerInvariant()).ToList();
            string[] all = { "sil", "pp", "ff", "th", "dd", "kk", "ch", "ss", "nn", "rr", "aa", "e", "ih", "oh", "ou" };
            var found = all.Where(v => names.Any(n => n.EndsWith("v_" + v, StringComparison.Ordinal))).ToArray();
            if (found.Length > 0 && found.Length < all.Length)
                r.Add(Level.Avertissement, "VISEMES_INCOMPLETS", where, "Visèmes absents : " + string.Join(", ", all.Except(found)) + ".", "Vérifier l'export des shape keys. Unity supprime les clés vides, souvent sil.");
        }

        static IEnumerable<Component> ByTypeName(GameObject root, string name)
        {
            return root.GetComponentsInChildren<Component>(true).Where(c => c != null && c.GetType().Name == name);
        }

        static void CheckPhysBones(AuditReport r, GameObject root, Animator animator)
        {
            var bones = ByTypeName(root, "VRCPhysBone").ToList();
            Add(r, "physbone_components", "Composants PhysBone", bones.Count);
            Add(r, "physbone_colliders", "PhysBone Colliders", ByTypeName(root, "VRCPhysBoneCollider").Count());
            if (bones.Count == 0) return;
            var human = new HashSet<string>();
            if (animator != null) foreach (var h in animator.avatar.humanDescription.human) human.Add(h.boneName);
            foreach (var pb in bones)
            {
                var target = (Get(pb, "rootTransform") as Transform) ?? pb.transform;
                string where = PathOf(pb.transform, root.transform);
                if (human.Contains(target.name))
                    r.Add(Level.Erreur, "PHYSBONE_SUR_OS_HUMANOIDE", where, "La racine « " + target.name + " » est un os humanoïde.", "Utiliser le premier os de la queue, de l'oreille ou de la mèche.");
                var end = Get(pb, "endpointPosition");
                if (target.childCount == 0 && end is Vector3 && (Vector3)end == Vector3.zero)
                    r.Add(Level.Avertissement, "PHYSBONE_SANS_EXTREMITE", where, "Os unique sans Endpoint Position : il ne bougera pas.", "Renseigner Endpoint Position, souvent vers +Y.");
            }
        }

        static object Get(object o, string name)
        {
            if (o == null) return null;
            const BindingFlags f = BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.FlattenHierarchy;
            var field = o.GetType().GetField(name, f);
            if (field != null) return field.GetValue(o);
            var prop = o.GetType().GetProperty(name, f);
            return prop != null && prop.CanRead && prop.GetIndexParameters().Length == 0 ? prop.GetValue(o, null) : null;
        }

        static void CheckDescriptor(AuditReport r, GameObject root, Type sdk, Animator animator)
        {
            var d = root.GetComponent(sdk);
            if (d == null)
            {
                r.Add(Level.Erreur, "DESCRIPTEUR_ABSENT", root.name, "Aucun VRC Avatar Descriptor sur la racine.", "Add Component > VRC Avatar Descriptor.");
                return;
            }
            var view = Get(d, "ViewPosition");
            if (view is Vector3 && ((Vector3)view).y < 0.05f)
                r.Add(Level.Avertissement, "POINT_DE_VUE", root.name, "View Position proche du sol.", "Avatar Descriptor > View Position > Edit : placer la sphère entre les yeux.");
            string lip = (Get(d, "lipSync") ?? "").ToString();
            if (lip == "Default") r.Add(Level.Info, "LIPSYNC_DEFAUT", root.name, "Lip Sync non configuré.", "Cliquer sur Auto Detect!, puis vérifier le mode choisi.");
            if (lip == "VisemeBlendShape")
            {
                var smr = Get(d, "VisemeSkinnedMesh") as SkinnedMeshRenderer;
                if (smr == null || smr.sharedMesh == null) r.Add(Level.Erreur, "VISEMES_SANS_MAILLAGE", root.name, "Visème Blend Shape sans Face Mesh.", "Assigner le maillage du visage.");
                else
                {
                    var names = Get(d, "VisemeBlendShapes") as string[] ?? new string[0];
                    var lost = names.Where(n => string.IsNullOrEmpty(n) || smr.sharedMesh.GetBlendShapeIndex(n) < 0).ToArray();
                    if (names.Length < 15 || lost.Length > 0)
                        r.Add(Level.Erreur, "VISEMES_PERDUS", root.name, (15 - names.Length + lost.Length) + " visème(s) sans blend shape correspondante.", "Réassigner les 15 visèmes. Contrôler que l'import FBX contient les BlendShapes.");
                }
            }
            CheckExpressions(r, root, d);
        }

        static void CheckExpressions(AuditReport r, GameObject root, Component d)
        {
            if (!(Get(d, "customExpressions") is bool custom) || !custom) return;
            var menu = Get(d, "expressionsMenu") as UnityEngine.Object;
            var parameters = Get(d, "expressionParameters") as UnityEngine.Object;
            if (menu == null) r.Add(Level.Avertissement, "MENU_ABSENT", root.name, "Expressions personnalisées sans menu.", "Assigner un Expressions Menu.");
            if (parameters == null) { r.Add(Level.Avertissement, "PARAMETRES_ABSENTS", root.name, "Expressions personnalisées sans paramètres.", "Assigner un Expression Parameters."); return; }
            var declared = new HashSet<string>();
            int bits = 0;
            foreach (var p in (Get(parameters, "parameters") as IEnumerable) ?? new object[0])
            {
                string name = Get(p, "name") as string;
                if (string.IsNullOrEmpty(name)) continue;
                declared.Add(name);
                if (Get(p, "networkSynced") is bool synced && !synced) continue;
                bits += (Get(p, "valueType") ?? "").ToString() == "Bool" ? 1 : 8;
            }
            // Le SDK récent permet de réduire le nombre de bits : son propre calcul est préféré quand il existe.
            var cost = parameters.GetType().GetMethod("CalcTotalCost", Type.EmptyTypes);
            if (cost != null && cost.Invoke(parameters, null) is int exact) bits = exact;
            if (bits > 256) r.Add(Level.Erreur, "PARAMETRES_TROP_LOURDS", root.name, bits + " bits synchronisés pour 256 disponibles.", "Passer des Int en Bool, ou décocher Synced quand l'effet est local.");
            if (menu != null) CheckMenu(r, menu, declared, new HashSet<UnityEngine.Object>());
            var controller = FxController(d);
            if (controller == null) { r.Add(Level.Info, "FX_ABSENT", root.name, "Aucun contrôleur FX assigné.", "Playable Layers > FX : assigner un Animator Controller dédié."); return; }
            var known = new HashSet<string>(controller.parameters.Select(p => p.name));
            foreach (var n in declared.Where(n => !known.Contains(n)))
                r.Add(Level.Info, "PARAMETRE_HORS_FX", root.name, "« " + n + " » n'existe pas dans le contrôleur FX.", "L'ajouter avec la même casse, sauf s'il sert à une autre couche ou à OSC.");
        }

        static UnityEditor.Animations.AnimatorController FxController(object d)
        {
            foreach (var layer in (Get(d, "baseAnimationLayers") as IEnumerable) ?? new object[0])
                if ((Get(layer, "type") ?? "").ToString() == "FX") return Get(layer, "animatorController") as UnityEditor.Animations.AnimatorController;
            return null;
        }

        static void CheckMenu(AuditReport r, UnityEngine.Object menu, HashSet<string> declared, HashSet<UnityEngine.Object> seen)
        {
            if (!seen.Add(menu)) return;
            var controls = ((Get(menu, "controls") as IEnumerable) ?? new object[0]).Cast<object>().ToList();
            if (controls.Count > 8) r.Add(Level.Erreur, "MENU_TROP_LONG", menu.name, controls.Count + " contrôles pour 8 au maximum.", "Répartir dans des sous-menus.");
            foreach (var c in controls)
            {
                string label = Get(c, "name") as string, param = Get(Get(c, "parameter"), "name") as string;
                if (!string.IsNullOrEmpty(param) && !declared.Contains(param))
                    r.Add(Level.Erreur, "PARAMETRE_INCONNU", menu.name, "Le contrôle « " + label + " » utilise « " + param + " », absent des Expression Parameters.", "Déclarer le paramètre, avec la même casse.");
                if ((Get(c, "type") ?? "").ToString() == "SubMenu")
                {
                    var sub = Get(c, "subMenu") as UnityEngine.Object;
                    if (sub == null) r.Add(Level.Erreur, "SOUS_MENU_ABSENT", menu.name, "Le contrôle « " + label + " » ouvre un sous-menu vide.", "Assigner le sous-menu.");
                    else CheckMenu(r, sub, declared, seen);
                }
            }
        }
    }

    public class SaikoAvatarAuditWindow : EditorWindow
    {
        AuditReport report;
        Vector2 scroll;

        [MenuItem("Tools/Saiko/Auditer l'avatar")]
        static void Open()
        {
            var w = GetWindow<SaikoAvatarAuditWindow>("Audit Saiko");
            w.Audit();
        }

        void Audit()
        {
            report = Selection.activeGameObject != null ? SaikoAvatarAudit.Run(Selection.activeGameObject) : null;
            Repaint();
        }

        void OnGUI()
        {
            using (new EditorGUILayout.HorizontalScope())
            {
                if (GUILayout.Button("Auditer la sélection")) Audit();
                using (new EditorGUI.DisabledScope(report == null))
                {
                    if (GUILayout.Button("Copier")) EditorGUIUtility.systemCopyBuffer = report.ToMarkdown();
                    if (GUILayout.Button("Enregistrer…"))
                    {
                        string path = EditorUtility.SaveFilePanel("Enregistrer le rapport", "", "audit-unity", "md");
                        if (!string.IsNullOrEmpty(path)) File.WriteAllText(path, report.ToMarkdown());
                    }
                }
            }
            if (report == null)
            {
                EditorGUILayout.HelpBox("Sélectionner la racine de l'avatar dans la Hierarchy, puis cliquer sur « Auditer la sélection ».", MessageType.Info);
                return;
            }
            EditorGUILayout.LabelField(report.avatar + " — SDK Avatars " + report.sdk, EditorStyles.boldLabel);
            scroll = EditorGUILayout.BeginScrollView(scroll);
            foreach (var m in report.mesures) EditorGUILayout.LabelField(m.nom + " : " + m.valeur, "PC " + m.pc + ", Android/Quest " + m.android);
            foreach (var a in report.alertes)
                EditorGUILayout.HelpBox(a.objet + "\n" + a.message + "\nCorrection : " + a.correction, a.niveau == "erreur" ? MessageType.Error : a.niveau == "avertissement" ? MessageType.Warning : MessageType.Info);
            EditorGUILayout.LabelField("Lecture seule. Estimation locale : le SDK VRChat fait foi.", EditorStyles.miniLabel);
            EditorGUILayout.EndScrollView();
        }
    }
}
#endif
