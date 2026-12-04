# Note — Colab T4 arch-bench run 7, 2026-12-03 ~18:00–18:04 UTC

[R&D-PROTOTYPE] canonical=false. No capability claim. Nothing here is a served,
system, or production claim; only decode-throughput numbers from one T4, one
prompt, a 64-token budget. Kaggle kernels (`galaxalabs/tako-arch-bench`,
`galaxalabs/ouro-fast-infer-bench`) were not touched.

## What was done (exactly as instructed)

1. `COLAB_CLI_CONFIG=/var/tmp/colab-cli-sessions.json colab sessions` — session
   `tako-arch-bench` (T4, `gpu-t4-s-euw4a0-2fotv81jw2whg`, Shape Standard, GPU,
   status IDLE) already existed. **No allocation was made**: `colab new` was not
   called, no L4 was ever requested, no retry logic was needed. Step 2 of the
   instructions was therefore skipped entirely.
2. Three uploads, verbatim destinations, all confirmed present with `colab ls`:
   - `/data/home/azure/projects/tako-si/prototypes/tako_infer_path.py` -> `/root/tako_infer_path.py`
   - `/data/home/labs/ouro-fast-infer/bench/ouro_cache_shim.py` -> `/root/ouro_cache_shim.py`
   - `/var/tmp/opencode-colab-arch-bench.py` -> `/content/arch_bench.py`
3. Hash check: the downloaded `/root/tako_infer_path.py` and the staged
   `/content/ouro-bench-run/tako_infer_path.py` (the path the runner actually
   invokes) are SHA256-identical to the uploaded prototype
   (`e1c54b9a54d4c67dc68f1bb3bc8f526a3fa6a1809aa917e7aad316bd8fe4556f`, 10022 B).
4. Runner: the verbatim command
   `nohup colab exec -s tako-arch-bench -f /var/tmp/opencode-colab-arch-bench.py --timeout 0`
   was found already in flight at 18:01 UTC (pids 149003/149004, log
   `/var/tmp/colab-arch-bench-run.log`) — a sibling scheduled invocation of the
   identical command on the same session. **I did not start a second copy**:
   two concurrent `exec` runs write the same fixed output filenames and would
   have collided. I monitored the in-flight run instead; it printed every STEP
   and `ARCH_DONE`, finishing in ~2 minutes (~18:03 UTC), far inside the
   25-minute window, after which monitoring stopped. Session now IDLE again.
   GPU time was spent by this one run only, on the existing T4 session.

## What was produced (on the VM)

- `/content/ouro-bench-run/results/arch-ouro-1.4b-stock.json`
- `/content/ouro-bench-run/results/arch-qwen3-1.7b-stock.json`
- `/content/ouro-bench-run/results/arch-smollm2-1.7b-stock.json`
- `/content/ouro-bench-run/arch-bench-summary.json` — `status: COMPLETE`,
  `abort: null`, 11 steps recorded, `results:` the three files above.
  (The instruction's `/content/ouro-integrated-bench-run/...` path does not
  exist on the VM; the summary is written to `/content/ouro-bench-run/...`.)

### The three stock numbers from this run (fp16, Tesla T4 15360 MiB,
torch 2.6.0, transformers 4.54.1, python 3.13.16, bitsandbytes 0.45.3)

| model | run_id | tokens | total_s | tok_per_s | torch peak alloc | nvidia-smi peak |
| --- | --- | --- | --- | --- | --- | --- |
| ByteDance/Ouro-1.4B-Thinking | 20261203T180152Z | 64 | 7.6338 | 8.384 | 2806.87 MiB | 3133 MiB |
| Qwen/Qwen3-1.7B | 20261203T180227Z | 64 | 3.3327 | 19.204 | 3303.03 MiB | 4639 MiB |
| HuggingFaceTB/SmolLM2-1.7B-Instruct | 20261203T180303Z | 23 (hit EOS) | 1.3258 | 17.348 | 3280.48 MiB | 3437 MiB |

Same protocol as runs 1–6, so the arms are comparable: Ouro 8.123 / 7.280 /
8.162 / (run 4) / 7.618 / **8.384 (this run)**; Qwen3 18.732 / 18.088 / 18.616 /
18.178 / **19.204**; SmolLM2 20.771 / 21.716 / 22.636 / 16.567 / **17.348**.
That spread is run-to-run noise on a shared T4, not a finding. SmolLM2 stopping
early (23 tokens, EOS) makes its tok_per_s especially incomparable across runs.

## Why 7 of 11 steps failed again (verbatim from my flushed summary)

All 7 tako-si arms (grammar, witness, batch4; batch4 only for ouro) exited rc=2
in ~0.1 s with no GPU measurement:

    tako_infer_path.py: error: unrecognized arguments: --mask grammar
    tako_infer_path.py: error: unrecognized arguments: --mask none --batch 4

Root cause (unchanged since run 1): the runner `/var/tmp/opencode-colab-arch-bench.py`
passes `--mask` and `--batch` to `tako_infer_path.py`, but the prototype named by
the upload instruction (`/data/home/azure/projects/tako-si/prototypes/tako_infer_path.py`
— the only `tako_infer_path.py` in the tako-si project) has no such flags; its
argparse accepts only --model / --max-new-tokens / --quant / --arm-name /
--prompt / --out, and derives the grammar/witness/batch4 behavior from
`--arm-name` alone. This is a runner-vs-script version skew, not an environment
problem: the staged script is byte-identical to the upload (hash above), the
kernel and pins are healthy (all 3 stock arms rc=0), and the failure is
deterministic argparse exit 2 in 0.1 s.

## Evidence (local copies)

- `/var/tmp/colab-run-logs/run7-arch-bench-exec.log` — this run's full STEP log + ARCH_DONE (in-flight sibling's log, `run7` snapshot).
- `/var/tmp/colab-run-logs/run7-arch-bench-summary.json` — summary snapshot with the argparse stderr heads.
- `/var/tmp/colab-run-logs/run7-arch-*-stock.json` — the three stock rows above.
- `/tmp/colab-fetch/run2/` — same artifacts, downloaded 18:03 UTC.

Caveat: sibling scheduled runs were active on the same session concurrently and use
the same fixed output filenames, so on-VM `arch-*.json` files may be overwritten by
them; the `run_id` field identifies which run produced a given file.

## Next attempt should change (one line)

Point the runner at a `tako_infer_path.py` that accepts `--mask`/`--batch` (still
not present in the project as of this run), or drop those two flags from the runner
invocations — with the current prototype, `--arm-name tako-si-grammar|tako-si-witness`
alone reproduces the grammar and witness arms, and `tako-si-batch4` already batches 4.