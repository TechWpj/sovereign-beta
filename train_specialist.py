"""Unified LoRA fine-tuning script for Sovereign Titan.

Trains a single Qwen2.5-14B-Instruct model on SFT data using LoRA adapters.
Targets Lambda Labs NVIDIA A100/H100 GPUs with CUDA.

Usage:
    python build_training_data.py                      # build JSONL first
    python train_specialist.py --role tool_calling      # single role
    python train_specialist.py --role combined          # all roles merged
    python train_specialist.py --role combined --dry-run

Data source:
    training_data/r4_sft_{role}.jsonl   (role-specific)
    training_data/r4_sft_combined.jsonl (combined)
"""
import argparse
import gc
import json
import math
import os
import random
import sys
import time

os.environ["PYTHONUNBUFFERED"] = "1"

LOG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "train_log.txt")


# ======================================================================
# Logging
# ======================================================================

def log(msg: str) -> None:
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    with open(LOG_FILE, "a") as f:
        f.write(line + "\n")


# ======================================================================
# Learning-rate schedules
# ======================================================================

def warmup_constant_lr(step: int, total_steps: int, warmup_steps: int,
                       base_lr: float) -> float:
    """Linear warmup then constant LR."""
    if step < warmup_steps:
        return base_lr * (step / max(warmup_steps, 1))
    return base_lr


def cosine_lr(step: int, total_steps: int, warmup_steps: int,
              base_lr: float) -> float:
    """Cosine annealing with linear warmup. Decays to 10% of base_lr."""
    if step < warmup_steps:
        return base_lr * (step / max(warmup_steps, 1))
    progress = (step - warmup_steps) / max(total_steps - warmup_steps, 1)
    min_lr = base_lr * 0.1
    return min_lr + (base_lr - min_lr) * 0.5 * (1 + math.cos(math.pi * progress))


# ======================================================================
# Data loading & formatting
# ======================================================================

def load_and_format(data_path: str, format_type: str) -> list[str]:
    """Load JSONL and format each example into a text string."""
    from sovereign_titan.finetuning.formatter import DatasetFormatter

    examples: list[str] = []
    with open(data_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            ex = json.loads(line)
            if "text" in ex:
                examples.append(ex["text"])
            elif "messages" in ex:
                text = DatasetFormatter.format_conversation(
                    ex["messages"], format_type=format_type,
                )
                examples.append(text)
    return examples


# ======================================================================
# LoRA target module auto-detection
# ======================================================================

def detect_lora_targets(model, preferred: list[str]) -> list[str]:
    """Auto-detect which of the preferred module names exist in the model."""
    import torch

    all_names = {name for name, _ in model.named_modules()}

    found = []
    for target in preferred:
        if any(target in name for name in all_names):
            found.append(target)

    if found:
        return found

    # Fallback: find all Linear layers with "proj" in the name
    fallback = set()
    for name, module in model.named_modules():
        if isinstance(module, torch.nn.Linear) and "proj" in name:
            leaf = name.split(".")[-1]
            fallback.add(leaf)

    if fallback:
        log(f"  Auto-detected LoRA targets: {sorted(fallback)}")
        return sorted(fallback)

    log("  WARNING: Could not detect LoRA targets, using q_proj/v_proj")
    return ["q_proj", "v_proj"]


# ======================================================================
# Validation loss computation
# ======================================================================

def compute_val_loss(model, val_tokenized: list, device) -> float:
    """Compute average loss on the validation set."""
    import torch

    total_loss = 0.0
    count = 0
    model.eval()
    with torch.no_grad():
        for enc in val_tokenized:
            input_ids = enc["input_ids"].to(device)
            attention_mask = enc["attention_mask"].to(device)
            labels = input_ids.clone()
            outputs = model(
                input_ids=input_ids,
                attention_mask=attention_mask,
                labels=labels,
            )
            total_loss += outputs.loss.item()
            count += 1
            del outputs, input_ids, attention_mask, labels
    model.train()
    return total_loss / max(count, 1)


# ======================================================================
# Main training function
# ======================================================================

def train_role(role: str, dry_run: bool = False) -> None:
    """Train on a single role's data (or combined)."""
    from sovereign_titan.finetuning.config import FineTuningConfig

    config = FineTuningConfig.for_role(role)
    log(f"\n{'='*60}")
    log(f"Training: {role} ({config.base_model})")
    log(f"{'='*60}")
    log(f"Config: {json.dumps(config.to_dict(), indent=2)}")

    start_time = time.time()

    # ------------------------------------------------------------------
    # Step 1: Load data from r4 JSONL
    # ------------------------------------------------------------------
    data_path = os.path.join("training_data", f"r4_sft_{role}.jsonl")
    if not os.path.exists(data_path):
        log(f"ERROR: {data_path} not found. Run build_training_data.py first.")
        sys.exit(1)

    log(f"Loading data from {data_path} (format={config.format_type})...")
    train_texts = load_and_format(data_path, config.format_type)
    log(f"  Total examples: {len(train_texts)}")

    # Train/val split
    random.seed(42)
    random.shuffle(train_texts)
    n_val = max(1, int(len(train_texts) * config.val_ratio))
    val_texts = train_texts[:n_val]
    train_texts = train_texts[n_val:]
    log(f"  Train: {len(train_texts)}, Val: {len(val_texts)}")

    if dry_run:
        log("DRY RUN -- data pipeline validated!")
        log(f"  Sample text (200 chars): {train_texts[0][:200]}...")
        return

    # ------------------------------------------------------------------
    # Step 2: Initialize model and tokenizer (CUDA)
    # ------------------------------------------------------------------
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from peft import LoraConfig, get_peft_model

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    if device.type == "cuda":
        log(f"GPU: {torch.cuda.get_device_name(0)} "
            f"({torch.cuda.get_device_properties(0).total_memory / 1024**3:.0f}GB)")
    else:
        log("WARNING: No CUDA GPU detected, training on CPU (very slow)")

    log(f"Loading tokenizer: {config.base_model}")
    tokenizer = AutoTokenizer.from_pretrained(
        config.base_model, trust_remote_code=True,
    )
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    # Tokenize
    log(f"Tokenizing (max_length={config.max_length})...")
    train_tokenized = []
    for text in train_texts:
        enc = tokenizer(
            text, truncation=True, max_length=config.max_length,
            padding=False, return_tensors="pt",
        )
        train_tokenized.append(enc)

    val_tokenized = []
    for text in val_texts:
        enc = tokenizer(
            text, truncation=True, max_length=config.max_length,
            padding=False, return_tensors="pt",
        )
        val_tokenized.append(enc)

    log(f"  Tokenized: {len(train_tokenized)} train, {len(val_tokenized)} val")

    # Load model in bf16 for CUDA
    log(f"Loading model: {config.base_model}...")
    model = AutoModelForCausalLM.from_pretrained(
        config.base_model,
        torch_dtype=torch.bfloat16,
        low_cpu_mem_usage=True,
        trust_remote_code=True,
    )
    log("Model loaded on CPU")

    # Auto-detect and apply LoRA
    actual_targets = detect_lora_targets(model, config.target_modules)
    log(f"Applying LoRA (r={config.lora_r}, alpha={config.lora_alpha}, "
        f"dropout={config.lora_dropout}, targets={actual_targets})...")

    lora_config = LoraConfig(
        r=config.lora_r,
        lora_alpha=config.lora_alpha,
        target_modules=actual_targets,
        lora_dropout=config.lora_dropout,
        bias="none",
        task_type="CAUSAL_LM",
    )
    model = get_peft_model(model, lora_config)
    model.print_trainable_parameters()

    # Enable gradient checkpointing to save VRAM
    model.enable_input_require_grads()
    model.gradient_checkpointing_enable()

    # Move to GPU
    log("Moving model to GPU...")
    model = model.to(device)
    log(f"Model on GPU ({torch.cuda.memory_allocated() / 1024**3:.1f}GB allocated)" if device.type == "cuda" else "Model on CPU")

    # ------------------------------------------------------------------
    # Step 3: Training loop
    # ------------------------------------------------------------------
    model.train()
    os.makedirs(config.output_dir, exist_ok=True)

    optimizer = torch.optim.AdamW(
        [p for p in model.parameters() if p.requires_grad],
        lr=config.learning_rate,
        weight_decay=config.weight_decay,
    )
    trainable_count = sum(1 for p in model.parameters() if p.requires_grad)
    log(f"Optimizer ready ({trainable_count} param groups)")

    lr_fn = warmup_constant_lr if config.lr_scheduler == "constant" else cosine_lr
    grad_accum = config.gradient_accumulation_steps
    total_steps = len(train_tokenized) * config.epochs
    eval_interval = config.eval_steps
    patience = config.early_stopping_patience
    best_val_loss = float("inf")
    patience_counter = 0
    best_epoch = -1
    global_step = 0
    total_loss = 0.0

    log(f"Training: {config.epochs} epochs, {len(train_tokenized)} examples/epoch, "
        f"grad_accum={grad_accum}, eval_steps={eval_interval}, "
        f"patience={patience}, lr_schedule={config.lr_scheduler}")

    for epoch in range(config.epochs):
        epoch_loss = 0.0
        epoch_start = time.time()

        # Shuffle train set each epoch
        indices = list(range(len(train_tokenized)))
        random.shuffle(indices)

        for step_idx, i in enumerate(indices):
            enc = train_tokenized[i]
            global_step += 1

            # Update LR
            lr = lr_fn(global_step, total_steps, config.warmup_steps,
                        config.learning_rate)
            for pg in optimizer.param_groups:
                pg["lr"] = lr

            input_ids = enc["input_ids"].to(device)
            attention_mask = enc["attention_mask"].to(device)
            labels = input_ids.clone()

            outputs = model(
                input_ids=input_ids,
                attention_mask=attention_mask,
                labels=labels,
            )
            loss = outputs.loss / grad_accum
            loss.backward()

            step_loss = outputs.loss.item()
            epoch_loss += step_loss
            total_loss += step_loss

            del outputs, loss, input_ids, attention_mask, labels

            # Gradient accumulation step
            if (step_idx + 1) % grad_accum == 0 or (step_idx + 1) == len(indices):
                grad_norm = torch.nn.utils.clip_grad_norm_(
                    [p for p in model.parameters() if p.requires_grad],
                    max_norm=1.0,
                ).item()

                optimizer.step()
                optimizer.zero_grad()

                if global_step <= 5 or global_step % 20 == 0:
                    log(f"  [grad_norm={grad_norm:.4f}]")

            # Logging
            if global_step <= 5 or global_step % 10 == 0:
                avg = total_loss / global_step
                log(f"  Step {global_step}/{total_steps} | "
                    f"Loss: {step_loss:.4f} | Avg: {avg:.4f} | "
                    f"LR: {lr:.2e}")

            # Validation + early stopping
            if global_step % eval_interval == 0 and val_tokenized:
                val_loss = compute_val_loss(model, val_tokenized, device)
                log(f"  ** Val loss @ step {global_step}: {val_loss:.6f} "
                    f"(best: {best_val_loss:.6f})")

                if val_loss < best_val_loss:
                    best_val_loss = val_loss
                    patience_counter = 0
                    best_epoch = epoch
                    best_dir = os.path.join(config.output_dir, "best")
                    model.save_pretrained(best_dir)
                    log(f"  ** New best model saved to {best_dir}")
                else:
                    patience_counter += 1
                    log(f"  ** No improvement ({patience_counter}/{patience})")
                    if patience_counter >= patience:
                        log(f"  ** EARLY STOPPING at step {global_step}")
                        break

                model.train()

        # Check if early stopped
        if patience_counter >= patience:
            break

        avg_epoch = epoch_loss / len(indices)
        epoch_time = (time.time() - epoch_start) / 60
        log(f"Epoch {epoch + 1}/{config.epochs} complete | "
            f"Avg loss: {avg_epoch:.4f} | Time: {epoch_time:.1f} min")

        # Save epoch checkpoint
        ckpt_dir = os.path.join(config.output_dir, f"checkpoint-epoch{epoch + 1}")
        model.save_pretrained(ckpt_dir)
        log(f"  Checkpoint: {ckpt_dir}")

    # ------------------------------------------------------------------
    # Step 4: Save final model
    # ------------------------------------------------------------------
    log("Saving final model...")
    model.save_pretrained(config.output_dir)
    tokenizer.save_pretrained(config.output_dir)

    total_time = (time.time() - start_time) / 60
    log(f"Training complete for {role}! Total time: {total_time:.1f} min")
    log(f"Model saved to: {config.output_dir}")
    if best_epoch >= 0:
        log(f"Best validation loss: {best_val_loss:.6f} (epoch {best_epoch + 1})")

    # Cleanup
    del model, optimizer
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()


# ======================================================================
# CLI
# ======================================================================

def main():
    parser = argparse.ArgumentParser(
        description="Fine-tune Sovereign Titan (Qwen2.5-14B-Instruct)",
    )
    parser.add_argument(
        "--role",
        choices=["tool_calling", "reasoning", "coding", "combined", "all"],
        required=True,
        help="Which data to train on ('combined' for all roles merged, 'all' for sequential)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate data pipeline without actually training",
    )
    args = parser.parse_args()

    log(f"=== Sovereign Titan SFT Training ===")
    log(f"Role: {args.role}, Dry-run: {args.dry_run}")

    if args.role == "all":
        for role in ["tool_calling", "reasoning", "coding"]:
            train_role(role, dry_run=args.dry_run)
    else:
        train_role(args.role, dry_run=args.dry_run)

    log("=== Training complete! ===")


if __name__ == "__main__":
    main()
