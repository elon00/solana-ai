#!/usr/bin/env python3
"""
RSI Engine v2 — Deterministic delta & readiness gate evaluator over REA v2 output.

Compares current reports/REA_ANALYSIS.json against the previous diagnostic snapshot
(if present) and reports honest delta metrics and gate status.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def run_cycle() -> int:
    reports_dir = ROOT / "reports"
    rea_file = reports_dir / "REA_ANALYSIS.json"
    diag_file = reports_dir / "RAVEN_RSI_DIAGNOSTIC.json"

    if not rea_file.exists():
        print("RSI v2 FAIL: missing reports/REA_ANALYSIS.json (run scripts/rea_inspector.py first)")
        return 1

    rea = json.loads(rea_file.read_text(encoding="utf-8"))
    prev = json.loads(diag_file.read_text(encoding="utf-8")) if diag_file.exists() else {}

    err_count = int(rea.get("error_count", 0))
    warn_count = int(rea.get("warning_count", 0))
    src_count = int(rea.get("sources", 0))
    digest = str(rea.get("digest", ""))

    prev_err = prev.get("error_count")
    prev_warn = prev.get("warning_count")
    prev_src = prev.get("sources")
    prev_digest = prev.get("rea_digest")

    delta = {
        "sources_delta": (src_count - prev_src) if isinstance(prev_src, int) else 0,
        "error_delta": (err_count - prev_err) if isinstance(prev_err, int) else 0,
        "warning_delta": (warn_count - prev_warn) if isinstance(prev_warn, int) else 0,
        "digest_changed": (digest != prev_digest) if prev_digest else True,
    }

    # Mainnet gate remains strictly LOCKED until errors=0, warnings=0, AND external audit sign-off exists.
    if err_count > 0:
        status = "REGRESSION_OR_ERROR"
        gate = "LOCKED"
    elif warn_count > 0:
        status = "PASS_WITH_WARNINGS"
        gate = "LOCKED"
    else:
        status = "CLEAN_LOCAL_CHECKS"
        gate = "LOCKED_PENDING_EXTERNAL_AUDIT"

    cycle_id = hashlib.sha256(f"{digest}:{err_count}:{warn_count}".encode("utf-8")).hexdigest()[:16]
    diag = {
        "schema": "raven-rsi-diagnostic-v2",
        "generated_at_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "status": status,
        "cycle_id": f"0x{cycle_id}",
        "mainnet_gate": gate,
        "rea_digest": digest,
        "sources": src_count,
        "error_count": err_count,
        "warning_count": warn_count,
        "delta": delta,
        "note": "Automated checks never replace independent cryptographic or smart-contract security audits.",
    }

    reports_dir.mkdir(exist_ok=True)
    diag_file.write_text(json.dumps(diag, indent=2) + "\n", encoding="utf-8")

    print(
        f"RSI v2 {status} | cycle=0x{cycle_id} | gate={gate} "
        f"| errors={err_count} (d={delta['error_delta']}) "
        f"| warnings={warn_count} (d={delta['warning_delta']})"
    )
    return 0 if err_count == 0 else 1


if __name__ == "__main__":
    raise SystemExit(run_cycle())
