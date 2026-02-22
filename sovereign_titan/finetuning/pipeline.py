from __future__ import annotations

import json
import logging
import os
import shutil
import subprocess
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
            from transformers import AutoModelForCausalLM, AutoTokenizer
            from peft import LoraConfig, get_peft_model

            self.training_active = True
            self.logger.info(f"Starting {config.method} fine-tuning on {config.base_model}")

            # Prepare dataset
            data_result = self.prepare_dataset(dataset_path)
            if not data_result["success"]:
                return data_result

            # Load tokenizer
            self.tokenizer = AutoTokenizer.from_pretrained(config.base_model)
            if self.tokenizer.pad_token is None:
                self.tokenizer.pad_token = self.tokenizer.eos_token

            # Detect device: CUDA > DirectML > CPU
            has_cuda = torch.cuda.is_available()
            has_directml = False
            dml_device = None
            try:
                import torch_directml
                has_directml = True
                dml_device = torch_directml.device()
                self.logger.info(f"DirectML GPU: {torch_directml.device_name(0)}")
            except ImportError:
                pass

            # Load model in fp16 on CPU first
            print("Loading base model...", flush=True)
            self.model = AutoModelForCausalLM.from_pretrained(
                config.base_model,
                torch_dtype=torch.float16,
                low_cpu_mem_usage=True,
                trust_remote_code=True
            )

            # Apply LoRA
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

            # Device selection: CUDA > DirectML > CPU
            device = torch.device("cpu")
            if has_cuda:
                try:
                    self.model.enable_input_require_grads()
                    self.model.gradient_checkpointing_enable()
                    self.model = self.model.to("cuda")
                    device = torch.device("cuda")
                    print("Training on CUDA GPU", flush=True)
                except RuntimeError:
                    self.model = self.model.cpu()
                    print("CUDA OOM, falling back to CPU", flush=True)
            elif has_directml:
                try:
                    self.model.enable_input_require_grads()
                    self.model.gradient_checkpointing_enable()
                    self.model = self.model.to(dml_device)
                    device = dml_device
                    print(f"Training on DirectML GPU: {torch_directml.device_name(0)}", flush=True)
                except RuntimeError as e:
                    self.model = self.model.cpu()
                    print(f"GPU OOM ({e}), falling back to CPU", flush=True)
            if device == torch.device("cpu"):
                print(f"Training on CPU ({torch.get_num_threads()} threads)", flush=True)

            # Tokenize dataset
            print("Tokenizing dataset...", flush=True)
            texts = [ex["text"] for ex in data_result["data"]]
            tokenized = []
            for text in texts:
                enc = self.tokenizer(
                    text, truncation=True, max_length=config.max_length,
                    padding=False, return_tensors="pt"
                )
                tokenized.append(enc)

            # Custom training loop (DirectML-compatible)
            self.model.train()

            # Collect trainable params — keep optimizer on CPU to save VRAM
            trainable_params = [p for p in self.model.parameters() if p.requires_grad]
            # Create CPU copies for optimizer (optimizer offloading)
            use_cpu_optimizer = (device != torch.device("cpu"))
            if use_cpu_optimizer:
                cpu_params = [p.data.float().cpu().requires_grad_(True) for p in trainable_params]
                optimizer = torch.optim.AdamW(cpu_params, lr=config.learning_rate)
                print(f"Optimizer offloaded to CPU ({len(trainable_params)} param groups)")
            else:
                optimizer = torch.optim.AdamW(trainable_params, lr=config.learning_rate)

            total_steps = len(tokenized) * config.epochs
            grad_accum = 4
            global_step = 0
            total_loss = 0.0

            # Linear warmup scheduler
            def get_lr(step):
                if step < config.warmup_steps:
                    return config.learning_rate * (step / max(config.warmup_steps, 1))
                return config.learning_rate

            print(f"Training: {config.epochs} epochs, {len(tokenized)} examples, "
                  f"{total_steps} steps, grad_accum={grad_accum}", flush=True)

            import gc

            for epoch in range(config.epochs):
                epoch_loss = 0.0
                for i, enc in enumerate(tokenized):
                    global_step += 1

                    # Update learning rate
                    lr = get_lr(global_step)
                    for pg in optimizer.param_groups:
                        pg['lr'] = lr

                    input_ids = enc["input_ids"].to(device)
                    attention_mask = enc["attention_mask"].to(device)
                    labels = input_ids.clone()

                    outputs = self.model(
                        input_ids=input_ids,
                        attention_mask=attention_mask,
                        labels=labels
                    )
                    loss = outputs.loss / grad_accum
                    loss.backward()

                    epoch_loss += outputs.loss.item()
                    total_loss += outputs.loss.item()

                    # Free forward pass memory
                    del outputs, loss, input_ids, attention_mask, labels

                    if (i + 1) % grad_accum == 0 or (i + 1) == len(tokenized):
                        if use_cpu_optimizer:
                            # Copy gradients from GPU to CPU optimizer params
                            for gpu_p, cpu_p in zip(trainable_params, cpu_params):
                                if gpu_p.grad is not None:
                                    cpu_p.grad = gpu_p.grad.float().cpu()
                                    gpu_p.grad = None  # Free GPU grad memory
                            optimizer.step()
                            optimizer.zero_grad()
                            # Copy updated weights back to GPU
                            for gpu_p, cpu_p in zip(trainable_params, cpu_params):
                                gpu_p.data.copy_(cpu_p.data.half().to(device))
                        else:
                            optimizer.step()
                            optimizer.zero_grad()
                        gc.collect()

                    if global_step % 5 == 0 or global_step <= 3:
                        avg = total_loss / global_step
                        print(f"  Step {global_step}/{total_steps} | "
                              f"Loss: {total_loss / global_step:.4f} | "
                              f"LR: {lr:.2e}", flush=True)

                    if callback:
                        callback({"step": global_step, "total": total_steps,
                                  "loss": epoch_loss / (i + 1), "epoch": epoch})

                    # Save checkpoint
                    if global_step % 100 == 0:
                        ckpt_dir = os.path.join(config.output_dir, f"checkpoint-{global_step}")
                        self.model.save_pretrained(ckpt_dir)
                        print(f"  Checkpoint saved: {ckpt_dir}", flush=True)

                avg_epoch = epoch_loss / len(tokenized)
                print(f"Epoch {epoch+1}/{config.epochs} complete | Avg loss: {avg_epoch:.4f}", flush=True)

            # Save final model
            self.model.save_pretrained(config.output_dir)
            self.tokenizer.save_pretrained(config.output_dir)

            self.training_active = False

            return {
                "success": True,
                "output_dir": config.output_dir,
                "method": config.method,
                "epochs": config.epochs,
                "examples": len(tokenized)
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

    # ------------------------------------------------------------------
    # Merge, Convert, Full Pipeline, Deploy
    # ------------------------------------------------------------------

    def merge_lora(self, adapter_path: str, output_path: str) -> Dict[str, Any]:
        """Merge LoRA adapters into the base model and save a full model.

        Args:
            adapter_path: Directory containing LoRA adapter weights.
            output_path: Where to save the merged full model.
        """
        try:
            from transformers import AutoModelForCausalLM, AutoTokenizer
            from peft import PeftModel

            self.logger.info("Merging LoRA adapters from %s", adapter_path)

            # Read adapter config to find base model
            adapter_cfg_path = os.path.join(adapter_path, "adapter_config.json")
            if not os.path.exists(adapter_cfg_path):
                return {"success": False, "error": f"No adapter_config.json found in {adapter_path}"}

            with open(adapter_cfg_path, "r") as f:
                adapter_cfg = json.load(f)
            base_model_name = adapter_cfg.get("base_model_name_or_path", self.config.base_model)

            # Load base model
            base_model = AutoModelForCausalLM.from_pretrained(
                base_model_name,
                device_map="cpu",  # Merge on CPU to avoid OOM
                torch_dtype=torch.float16 if torch else None,
                trust_remote_code=True,
            )

            # Load adapter
            model = PeftModel.from_pretrained(base_model, adapter_path)

            # Merge and unload adapter weights into base
            model = model.merge_and_unload()

            # Save
            os.makedirs(output_path, exist_ok=True)
            model.save_pretrained(output_path)

            tokenizer = AutoTokenizer.from_pretrained(adapter_path)
            tokenizer.save_pretrained(output_path)

            self.logger.info("Merged model saved to %s", output_path)
            return {"success": True, "output_path": output_path}

        except Exception as e:
            self.logger.error("LoRA merge failed: %s", e)
            return {"success": False, "error": str(e)}

    def convert_to_gguf(
        self,
        model_path: str,
        output_path: str,
        quantization: str = "q4_k_m",
    ) -> Dict[str, Any]:
        """Convert a HuggingFace model to GGUF format.

        Tries multiple conversion strategies:
        1. llama-cpp-python built-in converter (if available)
        2. llama.cpp convert_hf_to_gguf.py via subprocess
        3. Manual download of the conversion script

        Args:
            model_path: Path to the merged HuggingFace model directory.
            output_path: Path for the output GGUF file.
            quantization: Quantization level (e.g. q4_k_m, q5_k_m, q8_0, f16).
        """
        self.logger.info("Converting %s to GGUF (%s)", model_path, quantization)

        # Ensure output directory exists
        output_dir = os.path.dirname(output_path) or "."
        os.makedirs(output_dir, exist_ok=True)

        # Strategy 1: Try llama-cpp-python's built-in converter
        try:
            from llama_cpp import llama_model_quantize  # noqa: F401
            self.logger.info("Using llama-cpp-python built-in quantizer")
            # First convert to f16 GGUF, then quantize
            f16_path = output_path.replace(".gguf", ".f16.gguf")
            # Use the convert script bundled with llama-cpp-python
            convert_script = shutil.which("convert_hf_to_gguf") or shutil.which("convert-hf-to-gguf")
            if convert_script:
                result = subprocess.run(
                    [convert_script, model_path, "--outfile", f16_path, "--outtype", "f16"],
                    capture_output=True, text=True, timeout=3600,
                )
                if result.returncode == 0:
                    # Quantize
                    quant_result = subprocess.run(
                        ["llama-quantize", f16_path, output_path, quantization.upper()],
                        capture_output=True, text=True, timeout=3600,
                    )
                    if quant_result.returncode == 0:
                        # Clean up f16 intermediate
                        if os.path.exists(f16_path):
                            os.remove(f16_path)
                        return {"success": True, "output_path": output_path, "method": "llama-cpp-python"}
        except ImportError:
            pass
        except Exception as e:
            self.logger.debug("llama-cpp-python converter failed: %s", e)

        # Strategy 2: Try llama.cpp convert_hf_to_gguf.py via subprocess
        # Look for common installation paths
        convert_script_candidates = [
            shutil.which("convert_hf_to_gguf.py"),
            shutil.which("convert-hf-to-gguf.py"),
            os.path.expanduser("~/llama.cpp/convert_hf_to_gguf.py"),
            os.path.expanduser("~/llama.cpp/convert-hf-to-gguf.py"),
            "convert_hf_to_gguf.py",
        ]

        for script in convert_script_candidates:
            if script and os.path.exists(script):
                try:
                    self.logger.info("Using llama.cpp script: %s", script)
                    result = subprocess.run(
                        ["python", script, model_path, "--outfile", output_path, "--outtype", quantization],
                        capture_output=True, text=True, timeout=3600,
                    )
                    if result.returncode == 0:
                        return {"success": True, "output_path": output_path, "method": "llama.cpp-script"}
                    self.logger.debug("Script failed: %s", result.stderr[:500])
                except Exception as e:
                    self.logger.debug("Script %s failed: %s", script, e)

        # Strategy 3: Use transformers + gguf export if available
        try:
            result = subprocess.run(
                [
                    "python", "-m", "transformers.gguf",
                    "--model", model_path,
                    "--output", output_path,
                    "--quantization", quantization,
                ],
                capture_output=True, text=True, timeout=3600,
            )
            if result.returncode == 0:
                return {"success": True, "output_path": output_path, "method": "transformers-gguf"}
        except Exception as e:
            self.logger.debug("transformers gguf export failed: %s", e)

        return {
            "success": False,
            "error": (
                "Could not find a GGUF converter. Install llama.cpp and ensure "
                "convert_hf_to_gguf.py is on your PATH, or install llama-cpp-python "
                "with conversion support."
            ),
        }

    def full_pipeline(
        self,
        data_path: str,
        config: Optional[FineTuningConfig] = None,
        callback: Optional[Callable[[Dict], None]] = None,
    ) -> Dict[str, Any]:
        """Run the complete fine-tuning pipeline: train -> merge -> convert -> validate.

        Args:
            data_path: Path to the training JSONL file.
            config: Optional training config override.
            callback: Optional progress callback receiving dicts like
                      {"stage": "training", "progress": 0.5, "message": "..."}.

        Returns:
            Dict with keys: success, stages (per-stage results),
            validation_report, gguf_path.
        """
        config = config or self.config
        stages: Dict[str, Any] = {}

        def _notify(stage: str, progress: float, message: str) -> None:
            if callback:
                callback({"stage": stage, "progress": progress, "message": message})
            self.logger.info("[%s] %s", stage, message)

        # 1. Train with LoRA
        _notify("training", 0.0, "Starting LoRA fine-tuning...")
        train_result = self.train(data_path, config, callback)
        stages["training"] = train_result
        if not train_result.get("success"):
            return {"success": False, "stages": stages, "error": train_result.get("error")}
        _notify("training", 1.0, "Training complete.")

        adapter_path = config.output_dir
        merged_path = os.path.join(config.output_dir, "merged")
        gguf_path = os.path.join(config.output_dir, "model.gguf")

        # 2. Merge LoRA adapters
        _notify("merge", 0.0, "Merging LoRA adapters into base model...")
        merge_result = self.merge_lora(adapter_path, merged_path)
        stages["merge"] = merge_result
        if not merge_result.get("success"):
            return {"success": False, "stages": stages, "error": merge_result.get("error")}
        _notify("merge", 1.0, "Merge complete.")

        # 3. Convert to GGUF
        _notify("convert", 0.0, "Converting to GGUF format...")
        convert_result = self.convert_to_gguf(merged_path, gguf_path)
        stages["convert"] = convert_result
        if not convert_result.get("success"):
            # Conversion failure is non-fatal — the merged HF model still works
            _notify("convert", 1.0, f"GGUF conversion failed: {convert_result.get('error')}. Merged HF model is still available at {merged_path}.")
            gguf_path = None
        else:
            _notify("convert", 1.0, "GGUF conversion complete.")

        # 4. Validate
        _notify("validation", 0.0, "Running validation suite...")
        try:
            from .validator import TrainingValidator
            from sovereign_titan import settings

            threshold = getattr(settings, "TITAN_VALIDATION_THRESHOLD", 0.8)

            # Try to load the merged model for validation
            load_result = self.load_finetuned(merged_path)
            if load_result.get("success"):
                validator = TrainingValidator(
                    model=self.model,
                    tokenizer=self.tokenizer,
                    threshold=threshold,
                )
                report = validator.run_all()
                stages["validation"] = report.to_dict()
            else:
                stages["validation"] = {"error": "Could not load model for validation", "approved": False}
                report = None
        except Exception as e:
            self.logger.error("Validation failed: %s", e)
            stages["validation"] = {"error": str(e), "approved": False}
            report = None
        _notify("validation", 1.0, "Validation complete.")

        return {
            "success": True,
            "stages": stages,
            "validation_report": stages.get("validation"),
            "gguf_path": gguf_path,
            "merged_path": merged_path,
            "approved": stages.get("validation", {}).get("approved", False),
        }

    def deploy(
        self,
        gguf_path: str,
        backup: bool = True,
        fleet: Any = None,
        fleet_role: str = "tool_calling",
    ) -> Dict[str, Any]:
        """Deploy a validated GGUF model.

        If a ModelFleet instance is provided, performs a hot-swap of the
        specified specialist role without restarting the server. Otherwise
        falls back to the file-copy approach.

        Args:
            gguf_path: Path to the new GGUF file.
            backup: If True, rename the current model to *.backup.gguf first.
            fleet: Optional ModelFleet instance for hot-swap deployment.
            fleet_role: Fleet specialist role to swap (default 'tool_calling').

        Returns:
            Dict with success status and details.
        """
        from sovereign_titan import settings

        if not os.path.exists(gguf_path):
            return {"success": False, "error": f"GGUF file not found: {gguf_path}"}

        # Hot-swap via fleet if available
        if fleet is not None:
            self.logger.info(
                "Hot-swapping fleet specialist [%s] with %s", fleet_role, gguf_path,
            )
            result = fleet.swap_specialist(fleet_role, gguf_path)
            if result.get("success"):
                result["message"] = (
                    f"Model hot-swapped for [{fleet_role}] — no restart needed."
                )
            return result

        # Legacy file-copy deploy
        current_model_path = settings.TITAN_MODEL_PATH
        if not current_model_path:
            return {
                "success": False,
                "error": (
                    "TITAN_MODEL_PATH is not set. Set it to the path of your "
                    "current GGUF model file before deploying."
                ),
            }

        try:
            # Backup current model
            backup_path = None
            if backup and os.path.exists(current_model_path):
                backup_path = current_model_path + ".backup"
                self.logger.info("Backing up current model to %s", backup_path)
                shutil.copy2(current_model_path, backup_path)

            # Copy new model
            self.logger.info("Deploying new model from %s to %s", gguf_path, current_model_path)
            shutil.copy2(gguf_path, current_model_path)

            return {
                "success": True,
                "deployed_from": gguf_path,
                "deployed_to": current_model_path,
                "backup": backup_path,
                "message": (
                    "Model deployed successfully. Restart the Sovereign Titan "
                    "server for the new model to take effect."
                ),
            }

        except Exception as e:
            self.logger.error("Deployment failed: %s", e)
            return {"success": False, "error": str(e)}

    def get_status(self) -> Dict[str, Any]:
        return {
            "training_active": self.training_active,
            "dependencies": self._deps,
            "config": self.config.to_dict() if self.config else None,
            "model_loaded": self.model is not None
        }
