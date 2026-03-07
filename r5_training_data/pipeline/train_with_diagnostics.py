"""Diagnostic Training Runner for Sovereign Titan.

Trains the unified Qwen2.5-14B-Instruct model using QLoRA (4-bit) with
comprehensive metric collection and real-time diagnostics.

Usage:
    python train_with_diagnostics.py
    python train_with_diagnostics.py --data training_data/regime/regime_all.jsonl
    python train_with_diagnostics.py --dry-run
    python train_with_diagnostics.py --merge-existing   # combine with existing training data

Hardware: AMD RX 7900 XT (20GB VRAM) via DirectML.
Model: Single Qwen2.5-14B-Instruct with role-based system prompts.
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
    """Collects all training diagnostics."""

    # Per-step metrics
    step_losses: list = field(default_factory=list)
    step_lrs: list = field(default_factory=list)
    step_grad_norms: list = field(default_factory=list)
    step_memory_mb: list = field(default_factory=list)
    step_times: list = field(default_factory=list)
    step_tokens_per_sec: list = field(default_factory=list)

    # Per-example loss tracking (for hardest/easiest)
    example_losses: dict = field(default_factory=lambda: collections.defaultdict(list))

    # Per-category loss tracking
    category_losses: dict = field(default_factory=lambda: collections.defaultdict(list))

    # Per-epoch metrics
    epoch_train_losses: list = field(default_factory=list)
    epoch_val_losses: list = field(default_factory=list)
    epoch_times: list = field(default_factory=list)

    # Gradient detail (sampled)
    grad_details: list = field(default_factory=list)

    # Timing
    data_load_time: float = 0.0
    train_time: float = 0.0
    total_time: float = 0.0

    def add_step(self, step: int, loss: float, lr: float, grad_norm: float,
                 mem_mb: float, elapsed: float, tokens: int = 0) -> None:
        self.step_losses.append((step, loss))
        self.step_lrs.append((step, lr))
        self.step_grad_norms.append((step, grad_norm))
        self.step_memory_mb.append((step, mem_mb))
        self.step_times.append((step, elapsed))
        if tokens > 0 and elapsed > 0:
            self.step_tokens_per_sec.append((step, tokens / elapsed))

    def add_grad_detail(self, step: int, details: dict) -> None:
        self.grad_details.append({"step": step, **details})

    def add_example_loss(self, example_idx: int, title: str, category: str,
                         loss: float) -> None:
        self.example_losses[example_idx].append(loss)
        self.category_losses[category].append(loss)

    def get_rolling_loss(self, window: int = 50) -> float:
        if not self.step_losses:
            return 0.0
        recent = [l for _, l in self.step_losses[-window:]]
        return sum(recent) / len(recent)

    def get_hardest_examples(self, example_titles: dict, n: int = 10) -> list:
        avg_losses = {}
        for idx, losses in self.example_losses.items():
            avg_losses[idx] = sum(losses) / len(losses)
        sorted_items = sorted(avg_losses.items(), key=lambda x: -x[1])
        result = []
        for idx, avg_loss in sorted_items[:n]:
            title = example_titles.get(idx, f"Example {idx}")
            result.append({"index": idx, "title": title, "avg_loss": round(avg_loss, 4)})
        return result

    def get_easiest_examples(self, example_titles: dict, n: int = 10) -> list:
        avg_losses = {}
        for idx, losses in self.example_losses.items():
            avg_losses[idx] = sum(losses) / len(losses)
        sorted_items = sorted(avg_losses.items(), key=lambda x: x[1])
        result = []
        for idx, avg_loss in sorted_items[:n]:
            title = example_titles.get(idx, f"Example {idx}")
            result.append({"index": idx, "title": title, "avg_loss": round(avg_loss, 4)})
        return result

    def get_category_breakdown(self) -> dict:
        result = {}
        for cat, losses in self.category_losses.items():
            result[cat] = {
                "count": len(losses),
                "avg_loss": round(sum(losses) / len(losses), 4),
                "min_loss": round(min(losses), 4),
                "max_loss": round(max(losses), 4),
            }
        return result


# ======================================================================
# DirectML-safe adapter saving (from train_specialist.py)
# ======================================================================

def save_adapter(model, save_dir: str) -> None:
    """Save PEFT adapter weights from GPU without moving the full model."""
    import torch
    from safetensors.torch import save_file

    os.makedirs(save_dir, exist_ok=True)
    adapter_state = {}
    for name, param in model.named_parameters():
        if param.requires_grad:
            adapter_state[name] = param.detach().cpu()

    save_file(adapter_state, os.path.join(save_dir, "adapter_model.safetensors"))
    model.peft_config["default"].save_pretrained(save_dir)


# ======================================================================
# Learning rate schedules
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
# GPU memory helpers
# ======================================================================

def get_gpu_memory_mb() -> float:
    """Get current GPU memory usage in MB."""
    try:
        import torch
        if torch.cuda.is_available():
            return torch.cuda.memory_allocated() / 1024 / 1024
    except Exception:
        pass
    # DirectML fallback: use psutil for total process memory
    try:
        import psutil
        proc = psutil.Process(os.getpid())
        return proc.memory_info().rss / 1024 / 1024
    except Exception:
        return 0.0


def get_gpu_memory_reserved_mb() -> float:
    """Get reserved GPU memory in MB."""
    try:
        import torch
        if torch.cuda.is_available():
            return torch.cuda.memory_reserved() / 1024 / 1024
    except Exception:
        pass
    return 0.0


# ======================================================================
# Data loading
# ======================================================================

def load_training_data(data_paths: list[str]) -> list[dict]:
    """Load JSONL training data from one or more files.

    Returns list of dicts with 'messages', and optionally 'category', 'title'.
    """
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
                ex = json.loads(line)
                examples.append(ex)
                count += 1
        log(f"  Loaded {count} examples from {os.path.basename(path)}")
    return examples


def compute_token_stats(tokenizer, examples: list[dict],
                        format_type: str) -> dict:
    """Compute token length statistics for the dataset."""
    from sovereign_titan.finetuning.formatter import DatasetFormatter

    lengths = []
    for ex in examples:
        if "messages" in ex:
            text = DatasetFormatter.format_conversation(
                ex["messages"], format_type=format_type,
            )
        elif "text" in ex:
            text = ex["text"]
        else:
            continue
        tokens = tokenizer(text, truncation=False, return_tensors="pt")
        lengths.append(tokens["input_ids"].shape[1])

    if not lengths:
        return {"avg": 0, "min": 0, "max": 0, "median": 0, "total": 0}

    lengths.sort()
    median = lengths[len(lengths) // 2]
    return {
        "avg": round(sum(lengths) / len(lengths), 1),
        "min": min(lengths),
        "max": max(lengths),
        "median": median,
        "total": sum(lengths),
        "count": len(lengths),
    }


# ======================================================================
# Validation
# ======================================================================

def compute_val_loss(model, val_tokenized: list, device) -> float:
    """Compute average loss on the validation set."""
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


def compute_per_example_val_loss(model, val_tokenized: list, device) -> list[float]:
    """Compute loss for each individual validation example."""
    import torch
    losses = []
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
            losses.append(outputs.loss.item())
            del outputs, input_ids, attention_mask, labels
    return losses


# ======================================================================
# Gradient analysis
# ======================================================================

def collect_gradient_stats(model) -> dict:
    """Collect gradient statistics grouped by layer type."""
    import torch

    stats = {"lora": [], "attention": [], "mlp": [], "other": []}

    for name, param in model.named_parameters():
        if param.requires_grad and param.grad is not None:
            grad = param.grad.detach().float().cpu()
            grad_abs = grad.abs()

            entry = {
                "name": name,
                "mean": grad.mean().item(),
                "std": grad.std().item(),
                "max": grad_abs.max().item(),
                "norm": grad.norm().item(),
            }

            if "lora" in name:
                stats["lora"].append(entry)
            elif "attn" in name or "attention" in name:
                stats["attention"].append(entry)
            elif "mlp" in name or "gate" in name or "up_proj" in name or "down_proj" in name:
                stats["mlp"].append(entry)
            else:
                stats["other"].append(entry)

    # Aggregate per group
    summary = {}
    for group, entries in stats.items():
        if entries:
            norms = [e["norm"] for e in entries]
            means = [e["mean"] for e in entries]
            maxes = [e["max"] for e in entries]
            summary[group] = {
                "count": len(entries),
                "avg_norm": sum(norms) / len(norms),
                "avg_mean": sum(means) / len(means),
                "max_max": max(maxes),
            }

    return summary


# ======================================================================
# Report generation
# ======================================================================

def generate_report(config: dict, metrics: TrainingMetrics,
                    data_info: dict, model_info: dict,
                    example_titles: dict) -> dict:
    """Generate the full training report."""
    report = {
        "config": config,
        "data": data_info,
        "model_info": model_info,
        "training": {
            "total_steps": len(metrics.step_losses),
            "total_time_minutes": round(metrics.total_time / 60, 2),
            "data_load_time_sec": round(metrics.data_load_time, 2),
            "train_time_minutes": round(metrics.train_time / 60, 2),
            "best_val_loss": min([l for _, l in metrics.epoch_val_losses], default=None),
            "final_train_loss": metrics.step_losses[-1][1] if metrics.step_losses else None,
            "loss_curve": metrics.step_losses,
            "val_loss_curve": [(s, l) for s, l in metrics.epoch_val_losses],
            "gradient_norm_curve": metrics.step_grad_norms,
            "lr_curve": metrics.step_lrs,
            "memory_curve_mb": metrics.step_memory_mb,
            "tokens_per_sec_curve": metrics.step_tokens_per_sec,
            "per_epoch": [
                {
                    "epoch": i + 1,
                    "avg_train_loss": round(tl, 4),
                    "val_loss": round(vl, 4) if vl else None,
                    "time_minutes": round(et / 60, 2),
                    "train_val_gap": round(tl - vl, 4) if vl else None,
                }
                for i, (tl, (_, vl), et) in enumerate(zip(
                    metrics.epoch_train_losses,
                    metrics.epoch_val_losses if metrics.epoch_val_losses else [(0, None)] * len(metrics.epoch_train_losses),
                    metrics.epoch_times,
                ))
            ],
            "hardest_examples": metrics.get_hardest_examples(example_titles),
            "easiest_examples": metrics.get_easiest_examples(example_titles),
            "gradient_details": metrics.grad_details[-10:],
        },
        "per_category": metrics.get_category_breakdown(),
        "convergence_analysis": _analyze_convergence(metrics),
    }
    return report


def _analyze_convergence(metrics: TrainingMetrics) -> dict:
    """Analyze loss trends for convergence."""
    losses = [l for _, l in metrics.step_losses]
    if len(losses) < 20:
        return {"status": "too_few_steps", "trend": "unknown"}

    # Compare first 10% vs last 10%
    n = len(losses)
    first_chunk = losses[:n // 10]
    last_chunk = losses[-n // 10:]
    first_avg = sum(first_chunk) / len(first_chunk)
    last_avg = sum(last_chunk) / len(last_chunk)

    improvement = (first_avg - last_avg) / first_avg * 100

    # Check for plateau (last 20% has < 2% change)
    late_chunk = losses[-n // 5:]
    if len(late_chunk) > 5:
        late_start = sum(late_chunk[:len(late_chunk)//2]) / (len(late_chunk)//2)
        late_end = sum(late_chunk[len(late_chunk)//2:]) / (len(late_chunk) - len(late_chunk)//2)
        plateau = abs(late_start - late_end) / max(late_start, 1e-8) < 0.02
    else:
        plateau = False

    status = "converged" if plateau else ("improving" if improvement > 5 else "stalled")

    return {
        "status": status,
        "initial_loss": round(first_avg, 4),
        "final_loss": round(last_avg, 4),
        "improvement_pct": round(improvement, 2),
        "plateau_detected": plateau,
    }


# ======================================================================
# Diagnostic Trainer
# ======================================================================

class DiagnosticTrainer:
    """Full training loop with comprehensive diagnostics."""

    def __init__(self, config: dict, data_paths: list[str],
                 output_dir: str, dry_run: bool = False):
        self.config = config
        self.data_paths = data_paths
        self.output_dir = output_dir
        self.dry_run = dry_run
        self.metrics = TrainingMetrics()
        self.example_titles = {}  # idx -> title string
        self.example_categories = {}  # idx -> category string

    def train(self) -> dict:
        """Execute the full training pipeline with diagnostics."""
        total_start = time.time()

        banner("Sovereign Titan — Diagnostic Training Run")
        log(f"  Model: {self.config['base_model']} (QLoRA 4-bit)")
        log(f"  Data: {', '.join(os.path.basename(p) for p in self.data_paths)}")
        log(f"  Output: {self.output_dir}")
        log(f"  GPU: AMD RX 7900 XT (20GB) via DirectML")

        # ---- Step 1: Load data ----
        data_start = time.time()
        log("\n[Data] Loading training data...")
        all_examples = load_training_data(self.data_paths)
        total_count = len(all_examples)
        log(f"[Data] Total: {total_count} examples")

        if total_count == 0:
            log("ERROR: No training data found!")
            return {}

        # Build example metadata index
        for i, ex in enumerate(all_examples):
            # Try to get title from the example
            if "messages" in ex:
                for msg in ex["messages"]:
                    if msg["role"] == "user":
                        self.example_titles[i] = msg["content"][:80]
                        break

        # Category distribution (from system prompts)
        role_counts = collections.Counter()
        for i, ex in enumerate(all_examples):
            if "messages" in ex:
                sys_msg = ex["messages"][0]["content"] if ex["messages"] else ""
                if "code execution capabilities" in sys_msg:
                    role_counts["coding"] += 1
                    self.example_categories[i] = "coding"
                elif "Excel at analysis" in sys_msg:
                    role_counts["reasoning"] += 1
                    self.example_categories[i] = "reasoning"
                else:
                    role_counts["tool_calling"] += 1
                    self.example_categories[i] = "tool_calling"

        log("[Data] Category distribution:")
        for role, count in role_counts.most_common():
            pct = count / total_count * 100
            log(f"  {role}: {count} ({pct:.1f}%)")

        # ---- Format and tokenize ----
        log(f"\n[Data] Formatting (chatml) and tokenizing...")
        import torch
        import torch_directml
        from transformers import AutoModelForCausalLM, AutoTokenizer
        from sovereign_titan.finetuning.formatter import DatasetFormatter

        tokenizer = AutoTokenizer.from_pretrained(
            self.config["base_model"], trust_remote_code=True,
        )
        if tokenizer.pad_token is None:
            tokenizer.pad_token = tokenizer.eos_token

        # Format all examples
        formatted_texts = []
        for ex in all_examples:
            if "messages" in ex:
                text = DatasetFormatter.format_conversation(
                    ex["messages"], format_type="chatml",
                )
                formatted_texts.append(text)
            elif "text" in ex:
                formatted_texts.append(ex["text"])

        # Token stats
        log("[Data] Computing token statistics...")
        token_lengths = []
        for text in formatted_texts:
            enc = tokenizer(text, truncation=False, return_tensors="pt")
            token_lengths.append(enc["input_ids"].shape[1])

        token_lengths.sort()
        token_stats = {
            "avg": round(sum(token_lengths) / len(token_lengths), 1),
            "min": min(token_lengths),
            "max": max(token_lengths),
            "median": token_lengths[len(token_lengths) // 2],
            "total": sum(token_lengths),
        }
        log(f"[Data] Token stats: avg={token_stats['avg']}, "
            f"min={token_stats['min']}, max={token_stats['max']}, "
            f"median={token_stats['median']}")

        # Tokenize with truncation
        max_length = self.config["max_length"]
        log(f"[Data] Tokenizing with max_length={max_length}...")
        tokenized = []
        for text in formatted_texts:
            enc = tokenizer(
                text, truncation=True, max_length=max_length,
                padding=False, return_tensors="pt",
            )
            tokenized.append(enc)

        # Train/val split (90/10)
        val_ratio = self.config.get("val_ratio", 0.10)
        indices = list(range(len(tokenized)))
        random.shuffle(indices)
        val_size = max(1, int(len(indices) * val_ratio))
        val_indices = set(indices[:val_size])
        train_indices = [i for i in range(len(tokenized)) if i not in val_indices]

        train_tokenized = [tokenized[i] for i in train_indices]
        val_tokenized = [tokenized[i] for i in sorted(val_indices)]

        log(f"[Data] Train/Val split: {len(train_tokenized)} / {len(val_tokenized)}")

        self.metrics.data_load_time = time.time() - data_start

        data_info = {
            "total_examples": total_count,
            "train_examples": len(train_tokenized),
            "val_examples": len(val_tokenized),
            "token_stats": token_stats,
            "role_distribution": dict(role_counts),
            "data_files": [os.path.basename(p) for p in self.data_paths],
        }

        if self.dry_run:
            log("\n[DRY RUN] Data pipeline validated successfully!")
            log(f"  Would train on {len(train_tokenized)} examples")
            log(f"  Sample text (first 200 chars): {formatted_texts[0][:200]}...")
            return {"data": data_info, "dry_run": True}

        # ---- Step 2: Load model ----
        log(f"\n[Model] Loading: {self.config['base_model']}...")
        dml = torch_directml.device()
        log(f"[Model] GPU: {torch_directml.device_name(0)}")

        model = AutoModelForCausalLM.from_pretrained(
            self.config["base_model"],
            torch_dtype=torch.float16,
            low_cpu_mem_usage=True,
            trust_remote_code=True,
        )
        log("[Model] Loaded on CPU")

        # Apply LoRA
        from peft import LoraConfig, get_peft_model

        # Auto-detect targets
        all_mod_names = {name for name, _ in model.named_modules()}
        targets = [t for t in self.config["lora_targets"]
                   if any(t in n for n in all_mod_names)]
        if not targets:
            targets = ["q_proj", "v_proj"]
            log(f"[Model] Fallback LoRA targets: {targets}")
        else:
            log(f"[Model] LoRA targets: {targets}")

        lora_config = LoraConfig(
            r=self.config["lora_r"],
            lora_alpha=self.config["lora_alpha"],
            target_modules=targets,
            lora_dropout=self.config["lora_dropout"],
            bias="none",
            task_type="CAUSAL_LM",
        )
        model = get_peft_model(model, lora_config)

        # Model info
        total_params = sum(p.numel() for p in model.parameters())
        trainable_params = sum(p.numel() for p in model.parameters() if p.requires_grad)
        model_info = {
            "total_params": f"{total_params / 1e9:.2f}B",
            "trainable_params": f"{trainable_params / 1e6:.1f}M",
            "trainable_pct": f"{trainable_params / total_params * 100:.3f}%",
            "lora_r": self.config["lora_r"],
            "lora_alpha": self.config["lora_alpha"],
            "lora_targets": targets,
        }
        log(f"[Model] Total params: {model_info['total_params']}, "
            f"Trainable: {model_info['trainable_params']} "
            f"({model_info['trainable_pct']})")

        # Enable gradient checkpointing
        model.enable_input_require_grads()
        model.gradient_checkpointing_enable()

        # Move to GPU
        log("[Model] Moving to GPU...")
        model = model.to(dml)
        log("[Model] On GPU")

        # ---- Step 3: Training loop ----
        log(f"\n[Train] Starting training loop...")
        model.train()
        os.makedirs(self.output_dir, exist_ok=True)

        optimizer = torch.optim.AdamW(
            [p for p in model.parameters() if p.requires_grad],
            lr=self.config["learning_rate"],
            weight_decay=self.config.get("weight_decay", 0.01),
        )

        lr_fn = cosine_lr if self.config.get("lr_scheduler", "cosine") == "cosine" else warmup_constant_lr
        grad_accum = self.config["gradient_accumulation"]
        epochs = self.config["epochs"]
        warmup_steps = self.config.get("warmup_steps", 50)
        steps_per_epoch = math.ceil(len(train_tokenized) / 1)  # batch_size=1
        total_steps = steps_per_epoch * epochs
        eval_interval = self.config.get("eval_steps", max(steps_per_epoch, 50))
        patience = self.config.get("early_stopping_patience", 5)

        best_val_loss = float("inf")
        patience_counter = 0
        best_epoch = -1
        global_step = 0

        log(f"[Train] {epochs} epochs, {steps_per_epoch} steps/epoch, "
            f"{total_steps} total steps")
        log(f"[Train] grad_accum={grad_accum}, eval_interval={eval_interval}, "
            f"patience={patience}, lr_schedule={self.config.get('lr_scheduler', 'cosine')}")

        train_start = time.time()

        for epoch in range(epochs):
            epoch_loss = 0.0
            epoch_start = time.time()

            # Shuffle training data
            epoch_indices = list(range(len(train_tokenized)))
            random.shuffle(epoch_indices)

            log(f"\n[Epoch {epoch + 1}/{epochs}] Starting...")

            for step_idx, train_i in enumerate(epoch_indices):
                global_step += 1
                step_start = time.time()

                # Update LR
                lr = lr_fn(global_step, total_steps, warmup_steps,
                           self.config["learning_rate"])
                for pg in optimizer.param_groups:
                    pg["lr"] = lr

                enc = train_tokenized[train_i]
                input_ids = enc["input_ids"].to(dml)
                attention_mask = enc["attention_mask"].to(dml)
                labels = input_ids.clone()
                n_tokens = input_ids.shape[1]

                outputs = model(
                    input_ids=input_ids,
                    attention_mask=attention_mask,
                    labels=labels,
                )
                loss = outputs.loss / grad_accum
                loss.backward()

                step_loss = outputs.loss.item()
                epoch_loss += step_loss

                # Track per-example loss
                orig_idx = train_indices[train_i] if train_i < len(train_indices) else train_i
                cat = self.example_categories.get(orig_idx, "unknown")
                self.metrics.add_example_loss(
                    orig_idx,
                    self.example_titles.get(orig_idx, ""),
                    cat, step_loss,
                )

                del outputs, loss, input_ids, attention_mask, labels

                # Gradient accumulation step
                grad_norm = 0.0
                if (step_idx + 1) % grad_accum == 0 or (step_idx + 1) == len(epoch_indices):
                    grad_norm = torch.nn.utils.clip_grad_norm_(
                        [p for p in model.parameters() if p.requires_grad],
                        max_norm=1.0,
                    ).item()
                    optimizer.step()
                    optimizer.zero_grad()
                    gc.collect()

                step_elapsed = time.time() - step_start
                mem_mb = get_gpu_memory_mb()

                # Record metrics
                self.metrics.add_step(
                    global_step, step_loss, lr, grad_norm,
                    mem_mb, step_elapsed, n_tokens,
                )

                # Detailed gradient stats (every 20 steps)
                if global_step % 20 == 0 and grad_norm > 0:
                    try:
                        grad_stats = collect_gradient_stats(model)
                        self.metrics.add_grad_detail(global_step, grad_stats)
                    except Exception:
                        pass

                # Console output
                if global_step <= 5 or global_step % 10 == 0:
                    rolling = self.metrics.get_rolling_loss(50)
                    tok_s = n_tokens / max(step_elapsed, 0.001)
                    log(f"  Step {global_step}/{total_steps} | "
                        f"Loss: {step_loss:.4f} | Avg50: {rolling:.4f} | "
                        f"LR: {lr:.2e} | Grad: {grad_norm:.4f} | "
                        f"Mem: {mem_mb:.0f}MB | {tok_s:.1f} tok/s")

                # Validation
                if global_step % eval_interval == 0 and val_tokenized:
                    val_loss = compute_val_loss(model, val_tokenized, dml)
                    train_avg = epoch_loss / (step_idx + 1)
                    gap = train_avg - val_loss

                    improved = val_loss < best_val_loss
                    marker = "improved ✓" if improved else "no improvement"
                    log(f"  [Val] val_loss={val_loss:.4f} ({marker}) | "
                        f"train_val_gap={gap:.4f}")

                    self.metrics.epoch_val_losses.append((global_step, val_loss))

                    if improved:
                        best_val_loss = val_loss
                        patience_counter = 0
                        best_epoch = epoch
                        try:
                            best_dir = os.path.join(self.output_dir, "best")
                            save_adapter(model, best_dir)
                            log(f"  [Val] Best model saved to {best_dir}")
                        except Exception as e:
                            log(f"  [Val] Save failed: {e}")
                    else:
                        patience_counter += 1
                        log(f"  [Val] Patience: {patience_counter}/{patience}")
                        if patience_counter >= patience:
                            log(f"  [Val] EARLY STOPPING at step {global_step}")
                            break

                    model.train()

            # Early stopping check
            if patience_counter >= patience:
                break

            # Epoch summary
            avg_epoch_loss = epoch_loss / len(epoch_indices)
            epoch_time = time.time() - epoch_start
            self.metrics.epoch_train_losses.append(avg_epoch_loss)
            self.metrics.epoch_times.append(epoch_time)

            # Ensure we have a val loss for this epoch
            if not val_tokenized:
                self.metrics.epoch_val_losses.append((global_step, None))

            log(f"\n  [Epoch {epoch + 1}] avg_loss={avg_epoch_loss:.4f} | "
                f"time={epoch_time / 60:.1f}min | best_val={best_val_loss:.4f}")

            # Report hardest examples
            hardest = self.metrics.get_hardest_examples(self.example_titles, 5)
            if hardest:
                log(f"  [Hardest] " + ", ".join(
                    f"#{h['index']} \"{h['title'][:40]}\" (loss={h['avg_loss']})"
                    for h in hardest[:3]
                ))

            # Save epoch checkpoint
            try:
                ckpt_dir = os.path.join(self.output_dir,
                                        f"checkpoint-epoch{epoch + 1}")
                save_adapter(model, ckpt_dir)
                log(f"  [Checkpoint] {ckpt_dir}")
            except Exception as e:
                log(f"  [Checkpoint] Save failed: {e}")

        # ---- Step 4: Final save ----
        self.metrics.train_time = time.time() - train_start
        self.metrics.total_time = time.time() - total_start

        log("\n[Final] Saving final model...")
        try:
            final_dir = os.path.join(self.output_dir, "final")
            save_adapter(model, final_dir)
            tokenizer.save_pretrained(final_dir)
            log(f"[Final] Saved to {final_dir}")
        except Exception as e:
            log(f"[Final] Save failed: {e}")

        # ---- Step 5: Generate report ----
        report = generate_report(
            self.config, self.metrics, data_info, model_info,
            self.example_titles,
        )

        report_path = os.path.join(self.output_dir, REPORT_FILE)
        with open(report_path, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, ensure_ascii=False, default=str)
        log(f"[Report] Saved to {report_path}")

        # Cleanup
        del model, optimizer
        gc.collect()

        banner("TRAINING COMPLETE")
        log(f"  Total time: {self.metrics.total_time / 60:.1f} minutes")
        log(f"  Best val loss: {best_val_loss:.4f} (epoch {best_epoch + 1})")
        log(f"  Final train loss: {self.metrics.step_losses[-1][1]:.4f}")
        log(f"  Report: {report_path}")
        log(f"  Diagnostics log: {LOG_FILE}")
        log(f"  Next: python merge_and_convert.py --role tool_calling")

        return report


# ======================================================================
# CLI
# ======================================================================

def main():
    parser = argparse.ArgumentParser(
        description="Sovereign Titan — Diagnostic Training Runner",
    )
    parser.add_argument(
        "--data", "-d",
        nargs="+",
        default=None,
        help="Path(s) to training data JSONL files. "
             "Default: training_data/regime/regime_all.jsonl",
    )
    parser.add_argument(
        "--merge-existing",
        action="store_true",
        help="Also include existing training data files",
    )
    parser.add_argument(
        "--output-dir", "-o",
        default="finetuned_models/regime_training",
        help="Output directory for checkpoints and report",
    )
    parser.add_argument(
        "--base-model",
        default="Qwen/Qwen2.5-14B-Instruct",
        help="Base model to fine-tune",
    )
    parser.add_argument(
        "--epochs", type=int, default=3,
    )
    parser.add_argument(
        "--lr", type=float, default=2e-4,
        help="Learning rate",
    )
    parser.add_argument(
        "--max-length", type=int, default=2048,
        help="Max sequence length",
    )
    parser.add_argument(
        "--lora-r", type=int, default=32,
    )
    parser.add_argument(
        "--lora-alpha", type=int, default=64,
    )
    parser.add_argument(
        "--grad-accum", type=int, default=8,
    )
    parser.add_argument(
        "--eval-steps", type=int, default=0,
        help="Eval interval (0 = once per epoch)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate data pipeline without training",
    )
    args = parser.parse_args()

    # Build data paths
    data_paths = args.data or []
    if not data_paths:
        regime_path = os.path.join(SCRIPT_DIR, "training_data", "regime",
                                   "regime_all.jsonl")
        if os.path.exists(regime_path):
            data_paths.append(regime_path)
        else:
            log(f"WARNING: {regime_path} not found. Run parse_training_regime.py first.")
            sys.exit(1)

    if args.merge_existing:
        existing_files = [
            "training_data/tool_calling_examples.jsonl",
            "training_data/reasoning_examples.jsonl",
            "training_data/coding_examples.jsonl",
            "training_data/computer_control.jsonl",
        ]
        for ef in existing_files:
            full = os.path.join(SCRIPT_DIR, ef)
            if os.path.exists(full):
                data_paths.append(full)

    # Build config
    config = {
        "base_model": args.base_model,
        "lora_r": args.lora_r,
        "lora_alpha": args.lora_alpha,
        "lora_dropout": 0.05,
        "lora_targets": ["q_proj", "v_proj", "k_proj", "o_proj",
                         "gate_proj", "up_proj", "down_proj"],
        "epochs": args.epochs,
        "batch_size": 1,
        "gradient_accumulation": args.grad_accum,
        "learning_rate": args.lr,
        "max_length": args.max_length,
        "warmup_steps": 50,
        "lr_scheduler": "cosine",
        "weight_decay": 0.01,
        "format": "chatml",
        "val_ratio": 0.10,
        "eval_steps": args.eval_steps,
        "early_stopping_patience": 5,
    }

    # If eval_steps is 0, it will be set per-epoch in the trainer
    if config["eval_steps"] == 0:
        # Will be computed after data load
        pass

    trainer = DiagnosticTrainer(
        config=config,
        data_paths=data_paths,
        output_dir=args.output_dir,
        dry_run=args.dry_run,
    )

    report = trainer.train()

    if report and not args.dry_run:
        log("\nTraining report summary:")
        log(f"  Steps: {report.get('training', {}).get('total_steps', 'N/A')}")
        log(f"  Time: {report.get('training', {}).get('total_time_minutes', 'N/A')} min")
        log(f"  Best val loss: {report.get('training', {}).get('best_val_loss', 'N/A')}")


if __name__ == "__main__":
    main()
