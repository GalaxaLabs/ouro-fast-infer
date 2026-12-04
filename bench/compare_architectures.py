#!/usr/bin/env python3
"""ouro-fast-infer: build the architecture comparison table from results/*.json.

Groups measured rows by `base_model` and `variant`:
  variant = stock_baseline    -> "<base> (stock)"
  variant = tako_si_optimized -> "<base> + tako-si decode path (optimized)"

Only measured rows are printed; an unmeasured cell renders as `-`. No placeholder
rows are emitted, so the table never claims an arm that did not run.

Usage:
    python bench/compare_architectures.py --results results/ --out TABLE.md
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

MODELS = [
    "Ouro-1.4B-Thinking",
    "Qwen3-1.7B",
    "SmolLM2-1.7B-Instruct",
]
ARMS = {
    "stock_baseline": "stock",
    "tako_si_optimized": "tako-si",
}
ARM_LABELS = {
    "tako-si-grammar": "tako-si decode path (grammar-constrained)",
    "tako-si-witness": "tako-si decode path (grammar + execution witness)",
    "tako-si-batch4": "tako-si decode path (grammar, 4-way parallel branches)",
}


def display(model: str, variant: str, arm: str) -> str:
    # Stock rows carry the upstream model's name; tako_si_optimized rows are OURS
    # and are published under the tako-si name only (the base model each row was
    # measured against stays in the run JSON's `base_model` field).
    if variant != "tako_si_optimized":
        return "%s (stock)" % model
    return ARM_LABELS.get(arm, "tako-si decode path (%s)" % arm.replace("tako-si-", ""))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--results", type=Path, default=Path("results"))
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args()

    def model_from_name(path: Path) -> str | None:
        n = path.name
        if "public-parallel" in n or "ouro" in n:
            return "Ouro-1.4B-Thinking"
        for slug, full in (("ouro-1.4b", "Ouro-1.4B-Thinking"),
                           ("qwen3-1.7b", "Qwen3-1.7B"),
                           ("smollm2-1.7b", "SmolLM2-1.7B-Instruct")):
            if slug in n:
                return full
        return None

    rows = []
    for path in sorted(args.results.glob("*.json")):
        try:
            d = json.loads(Path(path).read_text(encoding="utf-8"))
        except Exception:
            continue
        if not isinstance(d, dict):
            continue
        variant = d.get("variant")
        arm = d.get("arm")
        model = d.get("base_model") or d.get("model_id") or d.get("model")
        ttft = (d.get("ttft_proxy") or {}).get("first_token_proxy_s")
        entries = []
        if isinstance(d.get("rows"), list) and d["rows"]:
            # parallel-branch file: one row per mode (sequential/batched)
            for r in d["rows"]:
                entries.append((r, r.get("mode") or "row", r.get("branches")))
        else:
            r = d.get("row") or (d.get("runs") or [{}])[0]
            entries.append((r, arm or "stock", r.get("batch")))
        for r, arm_label, branch in entries:
            rows.append({
                "model": (model or model_from_name(path) or "?").split("/")[-1],
                "variant": variant or ("stock_baseline"
                                       if str(arm_label).startswith("stock")
                                       else ("tako_si_optimized"
                                             if str(arm_label).startswith("tako-si")
                                             else "stock_baseline")),
                "arm": str(arm_label),
                "branch": branch,
                "tok_per_s": r.get("tok_per_s"),
                "ttft": ttft,
                "vram": r.get("nvidia_smi_max_used_mib"),
                "run": path.name,
            })

    lines = [
        "| display name | variant | tok/s | TTFT proxy (s) | peak VRAM (MiB) | run |",
        "|---|---|---|---|---|---|",
        "| _tags_: `[R&D-PROTOTYPE]` `canonical=false` `capability_claim=NONE` | | | | | |",
    ]
    for r in rows:
        key = (r["model"], r["arm"])
        name = display(r["model"], r["variant"], r["arm"])
        if r["variant"] == "stock_baseline" and r["arm"] in ("sequential", "batched"):
            name = "%s (%s%s)" % (r["model"], r["arm"],
                                   "-%s" % r["branch"] if r["branch"] else "")
        lines.append("| %s | %s | %s | %s | %s | `%s` |" % (
            name,
            r["variant"],
            r["tok_per_s"] if r["tok_per_s"] is not None else "-",
            r["ttft"] if r["ttft"] is not None else "-",
            r["vram"] if r["vram"] is not None else "-",
            r["run"],
        ))
    table = "\n".join(lines) + "\n"
    if args.out:
        args.out.write_text(table, encoding="utf-8")
        print("WROTE", args.out)
    print(table)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())