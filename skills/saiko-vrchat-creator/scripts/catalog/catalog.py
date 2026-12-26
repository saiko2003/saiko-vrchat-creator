#!/usr/bin/env python3
"""Catalogue vidéo local : filtrer, valider, générer l'index Markdown et la page HTML.

Python 3.9+, bibliothèque standard uniquement. Aucune clé API. Seule la commande
« check » utilise le réseau (endpoint public oEmbed de YouTube).

Exemples
  python catalog.py filter --step B --language fr
  python catalog.py filter --software Blender --recommended --limit 3
  python catalog.py filter --level inconnu --json
  python catalog.py build
  python catalog.py build --verify        # vérifie que les fichiers générés sont à jour
  python catalog.py validate
  python catalog.py check --report rapport.json
"""
import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CATALOG = ROOT / "assets" / "catalog" / "videos.json"
TEMPLATE = ROOT / "assets" / "catalog" / "template.html"
HTML_OUT = ROOT / "assets" / "catalog" / "catalogue.html"
MD_OUT = ROOT / "references" / "videos.md"

ID_RE = re.compile(r"^[\w-]{11}$", re.ASCII)
UNKNOWN = {"inconnu", "unknown", "?"}
STATUSES = ("page consultée", "oEmbed vérifié", "à vérifier", "indisponible")
LINKS = ("disponible", "indisponible", "à vérifier")
LANG_NAMES = {"fr": "français", "en": "anglais", "ja": "japonais", "de": "allemand", "es": "espagnol", "ko": "coréen"}


class CatalogError(Exception):
    pass


def norm(text):
    text = unicodedata.normalize("NFD", str(text))
    return "".join(c for c in text if not unicodedata.combining(c)).lower().strip()


def load(path=CATALOG):
    path = Path(path)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise CatalogError(f"catalogue introuvable : {path}")
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise CatalogError(f"catalogue illisible ({path}) : {exc}")
    if not isinstance(data, dict) or not isinstance(data.get("videos"), list):
        raise CatalogError("catalogue invalide : la clé « videos » doit contenir une liste")
    return data


def status(video):
    """Statut unique, du plus vérifié au moins vérifié."""
    ver = video.get("verification") or {}
    if ver.get("link") == "indisponible":
        return "indisponible"
    if ver.get("link") != "disponible":
        return "à vérifier"
    return {"page": "page consultée", "oembed": "oEmbed vérifié"}.get(ver.get("metadata"), "à vérifier")


def validate(data):
    """Renvoie la liste des erreurs. Les champs inconnus (null) sont permis."""
    errors, seen = [], {}
    steps = data.get("steps") or {}
    for n, video in enumerate(data["videos"]):
        if not isinstance(video, dict):
            errors.append(f"entrée {n} : objet attendu")
            continue
        vid = video.get("id")
        where = f"entrée {n} ({vid})"
        if not isinstance(vid, str) or not ID_RE.match(vid):
            errors.append(f"{where} : identifiant YouTube invalide")
            continue
        if vid in seen:
            errors.append(f"{where} : doublon de l'entrée {seen[vid]}")
        seen[vid] = n
        base = f"https://www.youtube.com/watch?v={vid}"
        if video.get("url") != base:
            errors.append(f"{where} : URL non canonique, attendu {base}")
        for key in ("title", "channel"):
            if not video.get(key):
                errors.append(f"{where} : champ « {key} » vide")
        for step in video.get("steps") or []:
            if step not in steps:
                errors.append(f"{where} : étape inconnue « {step} »")
        ver = video.get("verification") or {}
        if ver.get("link") not in LINKS:
            errors.append(f"{where} : verification.link doit valoir {', '.join(LINKS)}")
        if not re.match(r"^\d{4}-\d\d-\d\d$", str(ver.get("checked_on"))):
            errors.append(f"{where} : verification.checked_on doit être une date AAAA-MM-JJ")
        if video.get("recommended"):
            if status(video) in ("indisponible", "à vérifier"):
                errors.append(f"{where} : recommandée alors que le lien n'est pas vérifié")
            if not video.get("interest"):
                errors.append(f"{where} : recommandée sans intérêt pédagogique renseigné")
        for chap in video.get("chapters") or []:
            if chap.get("url") != f"{base}&t={chap.get('seconds')}s":
                errors.append(f"{where} : lien de chapitre incohérent ({chap.get('time')})")
            length = video.get("duration_seconds")
            if length and isinstance(chap.get("seconds"), int) and chap["seconds"] > length:
                errors.append(f"{where} : chapitre au-delà de la durée ({chap.get('time')})")
    return errors


def matches(video, step=None, language=None, level=None, software=None, fmt=None,
            state=None, recommended=False, query=None):
    def ok(wanted, values):
        if wanted is None:
            return True
        values = [norm(v) for v in values if v]
        return not values if norm(wanted) in UNKNOWN else norm(wanted) in values

    lang = video.get("language")
    if recommended and not video.get("recommended"):
        return False
    if query:
        chapters = [c.get("title") for c in video.get("chapters") or []]
        text = norm(" ".join(str(x) for x in [video.get("title"), video.get("channel"),
                                                video.get("interest"), video.get("notes"), *chapters] if x))
        if not all(word in text for word in norm(query).split()):
            return False
    return (ok(step, video.get("steps") or []) and ok(language, [lang, LANG_NAMES.get(lang)])
            and ok(level, [video.get("level")]) and ok(software, video.get("software") or [])
            and ok(fmt, [video.get("format")]) and ok(state, [status(video)]))


def duration(seconds):
    return "durée inconnue" if not seconds else f"{seconds // 60} min {seconds % 60:02d}"


def md(text):
    """Échappe un texte externe pour l'insérer dans du Markdown."""
    text = " ".join(str(text).split())
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return re.sub(r"([\\`*_\[\]|#~])", r"\\\1", text)


def describe(video):
    return " · ".join([
        md(video.get("channel") or "chaîne inconnue"),
        LANG_NAMES.get(video.get("language"), video.get("language") or "langue inconnue"),
        video.get("level") or "niveau inconnu",
        video.get("format") or "format inconnu",
        duration(video.get("duration_seconds")),
        ", ".join(video.get("software") or []) or "logiciel inconnu",
    ])


def render_markdown(data):
    videos, steps = data["videos"], data["steps"]
    counts = {s: sum(status(v) == s for v in videos) for s in STATUSES}
    out = [
        "# Catalogue vidéo", "",
        "<!-- Fichier généré par scripts/catalog/catalog.py build. Modifier assets/catalog/videos.json. -->", "",
        f"{len(videos)} vidéos, liens contrôlés le {data['checked_on']}. "
        + ", ".join(f"{s} : {n}" for s, n in counts.items()) + ".", "",
        "Aucune vidéo n'a été visionnée et aucune transcription n'a été consultée. « Page consultée » : titre, "
        "durée et chapitres publiés lus sur la page de la vidéo. « oEmbed vérifié » : le lien répond, le titre et "
        "la chaîne sont confirmés, rien de plus. Langue, niveau, format et étapes sont souvent déduits du titre ; "
        "le champ `*_basis` du JSON précise l'origine.", "",
        "Les vidéos appartiennent à leurs auteurs. Ce catalogue ne contient que des liens.", "",
        "## Recommandées par étape", "",
    ]
    for code, label in steps.items():
        picks = [v for v in videos if v.get("recommended") and code in (v.get("steps") or [])]
        out += [f"### {code}. {label}", ""]
        if not picks:
            out += ["Aucune vidéo vérifiée ne couvre directement cette étape. Suivre le module écrit.", ""]
            continue
        for v in picks:
            out.append(f"- [{md(v['title'])}]({v['url']}) — {describe(v)}. {md(v['interest'])}")
        out.append("")
    out += ["## Inventaire complet", ""]
    for state in STATUSES:
        group = [v for v in videos if status(v) == state]
        if not group:
            continue
        out += [f"### {state[0].upper() + state[1:]} ({len(group)})", ""]
        for v in group:
            title = md(v["title"])
            head = title if state == "indisponible" else f"[{title}]({v['url']})"
            line = f"- {head} — {describe(v)}. Étapes : {', '.join(v.get('steps') or []) or 'inconnues'}."
            if state == "indisponible":
                line += f" Identifiant : `{v['id']}`."
            if v.get("origin") != "annexe":
                line += " Ajout au corpus initial."
            if v.get("notes"):
                line += f" {md(v['notes'])}"
            out.append(line)
        out.append("")
    return "\n".join(out).rstrip() + "\n"


def render_html(data, template):
    keep = ("id", "url", "title", "channel", "language", "level", "software", "format", "steps",
            "duration_seconds", "recommended", "interest", "notes")
    videos = []
    for v in data["videos"]:
        item = {k: v.get(k) for k in keep}
        item["software"], item["steps"] = item["software"] or [], item["steps"] or []
        item["chapters"] = v.get("chapters") or []
        item["status"] = status(v)
        item["checked_on"] = (v.get("verification") or {}).get("checked_on")
        videos.append(item)
    payload = json.dumps({"checked_on": data["checked_on"], "steps": data["steps"], "videos": videos},
                         ensure_ascii=False, separators=(",", ":"))
    # Dans <script>, seule une séquence « < » peut fermer la balise : on neutralise &, < et >.
    payload = payload.replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")
    payload = payload.replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    if template.count("/*DATA*/") != 1:
        raise CatalogError("gabarit HTML invalide : un seul repère /*DATA*/ attendu")
    return template.replace("/*DATA*/", payload)


def cmd_filter(args):
    data = load(args.catalog)
    if args.step and args.step.upper() not in data["steps"] and norm(args.step) not in UNKNOWN:
        raise CatalogError(f"étape « {args.step} » inconnue. Étapes : "
                           + ", ".join(f"{k} ({v})" for k, v in data["steps"].items()))
    found = [v for v in data["videos"] if matches(
        v, args.step, args.language, args.level, args.software, args.format, args.status,
        args.recommended, args.query)]
    found.sort(key=lambda v: (not v.get("recommended"), STATUSES.index(status(v))))
    shown = found[:args.limit] if args.limit else found
    if args.json:
        print(json.dumps(shown, ensure_ascii=False, indent=1))
        return 0
    for v in shown:
        print(f"{'* ' if v.get('recommended') else '- '}{v['title']}\n  {v['url']}")
        print(f"  {describe(v)} · étapes {', '.join(v.get('steps') or []) or '?'} · {status(v)}")
        if v.get("notes"):
            print(f"  À savoir : {v['notes']}")
    print(f"\n{len(shown)} affichée(s) sur {len(found)} trouvée(s). * = recommandée.")
    return 0


def cmd_validate(args):
    errors = validate(load(args.catalog))
    for e in errors:
        print("ERREUR", e, file=sys.stderr)
    print(f"{len(errors)} erreur(s)")
    return 1 if errors else 0


def cmd_build(args):
    data = load(args.catalog)
    errors = validate(data)
    if errors:
        raise CatalogError("catalogue invalide, rien n'est écrit :\n  " + "\n  ".join(errors))
    outputs = {Path(args.markdown): render_markdown(data),
               Path(args.html): render_html(data, TEMPLATE.read_text(encoding="utf-8"))}
    stale = []
    for path, text in outputs.items():
        if args.verify:
            if not path.exists() or path.read_text(encoding="utf-8") != text:
                stale.append(str(path))
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(text.encode("utf-8"))
            print(f"écrit : {path}")
    if stale:
        raise CatalogError("fichiers générés périmés, relancer « build » : " + ", ".join(stale))
    return 0


def check_one(vid):
    """Interroge oEmbed. 401 = intégration refusée (vidéo souvent visible), 404 = introuvable."""
    import urllib.error
    import urllib.parse
    import urllib.request
    target = urllib.parse.quote(f"https://www.youtube.com/watch?v={vid}", safe="")
    try:
        with urllib.request.urlopen(f"https://www.youtube.com/oembed?format=json&url={target}", timeout=15) as r:
            body = json.load(r)
        return {"id": vid, "result": "disponible", "title": body.get("title"), "channel": body.get("author_name")}
    except urllib.error.HTTPError as exc:
        return {"id": vid, "http": exc.code, "result": {
            401: "intégration refusée, ouvrir la page pour conclure",
            403: "accès refusé, ouvrir la page pour conclure",
            404: "introuvable, ouvrir la page pour confirmer"}.get(exc.code, "blocage temporaire possible, réessayer")}
    except (OSError, ValueError) as exc:
        return {"id": vid, "result": "blocage temporaire possible, réessayer", "error": str(exc)}


def cmd_check(args):
    from concurrent.futures import ThreadPoolExecutor
    videos = [v for v in load(args.catalog)["videos"] if not args.id or v["id"] in args.id]
    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(check_one, [v["id"] for v in videos]))
    bad = [r for r in results if r["result"] != "disponible"]
    for r in bad:
        print(f"{r['id']} : {r['result']}" + (f" (HTTP {r['http']})" if r.get("http") else ""))
    print(f"{len(results) - len(bad)} lien(s) disponible(s) sur {len(results)}. Le catalogue n'est pas modifié.")
    if args.report:
        Path(args.report).write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--catalog", default=CATALOG, help="autre fichier videos.json")
    sub = p.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("filter", help="lister les vidéos selon des critères (« inconnu » accepté)")
    f.add_argument("--step", help="code d'étape, de A à I")
    f.add_argument("--language", help="code ou nom : fr, français, en...")
    f.add_argument("--level", help="débutant, intermédiaire, inconnu")
    f.add_argument("--software", help="Blender, Unity, VRoid Studio...")
    f.add_argument("--format", help="tutoriel guidé, démonstration, timelapse, inconnu")
    f.add_argument("--status", help=", ".join(STATUSES))
    f.add_argument("--query", help="mots cherchés dans titre, chaîne, chapitres et notes")
    f.add_argument("--recommended", action="store_true", help="seulement les recommandées")
    f.add_argument("--limit", type=int, default=0, help="nombre maximal de résultats")
    f.add_argument("--json", action="store_true", help="sortie JSON")
    f.set_defaults(run=cmd_filter)
    b = sub.add_parser("build", help="générer l'index Markdown et la page HTML")
    b.add_argument("--markdown", default=MD_OUT)
    b.add_argument("--html", default=HTML_OUT)
    b.add_argument("--verify", action="store_true", help="échouer si les fichiers générés sont périmés")
    b.set_defaults(run=cmd_build)
    sub.add_parser("validate", help="contrôler le catalogue").set_defaults(run=cmd_validate)
    c = sub.add_parser("check", help="contrôler les liens en ligne (réseau)")
    c.add_argument("--id", action="append", help="limiter à un identifiant, répétable")
    c.add_argument("--report", help="écrire le résultat en JSON")
    c.set_defaults(run=cmd_check)
    args = p.parse_args(argv)
    try:
        return args.run(args)
    except CatalogError as exc:
        print(f"erreur : {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
