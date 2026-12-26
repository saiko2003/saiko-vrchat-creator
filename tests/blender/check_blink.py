"""Vérifie que la face externe de la paupière reste devant l'œil pendant tout le clignement, sur une tête générée.

  blender -b tete.blend --python tests/blender/check_blink.py
"""
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "skills", "saiko-vrchat-creator", "scripts", "blender"))
import saiko_common as sc  # noqa: E402


def coords(data):
    out = np.empty(len(data) * 3)
    data.foreach_get("co", out)
    return out.reshape(-1, 3)


def unit_frame(eye):
    """Transformation qui ramène l'œil, un ellipsoïde, à une sphère de rayon 1."""
    middle = eye.mean(0)
    p = (eye - middle) * 20
    x, y, z = p.T
    q = np.linalg.lstsq(np.stack([x * x, y * y, z * z, 2 * x * y, 2 * x * z, 2 * y * z, x, y, z], 1), np.ones(len(p)), rcond=None)[0]
    a = np.array([[q[0], q[3], q[4]], [q[3], q[1], q[5]], [q[4], q[5], q[2]]])
    centre = np.linalg.solve(a, -q[6:] / 2)
    chol = np.linalg.cholesky(a / (1 + centre @ a @ centre))
    return lambda pts: ((pts - middle) * 20 - centre) @ chol


def main():
    eyes = {o.name: coords(o.data.vertices) for o in bpy.data.objects if o.type == "MESH" and o.name.lower().startswith("oeil")}
    lids = [o for o in bpy.data.objects if o.type == "MESH" and o.data.shape_keys and any(k.name.startswith("Blink") for k in o.data.shape_keys.key_blocks)]
    if not eyes or not lids:
        raise sc.ToolError(f"œil ou paupière introuvable : {[o.name for o in bpy.data.objects]}")
    worst = 9.0
    for lid in lids:
        blocks = lid.data.shape_keys.key_blocks
        base = coords(blocks[0].data)
        blink = coords(next(k for k in blocks if k.name.startswith("Blink")).data)
        eye = min(eyes.values(), key=lambda e: np.linalg.norm((e.min(0) + e.max(0)) / 2 - base.mean(0)))
        frame = unit_frame(eye)
        if np.abs(np.linalg.norm(frame(eye), axis=1) - 1).max() > 0.01:
            raise sc.ToolError("l'œil n'est pas un ellipsoïde : mesure impossible")
        # Le rebord est replié contre l'œil exprès : seule la face externe doit rester devant.
        outer = np.linalg.norm(frame(base), axis=1) > 1.05
        for t in np.linspace(0, 1, 11):
            worst = min(worst, np.linalg.norm(frame(base + (blink - base) * t), axis=1)[outer].min())
    print(f"CLIGNEMENT {worst:.4f}")
    return 0 if worst >= 1.0 else 1


if __name__ == "__main__":
    sc.run(main)
