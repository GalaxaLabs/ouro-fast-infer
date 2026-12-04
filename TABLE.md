| display name | variant | tok/s | TTFT proxy (s) | peak VRAM (MiB) | run |
|---|---|---|---|---|---|
| _tags_: `[R&D-PROTOTYPE]` `canonical=false` `capability_claim=NONE` | | | | | |
| Ouro-1.4B-Thinking (stock) | stock_baseline | 4.024 | - | 3135 | `arch-ouro-1.4b-stock.json` |
| tako-si decode path (grammar, 4-way parallel branches) | tako_si_optimized | 33.401 | - | 3389 | `arch-ouro-1.4b-tako-si-batch4.json` |
| tako-si decode path (batch8) | tako_si_optimized | 66.833 | - | 3607 | `arch-ouro-1.4b-tako-si-batch8.json` |
| tako-si decode path (grammar-constrained) | tako_si_optimized | 8.64 | - | 3125 | `arch-ouro-1.4b-tako-si-grammar.json` |
| tako-si decode path (grammar + execution witness) | tako_si_optimized | 8.75 | - | 3125 | `arch-ouro-1.4b-tako-si-witness.json` |
| Ouro-1.4B-Thinking (stock) | stock_baseline | 8.696 | 645.2892 | 3125 | `arch-ouro-1.4b-tako-stock.json` |
| Qwen3-1.7B (stock) | stock_baseline | 14.563 | - | 4339 | `arch-qwen3-1.7b-stock.json` |
| tako-si decode path (grammar-constrained) | tako_si_optimized | 19.878 | - | 4337 | `arch-qwen3-1.7b-tako-si-grammar.json` |
| tako-si decode path (grammar + execution witness) | tako_si_optimized | 19.47 | - | 4337 | `arch-qwen3-1.7b-tako-si-witness.json` |
| Qwen3-1.7B (stock) | stock_baseline | 20.332 | 257.2994 | 4335 | `arch-qwen3-1.7b-tako-stock.json` |
| SmolLM2-1.7B-Instruct (stock) | stock_baseline | 22.786 | - | 3425 | `arch-smollm2-1.7b-stock.json` |
| tako-si decode path (grammar-constrained) | tako_si_optimized | 33.33 | - | 3389 | `arch-smollm2-1.7b-tako-si-grammar.json` |
| tako-si decode path (grammar + execution witness) | tako_si_optimized | 32.648 | - | 3389 | `arch-smollm2-1.7b-tako-si-witness.json` |
| SmolLM2-1.7B-Instruct (stock) | stock_baseline | 23.206 | 338.8137 | 3389 | `arch-smollm2-1.7b-tako-stock.json` |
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
