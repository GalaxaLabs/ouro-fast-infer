# Note — Colab T4 arch-bench attempt, 2026-12-03 16:20 UTC

[R&D-PROTOTYPE] canonical=false. No capability claim.

## What was done

1. `colab sessions` — no active sessions, so a T4 session was allocated (single attempt):
   `colab new -s tako-arch-bench --gpu T4` -> READY (T4, Standard, `gpu-t4-s-usw4a-ttcwx567lrl4`).
2. Uploaded three files exactly as instructed:
   - `/data/home/azure/projects/tako-si/prototypes/tako_infer_path.py` -> `/root/tako_infer_path.py`
   - `/data/home/labs/ouro-fast-infer/bench/ouro_cache_shim.py` -> `/root/ouro_cache_shim.py`
   - `/var/tmp/opencode-colab-arch-bench.py` -> `/content/arch_bench.py`
3. Launched once: `nohup colab exec -s tako-arch-bench -f /var/tmp/opencode-colab-arch-bench.py --timeout 0`.
   The process exited on its own in under ~2 minutes (wall clock respected; no retry, no second allocation).

## What was produced

- No benchmark result files. `/content/ouro-bench-run/results/` is empty — no `arch-*.json`.
- `/content/ouro-integrated-bench-run/` does not exist on the VM.
- Only artifact: `/content/ouro-bench-run/arch-bench-summary.json`, `status: "COMPLETE"`, `results: []`,
  `abort: null`, all 11 steps failed.

Local copies of the evidence: `/var/tmp/colab-run-logs/arch-bench.log` and
`/var/tmp/colab-run-logs/arch-bench-summary.json`.

## Why every step failed (verbatim stderr from the summary)

| step | rc | stderr head |
| --- | --- | --- |
| pull_public_repo | 128 | `fatal: cannot change to '/content/ouro-bench-run/ouro-fast-infer': No such file or directory` |
| stock_* (3 models) | 2 | `/usr/bin/python3: can't open file '/content/ouro-bench-run/ouro-fast-infer/bench/bench_single.py': [Errno 2] No such file or directory` |
| tako-si-* (7 arms) | 2 | `/usr/bin/python3: can't open file '/content/ouro-bench-run/tako_infer_path.py': [Errno 2] No such file or directory` |

Two mismatches, both environmental rather than runtime-error:

1. The runner reads its inputs from `/content/ouro-bench-run/` (`tako_infer_path.py` at
   `/content/ouro-bench-run/tako_infer_path.py`; the public harness at
   `/content/ouro-bench-run/ouro-fast-infer/bench/bench_single.py`), but the upload
   destinations put them at `/root/`. `/root/tako_infer_path.py` and
   `/root/ouro_cache_shim.py` are confirmed present on the VM.
2. The public repo was never cloned on this VM, so `git pull` cannot bootstrap it.

No model was loaded and no GPU was used for measurement — each subprocess failed at
file-open, in ~0.1 s. The `status: "COMPLETE"` line only means the loop ran to the end;
it is not evidence that any measurement succeeded.

## Left as-is

- Session `tako-arch-bench` is still IDLE and not released (the run instructions did not ask to
  stop it, and a later attempt is expected to reuse it rather than reallocate).
- Kaggle kernels (`galaxalabs/tako-arch-bench`, `galaxalabs/ouro-fast-infer-bench`) untouched.

## Next attempt should change (one line)

Either upload to the paths the runner reads
(`/content/ouro-bench-run/tako_infer_path.py`, and pre-clone the public repo into
`/content/ouro-bench-run/ouro-fast-infer/` before exec), or point the runner at `/root/`.