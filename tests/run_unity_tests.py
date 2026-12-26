#!/usr/bin/env python3
"""Tests Unity dans un projet jetable, sans SDK puis avec une doublure du SDK.

Prérequis : Unity 2022.3.22f1 avec une licence active, et un mannequin.fbx produit par make_rigged_mannequin.py.
  python tests/run_unity_tests.py --unity "C:/Program Files/Unity/Hub/Editor/2022.3.22f1/Editor/Unity.exe" --fbx sortie/mannequin/mannequin.fbx
"""
import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOL = HERE.parent / "skills" / "saiko-vrchat-creator" / "assets" / "unity" / "Editor" / "SaikoAvatarAudit.cs"


def launch(unity, project, log):
    done = subprocess.run([unity, "-batchmode", "-nographics", "-projectPath", str(project), "-executeMethod",
                           "SaikoAuditTests.Run", "-logFile", str(log)], timeout=900)
    text = log.read_text(encoding="utf-8", errors="replace") if log.exists() else ""
    lines = [x for x in text.splitlines() if x.startswith("SAIKO ")]
    print("\n".join(dict.fromkeys(lines)) or "\n".join(x for x in text.splitlines() if "error" in x.lower())[:3000])
    return done.returncode


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--unity", required=True)
    p.add_argument("--fbx", required=True)
    p.add_argument("--work", help="dossier du projet jetable (défaut : dossier temporaire supprimé à la fin)")
    args = p.parse_args()
    temp = None if args.work else tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
    project = Path(args.work or temp.name) / "projet"
    editor = project / "Assets" / "Editor"
    for d in (editor, project / "Packages", project / "ProjectSettings"):
        d.mkdir(parents=True, exist_ok=True)
    (project / "Packages" / "manifest.json").write_text('{"dependencies":{"com.unity.modules.animation":"1.0.0","com.unity.modules.physics":"1.0.0"}}')
    (project / "ProjectSettings" / "ProjectVersion.txt").write_text("m_EditorVersion: 2022.3.22f1\n")
    shutil.copy(TOOL, editor)
    shutil.copy(HERE / "unity" / "Editor" / "SaikoAuditTests.cs", editor)
    shutil.copy(args.fbx, project / "Assets" / "mannequin.fbx")
    codes = []
    fake = project / "Assets" / "FauxSDK"
    for label in ("sans SDK", "avec doublure du SDK"):
        if label != "sans SDK":
            shutil.copytree(HERE / "unity" / "FauxSDK", fake, dirs_exist_ok=True)
        print(f"--- {label}")
        codes.append(launch(args.unity, project, project / f"journal-{len(codes)}.txt"))
    if temp:
        temp.cleanup()
    return 1 if any(codes) else 0


if __name__ == "__main__":
    sys.exit(main())
