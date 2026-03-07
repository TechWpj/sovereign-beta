#!/bin/bash
# Setup script for Lambda Labs A100 instance
# Run: bash setup_lambda.sh

set -e

echo "=== Sovereign Titan — Lambda Setup ==="

# 1. System info
echo "[INFO] GPU:"
nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader
echo "[INFO] CUDA:"
nvcc --version 2>/dev/null | tail -1 || echo "nvcc not found"
echo "[INFO] Python: $(python3 --version)"

# 2. Install flash-attn prebuilt wheel (avoids 30+ min compile)
echo ""
echo "[INSTALL] Installing flash-attn prebuilt wheel..."
pip install flash-attn --no-build-isolation 2>/dev/null || {
    echo "[INSTALL] Prebuilt wheel failed, trying with --no-cache-dir..."
    pip install flash-attn --no-build-isolation --no-cache-dir
}

# 3. Install training dependencies
echo ""
echo "[INSTALL] Installing training dependencies..."
pip install -q transformers accelerate peft bitsandbytes datasets sentencepiece

# 4. Verify
echo ""
echo "[VERIFY] Checking installations..."
python3 -c "
import torch
print(f'PyTorch {torch.__version__}, CUDA {torch.version.cuda}')
print(f'GPU: {torch.cuda.get_device_name(0)}')
print(f'VRAM: {torch.cuda.get_device_properties(0).total_memory / 1e9:.1f} GB')

try:
    import flash_attn
    print(f'Flash Attention: {flash_attn.__version__} ✓')
except ImportError:
    print('Flash Attention: NOT INSTALLED ✗')

import transformers, peft, bitsandbytes
print(f'transformers: {transformers.__version__} ✓')
print(f'peft: {peft.__version__} ✓')
print(f'bitsandbytes: {bitsandbytes.__version__} ✓')
"

echo ""
echo "=== Setup complete! ==="
echo ""
echo "Next steps:"
echo "  1. Build training data:  python3 build_training_data.py"
echo "  2. SFT training:         python3 train_lambda.py --epochs 8 --eval-steps 40"
echo "  3. DPO training:         python3 train_dpo.py --sft-adapter finetuned_models/regime_training/best"
echo "  4. Merge adapter:        python3 merge_adapter.py"
