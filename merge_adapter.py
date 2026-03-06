"""Merge LoRA adapter weights into base model.

Loads Qwen2.5-14B-Instruct, applies the trained LoRA adapter,
merges weights, and saves the full merged model for GGUF conversion.

Usage:
    python merge_adapter.py
    python merge_adapter.py --adapter-path finetuned_models/regime_training/best
    python merge_adapter.py --output-dir finetuned_models/regime_training/merged
"""
import argparse
import gc
import os
import sys
import time

def main():
    parser = argparse.ArgumentParser(description="Merge LoRA adapter into base model")
    parser.add_argument("--adapter-path", default="finetuned_models/regime_training/best")
    parser.add_argument("--output-dir", default="finetuned_models/regime_training/merged")
    parser.add_argument("--base-model", default=None,
                        help="Override base model (default: read from adapter_config.json)")
    args = parser.parse_args()

    adapter_path = os.path.join(os.path.dirname(__file__), args.adapter_path)
    output_dir = os.path.join(os.path.dirname(__file__), args.output_dir)

    print(f"[1/5] Loading adapter config from {adapter_path}...")
    import json
    with open(os.path.join(adapter_path, "adapter_config.json")) as f:
        config = json.load(f)

    base_model_name = args.base_model or config["base_model_name_or_path"]
    print(f"  Base model: {base_model_name}")
    print(f"  LoRA r={config['r']}, alpha={config['lora_alpha']}")
    print(f"  Targets: {config['target_modules']}")

    print(f"\n[2/5] Loading base model (fp16, CPU)...")
    print("  This will download ~28GB if not cached. May take a while...")
    start = time.time()

    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    model = AutoModelForCausalLM.from_pretrained(
        base_model_name,
        torch_dtype=torch.float16,
        device_map="cpu",
        low_cpu_mem_usage=True,
        trust_remote_code=True,
    )
    elapsed = time.time() - start
    print(f"  Loaded in {elapsed:.0f}s")

    print(f"\n[3/5] Loading and applying LoRA adapter...")
    from peft import PeftModel

    model = PeftModel.from_pretrained(model, adapter_path)
    print(f"  Adapter loaded")

    print(f"\n[4/5] Merging weights...")
    start = time.time()
    model = model.merge_and_unload()
    gc.collect()
    elapsed = time.time() - start
    print(f"  Merged in {elapsed:.0f}s")

    print(f"\n[5/5] Saving merged model to {output_dir}...")
    os.makedirs(output_dir, exist_ok=True)
    start = time.time()
    model.save_pretrained(output_dir, safe_serialization=True)

    tokenizer = AutoTokenizer.from_pretrained(base_model_name, trust_remote_code=True)
    tokenizer.save_pretrained(output_dir)
    elapsed = time.time() - start
    print(f"  Saved in {elapsed:.0f}s")

    total_size = sum(
        os.path.getsize(os.path.join(output_dir, f))
        for f in os.listdir(output_dir)
        if f.endswith(('.safetensors', '.bin'))
    )
    print(f"\n{'='*50}")
    print(f"  MERGE COMPLETE")
    print(f"  Output: {output_dir}")
    print(f"  Model size: {total_size / 1e9:.1f} GB")
    print(f"{'='*50}")
    print(f"\nNext step: Convert to GGUF with llama.cpp:")
    print(f"  python llama.cpp/convert_hf_to_gguf.py {output_dir} --outtype f16")
    print(f"  ./llama.cpp/build/bin/llama-quantize model.gguf model-Q4_K_M.gguf Q4_K_M")


if __name__ == "__main__":
    main()
