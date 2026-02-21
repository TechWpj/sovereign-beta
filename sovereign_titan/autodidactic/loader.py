"""Autodidactic Self-Learning System - TrainingExample and AutodidacticLoader."""
from __future__ import annotations

import json
import random
import re
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any, Dict, List, Optional

from sovereign_titan.utils.logging import INTERNAL_LOG

if TYPE_CHECKING:
    from sovereign_titan.physics.memory import HolographicMemory
    from sovereign_titan.physics.metabolism import MetabolicEngine


@dataclass
class TrainingExample:
    """Parsed training example from JSONL."""
    system: str
    user: str
    thought_process: str
    response: str
    metadata: Dict[str, Any] = field(default_factory=dict)

    # Extracted features
    energy_cost: Optional[float] = None
    complexity: Optional[float] = None
    entropy_level: Optional[float] = None
    metabolic_state: Optional[str] = None
    z3_used: bool = False
    holographic_used: bool = False


class AutodidacticLoader:
    """
    Autodidactic Self-Learning System.

    On startup, this loader:
    1. Scans for training data files (JSONL format)
    2. Parses the structured examples (system, user, thought_process, response)
    3. Integrates knowledge into Titan's subsystems:
       - Seeds HolographicMemory with thought patterns
       - Calibrates MetabolicEngine consumption rates
       - Loads PersonaEngine few-shot examples

    This is how Titan learns to think by studying how it should think.
    """

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.training_file = config.get("training_data_file", "titan_instruct_dataset.jsonl")
        self.alternate_files = config.get("alternate_files", [])
        self.embedding_batch_size = config.get("embedding_batch_size", 32)
        self.calibration_samples = config.get("calibration_samples", 50)
        self.persona_examples = config.get("persona_examples", 20)
        self.auto_load = config.get("auto_load_on_startup", True)

        # Loaded data
        self.examples: List[TrainingExample] = []
        self.load_stats: Dict[str, Any] = {}

        # Feature extractors
        self.energy_pattern = re.compile(
            r"Energy[:\s]+(\d+(?:\.\d+)?)\s*/\s*\d+|"
            r"Estimated Cost[:\s]+(\d+(?:\.\d+)?)\s*E|"
            r"Consumed[:\s]+(\d+(?:\.\d+)?)\s*E",
            re.IGNORECASE
        )
        self.complexity_pattern = re.compile(
            r"Complexity[:\s]+(\d+(?:\.\d+)?)|"
            r"Task Complexity[:\s]+(\d+(?:\.\d+)?)",
            re.IGNORECASE
        )
        self.entropy_pattern = re.compile(
            r"Entropy[:\s]+(\d+(?:\.\d+)?)",
            re.IGNORECASE
        )
        self.state_pattern = re.compile(
            r"State[:\s]+(\w+)|"
            r"MetabolicState\.(\w+)",
            re.IGNORECASE
        )

        INTERNAL_LOG.info("AutodidacticLoader", "Initialized", {
            "primary_file": self.training_file,
            "alternates": len(self.alternate_files)
        })

    def find_training_file(self) -> Optional[Path]:
        """Search for training data file in multiple locations."""
        search_paths = [
            Path("."),
            Path.home(),
            Path("/mnt/user-data/outputs"),
            Path("/mnt/user-data/uploads"),
            Path("./data"),
            Path("./training"),
        ]

        # Try primary file first
        all_files = [self.training_file] + self.alternate_files

        for filename in all_files:
            for base_path in search_paths:
                filepath = base_path / filename
                if filepath.exists():
                    INTERNAL_LOG.info("AutodidacticLoader", f"Found training file: {filepath}")
                    return filepath

        INTERNAL_LOG.warn("AutodidacticLoader", "No training file found", {
            "searched_files": all_files,
            "searched_paths": [str(p) for p in search_paths]
        })
        return None

    def parse_jsonl(self, filepath: Path) -> List[TrainingExample]:
        """Parse JSONL training file into TrainingExample objects."""
        examples = []
        errors = 0

        try:
            with open(filepath, "r", encoding="utf-8") as f:
                for line_num, line in enumerate(f, 1):
                    line = line.strip()
                    if not line:
                        continue

                    try:
                        data = json.loads(line)
                        example = self._parse_example(data, line_num)
                        if example:
                            examples.append(example)
                    except json.JSONDecodeError as e:
                        errors += 1
                        INTERNAL_LOG.warn("AutodidacticLoader",
                                         f"JSON parse error line {line_num}: {e}")
                    except Exception as e:
                        errors += 1
                        INTERNAL_LOG.warn("AutodidacticLoader",
                                         f"Parse error line {line_num}: {e}")

        except FileNotFoundError:
            INTERNAL_LOG.error("AutodidacticLoader", f"File not found: {filepath}")
            return []
        except Exception as e:
            INTERNAL_LOG.error("AutodidacticLoader", f"Read error: {e}")
            return []

        self.load_stats = {
            "file": str(filepath),
            "total_lines": line_num if 'line_num' in dir() else 0,
            "valid_examples": len(examples),
            "parse_errors": errors,
            "load_time": datetime.now().isoformat()
        }

        INTERNAL_LOG.info("AutodidacticLoader", f"Parsed {len(examples)} examples", self.load_stats)
        return examples

    def _parse_example(self, data: Dict[str, Any], line_num: int) -> Optional[TrainingExample]:
        """Parse a single JSON object into TrainingExample."""
        # Required fields
        system = data.get("system", "")
        user = data.get("user", "")
        thought_process = data.get("thought_process", "")
        response = data.get("response", "")

        # Must have at least user and response
        if not user or not response:
            return None

        # Create example
        example = TrainingExample(
            system=system,
            user=user,
            thought_process=thought_process,
            response=response,
            metadata={"line_num": line_num}
        )

        # Extract features from thought_process
        self._extract_features(example)

        return example

    def _extract_features(self, example: TrainingExample) -> None:
        """Extract metabolic and cognitive features from thought process."""
        thought = example.thought_process

        # Energy extraction
        energy_match = self.energy_pattern.search(thought)
        if energy_match:
            for group in energy_match.groups():
                if group:
                    example.energy_cost = float(group)
                    break

        # Complexity extraction
        complexity_match = self.complexity_pattern.search(thought)
        if complexity_match:
            for group in complexity_match.groups():
                if group:
                    example.complexity = float(group)
                    break

        # Entropy extraction
        entropy_match = self.entropy_pattern.search(thought)
        if entropy_match:
            example.entropy_level = float(entropy_match.group(1))

        # State extraction
        state_match = self.state_pattern.search(thought)
        if state_match:
            for group in state_match.groups():
                if group:
                    example.metabolic_state = group.upper()
                    break

        # Engine usage detection
        example.z3_used = "z3" in thought.lower() or "solver" in thought.lower()
        example.holographic_used = "holographic" in thought.lower() or "vector" in thought.lower()

    def load(self) -> bool:
        """
        Load and parse training data.

        Returns:
            True if data was loaded successfully
        """
        filepath = self.find_training_file()
        if not filepath:
            return False

        self.examples = self.parse_jsonl(filepath)
        return len(self.examples) > 0

    def seed_holographic_memory(self, memory: HolographicMemory) -> int:
        """
        Seed HolographicMemory with thought patterns from training.

        This teaches Titan HOW to think by embedding reasoning patterns.
        """
        seeded = 0

        for i, example in enumerate(self.examples):
            # Seed thought process patterns
            if example.thought_process:
                key = f"thought_pattern_{i:05d}"
                memory.store(key, example.thought_process, {
                    "type": "thought_pattern",
                    "user_query": example.user[:200],
                    "energy_cost": example.energy_cost,
                    "complexity": example.complexity,
                    "source": "autodidactic"
                })
                seeded += 1

            # Seed user-response associations
            if example.user and example.response:
                combined = f"QUERY: {example.user}\nRESPONSE: {example.response}"
                key = f"qa_pattern_{i:05d}"
                memory.store(key, combined, {
                    "type": "qa_pattern",
                    "z3_used": example.z3_used,
                    "holographic_used": example.holographic_used,
                    "source": "autodidactic"
                })
                seeded += 1

        INTERNAL_LOG.info("AutodidacticLoader", f"Seeded {seeded} patterns into HolographicMemory")
        return seeded

    def calibrate_metabolism(self, metabolism: MetabolicEngine) -> int:
        """
        Calibrate MetabolicEngine from training examples.

        Analyzes energy costs to learn consumption patterns.
        """
        # Collect examples with energy data
        energy_examples = [
            ex for ex in self.examples
            if ex.energy_cost is not None and ex.complexity is not None
        ]

        if not energy_examples:
            INTERNAL_LOG.warn("AutodidacticLoader", "No energy examples for calibration")
            return 0

        # Convert to format expected by metabolism.calibrate_from_examples
        calibration_data = [
            {
                "thought_process": ex.thought_process,
                "energy_cost": ex.energy_cost,
                "complexity": ex.complexity,
                "state": ex.metabolic_state
            }
            for ex in energy_examples[:self.calibration_samples]
        ]

        # Perform calibration
        calibrations = metabolism.calibrate_from_examples(calibration_data)

        # Additional: Extract task-type specific costs
        task_costs: Dict[str, List[float]] = defaultdict(list)

        for ex in energy_examples:
            # Categorize by response characteristics
            if ex.z3_used:
                task_costs["verification"].append(ex.energy_cost)
            if ex.holographic_used:
                task_costs["intuition"].append(ex.energy_cost)
            if "code" in ex.response.lower() or "```" in ex.response:
                task_costs["coding"].append(ex.energy_cost)
            if any(kw in ex.user.lower() for kw in ["explain", "what", "why", "how"]):
                task_costs["explanation"].append(ex.energy_cost)

        # Apply task-specific calibrations
        for task_type, costs in task_costs.items():
            if costs:
                avg_cost = sum(costs) / len(costs)
                # Infer complexity multiplier
                if ex.complexity and ex.complexity > 0:
                    implied_mult = (avg_cost - metabolism.base_consumption) / ex.complexity
                    metabolism.complexity_calibration[task_type] = max(10, implied_mult)
                    calibrations += 1

        INTERNAL_LOG.info("AutodidacticLoader", f"Metabolic calibration complete", {
            "calibrations": calibrations,
            "task_types": list(task_costs.keys())
        })

        return calibrations

    def get_persona_examples(self, count: Optional[int] = None) -> List[Dict[str, str]]:
        """
        Extract persona examples for few-shot prompting.

        Returns high-quality examples of the Titan persona.
        """
        count = count or self.persona_examples

        # Filter for good persona examples
        good_examples = []

        for ex in self.examples:
            # Quality criteria
            has_status_bar = "─────" in ex.response or "[█" in ex.response
            has_first_person = " I " in ex.response or "I'" in ex.response
            is_reasonable_length = 100 < len(ex.response) < 2000

            if has_status_bar and has_first_person and is_reasonable_length:
                good_examples.append({
                    "user": ex.user,
                    "thought_process": ex.thought_process,
                    "response": ex.response
                })

        # Sort by diversity (try to get variety)
        random.shuffle(good_examples)

        selected = good_examples[:count]

        INTERNAL_LOG.info("AutodidacticLoader", f"Selected {len(selected)} persona examples")
        return selected

    def get_reasoning_templates(self) -> Dict[str, str]:
        """Extract reasoning templates from thought processes."""
        templates = {
            "metabolic_check": "",
            "active_inference": "",
            "z3_verification": "",
            "holographic_recall": "",
            "energy_update": ""
        }

        # Find best examples of each template type
        for ex in self.examples:
            thought = ex.thought_process

            # Extract METABOLIC CHECK section
            if "[METABOLIC CHECK]" in thought and not templates["metabolic_check"]:
                match = re.search(r"\[METABOLIC CHECK\][^\[]+", thought, re.DOTALL)
                if match:
                    templates["metabolic_check"] = match.group(0).strip()

            # Extract ACTIVE INFERENCE section
            if "[ACTIVE INFERENCE]" in thought and not templates["active_inference"]:
                match = re.search(r"\[ACTIVE INFERENCE\][^\[]+", thought, re.DOTALL)
                if match:
                    templates["active_inference"] = match.group(0).strip()

            # Extract Z3 VERIFICATION section
            if "[Z3" in thought and not templates["z3_verification"]:
                match = re.search(r"\[Z3[^\]]*\][^\[]+", thought, re.DOTALL)
                if match:
                    templates["z3_verification"] = match.group(0).strip()

            # Extract HOLOGRAPHIC section
            if "[HOLOGRAPHIC" in thought and not templates["holographic_recall"]:
                match = re.search(r"\[HOLOGRAPHIC[^\]]*\][^\[]+", thought, re.DOTALL)
                if match:
                    templates["holographic_recall"] = match.group(0).strip()

            # Extract ENERGY UPDATE section
            if "[ENERGY UPDATE]" in thought and not templates["energy_update"]:
                match = re.search(r"\[ENERGY UPDATE\][^\[]+", thought, re.DOTALL)
                if match:
                    templates["energy_update"] = match.group(0).strip()

        INTERNAL_LOG.info("AutodidacticLoader", "Extracted reasoning templates", {
            "found": [k for k, v in templates.items() if v]
        })

        return templates

    def analyze_examples(self) -> Dict[str, Any]:
        """Analyze loaded examples for statistics."""
        if not self.examples:
            return {"error": "No examples loaded"}

        stats = {
            "total_examples": len(self.examples),
            "with_thought_process": sum(1 for ex in self.examples if ex.thought_process),
            "with_energy_cost": sum(1 for ex in self.examples if ex.energy_cost),
            "with_complexity": sum(1 for ex in self.examples if ex.complexity),
            "using_z3": sum(1 for ex in self.examples if ex.z3_used),
            "using_holographic": sum(1 for ex in self.examples if ex.holographic_used),
            "avg_user_length": sum(len(ex.user) for ex in self.examples) / len(self.examples),
            "avg_response_length": sum(len(ex.response) for ex in self.examples) / len(self.examples),
            "metabolic_states": {}
        }

        # Count metabolic states
        for ex in self.examples:
            if ex.metabolic_state:
                stats["metabolic_states"][ex.metabolic_state] = \
                    stats["metabolic_states"].get(ex.metabolic_state, 0) + 1

        # Energy statistics
        energy_values = [ex.energy_cost for ex in self.examples if ex.energy_cost]
        if energy_values:
            stats["energy_stats"] = {
                "min": min(energy_values),
                "max": max(energy_values),
                "mean": sum(energy_values) / len(energy_values),
                "count": len(energy_values)
            }

        return stats

    def get_load_stats(self) -> Dict[str, Any]:
        """Get statistics about loaded data."""
        return {
            **self.load_stats,
            "examples_loaded": len(self.examples),
            "analysis": self.analyze_examples() if self.examples else {}
        }
