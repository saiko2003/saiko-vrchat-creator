"""Installateur PowerShell : chemins avec espaces et accents, refus d'écrasement, sauvegarde, retrait."""
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "saiko-vrchat-creator"
SHELL = shutil.which("pwsh") or shutil.which("powershell")


@unittest.skipUnless(SHELL, "PowerShell absent")
class InstallerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="saiko été ")
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        # Dossier extrait du ZIP, sans le dépôt autour.
        self.source = self.base / "Téléchargé ici" / "saiko-vrchat-creator"
        shutil.copytree(SKILL, self.source, ignore=shutil.ignore_patterns("__pycache__"))
        self.project = self.base / "Mon projet [é] & co"
        self.project.mkdir()
        self.target = self.project / ".claude" / "skills" / "saiko-vrchat-creator"

    def run_ps(self, *args, env=None):
        done = subprocess.run([SHELL, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(self.source / "scripts" / "install.ps1"), *args],
                              capture_output=True, text=True, errors="replace", timeout=120, env={**os.environ, "CLAUDE_CONFIG_DIR": "", **(env or {})})
        return done.returncode, done.stdout + done.stderr

    def project_run(self, *args):
        return self.run_ps("-Project", str(self.project), *args)

    def test_life_cycle(self):
        code, out = self.project_run("-WhatIf")
        self.assertEqual(code, 0, out)
        self.assertFalse((self.project / ".claude").exists(), "-WhatIf ne doit rien écrire")
        code, out = self.project_run()
        self.assertEqual(code, 0, out)
        for f in SKILL.rglob("*"):
            if f.is_file() and "__pycache__" not in f.parts:
                self.assertEqual((self.target / f.relative_to(SKILL)).read_bytes(), f.read_bytes())
        self.assertEqual([p.name for p in (self.project / ".claude").iterdir()], ["skills"], "aucun dossier temporaire restant")
        # Seconde installation refusée sans -Update, contenu intact.
        note = self.target / "ma note.md"
        note.write_text("perso", encoding="utf-8")
        code, out = self.project_run()
        self.assertEqual(code, 2, out)
        self.assertTrue(note.exists())
        # Mise à jour : l'ancien dossier, note comprise, est sauvegardé hors de skills/.
        code, out = self.project_run("-Update")
        self.assertEqual(code, 0, out)
        self.assertFalse(note.exists())
        saved = list((self.project / ".claude" / "skills-sauvegardes").rglob("ma note.md"))
        self.assertEqual(len(saved), 1)
        self.assertEqual([p.name for p in self.target.parent.iterdir()], ["saiko-vrchat-creator"])
        # Retrait d'une copie intacte : suppression simple.
        code, out = self.project_run("-Uninstall")
        self.assertEqual(code, 0, out)
        self.assertFalse(self.target.exists())
        self.assertEqual(len(list((self.project / ".claude" / "skills-sauvegardes").iterdir())), 1)
        code, out = self.project_run("-Uninstall")
        self.assertEqual(code, 0, out)

    def test_uninstall_keeps_personal_files(self):
        self.assertEqual(self.project_run()[0], 0)
        (self.target / "perso.txt").write_text("à garder", encoding="utf-8")
        code, out = self.project_run("-Uninstall")
        self.assertEqual(code, 0, out)
        self.assertFalse(self.target.exists())
        self.assertEqual(len(list((self.project / ".claude" / "skills-sauvegardes").rglob("perso.txt"))), 1)

    def test_refusals(self):
        self.assertEqual(self.run_ps("-Project", str(self.base / "absent"))[0], 2)
        self.target.mkdir(parents=True)
        (self.target / "autre.txt").write_text("autre chose", encoding="utf-8")
        for extra in ((), ("-Update",), ("-Uninstall",)):
            self.assertEqual(self.project_run(*extra)[0], 2)
        self.assertTrue((self.target / "autre.txt").exists())

    def test_user_scope(self):
        home = self.base / "Compte Zoé"
        home.mkdir()
        code, out = self.run_ps("-User", env={"USERPROFILE": str(home)})
        self.assertEqual(code, 0, out)
        self.assertTrue((home / ".claude" / "skills" / "saiko-vrchat-creator" / "SKILL.md").exists())


if __name__ == "__main__":
    unittest.main()
