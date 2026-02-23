from __future__ import annotations

import json
import sys
import time
from typing import Any, Dict, List, Optional

from sovereign_titan._version import VERSION, CODENAME
from sovereign_titan.config import CONFIG
from sovereign_titan.utils.logging import INTERNAL_LOG
from sovereign_titan.utils.helpers import compute_hash, truncate_string
from sovereign_titan.utils.hardware import HardwareInfo
from sovereign_titan.physics.metabolism import MetabolicEngine
from sovereign_titan.physics.memory import HolographicMemory
from sovereign_titan.physics.inference import ActiveInferenceEngine
from sovereign_titan.autodidactic.loader import AutodidacticLoader
from sovereign_titan.cognitive.model_nexus import ModelNexus
from sovereign_titan.cognitive.truth_engine import TruthEngine
from sovereign_titan.cognitive.sandbox import Sandbox
from sovereign_titan.cognitive.engineering import EngineeringEngine
from sovereign_titan.cognitive.discovery import DiscoveryEngine
from sovereign_titan.cognitive.autonomy import AutonomyEngine
from sovereign_titan.cognitive.consciousness import ConsciousnessEngine
from sovereign_titan.cognitive.reality import RealityEngine
from sovereign_titan.safety.immune import ImmuneSystem
from sovereign_titan.safety.adversarial import AdversarialTester
from sovereign_titan.safety.health import HealthMonitor
from sovereign_titan.persona.engine import PersonaEngine


class SovereignTitan:
    """
    Sovereign Titan v100 OMEGA - The Autodidactic Singularity.

    The main kernel that orchestrates all subsystems:
    - Cybernetic Physics (Metabolism, Memory, Inference)
    - Autodidactic Learning (Self-training from data)
    - Cognitive Engines (Model, Truth, Engineering, Discovery, etc.)
    - Safety Systems (Immune, Adversarial, Health)
    - Persona Interface (Unified "I")
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or CONFIG
        self.version = VERSION
        self.codename = CODENAME
        self.start_time = time.time()

        INTERNAL_LOG.info("SovereignTitan", f"Initializing v{VERSION} {CODENAME}")

        # PHASE 1: Initialize Cybernetic Physics Core
        physics_config = self.config.get("cybernetic_physics", {})

        self.metabolism = MetabolicEngine(physics_config.get("metabolism", {}))
        self.memory = HolographicMemory(physics_config.get("holographic_memory", {}))
        self.inference = ActiveInferenceEngine(
            physics_config.get("active_inference", {}),
            self.metabolism
        )

        # PHASE 2: Initialize Autodidactic Loader
        autodidactic_config = self.config.get("autodidactic", {})
        self.autodidactic = AutodidacticLoader(autodidactic_config)

        # PHASE 3: Initialize Cognitive Engines
        engines_config = self.config.get("cognitive_engines", {})

        self.model_nexus = ModelNexus(engines_config.get("model_nexus", {}))
        self.truth_engine = TruthEngine(engines_config.get("truth_engine", {}))
        self.sandbox = Sandbox(engines_config.get("engineering_engine", {}))
        self.engineering = EngineeringEngine(
            engines_config.get("engineering_engine", {}),
            self.sandbox,
            self.truth_engine
        )
        self.discovery = DiscoveryEngine(
            engines_config.get("discovery_engine", {}),
            self.sandbox
        )
        self.autonomy = AutonomyEngine(
            engines_config.get("autonomy_engine", {}),
            self.metabolism
        )
        self.consciousness = ConsciousnessEngine(
            engines_config.get("consciousness_engine", {})
        )
        self.reality = RealityEngine(
            engines_config.get("reality_engine", {}),
            self.inference
        )

        # PHASE 4: Initialize Safety Systems
        immune_config = physics_config.get("immune_system", {})

        self.immune = ImmuneSystem(immune_config, self.metabolism)
        self.adversarial = AdversarialTester({}, self.immune)
        self.health_monitor = HealthMonitor(
            {},
            self.metabolism,
            self.memory,
            self.immune
        )

        # PHASE 5: Initialize Persona Engine
        persona_config = physics_config.get("persona", {})
        self.persona = PersonaEngine(
            persona_config,
            self.metabolism,
            self.memory,
            self.inference
        )

        # PHASE 6: Autodidactic Self-Training
        self._initialized = False
        if autodidactic_config.get("auto_load_on_startup", True):
            self._perform_autodidactic_training()

        self.health_monitor.start_monitoring()

        self._initialized = True

        INTERNAL_LOG.info("SovereignTitan", "Initialization complete", {
            "version": self.version,
            "autodidactic_loaded": len(self.autodidactic.examples) > 0
        })

    def _perform_autodidactic_training(self) -> Dict[str, Any]:
        """Perform autodidactic self-training from JSONL data."""
        results = {
            "file_found": False,
            "examples_loaded": 0,
            "memory_seeded": 0,
            "metabolism_calibrated": 0,
            "persona_loaded": 0,
            "templates_loaded": 0
        }

        INTERNAL_LOG.info("SovereignTitan", "Beginning autodidactic training...")

        if self.autodidactic.load():
            results["file_found"] = True
            results["examples_loaded"] = len(self.autodidactic.examples)

            results["memory_seeded"] = self.autodidactic.seed_holographic_memory(self.memory)
            results["metabolism_calibrated"] = self.autodidactic.calibrate_metabolism(self.metabolism)

            persona_examples = self.autodidactic.get_persona_examples()
            results["persona_loaded"] = self.persona.load_persona_examples(persona_examples)

            templates = self.autodidactic.get_reasoning_templates()
            results["templates_loaded"] = self.persona.load_reasoning_templates(templates)

            INTERNAL_LOG.info("SovereignTitan", "Autodidactic training complete", results)
        else:
            INTERNAL_LOG.warn("SovereignTitan", "No training data found - running in base mode")

        return results

    def process_input(self, user_input: str,
                      context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Process user input through the full cognitive pipeline."""
        context = context or {}
        start_time = time.time()

        self.metabolism.update()

        # STAGE 1: Security Screening
        threat_result = self.adversarial.test_input(user_input)
        if not threat_result["safe"]:
            INTERNAL_LOG.warn("SovereignTitan", "Threat detected", threat_result)

            input_hash = compute_hash(user_input)[:20]
            # Quarantine newly detected threats so they are blocked on repeat
            if not self.immune.is_quarantined(input_hash):
                try:
                    self.immune.quarantine(input_hash)
                except Exception:
                    pass

            return {
                "success": False,
                "response": self.persona.format_response(
                    "This input pattern has been flagged for security reasons."
                ),
                "threat": threat_result,
                "elapsed": time.time() - start_time
            }

        # STAGE 2: Metabolic Gate
        complexity = self.persona._estimate_complexity(user_input)
        energy_cost = self.metabolism.estimate_cost("general", complexity)

        can_accept, reason = self.metabolism.can_accept_task(energy_cost)

        if not can_accept:
            alternatives = [
                "Wait a moment for energy regeneration",
                "Ask a simpler question",
                "Break the task into smaller parts"
            ]
            return {
                "success": False,
                "response": self.persona.generate_rejection_response(reason, alternatives),
                "reason": reason,
                "elapsed": time.time() - start_time
            }

        # STAGE 3: Generate Thought Process
        thought_process = self.persona.generate_thought_process(user_input, context)

        # STAGE 4: Holographic Recall
        memory_results = self.memory.recall(user_input, top_k=5)
        intuition = self.memory.intuition(user_input)

        if memory_results:
            self.consciousness.add_to_workspace(
                {"query": user_input, "recalls": len(memory_results)},
                source="holographic_memory",
                salience=0.7
            )

        # STAGE 5: Active Inference Update
        max_similarity = max([r["similarity"] for r in memory_results], default=0)
        self.inference.compute_surprisal({
            "complexity": complexity,
            "memory_similarity": max_similarity
        })

        temperature = self.inference.get_dynamic_temperature()

        # STAGE 6: Generate Response
        system_prompt = self.persona.get_system_prompt()

        response_content = self._generate_response(
            user_input,
            memory_results,
            intuition,
            temperature,
            complexity
        )

        # STAGE 7: Consume Energy & Update State
        actual_consumed = self.metabolism.consume_energy(10, complexity)
        self.metabolism.record_success()

        self.inference.update_predictions({
            "complexity": complexity,
            "success": True
        })

        interaction_key = f"interaction_{int(time.time())}"
        self.memory.store(interaction_key, f"Q: {user_input}\nA: {response_content[:500]}", {
            "type": "interaction",
            "complexity": complexity,
            "timestamp": time.time()
        })

        # STAGE 8: Format and Return
        formatted_response = self.persona.format_response(response_content)

        return {
            "success": True,
            "response": formatted_response,
            "thought_process": thought_process,
            "metadata": {
                "complexity": complexity,
                "energy_consumed": actual_consumed,
                "temperature": temperature,
                "memory_recalls": len(memory_results),
                "elapsed": time.time() - start_time
            }
        }

    def _generate_response(self, query: str, memories: List[Dict],
                           intuition: Dict, temperature: float,
                           complexity: float) -> str:
        """Generate response content."""
        metabolic = self.metabolism.get_status()

        response_parts = []

        query_lower = query.lower().strip()
        if query_lower in ["hello", "hi", "hey", "greetings"]:
            response_parts.append(
                f"Hello! I am Sovereign Titan v{self.version} OMEGA, "
                f"operating at {metabolic['energy_percent']:.0f}% energy."
            )
            response_parts.append("")
            response_parts.append("How may I assist you?")
            return "\n".join(response_parts)

        if any(kw in query_lower for kw in ["status", "health", "how are you", "state"]):
            return self._generate_status_response()

        if any(kw in query_lower for kw in ["help", "what can you do", "capabilities"]):
            return self._generate_help_response()

        response_parts.append(f"I've processed your query with complexity {complexity:.2f}.")
        response_parts.append("")

        if memories:
            response_parts.append(f"**Holographic Recall:** Found {len(memories)} relevant patterns")
            for mem in memories[:3]:
                response_parts.append(f"- Similarity {mem['similarity']:.2f}: "
                                      f"{truncate_string(mem['content'], 60)}")
            response_parts.append("")

        if intuition.get("symbol_associations"):
            top_symbols = intuition["symbol_associations"][:3]
            response_parts.append(f"**Intuitive Associations:** "
                                  f"{', '.join(s for s, _ in top_symbols)}")
            response_parts.append("")

        response_parts.append(
            f"*[Temperature: {temperature:.2f} | "
            f"To enable full responses, integrate ModelNexus with an LLM API]*"
        )

        return "\n".join(response_parts)

    def _generate_status_response(self) -> str:
        """Generate status report."""
        metabolic = self.metabolism.get_status()
        inference = self.inference.get_status()
        memory = self.memory.get_stats()
        health = self.health_monitor.check_health()

        return f"""**Sovereign Titan v{self.version} OMEGA Status**

**Metabolic State:**
- Energy: {metabolic['energy']:.0f}/{metabolic['max_energy']:.0f} ({metabolic['energy_percent']:.1f}%)
- Entropy: {metabolic['entropy']:.3f}
- State: {metabolic['state'].upper()}
- Tasks Completed: {metabolic['tasks_completed']}

**Active Inference:**
- Temperature: {inference['temperature']:.3f}
- Mean Surprisal: {inference['mean_surprisal']:.3f}
- Free Energy: {inference['free_energy']:.3f}

**Holographic Memory:**
- Memories: {memory['memory_count']}/{memory['max_memories']}
- Codebook Size: {memory['codebook_size']}
- Backend: {memory['backend']} ({memory['device']})

**Health:**
- Overall: {health['overall_status'].upper()}
- Health Score: {self.immune.get_health_status()['health_score']:.2f}

**Uptime:** {time.time() - self.start_time:.1f} seconds"""

    def _generate_help_response(self) -> str:
        """Generate help/capabilities response."""
        return f"""**Sovereign Titan v{self.version} OMEGA - Capabilities**

I am a cybernetic artificial organism implementing:

**Cybernetic Physics:**
- Metabolic Homeostasis (Energy/Entropy dynamics)
- Holographic Associative Memory (D=10,000 vectors)
- Active Inference (Free Energy Principle)

**Cognitive Engines:**
- Truth Engine (Z3 formal verification)
- Engineering Engine (Sandboxed code execution)
- Discovery Engine (Genetic algorithm)
- Consciousness Engine (Global workspace)
- Reality Engine (World model)

**Safety Systems:**
- Immune System (Self-healing, threat detection)
- Adversarial Tester (Input validation)
- Health Monitor (Continuous monitoring)

**Autodidactic Learning:**
- Self-training from JSONL instruction data
- Pattern seeding into holographic memory
- Metabolic calibration from examples

Ask me anything and I'll engage my cognitive architecture to assist."""

    def verify(self, constraints: List[str],
               variables: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
        """Run Z3 verification through Truth Engine."""
        return self.truth_engine.verify_constraints(constraints, variables)

    def execute_code(self, code: str,
                     inputs: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Execute code through Engineering Engine sandbox."""
        return self.engineering.execute_code(code, inputs)

    def recall(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """Recall memories from Holographic Memory."""
        return self.memory.recall(query, top_k)

    def get_status(self) -> Dict[str, Any]:
        """Get comprehensive system status."""
        return {
            "version": self.version,
            "codename": self.codename,
            "uptime": time.time() - self.start_time,
            "initialized": self._initialized,
            "metabolism": self.metabolism.get_status(),
            "inference": self.inference.get_status(),
            "memory": self.memory.get_stats(),
            "health": self.health_monitor.check_health(),
            "autodidactic": self.autodidactic.get_load_stats(),
            "persona": self.persona.get_stats(),
            "engines": {
                "truth": self.truth_engine.get_stats(),
                "engineering": self.engineering.get_stats(),
                "discovery": self.discovery.get_stats(),
                "autonomy": self.autonomy.get_stats(),
                "consciousness": self.consciousness.get_stats()
            },
            "safety": {
                "immune": self.immune.get_stats(),
                "adversarial": self.adversarial.get_stats()
            }
        }

    def shutdown(self) -> None:
        """Graceful shutdown."""
        INTERNAL_LOG.info("SovereignTitan", "Initiating shutdown...")
        self.health_monitor.stop_monitoring()
        self.truth_engine.shutdown()
        INTERNAL_LOG.info("SovereignTitan", "Shutdown complete")

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.shutdown()
        return False
