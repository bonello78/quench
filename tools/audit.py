#!/usr/bin/env python3
"""Audit del codice Python distribuito da Quench (custom_components/quench).

L'integrazione gira dentro Home Assistant con tutti i suoi permessi. Lo scopo
dichiarato è leggere sensori e meteo già presenti in HA, accendere e spegnere
switch di HA, salvare il proprio stato con lo Store di HA. Quindi:
  - niente rete propria, niente processi esterni, niente codice dinamico;
  - niente scritture su file: lo stato passa dallo Store di HA;
  - nessuna dipendenza esterna, o solo con versione fissata.

Uso:  python3 tools/audit.py              esce con 1 e i motivi se qualcosa non va
      python3 tools/audit.py --self-test  verifica che fallisca su una copia manomessa
"""

from __future__ import annotations

import ast
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile

ROOT = Path("custom_components/quench")

BANNED_CALLS = {"eval", "exec", "compile", "__import__", "open", "breakpoint"}
BANNED_ATTR_CALLS = {
    # os.system / os.popen. pickle e marshal sono già vietati all'import;
    # json.loads resta ammesso perché legge dati (le traduzioni), non codice.
    "system", "popen", "spawn",
    "write_text", "write_bytes", "unlink", "rmtree", "b64decode", "a85decode",
}
BANNED_MODULES = {
    "subprocess", "pickle", "marshal", "ctypes", "socket", "urllib", "http",
    "requests", "aiohttp", "httpx", "shutil", "base64", "importlib", "runpy", "multiprocessing",
}
# Moduli di HA che parlano con l'esterno: non servono allo scopo di Quench.
BANNED_HA = {"homeassistant.helpers.aiohttp_client", "homeassistant.helpers.httpx_client"}
# Host di rete ammessi nelle stringhe del codice: nessuno.
ALLOWED_HOSTS: set[str] = set()

URL = re.compile(r"https?://([^/\s\"']+)")


def audit_python(root: Path) -> list[str]:
    problems: list[str] = []
    for path in sorted(root.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        rel = path.as_posix()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    top = alias.name.split(".")[0]
                    if top in BANNED_MODULES or alias.name in BANNED_HA:
                        problems.append(f"{rel}:{node.lineno} import {alias.name}")
            elif isinstance(node, ast.ImportFrom) and node.module:
                top = node.module.split(".")[0]
                if node.level == 0 and (top in BANNED_MODULES or node.module in BANNED_HA):
                    problems.append(f"{rel}:{node.lineno} from {node.module} import ...")
            elif isinstance(node, ast.Call):
                fn = node.func
                if isinstance(fn, ast.Name) and fn.id in BANNED_CALLS:
                    problems.append(f"{rel}:{node.lineno} chiamata {fn.id}()")
                if isinstance(fn, ast.Attribute) and fn.attr in BANNED_ATTR_CALLS:
                    problems.append(f"{rel}:{node.lineno} chiamata .{fn.attr}()")
            elif isinstance(node, ast.Constant) and isinstance(node.value, str):
                for host in URL.findall(node.value):
                    if host not in ALLOWED_HOSTS:
                        problems.append(f"{rel}:{node.lineno} host di rete {host}")
    return problems


def audit_manifest(root: Path) -> list[str]:
    problems: list[str] = []
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    for req in manifest.get("requirements", []):
        if "==" not in req or "git+" in req or "://" in req:
            problems.append(f"manifest: requirement non fissato o da URL: {req}")
    return problems


def audit(root: Path = ROOT) -> list[str]:
    return audit_python(root) + audit_manifest(root)


def self_test() -> bool:
    ok = not audit()
    cases = {
        "eval": "eval('1')\n",
        "subprocess": "import subprocess\n",
        "rete": "URL = 'https://example.com/x'\n",
        "scrittura": "from pathlib import Path\nPath('x').write_text('y')\n",
    }
    for name, code in cases.items():
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp) / "quench"
            shutil.copytree(ROOT, copy)
            (copy / "injected.py").write_text(code, encoding="utf-8")
            found = audit(copy)
        print(f"self-test {name}: {'bloccato' if found else 'NON bloccato'}")
        ok = ok and bool(found)
    return ok


def main() -> int:
    if "--self-test" in sys.argv:
        return 0 if self_test() else 1
    problems = audit()
    if problems:
        print("Audit Python fallito:", file=sys.stderr)
        for p in problems:
            print(f"  - {p}", file=sys.stderr)
        return 1
    print(f"Audit Python OK: {ROOT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
