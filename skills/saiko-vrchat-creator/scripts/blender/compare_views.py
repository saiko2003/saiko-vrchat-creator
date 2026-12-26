"""Compare les rendus de deux sorties de generate_animal_head.py : planche côte à côte et écart en pixels.

Exemple
  blender -b --factory-startup --python compare_views.py -- --before sortie/renard --after sortie/r2 --out sortie/comparaison
"""
import argparse
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import saiko_common as sc  # noqa: E402


def read_params(folder):
    try:
        with open(os.path.join(folder, "parametres.json"), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def main():
    p = argparse.ArgumentParser(prog="compare_views.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--before", required=True, help="dossier de la première sortie")
    p.add_argument("--after", required=True, help="dossier de la seconde sortie")
    p.add_argument("--out", required=True, help="dossier neuf pour les planches")
    args = p.parse_args(sc.script_args())
    folders = [os.path.join(os.path.abspath(d), "rendus") for d in (args.before, args.after)]
    for f in folders:
        if not os.path.isdir(f):
            raise sc.ToolError(f"pas de dossier « rendus » dans {os.path.dirname(f)}. Relancer sans --no-render.")
    names = sorted(set(os.listdir(folders[0])) & set(os.listdir(folders[1])))
    names = [n for n in names if n.endswith(".png")]
    if not names:
        raise sc.ToolError("aucune vue commune aux deux dossiers")
    out = sc.new_output_dir(args.out)
    a, b = read_params(args.before), read_params(args.after)
    changed = {k: [a.get(k), b.get(k)] for k in sorted(set(a) | set(b)) if a.get(k) != b.get(k)}
    report = {"parametres_modifies": changed, "vues": {}}
    for name in names:
        left, right = (sc.load_pixels(os.path.join(f, name)) for f in folders)
        if left.shape != right.shape:
            raise sc.ToolError(f"« {name} » : tailles différentes. Utiliser le même --render-size.")
        diff = np.abs(left - right).max(axis=2) > 0.04
        overlay = left * 0.35 + 0.6
        overlay[diff] = (0.85, 0.15, 0.1)
        gap = np.ones((left.shape[0], 8, 3))
        sc.save_png(os.path.join(out, name), np.concatenate([left, gap, right, gap, overlay], axis=1))
        report["vues"][name] = {"pixels_modifies_pourcent": round(float(diff.mean()) * 100, 2)}
        print(f"{name} : {diff.mean() * 100:.2f} % de pixels modifiés")
    with open(os.path.join(out, "comparaison.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print("Paramètres modifiés : " + (", ".join(f"{k} {v[0]} -> {v[1]}" for k, v in changed.items()) or "aucun"))
    print(f"Planches (avant, après, différences en rouge) : {out}")


if __name__ == "__main__":
    sc.run(main)
