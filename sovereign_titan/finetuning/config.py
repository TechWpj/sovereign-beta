from __future__ import annotations

from typing import Any, Dict, List, Optional


class FineTuningConfig:
    """Configuration for fine-tuning.

    All presets target Qwen2.5-14B-Instruct on Lambda Labs (NVIDIA A100/H100).
    Training uses CUDA with bf16, not DirectML.
    """

    def __init__(self,
                 method: str = "lora",
                 base_model: str = "Qwen/Qwen2.5-14B-Instruct",
                 output_dir: str = "./finetuned_models/tool_calling",
                 # Training params
                 epochs: int = 2,
                 batch_size: int = 2,
                 learning_rate: float = 2e-4,
                 warmup_steps: int = 50,
                 max_length: int = 6000,
                 weight_decay: float = 0.01,
                 lr_scheduler: str = "cosine",
                 early_stopping_patience: int = 10,
                 eval_steps: int = 20,
                 val_ratio: float = 0.10,
                 gradient_accumulation_steps: int = 4,
                 # LoRA params
                 lora_r: int = 8,
                 lora_alpha: int = 16,
                 lora_dropout: float = 0.10,
                 target_modules: Optional[List[str]] = None,
                 # Role params
                 role: str = "tool_calling",
                 format_type: str = "chatml",
                 # DPO-specific
                 beta: float = 0.1):

        self.method = method  # lora, qlora, full
        self.base_model = base_model
        self.output_dir = output_dir
        self.epochs = epochs
        self.batch_size = batch_size
        self.learning_rate = learning_rate
        self.warmup_steps = warmup_steps
        self.max_length = max_length
        self.weight_decay = weight_decay
        self.lr_scheduler = lr_scheduler
        self.early_stopping_patience = early_stopping_patience
        self.eval_steps = eval_steps
        self.val_ratio = val_ratio
        self.gradient_accumulation_steps = gradient_accumulation_steps
        self.lora_r = lora_r
        self.lora_alpha = lora_alpha
        self.lora_dropout = lora_dropout
        self.target_modules = target_modules or ["q_proj", "v_proj", "k_proj", "o_proj"]
        self.role = role
        self.format_type = format_type
        self.beta = beta

    @classmethod
    def tool_calling_preset(cls) -> "FineTuningConfig":
        """SFT preset for tool-calling / ReAct fine-tuning.

        Qwen2.5-14B-Instruct on Lambda Labs A100/H100 (80GB VRAM).
        14B in bf16 = ~28GB. With LoRA + optimizer: ~35GB total.
        batch_size=4, grad_accum=4 -> effective batch of 16.
        """
        return cls(
            method="lora",
            base_model="Qwen/Qwen2.5-14B-Instruct",
            output_dir="./finetuned_models/tool_calling",
            epochs=10,
            batch_size=4,
            learning_rate=2e-4,
            warmup_steps=20,
            max_length=6000,
            weight_decay=0.01,
            lr_scheduler="constant",
            early_stopping_patience=10,
            eval_steps=50,
            val_ratio=0.10,
            gradient_accumulation_steps=4,
            lora_r=32,
            lora_alpha=64,
            lora_dropout=0.05,
            target_modules=[
                "q_proj", "v_proj", "k_proj", "o_proj",
                "gate_proj", "up_proj", "down_proj",
            ],
            role="tool_calling",
            format_type="chatml",
        )

    @classmethod
    def reasoning_preset(cls) -> "FineTuningConfig":
        """SFT preset for reasoning / analysis fine-tuning.

        Same 14B base — single generalist model, just different training data.
        """
        return cls(
            method="lora",
            base_model="Qwen/Qwen2.5-14B-Instruct",
            output_dir="./finetuned_models/reasoning",
            epochs=10,
            batch_size=4,
            learning_rate=2e-4,
            warmup_steps=20,
            max_length=6000,
            weight_decay=0.01,
            lr_scheduler="constant",
            early_stopping_patience=10,
            eval_steps=30,
            val_ratio=0.10,
            gradient_accumulation_steps=4,
            lora_r=32,
            lora_alpha=64,
            lora_dropout=0.05,
            target_modules=[
                "q_proj", "v_proj", "k_proj", "o_proj",
                "gate_proj", "up_proj", "down_proj",
            ],
            role="reasoning",
            format_type="chatml",
        )

    @classmethod
    def coding_preset(cls) -> "FineTuningConfig":
        """SFT preset for coding / code-execution fine-tuning.

        Same 14B base — single generalist model.
        """
        return cls(
            method="lora",
            base_model="Qwen/Qwen2.5-14B-Instruct",
            output_dir="./finetuned_models/coding",
            epochs=10,
            batch_size=4,
            learning_rate=2e-4,
            warmup_steps=20,
            max_length=6000,
            weight_decay=0.01,
            lr_scheduler="constant",
            early_stopping_patience=10,
            eval_steps=20,
            val_ratio=0.10,
            gradient_accumulation_steps=4,
            lora_r=32,
            lora_alpha=64,
            lora_dropout=0.05,
            target_modules=[
                "q_proj", "v_proj", "k_proj", "o_proj",
                "gate_proj", "up_proj", "down_proj",
            ],
            role="coding",
            format_type="chatml",
        )

    @classmethod
    def combined_sft_preset(cls) -> "FineTuningConfig":
        """SFT preset for training on ALL roles combined (757 examples).

        Since we use a single generalist 14B model, this trains on
        tool_calling + reasoning + coding data together in one run.
        """
        return cls(
            method="lora",
            base_model="Qwen/Qwen2.5-14B-Instruct",
            output_dir="./finetuned_models/sft",
            epochs=8,
            batch_size=4,
            learning_rate=2e-4,
            warmup_steps=30,
            max_length=6000,
            weight_decay=0.01,
            lr_scheduler="cosine",
            early_stopping_patience=10,
            eval_steps=40,
            val_ratio=0.10,
            gradient_accumulation_steps=4,
            lora_r=32,
            lora_alpha=64,
            lora_dropout=0.05,
            target_modules=[
                "q_proj", "v_proj", "k_proj", "o_proj",
                "gate_proj", "up_proj", "down_proj",
            ],
            role="combined",
            format_type="chatml",
        )

    @classmethod
    def dpo_preset(cls) -> "FineTuningConfig":
        """DPO (Direct Preference Optimization) training preset.

        Runs AFTER SFT. Policy model = SFT model + new LoRA.
        Reference model = frozen SFT model.

        On A100 80GB: policy (28GB) + reference (28GB) = ~56GB base.
        With LoRA + optimizer: ~62GB total. batch_size=2 fits.

        Lower LR than SFT to avoid catastrophic forgetting.
        Fewer epochs — DPO converges faster.
        """
        return cls(
            method="lora",
            base_model="Qwen/Qwen2.5-14B-Instruct",
            output_dir="./finetuned_models/dpo",
            epochs=3,
            batch_size=2,
            learning_rate=5e-5,
            warmup_steps=10,
            max_length=6000,
            weight_decay=0.01,
            lr_scheduler="cosine",
            early_stopping_patience=5,
            eval_steps=30,
            val_ratio=0.10,
            gradient_accumulation_steps=4,
            lora_r=32,
            lora_alpha=64,
            lora_dropout=0.05,
            target_modules=[
                "q_proj", "v_proj", "k_proj", "o_proj",
                "gate_proj", "up_proj", "down_proj",
            ],
            role="dpo",
            format_type="chatml",
            beta=0.1,
        )

    @classmethod
    def for_role(cls, role: str) -> "FineTuningConfig":
        """Return the preset config for a given role name."""
        presets = {
            "tool_calling": cls.tool_calling_preset,
            "reasoning": cls.reasoning_preset,
            "coding": cls.coding_preset,
            "combined": cls.combined_sft_preset,
            "dpo": cls.dpo_preset,
        }
        factory = presets.get(role)
        if factory is None:
            raise ValueError(f"Unknown role: {role!r}. Choose from {list(presets)}")
        return factory()

    def to_dict(self) -> Dict[str, Any]:
        d = {
            "method": self.method,
            "base_model": self.base_model,
            "output_dir": self.output_dir,
            "epochs": self.epochs,
            "batch_size": self.batch_size,
            "learning_rate": self.learning_rate,
            "warmup_steps": self.warmup_steps,
            "max_length": self.max_length,
            "weight_decay": self.weight_decay,
            "lr_scheduler": self.lr_scheduler,
            "early_stopping_patience": self.early_stopping_patience,
            "eval_steps": self.eval_steps,
            "val_ratio": self.val_ratio,
            "gradient_accumulation_steps": self.gradient_accumulation_steps,
            "lora_r": self.lora_r,
            "lora_alpha": self.lora_alpha,
            "lora_dropout": self.lora_dropout,
            "target_modules": self.target_modules,
            "role": self.role,
            "format_type": self.format_type,
        }
        if self.role == "dpo":
            d["beta"] = self.beta
        return d
