"""DPO (Direct Preference Optimization) fine-tuning for Sovereign Titan.

Trains a LoRA adapter on top of the SFT-trained model using preference pairs.
Targets Lambda Labs NVIDIA A100/H100 GPUs with CUDA.

Usage:
    python build_training_data.py                       # build JSONL first
    python train_specialist.py --role combined           # SFT first
    python train_dpo.py                                 # then DPO
    python train_dpo.py --sft-adapter ./finetuned_models/sft/best
    python train_dpo.py --beta 0.1 --epochs 3
    python train_dpo.py --dry-run

DPO loss:
    L = -log(sigma(beta * (log_ratio_chosen - log_ratio_rejected)))
    where log_ratio = log(pi_theta(y|x)) - log(pi_ref(y|x))

The reference model is the SFT adapter (frozen). The policy model starts
from the same SFT adapter and gets a NEW LoRA layer on top.

VRAM budget (A100 40GB with QLoRA 4-bit):
    Policy model (14B 4-bit):   ~8GB
    Reference model (14B 4-bit): ~8GB
    LoRA adapters + optimizer:   ~4GB
    Activations/gradients:       ~6GB
    Total:                      ~26GB  (fits on A100 40GB)
"""
from __future__ import annotations

import argparse
import gc
import json
import math
import os
import random
import sys
import time
from typing import Optional

os.environ["PYTHONUNBUFFERED"] = "1"

LOG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "train_dpo_log.txt")


# ======================================================================
# Logging
# ======================================================================

def log(msg: str) -> None:
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    with open(LOG_FILE, "a") as f:
        f.write(line + "\n")


# ======================================================================
# LR schedule
# ======================================================================

def cosine_lr(step: int, total_steps: int, warmup_steps: int,
              base_lr: float) -> float:
    if step < warmup_steps:
        return base_lr * (step / max(warmup_steps, 1))
    progress = (step - warmup_steps) / max(total_steps - warmup_steps, 1)
    min_lr = base_lr * 0.1
    return min_lr + (base_lr - min_lr) * 0.5 * (1 + math.cos(math.pi * progress))


# ======================================================================
# Data loading
# ======================================================================

def load_dpo_data(path: str) -> list[dict]:
    """Load DPO JSONL with prompt/chosen/rejected fields."""
    data = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            ex = json.loads(line)
            if "prompt" in ex and "chosen" in ex and "rejected" in ex:
                data.append(ex)
    return data


def tokenize_dpo_pair(tokenizer, example: dict, max_length: int) -> dict:
    """Tokenize a DPO pair into chosen and rejected input_ids.

    For DPO we need the full sequence (prompt + response) tokenized,
    plus the prompt length to mask prompt tokens from log prob computation.
    """
    prompt = example["prompt"]
    chosen_text = prompt + "\n" + example["chosen"] + "<|im_end|>"
    rejected_text = prompt + "\n" + example["rejected"] + "<|im_end|>"

    # Tokenize prompt alone to find where labels should start
    prompt_enc = tokenizer(
        prompt, truncation=False, add_special_tokens=False,
    )
    prompt_len = len(prompt_enc["input_ids"])

    # Tokenize full sequences
    chosen_enc = tokenizer(
        chosen_text, truncation=True, max_length=max_length,
        padding=False, return_tensors="pt", add_special_tokens=False,
    )
    rejected_enc = tokenizer(
        rejected_text, truncation=True, max_length=max_length,
        padding=False, return_tensors="pt", add_special_tokens=False,
    )

    return {
        "chosen_input_ids": chosen_enc["input_ids"],
        "chosen_attention_mask": chosen_enc["attention_mask"],
        "rejected_input_ids": rejected_enc["input_ids"],
        "rejected_attention_mask": rejected_enc["attention_mask"],
        "prompt_len": prompt_len,
    }


# ======================================================================
# DPO loss computation
# ======================================================================

def get_log_probs(model, input_ids, attention_mask, prompt_len: int):
    """Compute sum of per-token log probabilities for the response portion only."""
    import torch
    import torch.nn.functional as F

    outputs = model(
        input_ids=input_ids,
        attention_mask=attention_mask,
    )
    logits = outputs.logits  # [1, seq_len, vocab_size]

    # Shift: predict token t+1 from position t
    shift_logits = logits[:, :-1, :]
    shift_labels = input_ids[:, 1:]

    log_probs = F.log_softmax(shift_logits, dim=-1)
    per_token_log_probs = log_probs.gather(
        dim=-1, index=shift_labels.unsqueeze(-1)
    ).squeeze(-1)

    # Mask: only count response tokens (skip prompt)
    response_mask = torch.zeros_like(per_token_log_probs)
    if prompt_len - 1 < per_token_log_probs.shape[1]:
        response_mask[:, prompt_len - 1:] = 1.0

    shift_attn = attention_mask[:, 1:]
    response_mask = response_mask * shift_attn

    total_log_prob = (per_token_log_probs * response_mask).sum()

    del outputs, logits, log_probs
    return total_log_prob


def dpo_loss(policy_model, ref_model, batch: dict, beta: float, device):
    """Compute DPO loss for a single preference pair."""
    import torch

    prompt_len = batch["prompt_len"]

    # Policy model log probs
    policy_chosen_lp = get_log_probs(
        policy_model,
        batch["chosen_input_ids"].to(device),
        batch["chosen_attention_mask"].to(device),
        prompt_len,
    )
    policy_rejected_lp = get_log_probs(
        policy_model,
        batch["rejected_input_ids"].to(device),
        batch["rejected_attention_mask"].to(device),
        prompt_len,
    )

    # Reference model log probs (no grad)
    with torch.no_grad():
        ref_chosen_lp = get_log_probs(
            ref_model,
            batch["chosen_input_ids"].to(device),
            batch["chosen_attention_mask"].to(device),
            prompt_len,
        )
        ref_rejected_lp = get_log_probs(
            ref_model,
            batch["rejected_input_ids"].to(device),
            batch["rejected_attention_mask"].to(device),
            prompt_len,
        )

    # DPO loss
    chosen_ratio = policy_chosen_lp - ref_chosen_lp
    rejected_ratio = policy_rejected_lp - ref_rejected_lp
    logits = beta * (chosen_ratio - rejected_ratio)
    loss = -torch.nn.functional.logsigmoid(logits)

    reward_margin = (chosen_ratio - rejected_ratio).item()
    accuracy = 1.0 if logits.item() > 0 else 0.0

    del policy_chosen_lp, policy_rejected_lp, ref_chosen_lp, ref_rejected_lp
    return loss, reward_margin, accuracy


# ======================================================================
# Validation
# ======================================================================

def compute_val_metrics(policy_model, ref_model, val_data: list,
                        beta: float, device) -> dict:
    """Compute DPO metrics on validation set."""
    import torch

    total_loss = 0.0
    total_margin = 0.0
    total_acc = 0.0
    count = 0

    policy_model.eval()
    with torch.no_grad():
        for batch in val_data:
            prompt_len = batch["prompt_len"]

            p_chosen = get_log_probs(
                policy_model,
                batch["chosen_input_ids"].to(device),
                batch["chosen_attention_mask"].to(device),
                prompt_len,
            )
            p_rejected = get_log_probs(
                policy_model,
                batch["rejected_input_ids"].to(device),
                batch["rejected_attention_mask"].to(device),
                prompt_len,
            )
            r_chosen = get_log_probs(
                ref_model,
                batch["chosen_input_ids"].to(device),
                batch["chosen_attention_mask"].to(device),
                prompt_len,
            )
            r_rejected = get_log_probs(
                ref_model,
                batch["rejected_input_ids"].to(device),
                batch["rejected_attention_mask"].to(device),
                prompt_len,
            )

            chosen_ratio = p_chosen - r_chosen
            rejected_ratio = p_rejected - r_rejected
            logits = beta * (chosen_ratio - rejected_ratio)
            loss = -torch.nn.functional.logsigmoid(logits)

            total_loss += loss.item()
            total_margin += (chosen_ratio - rejected_ratio).item()
            total_acc += 1.0 if logits.item() > 0 else 0.0
            count += 1

            del p_chosen, p_rejected, r_chosen, r_rejected

    policy_model.train()
    return {
        "loss": total_loss / max(count, 1),
        "margin": total_margin / max(count, 1),
        "accuracy": total_acc / max(count, 1),
    }


# ======================================================================
# Main training
# ======================================================================

def train_dpo(
    dpo_data_path: str = "training_data/r4_dpo.jsonl",
    sft_adapter_path: Optional[str] = None,
    beta: float = 0.1,
    epochs: int = 3,
    lr: float = 5e-5,
    max_length: int = 1024,
    grad_accum: int = 4,
    eval_steps: int = 30,
    warmup_steps: int = 10,
    patience: int = 3,
    val_ratio: float = 0.10,
    dry_run: bool = False,
) -> None:
    """Run DPO training."""
    from sovereign_titan.finetuning.config import FineTuningConfig

    config = FineTuningConfig.dpo_preset()
    config.epochs = epochs
    config.learning_rate = lr
    config.max_length = max_length
    config.gradient_accumulation_steps = grad_accum
    config.eval_steps = eval_steps
    config.warmup_steps = warmup_steps
    config.early_stopping_patience = patience
    config.val_ratio = val_ratio
    config.beta = beta

    log("=" * 60)
    log("DPO Training -- Sovereign Titan (Qwen2.5-14B-Instruct)")
    log("=" * 60)
    log(f"Config: {json.dumps(config.to_dict(), indent=2)}")
    log(f"SFT adapter: {sft_adapter_path or 'none (base model only)'}")

    start_time = time.time()

    # ------------------------------------------------------------------
    # Step 1: Load data
    # ------------------------------------------------------------------
    if not os.path.exists(dpo_data_path):
        log(f"ERROR: {dpo_data_path} not found. Run build_training_data.py first.")
        sys.exit(1)

    raw_data = load_dpo_data(dpo_data_path)
    log(f"Loaded {len(raw_data)} DPO pairs from {dpo_data_path}")

    random.seed(42)
    random.shuffle(raw_data)
    n_val = max(1, int(len(raw_data) * val_ratio))
    val_raw = raw_data[:n_val]
    train_raw = raw_data[n_val:]
    log(f"Split: {len(train_raw)} train, {len(val_raw)} val")

    if dry_run:
        log("DRY RUN -- data pipeline validated!")
        ex = train_raw[0]
        log(f"  Sample prompt (100 chars): {ex['prompt'][:100]}...")
        log(f"  Sample chosen (100 chars): {ex['chosen'][:100]}...")
        log(f"  Sample rejected (100 chars): {ex['rejected'][:100]}...")
        log(f"  All {len(raw_data)} pairs have prompt/chosen/rejected fields")
        return

    # ------------------------------------------------------------------
    # Step 2: Load tokenizer and tokenize
    # ------------------------------------------------------------------
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
    from peft import LoraConfig, get_peft_model, PeftModel, prepare_model_for_kbit_training

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    if device.type == "cuda":
        log(f"GPU: {torch.cuda.get_device_name(0)} "
            f"({torch.cuda.get_device_properties(0).total_mem / 1024**3:.0f}GB)")
    else:
        log("WARNING: No CUDA GPU detected")

    log(f"Loading tokenizer: {config.base_model}")
    tokenizer = AutoTokenizer.from_pretrained(
        config.base_model, trust_remote_code=True,
    )
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    log(f"Tokenizing {len(train_raw)} train + {len(val_raw)} val pairs...")
    train_tokenized = [tokenize_dpo_pair(tokenizer, ex, max_length) for ex in train_raw]
    val_tokenized = [tokenize_dpo_pair(tokenizer, ex, max_length) for ex in val_raw]
    log("Tokenization complete")

    # ------------------------------------------------------------------
    # Step 3: Load models (QLoRA 4-bit for both to fit on A100 40GB)
    # ------------------------------------------------------------------
    bnb_config = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=torch.bfloat16,
        bnb_4bit_use_double_quant=True,
    )

    log(f"Loading policy model: {config.base_model} (4-bit NF4)...")
    base_model = AutoModelForCausalLM.from_pretrained(
        config.base_model,
        quantization_config=bnb_config,
        device_map={"": 0},
        torch_dtype=torch.bfloat16,
        low_cpu_mem_usage=True,
        trust_remote_code=True,
    )
    base_model = prepare_model_for_kbit_training(base_model)
    log(f"  Policy base loaded. GPU mem: {torch.cuda.memory_allocated() / 1024**3:.1f}GB")

    if sft_adapter_path and os.path.isdir(sft_adapter_path):
        log(f"Loading SFT adapter from {sft_adapter_path}...")
        base_model = PeftModel.from_pretrained(base_model, sft_adapter_path, is_trainable=True)
        base_model = base_model.merge_and_unload()
        base_model = prepare_model_for_kbit_training(base_model)
        log("SFT adapter merged into policy model")

    # Reference model -- frozen copy (also 4-bit)
    log(f"Loading reference model: {config.base_model} (4-bit NF4, frozen)...")
    ref_model = AutoModelForCausalLM.from_pretrained(
        config.base_model,
        quantization_config=bnb_config,
        device_map={"": 0},
        torch_dtype=torch.bfloat16,
        low_cpu_mem_usage=True,
        trust_remote_code=True,
    )
    if sft_adapter_path and os.path.isdir(sft_adapter_path):
        ref_model = PeftModel.from_pretrained(ref_model, sft_adapter_path)
        ref_model = ref_model.merge_and_unload()

    ref_model.eval()
    for p in ref_model.parameters():
        p.requires_grad = False
    log(f"  Reference loaded. GPU mem: {torch.cuda.memory_allocated() / 1024**3:.1f}GB")

    # Apply new LoRA to policy model
    log("Applying DPO LoRA adapter to policy model...")
    from train_specialist import detect_lora_targets
    actual_targets = detect_lora_targets(base_model, config.target_modules)
    log(f"LoRA targets: {actual_targets}")

    lora_config = LoraConfig(
        r=config.lora_r,
        lora_alpha=config.lora_alpha,
        target_modules=actual_targets,
        lora_dropout=config.lora_dropout,
        bias="none",
        task_type="CAUSAL_LM",
    )
    policy_model = get_peft_model(base_model, lora_config)
    policy_model.print_trainable_parameters()

    policy_model.enable_input_require_grads()
    policy_model.gradient_checkpointing_enable()

    if device.type == "cuda":
        log(f"GPU memory after both models: {torch.cuda.memory_allocated() / 1024**3:.1f}GB")

    # ------------------------------------------------------------------
    # Step 4: Training loop
    # ------------------------------------------------------------------
    policy_model.train()
    os.makedirs(config.output_dir, exist_ok=True)

    optimizer = torch.optim.AdamW(
        [p for p in policy_model.parameters() if p.requires_grad],
        lr=config.learning_rate,
        weight_decay=config.weight_decay,
    )

    total_steps = len(train_tokenized) * config.epochs
    best_val_loss = float("inf")
    patience_counter = 0
    best_epoch = -1
    global_step = 0
    total_loss = 0.0
    total_acc = 0.0

    log(f"Training: {config.epochs} epochs, {len(train_tokenized)} pairs/epoch, "
        f"grad_accum={grad_accum}, beta={beta}")

    for epoch in range(config.epochs):
        epoch_loss = 0.0
        epoch_acc = 0.0
        epoch_start = time.time()

        indices = list(range(len(train_tokenized)))
        random.shuffle(indices)

        for step_idx, i in enumerate(indices):
            batch = train_tokenized[i]
            global_step += 1

            lr_now = cosine_lr(global_step, total_steps, warmup_steps, lr)
            for pg in optimizer.param_groups:
                pg["lr"] = lr_now

            loss, margin, acc = dpo_loss(
                policy_model, ref_model, batch, beta, device,
            )
            scaled_loss = loss / grad_accum
            scaled_loss.backward()

            step_loss = loss.item()
            epoch_loss += step_loss
            total_loss += step_loss
            epoch_acc += acc
            total_acc += acc

            del loss, scaled_loss

            # Gradient accumulation
            if (step_idx + 1) % grad_accum == 0 or (step_idx + 1) == len(indices):
                grad_norm = torch.nn.utils.clip_grad_norm_(
                    [p for p in policy_model.parameters() if p.requires_grad],
                    max_norm=1.0,
                ).item()
                optimizer.step()
                optimizer.zero_grad()

            # Logging
            if global_step <= 5 or global_step % 10 == 0:
                avg_loss = total_loss / global_step
                avg_acc = total_acc / global_step
                log(f"  Step {global_step}/{total_steps} | "
                    f"Loss: {step_loss:.4f} | Avg: {avg_loss:.4f} | "
                    f"Acc: {avg_acc:.2%} | Margin: {margin:.3f} | "
                    f"LR: {lr_now:.2e}")

            # Validation
            if global_step % eval_steps == 0 and val_tokenized:
                metrics = compute_val_metrics(
                    policy_model, ref_model, val_tokenized, beta, device,
                )
                log(f"  ** Val @ step {global_step}: "
                    f"loss={metrics['loss']:.4f} "
                    f"acc={metrics['accuracy']:.2%} "
                    f"margin={metrics['margin']:.3f} "
                    f"(best_loss: {best_val_loss:.4f})")

                if metrics["loss"] < best_val_loss:
                    best_val_loss = metrics["loss"]
                    patience_counter = 0
                    best_epoch = epoch
                    best_dir = os.path.join(config.output_dir, "best")
                    policy_model.save_pretrained(best_dir)
                    log(f"  ** New best model saved to {best_dir}")
                else:
                    patience_counter += 1
                    log(f"  ** No improvement ({patience_counter}/{patience})")
                    if patience_counter >= patience:
                        log(f"  ** EARLY STOPPING at step {global_step}")
                        break

                policy_model.train()

        if patience_counter >= patience:
            break

        avg_epoch = epoch_loss / len(indices)
        avg_epoch_acc = epoch_acc / len(indices)
        epoch_time = (time.time() - epoch_start) / 60
        log(f"Epoch {epoch + 1}/{config.epochs} | "
            f"Avg loss: {avg_epoch:.4f} | Acc: {avg_epoch_acc:.2%} | "
            f"Time: {epoch_time:.1f} min")

        ckpt_dir = os.path.join(config.output_dir, f"checkpoint-epoch{epoch + 1}")
        policy_model.save_pretrained(ckpt_dir)
        log(f"  Checkpoint: {ckpt_dir}")

    # ------------------------------------------------------------------
    # Step 5: Save final model
    # ------------------------------------------------------------------
    log("Saving final DPO model...")
    policy_model.save_pretrained(config.output_dir)
    tokenizer.save_pretrained(config.output_dir)

    total_time = (time.time() - start_time) / 60
    log(f"\nDPO Training complete! Total time: {total_time:.1f} min")
    log(f"Model saved to: {config.output_dir}")
    if best_epoch >= 0:
        log(f"Best val loss: {best_val_loss:.4f} (epoch {best_epoch + 1})")
    log(f"Final accuracy: {total_acc / max(global_step, 1):.2%}")
    log(f"\nNext: merge adapter and convert to GGUF for local inference")

    # Cleanup
    del policy_model, ref_model, optimizer
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()


# ======================================================================
# CLI
# ======================================================================

def main():
    parser = argparse.ArgumentParser(
        description="DPO fine-tuning for Sovereign Titan (14B on Lambda Labs)",
    )
    parser.add_argument(
        "--data", default="training_data/r4_dpo.jsonl",
        help="Path to DPO JSONL (default: training_data/r4_dpo.jsonl)",
    )
    parser.add_argument(
        "--sft-adapter", default=None,
        help="Path to SFT adapter directory to build on (optional)",
    )
    parser.add_argument(
        "--beta", type=float, default=0.1,
        help="DPO beta / KL penalty (default: 0.1)",
    )
    parser.add_argument(
        "--epochs", type=int, default=3,
        help="Training epochs (default: 3)",
    )
    parser.add_argument(
        "--lr", type=float, default=5e-5,
        help="Learning rate (default: 5e-5)",
    )
    parser.add_argument(
        "--max-length", type=int, default=1024,
        help="Max sequence length (default: 1024)",
    )
    parser.add_argument(
        "--grad-accum", type=int, default=4,
        help="Gradient accumulation steps (default: 4)",
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Validate data pipeline without training",
    )
    args = parser.parse_args()

    train_dpo(
        dpo_data_path=args.data,
        sft_adapter_path=args.sft_adapter,
        beta=args.beta,
        epochs=args.epochs,
        lr=args.lr,
        max_length=args.max_length,
        grad_accum=args.grad_accum,
        dry_run=args.dry_run,
    )


if __name__ == "__main__":
    main()
