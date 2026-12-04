# Note — Colab T4 arch-bench run 8, 2026-12-03 ~18:01–18:04 UTC

[R&D-PROTOTYPE] canonical=false. No capability claim. Nothing here is a served,
system, or production claim; only decode-throughput numbers from one T4, one
prompt, 64-token budget.

## What was done (exactly as instructed)

1. `colab sessions` — session `tako-arch-bench` (T4, `gpu-t4-s-euw4a0-2fotv81jw2whg`,
   Shape Standard, Variant GPU) already existed. **No allocation was made** —
   `colab new` was not called, no L4 was ever requested, nothing spent elsewhere.
2. Three uploads, verbatim destinations:
   - `/data/home/azure/projects/tako-si/prototypes/tako_infer_path.py` -> `/root/tako_infer_path.py`
   - `/data/home/labs/ouro-fast-infer/bench/ouro_cache_shim.py` -> `/root/ouro_cache_shim.py`
   - `/var/tmp/opencode-colab-arch-bench.py` -> `/content/arch_bench.py`
   All three reported success by the CLI. No `colab new`, no retry: this is a
   reuse of the existing T4 session, per the owner rule.
3. Launched once, verbatim command:
   `nohup colab exec -s tako-arch-bench -f /var/tmp/opencode-colab-arch-bench.py --timeout 0`
   Finished by itself in about 2m15s (`ARCH_DONE`), well inside the 25-minute
   monitoring window; monitoring then stopped. No second launch.

## What was produced

On the VM (downloaded and kept locally in `/var/tmp/arch-final-run/`):

- `/content/ouro-bench-run/results/arch-ouro-1.4b-stock.json` (run_id `20261203T180152Z`)
- `/content/ouro-bench-run/results/arch-qwen3-1.7b-stock.json` (run_id `20261203T180227Z`)
- `/content/ouro-bench-run/results/arch-smollm2-1.7b-stock.json` (run_id `20261203T180303Z`)
- `/content/ouro-bench-run/arch-bench-summary.json` — `status: COMPLETE`,
  `abort: null`, 11 steps recorded

Same path correction as runs 1–7: the summary lives at
`/content/ouro-bench-run/arch-bench-summary.json`. The task text's
`/content/ouro-integrated-bench-run/arch-bench-summary.json` **does not exist**
on this VM (eighth run confirming the task text's path is wrong).

Local evidence: runner log `/var/tmp/colab-arch-bench-run.log` (last write
18:03:32 UTC), downloaded artifacts in `/var/tmp/arch-final-run/`.

### The three stock numbers from this run (stock fp16, Tesla T4, torch 2.6.0,
transformers 4.54.1, python 3.13.16, quant fp16, 1 prompt sha `3ae3d4c47b7a`)

| arm | model | tokens | total_s | tok_per_s | torch peak alloc | nvidia-smi peak |
| --- | --- | --- | --- | --- | --- | --- |
| stock | ByteDance/Ouro-1.4B-Thinking | 64 | 7.6338 | 8.384 | 2806.87 MiB | 3133 MiB |
| stock | Qwen/Qwen3-1.7B | 64 | 3.3327 | 19.204 | 3303.03 MiB | 4639 MiB |
| stock | HuggingFaceTB/SmolLM2-1.7B-Instruct | 23 (EOS) | 1.3258 | 17.348 | 3280.48 MiB | 3437 MiB |

All three carry `label: "[R&D-PROTOTYPE] canonical=false"` and the harness
`non_claims` list (decode throughput only; TTFT is a 1-vs-2-token proxy; no
app/dataset/adapter).

Across runs 3–8 the same stock arm varies (Ouro 6.775 / 7.271 / 7.406 / 7.879 /
8.123 / 8.384 tok/s; Qwen3 14.453–19.204; SmolLM2 17.348–22.38). That spread
is run-to-run noise on a shared T4, not a finding. No concurrent duplicate run
was observed this time (a `dump-results.py` monitor from another session was
idle; no second arch-bench exec ran during the 18:01–18:04 window).

## Why 8 of 11 steps failed (verbatim from this run's summary)

| step | rc | seconds | verbatim error |
| --- | --- | --- | --- |
| pull_public_repo | 0 | 0.5 | (ok) |
| stock_ouro-1.4b | 0 | 35.1 | measured |
| tako-si-grammar_ouro-1.4b | 2 | 0.1 | `tako_infer_path.py: error: unrecognized arguments: --mask grammar` |
| tako-si-witness_ouro-1.4b | 2 | 0.1 | `tako_infer_path.py: error: unrecognized arguments: --mask grammar` |
| tako-si-batch4_ouro-1.4b | 2 | 0.1 | `tako_infer_path.py: error: unrecognized arguments: --mask none --batch 4` |
| stock_qwen3-1.7b | 0 | 35.3 | measured |
| tako-si-grammar_qwen3-1.7b | 2 | 0.1 | `unrecognized arguments: --mask grammar` |
| tako-si-witness_qwen3-1.7b | 2 | 0.2 | `unrecognized arguments: --mask grammar` |
| stock_smollm2-1.7b | 0 | 29.7 | measured |
| tako-si-grammar_smollm2-1.7b | 2 | 0.1 | `unrecognized arguments: --mask grammar` |
| tako-si-witness_smollm2-1.7b | 2 | 0.1 | `unrecognized arguments: --mask grammar` |

One root cause, unchanged from runs 1–7: **the runner/prototype CLI mismatch.**
`arch_bench.py` calls the tako-si arms with `--mask grammar|none` and `--batch 4`,
but `tako_infer_path.py` accepts only `--model --max-new-tokens --quant
--arm-name --prompt --out`, where the arm is selected by
`--arm-name {stock,tako-si-grammar,tako-si-witness,tako-si-batch4}` (batching is
implied by `--arm-name tako-si-batch4`). argparse exits 2 in ~0.1 s, so all 8
tako-si arms failed before any model load and **no tako-si number exists on this
VM**. Re-verified this run against the local prototype
(`/data/home/azure/projects/tako-si/prototypes/tako_infer_path.py`, argparse
block at lines 184–191): it has no `--mask` and no `--batch`. Neither file was
edited here: the instruction prescribed the verbatim command and `--f`, and repo
files must stay untouched.

Because the wrapper treats argparse failures as non-fatal steps, the summary
still reads `status: COMPLETE` — it means "all steps attempted", not "all arms
measured". Read the per-step `rc` values, not the status.

## Left as-is

- Session `tako-arch-bench` is IDLE and NOT released (instructions did not ask to
  stop it; the next attempt should reuse it rather than reallocate).
- Kaggle kernels `galaxalabs/tako-arch-bench` and `galaxalabs/ouro-fast-infer-bench`
  untouched.
- No repo file edited; this note is new.

## Next attempt should change (one line)

- Align the runner and prototype on the tako-si arm flags (drop `--mask`/`--batch`
  from `arch_bench.py`, or accept them in `tako_infer_path.py`); that unblocks the
  8 missing arms. This is the eighth consecutive scheduled run blocked by the
  same one-line mismatch — the scheduled retry cannot succeed as instructed
  until one of the two files changes. Also decide the summary path — the task
  text names `/content/ouro-integrated-bench-run/`, the runner writes
  `/content/ouro-bench-run/`.