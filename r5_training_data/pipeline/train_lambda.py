"""Diagnostic Training Runner for Lambda Labs (CUDA + bitsandbytes QLoRA).

Trains the unified Qwen2.5-14B-Instruct model using QLoRA 4-bit on NVIDIA GPU
with comprehensive metric collection and real-time diagnostics.

Usage:
    python3 train_lambda.py
    python3 train_lambda.py --merge-existing
    python3 train_lambda.py --dry-run
"""
import argparse
import collections
import gc
import json
import math
import os
import random
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

os.environ["PYTHONUNBUFFERED"] = "1"

SCRIPT_DIR = Path(__file__).parent.resolve()
LOG_FILE = SCRIPT_DIR / "training_diagnostics.log"
REPORT_FILE = "training_report.json"


# ======================================================================
# Logging
# ======================================================================

def log(msg: str, also_file: bool = True) -> None:
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    if also_file:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(line + "\n")


def banner(text: str) -> None:
    border = "=" * 60
    log(border)
    log(f"  {text}")
    log(border)


# ======================================================================
# Training Metrics Collector
# ======================================================================

@dataclass
class TrainingMetrics:
    step_losses: list = field(default_factory=list)
    step_lrs: list = field(default_factory=list)
    step_grad_norms: list = field(default_factory=list)
    step_memory_mb: list = field(default_factory=list)
    step_times: list = field(default_factory=list)
    step_tokens_per_sec: list = field(default_factory=list)
    example_losses: dict = field(default_factory=lambda: collections.defaultdict(list))
    category_losses: dict = field(default_factory=lambda: collections.defaultdict(list))
    epoch_train_losses: list = field(default_factory=list)
    epoch_val_losses: list = field(default_factory=list)
    epoch_times: list = field(default_factory=list)
    grad_details: list = field(default_factory=list)
    data_load_time: float = 0.0
    train_time: float = 0.0
    total_time: float = 0.0

    def add_step(self, step, loss, lr, grad_norm, mem_mb, elapsed, tokens=0):
        self.step_losses.append((step, loss))
        self.step_lrs.append((step, lr))
        self.step_grad_norms.append((step, grad_norm))
        self.step_memory_mb.append((step, mem_mb))
        self.step_times.append((step, elapsed))
        if tokens > 0 and elapsed > 0:
            self.step_tokens_per_sec.append((step, tokens / elapsed))

    def add_grad_detail(self, step, details):
        self.grad_details.append({"step": step, **details})

    def add_example_loss(self, idx, title, category, loss):
        self.example_losses[idx].append(loss)
        self.category_losses[category].append(loss)

    def get_rolling_loss(self, window=50):
        if not self.step_losses:
            return 0.0
        recent = [l for _, l in self.step_losses[-window:]]
        return sum(recent) / len(recent)

    def get_hardest_examples(self, titles, n=10):
        avg = {i: sum(l)/len(l) for i, l in self.example_losses.items()}
        result = []
        for idx, al in sorted(avg.items(), key=lambda x: -x[1])[:n]:
            result.append({"index": idx, "title": titles.get(idx, f"Ex {idx}"), "avg_loss": round(al, 4)})
        return result

    def get_easiest_examples(self, titles, n=10):
        avg = {i: sum(l)/len(l) for i, l in self.example_losses.items()}
        result = []
        for idx, al in sorted(avg.items(), key=lambda x: x[1])[:n]:
            result.append({"index": idx, "title": titles.get(idx, f"Ex {idx}"), "avg_loss": round(al, 4)})
        return result

    def get_category_breakdown(self):
        result = {}
        for cat, losses in self.category_losses.items():
            result[cat] = {
                "count": len(losses), "avg_loss": round(sum(losses)/len(losses), 4),
                "min_loss": round(min(losses), 4), "max_loss": round(max(losses), 4),
            }
        return result


# ======================================================================
# LR schedules
# ======================================================================

def warmup_constant_lr(step, total_steps, warmup_steps, base_lr):
    if step < warmup_steps:
        return base_lr * (step / max(warmup_steps, 1))
    return base_lr

def cosine_lr(step, total_steps, warmup_steps, base_lr):
    if step < warmup_steps:
        return base_lr * (step / max(warmup_steps, 1))
    progress = (step - warmup_steps) / max(total_steps - warmup_steps, 1)
    min_lr = base_lr * 0.1
    return min_lr + (base_lr - min_lr) * 0.5 * (1 + math.cos(math.pi * progress))


# ======================================================================
# GPU memory
# ======================================================================

def get_gpu_mem_mb():
    import torch
    if torch.cuda.is_available():
        return torch.cuda.memory_allocated() / 1024 / 1024
    return 0.0


# ======================================================================
# Data loading
# ======================================================================

def load_training_data(data_paths):
    examples = []
    for path in data_paths:
        if not os.path.exists(path):
            log(f"  WARNING: {path} not found, skipping")
            continue
        count = 0
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                examples.append(json.loads(line))
                count += 1
        log(f"  Loaded {count} examples from {os.path.basename(path)}")
    return examples


# ======================================================================
# Validation
# ======================================================================

def compute_val_loss(model, val_tokenized, device):
    import torch
    total_loss = 0.0
    count = 0
    with torch.no_grad():
        for enc in val_tokenized:
            input_ids = enc["input_ids"].to(device)
            attention_mask = enc["attention_mask"].to(device)
            labels = input_ids.clone()
            out = model(input_ids=input_ids, attention_mask=attention_mask, labels=labels)
            total_loss += out.loss.item()
            count += 1
            del out, input_ids, attention_mask, labels
    return total_loss / max(count, 1)


# ======================================================================
# Gradient analysis
# ======================================================================

def collect_gradient_stats(model):
    import torch
    stats = {"lora": [], "attention": [], "mlp": [], "other": []}
    for name, param in model.named_parameters():
        if param.requires_grad and param.grad is not None:
            grad = param.grad.detach().float()
            entry = {"name": name, "mean": grad.mean().item(), "std": grad.std().item(),
                     "max": grad.abs().max().item(), "norm": grad.norm().item()}
            if "lora" in name: stats["lora"].append(entry)
            elif "attn" in name or "attention" in name: stats["attention"].append(entry)
            elif "mlp" in name or "gate" in name: stats["mlp"].append(entry)
            else: stats["other"].append(entry)
    summary = {}
    for group, entries in stats.items():
        if entries:
            summary[group] = {
                "count": len(entries),
                "avg_norm": sum(e["norm"] for e in entries) / len(entries),
                "max_max": max(e["max"] for e in entries),
            }
    return summary


# ======================================================================
# Report
# ======================================================================

def generate_report(config, metrics, data_info, model_info, example_titles):
    losses = [l for _, l in metrics.step_losses]
    convergence = {"status": "unknown"}
    if len(losses) >= 20:
        n = len(losses)
        first = sum(losses[:n//10]) / max(n//10, 1)
        last = sum(losses[-n//10:]) / max(n//10, 1)
        improvement = (first - last) / max(first, 1e-8) * 100
        convergence = {"initial_loss": round(first, 4), "final_loss": round(last, 4),
                       "improvement_pct": round(improvement, 2)}

    return {
        "config": config,
        "data": data_info,
        "model_info": model_info,
        "training": {
            "total_steps": len(metrics.step_losses),
            "total_time_minutes": round(metrics.total_time / 60, 2),
            "train_time_minutes": round(metrics.train_time / 60, 2),
            "best_val_loss": min([l for _, l in metrics.epoch_val_losses], default=None),
            "final_train_loss": metrics.step_losses[-1][1] if metrics.step_losses else None,
            "loss_curve": metrics.step_losses,
            "val_loss_curve": metrics.epoch_val_losses,
            "gradient_norm_curve": metrics.step_grad_norms,
            "lr_curve": metrics.step_lrs,
            "memory_curve_mb": metrics.step_memory_mb,
            "tokens_per_sec_curve": metrics.step_tokens_per_sec,
            "per_epoch": [
                {"epoch": i+1, "avg_train_loss": round(tl, 4),
                 "time_minutes": round(et/60, 2)}
                for i, (tl, et) in enumerate(zip(metrics.epoch_train_losses, metrics.epoch_times))
            ],
            "hardest_examples": metrics.get_hardest_examples(example_titles),
            "easiest_examples": metrics.get_easiest_examples(example_titles),
            "gradient_details": metrics.grad_details[-10:],
        },
        "per_category": metrics.get_category_breakdown(),
        "convergence_analysis": convergence,
    }


# ======================================================================
# Adapter save (CUDA - straightforward)
# ======================================================================

def save_adapter(model, save_dir):
    os.makedirs(save_dir, exist_ok=True)
    model.save_pretrained(save_dir)
    log(f"    Adapter saved to {save_dir}")


# ======================================================================
# DiagnosticTrainer
# ======================================================================

class DiagnosticTrainer:
    def __init__(self, config, data_paths, output_dir, dry_run=False, resume_from=None):
        self.config = config
        self.data_paths = data_paths
        self.output_dir = output_dir
        self.dry_run = dry_run
        self.resume_from = resume_from
        self.metrics = TrainingMetrics()
        self.example_titles = {}
        self.example_categories = {}

    def train(self):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
        from peft import LoraConfig, PeftModel, get_peft_model, prepare_model_for_kbit_training

        total_start = time.time()
        device = torch.device("cuda:0")

        banner("Sovereign Titan - Diagnostic Training Run")
        log(f"  Model: {self.config['base_model']} (QLoRA 4-bit)")
        log(f"  GPU: {torch.cuda.get_device_name(0)}")
        log(f"  VRAM: {torch.cuda.get_device_properties(0).total_memory / 1e9:.1f} GB")
        log(f"  Data: {', '.join(os.path.basename(p) for p in self.data_paths)}")

        # ---- Load data ----
        data_start = time.time()
        log("\n[Data] Loading training data...")
        all_examples = load_training_data(self.data_paths)
        total_count = len(all_examples)
        log(f"[Data] Total: {total_count} examples")

        if total_count == 0:
            log("ERROR: No training data!")
            return {}

        # Build metadata
        for i, ex in enumerate(all_examples):
            if "messages" in ex:
                for msg in ex["messages"]:
                    if msg["role"] == "user":
                        self.example_titles[i] = msg["content"][:80]
                        break

        # Classify by role from system prompt content
        role_counts = collections.Counter()
        for i, ex in enumerate(all_examples):
            if "messages" in ex:
                sys_msg = ex["messages"][0]["content"] if ex["messages"] else ""
                if "code execution capabilities" in sys_msg:
                    role_counts["coding"] += 1
                    self.example_categories[i] = "coding"
                elif "excel at analysis" in sys_msg.lower():
                    role_counts["reasoning"] += 1
                    self.example_categories[i] = "reasoning"
                else:
                    role_counts["tool_calling"] += 1
                    self.example_categories[i] = "tool_calling"

        log("[Data] Role distribution:")
        for role, count in role_counts.most_common():
            log(f"  {role}: {count} ({count/total_count*100:.1f}%)")

        # ---- Format + tokenize ----
        log("\n[Data] Loading tokenizer...")
        tokenizer = AutoTokenizer.from_pretrained(self.config["base_model"], trust_remote_code=True)
        if tokenizer.pad_token is None:
            tokenizer.pad_token = tokenizer.eos_token

        def format_chatml(messages):
            out = ""
            for msg in messages:
                role = msg.get("role", "user")
                content = msg.get("content", "")
                out += f"<|im_start|>{role}\n{content}<|im_end|>\n"
            return out

        formatted = []
        for ex in all_examples:
            if "messages" in ex:
                formatted.append(format_chatml(ex["messages"]))
            elif "text" in ex:
                formatted.append(ex["text"])

        # Token stats
        log("[Data] Computing token statistics...")
        token_lengths = []
        for text in formatted:
            enc = tokenizer(text, truncation=False, return_tensors="pt")
            token_lengths.append(enc["input_ids"].shape[1])
        token_lengths.sort()
        token_stats = {
            "avg": round(sum(token_lengths)/len(token_lengths), 1),
            "min": min(token_lengths), "max": max(token_lengths),
            "median": token_lengths[len(token_lengths)//2],
        }
        log(f"[Data] Tokens: avg={token_stats['avg']}, min={token_stats['min']}, "
            f"max={token_stats['max']}, median={token_stats['median']}")

        # Tokenize
        max_len = self.config["max_length"]
        log(f"[Data] Tokenizing (max_length={max_len})...")
        tokenized = []
        for text in formatted:
            enc = tokenizer(text, truncation=True, max_length=max_len, padding=False, return_tensors="pt")
            tokenized.append(enc)

        # Split
        val_ratio = self.config.get("val_ratio", 0.10)
        indices = list(range(len(tokenized)))
        random.shuffle(indices)
        val_size = max(1, int(len(indices) * val_ratio))
        val_indices = set(indices[:val_size])
        train_indices = [i for i in range(len(tokenized)) if i not in val_indices]

        train_tokenized = [tokenized[i] for i in train_indices]
        val_tokenized = [tokenized[i] for i in sorted(val_indices)]
        log(f"[Data] Split: {len(train_tokenized)} train / {len(val_tokenized)} val")
        self.metrics.data_load_time = time.time() - data_start

        data_info = {
            "total_examples": total_count, "train": len(train_tokenized),
            "val": len(val_tokenized), "token_stats": token_stats,
            "role_distribution": dict(role_counts),
        }

        if self.dry_run:
            log("\n[DRY RUN] Pipeline validated!")
            log(f"  Sample: {formatted[0][:200]}...")
            return {"data": data_info, "dry_run": True}

        # ---- Load model with 4-bit quantization + Flash Attention 2 ----
        log(f"\n[Model] Loading {self.config['base_model']} (4-bit NF4 + SDPA + bf16)...")
        bnb_config = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_compute_dtype=torch.bfloat16,
            bnb_4bit_use_double_quant=True,
        )

        # Use Flash Attention 2 if available (prebuilt wheel), fall back to SDPA
        attn_impl = "sdpa"
        try:
            import flash_attn  # noqa: F401
            attn_impl = "flash_attention_2"
            log(f"[Model] Flash Attention 2 v{flash_attn.__version__} detected — using FA2")
        except ImportError:
            log("[Model] flash_attn not installed — falling back to SDPA")

        model = AutoModelForCausalLM.from_pretrained(
            self.config["base_model"],
            quantization_config=bnb_config,
            device_map={"": 0},  # Single GPU — 40GB A100 fits 14B 4-bit
            torch_dtype=torch.bfloat16,
            attn_implementation=attn_impl,
            trust_remote_code=True,
            low_cpu_mem_usage=True,
        )
        model = prepare_model_for_kbit_training(model)
        log(f"[Model] Loaded in 4-bit. GPU mem: {get_gpu_mem_mb():.0f} MB")

        # LoRA — resume from existing adapter or create fresh
        if self.resume_from:
            log(f"[Model] Resuming from adapter: {self.resume_from}")
            model = PeftModel.from_pretrained(model, self.resume_from, is_trainable=True)
        else:
            targets = self.config["lora_targets"]
            lora_config = LoraConfig(
                r=self.config["lora_r"],
                lora_alpha=self.config["lora_alpha"],
                target_modules=targets,
                lora_dropout=self.config["lora_dropout"],
                bias="none",
                task_type="CAUSAL_LM",
            )
            model = get_peft_model(model, lora_config)

        total_params = sum(p.numel() for p in model.parameters())
        trainable_params = sum(p.numel() for p in model.parameters() if p.requires_grad)
        model_info = {
            "total_params": f"{total_params/1e9:.2f}B",
            "trainable_params": f"{trainable_params/1e6:.1f}M",
            "trainable_pct": f"{trainable_params/total_params*100:.3f}%",
        }
        log(f"[Model] Params: {model_info['total_params']} total, "
            f"{model_info['trainable_params']} trainable ({model_info['trainable_pct']})")
        log(f"[Model] GPU mem after LoRA: {get_gpu_mem_mb():.0f} MB")

        model.gradient_checkpointing_enable()
        model.enable_input_require_grads()

        # ---- Training loop ----
        log(f"\n[Train] Starting...")
        model.train()
        os.makedirs(self.output_dir, exist_ok=True)

        optimizer = torch.optim.AdamW(
            [p for p in model.parameters() if p.requires_grad],
            lr=self.config["learning_rate"],
            weight_decay=self.config.get("weight_decay", 0.01),
        )

        lr_fn = cosine_lr if self.config.get("lr_scheduler") == "cosine" else warmup_constant_lr
        grad_accum = self.config["gradient_accumulation"]
        batch_size = self.config.get("batch_size", 1)
        epochs = self.config["epochs"]
        warmup = self.config.get("warmup_steps", 50)
        steps_per_epoch = math.ceil(len(train_tokenized) / batch_size)
        total_steps = steps_per_epoch * epochs
        effective_batch = batch_size * grad_accum
        eval_interval = self.config.get("eval_steps") or steps_per_epoch
        patience = self.config.get("early_stopping_patience", 5)

        best_val_loss = float("inf")
        patience_counter = 0
        best_epoch = -1
        global_step = 0
        last_grad_norm = 0.0  # Track between accumulation steps

        log(f"[Train] {epochs} epochs x {steps_per_epoch} steps = {total_steps} total")
        log(f"[Train] batch_size={batch_size}, grad_accum={grad_accum}, "
            f"effective_batch={effective_batch}, eval_every={eval_interval}")

        train_start = time.time()

        for epoch in range(epochs):
            epoch_loss = 0.0
            epoch_samples = 0
            epoch_start = time.time()
            epoch_indices = list(range(len(train_tokenized)))
            random.shuffle(epoch_indices)

            log(f"\n{'='*50}")
            log(f"  [Epoch {epoch+1}/{epochs}]")
            log(f"{'='*50}")

            # Process in batches
            for step_idx in range(0, len(epoch_indices), batch_size):
                global_step += 1
                step_start = time.time()
                batch_indices = epoch_indices[step_idx:step_idx + batch_size]

                lr = lr_fn(global_step, total_steps, warmup, self.config["learning_rate"])
                for pg in optimizer.param_groups:
                    pg["lr"] = lr

                # Forward pass for each example in the micro-batch
                batch_loss = 0.0
                batch_tokens = 0
                for bi in batch_indices:
                    enc = train_tokenized[bi]
                    input_ids = enc["input_ids"].to(device)
                    attention_mask = enc["attention_mask"].to(device)
                    labels = input_ids.clone()
                    n_tokens = input_ids.shape[1]
                    batch_tokens += n_tokens

                    out = model(input_ids=input_ids, attention_mask=attention_mask, labels=labels)
                    loss = out.loss / (grad_accum * len(batch_indices))
                    loss.backward()

                    step_loss = out.loss.item()
                    batch_loss += step_loss
                    epoch_loss += step_loss
                    epoch_samples += 1

                    orig_idx = train_indices[bi] if bi < len(train_indices) else bi
                    cat = self.example_categories.get(orig_idx, "unknown")
                    self.metrics.add_example_loss(orig_idx, self.example_titles.get(orig_idx, ""), cat, step_loss)

                    del out, loss, input_ids, attention_mask, labels

                avg_batch_loss = batch_loss / len(batch_indices)

                # Gradient accumulation step
                accum_step = (global_step % grad_accum == 0) or (step_idx + batch_size >= len(epoch_indices))
                if accum_step:
                    last_grad_norm = torch.nn.utils.clip_grad_norm_(
                        [p for p in model.parameters() if p.requires_grad], max_norm=1.0
                    ).item()
                    optimizer.step()
                    optimizer.zero_grad()

                    # Gradient detail on accumulation steps
                    if global_step % 20 == 0:
                        try:
                            self.metrics.add_grad_detail(global_step, collect_gradient_stats(model))
                        except Exception:
                            pass

                step_elapsed = time.time() - step_start
                mem_mb = get_gpu_mem_mb()
                self.metrics.add_step(global_step, avg_batch_loss, lr, last_grad_norm, mem_mb, step_elapsed, batch_tokens)

                # Log — always show last_grad_norm so it never shows stale 0.0
                if global_step <= 5 or global_step % 10 == 0:
                    rolling = self.metrics.get_rolling_loss(50)
                    tok_s = batch_tokens / max(step_elapsed, 0.001)
                    opt_marker = " [OPT]" if accum_step else ""
                    log(f"  Step {global_step:>4}/{total_steps} | "
                        f"Loss: {avg_batch_loss:.4f} | Avg50: {rolling:.4f} | "
                        f"LR: {lr:.2e} | Grad: {last_grad_norm:.4f} | "
                        f"Mem: {mem_mb:.0f}MB | {tok_s:.0f} tok/s{opt_marker}")

                # Eval
                if global_step % eval_interval == 0 and val_tokenized:
                    val_loss = compute_val_loss(model, val_tokenized, device)
                    improved = val_loss < best_val_loss
                    marker = "improved!" if improved else "no improvement"
                    train_avg = epoch_loss / (step_idx + 1)
                    log(f"\n  >>> [Val] loss={val_loss:.4f} ({marker}) | "
                        f"train_avg={train_avg:.4f} | gap={train_avg - val_loss:.4f}")

                    self.metrics.epoch_val_losses.append((global_step, val_loss))

                    if improved:
                        best_val_loss = val_loss
                        patience_counter = 0
                        best_epoch = epoch
                        save_adapter(model, os.path.join(self.output_dir, "best"))
                    else:
                        patience_counter += 1
                        log(f"  >>> Patience: {patience_counter}/{patience}")
                        if patience_counter >= patience:
                            log(f"  >>> EARLY STOPPING at step {global_step}")
                            break
                    model.train()

            if patience_counter >= patience:
                break

            avg_epoch = epoch_loss / max(epoch_samples, 1)
            epoch_time = time.time() - epoch_start
            self.metrics.epoch_train_losses.append(avg_epoch)
            self.metrics.epoch_times.append(epoch_time)

            log(f"\n  [Epoch {epoch+1}] avg_loss={avg_epoch:.4f} | "
                f"time={epoch_time/60:.1f}min | best_val={best_val_loss:.4f}")

            hardest = self.metrics.get_hardest_examples(self.example_titles, 5)
            if hardest:
                log("  [Hardest examples]:")
                for h in hardest[:5]:
                    log(f"    #{h['index']} loss={h['avg_loss']:.3f} \"{h['title'][:60]}\"")

            easiest = self.metrics.get_easiest_examples(self.example_titles, 3)
            if easiest:
                log("  [Easiest examples]:")
                for e in easiest[:3]:
                    log(f"    #{e['index']} loss={e['avg_loss']:.3f} \"{e['title'][:60]}\"")

            # Category breakdown
            cats = self.metrics.get_category_breakdown()
            if cats:
                log("  [Per-category avg loss]:")
                for cat, info in sorted(cats.items(), key=lambda x: -x[1]["avg_loss"]):
                    log(f"    {cat:15s}: {info['avg_loss']:.4f} ({info['count']} samples)")

            # Checkpoint
            save_adapter(model, os.path.join(self.output_dir, f"checkpoint-epoch{epoch+1}"))
            log(f"  [Checkpoint] epoch {epoch+1} saved")

        # ---- Final ----
        self.metrics.train_time = time.time() - train_start
        self.metrics.total_time = time.time() - total_start

        log("\n[Final] Saving final model + tokenizer...")
        final_dir = os.path.join(self.output_dir, "final")
        save_adapter(model, final_dir)
        tokenizer.save_pretrained(final_dir)

        report = generate_report(self.config, self.metrics, data_info, model_info, self.example_titles)
        report_path = os.path.join(self.output_dir, REPORT_FILE)
        with open(report_path, "w") as f:
            json.dump(report, f, indent=2, default=str)

        del model, optimizer
        gc.collect()
        torch.cuda.empty_cache()

        banner("TRAINING COMPLETE")
        log(f"  Total time:      {self.metrics.total_time/60:.1f} minutes")
        log(f"  Best val loss:   {best_val_loss:.4f} (epoch {best_epoch+1})")
        log(f"  Final train loss: {self.metrics.step_losses[-1][1]:.4f}")
        log(f"  Report:          {report_path}")
        log(f"  Best adapter:    {self.output_dir}/best/")
        banner("Done")

        return report


# ======================================================================
# CLI
# ======================================================================

def main():
    parser = argparse.ArgumentParser(description="Sovereign Titan — Lambda Training")
    parser.add_argument("--data", "-d", nargs="+", default=None)
    parser.add_argument("--merge-existing", action="store_true")
    parser.add_argument("--output-dir", "-o", default="finetuned_models/regime_training")
    parser.add_argument("--base-model", default="Qwen/Qwen2.5-14B-Instruct")
    parser.add_argument("--epochs", type=int, default=3)
    parser.add_argument("--lr", type=float, default=2e-4)
    parser.add_argument("--max-length", type=int, default=6000)
    parser.add_argument("--lora-r", type=int, default=32)
    parser.add_argument("--lora-alpha", type=int, default=64)
    parser.add_argument("--batch-size", type=int, default=4)
    parser.add_argument("--grad-accum", type=int, default=2)
    parser.add_argument("--eval-steps", type=int, default=0)
    parser.add_argument("--resume-from", default=None,
                        help="Path to existing LoRA adapter to resume from")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    data_paths = args.data or []
    if not data_paths:
        # Try r4 combined data first, fall back to legacy regime data
        r4_combined = os.path.join(SCRIPT_DIR, "training_data", "r4_sft_combined.jsonl")
        regime = os.path.join(SCRIPT_DIR, "training_data", "regime_combined.jsonl")
        if os.path.exists(r4_combined):
            data_paths.append(r4_combined)
        elif os.path.exists(regime):
            data_paths.append(regime)
        else:
            log(f"ERROR: No training data found. Run: python3 build_training_data.py")
            sys.exit(1)

    if args.merge_existing:
        for ef in ["training_data/tool_calling_examples.jsonl",
                    "training_data/reasoning_examples.jsonl",
                    "training_data/coding_examples.jsonl",
                    "training_data/computer_control.jsonl"]:
            full = os.path.join(SCRIPT_DIR, ef)
            if os.path.exists(full):
                data_paths.append(full)

    config = {
        "base_model": args.base_model,
        "lora_r": args.lora_r, "lora_alpha": args.lora_alpha,
        "lora_dropout": 0.05,
        "lora_targets": ["q_proj", "v_proj", "k_proj", "o_proj",
                         "gate_proj", "up_proj", "down_proj"],
        "epochs": args.epochs, "batch_size": args.batch_size,
        "gradient_accumulation": args.grad_accum,
        "learning_rate": args.lr, "max_length": args.max_length,
        "warmup_steps": 50, "lr_scheduler": "cosine",
        "weight_decay": 0.01, "val_ratio": 0.10,
        "eval_steps": args.eval_steps or 0,
        "early_stopping_patience": 5,
    }

    trainer = DiagnosticTrainer(config, data_paths, args.output_dir, args.dry_run,
                                resume_from=args.resume_from)
    trainer.train()


if __name__ == "__main__":
    main()
