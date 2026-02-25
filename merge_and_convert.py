"""Merge LoRA adapters, convert to GGUF, and quantize to Q4_K_M.

Usage:
    python merge_and_convert.py --role tool_calling
    python merge_and_convert.py --role reasoning
    python merge_and_convert.py --role coding
    python merge_and_convert.py --role all
"""
import argparse
import gc
import os
import subprocess
import sys

MODEL_CONFIGS = {
    "tool_calling": {
        "base": "Qwen/Qwen2.5-3B-Instruct",
        "dir": "./finetuned_models/tool_calling",
    },
    "reasoning": {
        "base": "microsoft/Phi-4-mini-instruct",
        "dir": "./finetuned_models/reasoning",
    },
    "coding": {
        "base": "deepseek-ai/deepseek-coder-1.3b-instruct",
        "dir": "./finetuned_models/coding",
    },
}

CONVERT_SCRIPT = "C:/Users/treyd/OneDrive/Desktop/llama_cpp_convert/convert_hf_to_gguf.py"


def merge_and_convert(role: str) -> None:
    """Merge LoRA, convert to GGUF, quantize for a single role."""
    cfg = MODEL_CONFIGS[role]
    base_model = cfg["base"]
    lora_dir = cfg["dir"]

    # Find the best checkpoint (prefer "best", then latest epoch, then root)
    best_ckpt = os.path.join(lora_dir, "best")
    if os.path.exists(best_ckpt) and os.path.exists(os.path.join(best_ckpt, "adapter_config.json")):
        ckpt_dir = best_ckpt
    else:
        # Find latest epoch checkpoint
        epoch_dirs = sorted(
            [d for d in os.listdir(lora_dir)
             if d.startswith("checkpoint-epoch") and os.path.isdir(os.path.join(lora_dir, d))],
        )
        if epoch_dirs:
            ckpt_dir = os.path.join(lora_dir, epoch_dirs[-1])
        else:
            ckpt_dir = lora_dir

    merged_dir = os.path.join(lora_dir, "merged")
    gguf_f16 = os.path.join(lora_dir, "model-f16.gguf")
    gguf_q4 = os.path.join(lora_dir, "model.gguf")

    print(f"\n{'='*60}")
    print(f"Merge & Convert: {role}")
    print(f"  Base model: {base_model}")
    print(f"  LoRA checkpoint: {ckpt_dir}")
    print(f"  Output GGUF: {gguf_q4}")
    print(f"{'='*60}")

    # Step 1: Merge LoRA into base model (manual merge — PEFT 0.18+ has
    # a bug where from_pretrained silently fails to load adapter weights)
    print("\n=== Step 1: Merging LoRA adapters ===")
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from safetensors.torch import load_file
    import torch
    import json

    # Load adapter config for scaling factor
    adapter_cfg_path = os.path.join(ckpt_dir, "adapter_config.json")
    with open(adapter_cfg_path, encoding="utf-8") as f:
        adapter_cfg = json.load(f)
    lora_alpha = adapter_cfg["lora_alpha"]
    lora_r = adapter_cfg["r"]
    scaling = lora_alpha / lora_r
    print(f"  LoRA r={lora_r}, alpha={lora_alpha}, scaling={scaling}")

    print(f"Loading base model: {base_model}...")
    model = AutoModelForCausalLM.from_pretrained(
        base_model,
        torch_dtype=torch.float16,
        low_cpu_mem_usage=True,
        trust_remote_code=True,
    )

    # Load LoRA weights directly from safetensors
    adapter_path = os.path.join(ckpt_dir, "adapter_model.safetensors")
    print(f"Loading LoRA weights from {adapter_path}...")
    lora_state = load_file(adapter_path)

    # Manually merge: W = W + scaling * B @ A
    base_state = model.state_dict()
    merged_count = 0
    for key in list(lora_state.keys()):
        if "lora_A" not in key:
            continue
        b_key = key.replace("lora_A", "lora_B")
        if b_key not in lora_state:
            print(f"  WARNING: no lora_B for {key}")
            continue
        base_key = key.replace("base_model.model.", "").replace(
            ".lora_A.default.weight", ".weight"
        )
        if base_key not in base_state:
            print(f"  WARNING: no base key {base_key}")
            continue
        A = lora_state[key].float()
        B = lora_state[b_key].float()
        base_state[base_key] = (base_state[base_key].float() + (B @ A) * scaling).half()
        merged_count += 1

    print(f"  Merged {merged_count} LoRA weight pairs")
    model.load_state_dict(base_state)

    print(f"Saving merged model to {merged_dir}...")
    os.makedirs(merged_dir, exist_ok=True)
    model.save_pretrained(merged_dir)

    print("Saving tokenizer...")
    tok = AutoTokenizer.from_pretrained(base_model, trust_remote_code=True)
    tok.save_pretrained(merged_dir)

    del model, base_state, lora_state
    gc.collect()
    print("Merge complete.\n")

    # Step 2: Convert to GGUF F16
    print("=== Step 2: Converting to GGUF (F16) ===")
    cmd = [
        sys.executable, CONVERT_SCRIPT,
        merged_dir,
        "--outfile", gguf_f16,
        "--outtype", "f16",
    ]
    print(f"Running: {' '.join(cmd)}")
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"STDERR: {result.stderr}")
        print(f"STDOUT: {result.stdout[-500:] if len(result.stdout) > 500 else result.stdout}")
        print(f"WARNING: GGUF conversion failed for {role}. Skipping quantization.")
        return
    print(result.stdout[-500:] if len(result.stdout) > 500 else result.stdout)
    print(f"F16 GGUF created: {gguf_f16}")
    print(f"Size: {os.path.getsize(gguf_f16) / 1e9:.2f} GB\n")

    # Step 3: Quantize (Q8_0 for small models, Q4_K_M for larger)
    # Small models (<2B params) lose too much quality at Q4_K_M
    quant_type = "Q8_0" if role == "coding" else "Q4_K_M"
    quant_ftype = 7 if role == "coding" else 15  # 7=Q8_0, 15=Q4_K_M
    print(f"=== Step 3: Quantizing to {quant_type} ===")
    try:
        from llama_cpp import llama_model_quantize, llama_model_quantize_params

        params = llama_model_quantize_params()
        params.ftype = quant_ftype
        params.nthread = os.cpu_count() or 8

        if os.path.exists(gguf_q4):
            os.remove(gguf_q4)

        print(f"Quantizing {gguf_f16} -> {gguf_q4} ({quant_type})...")
        ret = llama_model_quantize(
            gguf_f16.encode("utf-8"),
            gguf_q4.encode("utf-8"),
            params,
        )
        if ret != 0:
            print(f"Quantization failed with code {ret}")
            return

        print(f"{quant_type} GGUF created: {gguf_q4}")
        print(f"Size: {os.path.getsize(gguf_q4) / 1e9:.2f} GB")

        # Cleanup F16
        if os.path.exists(gguf_f16):
            os.remove(gguf_f16)
            print(f"Removed F16 intermediate: {gguf_f16}")
    except (ImportError, RuntimeError, OSError) as e:
        print(f"llama_cpp quantization unavailable ({e.__class__.__name__})")
        # Use F16 GGUF directly as model.gguf
        if os.path.exists(gguf_f16):
            import shutil
            shutil.move(gguf_f16, gguf_q4)
            print(f"Using F16 GGUF as model: {gguf_q4}")
            print(f"Size: {os.path.getsize(gguf_q4) / 1e9:.2f} GB")
        else:
            print(f"WARNING: No GGUF available for {role}")

    print(f"\n=== Done! {role} model ready at {gguf_q4} ===")


def main():
    parser = argparse.ArgumentParser(
        description="Merge LoRA adapters, convert to GGUF, quantize",
    )
    parser.add_argument(
        "--role",
        choices=["tool_calling", "reasoning", "coding", "all"],
        default="tool_calling",
        help="Which model to merge and convert",
    )
    args = parser.parse_args()

    if args.role == "all":
        for role in ["coding", "tool_calling", "reasoning"]:
            merge_and_convert(role)
    else:
        merge_and_convert(args.role)


if __name__ == "__main__":
    main()
