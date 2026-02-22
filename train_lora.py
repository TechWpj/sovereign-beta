"""Standalone LoRA fine-tuning script for Qwen2.5-3B on DirectML GPU.

Usage:
    python train_lora.py

Progress is logged to stdout and to train_log.txt.
Qwen2.5-3B on RX 7900 XT should complete in ~1-2 hours.
"""
import gc
import json
import os
import sys
import time

os.environ["PYTHONUNBUFFERED"] = "1"

LOG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "train_log.txt")


def log(msg):
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    with open(LOG_FILE, "a") as f:
        f.write(line + "\n")


def main():
    log("=== LoRA Fine-Tuning: Qwen2.5-3B-Instruct on DirectML GPU ===")
    start = time.time()

    import torch
    import torch_directml
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from peft import LoraConfig, get_peft_model

    # Config
    BASE_MODEL = "Qwen/Qwen2.5-3B-Instruct"
    DATA_PATH = "./training_data/tool_calling.jsonl"
    OUTPUT_DIR = "./finetuned_model"
    EPOCHS = 1
    MAX_LENGTH = 1024
    LR = 2e-4
    WARMUP = 50
    GRAD_ACCUM = 4
    LORA_R = 16
    LORA_ALPHA = 32
    TARGET_MODULES = ["q_proj", "v_proj", "k_proj", "o_proj",
                      "gate_proj", "up_proj", "down_proj"]

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # Device
    dml = torch_directml.device()
    log(f"GPU: {torch_directml.device_name(0)}")

    # Load dataset
    log(f"Loading dataset: {DATA_PATH}")
    examples = []
    with open(DATA_PATH, "r") as f:
        for line in f:
            ex = json.loads(line.strip())
            if "text" in ex:
                examples.append(ex["text"])
            elif "messages" in ex:
                text = ""
                for msg in ex["messages"]:
                    text += f"<|im_start|>{msg['role']}\n{msg['content']}<|im_end|>\n"
                examples.append(text)
    log(f"Loaded {len(examples)} examples")

    # Load tokenizer
    log("Loading tokenizer...")
    tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    # Tokenize
    log(f"Tokenizing (max_length={MAX_LENGTH})...")
    tokenized = []
    for text in examples:
        enc = tokenizer(text, truncation=True, max_length=MAX_LENGTH,
                        padding=False, return_tensors="pt")
        tokenized.append(enc)
    log(f"Tokenized {len(tokenized)} examples")

    # Load model
    log(f"Loading {BASE_MODEL} (~6GB in fp16)...")
    model = AutoModelForCausalLM.from_pretrained(
        BASE_MODEL,
        torch_dtype=torch.float16,
        low_cpu_mem_usage=True,
        trust_remote_code=True
    )
    log("Model loaded on CPU")

    # Apply LoRA
    log(f"Applying LoRA (r={LORA_R}, targets={TARGET_MODULES})...")
    lora_config = LoraConfig(
        r=LORA_R,
        lora_alpha=LORA_ALPHA,
        target_modules=TARGET_MODULES,
        lora_dropout=0.05,
        bias="none",
        task_type="CAUSAL_LM"
    )
    model = get_peft_model(model, lora_config)
    model.print_trainable_parameters()
    log("LoRA applied")

    # Enable gradient checkpointing + input grads for LoRA
    model.enable_input_require_grads()
    model.gradient_checkpointing_enable()

    # Move to GPU
    log("Moving model to GPU...")
    model = model.to(dml)
    log("Model on GPU")

    # Training
    model.train()

    # Optimizer on CPU (offloaded) to save VRAM
    trainable_params = [p for p in model.parameters() if p.requires_grad]
    cpu_params = [p.data.float().cpu().requires_grad_(True) for p in trainable_params]
    optimizer = torch.optim.AdamW(cpu_params, lr=LR)
    log(f"Optimizer on CPU ({len(trainable_params)} param groups)")

    total_steps = len(tokenized) * EPOCHS
    global_step = 0
    total_loss = 0.0

    log(f"Training: {EPOCHS} epochs, {len(tokenized)} examples, "
        f"{total_steps} steps, grad_accum={GRAD_ACCUM}")

    for epoch in range(EPOCHS):
        epoch_loss = 0.0
        epoch_start = time.time()

        for i, enc in enumerate(tokenized):
            step_start = time.time()
            global_step += 1

            # Warmup LR
            if global_step < WARMUP:
                lr = LR * (global_step / max(WARMUP, 1))
            else:
                lr = LR
            for pg in optimizer.param_groups:
                pg['lr'] = lr

            input_ids = enc["input_ids"].to(dml)
            attention_mask = enc["attention_mask"].to(dml)
            labels = input_ids.clone()

            outputs = model(
                input_ids=input_ids,
                attention_mask=attention_mask,
                labels=labels
            )
            loss = outputs.loss / GRAD_ACCUM
            loss.backward()

            step_loss = outputs.loss.item()
            epoch_loss += step_loss
            total_loss += step_loss

            del outputs, loss, input_ids, attention_mask, labels

            if (i + 1) % GRAD_ACCUM == 0 or (i + 1) == len(tokenized):
                # Copy grads GPU -> CPU, optimizer step, copy weights back
                for gpu_p, cpu_p in zip(trainable_params, cpu_params):
                    if gpu_p.grad is not None:
                        cpu_p.grad = gpu_p.grad.float().cpu()
                        gpu_p.grad = None
                optimizer.step()
                optimizer.zero_grad()
                for gpu_p, cpu_p in zip(trainable_params, cpu_params):
                    gpu_p.data.copy_(cpu_p.data.half().to(dml))
                gc.collect()

            step_time = time.time() - step_start
            if global_step <= 5 or global_step % 10 == 0:
                avg = total_loss / global_step
                eta_min = step_time * (total_steps - global_step) / 60
                log(f"  Step {global_step}/{total_steps} | "
                    f"Loss: {step_loss:.4f} | Avg: {avg:.4f} | "
                    f"LR: {lr:.2e} | {step_time:.1f}s/step | "
                    f"ETA: {eta_min:.0f} min")

            # Save checkpoint at end of each epoch (move to CPU to avoid TDR)
            pass

        avg_epoch = epoch_loss / len(tokenized)
        epoch_time = (time.time() - epoch_start) / 60
        log(f"Epoch {epoch+1}/{EPOCHS} complete | "
            f"Avg loss: {avg_epoch:.4f} | Time: {epoch_time:.1f} min")

        # Save checkpoint after each epoch — move to CPU first to avoid GPU TDR
        try:
            ckpt_dir = os.path.join(OUTPUT_DIR, f"checkpoint-epoch{epoch+1}")
            log(f"  Saving checkpoint (moving to CPU)...")
            model = model.cpu()
            model.save_pretrained(ckpt_dir)
            model = model.to(dml)
            log(f"  Checkpoint saved: {ckpt_dir}")
        except Exception as e:
            log(f"  Checkpoint save failed: {e}")
            model = model.to(dml)

    # Save final model
    log("Saving final model...")
    model.save_pretrained(OUTPUT_DIR)
    tokenizer.save_pretrained(OUTPUT_DIR)

    total_time = (time.time() - start) / 60
    log(f"=== Training complete! Total time: {total_time:.1f} min ===")
    log(f"Model saved to: {OUTPUT_DIR}")
    log("Next steps: merge LoRA adapters, convert to GGUF, validate")


if __name__ == "__main__":
    main()
