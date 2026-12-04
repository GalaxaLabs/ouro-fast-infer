# Colab T4 arch-bench run note (2026-12-03)

[R&D-PROTOTYPE] canonical=false. No capability claim. Records what a scheduled
Colab run produced; nothing here is a served-throughput or system claim.

## Provenance

- Session: tako-arch-bench (T4, standard shape, europe-west4). Pre-existing; not
  allocated by this run.
- Runner: /var/tmp/opencode-colab-arch-bench.py via
  `colab exec -s tako-arch-bench -f /var/tmp/opencode-colab-arch-bench.py --timeout 0`
- Wall time: about 2.5 minutes (cap was 25).
- Remote outputs on the session:
  - /content/ouro-bench-run/results/arch-ouro-1.4b-stock.json (run_id 20261203T172818Z)
  - /content/ouro-bench-run/results/arch-qwen3-1.7b-stock.json (run_id 20261203T172854Z)
  - /content/ouro-bench-run/results/arch-smollm2-1.7b-stock.json (run_id 20261203T172931Z)
  - /content/ouro-bench-run/arch-bench-summary.json (status COMPLETE, abort null)
- Note: the task text also mentioned a summary at
  /content/ouro-integrated-bench-run/arch-bench-summary.json; that directory does
  not exist on the session. The actual summary path is
  /content/ouro-bench-run/arch-bench-summary.json.

## What ran

- Stock arm succeeded for all three models (rc=0):
  - ouro-1.4b: tok_per_s 7.406 (64 tokens generated)
  - qwen3-1.7b: tok_per_s 14.453, total_s 4.4282 (64 tokens)
  - smollm2-1.7b: tok_per_s 20.283, total_s 1.134 (23 tokens)
- All tako-si arms failed rc=2 with argparse error:
  "tako_infer_path.py: error: unrecognized arguments: --mask grammar" and
  "unrecognized arguments: --mask none --batch 4".
  The runner passes --mask/--batch but the current
  /data/home/azure/projects/tako-si/prototypes/tako_infer_path.py argparse
  (main(), lines 182-191) only accepts --model, --max-new-tokens, --quant,
  --arm-name, --prompt, --out. So no tako-si arm output exists this run.

## Local copies of results

/tmp/opencode/arch-bench-monitor/arch-*-stock.json and summary.json.