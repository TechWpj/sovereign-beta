"""Merge LoRA adapters, convert to GGUF, and quantize to Q4_K_M."""
import os
import sys
import shutil
import subprocess

BASE_MODEL = "Qwen/Qwen2.5-3B-Instruct"
LORA_DIR = "./finetuned_model/checkpoint-epoch1"
MERGED_DIR = "./finetuned_model/merged"
GGUF_F16 = "./finetuned_model/model-f16.gguf"
GGUF_Q4 = "./finetuned_model/model.gguf"
CONVERT_SCRIPT = "C:/Users/treyd/OneDrive/Desktop/llama_cpp_convert/convert_hf_to_gguf.py"


def main():
    # Step 1: Merge LoRA into base model
    print("=== Step 1: Merging LoRA adapters ===")
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from peft import PeftModel
    import torch

    print("Loading base model...")
    base = AutoModelForCausalLM.from_pretrained(
        BASE_MODEL,
        torch_dtype=torch.float16,
        low_cpu_mem_usage=True,
        trust_remote_code=True,
    )

    print("Loading LoRA adapters...")
    model = PeftModel.from_pretrained(base, LORA_DIR)

    print("Merging...")
    model = model.merge_and_unload()

    print(f"Saving merged model to {MERGED_DIR}...")
    os.makedirs(MERGED_DIR, exist_ok=True)
    model.save_pretrained(MERGED_DIR)

    print("Saving tokenizer...")
    tok = AutoTokenizer.from_pretrained(BASE_MODEL)
    tok.save_pretrained(MERGED_DIR)

    # Free memory
    del model, base
    import gc
    gc.collect()
    print("Merge complete.\n")

    # Step 2: Convert to GGUF F16
    print("=== Step 2: Converting to GGUF (F16) ===")
    cmd = [
        sys.executable, CONVERT_SCRIPT,
        MERGED_DIR,
        "--outfile", GGUF_F16,
        "--outtype", "f16",
    ]
    print(f"Running: {' '.join(cmd)}")
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"STDERR: {result.stderr}")
        sys.exit(1)
    print(result.stdout[-500:] if len(result.stdout) > 500 else result.stdout)
    print(f"F16 GGUF created: {GGUF_F16}")
    print(f"Size: {os.path.getsize(GGUF_F16) / 1e9:.2f} GB\n")

    # Step 3: Quantize to Q4_K_M
    print("=== Step 3: Quantizing to Q4_K_M ===")
    from llama_cpp import llama_model_quantize, llama_model_quantize_params

    params = llama_model_quantize_params()
    # Q4_K_M = 15 in llama.cpp enum
    params.ftype = 15  # LLAMA_FTYPE_MOSTLY_Q4_K_M
    params.nthread = os.cpu_count() or 8

    # Remove old Q4 file if it exists
    if os.path.exists(GGUF_Q4):
        os.remove(GGUF_Q4)

    print(f"Quantizing {GGUF_F16} -> {GGUF_Q4} (Q4_K_M)...")
    ret = llama_model_quantize(
        GGUF_F16.encode("utf-8"),
        GGUF_Q4.encode("utf-8"),
        params,
    )
    if ret != 0:
        print(f"Quantization failed with code {ret}")
        sys.exit(1)

    print(f"Q4_K_M GGUF created: {GGUF_Q4}")
    print(f"Size: {os.path.getsize(GGUF_Q4) / 1e9:.2f} GB")

    # Cleanup F16 (large)
    if os.path.exists(GGUF_F16):
        os.remove(GGUF_F16)
        print(f"Removed F16 intermediate: {GGUF_F16}")

    print("\n=== Done! New model ready at", GGUF_Q4, "===")


if __name__ == "__main__":
    main()
