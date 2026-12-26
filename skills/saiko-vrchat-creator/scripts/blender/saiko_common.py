"""Fonctions partagées par les scripts Blender du skill (Blender 4.2+, numpy fourni par Blender)."""
import argparse
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector


class ToolError(Exception):
    """Erreur attendue, affichée sans trace Python."""


def script_args():
    """Arguments placés après « -- » dans la ligne de commande Blender."""
    return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def run(main):
    """Exécute main() ; renvoie un code de sortie exploitable, même en arrière-plan."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    code = 0
    try:
        code = main() or 0
    except ToolError as exc:
        print(f"ERREUR : {exc}", file=sys.stderr)
        code = 2
    except SystemExit as exc:  # argparse : --help ou argument invalide
        code = exc.code if isinstance(exc.code, int) else 2
    except Exception:
        import traceback
        traceback.print_exc()
        code = 1
    sys.stdout.flush()
    sys.stderr.flush()
    if bpy.app.background:
        os._exit(code)  # Blender ignore sinon le code de retour du script
    return code


def new_output_dir(path):
    """Crée un dossier de sortie neuf ; refuse d'écrire dans un dossier déjà rempli."""
    path = os.path.abspath(path)
    if os.path.isfile(path):
        raise ToolError(f"« {path} » est un fichier. Indiquer un dossier neuf avec --out.")
    if os.path.isdir(path) and os.listdir(path):
        raise ToolError(f"le dossier « {path} » n'est pas vide. Choisir un autre --out : rien n'est écrasé.")
    os.makedirs(path, exist_ok=True)
    return path


def hex_color(text):
    value = text.strip().lstrip("#")
    if len(value) != 6 or any(c not in "0123456789abcdefABCDEF" for c in value):
        raise argparse.ArgumentTypeError(f"couleur « {text} » invalide, format attendu #RRGGBB")
    return "#" + value.lower()


def rgb(hexa):
    """#RRGGBB vers trois valeurs sRGB entre 0 et 1."""
    return np.array([int(hexa[i:i + 2], 16) / 255 for i in (1, 3, 5)])


def linear(hexa):
    c = rgb(hexa)
    return tuple(np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)) + (1.0,)


def fresh_scene(name):
    """Scène vide. En arrière-plan sans fichier ouvert, retire aussi le cube par défaut."""
    if bpy.app.background and not bpy.data.filepath:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        scene.name = name
    else:
        scene = bpy.data.scenes.new(name)
        if bpy.context.window:
            bpy.context.window.scene = scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    return scene


def new_collection(scene, name):
    coll = bpy.data.collections.new(name)
    scene.collection.children.link(coll)
    return coll


def make_object(name, coll, verts, faces, uvs=None, mats=(), face_mats=None, smooth=True):
    """Crée un objet maillage. uvs : une paire (u, v) par coin de face, dans l'ordre des faces."""
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    if uvs is not None:
        layer = mesh.uv_layers.new(name="UVMap")
        layer.data.foreach_set("uv", np.asarray(uvs, dtype=np.float32).ravel())
    for m in mats:
        mesh.materials.append(m)
    if face_mats is not None:
        mesh.polygons.foreach_set("material_index", np.asarray(face_mats, dtype=np.int32))
    mesh.polygons.foreach_set("use_smooth", np.full(len(mesh.polygons), smooth))
    mesh.validate()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    coll.objects.link(obj)
    return obj


def loft(rings, cell=(0, 0, 1, 1), tip_start=None, tip_end=None):
    """Relie des anneaux de N points en une peau de quads. Renvoie sommets, faces, UV.

    Les UV se déroulent dans cell = (u0, v0, u1, v1), avec une couture sur le premier point.
    tip_start / tip_end ferment les extrémités par un éventail. Les faces sont orientées vers l'extérieur.
    """
    rings = np.asarray(rings, dtype=float)
    m, n = rings.shape[:2]
    u0, v0, u1, v1 = cell
    pad0 = 0.08 if tip_start is not None else 0.0
    pad1 = 0.92 if tip_end is not None else 1.0

    def uv(i, j):
        t = pad0 + (pad1 - pad0) * i / (m - 1)
        return (u0 + (u1 - u0) * j / n, v0 + (v1 - v0) * t)

    verts = list(rings.reshape(-1, 3))
    faces, coords = [], []

    def add(face, corner_uvs):
        faces.append(face)
        coords.append(corner_uvs)

    for i in range(m - 1):
        for j in range(n):
            k = (j + 1) % n
            add([i * n + j, i * n + k, (i + 1) * n + k, (i + 1) * n + j],
                [uv(i, j), uv(i, j + 1), uv(i + 1, j + 1), uv(i + 1, j)])
    for tip, row, t in ((tip_start, 0, 0.0), (tip_end, m - 1, 1.0)):
        if tip is None:
            continue
        verts.append(np.asarray(tip, dtype=float))
        centre = len(verts) - 1
        for j in range(n):
            k = (j + 1) % n
            cuv = (u0 + (u1 - u0) * (j + 0.5) / n, v0 + (v1 - v0) * t)
            if row == 0:
                add([centre, row * n + k, row * n + j], [cuv, uv(row, j + 1), uv(row, j)])
            else:
                add([centre, row * n + j, row * n + k], [cuv, uv(row, j), uv(row, j + 1)])
    verts = np.array(verts)
    if signed_volume(verts, faces) < 0:
        faces, coords = [f[::-1] for f in faces], [c[::-1] for c in coords]
    return verts, faces, [uv for corner_uvs in coords for uv in corner_uvs]


def signed_volume(verts, faces):
    """Volume signé autour du centre : positif quand les faces regardent vers l'extérieur."""
    v = np.asarray(verts, dtype=float)
    v = v - v.mean(0)
    tris = np.array([(f[0], f[i], f[i + 1]) for f in faces for i in range(1, len(f) - 1)])
    return float(np.einsum("ij,ij->i", v[tris[:, 0]], np.cross(v[tris[:, 1]], v[tris[:, 2]])).sum() / 6)


def material(name, color=None, image=None, roughness=0.75, emission=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = roughness
    if color:
        bsdf.inputs["Base Color"].default_value = linear(color)
        mat.diffuse_color = linear(color)
        if emission:
            bsdf.inputs["Emission Color"].default_value = linear(color)
            bsdf.inputs["Emission Strength"].default_value = emission
    if image:
        tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
        tex.image = image
        tex.location = (-350, 250)
        mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def triangle_count(objects):
    """Triangles après modificateurs, sans toucher aux données d'origine."""
    deps = bpy.context.evaluated_depsgraph_get()
    total = 0
    for obj in objects:
        if obj.type != "MESH":
            continue
        ev = obj.evaluated_get(deps)
        mesh = ev.to_mesh()
        mesh.calc_loop_triangles()
        total += len(mesh.loop_triangles)
        ev.to_mesh_clear()
    return total


def setup_render(scene, size, engine="AUTO"):
    names = {"EEVEE": ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"), "CYCLES": ("CYCLES",)}
    for candidate in names.get(engine, names["EEVEE"] + names["CYCLES"]):
        try:
            scene.render.engine = candidate
            break
        except TypeError:
            continue
    else:
        raise ToolError(f"moteur de rendu {engine} indisponible")
    if scene.render.engine == "CYCLES":
        scene.cycles.samples = 16
        scene.cycles.device = "CPU"
    scene.render.resolution_x = scene.render.resolution_y = size
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "Standard"
    world = bpy.data.worlds.new("Saiko_Monde")
    world.use_nodes = True
    back = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    back.inputs["Color"].default_value = (0.62, 0.66, 0.72, 1)
    back.inputs["Strength"].default_value = 0.65
    scene.world = world


def add_light(coll, name, direction, energy, center, distance):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = energy * distance ** 2
    data.size = distance * 0.8
    obj = bpy.data.objects.new(name, data)
    d = Vector(direction).normalized()
    obj.location = Vector(center) + d * distance
    obj.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    coll.objects.link(obj)


VIEWS = {"face": (0, -1, 0), "profil": (-1, 0, 0), "trois-quarts": (-0.72, -1, 0.22), "dos": (0, 1, 0)}


def render_views(scene, coll, center, extent, folder, views, size=900, engine="AUTO", suffix=""):
    """Rendus orthographiques cadrés à l'identique, donc comparables entre eux."""
    if not scene.world:
        setup_render(scene, size, engine)
        add_light(coll, "Lumiere_principale", (-0.8, -1.2, 1.1), 14, center, extent * 3)
        add_light(coll, "Lumiere_appoint", (1.2, -0.8, 0.3), 6, center, extent * 3)
        add_light(coll, "Lumiere_contour", (0.3, 1.2, 1.0), 9, center, extent * 3)
    os.makedirs(folder, exist_ok=True)
    paths = []
    for view in views:
        name = f"Camera_{view}"
        cam = bpy.data.objects.get(name)
        if cam is None:
            data = bpy.data.cameras.new(name)
            data.type = "ORTHO"
            cam = bpy.data.objects.new(name, data)
            coll.objects.link(cam)
        cam.data.ortho_scale = extent * 1.12
        cam.data.clip_start = extent * 0.01
        cam.data.clip_end = extent * 20
        d = Vector(VIEWS[view]).normalized()
        cam.location = Vector(center) + d * extent * 5
        cam.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
        scene.camera = cam
        path = os.path.join(folder, f"{view}{suffix}.png")
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True, scene=scene.name)
        if not os.path.isfile(path):
            raise ToolError(f"le rendu « {view} » n'a pas été écrit")
        paths.append(path)
    return paths


def save_png(path, pixels, name=None):
    """Écrit un tableau (hauteur, largeur, 3) sRGB 0-1, ligne 0 en bas, et renvoie l'image Blender."""
    h, w = pixels.shape[:2]
    data = np.ones((h, w, 4), dtype=np.float32)
    data[..., :3] = np.clip(pixels, 0, 1)
    img = bpy.data.images.new(name or os.path.basename(path), w, h, alpha=False)
    img.pixels.foreach_set(data.ravel())
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    img.source = "FILE"
    return img


def load_pixels(path):
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    data = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(data)
    bpy.data.images.remove(img)
    return data.reshape(h, w, 4)[..., :3]


def bake_pattern(objects, size, color_at, margin=8, background=(0.5, 0.5, 0.5)):
    """Peint une texture à partir d'une fonction de la position 3D.

    Les deux côtés d'une couture UV partagent les mêmes positions 3D : ils reçoivent donc la même
    couleur, et le motif traverse la couture. color_at(points, nom_objet) renvoie des couleurs sRGB.
    """
    canvas = np.tile(np.asarray(background, dtype=float), (size, size, 1))
    filled = np.zeros((size, size), dtype=bool)
    for obj in objects:
        mesh = obj.data
        if not mesh.uv_layers:
            raise ToolError(f"« {obj.name} » n'a pas de carte UV")
        mesh.calc_loop_triangles()
        nl, nt = len(mesh.loops), len(mesh.loop_triangles)
        co = np.empty(len(mesh.vertices) * 3)
        mesh.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        uv = np.empty(nl * 2)
        mesh.uv_layers.active.data.foreach_get("uv", uv)
        uv = uv.reshape(-1, 2)
        tl, tv = np.empty(nt * 3, dtype=np.int32), np.empty(nt * 3, dtype=np.int32)
        mesh.loop_triangles.foreach_get("loops", tl)
        mesh.loop_triangles.foreach_get("vertices", tv)
        rows, cols, points = [], [], []
        for t_uv, t_co in zip(uv[tl].reshape(-1, 3, 2) * size - 0.5, co[tv].reshape(-1, 3, 3)):
            lo = np.maximum(np.floor(t_uv.min(0)).astype(int), 0)
            hi = np.minimum(np.ceil(t_uv.max(0)).astype(int), size - 1)
            if (hi < lo).any():
                continue
            a, b, c = t_uv
            det = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
            if abs(det) < 1e-12:
                continue
            x, y = np.meshgrid(np.arange(lo[0], hi[0] + 1), np.arange(lo[1], hi[1] + 1))
            w1 = ((x - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (y - a[1])) / det
            w2 = ((b[0] - a[0]) * (y - a[1]) - (x - a[0]) * (b[1] - a[1])) / det
            inside = (w1 >= -1e-6) & (w2 >= -1e-6) & (w1 + w2 <= 1 + 1e-6)
            if inside.any():
                w1, w2 = w1[inside, None], w2[inside, None]
                rows.append(y[inside])
                cols.append(x[inside])
                points.append(t_co[0] * (1 - w1 - w2) + t_co[1] * w1 + t_co[2] * w2)
        if rows:
            r, c = np.concatenate(rows), np.concatenate(cols)
            canvas[r, c] = color_at(np.concatenate(points), obj.name)
            filled[r, c] = True
    return dilate(canvas, filled, margin)


def dilate(canvas, filled, margin):
    """Étend les îlots de margin pixels, contre les liserés aux coutures et dans les mipmaps."""
    canvas, filled = canvas.copy(), filled.copy()
    for _ in range(margin):
        total, count = np.zeros_like(canvas), np.zeros(filled.shape)
        for axis, step in ((0, 1), (0, -1), (1, 1), (1, -1)):
            near = np.roll(filled, step, axis)
            total += np.roll(canvas, step, axis) * near[..., None]
            count += near
        grow = ~filled & (count > 0)
        if not grow.any():
            break
        canvas[grow] = total[grow] / count[grow][:, None]
        filled |= grow
    return canvas


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def rotation(axis, degrees):
    a = math.radians(degrees)
    c, s = math.cos(a), math.sin(a)
    return np.array({"X": [[1, 0, 0], [0, c, -s], [0, s, c]],
                     "Y": [[c, 0, s], [0, 1, 0], [-s, 0, c]],
                     "Z": [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[axis])
