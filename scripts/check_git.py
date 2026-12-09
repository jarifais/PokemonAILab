"""Detecta material privado y secretos comunes en el índice de Git."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import PurePosixPath


PRIVATE_DIRS = {"roms", "bios", "saves", "states", "checkpoints", "artifacts", "runs", "data", "private"}
PRIVATE_NAMES = {"credentials.json", "secrets.json"}
PRIVATE_SUFFIXES = {
    ".gb", ".gbc", ".gba", ".rgb", ".pt", ".pth", ".rom", ".bin", ".bios", ".srm", ".rtc", ".palstate", ".sgm",
    ".flash", ".eeprom", ".snap", ".db", ".zip", ".gz", ".7z", ".rar", ".pem", ".key", ".pfx", ".p12",
}
SECRET = re.compile(
    rb"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----"
    rb"|\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,}|sk-(?:proj-)?[A-Za-z0-9_-]{24,})\b"
    rb"|\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"
)


def _private_name(path: str) -> bool:
    name = PurePosixPath(path.lower())
    return (
        any(part in PRIVATE_DIRS for part in name.parts[:-1])
        or name.name in PRIVATE_NAMES
        or name.name == ".env"
        or name.name.startswith(".env.")
        or name.suffix in PRIVATE_SUFFIXES
        or name.suffix.startswith((".sav", ".state", ".sqlite", ".db-"))
        or re.fullmatch(r"\.ss[0-9]", name.suffix) is not None
    )


def main() -> int:
    index = subprocess.check_output(["git", "ls-files", "--stage", "-z"])
    failures: dict[str, str] = {}
    for entry in index.split(b"\0"):
        if not entry:
            continue
        metadata, raw_path = entry.split(b"\t", 1)
        mode, digest, stage = metadata.decode("ascii").split()
        path = raw_path.decode("utf-8", errors="replace")
        if _private_name(path):
            failures[path] = "ruta de material privado"
            continue
        if stage != "0" or mode not in {"100644", "100755"}:
            failures[path] = "entrada no revisable como archivo de texto"
            continue
        data = subprocess.check_output(["git", "cat-file", "blob", digest])
        if b"\0" in data:
            failures[path] = "contenido binario"
        else:
            try:
                data.decode("utf-8")
            except UnicodeDecodeError:
                failures[path] = "archivo no codificado como texto UTF-8"
            if SECRET.search(data):
                failures[path] = "posible credencial"

    for path, reason in failures.items():
        print(f"{reason}: {path!r}", file=sys.stderr)
    if failures:
        return 1
    print("Índice de Git verificado. Revisa también el diff antes de publicar.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
