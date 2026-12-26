"""Exporte une copie FBX du fichier ouvert, la réimporte dans une scène vide et compare les deux.

Vérifie noms, sommets, triangles, os, shape keys, groupes de sommets, matériaux et dimensions. Le .blend
ouvert n'est pas enregistré. Un aller-retour réussi dans Blender ne remplace pas l'import dans Unity.

Exemple
  blender -b --disable-autoexec avatar.blend --python fbx_roundtrip.py -- --collection Avatar --out sortie/fbx
"""
import argparse
import json
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import saiko_common as sc  # noqa: E402
from make_rigged_mannequin import FBX  # noqa: E402


def describe(objects):
    deps = bpy.context.evaluated_depsgraph_get()
    out = {}
    for obj in objects:
        if obj.type == "MESH":
            # FBX applique les modificateurs seulement sans shape keys.
            ev = obj.evaluated_get(deps) if not obj.data.shape_keys else obj
            me = ev.to_mesh()
            me.calc_loop_triangles()
            co = np.array([obj.matrix_world @ v.co for v in me.vertices]) if len(me.vertices) else np.zeros((1, 3))
            keys = obj.data.shape_keys
            out[obj.name] = {"type": "MESH", "sommets": len(me.vertices), "triangles": len(me.loop_triangles),
                             "cartes_uv": len(me.uv_layers), "materiaux": sorted({s.material.name for s in obj.material_slots if s.material}),
                             "shape_keys": [x.name for x in keys.key_blocks if x != keys.reference_key] if keys else [],
                             "groupes": sorted(g.name for g in obj.vertex_groups), "dimensions": np.ptp(co, axis=0).round(4).tolist()}
            ev.to_mesh_clear()
        elif obj.type == "ARMATURE":
            out[obj.name] = {"type": "ARMATURE", "os": sorted(b.name for b in obj.data.bones),
                             "parents": {b.name: b.parent.name for b in obj.data.bones if b.parent}}
    return out


def main():
    p = argparse.ArgumentParser(prog="fbx_roundtrip.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", required=True, help="dossier de sortie neuf")
    p.add_argument("--collection", help="collection à exporter ; sinon toute la scène")
    args = p.parse_args(sc.script_args())
    scope = bpy.context.scene.objects
    if args.collection:
        coll = bpy.data.collections.get(args.collection)
        if coll is None:
            raise sc.ToolError(f"collection « {args.collection} » absente")
        scope = coll.all_objects
    objects = [o for o in scope if o.type in {"MESH", "ARMATURE"} and o.name in bpy.context.view_layer.objects]
    if not any(o.type == "MESH" for o in objects):
        raise sc.ToolError("aucun maillage à exporter")
    hidden = [o.name for o in objects if not o.visible_get()]
    if hidden:
        raise sc.ToolError("objets masqués, donc ignorés par l'export : " + ", ".join(hidden))
    out = sc.new_output_dir(args.out)
    if bpy.context.object and bpy.context.object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    for o in bpy.context.view_layer.objects:
        o.select_set(o in objects)
    before = describe(objects)
    path = os.path.join(out, "export.fbx")
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, **FBX)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=path)
    after = describe(bpy.context.scene.objects)
    diffs = []
    for name in sorted(set(before) | set(after)):
        a, b = before.get(name), after.get(name)
        if a is None or b is None:
            diffs.append({"objet": name, "champ": "présence", "avant": a is not None, "apres": b is not None})
            continue
        for key in a:
            same = np.allclose(a[key], b[key], atol=1e-3) if key == "dimensions" else a[key] == b.get(key)
            if not same:
                diffs.append({"objet": name, "champ": key, "avant": a[key], "apres": b.get(key)})
    with open(os.path.join(out, "aller-retour.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump({"outil": "fbx_roundtrip", "blender": bpy.app.version_string, "differences": diffs, "avant": before, "apres": after},
                  f, ensure_ascii=False, indent=2)
    for d in diffs:
        print(f"DIFFÉRENCE {d['objet']} / {d['champ']} : {str(d['avant'])[:120]} -> {str(d['apres'])[:120]}")
    print(f"{len(diffs)} différence(s). FBX et rapport : {out}")
    return 3 if diffs else 0


if __name__ == "__main__":
    sc.run(main)
