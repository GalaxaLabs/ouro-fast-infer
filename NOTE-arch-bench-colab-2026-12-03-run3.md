# Note — Colab T4 arch-bench run 3, 2026-12-03 ~16:56 UTC

[R&D-PROTOTYPE] canonical=false. No capability claim. Nothing here is a served,
system, or production claim; only decode-throughput numbers from one T4, one
prompt, 64-token budget.

## What was done (exactly as instructed)

1. `colab sessions` — session `tako-arch-bench` (T4, `gpu-t4-s-euw4a0-2fotv81jw2whg`,
   Shape Standard, GPU) already existed and was IDLE. **No allocation was made** —
   `colab new` was not called, no L4 was ever requested, nothing spent elsewhere.
2. Three uploads, verbatim destinations:
   - `/data/home/azure/projects/tako-si/prototypes/tako_infer_path.py` -> `/root/tako_infer_path.py`
   - `/data/home/labs/ouro-fast-infer/bench/ouro_cache_shim.py` -> `/root/ouro_cache_shim.py`
   - `/var/tmp/opencode-colab-arch-bench.py` -> `/content/arch_bench.py`
   (all three verified remotely via `colab ls` before the run)
3. Launched once, verbatim command:
   `nohup colab exec -s tako-arch-bench -f /var/tmp/opencode-colab-arch-bench.py --timeout 0`
   Finished by itself in about 3 minutes (`ARCH_DONE`), well inside the 25-minute
   monitoring window; monitoring then stopped. No second launch.

## What was produced (all three stock rows this time)

On the VM:

- `/content/ouro-bench-run/results/arch-ouro-1.4b-stock.json`
- `/content/ouro-bench-run/results/arch-qwen3-1.7b-stock.json`
- `/content/ouro-bench-run/results/arch-smollm2-1.7b-stock.json`
- `/content/ouro-bench-run/arch-bench-summary.json` — `status: COMPLETE`,
  `abort: null`, 11 steps recorded

The summary is at `/content/ouro-bench-run/arch-bench-summary.json`, **not**
`/content/ouro-integrated-bench-run/arch-bench-summary.json` — that directory still
does not exist on this VM (third run confirming the task text's path is wrong).

Local evidence copies in `/var/tmp/colab-run-logs/` (my run) and the matching
`*-sibling.json` set (see "Duplicate run" below); my full runner log:
`/tmp/opencode/colab-arch-bench/runner.log`, my copies archived at
`/tmp/opencode/colab-arch-bench/run3-mine/`.

### The three measured numbers (stock fp16, Tesla T4, torch 2.6.0,
transformers 4.54.1, python 3.13.16 — pins are now satisfied on the VM)

| arm | model | tokens | total_s | tok_per_s | torch peak alloc | nvidia-smi peak |
| --- | --- | --- | --- | --- | --- | --- |
| stock | ByteDance/Ouro-1.4B-Thinking | 64 | 9.4462 | 6.775 | 2806.87 MiB | 3133 MiB |
| stock | Qwen/Qwen3-1.7B | 64 | 3.9071 | 16.38 | 3303.03 MiB | 4641 MiB |
| stock | HuggingFaceTB/SmolLM2-1.7B-Instruct | 23 (EOS) | 1.0638 | 21.621 | 3280.48 MiB | 3435 MiB |

All three carry `label: "[R&D-PROTOTYPE] canonical=false"` and the harness
`non_claims` list (decode throughput only; TTFT is a 1-vs-2-token proxy; no
app/dataset/adapter).

Difference vs run 2: the Ouro stock arm now succeeds (run 2 died in
`from_pretrained` on transformers 5.23.0; the VM now runs the pinned
`transformers==4.54.1` / `torch==2.6.0`), so all three stock rows exist and none
of the earlier config error reappeared.

### Duplicate run (disclosure)

A second scheduled session (`ses_...72`; this run is `ses_...75`) fired the same
owner instruction at ~16:59, did the same three uploads to the same shared session,
and launched the same runner, writing to `/var/tmp/colab-run-logs/arch-bench.log`.
It finished at ~17:01 and overwrote the results and summary (its run_ids:
`20261203T165933Z`, `170009Z`, `170046Z`). Step outcomes are identical — 3 stock
ok, 8 tako-si argparse rc 2. Its numbers, for the record (same single-repeat
protocol; differences are run-to-run noise, not a finding):

| arm | model | tokens | total_s | tok_per_s | torch peak alloc | nvidia-smi peak |
| --- | --- | --- | --- | --- | --- | --- |
| stock | ByteDance/Ouro-1.4B-Thinking | 64 | 8.8027 | 7.271 | (see JSON) | (see JSON) |
| stock | Qwen/Qwen3-1.7B | 64 | 4.0502 | 15.802 | (see JSON) | (see JSON) |
| stock | HuggingFaceTB/SmolLM2-1.7B-Instruct | 23 (EOS) | 1.0278 | 22.378 | (see JSON) | (see JSON) |

Net effect on this VM: each of the 3 stock arms was measured twice (two different
run_ids), on the same T4, minutes apart. No extra allocation was spent by either
session; the overlap only re-used the one existing T4 session, sequentially.

## Why 8 of 11 steps failed (verbatim stderr from the flushed summary)

| step | rc | seconds | verbatim error |
| --- | --- | --- | --- |
| pull_public_repo | 0 | 0.9 | (ok) |
| stock_ouro-1.4b | 0 | 56.4 | measured (above) |
| tako-si-grammar_ouro-1.4b | 2 | 0.1 | `tako_infer_path.py: error: unrecognized arguments: --mask grammar` |
| tako-si-witness_ouro-1.4b | 2 | 0.1 | same, `--mask grammar` |
| tako-si-batch4_ouro-1.4b | 2 | 0.1 | `unrecognized arguments: --mask none --batch 4` |
| stock_qwen3-1.7b | 0 | 42.2 | measured (above) |
| tako-si-grammar_qwen3-1.7b | 2 | 0.1 | `unrecognized arguments: --mask grammar` |
| tako-si-witness_qwen3-1.7b | 2 | 0.1 | same |
| stock_smollm2-1.7b | 0 | 28.9 | measured (above) |
| tako-si-grammar_smollm2-1.7b | 2 | 0.1 | `unrecognized arguments: --mask grammar` |
| tako-si-witness_smollm2-1.7b | 2 | 0.1 | same |

One root cause, unchanged from run 2: **the runner/prototype CLI mismatch.**
`arch_bench.py` calls the tako-si arms with `--mask grammar|none` and `--batch 4`,
but the uploaded prototype (`tako_infer_path.py`) accepts only
`--model --max-new-tokens --quant --arm-name --prompt --out`, where the arm is
chosen by `--arm-name {stock,tako-si-grammar,tako-si-witness,tako-si-batch4}`.
argparse exits 2 in ~0.1 s, so all 8 tako-si arms failed before any model load and
no tako-si number exists. The runner and the prototype must agree on the arm flags;
someone must edit one of them (neither was edited here — the instructions did not
authorize re-running with different flags, and repo files must stay untouched).

Because the wrapper treats argparse failures as non-fatal steps, the summary still
says `status: COMPLETE` — it means "all steps attempted", not "all arms measured".
Read the per-step rc values, not the status.

## Left as-is

- Session `tako-arch-bench` is IDLE and NOT released (instructions did not ask to
  stop it; the next attempt should reuse it rather than reallocate).
- Kaggle kernels `galaxalabs/tako-arch-bench` and `galaxalabs/ouro-fast-infer-bench`
  untouched.
- No repo file edited; this note is new.

## Next attempt should change (one line)

- Align the runner and prototype on the tako-si arm flags (drop `--mask`/`--batch`
  from the runner, or add them to the prototype in `--arm-name` form); that
  unblocks the 8 missing arms.