#!/usr/bin/env python3
"""
REA Inspector v2 — Real static inventory, syntax, Lean, encoding, and repo-hygiene analyzer.

Zero third-party dependencies. Runs cleanly on Python 3.10+ across Linux/macOS/Windows.
Exits non-zero ONLY on genuine syntax/parse errors or Lean `sorry` stubs.
"""
from __future__ import annotations

import ast
import datetime as dt
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXCLUDE_DIRS = {
    ".git", "node_modules", "dist", "build", ".lake", "__pycache__",
    ".next", "out", "coverage", "artifacts", "cache", "target", "reports",
}
SOURCE_EXTS = {
    ".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs",
    ".sol", ".rs", ".move", ".lean", ".sh", ".ps1",
}
SORRY_RE = re.compile(r"\bsorry\b")
AXIOM_RE = re.compile(r"^\s*axiom\s+", re.MULTILINE)
PLACEHOLDER_SEC_RE = re.compile(r"Use this section to tell people|5\.1\.x", re.IGNORECASE)


def should_skip(path: Path) -> bool:
    return any(part in EXCLUDE_DIRS for part in path.relative_to(ROOT).parts)


def strip_lean_comments_and_strings(text: str) -> str:
    """Remove Lean line comments (--), nested block comments (/- -/), char literals, and string literals
    while preserving token boundaries (spaces) and line numbers (newlines)."""
    out: list[str] = []
    i, n = 0, len(text)
    block_depth = 0
    while i < n:
        if block_depth > 0:
            if text[i : i + 2] == "/-":
                block_depth += 1
                i += 2
            elif text[i : i + 2] == "-/":
                block_depth -= 1
                i += 2
                if block_depth == 0:
                    out.append(" ")
            else:
                if text[i] == "\n":
                    out.append("\n")
                i += 1
        elif text[i : i + 2] == "/-":
            block_depth = 1
            i += 2
        elif text[i : i + 2] == "--":
            while i < n and text[i] != "\n":
                i += 1
            out.append(" ")
        elif text[i] == "'" and i + 2 < n:
            # Handle Lean character literals (including '"' and escaped chars like '\'')
            if text[i + 1] == "\\" and i + 3 < n and text[i + 3] == "'":
                out.append("''")
                i += 4
            elif text[i + 2] == "'" and text[i + 1] != "\n":
                out.append("''")
                i += 3
            else:
                out.append(text[i])
                i += 1
        elif text[i] == '"':
            i += 1
            while i < n and text[i] != '"':
                if text[i] == "\\" and i + 1 < n:
                    i += 2
                else:
                    if text[i] == "\n":
                        out.append("\n")
                    i += 1
            i += 1
            out.append('""')
        else:
            out.append(text[i])
            i += 1
    return "".join(out)


def inspect() -> int:
    errors: list[dict[str, str]] = []
    warnings: list[dict[str, str]] = []
    ext_counts: Counter[str] = Counter()
    all_sources: list[Path] = []
    digest_files: list[Path] = []
    lean_sorry = 0
    lean_axioms = 0
    lean_toolchains: dict[str, str] = {}

    for p in sorted(ROOT.rglob("*")):
        if not p.is_file() or should_skip(p):
            continue
        rel = p.relative_to(ROOT).as_posix()
        digest_files.append(p)

        # Check lean-toolchain files
        if p.name == "lean-toolchain":
            try:
                lean_toolchains[rel] = p.read_text(encoding="utf-8").strip()
            except Exception as exc:
                errors.append({"file": rel, "kind": "encoding", "detail": str(exc)})
            continue

        # Validate key JSON config files
        if p.name in ("package.json", "tsconfig.json", "foundry.json", "lake-manifest.json"):
            try:
                json.loads(p.read_text(encoding="utf-8"))
            except UnicodeDecodeError as exc:
                warnings.append({"file": rel, "kind": "non_utf8", "detail": str(exc)})
            except json.JSONDecodeError as exc:
                # tsconfig.json allows comments/trailing commas in TS; warn instead of hard-fail
                if p.name == "tsconfig.json":
                    warnings.append({"file": rel, "kind": "jsonc_or_syntax", "detail": str(exc)})
                else:
                    errors.append({"file": rel, "kind": "json_syntax", "detail": str(exc)})

        # Check UTF-8 on index.html
        if rel == "index.html":
            try:
                html_text = p.read_text(encoding="utf-8")
                if "An application built with Google AI Studio" in html_text:
                    warnings.append({"file": rel, "kind": "template_meta", "detail": "Default AI Studio meta description"})
            except UnicodeDecodeError as exc:
                warnings.append({"file": rel, "kind": "non_utf8_html", "detail": str(exc)})

        if p.suffix.lower() not in SOURCE_EXTS:
            continue

        all_sources.append(p)
        ext_counts[p.suffix.lower()] += 1

        try:
            text = p.read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            warnings.append({"file": rel, "kind": "non_utf8_source", "detail": str(exc)})
            continue

        if p.suffix.lower() == ".py":
            try:
                compile(text, rel, "exec")
            except (SyntaxError, ValueError) as exc:
                detail = f"line {exc.lineno}: {exc.msg}" if isinstance(exc, SyntaxError) else str(exc)
                errors.append({"file": rel, "kind": "python_syntax", "detail": detail})

        if p.suffix.lower() == ".lean":
            stripped = strip_lean_comments_and_strings(text)
            s_hits = len(SORRY_RE.findall(stripped))
            a_hits = len(AXIOM_RE.findall(stripped))
            lean_sorry += s_hits
            lean_axioms += a_hits
            if s_hits > 0:
                errors.append({"file": rel, "kind": "lean_sorry", "detail": f"{s_hits} sorry occurrence(s)"})
            if a_hits > 0:
                warnings.append({"file": rel, "kind": "lean_custom_axiom", "detail": f"{a_hits} custom axiom declaration(s)"})

    # Hygiene checks
    has_license = any((ROOT / name).exists() for name in ("LICENSE", "LICENSE.md", "LICENSE-MIT", "LICENSE-APACHE"))
    if not has_license:
        warnings.append({"file": "LICENSE", "kind": "missing_license", "detail": "No LICENSE file found"})

    sec_path = ROOT / "SECURITY.md"
    if not sec_path.exists():
        warnings.append({"file": "SECURITY.md", "kind": "missing_security_policy", "detail": "No SECURITY.md found"})
    else:
        try:
            sec_text = sec_path.read_text(encoding="utf-8", errors="replace")
            if PLACEHOLDER_SEC_RE.search(sec_text):
                warnings.append({"file": "SECURITY.md", "kind": "placeholder_security_policy", "detail": "Unfilled GitHub SECURITY.md template"})
        except Exception:
            pass

    # Deterministic digest over ALL inspected repository files (source + configs + docs + workflows)
    sha = hashlib.sha256()
    for f in digest_files:
        rel = f.relative_to(ROOT).as_posix()
        sha.update(rel.encode("utf-8"))
        sha.update(b"\0")
        sha.update(f.read_bytes())
        sha.update(b"\0")
    digest = sha.hexdigest()

    status = "PASS" if len(errors) == 0 else "FAIL"
    report = {
        "schema": "rea-analysis-v2",
        "generated_at_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "status": status,
        "sources": len(all_sources),
        "extensions": dict(ext_counts.most_common()),
        "digest": f"sha256:{digest}",
        "lean": {
            "toolchains": lean_toolchains,
            "sorry_count": lean_sorry,
            "custom_axiom_count": lean_axioms,
        },
        "hygiene": {
            "has_license": has_license,
            "has_security_md": sec_path.exists(),
        },
        "error_count": len(errors),
        "warning_count": len(warnings),
        "errors": errors[:50],
        "warnings": warnings[:50],
    }

    out_dir = ROOT / "reports"
    out_dir.mkdir(exist_ok=True)
    (out_dir / "REA_ANALYSIS.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    print(
        f"REA v2 {status} | sources={len(all_sources)} | errors={len(errors)} "
        f"| warnings={len(warnings)} | lean_sorry={lean_sorry} | digest={digest[:16]}"
    )
    for err in errors[:10]:
        print(f"  [ERROR] {err['file']} ({err['kind']}): {err['detail']}")
    for warn in warnings[:10]:
        print(f"  [WARN]  {warn['file']} ({warn['kind']}): {warn['detail']}")
    return 0 if status == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(inspect())
