# ouro-fast-infer

Reproducible low-bit and batched-parallel-branch **inference** benchmarks for
[`ByteDance/Ouro-1.4B-Thinking`](https://huggingface.co/ByteDance/Ouro-1.4B-Thinking)
on RTX 5090 / A100 / PRO 6000 / T4.

[`R&D-PROTOTYPE`] `canonical=false` — this repo is a **benchmark harness**, not a
product and not a training codebase. It contains no application logic, no datasets,
no trained adapters, and no prompts beyond the fixed benchmark strings.

## What is measured

| bench | what it reports |
|---|---|
| `bench/bench_single.py` | TTFT proxy (1 vs 2 generated tokens), decode tok/s, peak VRAM (nvidia-smi + torch), generated token count — per quantisation preset (`bf16`, `fp16`, `nf4`, `int8`) |
| `bench/bench_parallel_branches.py` | batched N-stream decoding vs sequential N-stream decoding: wall time, aggregate tok/s, speedup, peak VRAM |

Both write `results/<run-id>.json` with the full environment (versions, GPU UUID,
driver, model revision, prompt SHA-256) so any number can be reproduced or refuted.

## Why a dedicated repo

GalaxaLabs keeps its application layer (agents, data pipelines, adapters, SaaS)
private. Founder-offer rules only require the **local LLM speed / optimisation work**
to be published. Everything here is generic inference and measurement code that can
run against any causal LM, so nothing private is needed to reproduce it.

## Reproduce

```bash
python -m venv .venv && source .venv/bin/activate
pip install torch==2.6.0 torchvision==0.21.0 \
            transformers==4.54.1 peft==0.17.0 bitsandbytes==0.45.3 \
            accelerate==1.7.0 huggingface_hub==0.34.4

# single-stream, bf16 + NF4 + INT8, 64 new tokens
python bench/bench_single.py --quant bf16 --quant nf4 --quant int8 --max-new-tokens 64 --ttft-proxy

# 4 parallel branches: batched vs sequential, NF4
python bench/bench_parallel_branches.py --branches 4 --quant nf4 --max-new-tokens 64
```

Notes pinned for reproducibility:
- model revision is pinned to `3aaa2224253a92ca45cf2e3d427c360e1ef9c93d`;
- Ouro custom code requires `transformers<4.56.0` (4.54.1 verified);
- `early_exit_gate` is excluded from 4-bit/8-bit quantisation (`llm_int8_skip_modules`);
- Ouro runs every token through `total_ut_steps = 4` recurrent passes, so tok/s is
  **not** directly comparable to a non-looped model with equal parameter count.

## Results

No results are published yet — **all benchmark numbers are pending a GPU run** and
are deliberately left empty rather than filled with estimates. First planned run:
Kaggle T4, then RTX 5090 / A100 if a hardware slot is granted.

| GPU | quant | TTFT proxy (s) | tok/s | peak VRAM (MiB) | run |
|---|---|---|---|---|---|
| _pending_ | bf16 | | | | |
| _pending_ | nf4 | | | | |
| _pending_ | int8 | | | | |

| GPU | branches | mode | wall (s) | tok/s | speedup vs sequential | run |
|---|---|---|---|---|---|---|
| _pending_ | 4 | batched | | | | |

## Non-claims

- No served/system throughput, no latency SLO, no cost claim.
- No accuracy, agentic, or capability claim of any kind.
- torch/torchvision must match; the Kaggle image's preinstalled torchvision otherwise
  breaks `transformers`' import (observed failure recorded for reproducibility).
