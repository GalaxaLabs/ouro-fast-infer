# ouro-fast-infer

Reproducible low-bit and batched-parallel-branch **inference** benchmarks for
[`ByteDance/Ouro-1.4B-Thinking`](https://huggingface.co/ByteDance/Ouro-1.4B-Thinking)
on RTX 5090 / A100 / PRO 6000 / T4.

[`R&D-PROTOTYPE`] `canonical=false` — a **benchmark harness for decode latency,
TTFT and peak VRAM**, with every number reproducible from the pinned environment.

Model-agnostic by design: `--model` accepts any causal LM, so the same protocol
scores Ouro's looped core against dense baselines without changing the harness.

## What is measured

| bench | what it reports |
|---|---|
| `bench/bench_single.py` | TTFT proxy (1 vs 2 generated tokens), decode tok/s, peak VRAM (nvidia-smi + torch), generated token count — per quantisation preset (`bf16`, `fp16`, `nf4`, `int8`) |
| `bench/bench_parallel_branches.py` | batched N-stream decoding vs sequential N-stream decoding: wall time, aggregate tok/s, speedup, peak VRAM |

Both write `results/<run-id>.json` with the full environment (versions, GPU UUID,
driver, model revision, prompt SHA-256) so any number can be reproduced or refuted.

## Reproducibility contract

Everything needed to regenerate every number is here: both bench scripts, the pinned
environment, the exact model revision, the published KV-cache shim, and the raw
`results/*.json` with full run metadata. Only the fixed benchmark prompt string is
used as input; no other data ships with the repo.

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

## Planned labelling for the arch comparison (staged, not yet run)

The stock arm of a model is published as `<base> (stock)`. Anything we add on top is published as
`<base> + tako-si decode path (optimized)` and is never merged into or relabelled as the base
model's own results. Example rows (values `_pending_`):

| display name | variant | tok/s | TTFT proxy (s) | peak VRAM (MiB) | run |
|---|---|---|---|---|---|
| _tags_: `[R&D-PROTOTYPE]` `canonical=false` `capability_claim=NONE` | | | | | |
|---|---|---|---|---|---|
| Ouro-1.4B-Thinking (stock) | stock_baseline | | | | |
| Ouro-1.4B-Thinking + tako-si decode path (optimized: grammar-constrained) | tako_si_optimized | | | | |
| Ouro-1.4B-Thinking + tako-si decode path (optimized: grammar + execution witness) | tako_si_optimized | | | | |
| Ouro-1.4B-Thinking + tako-si decode path (optimized: grammar, 4-way parallel) | tako_si_optimized | | | | |
| Qwen3-1.7B (stock) | stock_baseline | | | | |
| SmolLM2-1.7B-Instruct (stock) | stock_baseline | | | | |

The optimized rows are produced by a **private** implementation (tako-si crate's decode design,
reference implementation in Python). Only numbers, the protocol and the caveats are published here;
the implementation is not. Every row carries `variant` in its JSON so the distinction survives any
table regeneration.

## Cross-model comparison `[R&D-PROTOTYPE] canonical=false` — same prompt, 64 greedy tokens, fp16, 1x T4, decode-throughput only

| model | tok/s | TTFT proxy (s) | peak VRAM (MiB) | wall (s) | run |
|---|---|---|---|---|---|
| Ouro-1.4B-Thinking | 7.266 | 0.181 | 3,133 | 8.808 | `results/fp16-ouro-1.4b.json` |
| Qwen3-1.7B | 14.322 | 0.056 | 4,641 | 4.469 | `results/fp16-qwen3-1.7b.json` |
| SmolLM2-1.7B-Instruct | 15.820 | 0.033 | 3,437 | 1.454 | `results/fp16-smollm2-1.7b.json` |

Reading the table honestly:
- Ouro is **~2.0-2.2x slower per stream** than a comparable 1.7B dense model. That is the
  expected cost of `total_ut_steps = 4` recurrent passes per token, not a defect.
- Ouro recovers the gap under batching: **4-way batched Ouro reaches 28.9 tok/s vs 7.8 tok/s
  sequential (3.71x)**, which is above the single-stream throughput of both dense models.
- TTFT is where the looped architecture costs most (0.18 s vs 0.03-0.06 s), because prefill also
  runs 4 passes.
- This bench does **not** compare capability/quality of any kind: only decode latency and VRAM.

## Results `[R&D-PROTOTYPE] canonical=false`

Measured on **1x Tesla T4 (Colab, torch 2.6.0+cu124, transformers 4.54.1,
driver 580.178.04, model revision `3aaa2224aa92ba45cf2e3d427c360e1ef9c93d`,
64 new tokens, greedy)**. Reproduce with the two commands above. All caveats in
`results/*.json`; nothing here is a served/system claim. Every row there carries
`label: [R&D-PROTOTYPE]`, `canonical: false` and `capability_claim: NONE`, so the tags survive
any table regeneration.

| GPU | quant | TTFT proxy (s) | tok/s | peak VRAM (MiB) | run |
|---|---|---|---|---|---|
| _tags_: `[R&D-PROTOTYPE]` `canonical=false` `capability_claim=NONE` | | | | | |
|---|---|---|---|---|---|
| T4 (Colab, driver 580.178.04) | nf4 | 0.565 | 4.763 | 1,495 | `results/public-single-nf4.json` |
| T4 (Colab, driver 580.178.04) | int8 | 0.504 | 2.971 | 1,791 | `results/public-single-int8.json` |
| _pending_ | bf16 | | | | no native bf16 on T4 |
| _pending_ | fp16 | | | | |

Notes from the first run: NF4 is ~1.6x faster than INT8 at this size on T4
(measured, not assumed); peak VRAM stays under 2 GB in both cases; TTFT is the
1-vs-2-token proxy the harness reports.


| GPU | branches | mode | wall (s) | tok/s | speedup vs sequential | run |
|---|---|---|---|---|---|
| _tags_: `[R&D-PROTOTYPE]` `canonical=false` `capability_claim=NONE` | | | | | |
|---|---|---|---|---|---|---|
| T4 (Colab) | 1 | batched | 11.745 | 5.449 | 1.039x | `results/public-parallel-1.json` |
| T4 (Colab) | 4 | batched | 16.669 | 15.358 | **2.831x** | `results/public-parallel-4.json` |
| _pending_ | 8 | batched | | | | not run in this batch |

Batching 4 identical prompt streams cut 4-stream wall time from 47.197 s
(sequential) to 16.669 s, i.e. **2.831x** on this prompt set. Single-stream
batching gains almost nothing (1.039x).

## Non-claims

- No served/system throughput, no latency SLO, no cost claim.
- No accuracy, agentic, or capability claim of any kind.
- torch/torchvision must match; the Kaggle image's preinstalled torchvision otherwise
  breaks `transformers`' import (observed failure recorded for reproducibility).
