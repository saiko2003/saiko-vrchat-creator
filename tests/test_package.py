"""Skill, liens internes, archive, limites, confidentialité et scénarios. Hors ligne."""
import ast
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "saiko-vrchat-creator"
SKIP = {".git", "dist", "__pycache__", "node_modules", "sortie"}


def project_files():
    return [p for p in ROOT.rglob("*") if p.is_file() and not SKIP & set(p.relative_to(ROOT).parts)]


def slug(title):
    """Ancre GitHub d'un titre."""
    title = re.sub(r"[`*]", "", title.strip().lower())
    return re.sub(r"[^\w\- ]", "", title).replace(" ", "-")


def broken_links(root):
    bad = []
    for md in [p for p in root.rglob("*.md") if not SKIP & set(p.relative_to(root).parts)]:
        text = re.sub(r"```.*?```", "", md.read_text(encoding="utf-8"), flags=re.S)
        for target in re.findall(r"\]\(([^)\s]+)\)", text):
            if re.match(r"[a-z]+:", target):
                continue
            path, _, anchor = target.partition("#")
            dest = (md.parent / path).resolve() if path else md
            if not dest.exists() or root.resolve() not in [dest, *dest.parents]:
                bad.append(f"{md.relative_to(root)} -> {target}")
            elif anchor and dest.suffix == ".md":
                titles = re.findall(r"^#+ (.+)$", dest.read_text(encoding="utf-8"), re.M)
                if anchor not in {slug(t) for t in titles}:
                    bad.append(f"{md.relative_to(root)} -> ancre {target}")
    return bad


class SkillTest(unittest.TestCase):
    def setUp(self):
        self.text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.meta = yaml.safe_load(self.text.split("---\n")[1])

    def test_front_matter(self):
        self.assertTrue(self.text.startswith("---\n"))
        self.assertEqual(self.meta["name"], SKILL.name)
        self.assertRegex(self.meta["name"], r"^[a-z0-9]+(-[a-z0-9]+)*$")
        self.assertLessEqual(len(self.meta["description"]), 1024)
        self.assertLessEqual(len(self.meta["compatibility"]), 500)
        self.assertLessEqual(set(self.meta), {"name", "description", "license", "compatibility", "metadata", "allowed-tools"})
        self.assertNotRegex(self.meta["description"], r"[<>]")

    def test_length_and_single_source(self):
        self.assertLess(len(self.text.splitlines()), 250)
        self.assertEqual(len([p for p in project_files() if p.name == "SKILL.md"]), 1)

    def test_every_named_file_exists(self):
        for path in re.findall(r"(?:scripts|references|assets|examples)/[\w./-]+\.\w+", self.text):
            self.assertTrue((SKILL / path).is_file(), path)
        for p in SKILL.glob("references/*.md"):
            self.assertIn(p.name, self.text, f"{p.name} n'est jamais mentionné dans SKILL.md")

    def test_modules_have_the_expected_parts(self):
        for p in SKILL.glob("references/[a-h]-*.md"):
            text = p.read_text(encoding="utf-8")
            for part in ("**Entrées**", "**Résultat**", "**Suite**", "Erreurs courantes"):
                self.assertIn(part, text, p.name)

    def test_limits_match_everywhere(self):
        limits = json.loads((SKILL / "assets" / "limits.json").read_text(encoding="utf-8"))
        cs = (SKILL / "assets" / "unity" / "Editor" / "SaikoAvatarAudit.cs").read_text(encoding="utf-8")
        found = re.findall(r'\{ "(\w+)", new\[\] \{ new\[\] \{ ([\d, ]+) \}, new\[\] \{ ([\d, ]+) \} \} \}', cs)
        self.assertGreaterEqual(len(found), 7)
        doc = (SKILL / "references" / "h-plateformes.md").read_text(encoding="utf-8")
        for key, pc, android in found:
            self.assertEqual([int(x) for x in pc.split(",")], limits["pc"][key])
            self.assertEqual([int(x) for x in android.split(",")], limits["android"][key])
        for platform in ("pc", "android"):
            for key, values in limits[platform].items():
                if isinstance(values, list):
                    self.assertIn(" / ".join(f"{v:,}".replace(",", " ") for v in values), doc, key)

    def test_python_syntax(self):
        for p in project_files():
            if p.suffix == ".py":
                ast.parse(p.read_text(encoding="utf-8"), filename=str(p), feature_version=(3, 9))

    def test_powershell_has_bom(self):
        # Windows PowerShell 5.1 lit sinon les accents dans l'encodage régional.
        self.assertTrue((SKILL / "scripts" / "install.ps1").read_bytes().startswith(b"\xef\xbb\xbf"))


class LinksTest(unittest.TestCase):
    def test_repository_links(self):
        self.assertEqual(broken_links(ROOT), [])

    def test_detector_works(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.md").write_text("# Un titre\n[ok](a.md#un-titre) [x](absent.md) [y](a.md#rien)", encoding="utf-8")
            self.assertEqual(len(broken_links(root)), 2)


class ArchiveTest(unittest.TestCase):
    def test_archive(self):
        spec = importlib.util.spec_from_file_location("build_release", ROOT / "tools" / "build_release.py")
        tool = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(tool)
        with tempfile.TemporaryDirectory(prefix="archive été ") as tmp:
            path, digest = tool.build(Path(tmp) / "un")
            self.assertEqual(tool.build(Path(tmp) / "deux")[1], digest, "archive non reproductible")
            self.assertEqual(path.with_name(path.name + ".sha256").read_text().split()[0], digest)
            with zipfile.ZipFile(path) as z:
                self.assertIsNone(z.testzip())
                names = z.namelist()
                self.assertEqual({n.split("/")[0] for n in names}, {"saiko-vrchat-creator"})
                self.assertIn("saiko-vrchat-creator/SKILL.md", names)
                self.assertFalse([n for n in names if ".." in n or "\\" in n or n.startswith("/")])
                self.assertEqual(len(names), len(tool.files()))
                z.extractall(Path(tmp) / "Dossier extrait")
            extracted = Path(tmp) / "Dossier extrait" / "saiko-vrchat-creator"
            self.assertEqual(broken_links(extracted), [], "un lien sort du skill après extraction")
            done = subprocess.run([sys.executable, str(extracted / "scripts/catalog/catalog.py"), "filter", "--step", "B", "--limit", "1"],
                                  capture_output=True, text=True, encoding="utf-8", cwd=tmp)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertIn("youtube.com", done.stdout)


class PublicationTest(unittest.TestCase):
    def test_nothing_private(self):
        patterns = {
            "chemin personnel": r"[A-Za-z]:[\\/]+Users[\\/]+\w|/home/\w+/|/Users/\w+/|/c/Users/",
            "jeton": r"gh[pousr]_[A-Za-z0-9]{20}|github_pat_|sk-[A-Za-z0-9]{20}|AKIA[0-9A-Z]{16}|BEGIN [A-Z ]*PRIVATE KEY",
            "adresse": r"[\w.+-]+@(?!users\.noreply\.github\.com|anthropic\.com)[\w-]+\.(?:com|fr|net|org)\b",
        }
        for p in project_files():
            if p.suffix in {".jpg", ".png"} or p == Path(__file__).resolve():
                continue
            text = p.read_text(encoding="utf-8")
            for label, pattern in patterns.items():
                self.assertIsNone(re.search(pattern, text), f"{label} dans {p.relative_to(ROOT)}")

    def test_no_unexpected_files(self):
        allowed = {".md", ".txt", ".py", ".ps1", ".cs", ".json", ".html", ".jpg", ".yml", ""}
        for p in project_files():
            self.assertIn(p.suffix, allowed, str(p))
            self.assertLess(p.stat().st_size, 1_000_000, str(p))


class ScenarioTest(unittest.TestCase):
    def test_scenarios(self):
        data = json.loads((ROOT / "tests" / "evals" / "scenarios.json").read_text(encoding="utf-8"))
        items = data["scenarios"]
        self.assertGreaterEqual(len(items), 12)
        self.assertEqual(len({s["id"] for s in items}), len(items))
        self.assertGreaterEqual(sum(not s["should_trigger"] for s in items), 3)
        for s in items:
            self.assertTrue(s["prompt"] and s["expected"], s["id"])
            self.assertIn(s["status"], data["statuses"], s["id"])


if __name__ == "__main__":
    unittest.main()
