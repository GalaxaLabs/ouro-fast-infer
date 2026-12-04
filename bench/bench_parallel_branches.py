#!/usr/bin/env python3
"""ouro-fast-infer: reproducible batched-parallel-branch benchmark.

Measures how batching N independent decode streams (parallel latent / parallel
exploration branches) changes per-stream latency, aggregate tok/s and peak VRAM,
against sequential decoding of the same N streams.

Generic measurement harness only: no application logic, no datasets, no adapters.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import threading
import time
from pathlib import Path

MODEL_ID = "ByteDance/Ouro-1.4B-Thinking"
HF_REVISION = "3aaa2224253a92ca45cf2e3d427c360e1ef9c93d"
PROMPT_DEFAULT = "user\nCompute 111+222.\n<answer>"


class Peak:
    def __init__(self) -> None:
        import subprocess
        self.subprocess = subprocess
        self.max_mib = -1
        self.line = ""
        self._stop = threading.Event()

    def _loop(self):
        while not self._stop.is_set():
            try:
                cp = self.subprocess.run(
                    ["nvidia-smi", "--query-gpu=memory.used,name",
                     "--format=csv,noheader,nounits"],
                    capture_output=True, text=True, timeout=15)
                if cp.returncode == 0:
                    used = max(int(x.strip().split(",")[0])
                               for x in cp.stdout.splitlines() if x.strip())
                    if used > self.max_mib:
                        self.max_mib = used
                        self.line = cp.stdout.strip().splitlines()[0]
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


def load(model_id: str, quant: str):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    kwargs = {"revision": HF_REVISION if model_id == MODEL_ID else None,
              "trust_remote_code": True,
              "low_cpu_mem_usage": True, "device_map": {"": 0}}
    if kwargs["revision"] is None:
        kwargs.pop("revision")
    if quant == "bf16":
        kwargs["torch_dtype"] = "bfloat16"
    elif quant == "fp16":
        kwargs["torch_dtype"] = "float16"
    else:
        from transformers import BitsAndBytesConfig
        if quant == "nf4":
            kwargs["quantization_config"] = BitsAndBytesConfig(
                load_in_4bit=True, bnb_4bit_quant_type="nf4",
                bnb_4bit_use_double_quant=True,
                bnb_4bit_compute_dtype=torch.float16,
                llm_int8_skip_modules=(["early_exit_gate"] if model_id == MODEL_ID else []))
        elif quant == "int8":
            kwargs["quantization_config"] = BitsAndBytesConfig(
                load_in_8bit=True,
                llm_int8_skip_modules=(["early_exit_gate"] if model_id == MODEL_ID else []))
    _rev = kwargs.get("revision")
    tok = AutoTokenizer.from_pretrained(model_id, revision=_rev,
                                        trust_remote_code=True)
    model = AutoModelForCausalLM.from_pretrained(model_id, **kwargs)
    # Load the published shim from THIS file's directory (cwd may be anywhere).
    import importlib.util as _ilu, os as _os
    _shim_path = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "ouro_cache_shim.py")
    _spec = _ilu.spec_from_file_location("ouro_cache_shim", _shim_path)
    _mod = _ilu.module_from_spec(_spec)
    _spec.loader.exec_module(_mod)
    if not _mod.patch_ouro_cache(verbose=False):
        raise RuntimeError("shim target module not found after model load")
    if not _mod.patch_ouro_mask_kwargs(verbose=False):
        raise RuntimeError("shim mask-kwarg target not found after model load")
    model.eval()
    return model, tok


def time_batch(model, ids_list, device, max_new_tokens: int) -> tuple[float, int]:
    import torch
    torch.cuda.reset_peak_memory_stats(device)
    t0 = time.perf_counter()
    with torch.inference_mode():
        out = model.generate(input_ids=ids_list, attention_mask=None
                             if ids_list.dtype == torch.long else None,
                             max_new_tokens=max_new_tokens, do_sample=False)
    torch.cuda.synchronize(device)
    dt_s = time.perf_counter() - t0
    produced = (out.shape[-1] - ids_list.shape[-1]) * ids_list.shape[0]
    return dt_s, int(produced)


def sequential(model, tok, prompts, device, max_new_tokens):
    import torch
    total_s = 0.0
    tokens = 0
    for p in prompts:
        ids = tok(p, return_tensors="pt").input_ids.to(device)
        s, n = time_batch(model, ids, device, max_new_tokens)
        total_s += s
        tokens += n
    return total_s, tokens


def batched(model, tok, prompts, device, max_new_tokens):
    import torch
    enc = tok(prompts, return_tensors="pt", padding=True, truncation=True)
    ids = enc.input_ids.to(device)
    mask = enc.attention_mask.to(device)
    t0 = time.perf_counter()
    with torch.inference_mode():
        model.generate(input_ids=ids, attention_mask=mask,
                       max_new_tokens=max_new_tokens, do_sample=False)
    torch.cuda.synchronize(device)
    dt_s = time.perf_counter() - t0
    return dt_s, (dt_s and 0) or 0, dt_s


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--model", default=MODEL_ID,
                    help="any causal LM id; default is Ouro (compare models fairly)")
    ap.add_argument("--branches", type=int, default=4)
    ap.add_argument("--quant", default="nf4",
                    choices=["bf16", "fp16", "nf4", "int8"])
    ap.add_argument("--max-new-tokens", type=int, default=64)
    ap.add_argument("--prompt", default=PROMPT_DEFAULT)
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args()

    import torch
    prompts = [args.prompt for _ in range(args.branches)]
    run_id = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    result = {"label": "[R&D-PROTOTYPE] canonical=false",
              "bench": "ouro-fast-infer/parallel-branches",
              "run_id": run_id,
              "model_revision": HF_REVISION if args.model == MODEL_ID else None,
              "branches": args.branches, "quant": args.quant,
              "max_new_tokens": args.max_new_tokens, "rows": []}

    with Peak() as peak:
        model, tok = load(args.model, args.quant)
        device = next(model.parameters()).device
        tok_cuda = torch.cuda.max_memory_allocated(device) / 1024 ** 2

        s_seq, n_seq = sequential(model, tok, prompts, device,
                                  args.max_new_tokens)
        result["rows"].append({
            "mode": "sequential", "total_s": round(s_seq, 4),
            "tokens": n_seq,
            "tok_per_s": round(n_seq / s_seq, 3) if s_seq else None,
            "per_stream_wall_s": round(s_seq, 4),
            "torch_max_allocated_mib": round(
                torch.cuda.max_memory_allocated(device) / 1024 ** 2, 2),
        })

        torch.cuda.reset_peak_memory_stats(device)
        enc = tok(prompts, return_tensors="pt", padding=True, truncation=True)
        ids = enc.input_ids.to(device)
        mask = enc.attention_mask.to(device)
        t0 = time.perf_counter()
        with torch.inference_mode():
            out = model.generate(input_ids=ids, attention_mask=mask,
                                 max_new_tokens=args.max_new_tokens,
                                 do_sample=False)
        torch.cuda.synchronize(device)
        s_batch = time.perf_counter() - t0
        n_batch = int((out.shape[-1] - ids.shape[-1]) * ids.shape[0])
        result["rows"].append({
            "mode": "batched", "total_s": round(s_batch, 4),
            "tokens": n_batch,
            "tok_per_s": round(n_batch / s_batch, 3) if s_batch else None,
            "per_stream_wall_s": round(s_batch, 4),
            "torch_max_allocated_mib": round(
                torch.cuda.max_memory_allocated(device) / 1024 ** 2, 2),
        })

    for row in result["rows"]:
        row["nvidia_smi_max_used_mib"] = peak.max_mib
        row["nvidia_smi_peak_line"] = peak.line
        print("row:", json.dumps(row, sort_keys=True), flush=True)

    result["speedup_wall_time"] = round(
        result["rows"][0]["total_s"] / result["rows"][1]["total_s"], 3)
    result["non_claims"] = [
        "batching N identical prompts only; not a served/system throughput claim",
        "no application logic, dataset or adapter is used",
        "Ouro runs each token through R=4 recurrent passes; throughput is not "
        "directly comparable to a non-looped model of equal parameter count",
    ]
    out = args.out or Path("results") / ("parallel-%s.json" % run_id)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print("WROTE", out, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())