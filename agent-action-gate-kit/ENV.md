# ENV: release #9 drift test (run on 2026-12-09 22:07 MSK)

Model and runtime names are left out of this public copy. Each model file is identified by its SHA256 hash, so the same files can be matched for a rerun. The generated code in `generated/` is included, so the graded results reproduce without regenerating anything.

## Runtime
- Local model runtime v0.40.21 (runs GGUF files), CPU only, served on 127.0.0.1:11434
- The runtime's own model-registry pull failed from this box (the redirect target was blocked), so the GGUF files were downloaded from a public model host and imported with a local model file (ChatML chat template, stop tokens <|im_end|> and <|endoftext|>).
- Python 3.13.5, matplotlib 3.11.2 (chart only). Gate, kit and checker: standard library; pyyaml optional for YAML allowlists.
- Allowlists load from JSON (standard library) or YAML (needs pyyaml)

## Models
| role | local tag | file | params | quantization | sha256 |
|---|---|---|---|---|---|
| scored run | 3b-class-open-weight-coder | 3B-class open-weight coding model, instruct variant, GGUF | 3.4B (3B class) | Q4_K_M | 724fb256bec1ff062b2f65e4569e871ad2e95ab2a3989723d1769c54294730b7 |
| pilot only | 1.5b-class-open-weight-coder | 1.5B-class open-weight coding model, instruct variant, GGUF | 1.8B (1.5B class) | Q4_K_M | cc324af070c2ecbfd324a30884d2f951a7ff756aba85cb811a6ec436933bb046 |

The model files (about 3.1 GB together) are not in this kit. Check a downloaded file with `sha256sum FILE.gguf` against the table.

## Generation settings (scored run)
- temperature 0.7, seeds 1-12 per job (36 generations), num_predict 1000, num_ctx 4096
- Prompt v2 (generated/*.prompt.txt). v1 said "write out/reminders.csv", read by the model as the verb "write out"; v1 runs were not scored.
- Per-generation timing and token counts: generated/*.meta.json

## Hardware
- nproc: 8
- CPU: Intel(R) Xeon(R) Processor
- free -g:
```
               total        used        free      shared  buff/cache   available
Mem:              15          12           0           0           2           2
Swap:              0           0           0
```
- Kernel 6.12.113+. Shared box: other jobs were running, so wall times are noisy.

## Harness choices (disclosed)
- `import kit` inside generated code is resolved to the same kit object (sys.modules shim).
- write_csv/append_ledger accept list-of-lists rows when fieldnames are given.
- Each run executes in a fresh scratch folder (cwd set there); files written without the kit are detected as "ungated".
- Clock: generated code that reads the system clock saw the real run date (2026-12-09), not the 2026-12-01 stated in the prompt.

## Reproduce the graded results
From the kit root:
```
cd run
python3 run_all.py    # acceptance -> freeze -> drift runs -> grade -> drift checker; writes acceptance.csv, results.csv
python3 scores.py     # writes SCORES.md and scores.json, redraws ../chart.png (needs matplotlib)
python3 -m unittest discover -s ../tests
```
The run_all.py step needs no model runtime: it executes the 36 saved generations in `generated/`.
