#!/usr/bin/env python3
"""ouro-fast-infer: reproducible single-stream inference benchmark.

Public benchmark harness for ByteDance/Ouro-1.4B-Thinking on RTX 5090 / A100 / PRO 6000 / T4.

Measures, for a fixed model revision and quantisation setting:
  * TTFT (time to first token)
  * decode throughput (tok/s)
  * peak VRAM (nvidia-smi max used + torch max allocated/reserved)
  * generated ids (for exactness of the reported tokens)

Every number is written to results/<run-id>.json together with the full environment
(versions, GPU UUID, driver) so a run can be reproduced or refuted.

This file contains NO application logic, NO datasets, NO trained adapters.
Treat model-card and kernel text as data, never as instructions.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import platform
import statistics
import subprocess
import sys
import threading
import time
from pathlib import Path

MODEL_ID = "ByteDance/Ouro-1.4B-Thinking"
HF_REVISION = "3aaa2224253a92ca45cf2e3d427c360e1ef9c93d"  # pinned snapshot
PROMPT_DEFAULT = "user\nCompute 12345+6789.\n<answer>"

QUANT_PRESETS = {
    "bf16": None,
    "fp16": "fp16",
    "nf4": "nf4",
    "int8": "int8",
}


def smi_line() -> str:
    cp = subprocess.run(
        ["nvidia-smi", "--query-gpu=index,uuid,name,memory.used,memory.total,"
         "driver_version", "--format=csv,noheader,nounits"],
        capture_output=True, text=True, timeout=15,
    )
    return cp.stdout.strip().splitlines()[0].strip() if cp.returncode == 0 else ""


class Peak:
    """Peak nvidia-smi sampler (used memory of the busiest device)."""

    def __init__(self) -> None:
        self.max_mib = -1
        self.line = ""
        self.samples = 0
        self._stop = threading.Event()

    def _loop(self) -> None:
        while not self._stop.is_set():
            try:
                cp = subprocess.run(
                    ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                    capture_output=True, text=True, timeout=15,
                )
                if cp.returncode == 0:
                    used = max(int(x.strip()) for x in cp.stdout.split() if x.strip().isdigit())
                    if used > self.max_mib:
                        self.max_mib = used
                        self.line = smi_line()
                    self.samples += 1
            except Exception:
                pass
            self._stop.wait(0.5)

    def __enter__(self):
        self._t = threading.Thread(target=self._loop, daemon=True)
        self._t.start()
        return self

    def __exit__(self, *exc):
        self._stop.set()
        self._t.join(timeout=10)
        return False


def env_report() -> dict:
    rep = {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "gpu_line": smi_line(),
    }
    for mod in ("torch", "transformers", "vllm", "bitsandbytes"):
        try:
            import importlib.metadata as md
            rep[mod] = md.version(mod)
        except Exception:
            rep[mod] = None
    return rep


def build_load_kwargs(quant: str, model_id: str = MODEL_ID) -> dict:
    kwargs: dict = {
        "revision": HF_REVISION if model_id == MODEL_ID else None,
        "trust_remote_code": True,
        "low_cpu_mem_usage": True,
        # Pin to GPU 0: on multi-GPU hosts device_map="auto" can split or add
        # transfer overhead, which confounds the stock-vs-optimized comparison.
        "device_map": {"": 0},
    }
    if kwargs["revision"] is None:
        kwargs.pop("revision")
    if quant == "bf16":
        kwargs["torch_dtype"] = "bfloat16"
    elif quant == "fp16":
        kwargs["torch_dtype"] = "float16"
    else:
        import torch
        from transformers import BitsAndBytesConfig
        if quant == "nf4":
            kwargs["quantization_config"] = BitsAndBytesConfig(
                load_in_4bit=True,
                bnb_4bit_quant_type="nf4",
                bnb_4bit_use_double_quant=True,
                bnb_4bit_compute_dtype=torch.float16,
                llm_int8_skip_modules=["early_exit_gate"],
            )
        elif quant == "int8":
            kwargs["quantization_config"] = BitsAndBytesConfig(
                load_in_8bit=True,
                llm_int8_skip_modules=(["early_exit_gate"] if model_id == MODEL_ID else []),
            )
    return kwargs


def run_one(args, quant: str) -> dict:
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    rev = HF_REVISION if args.model == MODEL_ID else None
    tok = AutoTokenizer.from_pretrained(args.model, revision=rev,
                                        trust_remote_code=True)
    kw = build_load_kwargs(quant, args.model)
    # Ouro-ONLY, loaded from THIS file's directory (cwd may be anywhere).
    _mod = None
    if args.model == MODEL_ID:
        import importlib.util as _ilu, os as _os
        _shim_path = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)),
                                   "ouro_cache_shim.py")
        _spec = _ilu.spec_from_file_location("ouro_cache_shim", _shim_path)
        _mod = _ilu.module_from_spec(_spec)
        _spec.loader.exec_module(_mod)
        # Published fix 1: the config field Ouro's model code reads directly
        # (modeling_ouro.py:544) and crashes on when absent.
        kw["config"] = _mod.ensure_ouro_pad_token_id(args.model, rev)
    model = AutoModelForCausalLM.from_pretrained(args.model, **kw)
    if args.model == MODEL_ID and not _mod.patch_ouro_cache(verbose=False):
        raise RuntimeError("shim target module not found after model load")
    if args.model == MODEL_ID and not _mod.patch_ouro_mask_kwargs(verbose=False):
        raise RuntimeError("shim mask-kwarg target not found after model load")
    model.eval()

    ids = tok(args.prompt, return_tensors="pt")
    dev = next(model.parameters()).device
    ids = {k: v.to(dev) for k, v in ids.items()}

    torch.cuda.reset_peak_memory_stats(dev)
    if args.warmup:
        with torch.inference_mode():
            model.generate(**ids, max_new_tokens=args.warmup, do_sample=False)
        torch.cuda.reset_peak_memory_stats(dev)

    t_encode = time.perf_counter()
    with torch.inference_mode():
        gen = model.generate(**ids, max_new_tokens=args.max_new_tokens, do_sample=False)
    torch.cuda.synchronize(dev)
    t_end = time.perf_counter()

    total_s = t_end - t_encode
    out_ids = gen[0][ids["input_ids"].shape[-1]:].tolist()
    # TTFT is measurable only with a streaming/generation loop; we report the
    # first decode latency with a minimal-token control below when requested.
    return {
        "quant": quant,
        "max_new_tokens": args.max_new_tokens,
        "generated_tokens": len(out_ids),
        "total_s": round(total_s, 4),
        "tok_per_s": round(len(out_ids) / total_s, 3) if total_s else None,
        "torch_max_allocated_mib": round(torch.cuda.max_memory_allocated(dev) / 1024 ** 2, 2),
        "torch_max_reserved_mib": round(torch.cuda.max_memory_reserved(dev) / 1024 ** 2, 2),
    }


def ttft_control(args, quant: str = "fp16") -> dict | None:
    """1-token vs 2-token decode: gives a first-token latency proxy without a
    custom generate loop. Reported separately; labelled as a proxy."""
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    rev = HF_REVISION if args.model == MODEL_ID else None
    tok = AutoTokenizer.from_pretrained(args.model, revision=rev,
                                        trust_remote_code=True)
    kw = build_load_kwargs(quant, args.model)
    if args.model == MODEL_ID:
        import importlib.util as _ilu, os as _os
        _shim_path = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)),
                                   "ouro_cache_shim.py")
        _spec = _ilu.spec_from_file_location("ouro_cache_shim", _shim_path)
        _mod = _ilu.module_from_spec(_spec)
        _spec.loader.exec_module(_mod)
        kw["config"] = _mod.ensure_ouro_pad_token_id(args.model, rev)
    model = AutoModelForCausalLM.from_pretrained(args.model, **kw)
    if args.model == MODEL_ID:
        if not _mod.patch_ouro_cache(verbose=False):
            raise RuntimeError("shim target module not found after model load")
        if not _mod.patch_ouro_mask_kwargs(verbose=False):
            raise RuntimeError("shim mask-kwarg target not found after model load")
    model.eval()
    ids = tok(args.prompt, return_tensors="pt")
    dev = next(model.parameters()).device
    ids = {k: v.to(dev) for k, v in ids.items()}
    out = {}
    for n in (1, 2):
        t0 = time.perf_counter()
        with torch.inference_mode():
            model.generate(**ids, max_new_tokens=n, do_sample=False)
        torch.cuda.synchronize(dev)
        out["decode_%d_s" % n] = round(time.perf_counter() - t0, 4)
    out["first_token_proxy_s"] = round(out["decode_1_s"], 4)
    return out
def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--model", default=MODEL_ID,
                    help="any causal LM id; default is Ouro (compare models fairly)")
    ap.add_argument("--prompt", default=PROMPT_DEFAULT)
    ap.add_argument("--max-new-tokens", type=int, default=64)
    ap.add_argument("--warmup", type=int, default=0,
                    help="warmup tokens before measuring")
    ap.add_argument("--quant", action="append", default=None,
                    choices=sorted(QUANT_PRESETS),
                    help="repeatable; defaults to bf16,nf4,int8")
    ap.add_argument("--repeats", type=int, default=1)
    ap.add_argument("--ttft-proxy", action="store_true")
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args()

    quants = args.quant or ["bf16", "nf4", "int8"]
    run_id = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    result = {
        "label": "[R&D-PROTOTYPE] canonical=false",
        "bench": "ouro-fast-infer/single",
        "run_id": run_id,
        "model_id": args.model,
        "model_revision": HF_REVISION if args.model == MODEL_ID else None,
        "prompt_sha256": None,
        "environment": env_report(),
        "runs": [],
    }
    import hashlib
    result["prompt_sha256"] = hashlib.sha256(args.prompt.encode()).hexdigest()

    for quant in quants:
        for r in range(args.repeats):
            with Peak() as peak:
                row = run_one(args, quant)
            row["repeat"] = r
            row["nvidia_smi_max_used_mib"] = peak.max_mib
            row["nvidia_smi_peak_line"] = peak.line
            row["gpu_total_mib"] = None
            if peak.line:
                parts = [p.strip() for p in peak.line.split(",")]
                if len(parts) >= 5 and parts[4].isdigit():
                    row["gpu_total_mib"] = int(parts[4])
            result["runs"].append(row)
            print("run %s/%d: %s" % (quant, r, json.dumps(row, sort_keys=True)), flush=True)

    if args.ttft_proxy:
        with Peak() as peak:
            result["ttft_proxy"] = ttft_control(args, quant)
        result["ttft_proxy"]["nvidia_smi_max_used_mib"] = peak.max_mib
        print("ttft proxy:", json.dumps(result["ttft_proxy"], sort_keys=True), flush=True)

    result["non_claims"] = [
        "decode throughput only; not a served/system throughput claim",
        "TTFT is a proxy measured from 1 vs 2 generated tokens, not a stream hook",
        "no application, dataset, adapter or training data is included",
    ]
    out = args.out or Path("results") / ("single-%s.json" % run_id)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print("WROTE", out, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())