"""Peint un motif défini dans l'espace 3D, pour qu'il traverse les coutures UV sans raccord.

Sans --object, crée un buste d'exercice avec coutures. Avec --object, travaille sur une copie du maillage
du fichier ouvert ; le .blend d'origine n'est jamais enregistré.

Exemples
  blender -b --factory-startup --python paint_pattern.py -- --out sortie/motif
  blender -b --factory-startup --python paint_pattern.py -- --method uv --out sortie/motif-casse
  blender -b --disable-autoexec corps.blend --python paint_pattern.py -- --object Corps --pattern motif.json --out sortie/corps

Fichier de motif : voir examples/motif-asymetrique.json. Formes : « ellipsoid » (center, radius) et
« band » (axis x/y/z, from, to), en mètres dans le repère local de l'objet. L'ordre compte.
"""
import argparse
import json
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import saiko_common as sc  # noqa: E402

DEFAULT_PATTERN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "examples", "motif-asymetrique.json")


def load_pattern(path):
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        data["base"] = sc.hex_color(data["base"])
        for s in data["shapes"]:
            s["color"] = sc.hex_color(s["color"])
            if s["type"] == "ellipsoid":
                if len(s["center"]) != 3 or len(s["radius"]) != 3 or min(s["radius"]) <= 0:
                    raise ValueError("center et radius demandent trois nombres, radius positif")
            elif s["type"] == "band":
                if s["axis"] not in "xyz" or s["from"] >= s["to"]:
                    raise ValueError("band demande axis x, y ou z et from < to")
            else:
                raise ValueError(f"type inconnu « {s['type']} »")
        return data
    except (OSError, ValueError, KeyError, TypeError, argparse.ArgumentTypeError) as exc:
        raise sc.ToolError(f"motif illisible ({path}) : {type(exc).__name__} {exc}")


def pattern_colors(pattern):
    def paint(p, _name):
        col = np.tile(sc.rgb(pattern["base"]), (len(p), 1))
        for s in pattern["shapes"]:
            soft, wobble = s.get("softness", 0.04), s.get("wobble", 0.0)
            wave = wobble * (np.sin(p[:, 0] * 41) + np.sin(p[:, 1] * 37 + 1) + np.sin(p[:, 2] * 43 + 2)) / 3
            if s["type"] == "ellipsoid":
                d = np.sqrt((((p - np.array(s["center"])) / np.array(s["radius"])) ** 2).sum(1)) + wave
            else:
                mid, half = (s["from"] + s["to"]) / 2, (s["to"] - s["from"]) / 2
                d = np.abs(p[:, "xyz".index(s["axis"])] - mid) / half + wave
            w = (1 - sc.smoothstep(1 - soft, 1 + soft, d))[:, None]
            col = col * (1 - w) + sc.rgb(s["color"]) * w
        return col
    return paint


def practice_torso(coll):
    """Buste fermé en deux coques UV, avant et arrière, pour que le motif rencontre une vraie couture."""
    profile = [(0.90, 0.125, 0.095), (0.97, 0.135, 0.10), (1.04, 0.115, 0.085), (1.12, 0.125, 0.09), (1.20, 0.15, 0.10),
               (1.27, 0.155, 0.10), (1.32, 0.12, 0.08), (1.36, 0.06, 0.055), (1.42, 0.055, 0.05)]
    seg, rows = 24, len(profile)
    rings = [[(w * np.cos(a), d * np.sin(a), z) for a in np.linspace(0, 2 * np.pi, seg, endpoint=False)] for z, w, d in profile]
    verts = [p for ring in rings for p in ring] + [(0, 0, profile[0][0] - 0.02), (0, 0, profile[-1][0] + 0.01)]
    faces, uvs = [], []

    def uv(i, j, back):
        # Dos : j de 0 à 12. Face avant : j de 12 à 24. Chaque coque occupe une moitié de la texture.
        t = (j - (0 if back else 12)) / 12
        spread = profile[i][1] / 0.155
        return ((0.25 if back else 0.75) + (0.5 - t) * 0.42 * spread, 0.10 + 0.80 * i / (rows - 1))
    for i in range(rows - 1):
        for j in range(seg):
            k, back = (j + 1) % seg, j < 12
            faces.append([i * seg + j, i * seg + k, (i + 1) * seg + k, (i + 1) * seg + j])
            uvs += [uv(i, j, back), uv(i, j + 1, back), uv(i + 1, j + 1, back), uv(i + 1, j, back)]
    for j in range(seg):
        k, back = (j + 1) % seg, j < 12
        cx = 0.25 if back else 0.75
        faces.append([rows * seg, k, j])
        uvs += [(cx, 0.03), uv(0, j + 1, back), uv(0, j, back)]
        faces.append([rows * seg + 1, (rows - 1) * seg + j, (rows - 1) * seg + k])
        uvs += [(cx, 0.97), uv(rows - 1, j, back), uv(rows - 1, j + 1, back)]
    return sc.make_object("Buste_exercice", coll, verts, faces, uvs)


def mesh_uv(mesh):
    uv = np.empty(len(mesh.loops) * 2)
    mesh.uv_layers.active.data.foreach_get("uv", uv)
    return uv.reshape(-1, 2)


def seams(mesh):
    """Arêtes partagées dont les UV diffèrent : (positions 3D, uv côté A, uv côté B), deux extrémités chacune."""
    uv, sides = mesh_uv(mesh), {}
    for poly in mesh.polygons:
        loops = list(poly.loop_indices)
        for a, b in zip(loops, loops[1:] + loops[:1]):
            va, vb = mesh.loops[a].vertex_index, mesh.loops[b].vertex_index
            pair = (uv[a], uv[b]) if va < vb else (uv[b], uv[a])
            sides.setdefault((min(va, vb), max(va, vb)), []).append(pair)
    return [([np.array(mesh.vertices[v].co) for v in key], *s) for key, s in sides.items()
            if len(s) == 2 and max(np.abs(s[0][0] - s[1][0]).max(), np.abs(s[0][1] - s[1][1]).max()) > 1e-5]


def seam_gap(mesh, canvas, paint, samples=9):
    """Deux mesures lues dans la texture finale : écart entre les côtés d'une couture, écart avec le motif exact.

    La première seule ne suffit pas : deux îlots symétriques peuvent se tromper de la même façon.
    """
    size = canvas.shape[0]
    gaps, errors = [], []

    def read(uv):
        x, y = uv * size - 0.5
        x0, y0 = int(np.floor(x)), int(np.floor(y))
        fx, fy = x - x0, y - y0
        at = lambda i, j: canvas[min(max(j, 0), size - 1), min(max(i, 0), size - 1)]  # noqa: E731
        return (at(x0, y0) * (1 - fx) + at(x0 + 1, y0) * fx) * (1 - fy) + (at(x0, y0 + 1) * (1 - fx) + at(x0 + 1, y0 + 1) * fx) * fy
    for (p0, p1), (a0, a1), (b0, b1) in seams(mesh):
        for t in np.linspace(0.05, 0.95, samples):
            a, b = read(a0 * (1 - t) + a1 * t), read(b0 * (1 - t) + b1 * t)
            exact = paint((p0 * (1 - t) + p1 * t)[None], "")[0]
            gaps.append(np.abs(a - b).max())
            errors.append(max(np.abs(a - exact).max(), np.abs(b - exact).max()))
    return np.array(gaps), np.array(errors)


def uv_guide(mesh, size):
    canvas = np.ones((size, size, 3))
    uv = mesh_uv(mesh)
    for poly in mesh.polygons:
        pts = uv[list(poly.loop_indices)] * size
        for a, b in zip(pts, np.roll(pts, -1, 0)):
            n = int(max(np.abs(b - a).max() * 1.5, 2))
            xy = np.clip((a + (b - a) * np.linspace(0, 1, n)[:, None]).astype(int), 0, size - 1)
            canvas[xy[:, 1], xy[:, 0]] = 0.15
    return canvas


def checker(size, cells=16):
    grid = (np.indices((size, size)) * cells // size).sum(0) % 2
    canvas = np.where(grid[..., None], 0.85, 0.25) * np.ones(3)
    canvas[: size // cells, : size // cells] = (0.8, 0.2, 0.2)  # repère : coin bas gauche
    return canvas


def stretch(mesh):
    """Rapport aire UV / aire 3D par face, ramené à la médiane : 1 = densité uniforme."""
    uv, ratios = mesh_uv(mesh), []
    for poly in mesh.polygons:
        p = uv[list(poly.loop_indices)]
        x, y = p.T
        area = abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))) / 2
        if poly.area > 1e-12 and area > 0:
            ratios.append(area / poly.area)
    ratios = np.array(ratios) / np.median(ratios)
    return {"densite_min": round(float(ratios.min()), 3), "densite_max": round(float(ratios.max()), 3)}


def main():
    p = argparse.ArgumentParser(prog="paint_pattern.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", required=True, help="dossier de sortie neuf")
    p.add_argument("--object", help="maillage du fichier ouvert ; sinon buste d'exercice")
    p.add_argument("--pattern", default=DEFAULT_PATTERN, help="fichier JSON du motif")
    p.add_argument("--method", choices=("3d", "uv"), default="3d",
                   help="3d : motif continu ; uv : motif peint à plat, pour observer la coupure (exercice)")
    p.add_argument("--size", type=int, default=1024, choices=(256, 512, 1024, 2048, 4096))
    p.add_argument("--margin", type=int, help="marge autour des îlots en pixels (défaut : size / 85)")
    p.add_argument("--engine", choices=("AUTO", "EEVEE", "CYCLES"), default="AUTO")
    p.add_argument("--no-render", action="store_true")
    args = p.parse_args(sc.script_args())
    pattern = load_pattern(args.pattern)
    if args.object:
        src = bpy.data.objects.get(args.object)
        if src is None or src.type != "MESH":
            raise sc.ToolError(f"« {args.object} » n'est pas un maillage de ce fichier")
        if not src.data.uv_layers:
            raise sc.ToolError(f"« {args.object} » n'a pas d'UV : le déplier avant de peindre")
        out = sc.new_output_dir(args.out)
        mesh = src.data.copy()
        scene = bpy.data.scenes.new("Saiko_Motif")
        if bpy.context.window:
            bpy.context.window.scene = scene
        coll = sc.new_collection(scene, "Motif")
        obj = bpy.data.objects.new(src.name + "_motif", mesh)
        coll.objects.link(obj)
    else:
        out = sc.new_output_dir(args.out)
        scene = sc.fresh_scene("Saiko_Motif")
        coll = sc.new_collection(scene, "Motif")
        obj = practice_torso(coll)
    mesh, size = obj.data, args.size
    margin = args.margin if args.margin is not None else max(2, size // 85)
    paint = pattern_colors(pattern)
    if args.method == "uv":
        # Erreur classique : le motif est dessiné sur l'image, sans tenir compte des coutures.
        co = np.array([v.co for v in mesh.vertices])
        low, high = co.min(0), co.max(0)
        yy, xx = np.indices((size, size)) / size
        flat = np.stack([low[0] + (high[0] - low[0]) * xx, np.full_like(xx, low[1]), low[2] + (high[2] - low[2]) * yy], -1)
        canvas = paint(flat.reshape(-1, 3), obj.name).reshape(size, size, 3)
    else:
        canvas = sc.bake_pattern([obj], size, paint, margin=margin, background=sc.rgb(pattern["base"]))
    tex = os.path.join(out, "textures")
    image = sc.save_png(os.path.join(tex, "T_Motif_Couleur.png"), canvas)
    sc.save_png(os.path.join(tex, "guide_uv.png"), uv_guide(mesh, size))
    sc.save_png(os.path.join(tex, "damier.png"), checker(size))
    mesh.materials.clear()
    mesh.materials.append(sc.material("M_Motif", image=image))
    mesh.polygons.foreach_set("material_index", np.zeros(len(mesh.polygons), dtype=np.int32))
    gaps, errors = seam_gap(mesh, canvas, paint)
    report = {"outil": "paint_pattern", "blender": bpy.app.version_string, "methode": args.method, "taille": size, "marge": margin,
              "points_de_couture": len(gaps),
              "ecart_couture_moyen": round(float(gaps.mean()), 4) if len(gaps) else None,
              "ecart_couture_max": round(float(gaps.max()), 4) if len(gaps) else None,
              "erreur_bord_max": round(float(errors.max()), 4) if len(errors) else None, "etirement_uv": stretch(mesh)}
    with open(os.path.join(out, "resultat.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    if not args.no_render:
        studio = sc.new_collection(scene, "Studio_rendu")
        co = np.array([obj.matrix_world @ v.co for v in mesh.vertices])
        center, extent = (co.min(0) + co.max(0)) / 2, float(np.ptp(co, axis=0).max())
        sc.render_views(scene, studio, tuple(center), extent, os.path.join(out, "rendus"), ("face", "profil", "trois-quarts", "dos"), 700, args.engine)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, "motif.blend"), compress=True, relative_remap=True)
    print(f"Écart de couleur aux coutures (0 à 1) : moyen {report['ecart_couture_moyen']}, maximal {report['ecart_couture_max']}")
    print(f"Écart maximal avec le motif exact au bord des îlots : {report['erreur_bord_max']}")
    print(f"Fichiers : {out}")


if __name__ == "__main__":
    sc.run(main)
