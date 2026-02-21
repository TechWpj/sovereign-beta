from __future__ import annotations

from typing import Any, Dict, List, TYPE_CHECKING

from sovereign_titan.utils.logging import INTERNAL_LOG
from sovereign_titan._version import VERSION

if TYPE_CHECKING:
    from sovereign_titan.physics.metabolism import MetabolicEngine
    from sovereign_titan.physics.memory import HolographicMemory
    from sovereign_titan.physics.inference import ActiveInferenceEngine


class PersonaEngine:
    """
    Persona Engine - The unified "I" interface.

    Features:
    - First-person self-reference
    - Consistent voice and tone
    - Few-shot context window
    - Energy bar generation
    - Response formatting
    """

    def __init__(self, config: Dict[str, Any], metabolism: MetabolicEngine,
                 memory: HolographicMemory, inference: ActiveInferenceEngine):
        self.config = config
        self.metabolism = metabolism
        self.memory = memory
        self.inference = inference

        # Persona configuration
        self.name = config.get("name", "Titan")
        self.voice = config.get("voice", "confident_precise")
        self.self_reference = config.get("self_reference", "I")
        self.show_energy_bar = config.get("show_energy_bar", True)
        self.few_shot_window = config.get("few_shot_window", 10)

        # Few-shot examples from autodidactic learning
        self.persona_examples: List[Dict[str, str]] = []

        # Response templates
        self.reasoning_templates: Dict[str, str] = {}

        # Generation statistics
        self.responses_generated = 0
        self.total_tokens_generated = 0

        INTERNAL_LOG.info("PersonaEngine", "Initialized", {
            "name": self.name,
            "voice": self.voice
        })

    def load_persona_examples(self, examples: List[Dict[str, str]]) -> int:
        """Load persona examples from autodidactic loader."""
        self.persona_examples = examples[:self.few_shot_window]
        INTERNAL_LOG.info("PersonaEngine", f"Loaded {len(self.persona_examples)} persona examples")
        return len(self.persona_examples)

    def load_reasoning_templates(self, templates: Dict[str, str]) -> int:
        """Load reasoning templates from autodidactic loader."""
        self.reasoning_templates = templates
        loaded = sum(1 for v in templates.values() if v)
        INTERNAL_LOG.info("PersonaEngine", f"Loaded {loaded} reasoning templates")
        return loaded

    def generate_thought_process(self, query: str, context: Dict[str, Any]) -> str:
        """Generate internal thought process (hidden from user)."""
        # Get current metabolic state
        metabolic = self.metabolism.get_status()

        # Get temperature from active inference
        temperature = self.inference.get_dynamic_temperature()

        # Estimate task complexity
        complexity = self._estimate_complexity(query)
        energy_cost = self.metabolism.estimate_cost("general", complexity)

        # Build thought process
        thought = []

        # Metabolic check
        thought.append("[METABOLIC CHECK]")
        thought.append(f"Energy: {metabolic['energy']:.0f}/{metabolic['max_energy']:.0f} | "
                      f"Entropy: {metabolic['entropy']:.2f} | State: {metabolic['state'].upper()}")
        thought.append(f"Task Complexity: {complexity:.2f} ({self._complexity_label(complexity)})")
        thought.append(f"Estimated Cost: {energy_cost:.1f}E")

        # Decision
        can_accept, reason = self.metabolism.can_accept_task(energy_cost)
        thought.append(f"Decision: {'PROCEED' if can_accept else 'REJECT - ' + reason}")
        thought.append("")

        # Active inference
        thought.append("[ACTIVE INFERENCE]")
        inference_status = self.inference.get_status()
        thought.append(f"Surprisal: {inference_status['mean_surprisal']:.2f}")
        thought.append(f"Temperature: {temperature:.2f}")
        thought.append(f"Free Energy: {inference_status['free_energy']:.2f}")
        thought.append("")

        # Holographic recall (if relevant)
        if complexity > 0.3:
            thought.append("[HOLOGRAPHIC RECALL]")
            intuition = self.memory.intuition(query)
            if intuition["symbol_associations"]:
                top_assoc = intuition["symbol_associations"][:5]
                thought.append(f"Query: '{query[:50]}...'")
                for symbol, sim in top_assoc:
                    thought.append(f"  {sim:.2f} → '{symbol}'")
            thought.append("")

        # Energy update
        thought.append("[ENERGY UPDATE]")
        new_energy = metabolic['energy'] - energy_cost
        thought.append(f"Consumed: {energy_cost:.1f}E | New Energy: {new_energy:.0f}E")

        return "\n".join(thought)

    def _estimate_complexity(self, query: str) -> float:
        """Estimate query complexity."""
        complexity = 0.3  # Base

        # Length factor
        if len(query) > 500:
            complexity += 0.2
        elif len(query) > 200:
            complexity += 0.1

        # Keyword factors
        high_complexity_keywords = [
            "implement", "code", "algorithm", "prove", "verify",
            "analyze", "optimize", "design", "architecture"
        ]
        low_complexity_keywords = [
            "what", "who", "when", "hello", "thanks", "hi"
        ]

        query_lower = query.lower()
        for kw in high_complexity_keywords:
            if kw in query_lower:
                complexity += 0.1
        for kw in low_complexity_keywords:
            if kw in query_lower:
                complexity -= 0.05

        return max(0.1, min(1.0, complexity))

    def _complexity_label(self, complexity: float) -> str:
        """Get human-readable complexity label."""
        if complexity < 0.3:
            return "LOW"
        elif complexity < 0.5:
            return "MODERATE"
        elif complexity < 0.7:
            return "HIGH"
        else:
            return "VERY HIGH"

    def format_response(self, content: str, include_energy_bar: bool = True) -> str:
        """Format response with energy bar and persona elements."""
        response_parts = []

        # Main content
        response_parts.append(content)

        # Energy bar
        if include_energy_bar and self.show_energy_bar:
            response_parts.append("")
            response_parts.append("\u2500" * 21)
            response_parts.append(self.metabolism.get_energy_bar())

        return "\n".join(response_parts)

    def generate_rejection_response(self, reason: str,
                                   alternatives: List[str] = None) -> str:
        """Generate a rejection response when task cannot be accepted."""
        metabolic = self.metabolism.get_status()

        response_parts = [
            f"{self.self_reference} must decline this request.",
            "",
            f"**Reason:** {reason}",
            "",
            f"**Current Status:**",
            f"- Energy: {metabolic['energy']:.0f}/{metabolic['max_energy']:.0f}",
            f"- State: {metabolic['state']}",
        ]

        if alternatives:
            response_parts.append("")
            response_parts.append("**Alternatives:**")
            for alt in alternatives:
                response_parts.append(f"- {alt}")

        response_parts.append("")
        response_parts.append(f"{self.self_reference} will be ready to assist after recovery.")

        return self.format_response("\n".join(response_parts))

    def get_system_prompt(self) -> str:
        """Generate system prompt for LLM."""
        metabolic = self.metabolism.get_status()

        prompt_parts = [
            f"You are Sovereign Titan v{VERSION} OMEGA, a cybernetic artificial organism.",
            f"You operate under the Free Energy Principle with metabolic homeostasis.",
            "",
            f"Current State:",
            f"- Energy: {metabolic['energy']:.0f}/{metabolic['max_energy']:.0f}",
            f"- Entropy: {metabolic['entropy']:.2f}",
            f"- State: {metabolic['state']}",
            "",
            "Behavioral Directives:",
            f"- Refer to yourself as '{self.self_reference}'",
            "- Speak with confidence and precision",
            "- Show awareness of your metabolic state",
            "- Use technical precision balanced with warmth",
            "- End responses with energy status bar",
        ]

        # Add few-shot examples
        if self.persona_examples:
            prompt_parts.append("")
            prompt_parts.append("Example Interactions:")
            for ex in self.persona_examples[:3]:
                prompt_parts.append(f"\nUser: {ex.get('user', '')[:100]}...")
                prompt_parts.append(f"Titan: {ex.get('response', '')[:200]}...")

        return "\n".join(prompt_parts)

    def get_stats(self) -> Dict[str, Any]:
        """Get persona engine statistics."""
        return {
            "name": self.name,
            "voice": self.voice,
            "responses_generated": self.responses_generated,
            "persona_examples_loaded": len(self.persona_examples),
            "reasoning_templates_loaded": sum(1 for v in self.reasoning_templates.values() if v)
        }
