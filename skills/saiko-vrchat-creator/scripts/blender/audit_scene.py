"""Audit en lecture seule d'un fichier Blender destiné à VRChat. Rapport JSON et Markdown.

Le script mesure des copies évaluées, n'enregistre jamais le .blend et compare une empreinte des données
avant et après l'audit.

Exemples
  blender -b --disable-autoexec avatar.blend --python audit_scene.py -- --out sortie/audit
  blender -b --disable-autoexec avatar.blend --python audit_scene.py -- --out sortie/audit --collection Avatar --fail-on erreur

--disable-autoexec empêche l'exécution des scripts embarqués dans un fichier reçu.
Codes de sortie : 0 rapport écrit, 2 utilisation incorrecte, 3 seuil --fail-on atteint, 4 empreinte différente.
"""
import argparse
import hashlib
import json
import os
import re
import sys

import bmesh
import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import saiko_common as sc  # noqa: E402

LEVELS = ("erreur", "avertissement", "info")
VISEMES = ["sil", "pp", "ff", "th", "dd", "kk", "ch", "ss", "nn", "rr", "aa", "e", "ih", "oh", "ou"]
# Os attendus par la documentation VRChat (rig-requirements). Chaque groupe : noms normalisés acceptés.
BONES = {
    "Hips": ["hips", "hip", "pelvis"], "Spine": ["spine"], "Chest": ["chest", "spine1", "upperchest"],
    "Neck": ["neck"], "Head": ["head"],
}
SIDED = {
    "Shoulder": ["shoulder", "clavicle"], "UpperArm": ["upperarm", "arm"], "LowerArm": ["lowerarm", "forearm", "elbow"],
    "Hand": ["hand", "wrist"], "UpperLeg": ["upperleg", "upleg", "thigh", "leg"],
    "LowerLeg": ["lowerleg", "shin", "calf", "knee", "leg"], "Foot": ["foot", "ankle"],
}


def fingerprint():
    """Empreinte des données utiles : géométrie, UV, poids, shape keys, transformations, matériaux, rig."""
    h = hashlib.sha256()

    def add(*values):
        h.update(repr(values).encode())

    for obj in sorted(bpy.data.objects, key=lambda o: o.name):
        add(obj.name, obj.type, [tuple(r) for r in obj.matrix_world], obj.parent and obj.parent.name, obj.hide_viewport,
            obj.hide_render, [(m.name, m.type, m.show_viewport) for m in obj.modifiers],
            [(g.name, g.lock_weight) for g in obj.vertex_groups], [s.material and s.material.name for s in obj.material_slots])
        if obj.type == "ARMATURE":
            add([(b.name, b.parent and b.parent.name, tuple(b.head_local), tuple(b.tail_local)) for b in obj.data.bones],
                [tuple(tuple(r) for r in b.matrix_basis) for b in obj.pose.bones], obj.data.pose_position)
    for mesh in sorted(bpy.data.meshes, key=lambda m: m.name):
        add(mesh.name, len(mesh.vertices), len(mesh.polygons))
        for items, prop, width, kind in ((mesh.vertices, "co", 3, np.float32), (mesh.loops, "vertex_index", 1, np.int32),
                                         (mesh.polygons, "material_index", 1, np.int32)):
            buf = np.empty(len(items) * width, dtype=kind)
            items.foreach_get(prop, buf)
            h.update(buf.tobytes())
        for layer in mesh.uv_layers:
            buf = np.empty(len(layer.data) * 2, dtype=np.float32)
            layer.data.foreach_get("uv", buf)
            h.update(layer.name.encode() + buf.tobytes())
        add([[(g.group, g.weight) for g in v.groups] for v in mesh.vertices])
        if mesh.shape_keys:
            for key in mesh.shape_keys.key_blocks:
                buf = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
                key.data.foreach_get("co", buf)
                h.update(repr((key.name, key.value, key.mute)).encode() + buf.tobytes())
    for coll in (bpy.data.materials, bpy.data.images, bpy.data.scenes, bpy.data.collections):
        add([(d.name, d.users) for d in coll])
    return h.hexdigest()


def file_hash(path):
    if not path or not os.path.isfile(path):
        return None
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


class Audit:
    def __init__(self):
        self.alerts, self.objects = [], []

    def add(self, level, code, obj, message, fix, false_positive=None):
        self.alerts.append({"niveau": level, "code": code, "objet": obj, "message": message,
                            "correction": fix, "faux_positif_possible": false_positive})


def check_transform(a, obj):
    scale, rot = obj.matrix_world.to_scale(), obj.matrix_world.to_euler()
    turned = max(abs(r) for r in rot) > 1e-3
    if obj.matrix_world.determinant() < 0:
        # Blender décompose un miroir en rotation de 180° : comparer les axes évite une fausse alerte.
        axes = obj.matrix_world.to_3x3().normalized()
        turned = any(abs(axes[i][j]) > 1e-3 for i in range(3) for j in range(3) if i != j)
        a.add("erreur", "ECHELLE_NEGATIVE", obj.name, "Échelle négative : les normales seront inversées à l'export.",
              "Sur une copie : Object > Apply > Scale, puis Mesh > Normals > Recalculate Outside.")
    elif max(abs(s - 1) for s in scale) > 1e-3:
        a.add("avertissement", "ECHELLE_NON_APPLIQUEE", obj.name,
              "Échelle non appliquée : " + ", ".join(f"{s:.3f}" for s in scale) + ".",
              "Sur une copie : Object > Apply > Scale (Ctrl+A).", "Sans gravité pour un objet d'aide jamais exporté.")
    if turned:
        a.add("avertissement", "ROTATION_NON_APPLIQUEE", obj.name, "Rotation non appliquée.",
              "Sur une copie : Object > Apply > Rotation (Ctrl+A).",
              "Un accessoire rigide parenté à un os peut garder sa rotation.")


def inverted_islands(bm):
    """Nombre de parties fermées et cohérentes dont le volume signé est négatif."""
    seen, count = set(), 0
    for start in bm.faces:
        if start.index in seen:
            continue
        seen.add(start.index)
        stack, volume, closed = [start], 0.0, True
        while stack:
            face = stack.pop()
            v = [loop.vert.co for loop in face.loops]
            volume += sum(v[0].dot(v[i].cross(v[i + 1])) for i in range(1, len(v) - 1))
            for edge in face.edges:
                closed &= len(edge.link_loops) == 2 and edge.link_loops[0].vert != edge.link_loops[1].vert
                for other in edge.link_faces:
                    if other.index not in seen:
                        seen.add(other.index)
                        stack.append(other)
        count += closed and volume < 0
    return count


def check_geometry(a, obj, info):
    mesh = obj.data
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)  # copie de travail : l'original n'est pas modifié
        bm.normal_update()
        if not bm.faces:
            a.add("avertissement", "MAILLAGE_VIDE", obj.name, "Aucune face.", "Exclure cet objet de l'export.")
            return
        open_edges = sum(e.is_boundary for e in bm.edges)
        complex_edges = sum(len(e.link_faces) > 2 for e in bm.edges)
        flipped = sum(len(e.link_loops) == 2 and e.link_loops[0].vert == e.link_loops[1].vert for e in bm.edges)
        loose = sum(not v.link_faces for v in bm.verts)
        # Seuil relatif : un petit objet légitime ne doit pas passer pour dégénéré.
        size = max(obj.dimensions) or 1.0
        tiny = sum(f.calc_area() < (size * 1e-6) ** 2 for f in bm.faces)
        ngons = sum(len(f.verts) > 4 for f in bm.faces)
        if flipped:
            a.add("erreur", "NORMALES_INCOHERENTES", obj.name,
                  f"{flipped} arête(s) séparent des faces orientées en sens contraire.",
                  "Edit Mode > A > Mesh > Normals > Recalculate Outside (Shift+N), puis contrôler Face Orientation.",
                  "Un ruban de Möbius ou un recto verso volontaire déclenche cette alerte.")
        inward = inverted_islands(bm)
        if inward:
            a.add("erreur", "NORMALES_INVERSEES", obj.name, f"{inward} partie(s) fermée(s) dont les faces regardent vers l'intérieur.",
                  "Edit Mode > A > Mesh > Normals > Recalculate Outside (Shift+N), puis contrôler Face Orientation.", "Volontaire pour une coque de contour (outline) inversée.")
        if open_edges:
            a.add("info", "BORDS_OUVERTS", obj.name, f"{open_edges} arête(s) de bord.",
                  "Fermer ou épaissir si l'intérieur est visible ; Unity masque les faces arrière selon le shader.",
                  "Normal pour paupières, cheveux en cartes, vêtements et cavités.")
        if complex_edges:
            a.add("avertissement", "ARETES_NON_MANIFOLD", obj.name, f"{complex_edges} arête(s) relient plus de deux faces.",
                  "Select > Select All by Trait > Non Manifold, puis supprimer les faces internes.",
                  "Parfois voulu sur des cartes de cheveux croisées.")
        if loose:
            a.add("avertissement", "SOMMETS_ISOLES", obj.name, f"{loose} sommet(s) sans face.", "Mesh > Clean Up > Delete Loose.")
        if tiny:
            a.add("avertissement", "FACES_DEGENEREES", obj.name, f"{tiny} face(s) d'aire quasi nulle.",
                  "Mesh > Clean Up > Degenerate Dissolve, sur une copie, puis revérifier les shape keys.")
        if ngons:
            a.add("info", "NGONS", obj.name, f"{ngons} face(s) de plus de quatre côtés.",
                  "Convertir en quads dans les zones qui se déforment.", "Sans effet sur une surface plane et rigide.")
        info["aretes_ouvertes"] = open_edges
    finally:
        bm.free()


def check_uv(a, obj):
    mesh = obj.data
    if not mesh.polygons:
        return
    if not mesh.uv_layers:
        a.add("erreur", "UV_ABSENTS", obj.name, "Aucune carte UV : une texture ne peut pas être plaquée.",
              "Edit Mode > U > Smart UV Project pour un essai, ou marquer les coutures puis Unwrap.",
              "Sans gravité si le matériau est uni et le restera.")
        return
    uv = np.empty(len(mesh.loops) * 2, dtype=np.float32)
    mesh.uv_layers.active.data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2)
    if np.ptp(uv, axis=0).max() < 1e-5:
        a.add("erreur", "UV_ECRASES", obj.name, "Tous les UV sont au même point.", "Déplier de nouveau le maillage.",
              "Volontaire avec une palette d'une seule couleur.")
    elif uv.min() < -1e-3 or uv.max() > 1.001:
        a.add("info", "UV_HORS_CARRE", obj.name, "Des UV sortent du carré 0-1.", "Ramener les îlots avant un atlas ou un baking.",
              "Normal pour une texture répétée ou des UDIM.")
    if len(mesh.uv_layers) > 1:
        a.add("info", "UV_MULTIPLES", obj.name, f"{len(mesh.uv_layers)} cartes UV.", "Garder seulement celles utilisées par les shaders.")


def check_materials(a, obj):
    mesh = obj.data
    if mesh.polygons and not any(s.material for s in obj.material_slots):
        a.add("avertissement", "MATERIAU_ABSENT", obj.name, "Aucun matériau.", "Assigner un matériau par zone de shader distincte.")
        return
    used = np.empty(len(mesh.polygons), dtype=np.int32)
    mesh.polygons.foreach_get("material_index", used)
    used = set(used.tolist())
    for i, slot in enumerate(obj.material_slots):
        if slot.material is None and i in used:
            a.add("avertissement", "SLOT_VIDE", obj.name, f"Le slot de matériau {i} est utilisé mais vide.", "Assigner un matériau.")
        elif i not in used:
            a.add("info", "SLOT_INUTILISE", obj.name, f"Le slot de matériau {i} n'est utilisé par aucune face.",
                  "Material > Remove Unused Slots, sur une copie.")


def images_of(tree, seen=None):
    seen = seen if seen is not None else set()
    if tree is None or tree in seen:
        return
    seen.add(tree)
    for node in tree.nodes:
        if node.type == "TEX_IMAGE":
            yield node
        elif node.type == "GROUP":
            yield from images_of(node.node_tree, seen)


def check_textures(a, materials):
    listed = {}
    for mat, owners in materials.items():
        for node in images_of(mat.node_tree) if mat.use_nodes else ():
            who = f"{mat.name} ({', '.join(sorted(owners))})"
            img = node.image
            if img is None:
                a.add("avertissement", "TEXTURE_NON_ASSIGNEE", who, f"Le nœud « {node.name} » n'a pas d'image.",
                      "Assigner l'image ou supprimer le nœud.")
                continue
            path = bpy.path.abspath(img.filepath, library=img.library) if img.filepath else ""
            state = ("générée" if img.source == "GENERATED" else "intégrée" if img.packed_file or img.packed_files
                     else "fichier" if path and os.path.isfile(path)
                     else "tuiles" if img.source in ("TILED", "SEQUENCE") else "manquante")
            listed[img.name] = {"nom": img.name, "etat": state, "taille": list(img.size) if state != "manquante" else None,
                                "fichier": os.path.basename(path) or None}
            if state == "manquante":
                a.add("erreur", "TEXTURE_MANQUANTE", who, f"Image « {img.name} » introuvable ({os.path.basename(path) or 'sans chemin'}).",
                      "File > External Data > Find Missing Files, ou replacer l'image dans le dossier textures.")
            elif state == "générée":
                a.add("avertissement", "TEXTURE_NON_ENREGISTREE", who, f"Image « {img.name} » générée, jamais enregistrée.",
                      "Image Editor > Image > Save As.", "Sans gravité pour un damier de contrôle.")
    return list(listed.values())


def check_shape_keys(a, obj, info):
    keys = obj.data.shape_keys
    if not keys:
        return
    base = np.empty(len(obj.data.vertices) * 3, dtype=np.float32)
    keys.reference_key.data.foreach_get("co", base)
    names = []
    for key in keys.key_blocks:
        if key == keys.reference_key:
            continue
        names.append(key.name)
        co = np.empty_like(base)
        key.data.foreach_get("co", co)
        if np.abs(co - base).max() < 1e-7:
            sil = key.name.lower().endswith("sil")
            a.add("avertissement", "SHAPE_KEY_VIDE", obj.name, f"La shape key « {key.name} » ne déplace aucun sommet."
                  + (" Unity supprime les clés vides : le visème sil disparaîtrait." if sil else ""),
                  "Déplacer un sommet de façon imperceptible." if sil else "Sculpter la forme ou supprimer la clé.")
        if abs(key.value) > 1e-4:
            a.add("info", "SHAPE_KEY_ACTIVE", obj.name, f"« {key.name} » vaut {key.value:.2f}.", "Remettre à 0 avant l'export.",
                  "Voulu si c'est un réglage de morphologie.")
    info["shape_keys"] = names
    lower = [n.lower() for n in names]
    found = [v for v in VISEMES if f"vrc.v_{v}" in lower or f"v_{v}" in lower]
    if found and len(found) < 15:
        a.add("avertissement", "VISEMES_INCOMPLETS", obj.name, "Visèmes absents : " + ", ".join(v for v in VISEMES if v not in found) + ".",
              "Créer les clés manquantes, nommées vrc.v_xx.", "D'autres noms sont possibles : l'affectation se fait dans l'Avatar Descriptor.")
    info["visemes"] = len(found)


def check_weights(a, obj, arms, info):
    if not arms:
        return
    if len(arms) > 1:
        a.add("avertissement", "ARMATURES_MULTIPLES_SUR_MESH", obj.name, f"{len(arms)} modificateurs Armature.", "En garder un seul.")
    rig = arms[0]
    deform = {b.name for b in rig.data.bones if b.use_deform}
    groups = {g.index: g.name for g in obj.vertex_groups}
    orphan = sorted(n for n in groups.values() if n not in rig.data.bones)
    if orphan:
        a.add("info", "GROUPES_SANS_OS", obj.name, "Groupes sans os du même nom : " + ", ".join(orphan[:8])
              + ("…" if len(orphan) > 8 else "") + ".", "Renommer si c'est un os attendu.",
              "Normal pour les groupes de masque, de tissu ou de pression.")
    none = off = many = 0
    for v in obj.data.vertices:
        w = [g.weight for g in v.groups if groups.get(g.group) in deform and g.weight > 1e-5]
        if not w:
            none += 1
            continue
        off += abs(sum(w) - 1) > 0.01
        many += len(w) > 4
    info["sommets_sans_poids"] = none
    if none:
        a.add("erreur", "SOMMETS_SANS_POIDS", obj.name, f"{none} sommet(s) sans poids sur un os : ils resteront sur place.",
              "Weight Paint > Weights > Assign Automatic from Bones, ou Data Transfer depuis le corps.")
    if off:
        a.add("avertissement", "POIDS_NON_NORMALISES", obj.name, f"{off} sommet(s) dont la somme des poids diffère de 1.",
              "Weight Paint > Weights > Normalize All.", "Blender normalise à l'affichage : le défaut apparaît surtout ailleurs.")
    if many:
        a.add("avertissement", "PLUS_DE_4_OS", obj.name, f"{many} sommet(s) influencés par plus de quatre os.",
              "Weight Paint > Weights > Limit Total (4), puis Normalize All.",
              "Unity accepte davantage si l'import et la qualité le permettent, à un coût supérieur.")


def side_of(name):
    m = re.search(r"(?:^|[ ._-])(l|r|left|right)(?=$|[ ._-])", name, re.I) or re.search(r"(left|right)", name, re.I)
    return m.group(1)[0].upper() if m else None


def bare(name):
    name = re.sub(r"^.*:", "", name)
    name = re.sub(r"(?:^|[ ._-])(l|r|left|right)(?=$|[ ._-])", "", name, flags=re.I)
    return re.sub(r"[^a-z0-9]", "", re.sub(r"left|right", "", name, flags=re.I).lower())


def check_armature(a, obj, info):
    bones = obj.data.bones
    index = {}
    for b in bones:
        index.setdefault((bare(b.name), side_of(b.name)), b)
    missing = [slot for slot, names in BONES.items() if not any((n, None) in index for n in names)]
    for slot, names in SIDED.items():
        missing += [f"{slot}.{s}" for s in "LR" if not any((n, s) in index for n in names)]
    info["os_humanoides_non_reconnus"] = missing
    if missing:
        a.add("avertissement", "OS_HUMANOIDES_NON_RECONNUS", obj.name, "Non trouvés d'après leur nom : " + ", ".join(missing) + ".",
              "Compléter ou renommer les os, puis vérifier Rig > Humanoid > Configure dans Unity.",
              "La recherche repose sur des noms anglais courants. Unity permet une affectation manuelle.")
    roots = [b.name for b in bones if b.parent is None]
    if len(roots) > 1:
        a.add("avertissement", "RACINES_MULTIPLES", obj.name, f"{len(roots)} os racines : " + ", ".join(roots[:6]) + ".",
              "Hips doit être l'ancêtre de tous les os humanoïdes.", "Un os utilitaire isolé est toléré.")
    short = [b.name for b in bones if b.length < 1e-4]
    if short:
        a.add("avertissement", "OS_TROP_COURTS", obj.name, "Os de longueur quasi nulle : " + ", ".join(short[:6]) + ".", "Allonger ou supprimer.")
    posed = [p.name for p in obj.pose.bones if np.abs(np.array(p.matrix_basis) - np.eye(4)).max() > 1e-4]
    if posed:
        a.add("avertissement", "POSE_NON_NEUTRE", obj.name, f"{len(posed)} os hors de la pose de repos.",
              "Pose Mode > A > Pose > Clear Transform > All avant l'export.", "Normal pendant un test de déformation.")


def rank(limits, key, value):
    for name, maximum in zip(limits_all["ranks"], limits[key]):
        if value <= maximum:
            return name
    return "Very Poor"


with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "limits.json"), encoding="utf-8") as _f:
    limits_all = json.load(_f)


def audit(objects):
    a = Audit()
    deps = bpy.context.evaluated_depsgraph_get()
    meshes = [o for o in objects if o.type == "MESH"]
    armatures = [o for o in objects if o.type == "ARMATURE"]
    materials, totals = {}, dict(triangles=0, material_slots=0, skinned_meshes=0, basic_meshes=0, bones=0)
    if not meshes:
        a.add("erreur", "AUCUN_MAILLAGE", "(scène)", "Aucun maillage dans le périmètre.", "Vérifier le fichier ou --collection.")
    for obj in meshes:
        ev = obj.evaluated_get(deps)
        tmp = ev.to_mesh()
        tmp.calc_loop_triangles()
        tris = len(tmp.loop_triangles)
        ev.to_mesh_clear()
        arms = [m.object for m in obj.modifiers if m.type == "ARMATURE" and m.object]
        if any(m.type == "ARMATURE" and not m.object for m in obj.modifiers):
            a.add("erreur", "ARMATURE_NON_ASSIGNEE", obj.name, "Le modificateur Armature n'a pas d'objet.", "Choisir l'armature dans le modificateur.")
        info = {"nom": obj.name, "type": "MESH", "sommets": len(obj.data.vertices), "triangles_evalues": tris,
                "materiaux": [s.material.name if s.material else None for s in obj.material_slots],
                "cartes_uv": [l.name for l in obj.data.uv_layers], "modificateurs": [m.type for m in obj.modifiers],
                "masque_au_rendu": obj.hide_render}
        skinned = bool(arms or obj.data.shape_keys)
        totals["triangles"] += tris
        totals["material_slots"] += max(1, len(obj.material_slots))
        totals["skinned_meshes" if skinned else "basic_meshes"] += 1
        check_transform(a, obj)
        check_geometry(a, obj, info)
        check_uv(a, obj)
        check_materials(a, obj)
        check_shape_keys(a, obj, info)
        check_weights(a, obj, arms, info)
        if obj.data.shape_keys and any(m.type not in ("ARMATURE",) and m.show_viewport for m in obj.modifiers):
            a.add("avertissement", "MODIFICATEUR_ET_SHAPE_KEYS", obj.name,
                  "Modificateurs actifs sur un maillage à shape keys : l'export FBX ne les appliquera pas.",
                  "Préparer une copie d'export avec les modificateurs appliqués avant de créer les shape keys.")
        if armatures and not arms and obj.parent_type != "BONE":
            a.add("avertissement", "MAILLAGE_SANS_ARMATURE", obj.name, "Maillage non lié à l'armature présente.",
                  "Ajouter un modificateur Armature ou parenter à un os.", "Normal pour un décor ou un objet d'aide.")
        for s in obj.material_slots:
            if s.material:
                materials.setdefault(s.material, set()).add(obj.name)
        a.objects.append(info)
    if len(armatures) > 1:
        a.add("avertissement", "PLUSIEURS_ARMATURES", ", ".join(o.name for o in armatures), f"{len(armatures)} armatures.",
              "Fusionner les armatures de vêtements dans celle du corps, sur une copie.", "Voulu si Modular Avatar ou VRCFury fait la fusion.")
    for obj in armatures:
        info = {"nom": obj.name, "type": "ARMATURE", "os": len(obj.data.bones)}
        totals["bones"] += len(obj.data.bones)
        check_transform(a, obj)
        check_armature(a, obj, info)
        a.objects.append(info)
    textures = check_textures(a, materials)
    ranks = {p: {k: rank(limits_all[p], k, v) for k, v in totals.items()} for p in ("pc", "android")}
    a.alerts.sort(key=lambda x: (LEVELS.index(x["niveau"]), x["objet"], x["code"]))
    return a, totals, ranks, textures


def cell(text):
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace("|", "\\|").replace("\n", " ")


def to_markdown(r):
    count = {lv: sum(x["niveau"] == lv for x in r["alertes"]) for lv in LEVELS}
    out = [f"# Audit Blender : {cell(r['fichier'] or 'fichier non enregistré')}", "",
           f"Blender {r['blender']}, périmètre : {cell(r['perimetre'])}. "
           f"{count['erreur']} erreur(s), {count['avertissement']} avertissement(s), {count['info']} info(s).", "",
           "Données " + ("identiques avant et après l'audit." if r["integrite"]["intacte"] else "**MODIFIÉES pendant l'audit, à signaler.**"), "",
           "## Estimation des rangs", "",
           f"Seuils VRChat relevés le {r['seuils']['releve_le']} ([source]({r['seuils']['source']})). Estimation Blender : le SDK VRChat fait foi, "
           "car il compte les composants Unity et la compression des textures.", "",
           "| Mesure | Valeur | PC | Android/Quest |", "| --- | --- | --- | --- |"]
    labels = {"triangles": "Triangles évalués", "material_slots": "Slots de matériaux", "skinned_meshes": "Skinned Meshes (rig ou shape keys)",
              "basic_meshes": "Basic Meshes", "bones": "Os"}
    out += [f"| {labels[k]} | {v} | {r['rangs']['pc'][k]} | {r['rangs']['android'][k]} |" for k, v in r["totaux"].items()]
    for lv, title in zip(LEVELS, ("Erreurs", "Avertissements", "Informations")):
        rows = [x for x in r["alertes"] if x["niveau"] == lv]
        if rows:
            out += ["", f"## {title}", "", "| Objet | Constat | Correction proposée | Faux positif possible |", "| --- | --- | --- | --- |"]
            out += [f"| {cell(x['objet'])} | {cell(x['message'])} `{x['code']}` | {cell(x['correction'])} | {cell(x['faux_positif_possible'] or '')} |" for x in rows]
    out += ["", "## Non vérifié", "", "Qualité artistique, superpositions d'UV, déformation en pose, shaders Unity, composants VRChat, poids réel du paquet."]
    return "\n".join(out) + "\n"


def main():
    p = argparse.ArgumentParser(prog="audit_scene.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", required=True, help="dossier de rapport neuf")
    p.add_argument("--collection", help="limiter à une collection et à ses enfants")
    p.add_argument("--fail-on", choices=("erreur", "avertissement"), help="code de sortie 3 si une alerte atteint ce niveau")
    args = p.parse_args(sc.script_args())
    if args.collection:
        coll = bpy.data.collections.get(args.collection)
        if coll is None:
            raise sc.ToolError(f"collection « {args.collection} » absente. Disponibles : " + ", ".join(c.name for c in bpy.data.collections))
        objects = list(coll.all_objects)
    else:
        objects = list(bpy.context.scene.objects)
    out = sc.new_output_dir(args.out)
    source = bpy.data.filepath
    before, disk_before = fingerprint(), file_hash(source)
    a, totals, ranks, textures = audit(objects)
    after, disk_after = fingerprint(), file_hash(source)
    intact = before == after and disk_before == disk_after
    report = {"outil": "audit_scene", "blender": bpy.app.version_string, "fichier": os.path.basename(source) or None,
              "perimetre": args.collection or f"scène {bpy.context.scene.name}",
              "integrite": {"intacte": intact, "donnees_avant": before, "donnees_apres": after, "fichier_sha256": disk_after},
              "totaux": totals, "rangs": ranks,
              "seuils": {"source": limits_all["source"], "releve_le": limits_all["checked_on"], "page_mise_a_jour": limits_all["page_updated"]},
              "objets": a.objects, "textures": textures, "alertes": a.alerts}
    with open(os.path.join(out, "audit.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    with open(os.path.join(out, "audit.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write(to_markdown(report))
    for x in a.alerts:
        print(f"[{x['niveau']}] {x['objet']} : {x['message']} ({x['code']})")
    print(f"Rapport : {out}")
    if not intact:
        print("ERREUR : l'empreinte des données a changé pendant l'audit.", file=sys.stderr)
        return 4
    level = LEVELS.index(args.fail_on) if args.fail_on else -1
    return 3 if any(LEVELS.index(x["niveau"]) <= level for x in a.alerts) else 0


if __name__ == "__main__":
    sc.run(main)
