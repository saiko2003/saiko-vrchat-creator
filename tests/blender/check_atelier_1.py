"""Rejoue les étapes manuelles de l'atelier 1 et vérifie les nombres annoncés au lecteur.

  blender -b --factory-startup --python tests/blender/check_atelier_1.py -- [dossier_de_rendu]
"""
import math
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "skills", "saiko-vrchat-creator", "scripts", "blender"))
import saiko_common as sc  # noqa: E402


def near(a, b, tol, label):
    if abs(a - b) > tol:
        raise sc.ToolError(f"{label} : {a:.4f} au lieu de {b:.4f}")
    print(f"OK {label} : {a:.4f}")


def select(mesh, test):
    bpy.ops.object.mode_set(mode="OBJECT")
    for items in (mesh.vertices, mesh.edges, mesh.polygons):
        items.foreach_set("select", np.zeros(len(items), dtype=bool))
    n = 0
    for p in mesh.polygons:
        p.select = test(p.center)
        n += p.select
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_mode(type="FACE")
    return n


def main():
    scene = sc.fresh_scene("Atelier_1")
    # Étape 1 : cube de 0,30 m, Subdivision niveau 2 appliquée.
    bpy.ops.mesh.primitive_cube_add(size=0.30)
    head = bpy.context.object
    head.name = "Tete"
    head.modifiers.new("Subdivision", "SUBSURF").levels = 2
    bpy.ops.object.modifier_apply(modifier="Subdivision")
    near(len(head.data.polygons), 96, 0, "faces après subdivision")
    near(head.dimensions.z, 0.252, 0.001, "hauteur du crâne")
    # Étape 2 : demi-tête et miroir.
    near(select(head.data, lambda c: c.x < 0), 48, 0, "faces supprimées")
    bpy.ops.mesh.delete(type="FACE")
    bpy.ops.object.mode_set(mode="OBJECT")
    mirror = head.modifiers.new("Mirror", "MIRROR")
    mirror.use_clip = True
    # Étape 3 : museau, deux extrusions.
    n = select(head.data, lambda c: c.y < -0.085 and -0.09 < c.z < 0.0 and c.x < 0.09)
    near(n, 4, 0, "faces du museau sur la moitié")
    scene.tool_settings.transform_pivot_point = "CURSOR"
    for step, scale in ((0.05, 0.75), (0.045, 0.7)):
        bpy.ops.mesh.extrude_region_move(TRANSFORM_OT_translate={"value": (0, -step, 0)})
        bpy.ops.object.mode_set(mode="OBJECT")
        chosen = {i for p in head.data.polygons if p.select for i in p.vertices}
        mid = np.mean([head.data.vertices[i].co.z for i in chosen])
        for i in chosen:
            v = head.data.vertices[i].co
            v.x *= scale
            v.z = mid + (v.z - mid) * scale
        bpy.ops.object.mode_set(mode="EDIT")
    # Avec le modificateur Mirror et Clipping, l'extrusion ne crée pas de face sur le plan de symétrie.
    near(sum(abs(p.center.x) < 1e-5 for p in head.data.polygons), 0, 0, "faces internes")
    bpy.ops.object.mode_set(mode="OBJECT")
    sub = head.modifiers.new("Subdivision", "SUBSURF")
    sub.levels = sub.render_levels = 1
    bpy.ops.object.shade_smooth()
    head.data.materials.append(sc.material("Pelage", "#d9692b"))
    front = min(v.co.y for v in head.data.vertices)
    near(front, -0.2209, 0.002, "avant du museau")
    # Étape 4 : œil et deux paupières qui tournent de 35° chacune.
    radius, ratio, centre = 0.032, 1.08, np.array([0.05, -0.088, 0.035])
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=radius, location=centre, rotation=(math.pi / 2, 0, 0))
    eye = bpy.context.object
    eye.data.materials.append(sc.material("Blanc", "#f7f4ee", roughness=0.4))
    eye.data.materials.append(sc.material("Pupille", "#14100f", roughness=0.4))
    for p in eye.data.polygons:
        p.material_index = int((eye.matrix_world.to_3x3() @ p.center).y < -radius * 0.80)
    bpy.ops.object.shade_smooth()

    def lid(travels, name):
        """Demi-sphère fermée à 0°, ouverte à ±travel. Renvoie le rayon minimal à mi-clignement."""
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=radius * ratio, location=centre)
        obj = bpy.context.object
        obj.name = name
        up = travels > 0
        select(obj.data, lambda c: c.z < 0 if up else c.z > 0)
        bpy.ops.mesh.delete(type="FACE")
        bpy.ops.object.mode_set(mode="OBJECT")
        closed = np.array([v.co for v in obj.data.vertices])
        opened = closed @ sc.rotation("X", -travels).T
        obj.data.vertices.foreach_set("co", opened.ravel())
        obj.shape_key_add(name="Basis")
        key = obj.shape_key_add(name="Blink")
        key.data.foreach_set("co", closed.ravel())
        obj.data.materials.append(sc.material("Paupiere_" + name, "#b9531c"))
        bpy.ops.object.shade_smooth()
        return obj, float(np.linalg.norm((opened + closed) / 2, axis=1).min() / radius)
    _, bad = lid(70, "Essai_70")
    near(bad, ratio * math.cos(math.radians(35)), 0.01, "rayon relatif à mi-course, une paupière de 70°")
    bpy.data.objects.remove(bpy.data.objects["Essai_70"])
    lids = [lid(35, "Haut"), lid(-35, "Bas")]
    near(min(x[1] for x in lids), ratio * math.cos(math.radians(17.5)), 0.01, "rayon relatif à mi-course, deux paupières de 35°")
    for obj in [eye] + [x[0] for x in lids]:
        m = obj.modifiers.new("Mirror", "MIRROR")
        m.use_axis = (False, False, False)
        m.use_axis[0] = True
        m.mirror_object = head
    # Étape 5 : oreille, cône à 4 côtés aplati.
    bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=0.045, radius2=0, depth=0.13, location=(0.065, 0.01, 0.15), rotation=(0, math.radians(16), 0))
    ear = bpy.context.object
    ear.scale = (1, 0.45, 1)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    ear.data.materials.append(bpy.data.materials["Pelage"])
    m = ear.modifiers.new("Mirror", "MIRROR")
    m.mirror_object = head
    # Étape 6 : truffe.
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=0.017, location=(0, front, -0.028))
    bpy.context.object.data.materials.append(bpy.data.materials["Pupille"])
    bpy.ops.object.shade_smooth()
    extra = sc.script_args()
    if extra:
        for label, value in (("", 0.0), ("-clin", 1.0)):
            for obj, _ in lids:
                obj.data.shape_keys.key_blocks["Blink"].value = value
            sc.render_views(scene, scene.collection, (0, -0.03, 0.05), 0.36, extra[0], ("face", "trois-quarts"), 500, suffix=label)
    print("ATELIER 1 VERIFIE")
    return 0


if __name__ == "__main__":
    sc.run(main)
