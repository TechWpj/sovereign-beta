from __future__ import annotations

import json
import logging
import os
from typing import Any, Callable, Dict, Optional

try:
    import torch
except ImportError:
    torch = None  # type: ignore[assignment]

from .config import FineTuningConfig
from .formatter import DatasetFormatter


class FineTuningPipeline:
    """
    Fine-tuning pipeline for LLMs.

    Supports:
    - LoRA (Low-Rank Adaptation)
    - QLoRA (Quantized LoRA)
    - Full fine-tuning

    Note: Requires additional dependencies (peft, trl, bitsandbytes)
    """

    def __init__(self, config: Optional[FineTuningConfig] = None):
        self.config = config or FineTuningConfig()
        self.logger = logging.getLogger("FineTuning")
        self.formatter = DatasetFormatter()

        # Training state
        self.model = None
        self.tokenizer = None
        self.trainer = None
        self.training_active = False

        # Check dependencies
        self._check_dependencies()

    def _check_dependencies(self) -> Dict[str, bool]:
        """Check required dependencies."""
        deps = {
            "transformers": False,
            "peft": False,
            "trl": False,
            "bitsandbytes": False,
            "datasets": False
        }

        try:
            import transformers  # noqa: F401
            deps["transformers"] = True
        except ImportError:
            pass

        try:
            import peft  # noqa: F401
            deps["peft"] = True
        except ImportError:
            pass

        try:
            import trl  # noqa: F401
            deps["trl"] = True
        except ImportError:
            pass

        try:
            import bitsandbytes  # noqa: F401
            deps["bitsandbytes"] = True
        except ImportError:
            pass

        try:
            import datasets  # noqa: F401
            deps["datasets"] = True
        except ImportError:
            pass

        self._deps = deps
        return deps

    def prepare_dataset(self, data_path: str, format_type: str = "chatml") -> Dict[str, Any]:
        """
        Prepare dataset for training.

        Args:
            data_path: Path to dataset file
            format_type: Output format (chatml, alpaca, llama)
        """
        try:
            raw_data = self.formatter.load_dataset(data_path)

            formatted_data = []
            for item in raw_data:
                # Handle different input formats
                if "messages" in item:
                    text = self.formatter.format_conversation(item["messages"], format_type)
                elif "instruction" in item:
                    messages = [
                        {"role": "user", "content": item["instruction"]},
                        {"role": "assistant", "content": item.get("output", item.get("response", ""))}
                    ]
                    text = self.formatter.format_conversation(messages, format_type)
                elif "prompt" in item and "completion" in item:
                    messages = [
                        {"role": "user", "content": item["prompt"]},
                        {"role": "assistant", "content": item["completion"]}
                    ]
                    text = self.formatter.format_conversation(messages, format_type)
                else:
                    text = str(item)

                formatted_data.append({"text": text})

            return {
                "success": True,
                "examples": len(formatted_data),
                "data": formatted_data
            }

        except Exception as e:
            return {"success": False, "error": str(e)}

    def train(self, dataset_path: str,
              config: Optional[FineTuningConfig] = None,
              callback: Optional[Callable[[Dict], None]] = None) -> Dict[str, Any]:
        """
        Run fine-tuning.

        Args:
            dataset_path: Path to training data
            config: Optional override config
            callback: Progress callback
        """
        config = config or self.config

        # Check dependencies
        if not self._deps.get("transformers") or not self._deps.get("peft"):
            return {
                "success": False,
                "error": "Missing dependencies. Install: pip install transformers peft trl bitsandbytes datasets"
            }

        try:
            from transformers import (
                AutoModelForCausalLM, AutoTokenizer, TrainingArguments,
                BitsAndBytesConfig
            )
            from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
            from trl import SFTTrainer
            import datasets

            self.training_active = True
            self.logger.info(f"Starting {config.method} fine-tuning on {config.base_model}")

            # Prepare dataset
            data_result = self.prepare_dataset(dataset_path)
            if not data_result["success"]:
                return data_result

            # Create HF dataset
            train_dataset = datasets.Dataset.from_list(data_result["data"])

            # Load tokenizer
            self.tokenizer = AutoTokenizer.from_pretrained(config.base_model)
            if self.tokenizer.pad_token is None:
                self.tokenizer.pad_token = self.tokenizer.eos_token

            # Load model with quantization for QLoRA
            if config.method == "qlora":
                bnb_config = BitsAndBytesConfig(
                    load_in_4bit=True,
                    bnb_4bit_quant_type="nf4",
                    bnb_4bit_compute_dtype=torch.float16,
                    bnb_4bit_use_double_quant=True
                )
                self.model = AutoModelForCausalLM.from_pretrained(
                    config.base_model,
                    quantization_config=bnb_config,
                    device_map="auto",
                    trust_remote_code=True
                )
                self.model = prepare_model_for_kbit_training(self.model)
            else:
                self.model = AutoModelForCausalLM.from_pretrained(
                    config.base_model,
                    device_map="auto",
                    torch_dtype=torch.float16,
                    trust_remote_code=True
                )

            # Apply LoRA if not full fine-tuning
            if config.method in ("lora", "qlora"):
                lora_config = LoraConfig(
                    r=config.lora_r,
                    lora_alpha=config.lora_alpha,
                    target_modules=config.target_modules,
                    lora_dropout=config.lora_dropout,
                    bias="none",
                    task_type="CAUSAL_LM"
                )
                self.model = get_peft_model(self.model, lora_config)
                self.model.print_trainable_parameters()

            # Training arguments
            training_args = TrainingArguments(
                output_dir=config.output_dir,
                num_train_epochs=config.epochs,
                per_device_train_batch_size=config.batch_size,
                learning_rate=config.learning_rate,
                warmup_steps=config.warmup_steps,
                logging_steps=10,
                save_steps=100,
                save_total_limit=3,
                fp16=True,
                gradient_checkpointing=True,
                report_to="none"
            )

            # Create trainer
            self.trainer = SFTTrainer(
                model=self.model,
                args=training_args,
                train_dataset=train_dataset,
                tokenizer=self.tokenizer,
                dataset_text_field="text",
                max_seq_length=config.max_length
            )

            # Train
            self.trainer.train()

            # Save
            self.trainer.save_model(config.output_dir)
            self.tokenizer.save_pretrained(config.output_dir)

            self.training_active = False

            return {
                "success": True,
                "output_dir": config.output_dir,
                "method": config.method,
                "epochs": config.epochs,
                "examples": len(train_dataset)
            }

        except Exception as e:
            self.training_active = False
            self.logger.error(f"Training failed: {e}")
            return {"success": False, "error": str(e)}

    def load_finetuned(self, model_path: str) -> Dict[str, Any]:
        """Load a fine-tuned model."""
        try:
            from transformers import AutoModelForCausalLM, AutoTokenizer
            from peft import PeftModel

            # Check if it's a LoRA adapter
            adapter_config_path = os.path.join(model_path, "adapter_config.json")

            if os.path.exists(adapter_config_path):
                # Load base model + adapter
                with open(adapter_config_path, 'r') as f:
                    adapter_config = json.load(f)

                base_model_name = adapter_config.get("base_model_name_or_path")

                base_model = AutoModelForCausalLM.from_pretrained(
                    base_model_name,
                    device_map="auto",
                    torch_dtype=torch.float16
                )

                self.model = PeftModel.from_pretrained(base_model, model_path)
            else:
                # Full model
                self.model = AutoModelForCausalLM.from_pretrained(
                    model_path,
                    device_map="auto",
                    torch_dtype=torch.float16
                )

            self.tokenizer = AutoTokenizer.from_pretrained(model_path)

            return {"success": True, "model_path": model_path}

        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_status(self) -> Dict[str, Any]:
        return {
            "training_active": self.training_active,
            "dependencies": self._deps,
            "config": self.config.to_dict() if self.config else None,
            "model_loaded": self.model is not None
        }
