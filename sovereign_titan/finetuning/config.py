from __future__ import annotations

from typing import Any, Dict, List, Optional


class FineTuningConfig:
    """Configuration for fine-tuning."""

    def __init__(self,
                 method: str = "lora",
                 base_model: str = "meta-llama/Llama-3.1-8B-Instruct",
                 output_dir: str = "./finetuned_model",
                 # Training params
                 epochs: int = 3,
                 batch_size: int = 4,
                 learning_rate: float = 2e-4,
                 warmup_steps: int = 100,
                 max_length: int = 2048,
                 # LoRA params
                 lora_r: int = 16,
                 lora_alpha: int = 32,
                 lora_dropout: float = 0.05,
                 target_modules: Optional[List[str]] = None):

        self.method = method  # lora, qlora, full
        self.base_model = base_model
        self.output_dir = output_dir
        self.epochs = epochs
        self.batch_size = batch_size
        self.learning_rate = learning_rate
        self.warmup_steps = warmup_steps
        self.max_length = max_length
        self.lora_r = lora_r
        self.lora_alpha = lora_alpha
        self.lora_dropout = lora_dropout
        self.target_modules = target_modules or ["q_proj", "v_proj", "k_proj", "o_proj"]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "method": self.method,
            "base_model": self.base_model,
            "output_dir": self.output_dir,
            "epochs": self.epochs,
            "batch_size": self.batch_size,
            "learning_rate": self.learning_rate,
            "lora_r": self.lora_r,
            "lora_alpha": self.lora_alpha
        }
