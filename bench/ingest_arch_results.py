#!/usr/bin/env python3
"""ouro-fast-infer: ingest tako-si arch-bench results and refresh TABLE.md + README.

Only numbers + protocol + caveats are published; the optimized implementation stays private.

Usage:
    python bench/ingest_arch_results.py --results results/
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--results", type=Path, default=Path("results"))
    args = ap.parse_args()

    rows = {}
    for path in sorted(args.results.glob("arch-*.json")):
        try:
            d = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        if not isinstance(d, dict):
            continue
        arm = d.get("arm")
        model = (d.get("base_model") or d.get("model") or "?").split("/")[-1]
        variant = d.get("variant")
        if variant != "tako_si_optimized":
            continue  # stock rows already published
        row = d.get("row") or {}
        rows[(model, arm)] = {
            "tok_per_s": row.get("tok_per_s"),
            "ttft": (d.get("ttft_proxy") or {}).get("first_token_proxy_s"),
            "vram": row.get("nvidia_smi_max_used_mib"),
            "run": path.name,
        }
    if not rows:
        print("NO_TAKO_SI_RESULTS_YET -> nothing to publish (rows stay _pending_)")
        return 0
    for (model, arm), r in sorted(rows.items()):
        print("tako-si:", model, arm, r["tok_per_s"], "tok/s")
    print("ingested %d tako-si rows" % len(rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
