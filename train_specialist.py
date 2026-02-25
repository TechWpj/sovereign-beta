"""Unified LoRA fine-tuning script for all 3 Sovereign Titan specialist models.

Usage:
    python train_specialist.py --role tool_calling
    python train_specialist.py --role reasoning
    python train_specialist.py --role coding
    python train_specialist.py --role all
    python train_specialist.py --role coding --dry-run   # validate data pipeline only

Supports: constant LR with warmup, early stopping on validation loss,
auto-detection of LoRA target modules, DirectML GPU with on-device optimizer.

Hardware target: AMD RX 7900 XT (20GB VRAM) via DirectML.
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
# DirectML-safe adapter saving
# ======================================================================

def save_adapter(model, save_dir: str) -> None:
    """Save PEFT adapter weights from GPU without moving the full model.

    DirectML tensors are opaque and can't be saved directly by safetensors,
    and moving the full model to CPU and back crashes the GPU device.
    This copies only the small adapter state dict to CPU for saving.
    """
    import torch
    from safetensors.torch import save_file

    os.makedirs(save_dir, exist_ok=True)

    # Extract only adapter weights and copy to CPU
    adapter_state = {}
    for name, param in model.named_parameters():
        if param.requires_grad:
            adapter_state[name] = param.detach().cpu()

    # Save weights
    save_file(adapter_state, os.path.join(save_dir, "adapter_model.safetensors"))

    # Save adapter config
    model.peft_config["default"].save_pretrained(save_dir)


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
    """Cosine annealing with linear warmup. Decays to 10% of base_lr (not zero)."""
    if step < warmup_steps:
        return base_lr * (step / max(warmup_steps, 1))
    progress = (step - warmup_steps) / max(total_steps - warmup_steps, 1)
    # Decay to 10% of base_lr instead of 0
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
    """Compute average loss on the validation set.

    NOTE: We intentionally skip model.eval() / model.train() here.
    On DirectML, .eval() can freeze LoRA adapter weights, causing val loss
    to appear stuck. torch.no_grad() alone is sufficient — it disables
    gradient computation without changing dropout/batchnorm behavior.
    With LoRA dropout=0.05 on tiny val sets, the noise is negligible.
    """
    import torch
    total_loss = 0.0
    count = 0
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
    return total_loss / max(count, 1)


# ======================================================================
# Main training function
# ======================================================================

def train_role(role: str, dry_run: bool = False) -> None:
    """Train a single specialist model."""
    from sovereign_titan.finetuning.config import FineTuningConfig

    config = FineTuningConfig.for_role(role)
    log(f"\n{'='*60}")
    log(f"Training: {role} ({config.base_model})")
    log(f"{'='*60}")
    log(f"Config: {json.dumps(config.to_dict(), indent=2)}")

    start_time = time.time()

    # ------------------------------------------------------------------
    # Step 1: Augment data (if augmented file doesn't exist yet)
    # ------------------------------------------------------------------
    augmented_dir = os.path.join("training_data", "augmented")
    augmented_path = os.path.join(augmented_dir, f"{role}_augmented.jsonl")

    if not os.path.exists(augmented_path):
        log("Augmented data not found — generating...")
        from sovereign_titan.finetuning.data_augmenter import DataAugmenter
        augmenter = DataAugmenter(
            training_data_dir="./training_data",
            output_dir=augmented_dir,
        )
        augmenter.augment_role(role)
    else:
        log(f"Using existing augmented data: {augmented_path}")

    # ------------------------------------------------------------------
    # Step 2: Split into train/val
    # ------------------------------------------------------------------
    from sovereign_titan.finetuning.data_splitter import DataSplitter

    split_dir = os.path.join(augmented_dir, "splits")
    train_path = os.path.join(split_dir, f"{role}_augmented_train.jsonl")
    val_path = os.path.join(split_dir, f"{role}_augmented_val.jsonl")

    if not os.path.exists(train_path) or not os.path.exists(val_path):
        log("Splitting data into train/val...")
        splitter = DataSplitter(val_ratio=config.val_ratio)
        train_path, val_path = splitter.split_file(
            augmented_path, role=role, output_dir=split_dir,
        )
    else:
        log(f"Using existing split: {train_path}, {val_path}")

    # ------------------------------------------------------------------
    # Step 3: Load and format data
    # ------------------------------------------------------------------
    log(f"Loading data (format={config.format_type})...")
    train_texts = load_and_format(train_path, config.format_type)
    val_texts = load_and_format(val_path, config.format_type)
    log(f"  Train: {len(train_texts)} examples, Val: {len(val_texts)} examples")

    if dry_run:
        log("DRY RUN — data pipeline validated successfully!")
        log(f"  Sample train text (first 200 chars): {train_texts[0][:200]}...")
        return

    # ------------------------------------------------------------------
    # Step 4: Initialize model and tokenizer
    # ------------------------------------------------------------------
    import torch
    import torch_directml
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from peft import LoraConfig, get_peft_model

    dml = torch_directml.device()
    log(f"GPU: {torch_directml.device_name(0)}")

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

    # Load model
    log(f"Loading model: {config.base_model}...")
    model = AutoModelForCausalLM.from_pretrained(
        config.base_model,
        torch_dtype=torch.float16,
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

    # Enable gradient checkpointing
    model.enable_input_require_grads()
    model.gradient_checkpointing_enable()

    # Move to GPU
    log("Moving model to GPU...")
    model = model.to(dml)
    log("Model on GPU")

    # ------------------------------------------------------------------
    # Step 5: Training loop — optimizer ON GPU (no CPU offloading)
    # ------------------------------------------------------------------
    model.train()
    os.makedirs(config.output_dir, exist_ok=True)

    # Optimizer directly on GPU params — no CPU offloading hack
    optimizer = torch.optim.AdamW(
        [p for p in model.parameters() if p.requires_grad],
        lr=config.learning_rate,
        weight_decay=config.weight_decay,
    )
    trainable_count = sum(1 for p in model.parameters() if p.requires_grad)
    log(f"Optimizer on GPU ({trainable_count} param groups, "
        f"weight_decay={config.weight_decay})")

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

            input_ids = enc["input_ids"].to(dml)
            attention_mask = enc["attention_mask"].to(dml)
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
                # Clip gradients to prevent explosion
                grad_norm = torch.nn.utils.clip_grad_norm_(
                    [p for p in model.parameters() if p.requires_grad],
                    max_norm=1.0,
                ).item()

                optimizer.step()
                optimizer.zero_grad()
                gc.collect()

                # Log grad norm periodically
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
                val_loss = compute_val_loss(model, val_tokenized, dml)
                log(f"  ** Val loss @ step {global_step}: {val_loss:.6f} "
                    f"(best: {best_val_loss:.6f})")

                if val_loss < best_val_loss:
                    best_val_loss = val_loss
                    patience_counter = 0
                    best_epoch = epoch
                    # Save best checkpoint (copy adapter weights to CPU, save)
                    try:
                        best_dir = os.path.join(config.output_dir, "best")
                        save_adapter(model, best_dir)
                        log(f"  ** New best model saved to {best_dir}")
                    except Exception as e:
                        log(f"  ** Save failed: {e}")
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

        # Save epoch checkpoint (copy adapter weights to CPU, save)
        try:
            ckpt_dir = os.path.join(config.output_dir, f"checkpoint-epoch{epoch + 1}")
            log("  Saving epoch checkpoint...")
            save_adapter(model, ckpt_dir)
            log(f"  Checkpoint: {ckpt_dir}")
        except Exception as e:
            log(f"  Checkpoint save failed: {e}")

    # ------------------------------------------------------------------
    # Step 6: Save final model
    # ------------------------------------------------------------------
    log("Saving final model...")
    try:
        save_adapter(model, config.output_dir)
        tokenizer.save_pretrained(config.output_dir)
    except Exception as e:
        log(f"Final save failed: {e}")

    total_time = (time.time() - start_time) / 60
    log(f"Training complete for {role}! Total time: {total_time:.1f} min")
    log(f"Model saved to: {config.output_dir}")
    if best_epoch >= 0:
        log(f"Best validation loss: {best_val_loss:.6f} (epoch {best_epoch + 1})")
    log(f"Next: python merge_and_convert.py --role {role}")

    # Cleanup
    del model, optimizer
    gc.collect()


# ======================================================================
# CLI
# ======================================================================

def main():
    parser = argparse.ArgumentParser(
        description="Fine-tune Sovereign Titan specialist models",
    )
    parser.add_argument(
        "--role",
        choices=["tool_calling", "reasoning", "coding", "all"],
        required=True,
        help="Which specialist to train (or 'all' for all 3 sequentially)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate data pipeline without actually training",
    )
    args = parser.parse_args()

    log(f"=== Sovereign Titan Specialist Training ===")
    log(f"Role: {args.role}, Dry-run: {args.dry_run}")

    if args.role == "all":
        # Train in order: smallest first (validates pipeline fast)
        for role in ["coding", "tool_calling", "reasoning"]:
            train_role(role, dry_run=args.dry_run)
    else:
        train_role(args.role, dry_run=args.dry_run)

    log("=== All training complete! ===")


if __name__ == "__main__":
    main()
