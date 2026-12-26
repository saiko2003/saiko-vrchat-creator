#!/usr/bin/env python3
"""Compile l'outil Unity et ses tests avec le compilateur fourni par Unity. Ne demande pas de licence.

Contrôle la syntaxe et l'existence des API dans cette version de Unity. N'exécute rien : voir run_unity_tests.py.
  python tests/compile_unity_tool.py --unity "C:/Program Files/Unity/Hub/Editor/2022.3.22f1/Editor/Unity.exe"
"""
import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOL = HERE.parent / "skills" / "saiko-vrchat-creator" / "assets" / "unity" / "Editor" / "SaikoAvatarAudit.cs"


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--unity", required=True)
    args = p.parse_args()
    data = Path(args.unity).resolve().parent / "Data"
    csc = next(iter(data.glob("DotNetSdkRoslyn/csc.dll")), None)
    host = next(iter(data.glob("NetCoreRuntime/dotnet*")), None)
    if not csc or not host:
        print(f"compilateur introuvable sous {data}", file=sys.stderr)
        return 2
    refs = [*data.glob("NetStandard/ref/2.1.0/*.dll"), *data.glob("Managed/UnityEngine/*.dll")]
    code = 0
    with tempfile.TemporaryDirectory() as tmp:
        for label, files in (("outil seul", [TOOL]),
                             ("outil, tests et doublure", [TOOL, HERE / "unity/Editor/SaikoAuditTests.cs", HERE / "unity/FauxSDK/FauxSDK.cs"])):
            rsp = Path(tmp) / "args.rsp"
            rsp.write_text("\n".join(["-nologo", "-nostdlib+", "-target:library", "-langversion:9.0", "-warn:4",
                                      "-define:UNITY_EDITOR;UNITY_2022_3_OR_NEWER", f'-out:"{tmp}/essai.dll"',
                                      *[f'-r:"{r}"' for r in refs], *[f'"{f}"' for f in files]]), encoding="utf-8")
            done = subprocess.run([str(host), "exec", str(csc), "-noconfig", f"@{rsp}"], capture_output=True, text=True, encoding="utf-8", errors="replace")
            print(f"{'OK' if done.returncode == 0 else 'ECHEC'} : {label}")
            if done.stdout.strip():
                print(done.stdout.strip()[:4000])
            code |= done.returncode
    return 1 if code else 0


if __name__ == "__main__":
    sys.exit(main())
