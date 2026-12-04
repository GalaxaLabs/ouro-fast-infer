# Note — Colab T4 arch-bench run 6, 2026-12-03 ~17:51–17:53 UTC

[R&D-PROTOTYPE] canonical=false. No capability claim. Nothing here is a served,
system, or production claim; only decode-throughput numbers from one T4, one
prompt, a 64-token budget.

## What was done (exactly as instructed)

1. `colab sessions` — session `tako-arch-bench` (T4, `gpu-t4-s-euw4a0-2fotv81jw2whg`,
   Shape Standard, GPU) already existed. **No allocation was made** —
   `colab new` was not called, no L4 was ever requested, nothing spent elsewhere,
   no retry-after-failure was needed. Step 2 was therefore skipped entirely.
2. Three uploads, verbatim destinations, all confirmed with `colab ls`:
   - `/data/home/azure/projects/tako-si/prototypes/tako_infer_path.py` -> `/root/tako_infer_path.py`
   - `/data/home/labs/ouro-fast-infer/bench/ouro_cache_shim.py` -> `/root/ouro_cache_shim.py`
   - `/var/tmp/opencode-colab-arch-bench.py` -> `/content/arch_bench.py`
   The staged `/content/ouro-bench-run/tako_infer_path.py` was hashed against the
   uploaded file: **SHA256 identical**
   (`e1c54b9a54d4c67dc68f1bb3bc8f526a3fa6a1809aa917e7aad316bd8fe4556f`, 10022 B),
   so the runner's expected path already carried exactly this code.
3. Launched with the verbatim command
   `nohup colab exec -s tako-arch-bench -f /var/tmp/opencode-colab-arch-bench.py --timeout 0`
   (pid 147945, log `/tmp/opencode-arch-bench-runner.log`). This time the first
   launch reached the VM — every `STEP` line appeared and `ARCH_DONE` printed;
   the 17:14 transport fault seen in run 5 did not recur. VM run time ~110 s,
   well inside the 25-minute window; monitoring then stopped.

## What was produced (on the VM)

- `/content/ouro-bench-run/results/arch-ouro-1.4b-stock.json`
- `/content/ouro-bench-run/results/arch-qwen3-1.7b-stock.json`
- `/content/ouro-bench-run/results/arch-smollm2-1.7b-stock.json`
- `/content/ouro-bench-run/arch-bench-summary.json` — `status: COMPLETE`,
  `abort: null`, 11 steps recorded

Local copies: `/tmp/opencode-res-arch-*-stock.json`,
`/tmp/opencode-final-summary-2.json`, runner log `/tmp/opencode-arch-bench-runner.log`.

### The three stock numbers from this run (fp16, Tesla T4 15360 MiB,
torch 2.6.0, transformers 4.54.1, python 3.13.16)

| model | run_id | tokens | total_s | tok_per_s | torch peak alloc | nvidia-smi peak |
| --- | --- | --- | --- | --- | --- | --- |
| ByteDance/Ouro-1.4B-Thinking | 20261203T175144Z | 64 | 8.4008 | 7.618 | 2806.87 MiB | 3133 MiB |
| Qwen/Qwen3-1.7B | 20261203T175221Z | 64 | 3.5208 | 18.178 | 3303.03 MiB | 4639 MiB |
| HuggingFaceTB/SmolLM2-1.7B-Instruct | 20261203T175257Z | 23 (EOS) | 1.3883 | 16.567 | 3280.48 MiB | 3437 MiB |

All three carry `bench: ouro-fast-infer/single`, `quant: fp16`,
`label: "[R&D-PROTOTYPE] canonical=false"` and the harness `non_claims` list
(decode throughput only; TTFT is a 1-vs-2-token proxy; no app/dataset/adapter).

Same protocol as runs 1–5, so the arms are comparable: Ouro 8.123 / 7.280 /
8.162 / (run 4) / **7.618 (this run)**; Qwen3 18.732 / 18.088 / 18.616 /
**18.178**; SmolLM2 20.771 / 21.716 / 22.636 / **16.567**. That spread is
run-to-run noise on a shared T4, not a finding. SmolLM2 stopping early (23
tokens, EOS) makes its tok_per_s especially incomparable across runs.

## Why 7 of 11 steps failed (verbatim from my flushed summary)

| step | rc | seconds | verbatim error |
| --- | --- | --- | --- |
| pull_public_repo | 0 | 0.4 | (ok) |
| stock_ouro-1.4b | 0 | 36.7 | measured |
| tako-si-grammar_ouro-1.4b | 2 | 0.2 | `tako_infer_path.py: error: unrecognized arguments: --mask grammar` |
| tako-si-witness_ouro-1.4b | 2 | 0.1 | `unrecognized arguments: --mask grammar` |
| tako-si-batch4_ouro-1.4b | 2 | 0.2 | `unrecognized arguments: --mask none --batch 4` |
| stock_qwen3-1.7b | 0 | 36.4 | measured |
| tako-si-grammar_qwen3-1.7b | 2 | 0.1 | `unrecognized arguments: --mask grammar` |
| tako-si-witness_qwen3-1.7b | 2 | 0.1 | `unrecognized arguments: --mask grammar` |
| stock_smollm2-1.7b | 0 | 30.2 | measured |
| tako-si-grammar_smollm2-1.7b | 2 | 0.1 | `unrecognized arguments: --mask grammar` |
| tako-si-witness_smollm2-1.7b | 2 | 0.1 | `unrecognized arguments: --mask grammar` |

(11 steps total: 4 ok, 7 rc 2 — three `tako-si-grammar`, three
`tako-si-witness`, one `tako-si-batch4`.)

Root cause unchanged and now confirmed for the sixth time: **the runner/prototype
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

## Path correction (sixth confirmation)

The summary lives at `/content/ouro-bench-run/arch-bench-summary.json`. The task
text's `/content/ouro-integrated-bench-run/arch-bench-summary.json` **does not
exist** on this VM — `colab ls /content/ouro-integrated-bench-run` returns
"File or directory not found".

## Concurrent process (disclosure)

The hung `colab exec -s tako-arch-bench -f /tmp/opencode/dump-results.py
--timeout 120` client flagged in run 5 (PIDs 144034/144038, started 17:14:49)
was **still alive at 17:55:27, elapsed 40:37**. It is another session's
process; I left it alone. It did not hold the kernel during my run (all 11 steps
executed normally) and it created no allocation. I did not interfere with it and
did not retry my own launch after any failure — this launch succeeded first try.

## Left as-is

- Session `tako-arch-bench` is IDLE and NOT released (instructions did not ask to
  stop it; the next attempt should reuse it rather than reallocate).
- Kaggle kernels `galaxalabs/tako-arch-bench` and `galaxalabs/ouro-fast-infer-bench`
  untouched.
- No repo file edited; this note is new.

## Next attempt should change (one line)

- Same blocker as runs 1–5: align the runner and prototype on the tako-si arm
  flags (drop `--mask`/`--batch` from `arch_bench.py`, or accept them in
  `tako_infer_path.py`); that unblocks the 7 missing arms. Until then every
  retry re-measures only the three stock arms and produces no tako-si number.