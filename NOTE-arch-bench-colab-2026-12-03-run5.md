# Note — Colab T4 arch-bench run 5, 2026-12-03 ~17:13–17:26 UTC

[R&D-PROTOTYPE] canonical=false. No capability claim. Nothing here is a served,
system, or production claim; only decode-throughput numbers from one T4, one
prompt, a 64-token budget.

## What was done (exactly as instructed)

1. `colab sessions` — session `tako-arch-bench` (T4, `gpu-t4-s-euw4a0-2fotv81jw2whg`,
   Shape Standard, GPU, Status IDLE) already existed. **No allocation was made** —
   `colab new` was not called, no L4 was ever requested, nothing spent elsewhere.
   Step 2 was therefore skipped entirely.
2. Three uploads, verbatim destinations, all confirmed with `colab ls`:
   - `/data/home/azure/projects/tako-si/prototypes/tako_infer_path.py` -> `/root/tako_infer_path.py`
   - `/data/home/labs/ouro-fast-infer/bench/ouro_cache_shim.py` -> `/root/ouro_cache_shim.py`
   - `/var/tmp/opencode-colab-arch-bench.py` -> `/content/arch_bench.py`
   The pre-existing `/content/ouro-bench-run/tako_infer_path.py` was diffed against
   the uploaded file: **md5 identical** (`01e756fa…79adee8`), so the stale-copy theory
   stays dead — the runner's expected path already carried exactly this code.
3. Launched with the verbatim command
   `nohup colab exec -s tako-arch-bench -f /var/tmp/opencode-colab-arch-bench.py --timeout 0`.
   First attempt died client-side (see below); one retry completed. Total run time
   on the VM ~100 s, well inside the 25-minute window; monitoring then stopped.

## First exec attempt never reached the VM (disclosure)

The 17:14 launch logged **zero** `STEP` lines. Its traceback is the CLI's own
pre-execution bootstrap — `runtime.execute_code("import os; os.makedirs('/content'…)")`
in `colab_cli/commands/execution.py` — failing with `RuntimeError: Connection was
lost.` before the script file was ever sent. So in my first attempt `arch_bench.py`
was never executed remotely; nothing was measured by it. Log:
`/var/tmp/arch-bench-exec.log` (63 lines, all traceback, mtime 17:14:30).
I killed the hung client (PIDs 143953/143955) so no stray connection was left.

This looks like an intermittent transport fault on this machine, not a session
problem: a second OpenCode session's `colab exec … --timeout 120`
(`/tmp/opencode/dump-results.py`, PID 144038) started at 17:14 was *also* still
hung at 17:22, while the kernel itself kept working for other callers.

### Concurrent session (disclosure)

At 17:19:41 another OpenCode session (not this one — parent PID 2010, a different
opencode-pty daemon) launched the identical command and finished at 17:21:24
(log `/var/tmp/opencode-colab-arch-bench-run.log`). It produced 3 stock numbers
(run_ids `20261203T171943Z/172020Z/172056Z`) which my retry then overwrote.
Gross effect: each stock arm was measured twice more on this single T4, minutes
apart. No extra allocation was created by either run — nobody called `colab new`.

After that session's run finished I retried once, ~8 minutes after my failure
(owner backoff satisfied), session IDLE, no other exec holding the kernel. Retry
log `/var/tmp/arch-bench-exec-retry1.log`; it completed normally with `ARCH_DONE`.

## What was produced (by my retry, on the VM)

- `/content/ouro-bench-run/results/arch-ouro-1.4b-stock.json`
- `/content/ouro-bench-run/results/arch-qwen3-1.7b-stock.json`
- `/content/ouro-bench-run/results/arch-smollm2-1.7m2-stock.json`
- `/content/ouro-bench-run/arch-bench-summary.json` — `status: COMPLETE`, `abort: null`,
  11 steps recorded

Local copies: `/var/tmp/arch-fetch3/` (my retry), `/var/tmp/arch-fetch2/`
(the concurrent 17:19 run), `/var/tmp/arch-fetch/` (what I found on arrival).

### The three stock numbers from my retry (fp16, Tesla T4 15360 MiB,
torch 2.6.0, transformers 4.54.1, python 3.13.16)

| model | run_id | tokens | total_s | tok_per_s | torch peak alloc | nvidia-smi peak |
| --- | --- | --- | --- | --- | --- | --- |
| ByteDance/Ouro-1.4B-Thinking | 20261203T172238Z | 64 | 7.8414 | 8.162 | 2806.87 MiB | 3133 MiB |
| Qwen/Qwen3-1.7B | 20261203T172313Z | 64 | 3.4380 | 18.616 | 3303.03 MiB | 4641 MiB |
| HuggingFaceTB/SmolLM2-1.7B-Instruct | 20261203T172349Z | 23 (EOS) | 1.0161 | 22.636 | 3280.48 MiB | 3439 MiB |

All three carry `bench: ouro-fast-infer/single`, `quant: fp16`,
`label: "[R&D-PROTOTYPE] canonical=false"` and the harness `non_claims` list
(decode throughput only; TTFT is a 1-vs-2-token proxy; no app/dataset/adapter).

Same protocol as runs 1–4, so the arms are comparable: Ouro 8.123 (17:08 run) /
7.280 (17:19 run) / **8.162 (mine)**; Qwen3 18.732 / 18.088 / **18.616**;
SmolLM2 20.771 / 21.716 / **22.636**. That spread is run-to-run noise on a shared
T4, not a finding.

## Why 7 of 11 steps failed (verbatim from my flushed summary)

| step | rc | seconds | verbatim error |
| --- | --- | --- | --- |
| pull_public_repo | 0 | 0.4 | (ok) |
| stock_ouro-1.4b | 0 | 35.3 | measured |
| tako-si-grammar_ouro-1.4b | 2 | 0.1 | `tako_infer_path.py: error: unrecognized arguments: --mask grammar` |
| tako-si-witness_ouro-1.4b | 2 | 0.1 | `unrecognized arguments: --mask grammar` |
| tako-si-batch4_ouro-1.4b | 2 | 0.2 | `unrecognized arguments: --mask none --batch 4` |
| stock_qwen3-1.7b | 0 | 35.6 | measured |
| tako-si-grammar_qwen3-1.7b | 2 | 0.1 | `unrecognized arguments: --mask grammar` |
| tako-si-witness_qwen3-1.7b | 2 | 0.1 | `unrecognized arguments: --mask grammar` |
| stock_smollm2-1.7b | 0 | 28.5 | measured |
| tako-si-grammar_smollm2-1.7b | 2 | 0.1 | `unrecognized arguments: --mask grammar` |
| tako-si-witness_smollm2-1.7b | 2 | 0.1 | `unrecognized arguments: --mask grammar` |

(Count correction to runs 1–4: the failing arms are **7**, not 8 — three
`tako-si-grammar` + three `tako-si-witness` + one `tako-si-batch4`. Eleven steps
total: 4 ok, 7 rc 2.)

Root cause unchanged and now confirmed for the fifth time: **the runner/prototype
CLI mismatch.** `arch_bench.py` calls the tako-si arms with `--mask grammar|none`
and `--batch 4`, but `tako_infer_path.py` accepts only
`--model --max-new-tokens --quant --arm-name --prompt --out`, where the arm is
selected by `--arm-name {stock,tako-si-grammar,tako-si-witness,tako-si-batch4}`
(batching is implied by `--arm-name tako-si-batch4`; there is no `--mask`/`--batch`).
argparse exits 2 in ~0.1 s, so every tako-si arm fails before any model load and
**no tako-si number exists on this VM**. Neither file was edited here: the
instruction prescribed the verbatim command and `--f`, and repo files stay
untouched.

Because the wrapper treats argparse failures as non-fatal steps, the summary still
reads `status: COMPLETE` — it means "all steps attempted", not "all arms measured".
Read the per-step `rc` values, not the status.

## Path correction (fifth confirmation)

The summary lives at `/content/ouro-bench-run/arch-bench-summary.json`. The task
text's `/content/ouro-integrated-bench-run/arch-bench-summary.json` **does not
exist** on this VM — `colab ls /content/ouro-integrated-bench-run` returns
"File or directory not found".

## Left as-is

- Session `tako-arch-bench` is IDLE and NOT released (instructions did not ask to
  stop it; the next attempt should reuse it rather than reallocate).
- Kaggle kernels `galaxalabs/tako-arch-bench` and `galaxalabs/ouro-fast-infer-bench`
  untouched.
- No repo file edited; this note is new.

## Next attempt should change (one line)

- Align the runner and prototype on the tako-si arm flags (drop `--mask`/`--batch`
  from `arch_bench.py`, or accept them in `tako_infer_path.py`); that unblocks the
  7 missing arms. Also decide the summary path — the task text names
  `/content/ouro-integrated-bench-run/`, the runner writes `/content/ouro-bench-run/`.
  Worth adding a short retry to the `colab exec` launch path on this machine: two
  independent clients lost their connection around 17:14 and one is still hung.