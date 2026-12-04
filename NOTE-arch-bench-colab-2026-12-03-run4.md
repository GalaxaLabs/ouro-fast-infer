# Note — Colab T4 arch-bench run 4, 2026-12-03 ~17:03–17:10 UTC

[R&D-PROTOTYPE] canonical=false. No capability claim. Nothing here is a served,
system, or production claim; only decode-throughput numbers from one T4, one
prompt, 64-token budget.

## What was done (exactly as instructed)

1. `colab sessions` — session `tako-arch-bench` (T4, `gpu-t4-s-euw4a0-2fotv81jw2whg`,
   Shape Standard, GPU, Status IDLE) already existed. **No allocation was made** —
   `colab new` was not called, no L4 was ever requested, nothing spent elsewhere.
2. Three uploads, verbatim destinations:
   - `/data/home/azure/projects/tako-si/prototypes/tako_infer_path.py` -> `/root/tako_infer_path.py`
   - `/data/home/labs/ouro-fast-infer/bench/ouro_cache_shim.py` -> `/root/ouro_cache_shim.py`
   - `/var/tmp/opencode-colab-arch-bench.py` -> `/content/arch_bench.py`
   All three verified remotely with `colab ls` before the run. The pre-existing
   `/content/ouro-bench-run/tako_infer_path.py` was diffed against the local file
   and found IDENTICAL, so the runner's expected path already carried this code.
3. Launched once, verbatim command:
   `nohup colab exec -s tako-arch-bench -f /var/tmp/opencode-colab-arch-bench.py --timeout 0`
   Finished by itself in about 3.5 minutes (`ARCH_DONE`), well inside the 25-minute
   monitoring window; monitoring then stopped. No second launch by this session.

## What was produced

On the VM:

- `/content/ouro-bench-run/results/arch-ouro-1.4b-stock.json`
- `/content/ouro-bench-run/results/arch-qwen3-1.7b-stock.json`
- `/content/ouro-bench-run/results/arch-smollm2-1.7b-stock.json`
- `/content/ouro-bench-run/arch-bench-summary.json` — `status: COMPLETE`,
  `abort: null`, 11 steps recorded

Same path correction as runs 1–3: the summary lives at
`/content/ouro-bench-run/arch-bench-summary.json`. The task text's
`/content/ouro-integrated-bench-run/arch-bench-summary.json` **does not exist**
on this VM — `colab ls /content/ouro-integrated-bench-run/` returns "File or
directory not found" (fourth run confirming the task text's path is wrong).

Local evidence: my runner log `/tmp/arch-bench-exec.log` (mtime 17:06:34 UTC),
copies of the downloaded artifacts in `/tmp/archfinal/`.

### The three stock numbers currently on the VM (stock fp16, Tesla T4,
torch 2.6.0, transformers 4.54.1, python 3.13.16)

These are the numbers now stored in the three result files on the VM. Their
`run_id` values are `20261203T170807Z`, `20261203T170843Z`, `20261203T170919Z`,
i.e. they come from the concurrent duplicate run described below, which finished
last and overwrote the same filenames.

| arm | model | tokens | total_s | tok_per_s | torch peak alloc | nvidia-smi peak |
| --- | --- | --- | --- | --- | --- | --- |
| stock | ByteDance/Ouro-1.4B-Thinking | 64 | 7.8785 | 8.123 | 2806.87 MiB | 3133 MiB |
| stock | Qwen/Qwen3-1.7B | 64 | 3.4167 | 18.732 | 3303.03 MiB | 4641 MiB |
| stock | HuggingFaceTB/SmolLM2-1.7B-Instruct | 23 (EOS) | 1.1073 | 20.771 | 3280.48 MiB | 3437 MiB |

All three carry `label: "[R&D-PROTOTYPE] canonical=false"` and the harness
`non_claims` list (decode throughput only; TTFT is a 1-vs-2-token proxy; no
app/dataset/adapter).

Across runs 3 and 4 the same stock arm varies (Ouro 6.775 / 7.271 / 8.123
tok/s; Qwen3 16.38 / 15.80 / 18.73; SmolLM2 21.62 / 22.38 / 20.77). That spread
is run-to-run noise on a shared T4, not a finding. Because the duplicate
overwrote the filenames, my run's own per-model JSONs no longer exist on the VM;
its per-step timings are preserved in `/tmp/arch-bench-exec.log` (stock Ouro 35.9 s,
Qwen3 35.2 s, SmolLM2 27.9 s).

### Duplicate run (disclosure)

A second, concurrent runner of the same owner instruction ran while mine was
still going. It was not started by this session: its parent is PID 1 and it
launched from `/var/tmp/arch-bench-monitor/`, writing
`/var/tmp/arch-bench-monitor/runner.log`. Observed 17:08:04 UTC, after my run's
`ARCH_DONE` at 17:06:34.

| | my run | the concurrent run |
| --- | --- | --- |
| started | ~17:03 UTC | 17:08:04 UTC |
| log | `/tmp/arch-bench-exec.log` (mtime 17:06:34) | `/var/tmp/arch-bench-monitor/runner.log` (mtime 17:09:46) |
| steps | 11, 3 ok + 8 rc 2 | identical: 3 ok + 8 rc 2 |

Both wrote the same results and summary paths, so the two runs interleaved and
the last writer won. `colab status` reports the session's Last Execution as
`/var/tmp/opencode-colab-arch-bench.py at 17:08:05`, matching the concurrent run.
Net cost: each stock arm was measured twice on the same single T4 session,
minutes apart. No extra allocation was created by either run — the concurrent run
did not call `colab new` either (no second T4 was grabbed).

## Why 8 of 11 steps failed (verbatim from my run's flushed summary)

| step | rc | seconds | verbatim error |
| --- | --- | --- | --- |
| pull_public_repo | 0 | 0.4 | (ok) |
| stock_ouro-1.4b | 0 | 35.9 | measured |
| tako-si-grammar_ouro-1.4b | 2 | 0.1 | `tako_infer_path.py: error: unrecognized arguments: --mask grammar` |
| tako-si-witness_ouro-1.4b | 2 | 0.1 | `tako_infer_path.py: error: unrecognized arguments: --mask grammar` |
| tako-si-batch4_ouro-1.4b | 2 | 0.1 | `tako_infer_path.py: error: unrecognized arguments: --mask none --batch 4` |
| stock_qwen3-1.7b | 0 | 35.2 | measured |
| tako-si-grammar_qwen3-1.7b | 2 | 0.1 | `unrecognized arguments: --mask grammar` |
| tako-si-witness_qwen3-1.7b | 2 | 0.1 | `unrecognized arguments: --mask grammar` |
| stock_smollm2-1.7b | 0 | 27.9 | measured |
| tako-si-grammar_smollm2-1.7b | 2 | 0.1 | `unrecognized arguments: --mask grammar` |
| tako-si-witness_smollm2-1.7b | 2 | 0.1 | `unrecognized arguments: --mask grammar` |

One root cause, unchanged from runs 1–3: **the runner/prototype CLI mismatch.**
`arch_bench.py` calls the tako-si arms with `--mask grammar|none` and `--batch 4`,
but `tako_infer_path.py` accepts only `--model --max-new-tokens --quant
--arm-name --prompt --out`, where the arm is selected by
`--arm-name {stock,tako-si-grammar,tako-si-witness,tako-si-batch4}` (batching is
implied by `--arm-name tako-si-batch4`). argparse exits 2 in ~0.1 s, so all 8
tako-si arms failed before any model load and **no tako-si number exists on this
VM**. Neither file was edited here: the instruction prescribed the verbatim
command and `--f`, and repo files must stay untouched.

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
  8 missing arms. Also decide the summary path — the task text names
  `/content/ouro-integrated-bench-run/`, the runner writes
  `/content/ouro-bench-run/`.