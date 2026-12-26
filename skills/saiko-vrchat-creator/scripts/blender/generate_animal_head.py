"""Génère une tête animale stylisée éditable, texturée, avec trois rendus orthographiques.

La géométrie part d'un cube subdivisé et de profils simples : aucun modèle externe. Le résultat est un
volume de départ propre, pas un avatar fini : ni bouche ouvrante, ni rig, ni visèmes.

Exemples
  blender -b --factory-startup --python generate_animal_head.py -- --out sortie/renard
  blender -b --factory-startup --python generate_animal_head.py -- --params renard.json --out sortie/r2
  blender -b --factory-startup --python generate_animal_head.py -- --params renard.json --muzzle-width 1.4 --out sortie/r3

Le dossier --out doit être neuf ou vide.
"""
import argparse
import json
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import saiko_common as sc  # noqa: E402

DEFAULTS = {
    "name": "Tete", "head_height": 0.24,
    "muzzle_width": 1.0, "muzzle_length": 1.0,
    "ear_tilt": 16.0, "ear_tilt_right": None, "ear_fold": 0.0, "ear_fold_right": None, "ear_size": 1.0,
    "eye_size": 1.0,
    "color_main": "#d9692b", "color_light": "#fbf1e2", "color_dark": "#3a2622",
    "color_iris": "#3f9f8c", "color_patch": None,
    "texture_size": 1024,
}
RANGES = {
    "head_height": (0.05, 3.0), "muzzle_width": (0.6, 1.6), "muzzle_length": (0.4, 1.6),
    "ear_tilt": (-10, 60), "ear_tilt_right": (-10, 60), "ear_fold": (0, 120), "ear_fold_right": (0, 120),
    "ear_size": (0.5, 1.6), "eye_size": (0.6, 1.4), "texture_size": (128, 4096),
}


def parse(argv):
    p = argparse.ArgumentParser(prog="generate_animal_head.py", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", required=True, help="dossier de sortie neuf")
    p.add_argument("--params", help="fichier JSON de paramètres ; les options ci-dessous le remplacent")
    p.add_argument("--name", help="nom de la collection (défaut : Tete)")
    p.add_argument("--head-height", type=float, help="hauteur du crâne en mètres, sans les oreilles (0.24)")
    p.add_argument("--muzzle-width", type=float, help="largeur du museau, 0.6 à 1.6 (1.0)")
    p.add_argument("--muzzle-length", type=float, help="longueur du museau, 0.4 à 1.6 (1.0)")
    p.add_argument("--ear-tilt", type=float, help="inclinaison des oreilles vers l'extérieur, en degrés (16)")
    p.add_argument("--ear-tilt-right", type=float, help="inclinaison propre à l'oreille droite")
    p.add_argument("--ear-fold", type=float, help="pli de la pointe vers l'avant, en degrés (0)")
    p.add_argument("--ear-fold-right", type=float, help="pli propre à l'oreille droite")
    p.add_argument("--ear-size", type=float, help="taille des oreilles, 0.5 à 1.6 (1.0)")
    p.add_argument("--eye-size", type=float, help="taille des yeux, 0.6 à 1.4 (1.0)")
    for key, text in (("main", "pelage principal"), ("light", "museau et joues"), ("dark", "pointes et truffe"),
                      ("iris", "iris"), ("patch", "tache asymétrique autour de l'œil gauche du personnage")):
        p.add_argument(f"--color-{key}", type=sc.hex_color, help=f"{text}, #RRGGBB")
    p.add_argument("--texture-size", type=int, help="côté de la texture en pixels (1024)")
    p.add_argument("--render-size", type=int, default=900, help="côté des rendus en pixels")
    p.add_argument("--engine", choices=("AUTO", "EEVEE", "CYCLES"), default="AUTO",
                   help="CYCLES (CPU) si aucun GPU n'est disponible")
    p.add_argument("--no-render", action="store_true", help="ne pas produire les vues")
    args = p.parse_args(argv)
    params = dict(DEFAULTS)
    if args.params:
        try:
            with open(args.params, encoding="utf-8") as f:
                loaded = json.load(f)
        except (OSError, ValueError) as exc:
            raise sc.ToolError(f"paramètres illisibles : {exc}")
        unknown = sorted(set(loaded) - set(DEFAULTS))
        if unknown:
            raise sc.ToolError(f"paramètres inconnus dans {args.params} : {', '.join(unknown)}")
        params.update(loaded)
    params.update({k: v for k, v in vars(args).items() if k in DEFAULTS and v is not None})
    for key, (low, high) in RANGES.items():
        value = params[key]
        if value is None:
            continue
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not low <= value <= high:
            raise sc.ToolError(f"{key} = {value!r} hors limites, attendu entre {low} et {high}")
    params["texture_size"] = int(params["texture_size"])
    for key in [k for k in DEFAULTS if k.startswith("color_")]:
        if params[key] is not None:
            try:
                params[key] = sc.hex_color(str(params[key]))
            except argparse.ArgumentTypeError as exc:
                raise sc.ToolError(f"{key} : {exc}")
    return args, params


# --- Géométrie, en unités « tête » : crâne de rayon 1 environ, visage vers -Y, Z en haut ----------------

def skull_shape(p, prm):
    """Déforme une sphère unité en crâne avec museau, joues et arcades."""
    x, y, z = p.T
    front = sc.smoothstep(0.05, 0.75, -y)
    mw, ml = prm["muzzle_width"], prm["muzzle_length"]
    q = np.stack([x * 1.02, y * 0.90, z * 0.92], 1)
    cheeks = np.exp(-((np.abs(x) - 0.80) ** 2 / 0.10 + (z + 0.28) ** 2 / 0.13 + (y + 0.25) ** 2 / 0.30))
    q[:, 0] += np.sign(x) * 0.17 * cheeks
    q[:, 2] -= 0.05 * cheeks
    d = np.sqrt((x / (0.56 * mw)) ** 2 + ((z + 0.27) / 0.46) ** 2)
    snout = (1 - sc.smoothstep(0.30, 1.15, d)) * front
    q[:, 1] -= 0.60 * ml * snout
    taper = 0.20 * sc.smoothstep(0.35, 1.0, snout)
    q[:, 0] *= 1 - taper
    q[:, 2] += (-0.30 - q[:, 2]) * taper * 0.9
    brow = np.exp(-((np.abs(x) - 0.40) ** 2 / 0.05 + (z - 0.42) ** 2 / 0.03)) * front
    q[:, 1] -= 0.07 * brow
    socket = np.exp(-((np.abs(x) - 0.45) ** 2 / 0.035 + (z - 0.08) ** 2 / 0.05)) * front
    q[:, 1] += 0.09 * socket
    return q


def build_head(prm, coll, mat, n=10):
    """Cube subdivisé n × n par face, projeté en sphère puis sculpté par skull_shape."""
    axes = [((1, 0, 0), (0, 0, 1), (0, -1, 0)), ((-1, 0, 0), (0, 0, 1), (0, 1, 0)),
            ((0, 1, 0), (0, 0, 1), (1, 0, 0)), ((0, -1, 0), (0, 0, 1), (-1, 0, 0)),
            ((1, 0, 0), (0, 1, 0), (0, 0, 1)), ((1, 0, 0), (0, -1, 0), (0, 0, -1))]
    index, pts, faces, uvs = {}, [], [], []
    for f, (u, v, w) in enumerate(axes):
        u, v, w = map(np.array, (u, v, w))
        cell_u, cell_v = f % 4, f // 4

        def vert(i, j):
            key = tuple(np.rint((w * n + u * (2 * i - n) + v * (2 * j - n))).astype(int))
            if key not in index:
                c = np.array(key) / n
                s = np.tan(c * np.pi / 4)  # répartition plus régulière qu'une simple normalisation
                index[key] = len(pts)
                pts.append(s / np.linalg.norm(s))
            return index[key]

        def coord(i, j):
            g = 0.03
            return ((cell_u + g + (1 - 2 * g) * i / n) / 4, (cell_v + g + (1 - 2 * g) * j / n) / 2)

        for i in range(n):
            for j in range(n):
                corners = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                faces.append([vert(*c) for c in corners])
                uvs += [coord(*c) for c in corners]
    verts = skull_shape(np.array(pts), prm)
    obj = sc.make_object("Crane", coll, verts, faces, uvs, [mat])
    sub = obj.modifiers.new("Subdivision", "SUBSURF")
    sub.levels = sub.render_levels = 1
    return obj


def build_ear(prm, coll, mat, side):
    """side = 1 : gauche du personnage (+X) ; -1 : droite."""
    right = side < 0
    tilt = prm["ear_tilt_right"] if right and prm["ear_tilt_right"] is not None else prm["ear_tilt"]
    fold = prm["ear_fold_right"] if right and prm["ear_fold_right"] is not None else prm["ear_fold"]
    size = prm["ear_size"]
    rows, seg = 12, 20
    rings, tip = [], None
    pos, angle = np.array([0.0, 0.0]), 0.0  # (y, z) le long de l'axe de l'oreille
    length = 1.15 * size
    for r in range(rows + 1):
        t = r / rows
        width = 0.40 * size * (1 - t) ** 0.72 * (1 + 0.35 * t)
        depth = 0.24 * size * (1 - t) ** 0.8
        cy, sy = np.cos(np.radians(angle)), np.sin(np.radians(angle))
        ring = []
        for s in range(seg):
            a = 2 * np.pi * s / seg
            x = width * np.cos(a)
            bulge = depth * np.sin(a) if np.sin(a) >= 0 else -depth * 0.62 * np.sin(a)
            ring.append((x, pos[0] + bulge * cy, pos[1] + bulge * sy))
        if t < 1:
            rings.append(ring)
        else:
            tip = (0, pos[0], pos[1])
        angle += fold / rows * 2.2 * float(sc.smoothstep(0.35, 0.6, t)) if fold else 0
        a = np.radians(angle)
        pos = pos + np.array([-np.sin(a), np.cos(a)]) * length / rows
    cell_u = 2 if side > 0 else 3
    g = 0.02
    cell = ((cell_u + g) / 4, 0.5 + g / 2, (cell_u + 1 - g) / 4, 1 - g / 2)
    base = np.mean(rings[0], axis=0)
    verts, faces, uvs = sc.loft(rings, cell, tip_start=base, tip_end=tip)
    local = verts.copy()
    # Mêmes oreilles des deux côtés, puis rotation propre à chaque côté.
    m = sc.rotation("Y", side * tilt) @ sc.rotation("Z", side * -18) @ sc.rotation("X", 6)
    verts = verts @ m.T + np.array([side * 0.52, 0.10, 0.52])
    obj = sc.make_object("Oreille.L" if side > 0 else "Oreille.R", coll, verts, faces, uvs, [mat])
    # Hauteur et face de l'oreille, mémorisées pour la peinture : indépendantes du pli et de l'inclinaison.
    height = np.concatenate([np.repeat(np.arange(rows) / rows, seg), [0.0, 1.0]])
    inner = np.concatenate([np.tile([1.0 if np.sin(2 * np.pi * s / seg) < -0.05 else 0.0 for s in range(seg)], rows), [0, 0]])
    rim = np.concatenate([np.tile([abs(np.cos(2 * np.pi * s / seg)) for s in range(seg)], rows), [1, 1]])
    return obj, dict(height=height, inner=inner, rim=rim, local=local)


def eye_frame(prm, side):
    """Position, orientation et demi-axes de l'œil. L'axe local -Y regarde devant."""
    s = 0.27 * prm["eye_size"]
    m = sc.rotation("Z", side * 24) @ sc.rotation("X", -4) @ sc.rotation("Y", side * -12)
    return np.array([side * 0.43, -0.75, 0.10]), m, np.array([s, s * 0.52, s * 1.12])


def build_eye(prm, coll, mats, side):
    centre, m, axes = eye_frame(prm, side)
    seg, angles = 28, [5, 11, 18, 26, 34, 41, 52, 66, 82, 100, 120, 145]
    rings = [[(np.sin(np.radians(a)) * np.cos(t), -np.cos(np.radians(a)), np.sin(np.radians(a)) * np.sin(t))
              for t in np.linspace(0, 2 * np.pi, seg, endpoint=False)] for a in angles]
    verts, faces, uvs = sc.loft(rings, tip_start=(0, -1, 0), tip_end=(0, 1, 0))
    verts = (verts * axes) @ m.T + centre
    # Pupille jusqu'à 18°, iris jusqu'à 41°, blanc au-delà.
    ring_mat = [0 if a <= 18 else 1 if a <= 41 else 2 for a in angles[1:]]
    face_mats = [ring_mat[i // seg] for i in range(seg * (len(angles) - 1))] + [0] * seg + [2] * seg
    name = "L" if side > 0 else "R"
    eye = sc.make_object(f"Oeil.{name}", coll, verts, faces, uvs, mats[:3], face_mats)
    # Reflet : petite pastille bombée posée sur la cornée.
    r2 = [[(0.17 * k * np.cos(t), 0.17 * k * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 14, endpoint=False)]
          for k in (1.0, 0.6)]

    def dome(px, pz, lift):
        px, pz = px - 0.22, pz + 0.30
        return (px, -np.sqrt(max(0, 1 - px * px - pz * pz)) * lift, pz)
    rings = [[dome(px, pz, 1.015 if i == 0 else 1.035) for px, pz in ring] for i, ring in enumerate(r2)]
    verts, faces, uvs = sc.loft(rings, tip_end=dome(0, 0, 1.045))
    verts = (verts * axes) @ m.T + centre
    sc.make_object(f"Reflet.{name}", coll, verts, faces, uvs, [mats[3]])
    return eye


LID = {"upper": {"Basis": 40, "Blink": -6, "Happy": 26, "Wide": 56},
       "lower": {"Basis": -46, "Blink": -8, "Happy": -8, "Wide": -58}}


def lid_verts(prm, side, pose, rows=7, cols=20):
    """Paupières : bandes de sphère qui tournent autour de l'axe des coins de l'œil."""
    centre, m, axes = eye_frame(prm, side)
    out = []
    for lid, back in (("upper", 112), ("lower", -112)):
        edge = LID[lid][pose]
        for r in range(rows + 2):
            radius = 1.10 if r else 1.0  # rang 0 : rebord replié contre l'œil, donne l'épaisseur
            phi = np.radians(edge + (back - edge) * max(0, r - 1) / rows)
            for c in range(cols + 1):
                a = np.radians(4 + 172 * c / cols)
                out.append((radius * np.cos(a), -radius * np.sin(a) * np.cos(phi), radius * np.sin(a) * np.sin(phi)))
    return (np.array(out) * axes) @ m.T + centre


def build_lids(prm, coll, mat, side, rows=7, cols=20):
    faces, uvs, mats = [], [], []
    stride, per_lid = cols + 1, (rows + 2) * (cols + 1)
    for lid in (0, 1):
        for r in range(rows + 1):
            for c in range(cols):
                a = lid * per_lid + r * stride + c
                quad = [a, a + 1, a + 1 + stride, a + stride]
                uv = [((c + i) / cols, (lid + (r + j) / (rows + 1)) / 2) for i, j in ((0, 0), (1, 0), (1, 1), (0, 1))]
                if lid == 0:
                    quad, uv = quad[::-1], uv[::-1]
                faces.append(quad)
                uvs += uv
                mats.append(1 if r < 2 else 0)
    name = "L" if side > 0 else "R"
    obj = sc.make_object(f"Paupieres.{name}", coll, lid_verts(prm, side, "Basis"), faces, uvs, mat, mats)
    obj.shape_key_add(name="Basis", from_mix=False)
    for pose in ("Blink", "Happy", "Wide"):
        key = obj.shape_key_add(name=f"{pose}.{name}", from_mix=False)
        key.data.foreach_set("co", lid_verts(prm, side, pose).ravel())
        key.value = 0
    return obj


def surface(obj, x, z):
    """Point de la surface vu de face en (x, z), ou None."""
    hit, loc, normal, _ = obj.ray_cast(Vector((x, -10, z)), Vector((0, 1, 0)))
    return (np.array(loc), np.array(normal)) if hit else None


def tube_along(points, radius, seg=8):
    points = np.array(points)
    rings = []
    for i, p in enumerate(points):
        t = points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]
        t /= np.linalg.norm(t)
        a = np.cross(t, (0, 1, 0.3))
        a /= np.linalg.norm(a)
        b = np.cross(t, a)
        taper = radius * (0.35 + 0.65 * np.sin(np.pi * (i + 0.5) / len(points)) ** 0.5)
        rings.append([p + taper * (np.cos(k) * a + np.sin(k) * b) for k in np.linspace(0, 2 * np.pi, seg, endpoint=False)])
    return sc.loft(rings, tip_start=points[0], tip_end=points[-1])


def build_nose_mouth(prm, coll, head, dark):
    mw = prm["muzzle_width"]
    tip = surface(head, 0, -0.18)
    if tip is None:
        raise sc.ToolError("museau introuvable avec ces paramètres")
    centre = tip[0] + np.array([0, -0.01, 0.02])
    seg = 20
    rings = [[(np.sin(a) * np.cos(t) * (1 + 0.18 * np.sin(t)), np.sin(a) * np.sin(t), np.cos(a))
              for t in np.linspace(0, 2 * np.pi, seg, endpoint=False)] for a in np.radians([18, 40, 65, 90, 115, 140, 162])]
    verts, faces, uvs = sc.loft(rings, tip_start=(0, 0, 1), tip_end=(0, 0, -1))
    verts = np.stack([verts[:, 0], -verts[:, 2], verts[:, 1]], 1) * [0.145 * (0.6 + 0.4 * mw), 0.09, 0.095] + centre
    sc.make_object("Truffe", coll, verts, faces, uvs, [dark])

    def line(coords):
        pts = [surface(head, x, z) for x, z in coords]
        return [p[0] + p[1] * 0.004 for p in pts if p is not None and p[1][1] < -0.12]
    sets = [line([(0, z) for z in np.linspace(-0.24, -0.40, 7)])]
    for s in (1, -1):
        t = np.linspace(0, 1, 16)
        sets.append(line(list(zip(s * 0.30 * mw * t, -0.40 - 0.075 * np.sin(np.pi * np.minimum(t * 1.15, 1)) + 0.06 * t ** 2.5))))
    verts, faces, uvs = [], [], []
    for pts in sets:
        if len(pts) < 3:
            continue
        v, f, u = tube_along(pts, 0.017)
        faces += [[i + len(verts) for i in face] for face in f]
        verts += list(v)
        uvs += u
    if verts:
        sc.make_object("Bouche", coll, verts, faces, uvs, [dark])


def build_tufts(prm, coll, mats):
    """Mèches simples : joues et front. Chaque mèche est un cône courbé fermé."""
    specs = []
    for s in (1, -1):
        for x, z, length, drop, y in ((0.86, -0.08, 0.62, 30, 0.02), (0.88, -0.30, 0.70, 48, -0.02), (0.74, -0.50, 0.60, 66, -0.06)):
            specs.append(((s * x, y, z), (s * np.cos(np.radians(drop)), 0.22, -np.sin(np.radians(drop))), length, 0.27, 0))
    for x, lean, length in ((0.0, 0.10, 0.80), (0.16, 0.55, 0.62), (-0.14, -0.40, 0.58)):
        specs.append(((x, -0.30, 0.74), (lean, -0.62, 0.70), length, 0.17, 1))
    bend = (0.10, -0.16)  # joues vers le haut, mèche du front retombante
    verts, faces, uvs, fm = [], [], [], []
    for k, (root, direction, length, radius, which) in enumerate(specs):
        d = np.array(direction) / np.linalg.norm(direction)
        side = np.cross(d, (0, 1, 0.01))
        side /= np.linalg.norm(side)
        up = np.cross(d, side)
        rings = []
        for t in np.linspace(0, 0.86, 6):
            c = np.array(root) + d * length * (t - 0.25) + np.array([0, 0, bend[which] * length * t * t])
            r = radius * (1 - t) ** 0.8
            rings.append([c + r * (np.cos(a) * side + 0.75 * np.sin(a) * up) for a in np.linspace(0, 2 * np.pi, 10, endpoint=False)])
        tip = np.array(root) + d * length * 0.75 + np.array([0, 0, bend[which] * length])
        cell = ((k % 3) / 3, (k // 3) / 3, (k % 3 + 1) / 3, (k // 3 + 1) / 3)
        v, f, u = sc.loft(rings, cell, tip_start=np.mean(rings[0], 0), tip_end=tip)
        faces += [[i + len(verts) for i in face] for face in f]
        verts += list(v)
        uvs += u
        fm += [which] * len(f)
    return sc.make_object("Touffes", coll, verts, faces, uvs, mats, fm)


# --- Peinture -----------------------------------------------------------------------------------------

def head_colors(prm):
    main, light, dark = (sc.rgb(prm[k]) for k in ("color_main", "color_light", "color_dark"))
    patch = sc.rgb(prm["color_patch"]) if prm["color_patch"] else None

    def mix(a, b, w):
        return a * (1 - w[:, None]) + b * w[:, None]

    def paint(p, _name):
        x, y, z = p.T
        ax = np.abs(x)
        col = np.tile(main, (len(p), 1))
        limit = -0.17 + 0.16 * sc.smoothstep(0.35, 0.95, ax) + 0.04 * np.sin(ax * 22)
        low = 1 - sc.smoothstep(limit - 0.02, limit + 0.02, z)
        front = 1 - sc.smoothstep(0.10, 0.22, y + 0.05 * np.sin(z * 20))
        col = mix(col, light, low * front)
        for s in (1, -1):  # sourcils clairs
            e = ((x - s * 0.36) / 0.13) ** 2 + ((z - 0.50 - 0.15 * (ax - 0.36)) / 0.055) ** 2
            col = mix(col, light, (1 - sc.smoothstep(0.85, 1.15, e)) * (y < 0))
        if patch is not None:
            wobble = 0.035 * np.sin(np.arctan2(z - 0.12, x - 0.48) * 5)
            r = np.sqrt((x - 0.48) ** 2 + (z - 0.12) ** 2) + wobble
            col = mix(col, patch, (1 - sc.smoothstep(0.42, 0.46, r)) * (y < 0.1))
        return col
    return paint, main, light, dark


def ear_painter(ears, main, light, dark):
    """Associe chaque pixel d'oreille à ses attributs par la même interpolation que la position."""
    def paint(p, _name):  # p = (hauteur, face interne, bord)
        h, inner, rim = p.T
        col = np.tile(main, (len(p), 1))
        inside = sc.smoothstep(0.35, 0.65, inner) * (1 - sc.smoothstep(0.62, 0.80, rim)) * (1 - sc.smoothstep(0.62, 0.72, h))
        col = col * (1 - inside[:, None]) + light * inside[:, None]
        tip = sc.smoothstep(0.60, 0.68, h + 0.05 * np.cos(rim * 9))
        return col * (1 - tip[:, None]) + dark * tip[:, None]
    return paint


def paint_texture(prm, head, ears, path):
    paint, main, light, dark = head_colors(prm)
    size = prm["texture_size"]
    canvas = sc.bake_pattern([head], size, paint, margin=0, background=(-1, -1, -1))
    ear_paint = ear_painter(ears, main, light, dark)
    for obj, attrs in ears:
        # La même fonction de cuisson lit ici les attributs à la place des positions.
        proxy = obj.data.copy()
        proxy.vertices.foreach_set("co", np.stack([attrs["height"], attrs["inner"], attrs["rim"]], 1).ravel())
        tmp = bpy.data.objects.new("tmp", proxy)
        layer = sc.bake_pattern([tmp], size, ear_paint, margin=0, background=(-1, -1, -1))
        mask = layer[..., 0] >= 0
        canvas[mask] = layer[mask]
        bpy.data.objects.remove(tmp)
        bpy.data.meshes.remove(proxy)
    filled = canvas[..., 0] >= 0
    canvas[~filled] = main
    return sc.save_png(path, sc.dilate(canvas, filled, max(4, size // 85)), "T_Tete_Couleur")


def main():
    args, prm = parse(sc.script_args())
    out = sc.new_output_dir(args.out)
    scene = sc.fresh_scene("Saiko_Tete")
    coll = sc.new_collection(scene, prm["name"])
    studio = sc.new_collection(scene, "Studio_rendu")

    fur = sc.material("M_Pelage", prm["color_main"])
    head = build_head(prm, coll, fur)
    ears = [build_ear(prm, coll, fur, s) for s in (1, -1)]
    image = paint_texture(prm, head, ears, os.path.join(out, "textures", "T_Tete_Couleur.png"))
    nodes = fur.node_tree
    tex = nodes.nodes.new("ShaderNodeTexImage")
    tex.image = image
    tex.location = (-350, 250)
    nodes.links.new(tex.outputs["Color"], next(n for n in nodes.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"])

    dark = sc.material("M_Sombre", prm["color_dark"], roughness=0.35)
    eye_mats = [sc.material("M_Pupille", "#14100f", roughness=0.5), sc.material("M_Iris", prm["color_iris"], roughness=0.5),
                sc.material("M_Blanc_oeil", "#f7f4ee", roughness=0.25), sc.material("M_Reflet", "#ffffff", emission=1.0)]
    tuft_mats = [sc.material("M_Touffe_claire", prm["color_light"]), sc.material("M_Touffe_principale", prm["color_main"])]
    lid_main = tuft_mats[1]
    lid_patch = sc.material("M_Paupiere_tache", prm["color_patch"]) if prm["color_patch"] else lid_main
    for s in (1, -1):
        build_eye(prm, coll, eye_mats, s)
        build_lids(prm, coll, [lid_patch if s > 0 else lid_main, dark], s)
    bpy.context.view_layer.update()
    build_nose_mouth(prm, coll, head, dark)
    build_tufts(prm, coll, tuft_mats)

    # Passage aux mètres : la géométrie est mise à l'échelle, les transformations restent neutres.
    k = prm["head_height"] / 1.84
    for obj in coll.objects:
        me = obj.data
        if me.shape_keys:
            for key in me.shape_keys.key_blocks:
                co = np.empty(len(me.vertices) * 3)
                key.data.foreach_get("co", co)
                key.data.foreach_set("co", co * k)
        co = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get("co", co)
        me.vertices.foreach_set("co", co * k)
        me.update()
    bpy.context.view_layer.update()

    blend = os.path.join(out, "tete.blend")
    center, extent = (0, -0.10 * k, 0.42 * k), 3.25 * k * max(1, 0.55 + 0.45 * prm["ear_size"])
    renders = []
    if not args.no_render:
        renders = sc.render_views(scene, studio, center, extent, os.path.join(out, "rendus"),
                                  ("face", "profil", "trois-quarts"), args.render_size, args.engine)
    bpy.ops.wm.save_as_mainfile(filepath=blend, compress=True, relative_remap=True)
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_mainfile(compress=True)
    if os.path.isfile(blend + "1"):  # sauvegarde automatique du second enregistrement
        os.remove(blend + "1")
    stats = {"outil": "generate_animal_head", "blender": bpy.app.version_string, "parametres": prm,
             "triangles_evalues": sc.triangle_count(coll.objects), "objets": sorted(o.name for o in coll.objects),
             "materiaux": sorted({m.name for o in coll.objects for m in o.data.materials}),
             "shape_keys": sorted({kb.name for o in coll.objects if o.data.shape_keys for kb in o.data.shape_keys.key_blocks}),
             "fichiers": ["tete.blend", "textures/T_Tete_Couleur.png"] + ["rendus/" + os.path.basename(r) for r in renders],
             "niveau_de_finition": "Volume de départ stylisé et texturé. Restent à faire : bouche ouvrante, dents, langue, "
                                   "soudure des oreilles et des mèches, retopologie, rig, visèmes, fusion des matériaux."}
    with open(os.path.join(out, "parametres.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(prm, f, ensure_ascii=False, indent=2)
    with open(os.path.join(out, "resultat.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(stats, f, ensure_ascii=False, indent=2)
    print(f"Terminé : {stats['triangles_evalues']} triangles, {len(stats['materiaux'])} matériaux.")
    print(f"Fichiers : {out}")
    print(stats["niveau_de_finition"])


if __name__ == "__main__":
    sc.run(main)
