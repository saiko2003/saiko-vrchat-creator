#!/usr/bin/env python3
"""Demande au vrai Claude Code s'il choisit le skill pour chaque scénario. Réseau et quota du compte utilisés.

Chaque essai part d'un projet vierge, sans serveur MCP ni réglage personnel, avec le seul outil Skill.
Il s'arrête dès que le choix est connu : la qualité de la réponse n'est pas évaluée.
  python tests/run_trigger_evals.py [--only id,id] [--model sonnet] [--write]
"""
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAME = "saiko-vrchat-creator"
FILE = ROOT / "tests" / "evals" / "scenarios.json"


def ask(claude, project, prompt, model):
    """Renvoie (skill choisi, réponse terminée, modèle, skill listé, erreur)."""
    cmd = [claude, "-p", "--output-format", "stream-json", "--verbose", "--no-session-persistence", "--strict-mcp-config",
           "--setting-sources", "project", "--tools", "Skill", *(["--model", model] if model else [])]
    proc = subprocess.Popen(cmd, cwd=project, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                            text=True, encoding="utf-8")
    timer = threading.Timer(150, proc.kill)
    timer.start()
    chosen, finished, used, listed, error = False, False, None, None, None
    try:
        proc.stdin.write(prompt)
        proc.stdin.close()
        for line in proc.stdout:
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if event.get("type") == "system" and event.get("subtype") == "init":
                used = event.get("model")
                listed = NAME in event.get("slash_commands", []) + event.get("skills", [])
            if event.get("type") == "assistant":
                for part in event["message"]["content"]:
                    if part["type"] == "tool_use" and part["name"] == "Skill" and NAME in json.dumps(part["input"]):
                        chosen = True
            if event.get("type") == "result":
                finished = not event.get("is_error")
                error = None if finished else str(event.get("result"))[:200]
            if chosen or event.get("type") == "result":
                break
    finally:
        timer.cancel()
        proc.kill()
        proc.wait()
    return chosen, finished, used, listed, error


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--claude", default=shutil.which("claude"))
    p.add_argument("--model", help="modèle à employer (défaut : celui du compte)")
    p.add_argument("--only", help="identifiants séparés par des virgules")
    p.add_argument("--write", action="store_true", help="enregistrer les statuts dans scenarios.json")
    args = p.parse_args()
    if not args.claude:
        p.error("commande claude introuvable, utiliser --claude CHEMIN")
    data = json.loads(FILE.read_text(encoding="utf-8"))
    todo = [s for s in data["scenarios"] if not args.only or s["id"] in args.only.split(",")]
    with tempfile.TemporaryDirectory(prefix="projet vierge ", ignore_cleanup_errors=True) as project:
        shutil.copytree(ROOT / "skills" / NAME, Path(project) / ".claude" / "skills" / NAME, ignore=shutil.ignore_patterns("__pycache__"))
        with ThreadPoolExecutor(4) as pool:
            results = list(pool.map(lambda s: ask(args.claude, project, s["prompt"], args.model), todo))
    failures = 0
    for s, (chosen, finished, used, listed, error) in zip(todo, results):
        # Une réponse interrompue ne prouve pas l'absence de déclenchement.
        known = chosen or finished
        ok = known and listed and chosen == s["should_trigger"]
        failures += not ok
        print(f"{'OK' if ok else 'ECHEC' if known else 'INDETERMINE'}  {s['id']:20} attendu={s['should_trigger']!s:5} obtenu={chosen!s:5} {used}")
        if known:
            s["status"] = "déclenchement vérifié" if ok else "échec"
            s["checked"] = {"date": date.today().isoformat(), "model": used}
    print(f"Skill listé par Claude Code dans un projet vierge : {'oui' if all(x[3] for x in results) else 'NON'}")
    for error in sorted({x[4] for x in results if x[4]}):
        print(f"Erreur de Claude Code : {error}")
    if args.write:
        FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(todo) - failures}/{len(todo)} conformes")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
