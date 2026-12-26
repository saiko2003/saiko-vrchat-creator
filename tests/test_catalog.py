"""Catalogue : filtres, champs inconnus, doublons, échappement, fichiers générés. Hors ligne."""
import contextlib
import copy
import importlib.util
import io
import json
import re
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills" / "saiko-vrchat-creator"
spec = importlib.util.spec_from_file_location("catalog", SKILL / "scripts" / "catalog" / "catalog.py")
catalog = importlib.util.module_from_spec(spec)
spec.loader.exec_module(catalog)


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags, self.attrs, self.scripts, self.current = [], [], [], None

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        self.attrs += [(tag, *a) for a in attrs]
        if tag == "script":
            self.current = [dict(attrs), ""]
            self.scripts.append(self.current)

    def handle_endtag(self, tag):
        if tag == "script":
            self.current = None

    def handle_data(self, data):
        if self.current is not None:
            self.current[1] += data


def quiet(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = catalog.main(argv)
    return code, out.getvalue(), err.getvalue()


class CatalogTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = catalog.load()
        cls.template = catalog.TEMPLATE.read_text(encoding="utf-8")

    def test_real_catalog(self):
        self.assertEqual(catalog.validate(self.data), [])
        videos = self.data["videos"]
        annex = [v for v in videos if v["origin"] == "annexe"]
        self.assertEqual(len(annex), 109)
        self.assertEqual(len({v["id"] for v in videos}), len(videos))
        self.assertTrue(all(v["provided"]["title"] and v["provided"]["channel"] for v in annex))

    def test_no_claim_of_viewing(self):
        for v in self.data["videos"]:
            if v["origin"] == "contribution":
                continue
            self.assertFalse(v["verification"]["watched"])
            self.assertEqual(v["verification"]["transcript"], "non consultée")
            if v["chapters"]:
                self.assertEqual(v["verification"]["metadata"], "page")

    def test_generated_files_are_current(self):
        self.assertEqual(quiet(["build", "--verify"])[0], 0)

    def test_duplicates_and_bad_entries_rejected(self):
        data = copy.deepcopy(self.data)
        data["videos"].append(copy.deepcopy(data["videos"][0]))
        self.assertTrue(any("doublon" in e for e in catalog.validate(data)))
        data = copy.deepcopy(self.data)
        data["videos"][0]["url"] = "https://youtu.be/" + data["videos"][0]["id"]
        data["videos"][1]["id"] = "trop-court"
        data["videos"][2]["steps"] = ["Z"]
        self.assertEqual(len(catalog.validate(data)), 3)
        dead = next(v for v in data["videos"] if v["verification"]["link"] == "indisponible")
        dead.update(recommended=True, interest="x")
        self.assertTrue(any("recommandée" in e for e in catalog.validate(data)))

    def test_filters(self):
        def ids(**kw):
            return [v for v in self.data["videos"] if catalog.matches(v, **kw)]
        self.assertTrue(all(v["language"] == "fr" for v in ids(language="Français")))
        self.assertEqual(len(ids(language="fr")), 7)
        self.assertTrue(all(v["level"] is None for v in ids(level="inconnu")))
        self.assertEqual(len(ids(level="inconnu")) + len(ids(level="debutant")) + len(ids(level="intermédiaire")), len(self.data["videos"]))
        self.assertTrue(all("F" in v["steps"] and "Blender" in v["software"] for v in ids(step="f", software="blender")))
        self.assertEqual([v["id"] for v in ids(state="indisponible")], ["lSxxbahcCiQ"])
        self.assertTrue(ids(query="dents langue") or ids(query="teeth tongue"))

    def test_missing_fields_are_supported(self):
        bare = {"id": "abcdefghijk", "url": "https://www.youtube.com/watch?v=abcdefghijk", "title": "T", "channel": "C",
                "verification": {"link": "à vérifier", "checked_on": "2026-01-01"}}
        data = {"checked_on": "2026-01-01", "steps": self.data["steps"], "videos": [bare]}
        self.assertEqual(catalog.validate(data), [])
        for key in ("language", "level", "software", "fmt", "step"):
            self.assertTrue(catalog.matches(bare, **{key: "inconnu"}), key)
            self.assertFalse(catalog.matches(bare, **{key: "fr"}), key)
        self.assertIn("langue inconnue", catalog.render_markdown(data))
        catalog.render_html(data, self.template)

    def test_escaping(self):
        evil = '</script><img src=x onerror=alert(1)>[clic](javascript:alert(1)) & "x" |'
        data = copy.deepcopy(self.data)
        data["videos"][0].update(title=evil, channel=evil, notes=evil)
        html = catalog.render_html(data, self.template)
        page = Page()
        page.feed(html)
        self.assertEqual(len(page.scripts), 2)
        self.assertNotIn("img", page.tags)
        self.assertEqual(json.loads(page.scripts[0][1])["videos"][0]["title"], evil)
        text = catalog.render_markdown(data)
        self.assertNotIn("<img", text)
        self.assertNotIn("[clic](javascript", text)

    def test_page_is_offline_and_complete(self):
        html = catalog.HTML_OUT.read_text(encoding="utf-8")
        page = Page()
        page.feed(html)
        self.assertFalse([a for a in page.attrs if a[1] in ("src", "href") and a[2]], "aucune ressource externe")
        self.assertNotRegex(html, r"fetch\(|XMLHttpRequest|sendBeacon|WebSocket|innerHTML|document\.write|@import|url\(")
        self.assertIn("default-src 'none'", html)
        ids = {a[2] for a in page.attrs if a[1] == "id"}
        self.assertLessEqual({"q", "step", "language", "level", "software", "format", "status", "rec"}, ids)
        self.assertIn(("button", "type", "reset"), page.attrs)
        self.assertEqual(len(json.loads(page.scripts[0][1])["videos"]), len(self.data["videos"]))

    def test_command_line(self):
        code, out, _ = quiet(["filter", "--step", "G", "--language", "fr", "--limit", "1", "--json"])
        self.assertEqual((code, len(json.loads(out))), (0, 1))
        code, _, err = quiet(["filter", "--step", "Z"])
        self.assertEqual(code, 2)
        self.assertIn("inconnue", err)
        with tempfile.TemporaryDirectory(prefix="été ") as tmp:
            bad = Path(tmp) / "cassé.json"
            bad.write_text("{", encoding="utf-8")
            code, _, err = quiet(["--catalog", str(bad), "validate"])
            self.assertEqual(code, 2)
            self.assertNotIn("Traceback", err)

    def test_index_links_every_live_video(self):
        text = catalog.MD_OUT.read_text(encoding="utf-8")
        for v in self.data["videos"]:
            linked = re.search(re.escape(f"]({v['url']})"), text)
            self.assertEqual(bool(linked), v["verification"]["link"] != "indisponible", v["id"])


if __name__ == "__main__":
    unittest.main()
