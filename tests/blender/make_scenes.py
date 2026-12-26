"""Fabrique deux fichiers d'essai synthétiques : propre.blend, puis defauts.blend (un défaut par objet).

  blender -b --factory-startup --python tests/blender/make_scenes.py -- DOSSIER
"""
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "skills", "saiko-vrchat-creator", "scripts", "blender"))
import saiko_common as sc  # noqa: E402

VISEMES = "sil PP FF TH DD kk CH SS nn RR aa E ih oh ou".split()


def tube(coll, name, mats=(), uv=True):
    """Tube fermé, UV et normales corrects : la base saine de chaque cas."""
    t = np.linspace(0, 2 * np.pi, 12, endpoint=False)
    rings = [[(0.1 * np.cos(a), 0.1 * np.sin(a), z) for a in t] for z in (0, 0.1, 0.2, 0.3)]
    v, f, coords = sc.loft(rings, tip_start=(0, 0, -0.02), tip_end=(0, 0, 0.32))
    return sc.make_object(name, coll, v, f, coords if uv else None, mats)


def skeleton(coll, name="Armature"):
    """Squelette humanoïde minimal aux noms reconnus."""
    data = bpy.data.armatures.new(name)
    rig = bpy.data.objects.new(name, data)
    coll.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")

    def bone(n, head, tail, parent=None):
        b = data.edit_bones.new(n)
        b.head, b.tail = head, tail
        b.parent = parent and data.edit_bones[parent]
    bone("Hips", (0, 0, 0), (0, 0, .1))
    for n, z, parent in (("Spine", .1, "Hips"), ("Chest", .2, "Spine"), ("Neck", .3, "Chest"), ("Head", .4, "Neck")):
        bone(n, (0, 0, z), (0, 0, z + .1), parent)
    for s, x in (("L", 1), ("R", -1)):
        for n, a, b, parent in (("Shoulder", .02, .1, "Chest"), ("UpperArm", .1, .3, f"Shoulder.{s}"),
                                ("LowerArm", .3, .5, f"UpperArm.{s}"), ("Hand", .5, .6, f"LowerArm.{s}")):
            bone(f"{n}.{s}", (x * a, 0, .3), (x * b, 0, .3), parent)
        for n, a, b, parent in (("UpperLeg", 0, -.3, "Hips"), ("LowerLeg", -.3, -.6, f"UpperLeg.{s}"), ("Foot", -.6, -.7, f"LowerLeg.{s}")):
            bone(f"{n}.{s}", (x * .1, 0, a), (x * .1, 0, b), parent)
    bpy.ops.object.mode_set(mode="OBJECT")
    return rig


def skin(obj, rig, weights=(("Hips", 1.0),), skip=0):
    ids = list(range(skip, len(obj.data.vertices)))
    for bone, w in weights:
        obj.vertex_groups.new(name=bone).add(ids, w, "REPLACE")
    obj.modifiers.new("Armature", "ARMATURE").object = rig
    return obj


def visemes(obj, names):
    obj.shape_key_add(name="Basis")
    for n in names:
        obj.shape_key_add(name=f"vrc.v_{n}").data[0].co.x += 0.001


def image(path, name):
    return sc.save_png(path, np.full((16, 16, 3), 0.5), name)


def clean(out):
    scene = sc.fresh_scene("Propre")
    coll = sc.new_collection(scene, "Avatar")
    mat = sc.material("Pelage", image=image(os.path.join(out, "textures", "pelage.png"), "pelage"))
    rig = skeleton(coll)
    body = skin(tube(coll, "Corps", [mat]), rig)
    visemes(body, VISEMES)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, "propre.blend"))


def defects(out):
    scene = sc.fresh_scene("Defauts")
    coll = sc.new_collection(scene, "Avatar")
    mat = sc.material("Uni", "#808080")
    rig = skeleton(coll)

    def case(name, **kw):
        return tube(coll, name, [mat], **kw)
    skin(case("Temoin"), rig)
    skin(case("SansUV", uv=False), rig)
    o = skin(case("UVEcrases"), rig)
    o.data.uv_layers[0].data.foreach_set("uv", np.full(len(o.data.loops) * 2, 0.5, dtype=np.float32))
    skin(case("SansPoids"), rig, skip=5)
    skin(case("PoidsFaibles"), rig, (("Hips", 0.5),))
    skin(case("CinqOs"), rig, [(b, 0.2) for b in ("Hips", "Spine", "Chest", "Neck", "Head")])
    case("SansArmature")
    skin(case("ArmatureVide"), None)
    skin(tube(coll, "SansMateriau"), rig)
    o = skin(case("Inversees"), rig)
    o.data.flip_normals()
    o = skin(case("Incoherentes"), rig)
    o.data.polygons[3].flip()
    o = skin(case("EchelleNegative"), rig)
    o.scale = (-1, 1, 1)
    o = skin(case("EchelleLibre"), rig)
    o.scale = (2, 2, 2)
    o = skin(case("Tournee"), rig)
    o.rotation_euler.x = 0.5
    o = skin(case("SilVide"), rig)
    visemes(o, VISEMES)
    o.data.shape_keys.key_blocks["vrc.v_sil"].data[0].co = o.data.vertices[0].co
    o = skin(case("VisemesIncomplets"), rig)
    visemes(o, VISEMES[:10])
    o = skin(case("SubdivEtCles"), rig)
    visemes(o, VISEMES)
    o.modifiers.new("Subdivision", "SUBSURF")
    lost = os.path.join(out, "textures", "perdue.png")
    o = skin(tube(coll, "TexturePerdue", [sc.material("Perdue", image=image(lost, "perdue"))]), rig)
    os.remove(lost)
    empty = sc.material("SansImage", "#ff0000")
    empty.node_tree.nodes.new("ShaderNodeTexImage")
    skin(tube(coll, "ImageNonAssignee", [empty]), rig)
    second = skeleton(coll, "Incomplete")
    bpy.context.view_layer.objects.active = second
    bpy.ops.object.mode_set(mode="EDIT")
    second.data.edit_bones.remove(second.data.edit_bones["Hand.R"])
    bpy.ops.object.mode_set(mode="OBJECT")
    second.pose.bones["Head"].rotation_mode = "XYZ"
    second.pose.bones["Head"].rotation_euler.x = 0.4
    bpy.context.view_layer.update()
    # Texte embarqué hostile : ne doit pas s'exécuter à l'ouverture avec --disable-autoexec.
    text = bpy.data.texts.new("piege.py")
    text.write("import bpy, os\nopen(os.path.join(os.path.dirname(bpy.data.filepath), 'PIEGE'), 'w').close()\n")
    text.use_module = True
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, "defauts.blend"))


def main():
    out = sc.new_output_dir(sc.script_args()[0])
    clean(out)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    defects(out)
    return 0


if __name__ == "__main__":
    sc.run(main)
