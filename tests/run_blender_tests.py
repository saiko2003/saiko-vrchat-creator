#!/usr/bin/env python3
"""Tests des scripts Blender sur données synthétiques. Demande Blender 4.2 ou plus récent, sans réseau.

  python tests/run_blender_tests.py --blender "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe"
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent / "skills" / "saiko-vrchat-creator"
SCRIPTS = SKILL / "scripts" / "blender"
BLENDER = None
KEEP = None

# (objet, code) attendus dans defauts.blend
EXPECTED = {
    ("SansUV", "UV_ABSENTS"), ("UVEcrases", "UV_ECRASES"), ("SansPoids", "SOMMETS_SANS_POIDS"),
    ("PoidsFaibles", "POIDS_NON_NORMALISES"), ("CinqOs", "PLUS_DE_4_OS"), ("SansArmature", "MAILLAGE_SANS_ARMATURE"),
    ("ArmatureVide", "ARMATURE_NON_ASSIGNEE"), ("ArmatureVide", "MAILLAGE_SANS_ARMATURE"), ("SansMateriau", "MATERIAU_ABSENT"),
    ("Inversees", "NORMALES_INVERSEES"), ("Incoherentes", "NORMALES_INCOHERENTES"), ("EchelleNegative", "ECHELLE_NEGATIVE"),
    ("EchelleLibre", "ECHELLE_NON_APPLIQUEE"), ("Tournee", "ROTATION_NON_APPLIQUEE"), ("SilVide", "SHAPE_KEY_VIDE"),
    ("VisemesIncomplets", "VISEMES_INCOMPLETS"), ("SubdivEtCles", "MODIFICATEUR_ET_SHAPE_KEYS"),
    ("Perdue (TexturePerdue)", "TEXTURE_MANQUANTE"), ("SansImage (ImageNonAssignee)", "TEXTURE_NON_ASSIGNEE"),
    ("Armature, Incomplete", "PLUSIEURS_ARMATURES"), ("Incomplete", "OS_HUMANOIDES_NON_RECONNUS"), ("Incomplete", "POSE_NON_NEUTRE"),
}


def blender(script, *args, blend=None):
    cmd = [BLENDER, "-b", *(["--disable-autoexec", str(blend)] if blend else ["--factory-startup"]), "--python", str(script), "--", *map(str, args)]
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300,
                          env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


class BlenderTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Espaces et accents volontaires dans le chemin.
        cls.temp = Path(tempfile.mkdtemp(prefix="saiko essai é "))
        t = cls.temp
        made = blender(HERE / "blender" / "make_scenes.py", t / "scenes")
        if made.returncode:
            raise RuntimeError(made.stdout + made.stderr)
        cls.before = {n: digest(t / "scenes" / n) for n in ("propre.blend", "defauts.blend")}
        (t / "plein").mkdir()
        (t / "plein" / "garder.txt").write_text("x")
        (t / "mauvais.json").write_text('{"museau": 3}', encoding="utf-8")
        head, paint, body = SCRIPTS / "generate_animal_head.py", SCRIPTS / "paint_pattern.py", SCRIPTS / "make_rigged_mannequin.py"
        audit, trip = SCRIPTS / "audit_scene.py", SCRIPTS / "fbx_roundtrip.py"
        renard = SKILL / "examples" / "renard.json"
        first = {
            "propre": (audit, "--out", t / "a1", "--fail-on", "avertissement", t / "scenes" / "propre.blend"),
            "defauts": (audit, "--out", t / "a2", t / "scenes" / "defauts.blend"),
            "seuil": (audit, "--out", t / "a3", "--fail-on", "erreur", t / "scenes" / "defauts.blend"),
            "collection": (audit, "--out", t / "a4", "--collection", "Absente", t / "scenes" / "propre.blend"),
            "tete": (head, "--out", t / "tete", "--params", renard, "--texture-size", 512, "--render-size", 256, None),
            "tete2": (head, "--out", t / "tete2", "--params", renard, "--texture-size", 512, "--render-size", 256, "--muzzle-width", 1.5, None),
            "plein": (head, "--out", t / "plein", "--no-render", None),
            "limite": (head, "--out", t / "x1", "--muzzle-width", 9, "--no-render", None),
            "inconnu": (head, "--out", t / "x2", "--params", t / "mauvais.json", "--no-render", None),
            "couleur": (head, "--out", t / "x3", "--color-main", "rouge", "--no-render", None),
            "motif": (paint, "--out", t / "motif", "--size", 1024, "--no-render", None),
            "motif_uv": (paint, "--out", t / "motif_uv", "--size", 1024, "--method", "uv", "--no-render", None),
            "motif_0": (paint, "--out", t / "motif_0", "--size", 1024, "--margin", 0, "--no-render", None),
            "sans_uv": (paint, "--out", t / "x4", "--object", "SansUV", "--no-render", t / "scenes" / "defauts.blend"),
            "corps": (body, "--out", t / "corps", "--no-render", None),
            "atelier": (HERE / "blender" / "check_atelier_1.py", None),
        }
        second = {
            "audit_tete": (audit, "--out", t / "a5", "--fail-on", "avertissement", t / "tete" / "tete.blend"),
            "audit_corps": (audit, "--out", t / "a6", "--fail-on", "avertissement", t / "corps" / "mannequin.blend"),
            "clignement": (HERE / "blender" / "check_blink.py", t / "tete" / "tete.blend"),
            "fbx_corps": (trip, "--out", t / "f1", t / "corps" / "mannequin.blend"),
            "fbx_tete": (trip, "--out", t / "f2", t / "tete" / "tete.blend"),
            "comparer": (SCRIPTS / "compare_views.py", "--before", t / "tete", "--after", t / "tete2", "--out", t / "comp", None),
        }
        cls.res = {}
        with ThreadPoolExecutor(min(4, os.cpu_count() or 1)) as pool:
            for batch in (first, second):
                cls.res.update(zip(batch, pool.map(lambda c: blender(*c[:-1], blend=c[-1]), batch.values())))

    @classmethod
    def tearDownClass(cls):
        if KEEP:
            shutil.copytree(cls.temp, KEEP, dirs_exist_ok=True)
        shutil.rmtree(cls.temp, ignore_errors=True)

    def code(self, name, expected):
        r = self.res[name]
        self.assertEqual(r.returncode, expected, f"{name}\n{r.stdout[-2500:]}\n{r.stderr[-2500:]}")
        self.assertNotIn("Traceback", r.stdout + r.stderr, name)
        return r

    def test_clean_scene_has_no_alert(self):
        self.code("propre", 0)
        report = load(self.temp / "a1" / "audit.json")
        self.assertEqual([x for x in report["alertes"] if x["niveau"] != "info"], [])
        self.assertTrue(report["integrite"]["intacte"])

    def test_each_defect_is_reported_on_the_right_object(self):
        self.code("defauts", 0)
        report = load(self.temp / "a2" / "audit.json")
        found = {(x["objet"], x["code"]) for x in report["alertes"] if x["niveau"] != "info"}
        self.assertEqual(found, EXPECTED)
        self.assertFalse([x for x in report["alertes"] if x["objet"] == "Temoin"])
        text = (self.temp / "a2" / "audit.md").read_text(encoding="utf-8")
        self.assertTrue(all(code in text for _, code in EXPECTED))

    def test_audit_changes_nothing(self):
        for name, sha in self.before.items():
            self.assertEqual(digest(self.temp / "scenes" / name), sha, name)
        self.assertTrue(load(self.temp / "a2" / "audit.json")["integrite"]["intacte"])
        self.assertEqual(sorted(p.name for p in (self.temp / "scenes").iterdir()), ["defauts.blend", "propre.blend", "textures"],
                         "le script embarqué s'est exécuté ou l'audit a écrit à côté du fichier")

    def test_exit_codes(self):
        self.code("seuil", 3)
        self.assertIn("Avatar", self.code("collection", 2).stderr)
        self.assertFalse((self.temp / "a4").exists())

    def test_generator_refuses_bad_input(self):
        self.assertIn("rien n'est écrasé", self.code("plein", 2).stderr)
        self.assertEqual([p.name for p in (self.temp / "plein").iterdir()], ["garder.txt"])
        for name, word in (("limite", "hors limites"), ("inconnu", "inconnus"), ("couleur", "invalide")):
            self.assertIn(word, self.code(name, 2).stderr)

    def test_head_is_usable(self):
        self.code("tete", 0)
        self.code("audit_tete", 0)
        self.code("clignement", 0)
        self.assertEqual(len(list((self.temp / "tete" / "rendus").glob("*.png"))), 3)

    def test_compare_views(self):
        self.code("tete2", 0)
        self.code("comparer", 0)
        self.assertTrue((self.temp / "comp" / "comparaison.json").is_file())

    def test_painter_measures(self):
        r = {}
        for name in ("motif", "motif_uv", "motif_0"):
            self.code(name, 0)
            r[name] = load(self.temp / name / "resultat.json")
        self.assertLess(r["motif"]["ecart_couture_max"], 0.01)
        self.assertLess(r["motif"]["erreur_bord_max"], 0.01)
        self.assertGreater(r["motif_uv"]["ecart_couture_max"], 0.1)
        self.assertGreater(r["motif_0"]["erreur_bord_max"], 0.1)
        self.assertIn("pas d'UV", self.code("sans_uv", 2).stderr)

    def test_mannequin_and_fbx(self):
        for name in ("corps", "audit_corps", "fbx_corps", "fbx_tete"):
            self.code(name, 0)

    def test_workshop_1(self):
        self.assertIn("ATELIER 1 VERIFIE", self.code("atelier", 0).stdout)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--blender", default=shutil.which("blender"), help="chemin de l'exécutable (défaut : PATH)")
    p.add_argument("--keep", help="copier les fichiers produits dans ce dossier")
    a = p.parse_args()
    if not a.blender or not Path(a.blender).is_file():
        p.error("Blender introuvable, utiliser --blender CHEMIN")
    BLENDER, KEEP = a.blender, a.keep
    unittest.main(argv=[sys.argv[0], "-v"])
