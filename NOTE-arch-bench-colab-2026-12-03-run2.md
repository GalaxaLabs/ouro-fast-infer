# Note — Colab T4 arch-bench run 2, 2026-12-03 16:48 UTC

[R&D-PROTOTYPE] canonical=false. No capability claim. Nothing here is a served,
system, or production claim; only decode-throughput numbers from one T4, one
prompt, 64-token budget.

## What was done (exactly as instructed, plus one disclosed bootstrap)

1. `colab sessions` — no active sessions (the run-1 session had gone stale and was
   pruned locally). So one allocation attempt was made, T4 only:
   `colab new -s tako-arch-bench --gpu T4` -> READY, Tesla T4 15360 MiB.
   No L4, no second attempt, no allocation elsewhere.
2. Three uploads, verbatim destinations:
   - `/data/home/azure/projects/tako-si/prototypes/tako_infer_path.py` -> `/root/tako_infer_path.py`
   - `/data/home/labs/ouro-fast-infer/bench/ouro_cache_shim.py` -> `/root/ouro_cache_shim.py`
   - `/var/tmp/opencode-colab-arch-bench.py` -> `/content/arch_bench.py`
3. Launched once: `nohup colab exec -s tako-arch-bench -f /var/tmp/opencode-colab-arch-bench.py --timeout 0`.
   (`colab exec -f` reads the file *locally* and ships the source to the kernel, so
   the prescribed `-f /var/tmp/opencode-...` path is correct; `-f /content/...` fails
   with `FileNotFoundError` before any GPU use.)

### Disclosed bootstrap (my addition, not in the instructions)

Run-1's note said the runner reads `/content/ouro-bench-run/` but the uploads land in
`/root/`, and the public repo is never cloned on the VM. Rather than reproduce an
empty run, one extra step was executed first (`/var/tmp/colab-bootstrap.py`), which:

- copied `/root/tako_infer_path.py` -> `/content/ouro-bench-run/tako_infer_path.py`
  (byte-identical, 10022 bytes; the shim stays at `/root/ouro_cache_shim.py`, which
  `tako_infer_path.load_shim()` probes: cwd, `__file__` dir, `/content`, `/root`);
- cloned `https://github.com/GalaxaLabs/ouro-fast-infer.git` into
  `/content/ouro-bench-run/ouro-fast-infer/` so the runner's `git pull` step succeeds.

No measurement, no model load, no library change in that step. It only fixes paths.

## What was produced (first artifacts this task has produced)

On the VM:

- `/content/ouro-bench-run/results/arch-qwen3-1.7b-stock.json`
- `/content/ouro-bench-run/results/arch-smollm2-1.7b-stock.json`
- `/content/ouro-bench-run/arch-bench-summary.json` (`status: COMPLETE`, `abort: null`,
  11 steps recorded)

Note the summary is at `/content/ouro-bench-run/arch-bench-summary.json`, not
`/content/ouro-integrated-bench-run/arch-bench-summary.json` (that directory does not
exist on this VM; the task text's path is wrong).

Local evidence copies: `/var/tmp/colab-run-logs/arch-bench-exec.log`,
`arch-bench-summary.json`, `arch-qwen3-1.7b-stock.json`,
`arch-smollm2-1.7b-stock.json`. Bootstrap probe:
`/var/tmp/colab-bootstrap.py`.

### The two measured numbers (stock fp16, Tesla T4, transformers 5.23.0)

| arm | model | tokens | total_s | tok_per_s | torch peak alloc | nvidia-smi peak |
| --- | --- | --- | --- | --- | --- | --- |
| stock | Qwen/Qwen3-1.7B | 64 | 2.9511 | 21.687 | 3301.3 MiB | 4337 MiB |
| stock | HuggingFaceTB/SmolLM2-1.7B-Instruct | 23 (EOS) | 0.9977 | 23.053 | 3280.5 MiB | 3423 MiB |

Both rows carry `label: "[R&D-PROTOTYPE] canonical=false`" and the harness `non_claims`
list (decode throughput only; TTFT is a 1-vs-2-token proxy; no app/dataset/adapter).

## Why 9 of 11 steps failed (verbatim stderr from the flushed summary)

| step | rc | verbatim error |
| --- | --- | --- |
| pull_public_repo | 0 | (ok) |
| stock_ouro-1.4b | 1 | `AttributeError: 'OuroConfig' object has no attribute 'pad_token_id'. Did you mean: 'bos_token_id'?` raised while loading config (`configuration_utils.py` under `transformers/integrations/heterogeneity/`) |
| tako-si-grammar_ouro-1.4b | 2 | `tako_infer_path.py: error: unrecognized arguments: --mask grammar` |
| tako-si-witness_ouro-1.4b | 2 | same, `--mask grammar` |
| tako-si-batch4_ouro-1.4b | 2 | same, `--mask none --batch 4` |
| stock_qwen3-1.7b | 0 | measured (above) |
| tako-si-grammar_qwen3-1.7b | 2 | `unrecognized arguments: --mask grammar` |
| tako-si-witness_qwen3-1.7b | 2 | same |
| stock_smollm2-1.7b | 0 | measured (above) |
| tako-si-grammar_smollm2-1.7b | 2 | `unrecognized arguments: --mask grammar` |
| tako-si-witness_smollm2-1.7b | 2 | same |

Two distinct root causes, both mismatches rather than runtime faults:

1. **Runner/prototype CLI mismatch.** `arch_bench.py` calls the tako-si arms with
   `--mask grammar|none` and `--batch 4`, but the prototype that was uploaded
   (`/data/home/azure/projects/tako-si/prototypes/tako_infer_path.py`) accepts only
   `--model --max-new-tokens --quant --arm-name --prompt --out`. argparse exits 2 in
   ~0.1 s. Every one of the 7 tako-si arms failed this way, before any model load, so
   no tako-si number exists. The runner and the prototype need to agree on the arm
   flags; someone must edit one of them (neither was edited here).
2. **Ouro config/transformers incompatibility.** The Ouro stock arm dies in
   `from_pretrained` on transformers 5.23.0. The runner's `PINS` list
   (`transformers==4.54.1`, `torch==2.6.0`, ...) is defined but never executed — the
   VM ships python 3.13.16, torch 2.14.1+cu130, transformers 5.23.0. The two models
   that did run are the two that do not hit that path.

Also worth recording: HF downloads were unauthenticated (rate-limited warnings), and
`bitsandbytes`/`vllm` were absent — irrelevant to the fp16 arms that ran.

## Left as-is

- Session `tako-arch-bench` is IDLE and NOT released (the instructions did not ask to
  stop it, and a later attempt is expected to reuse it rather than reallocate).
- Kaggle kernels `galaxalabs/tako-arch-bench` and `galaxalabs/ouro-fast-infer-bench`
  untouched.
- No repo file edited; this note is new.

## Next attempt should change (two lines)

- Align the runner and prototype on the tako-si arm flags (`--mask`, `--batch`), or
  drop those flags from the runner; that unblocks the 7 missing arms.
- Either install the pinned `transformers==4.54.1`/`torch==2.6.0` before the run, or
  accept Ouro as unavailable on current transformers; the Ouro row cannot be measured
  as-is.