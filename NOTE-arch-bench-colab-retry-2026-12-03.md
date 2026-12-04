# Note — Colab T4 arch-bench retry, 2026-12-03 (~17:02 UTC run)

[R&D-PROTOTYPE] canonical=false. No capability claim. Kaggle kernels untouched.

## What was done

1. `colab sessions` — T4 session `tako-arch-bench` already existed, so **no new
   allocation was attempted** (single-attempt rule respected).
2. Uploaded the three files exactly as instructed:
   `/root/tako_infer_path.py`, `/root/ouro_cache_shim.py`, `/content/arch_bench.py`.
3. Fixed the two environmental blockers recorded in
   `NOTE-arch-bench-colab-2026-12-03.md` (this is a NEW note; that file was not edited):
   - pre-cloned `GalaxaLabs/ouro-fast-infer` to `/content/ouro-bench-run/ouro-fast-infer/`
     (public; `git pull` now rc=0, HEAD `5bc23fd`);
   - copied `tako_infer_path.py` to the runner's read path `/content/ouro-bench-run/`
     (the instructed `/root/` copy is also present and covers `load_shim()`).
4. Environment: the VM shipped torch 2.14.1 / transformers 5.23.0 and no
   bitsandbytes; installed the runner's PINS (torch 2.6.0, torchvision 0.21.0,
   transformers 4.54.1, bitsandbytes 0.45.3, accelerate 1.7.0, huggingface_hub
   0.34.4). The first install left a mixed transformers tree (leftover 5.23 files),
   which produced `ImportError: cannot import name 'is_auto_awq_available'`; fixed by
   wiping the package dir + force-reinstall + `colab restart-kernel` (stale
   `sys.modules` from the long-lived kernel was the other half of the problem).
5. Launched the runner exactly as instructed, once:
   `nohup colab exec -s tako-arch-bench -f /var/tmp/opencode-colab-arch-bench.py --timeout 0`.
   It finished all 11 steps in ~100 s (stock arms ~30-35 s each). No retry, no second
   allocation, GPU used only by this run.

## What was produced

`/content/ouro-bench-run/results/` — three stock-arm rows (fp16, 64 max-new-tokens,
Tesla T4, torch 2.6.0 / transformers 4.54.1):

| file | model | tokens | total_s | tok/s | torch alloc MiB | smi peak MiB |
| --- | --- | --- | --- | --- | --- | --- |
| arch-ouro-1.4b-stock.json | ByteDance/Ouro-1.4B-Thinking (pinned rev) | 64 | 9.4462 | 6.775 | 2806.87 | 3133 |
| arch-qwen3-1.7b-stock.json | Qwen/Qwen3-1.7B | 64 | 3.9071 | 16.38 | 3303.03 | 4641 |
| arch-smollm2-1.7b-stock.json | HuggingFaceTB/SmolLM2-1.7B-Instruct | 23 (hit EOS) | 1.0638 | 21.621 | 3280.48 | 3435 |

Summary: `/content/ouro-bench-run/arch-bench-summary.json`, `status: COMPLETE`,
`results:` the three files above, `abort: null`. Note the actual summary path is
`/content/ouro-bench-run/...`; the instruction's `/content/ouro-integrated-bench-run/...`
does not exist on the VM.

## What was NOT produced, and why (verbatim)

All 8 tako-si arms failed with rc=2 in ~0.1 s, no GPU measurement:

    tako_infer_path.py: error: unrecognized arguments: --mask grammar
    tako_infer_path.py: error: unrecognized arguments: --mask none --batch 4

The runner (`/var/tmp/opencode-colab-arch-bench.py`) passes `--mask` and `--batch`
to `tako_infer_path.py`, but the prototype at
`/data/home/azure/projects/tako-si/prototypes/tako_infer_path.py` — the only
`tako_infer_path.py` in the tako-si project — has no such flags (its argparse
accepts only --model/--max-new-tokens/--quant/--arm-name/--prompt/--out), so
argparse exits 2. The runner was written against a newer version of the private
script than the one the upload instruction names. No adapter was written: bridging
would require inventing the intended `--mask`/`--batch` semantics (the current
prototype applies the grammar to every `tako-si*` arm and derives batch=4 from
`--arm-name tako-si-batch4`, so `--mask none` on the batch4 arm is not expressible).

## Evidence (local copies)

- `/var/tmp/colab-run-logs/arch-bench.log` — this run's full STEP log + ARCH_DONE.
- `/var/tmp/colab-run-logs/run1-arch-bench-summary.json` — summary snapshot with the
  argparse stderr heads.
- `/var/tmp/colab-run-logs/arch-*-stock.json` — stock rows (run_ids 20261203T1653xxZ).

Caveat: sibling scheduled runs were active on the same session concurrently and use
the same fixed output filenames, so on-VM `arch-*.json` files may be overwritten by
them; the run_id field identifies which run produced a given file.

## Next attempt should change (one line)

Point the runner at the newer `tako_infer_path.py` that accepts `--mask`/`--batch`
(not present in the project as of this run), or drop those two flags from the runner
invocations — with the current prototype, `--arm-name tako-si-grammar|tako-si-witness`
alone reproduces the grammar and witness arms, and `tako-si-batch4` already batches 4.

Where the newer script is: a machine-wide search found exactly one `tako_infer_path.py`
on disk (the older prototype above). The `--mask`/`--batch`-capable version exists only
embedded as base64 (`_TSI_B64`, line 17) inside the *separate* Kaggle workstream's
staging bundle `/data/home/azure/projects/tako-si/scripts/.staging/kaggle-tako-arch-bench/kernel/runner.py`,
whose invocations are identical to the Colab runner's. It was NOT extracted or used here,
per the "do not touch the Kaggle kernels / separate work" rule — reusing that embedded
private copy for the Colab run is an owner decision.