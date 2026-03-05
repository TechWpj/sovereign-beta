"""QuantumStateTool — ReAct agent access to the quantum entanglement layer."""
from __future__ import annotations

import logging
import math
from typing import Any, Dict, Optional

import numpy as np

from sovereign_titan.tools.base import BaseTool, ToolResult

logger = logging.getLogger("Tool.quantum_state")


class QuantumStateTool(BaseTool):
    """Inspect or interact with the quantum entanglement layer."""

    name = "quantum_state"
    description = "Inspect or interact with the quantum entanglement layer"
    parameters = {
        "action": {
            "type": "string",
            "required": True,
            "description": (
                "Action to perform: summary | dominant | measure | excite | "
                "coherence | entropy | partial_trace | entanglement_graph"
            ),
        },
        "concept_id": {
            "type": "integer",
            "required": False,
            "description": "Concept index (0-26) for measure/excite actions",
        },
        "energy": {
            "type": "number",
            "required": False,
            "description": "Energy to inject (0.0-1.0) for excite action",
        },
        "axis": {
            "type": "string",
            "required": False,
            "description": "Subsystem axis for partial_trace: domain | modality | temporal",
        },
    }

    def __init__(self, quantum_layer=None):
        super().__init__()
        self._quantum_layer = quantum_layer

    def execute(self, action: str = "summary", concept_id: Optional[int] = None,
                energy: Optional[float] = None, axis: Optional[str] = None,
                **kwargs) -> ToolResult:
        if self._quantum_layer is None:
            return ToolResult(False, None, "Quantum layer not initialized")

        try:
            if action == "summary":
                summary = self._quantum_layer.get_state_summary()
                return ToolResult(True, summary)

            elif action == "dominant":
                dominant = self._quantum_layer.get_dominant_concepts(5)
                lines = []
                for c in dominant:
                    lines.append(
                        f"#{c['id']} {c['label']}: fidelity={c['fidelity']:.4f}, "
                        f"amplitude={c['amplitude']:.4f}, phase={c['phase']:.4f}"
                    )
                return ToolResult(True, "\n".join(lines))

            elif action == "measure":
                if concept_id is None:
                    return ToolResult(False, None, "concept_id required for measure action")
                result = self._quantum_layer.measure(concept_id)
                lines = [
                    f"Measured #{result['concept_id']} {result['label']}:",
                    f"  probability={result['probability']}, amplitude={result['amplitude']}, "
                    f"fidelity={result['fidelity']}",
                ]
                if result["entangled_effects"]:
                    lines.append("  Entangled effects:")
                    for e in result["entangled_effects"]:
                        lines.append(
                            f"    #{e['id']} {e['label']}: "
                            f"{e['old_probability']:.4f} -> {e['new_probability']:.4f}"
                        )
                return ToolResult(True, "\n".join(lines))

            elif action == "excite":
                if concept_id is None:
                    return ToolResult(False, None, "concept_id required for excite action")
                e = energy if energy is not None else 0.1
                self._quantum_layer.excite(concept_id, e)
                return ToolResult(
                    True,
                    f"Excited concept #{concept_id} ({self._quantum_layer.get_dominant_concepts(1)[0]['label']}) with energy={e}",
                )

            elif action == "coherence":
                coherence = self._quantum_layer.get_coherence()
                return ToolResult(True, f"Global coherence: {coherence:.4f}")

            elif action == "entropy":
                entropy = self._quantum_layer.get_entropy()
                max_entropy = math.log(27)
                purity = 1 - entropy / max_entropy if max_entropy > 0 else 1.0
                return ToolResult(
                    True,
                    f"Von Neumann entropy: {entropy:.4f} (max: {max_entropy:.4f}, purity: {purity:.2%})",
                )

            elif action == "partial_trace":
                ax = axis or kwargs.get("axis", "domain")
                rho_sub = self._quantum_layer.partial_trace(ax)
                axis_labels = {
                    "domain": ["Cognitive", "Operational", "Environmental"],
                    "modality": ["Analytical", "Creative", "Integrative"],
                    "temporal": ["Reactive", "Deliberative", "Prospective"],
                }
                labels = axis_labels.get(ax, ["0", "1", "2"])
                lines = [f"Reduced density matrix ({ax} subsystem):"]
                for i in range(3):
                    row_vals = [f"{rho_sub[i, j].real:+.4f}" for j in range(3)]
                    lines.append(f"  {labels[i]:>15}: [{', '.join(row_vals)}]")
                # Subsystem entropy
                eigs = np.linalg.eigvalsh(rho_sub)
                eigs = eigs[eigs > 1e-12]
                sub_entropy = float(-np.sum(eigs * np.log(eigs))) if len(eigs) > 0 else 0.0
                lines.append(f"  Subsystem entropy: {sub_entropy:.4f} (max: {math.log(3):.4f})")
                return ToolResult(True, "\n".join(lines))

            elif action == "entanglement_graph":
                graph = self._quantum_layer.get_entanglement_graph()
                lines = [f"Entanglement graph ({graph['concepts']} concepts):"]
                for name, partners in graph["graph"].items():
                    if partners:
                        p_strs = [f"{p['label']}({p['strength']:.2f})" for p in partners[:3]]
                        lines.append(f"  {name} -> {', '.join(p_strs)}{'...' if len(partners) > 3 else ''}")
                return ToolResult(True, "\n".join(lines))

            else:
                return ToolResult(
                    False, None,
                    f"Unknown action '{action}'. Valid: summary, dominant, measure, excite, "
                    f"coherence, entropy, partial_trace, entanglement_graph",
                )

        except Exception as exc:
            logger.error("QuantumStateTool error: %s", exc)
            return ToolResult(False, None, str(exc))
