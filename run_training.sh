#!/bin/bash
# Full Sovereign Titan training pipeline for Lambda Labs
# Usage: bash run_training.sh
#
# Runs: setup -> build data -> SFT -> DPO -> merge
set -e

echo "=============================================="
echo "  Sovereign Titan — Full Training Pipeline"
echo "=============================================="
echo ""

# 1. Setup (install deps, verify GPU)
echo "[1/5] Running setup..."
bash setup_lambda.sh

# 2. Build training data from r4_*.py modules
echo ""
echo "[2/5] Building training data..."
python3 build_training_data.py
echo "  Data built."

# 3. SFT training (QLoRA 4-bit on combined 757 examples)
echo ""
echo "[3/5] Running SFT training..."
python3 train_lambda.py \
    --data training_data/r4_sft_combined.jsonl \
    --output-dir finetuned_models/sft \
    --epochs 8 \
    --lr 2e-4 \
    --max-length 1024 \
    --lora-r 32 \
    --lora-alpha 64 \
    --batch-size 4 \
    --grad-accum 4 \
    --eval-steps 40

echo "  SFT complete. Best adapter: finetuned_models/sft/best/"

# 4. DPO training (builds on SFT adapter, 471 preference pairs)
echo ""
echo "[4/5] Running DPO training..."
python3 train_dpo.py \
    --sft-adapter finetuned_models/sft/best \
    --data training_data/r4_dpo.jsonl \
    --beta 0.1 \
    --epochs 3 \
    --lr 5e-5 \
    --max-length 1024 \
    --grad-accum 4

echo "  DPO complete. Best adapter: finetuned_models/dpo/best/"

# 5. Merge final adapter
echo ""
echo "[5/5] Merging adapter into base model..."
python3 merge_adapter.py \
    --adapter-path finetuned_models/dpo/best \
    --output-dir finetuned_models/merged
echo "  Merge complete."

echo ""
echo "=============================================="
echo "  Training Pipeline Complete!"
echo "=============================================="
echo ""
echo "Outputs:"
echo "  SFT adapter:    finetuned_models/sft/best/"
echo "  DPO adapter:    finetuned_models/dpo/best/"
echo "  Merged model:   finetuned_models/merged/"
echo "  SFT report:     finetuned_models/sft/training_report.json"
echo "  DPO log:        train_dpo_log.txt"
echo ""
echo "Next: convert merged model to GGUF for local inference"
