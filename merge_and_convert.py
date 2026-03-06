"""Merge LoRA adapter into base model and convert to GGUF."""
import argparse
import gc
import os
import pathlib
import sys
import time


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def dir_size_gb(path):
    total = sum(f.stat().st_size for f in pathlib.Path(path).rglob("*") if f.is_file())
    return total / 1e9


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--adapter", required=True, help="Path to LoRA adapter")
    parser.add_argument("--base", default="Qwen/Qwen2.5-14B-Instruct")
    parser.add_argument("--output", default="merged_model")
    parser.add_argument("--quant", default="q5_k_m", help="GGUF quantization type")
    args = parser.parse_args()

    merged_dir = args.output
    gguf_f16 = f"{merged_dir}.f16.gguf"
    gguf_quant = f"{merged_dir}.{args.quant}.gguf"

    # Step 1: Merge LoRA into base (CPU only)
    log(f"Step 1/3: Merging adapter {args.adapter} into {args.base} (CPU)...")
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from peft import PeftModel

    log("  Loading base model to CPU (bf16)...")
    base_model = AutoModelForCausalLM.from_pretrained(
        args.base,
        torch_dtype=torch.bfloat16,
        device_map="cpu",
        trust_remote_code=True,
        low_cpu_mem_usage=True,
    )
    log("  Base loaded.")

    log("  Loading LoRA adapter...")
    model = PeftModel.from_pretrained(base_model, args.adapter)
    log("  Merging weights...")
    model = model.merge_and_unload()
    log("  Merge complete.")

    log(f"  Saving merged model to {merged_dir}/ ...")
    os.makedirs(merged_dir, exist_ok=True)
    model.save_pretrained(merged_dir, safe_serialization=True)

    tokenizer = AutoTokenizer.from_pretrained(args.base, trust_remote_code=True)
    tokenizer.save_pretrained(merged_dir)
    size = dir_size_gb(merged_dir)
    log(f"  Saved. Size: {size:.1f}GB")

    del model, base_model
    gc.collect()

    # Step 2: Convert to f16 GGUF
    log("Step 2/3: Converting to GGUF f16...")
    convert_script = os.path.expanduser("~/llama.cpp/convert_hf_to_gguf.py")
    ret = os.system(f"python3 {convert_script} {merged_dir} --outfile {gguf_f16} --outtype f16")
    if ret != 0:
        log("ERROR: f16 conversion failed!")
        sys.exit(1)
    f16_size = os.path.getsize(gguf_f16) / 1e9
    log(f"  f16 GGUF: {f16_size:.1f}GB")

    # Step 3: Quantize
    log(f"Step 3/3: Quantizing to {args.quant}...")
    llama_quantize = os.path.expanduser("~/llama.cpp/build/bin/llama-quantize")
    if not os.path.exists(llama_quantize):
        log("  llama-quantize not built. Trying convert script with quant type...")
        ret = os.system(f"python3 {convert_script} {merged_dir} --outfile {gguf_quant} --outtype {args.quant}")
        if ret != 0:
            log("  Direct quant not supported. Building llama-quantize...")
            os.system("cd ~/llama.cpp && cmake -B build -DGGML_CUDA=ON 2>&1 | tail -3 && cmake --build build --target llama-quantize -j$(nproc) 2>&1 | tail -5")
            if os.path.exists(llama_quantize):
                ret = os.system(f"{llama_quantize} {gguf_f16} {gguf_quant} {args.quant.upper()}")
            else:
                log("  Build failed. Keeping f16 GGUF as output.")
                gguf_quant = gguf_f16
    else:
        ret = os.system(f"{llama_quantize} {gguf_f16} {gguf_quant} {args.quant.upper()}")
        if ret != 0:
            log("ERROR: Quantization failed! Keeping f16.")
            gguf_quant = gguf_f16

    if os.path.exists(gguf_quant):
        final_size = os.path.getsize(gguf_quant) / 1e9
        log(f"Final GGUF: {gguf_quant} ({final_size:.1f}GB)")

    # Cleanup f16 if quant succeeded and is different
    if gguf_quant != gguf_f16 and os.path.exists(gguf_quant) and os.path.exists(gguf_f16):
        log("  Removing intermediate f16 GGUF to save space...")
        os.remove(gguf_f16)

    log("Done!")


if __name__ == "__main__":
    main()
