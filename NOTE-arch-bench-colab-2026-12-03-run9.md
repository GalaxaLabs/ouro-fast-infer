# Note — Colab T4 arch-bench run 9, 2026-12-03 ~18:08–18:10 UTC

[R&D-PROTOTYPE] canonical=false. No capability claim. Nothing here is a served,
system, or production claim; only decode-throughput numbers from one T4, one
prompt, 64-token budget.

## What was done (exactly as instructed)

1. `colab sessions` — session `tako-arch-bench` (T4, `gpu-t4-s-euw4a0-2fotv81jw2whg`,
   Shape Standard, Variant GPU) already existed. **No allocation was made** —
   `colab new` was never called, no L4 was ever requested, nothing spent
   elsewhere. Kaggle kernels `galaxalabs/tako-arch-bench` and
   `galaxalabs/ouro-fast-infer-bench` were not touched.
2. Three uploads, verbatim destinations:
   - `/data/home/azure/projects/tako-si/prototypes/tako_infer_path.py` -> `/root/tako_infer_path.py`
   - `/data/home/labs/ouro-fast-infer/bench/ouro_cache_shim.py` -> `/root/ouro_cache_shim.py`
   - `/var/tmp/opencode-colab-arch-bench.py` -> `/content/arch_bench.py`
   All three reported success by the CLI; `colab ls` re-confirmed
   `/root/tako_infer_path.py`, `/root/ouro_cache_shim.py` and
   `/content/arch_bench.py`. No `colab new`, no retry: reuse of the existing T4
   session per the owner rule.
3. Launched once, verbatim command:
   `nohup colab exec -s tako-arch-bench -f /var/tmp/opencode-colab-arch-bench.py --timeout 0`
   Finished by itself in about 1m42s (`ARCH_DONE`), well inside the 25-minute
   monitoring window; monitoring then stopped. No second launch.

Local evidence: runner log `/var/tmp/arch-final-run9/runner.log` (last write
18:10:32 UTC), downloaded artifacts in `/var/tmp/arch-final-run9/`.

## What was produced (on the VM)

Written by the runner at `/content/ouro-bench-run/`:

- `results/arch-ouro-1.4b-stock.json`
- `results/arch-qwen3-1.7b-stock.json`
- `results/arch-smollm2-1.7b-stock.json`
- `arch-bench-summary.json`

`colab ls /content/ouro-bench-run/results` at download time listed exactly those
three files and nothing else.

### Provenance caveat (new in run 9): two of the four downloaded artifacts are
### NOT from this run

My run finished at 18:10:32. The downloads happened at ~18:15. In between, a
**second scheduled run from another session** started at ~18:14:16 on the same
T4 and overwrote the result files and the summary. Evidence:

- My runner log ends with `ARCH_DONE` at 18:10:32; my own exec process (pid
  149774) had already exited.
- At ~18:14:15 a *different* arch-bench exec process (pid 150261) was observed
  via `pgrep`, while mine was gone.
- The `arch-smollm2-1.7b-stock.json` I hold has `run_id: 20261203T181004Z`,
  22.681 tok/s, 23 generated tokens (EOS), 1.0141 s — that timestamp lands
  inside my run's window (~18:10:01–18:10:31), so **this file is provably mine**.
- The `arch-ouro-1.4b-stock.json` (`run_id: 20261203T181417Z`) and
  `arch-qwen3-1.7b-stock.json` (`run_id: 20261203T181453Z`) both postdate my
  run's completion, so they came from the ~18:14:16 run.
- The summary I downloaded reads `status: RUNNING` with only 9 steps (ending at
  `tako-si-witness_qwen3-1.7b`), i.e. a run still in progress at download time
  with the SmolLM2 arm not yet started. My own run's summary read
  `status: COMPLETE`, so this file is the other run's, not mine.

So, attributable to **my** run: the SmolLM2 stock number below, the fact that
all three stock arms ran to `rc: 0`, the fact that all eight tako-si arms
failed with `rc: 2`, and the runner log. The Ouro and Qwen3 files in
`/var/tmp/arch-final-run9/` are another session's artifacts and carry no
attribution to this run. A concurrent `dump-results.py` monitor exec (pid
144038) and a monitor dir `/tmp/opencode/arch-bench-monitor/` (artifacts 17:31)
confirm more than one session is driving this VM.

### Stock arm numbers (stock fp16, Tesla T4 15360 MiB, torch 2.6.0,
transformers 4.54.1, python 3.13.16, bitsandbytes 0.45.3,
prompt sha `3ae3d4c47b7a1354`, GPU UUID `0708e723-05c9-ea4a-475c-120ef85b6f7e`)

| arm | model | run_id | tokens | total_s | tok_per_s | torch peak alloc | nvidia-smi peak |
| --- | --- | --- | --- | --- | --- | --- | --- |
| stock (**mine**) | HuggingFaceTB/SmolLM2-1.7B-Instruct | 20261203T181004Z | 23 (EOS) | 1.0141 | 22.681 | 3280.48 MiB | 3439 MiB |
| stock (concurrent run) | ByteDance/Ouro-1.4B-Thinking | 20261203T181417Z | 64 | 8.4558 | 7.569 | 2806.87 MiB | 3133 MiB |
| stock (concurrent run) | Qwen/Qwen3-1.7B | 20261203T181453Z | 64 | 3.839 | 16.671 | 3303.03 MiB | 4639 MiB |

All three carry `label: "[R&D-PROTOTYPE] canonical=false"` and the harness
`non_claims` list (decode throughput only; TTFT is a 1-vs-2-token proxy; no
app/dataset/adapter).

Across runs 3–9 the stock arm varies (Ouro 6.775–8.384, Qwen3 14.453–19.204,
SmolLM2 17.348–22.681 tok/s). That spread is run-to-run noise on a shared T4,
not a finding.

## Why 8 of 11 steps failed (verbatim from my run's runner log)

All eight tako-si arms exited `rc: 2` in ~0.1 s, before any model load:

```
STEP tako-si-grammar_ouro-1.4b 2
STEP tako-si-witness_ouro-1.4b 2
STEP tako-si-batch4_ouro-1.4b 2
STEP stock_qwen3-1.7b 0
STEP tako-si-grammar_qwen3-1.7b 2
STEP tako-si-witness_qwen3-1.7b 2
STEP stock_smollm2-1.7b 0
STEP tako-si-grammar_smollm2-1.7b 2
STEP tako-si-witness_smollm2-1.7b 2
```

Verbatim argparse error from the summary recorded this run:

```
tako_infer_path.py: error: unrecognized arguments: --mask grammar
tako_infer_path.py: error: unrecognized arguments: --mask none --batch 4
```

Root cause, re-verified this run against the local prototype
`/data/home/azure/projects/tako-si/prototypes/tako_infer_path.py`: its argparse
block (lines 184–191) accepts only `--model --max-new-tokens --quant
--arm-name --prompt --out`, with the arm chosen by
`--arm-name {stock,tako-si-grammar,tako-si-witness,tako-si-batch4}`; batching is
implied by `--arm-name tako-si-batch4` (line 220, `batch = 4 if ...`).
`arch_bench.py` lines 34/38/43 pass `--mask grammar|none` and `--batch 4`,
which that prototype does not define. **No tako-si number exists on this VM**,
for the ninth consecutive run. Neither file was edited here: the instruction
prescribed the verbatim command and neither repo file may be touched.

Because the wrapper treats argparse failures as non-fatal steps, the summary
still ends `status: COMPLETE` — it means "all steps attempted", not "all arms
measured". Read the per-step `rc` values, not the status.

## Summary path correction (ninth run confirming it)

The task text names `/content/ouro-integrated-bench-run/arch-bench-summary.json`.
`colab ls /content/ouro-integrated-bench-run` this run returned:

```
[colab] Error: File or directory not found: /content/ouro-integrated-bench-run
```

The runner actually writes `/content/ouro-bench-run/arch-bench-summary.json`.

## Session state

- The session was **IDLE when I finished** and, by ~18:17–18:18, was gone:
  `colab sessions` returned `No active sessions found on server` (checked twice),
  and `colab status` had first reported `Pruned 1 stale local session(s).` /
  `Session 'tako-arch-bench' not found.`
- I did **not** stop it and did **not** reallocate. Per the owner rule no new
  T4 request is made after a run, and allocating now would spend GPU for no new
  information, since the blocker is the runner/prototype flag mismatch, not
  GPU access. The next attempt should reuse whatever session is live rather
  than reallocate.
- Kaggle kernels untouched; no repo file edited except this note, which is new.

## Next attempt should change (one line)

- Align the runner and prototype on the tako-si arm flags (drop `--mask`/`--batch`
  from `arch_bench.py`, or accept them in `tako_infer_path.py`); that unblocks the
  8 missing arms. This is the ninth consecutive scheduled run blocked by the same
  one-line mismatch — the scheduled retry cannot succeed as instructed until one
  of the two files changes.
- Since two sessions now race on the same VM and session name, serialise them (or
  use distinct session names / distinct result directories), otherwise each run's
  artifacts get overwritten before they can be attributed.