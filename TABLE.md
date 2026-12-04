| display name | variant | tok/s | TTFT proxy (s) | peak VRAM (MiB) | run |
|---|---|---|---|---|---|
| _tags_: `[R&D-PROTOTYPE]` `canonical=false` `capability_claim=NONE` | | | | | |
| Ouro-1.4B-Thinking (stock) | stock_baseline | 4.837 | - | 3133 | `arch-ouro-1.4b-stock.json` |
| tako-si decode path (grammar, 4-way parallel branches) | tako_si_optimized | 33.554 | - | 3389 | `arch-ouro-1.4b-tako-si-batch4.json` |
| tako-si decode path (batch8) | tako_si_optimized | 66.51 | - | 3607 | `arch-ouro-1.4b-tako-si-batch8.json` |
| tako-si decode path (grammar-constrained) | tako_si_optimized | 8.901 | - | 3127 | `arch-ouro-1.4b-tako-si-grammar.json` |
| tako-si decode path (grammar + execution witness) | tako_si_optimized | 8.603 | - | 3125 | `arch-ouro-1.4b-tako-si-witness.json` |
| Ouro-1.4B-Thinking (stock) | stock_baseline | 8.713 | - | 3125 | `arch-ouro-1.4b-tako-stock.json` |
| Qwen3-1.7B (stock) | stock_baseline | 16.042 | - | 4341 | `arch-qwen3-1.7b-stock.json` |
| tako-si decode path (grammar-constrained) | tako_si_optimized | 19.868 | - | 4337 | `arch-qwen3-1.7b-tako-si-grammar.json` |
| tako-si decode path (grammar + execution witness) | tako_si_optimized | 19.861 | - | 4337 | `arch-qwen3-1.7b-tako-si-witness.json` |
| Qwen3-1.7B (stock) | stock_baseline | 20.558 | - | 4337 | `arch-qwen3-1.7b-tako-stock.json` |
| SmolLM2-1.7B-Instruct (stock) | stock_baseline | 23.769 | - | 3427 | `arch-smollm2-1.7b-stock.json` |
| tako-si decode path (grammar-constrained) | tako_si_optimized | 33.151 | - | 3389 | `arch-smollm2-1.7b-tako-si-grammar.json` |
| tako-si decode path (grammar + execution witness) | tako_si_optimized | 34.463 | - | 3389 | `arch-smollm2-1.7b-tako-si-witness.json` |
| SmolLM2-1.7B-Instruct (stock) | stock_baseline | 23.736 | - | 3389 | `arch-smollm2-1.7b-tako-stock.json` |
| Ouro-1.4B-Thinking (sequential) | stock_baseline | 7.787 | - | 3405 | `fp16-ouro-1.4b-parallel4.json` |
| Ouro-1.4B-Thinking (batched) | stock_baseline | 28.897 | - | 3405 | `fp16-ouro-1.4b-parallel4.json` |
| Ouro-1.4B-Thinking (stock) | stock_baseline | 7.266 | 0.1806 | 3133 | `fp16-ouro-1.4b.json` |
| Qwen3-1.7B (stock) | stock_baseline | 14.322 | 0.0564 | 4641 | `fp16-qwen3-1.7b.json` |
| SmolLM2-1.7B-Instruct (stock) | stock_baseline | 15.82 | 0.0329 | 3437 | `fp16-smollm2-1.7b.json` |
| Ouro-1.4B-Thinking (sequential) | stock_baseline | 5.247 | - | 1495 | `public-parallel-1.json` |
| Ouro-1.4B-Thinking (batched) | stock_baseline | 5.449 | - | 1495 | `public-parallel-1.json` |
| Ouro-1.4B-Thinking (sequential) | stock_baseline | 5.424 | - | 1819 | `public-parallel-4.json` |
| Ouro-1.4B-Thinking (batched) | stock_baseline | 15.358 | - | 1819 | `public-parallel-4.json` |
| Ouro-1.4B-Thinking (stock) | stock_baseline | 2.971 | 0.504 | 1791 | `public-single-int8.json` |
| Ouro-1.4B-Thinking (stock) | stock_baseline | 4.763 | 0.5651 | 1495 | `public-single-nf4.json` |
