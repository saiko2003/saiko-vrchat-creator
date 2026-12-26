#!/usr/bin/env python3
"""Construit l'archive installable et sa somme SHA-256. Dates et droits sont fixes : même Python, même contenu, même archive.

  python tools/build_release.py --out dist
"""
import argparse
import hashlib
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAME = "saiko-vrchat-creator"
SKILL = ROOT / "skills" / NAME
ALLOWED = {".md", ".txt", ".py", ".ps1", ".cs", ".json", ".html", ".jpg"}


def files():
    found = sorted(p for p in SKILL.rglob("*") if p.is_file() and "__pycache__" not in p.parts)
    odd = [p for p in found if p.suffix not in ALLOWED]
    if odd:
        raise SystemExit("fichier inattendu dans le skill : " + ", ".join(str(p.relative_to(ROOT)) for p in odd))
    return found


def version():
    return re.search(r'version:\s*"([^"]+)"', (SKILL / "SKILL.md").read_text(encoding="utf-8")).group(1)


def build(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{NAME}-v{version()}.zip"
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in files():
            info = zipfile.ZipInfo(f"{NAME}/{p.relative_to(SKILL).as_posix()}", (2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = 0o644 << 16
            data = p.read_bytes()
            if p.suffix != ".jpg":
                data = data.replace(b"\r\n", b"\n")  # même archive sous Windows et Linux
            z.writestr(info, data)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    path.with_name(path.name + ".sha256").write_bytes(f"{digest}  {path.name}\n".encode("ascii"))
    return path, digest


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", default=ROOT / "dist")
    archive, digest = build(p.parse_args().out)
    print(f"{digest}  {archive}")
    sys.exit(0)
