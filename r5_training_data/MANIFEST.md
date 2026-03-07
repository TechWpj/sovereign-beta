# R5 Training Data — Sovereign Titan 14B Fine-Tuning

## Overview

All SFT + DPO training examples organized by regime category for fine-tuning
Qwen2.5-14B-Instruct. Targets from `pipeline/training_regime.txt`.

## Example Counts

| Category | Parsed | Files | Target | Status |
|----------|--------|-------|--------|--------|
| Tool Calling (Happy Path) | 1,221 | 53 | 1,500 | 81% — need ~279 more |
| Error Recovery (Unhappy Path) | 500 | 26 | 1,500 | 33% — need ~1,000 more |
| Complex Reasoning | 420 | 13 | 1,000 | 42% — need ~580 more |
| Refusal & Safety | 200 | 11 | 500 | 40% — need ~300 more |
| Proactive Background | 220 | 11 | 500 | 44% — need ~280 more |
| **SFT SUBTOTAL** | **2,561** | **114** | **5,000** | **51%** |
| Personality/Conversation (r4) | 105 | 2 | — | bonus |
| Consciousness (r4) | 81 | 1 | — | bonus |
| Framework (r4) | 40 | 1 | — | bonus |
| V3 Legacy (round3 + extra) | 300 | 2 | — | needs ChatML conversion |
| **SFT + BONUS** | **3,087** | **120** | — | — |
| DPO Preference Pairs | 471 | 1 | 3,000 | 16% — need ~2,529 more |
| **GRAND TOTAL** | **3,558** | **121** | — | — |

## Folder Structure

```
r5_training_data/
  tool_calling/           # 49 r5_tool_calling_*.py + 4 r4 (app_launch, tool_coverage, multiturn, api_search)
  error_recovery/         # 25 r5_error_recovery_*.py + 1 r4_error_recovery.py
  reasoning/              # 11 r5_reasoning_*.py + r4_reasoning.py + r4_coding.py
  refusal_safety/         # 10 r5_refusal_safety_*.py + r4_security_advanced.py
  proactive/              # 11 r5_proactive_*.py
  personality_conversation/ # r4_personality.py + r4_conversation.py
  consciousness/          # r4_consciousness.py
  framework/              # r4_framework.py
  dpo/                    # r4_dpo.py
  v3_legacy/              # round3_training_examples.py + extra_training_examples.py
  pipeline/               # Build scripts, training scripts, regime document
  MANIFEST.md             # This file
```

## Data Sources

| Source | Format | Examples | Notes |
|--------|--------|----------|-------|
| r5_*.py (Round 5) | ChatML (`<\|im_start\|>`) | ~2,521 | Written for R5 regime |
| r4_*.py (Round 4) | ChatML / Custom | ~566 | Some use custom system prompts |
| round3_training_examples.py (V3) | Old format (`User: "..."`) | 100 | Needs conversion to ChatML |
| extra_training_examples.py (V2) | Old format (`User: "..."`) | 200 | Needs conversion to ChatML |

## Known Issues

2 files have Python parse errors (escaped single quotes inside single-quoted strings):
- `error_recovery/r5_error_recovery_08.py` — line 220
- `error_recovery/r5_error_recovery_16.py` — line 289

These 2 files contain ~40 examples that won't load until fixed. The fix is converting
the problematic `'ACTION_INPUT: ...'` lines from single-quoted to double-quoted strings.

## Pipeline Scripts

| Script | Purpose |
|--------|---------|
| `build_training_data.py` | Aggregates all examples into JSONL (SFT + DPO) |
| `train_specialist.py` | SFT LoRA training (CUDA, Lambda Labs) |
| `train_dpo.py` | DPO preference training |
| `train_lambda.py` | Lambda Labs cloud training wrapper |
| `train_lora.py` | LoRA training utilities |
| `train_with_diagnostics.py` | Training with diagnostic logging |
| `parse_training_regime.py` | Parse regime doc into training config |
| `parse_new_regime.py` | Updated regime parser |
| `run_training.sh` | Shell script for full training run |
| `training_regime.txt` | Master training regime document (targets, hyperparams) |

## Training Flow

```
1. build_training_data.py  →  JSONL files
2. train_specialist.py --role combined  →  SFT adapter
3. train_dpo.py --sft-adapter ./sft/best  →  DPO adapter
4. Merge + GGUF Q8_0 conversion  →  sovereign-titan-v5.q8_0.gguf
```

## Regime Targets (from training_regime.txt)

- Base model: Qwen/Qwen2.5-14B-Instruct
- SFT: 5,000 examples, 2-3 epochs, lr=2e-5, LoRA r=64 alpha=128
- DPO: 2,500-3,500 pairs, 1 epoch, lr=5e-7, beta=0.1
- pad_token: `<|image_pad|>` (ID 151655)
- Platform: Lambda Labs NVIDIA A100/H100
