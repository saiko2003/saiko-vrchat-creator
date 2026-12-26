"""Crée un mannequin humanoïde riggé avec une queue articulée, puis l'exporte en FBX pour Unity.

Point de départ de l'atelier 3 et modèle d'armature : os nommés pour l'affectation Humanoid, poids lissés
et normalisés, pose en T. C'est un mannequin d'essai, pas un avatar fini : ni doigts, ni visage.

Exemples
  blender -b --factory-startup --python make_rigged_mannequin.py -- --out sortie/mannequin
  blender -b --factory-startup --python make_rigged_mannequin.py -- --height 1.3 --tail-bones 6 --out sortie/petit
"""
import argparse
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import saiko_common as sc  # noqa: E402

FBX = dict(object_types={"ARMATURE", "MESH"}, global_scale=1.0, apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL",
           use_space_transform=True, bake_space_transform=False, axis_forward="-Z", axis_up="Y", use_mesh_modifiers=True,
           mesh_smooth_type="FACE", add_leaf_bones=False, primary_bone_axis="Y", secondary_bone_axis="X",
           bake_anim=False, path_mode="COPY", embed_textures=False)


def skeleton(tail_bones):
    """Os en mètres pour une taille de 1,60 m. Coudes et genoux légèrement pliés pour guider l'IK."""
    b = [("Hips", None, (0, 0, .88), (0, 0, .97)), ("Spine", "Hips", (0, 0, .97), (0, .005, 1.09)),
         ("Chest", "Spine", (0, .005, 1.09), (0, .01, 1.27)), ("Neck", "Chest", (0, .01, 1.27), (0, 0, 1.35)),
         ("Head", "Neck", (0, 0, 1.35), (0, 0, 1.58))]
    for s, x in (("L", 1), ("R", -1)):
        b += [(f"Shoulder.{s}", "Chest", (x * .03, .01, 1.24), (x * .13, .01, 1.245)),
              (f"UpperArm.{s}", f"Shoulder.{s}", (x * .13, .01, 1.245), (x * .37, .018, 1.245)),
              (f"LowerArm.{s}", f"UpperArm.{s}", (x * .37, .018, 1.245), (x * .59, .01, 1.245)),
              (f"Hand.{s}", f"LowerArm.{s}", (x * .59, .01, 1.245), (x * .74, .01, 1.245)),
              (f"UpperLeg.{s}", "Hips", (x * .085, 0, .87), (x * .09, -.012, .47)),
              (f"LowerLeg.{s}", f"UpperLeg.{s}", (x * .09, -.012, .47), (x * .09, .01, .085)),
              (f"Foot.{s}", f"LowerLeg.{s}", (x * .09, .01, .085), (x * .09, -.10, .025)),
              (f"Toe.{s}", f"Foot.{s}", (x * .09, -.10, .025), (x * .09, -.17, .025))]
    pts = tail_curve(tail_bones)
    for i in range(tail_bones):
        b.append((f"Tail_{i + 1:02d}", f"Tail_{i:02d}" if i else "Hips", tuple(pts[i]), tuple(pts[i + 1])))
    return b


def tail_curve(n):
    t = np.linspace(0, 1, n + 1)
    return np.stack([np.zeros_like(t), 0.085 + 0.55 * t, 0.93 - 0.42 * np.sin(t * np.pi * 0.75) * t ** 0.6], 1)


def build_armature(coll, bones, k):
    data = bpy.data.armatures.new("Armature")
    rig = bpy.data.objects.new("Armature", data)
    coll.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    for name, parent, head, tail in bones:
        eb = data.edit_bones.new(name)
        eb.head, eb.tail = np.array(head) * k, np.array(tail) * k
        if parent:
            eb.parent = data.edit_bones[parent]
            eb.use_connect = (eb.head - eb.parent.tail).length < 1e-5
    bpy.ops.armature.select_all(action="SELECT")
    bpy.ops.armature.calculate_roll(type="GLOBAL_POS_Y")
    bpy.ops.object.mode_set(mode="OBJECT")
    rig.show_in_front = True
    data.display_type = "STICK"
    return rig


def limb(points, radii, chain, cell, seg=16, per=6, blend=0.35, flat=1.0):
    """Tube le long d'une chaîne d'os. Près d'une articulation, le poids passe d'un os au suivant."""
    points = [np.array(p, dtype=float) for p in points]
    rings, weights = [], []
    for i in range(len(points) - 1):
        a, b = points[i], points[i + 1]
        last = i == len(points) - 2
        for s in range(per + (1 if last else 0)):
            t = s / per
            c = a + (b - a) * t
            before = points[max(i - 1, 0)]
            after = points[min(i + 2, len(points) - 1)]
            d = (b - a) / np.linalg.norm(b - a)
            if t < blend and i:
                d = d + (a - before) / np.linalg.norm(a - before) * (0.5 - t / blend / 2) * 2
            if t > 1 - blend and not last:
                d = d + (after - b) / np.linalg.norm(after - b) * (t - 1 + blend) / blend
            d /= np.linalg.norm(d)
            ref = np.array([1.0, 0, 0]) if abs(d[0]) < 0.7 else np.array([0, 0, 1.0])
            u = np.cross(ref, d)
            u /= np.linalg.norm(u)
            v = np.cross(d, u)
            r = np.interp(i + t, np.linspace(0, len(points) - 1, len(radii)), radii)
            rings.append([c + r * (np.cos(q) * u * flat + np.sin(q) * v) for q in np.linspace(0, 2 * np.pi, seg, endpoint=False)])
            w = {chain[i]: 1.0}
            if t < blend and i:
                m = 0.5 + 0.5 * float(sc.smoothstep(0, blend, t))
                w = {chain[i]: m, chain[i - 1]: 1 - m}
            elif t > 1 - blend and not last:
                m = 0.5 * float(sc.smoothstep(1 - blend, 1, t))
                w = {chain[i]: 1 - m, chain[i + 1]: m}
            weights += [w] * seg
    weights += [{chain[0]: 1.0}, {chain[-1]: 1.0}]
    verts, faces, uvs = sc.loft(rings, cell, tip_start=np.mean(rings[0], 0), tip_end=points[-1] + (points[-1] - points[-2]) * 0.03)
    return verts, faces, uvs, weights


def merge(parts):
    verts, faces, uvs, weights = [], [], [], []
    for v, f, u, w in parts:
        faces += [[i + len(verts) for i in face] for face in f]
        verts += list(v)
        uvs += u
        weights += w
    return np.array(verts), faces, uvs, weights


def skin(obj, rig, weights):
    groups = {}
    for i, w in enumerate(weights):
        for bone, value in w.items():
            if value > 0:
                if bone not in groups:
                    groups[bone] = obj.vertex_groups.new(name=bone)
                groups[bone].add([i], value, "REPLACE")
    obj.parent = rig
    obj.modifiers.new("Armature", "ARMATURE").object = rig


def rotate_world(rig, bone, axis, degrees):
    """Tourne un os autour d'un axe de la scène, quel que soit son roulis."""
    pb = rig.pose.bones[bone]
    local = pb.bone.matrix_local.to_3x3().inverted() @ Vector(axis)
    pb.rotation_mode = "QUATERNION"
    pb.rotation_quaternion = Quaternion(local, math.radians(degrees))


def pose_test(rig, tail_bones):
    """Pose assise avec queue relevée : sollicite hanches, genoux, coudes et base de la queue."""
    for s, x in (("L", 1), ("R", -1)):
        rotate_world(rig, f"UpperLeg.{s}", (1, 0, 0), -85)
        rotate_world(rig, f"LowerLeg.{s}", (1, 0, 0), 85)
        rotate_world(rig, f"UpperArm.{s}", (0, 1, 0), x * 55)
        rotate_world(rig, f"LowerArm.{s}", (0, 0, 1), x * -70)
    for i in range(tail_bones):
        rotate_world(rig, f"Tail_{i + 1:02d}", (1, 0, 0), 95 / tail_bones)


def main():
    p = argparse.ArgumentParser(prog="make_rigged_mannequin.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", required=True, help="dossier de sortie neuf")
    p.add_argument("--height", type=float, default=1.6, help="taille en mètres, 0.3 à 4 (1.6)")
    p.add_argument("--tail-bones", type=int, default=7, help="nombre d'os de la queue, 3 à 20 (7)")
    p.add_argument("--color-main", type=sc.hex_color, default="#d9692b")
    p.add_argument("--color-light", type=sc.hex_color, default="#fbf1e2")
    p.add_argument("--engine", choices=("AUTO", "EEVEE", "CYCLES"), default="AUTO")
    p.add_argument("--no-render", action="store_true")
    args = p.parse_args(sc.script_args())
    if not 0.3 <= args.height <= 4 or not 3 <= args.tail_bones <= 20:
        raise sc.ToolError("--height doit être entre 0.3 et 4, --tail-bones entre 3 et 20")
    out = sc.new_output_dir(args.out)
    scene = sc.fresh_scene("Saiko_Mannequin")
    coll = sc.new_collection(scene, "Mannequin")
    k = args.height / 1.6
    bones = skeleton(args.tail_bones)
    at = {n: (h, t) for n, _, h, t in bones}
    rig = build_armature(coll, bones, k)

    def cell(c, r):
        return (c / 3 + .01, r / 2 + .01, (c + 1) / 3 - .01, (r + 1) / 2 - .01)
    parts = [limb([(0, 0, .83), (0, 0, .97), (0, .005, 1.09), (0, .01, 1.27), (0, 0, 1.38)], [.10, .125, .118, .10, .115, .14, .12, .05, .045],
                  ["Hips", "Spine", "Chest", "Neck"], cell(0, 0), seg=20, flat=0.78)]
    head = [[(.115 * np.sin(a) * np.cos(q), .12 * np.sin(a) * np.sin(q), 1.475 - .125 * np.cos(a)) for q in np.linspace(0, 2 * np.pi, 20, endpoint=False)]
            for a in np.linspace(0.15, np.pi - 0.15, 12)]
    v, f, u = sc.loft(head, cell(0, 1), tip_start=(0, 0, 1.35), tip_end=(0, 0, 1.60))
    parts.append((v, f, u, [{"Head": 1.0}] * len(v)))
    for s, x in (("L", 0), ("R", 1)):
        arm = [f"{n}.{s}" for n in ("Shoulder", "UpperArm", "LowerArm", "Hand")]
        parts.append(limb([at[arm[0]][0]] + [at[b][1] for b in arm], [.05, .056, .05, .046, .04, .036, .032, .036, .024], arm, cell(1 + x, 0)))
        leg = [f"{n}.{s}" for n in ("UpperLeg", "LowerLeg", "Foot", "Toe")]
        parts.append(limb([at[leg[0]][0]] + [at[b][1] for b in leg], [.066, .080, .060, .055, .042, .044, .042, .038, .024], leg, cell(1 + x, 1)))
    v, f, u, w = merge(parts)
    body = sc.make_object("Corps", coll, v * k, f, u, [sc.material("M_Corps", args.color_main)])
    skin(body, rig, w)
    n = args.tail_bones
    names = [f"Tail_{i + 1:02d}" for i in range(n)]
    v, f, u, w = limb(tail_curve(n), [.03, .042, .062, .08, .088, .084, .066, .04, .012], names, (0.02, 0.02, 0.98, 0.98), per=3)
    end = tail_curve(n)[-1]
    tip = [1 if np.linalg.norm(np.mean([v[i] for i in face], 0) - end) < 0.15 else 0 for face in f]
    tail = sc.make_object("Queue", coll, v * k, f, u, [sc.material("M_Queue", args.color_main), sc.material("M_Queue_pointe", args.color_light)], tip)
    skin(tail, rig, w)
    bpy.context.view_layer.update()

    if not args.no_render:
        studio = sc.new_collection(scene, "Studio_rendu")
        sc.render_views(scene, studio, (0, .12 * k, .8 * k), 1.65 * k, os.path.join(out, "rendus"), ("face", "profil", "trois-quarts"), 700, args.engine, "-repos")
        pose_test(rig, n)
        bpy.context.view_layer.update()
        sc.render_views(scene, studio, (0, .12 * k, .8 * k), 1.65 * k, os.path.join(out, "rendus"), ("profil", "trois-quarts"), 700, args.engine, "-pose")
        for pb in rig.pose.bones:
            pb.rotation_quaternion = (1, 0, 0, 0)
        bpy.context.view_layer.update()
    for o in bpy.context.view_layer.objects:
        o.select_set(o in (rig, body, tail))
    bpy.context.view_layer.objects.active = rig
    bpy.ops.export_scene.fbx(filepath=os.path.join(out, "mannequin.fbx"), use_selection=True, **FBX)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, "mannequin.blend"), compress=True)
    report = {"outil": "make_rigged_mannequin", "blender": bpy.app.version_string, "taille_m": args.height, "os": len(rig.data.bones),
              "os_queue": names, "triangles": sc.triangle_count([body, tail])}
    with open(os.path.join(out, "resultat.json"), "w", encoding="utf-8", newline="\n") as fp:
        json.dump(report, fp, ensure_ascii=False, indent=2)
    print(f"Terminé : {report['os']} os, {report['triangles']} triangles.")
    print(f"Fichiers : {out}")


if __name__ == "__main__":
    sc.run(main)
