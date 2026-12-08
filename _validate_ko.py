#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Validate _extract/ko/*.ko.json against the English strings of the target RDM build.

English reference: _extract/en/<Set>.json  (create with _extract_resources.py from the
target version's Devolutions.Resources.dll; folder is gitignored).

Checks (exit code 1 on any error):
  - keys missing in ko (new in this RDM build)        -> warning (falls back to English)
  - keys in ko that no longer exist in English         -> error (obsolete)
  - composite-format placeholders {n[,a][:f]} differ   -> error (string.Format would throw / drop args)
  - broken braces in ko when English is a valid format -> error
  - empty ko value where English is non-empty          -> error
"""
from __future__ import annotations
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SETS = ["UIResources", "MsgResources", "LogResources"]
ITEM = re.compile(r"\s*(\d+)\s*(,\s*-?\d+\s*)?(:[^{}]*)?\}")


def parse(s: str):
    """Return (ok, [indices]) following .NET composite format brace rules."""
    i, n, idx = 0, len(s), []
    while i < n:
        c = s[i]
        if c == "{":
            if i + 1 < n and s[i + 1] == "{":
                i += 2; continue
            m = ITEM.match(s, i + 1)
            if not m:
                return False, idx
            idx.append(int(m.group(1))); i = m.end(); continue
        if c == "}":
            if i + 1 < n and s[i + 1] == "}":
                i += 2; continue
            return False, idx
        i += 1
    return True, idx


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    errors = warnings = 0
    for name in SETS:
        en_p = ROOT / "_extract" / "en" / f"{name}.json"
        ko_p = ROOT / "_extract" / "ko" / f"{name}.ko.json"
        if not en_p.exists():
            print(f"[skip] {en_p} not found (run _extract_resources.py for the target RDM build)")
            continue
        en = json.loads(en_p.read_text(encoding="utf-8"))
        ko = json.loads(ko_p.read_text(encoding="utf-8"))
        missing = [k for k in en if k not in ko]
        obsolete = [k for k in ko if k not in en]
        bad = []
        for k, v in ko.items():
            if k not in en:
                continue
            e = en[k] or ""
            if e and not v:
                bad.append((k, "empty")); continue
            ok_e, ie = parse(e)
            if not ok_e:
                continue  # English itself is not a format string
            ok_k, ik = parse(v)
            if not ok_k:
                bad.append((k, "broken braces"))
            elif sorted(set(ik)) != sorted(set(ie)):
                bad.append((k, f"placeholders ko={sorted(set(ik))} en={sorted(set(ie))}"))
        print(f"[{name}] en={len(en)} ko={len(ko)} missing={len(missing)} obsolete={len(obsolete)} errors={len(bad)}")
        for k in missing[:20]:
            print(f"   missing (English fallback): {k}")
        for k in obsolete:
            print(f"   OBSOLETE: {k}")
        for k, why in bad:
            print(f"   ERROR {k}: {why}\n      EN: {en[k]!r}\n      KO: {ko[k]!r}")
        warnings += len(missing)
        errors += len(obsolete) + len(bad)
    print(f"total errors={errors} warnings={warnings}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
