"""PennyLane quantum circuit layer for hybrid classical-quantum consciousness.

Implements the QML pipeline from the quantum upgrade specification:
1. Extract 20 classical features from consciousness state
2. Angle-embed into 20 qubits (Bloch sphere rotations)
3. Entangle via CNOT chain + parameterized rotation layers (ansatz)
4. Measure PauliZ expectation values → 20 classical outputs
5. Map outputs back to 27-concept population adjustments

Uses PennyLane's lightning.qubit C++ simulator (falls back to default.qubit).
20 qubits = 2^20 = ~1M amplitudes
(~16 MB state vector) — fits comfortably in RAM alongside the 14B LLM.

Training: Hebbian weight updates based on consciousness cycle success/failure
signals. No gradient-based backpropagation (avoids the RAM explosion the
specification warns about).
"""
from __future__ import annotations

import logging
import math
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import json
import numpy as np

logger = logging.getLogger("QuantumCircuit")

# Lazy import PennyLane — the module is optional
_qml = None
_QNode = None


def _ensure_pennylane():
    """Lazy-load PennyLane on first use."""
    global _qml, _QNode
    if _qml is not None:
        return True
    try:
        import pennylane as qml
        _qml = qml
        _QNode = qml.QNode
        return True
    except ImportError:
        logger.warning("PennyLane not installed — quantum circuit disabled")
        return False


# ── Feature Definitions ──────────────────────────────────────────────────────

# 20 classical features extracted from consciousness state.
# Each maps to one qubit via angle embedding.
FEATURE_NAMES: List[str] = [
    # Mode success rates (7)
    "mode_think_rate",
    "mode_learn_rate",
    "mode_reflect_rate",
    "mode_act_rate",
    "mode_plan_rate",
    "mode_consolidate_rate",
    "mode_research_rate",
    # Consciousness metrics (6)
    "avg_thought_quality",
    "security_alert_level",
    "metacognitive_health",
    "working_memory_load",
    "idle_probability",
    "goal_progress",
    # Temporal / session (5)
    "conversation_recency",
    "uptime_normalized",
    "time_of_day_sin",
    "time_of_day_cos",
    "cycle_count_normalized",
    # Self-referential quantum metrics from previous cycle (2)
    "prev_coherence",
    "prev_entropy_normalized",
]

NUM_FEATURES = len(FEATURE_NAMES)  # 20

# ── Feature-to-Concept Mapping ──────────────────────────────────────────────
# Maps each qubit (output index) to which of the 27 concepts it influences.
# Multiple qubits can influence the same concept; overlaps create richer dynamics.

QUBIT_CONCEPT_MAP: Dict[int, List[int]] = {
    # Mode qubits → corresponding mode concepts (from CONCEPT_MODE_MAP)
    0: [0, 1, 2],        # think → Cognitive-Analytical
    1: [4, 7, 8],        # learn → Cognitive-Creative/Integrative
    2: [6, 7, 25],       # reflect → Pattern Recognition, Knowledge Synthesis, Context Synthesis
    3: [9, 12, 15],      # act → Operational-Analytical/Creative/Integrative
    4: [1, 10, 16],      # plan → Deep Reasoning, Strategic Planning, Workflow Optimization
    5: [7, 8, 25],       # consolidate → Knowledge Synthesis, Wisdom, Context Synthesis
    6: [4, 5, 14],       # research → Creative Exploration, Imagination, Innovation Planning
    # Consciousness metric qubits → broader concept groups
    7: [0, 3, 6],        # thought quality → Instant Analysis, Spontaneous Insight, Pattern Recognition
    8: [18, 19, 20, 21, 22, 23],  # security → all Environmental-Analytical/Creative
    9: [6, 7, 8, 24, 25, 26],     # metacognitive → Integrative concepts
    10: [0, 3, 9, 12],   # working memory → reactive concepts
    11: [2, 5, 8, 11, 14, 17, 20, 23, 26],  # idle → prospective concepts
    12: [10, 16, 26],    # goal progress → Strategic Planning, Workflow Opt, Strategic Foresight
    # Temporal qubits → temporal-axis concepts
    13: [0, 3, 6, 9, 12, 15, 18, 21, 24],  # conversation recency → reactive concepts
    14: [1, 4, 7, 10, 13, 16, 19, 22, 25],  # uptime → deliberative concepts
    15: [2, 5, 8, 11, 14, 17, 20, 23, 26],  # time sin → prospective concepts
    16: [0, 1, 2, 3, 4, 5, 6, 7, 8],        # time cos → all Cognitive
    17: [9, 10, 11, 12, 13, 14, 15, 16, 17],  # cycle count → all Operational
    # Self-referential qubits → global influence
    18: list(range(27)),  # prev coherence → all concepts
    19: list(range(27)),  # prev entropy → all concepts
}


# ── Quantum Circuit Layer ────────────────────────────────────────────────────

class QuantumCircuitLayer:
    """PennyLane quantum circuit for consciousness feature processing.

    Implements angle embedding → entanglement ansatz → measurement pipeline
    described in the QML upgrade specification.

    Args:
        n_qubits: Number of qubits (must equal NUM_FEATURES = 20)
        n_layers: Number of entanglement layers in the ansatz
        persist_path: Optional path for weight persistence
    """

    def __init__(
        self,
        n_qubits: int = NUM_FEATURES,
        n_layers: int = 3,
        persist_path: Optional[str] = None,
        learning_rate: float = 0.01,
    ):
        if not _ensure_pennylane():
            raise ImportError("PennyLane is required for QuantumCircuitLayer")

        self.n_qubits = n_qubits
        self.n_layers = n_layers
        self._learning_rate = learning_rate
        self._persist_path = persist_path

        # Initialize PennyLane device — prefer lightning.qubit (C++/OpenMP)
        # over default.qubit (pure Python/NumPy) for ~3-5x speedup.
        # 2^20 = 1,048,576 amplitudes * 16 bytes ≈ 16 MB
        try:
            self._dev = _qml.device("lightning.qubit", wires=n_qubits)
            logger.info("Using lightning.qubit (C++ accelerated)")
        except Exception:
            self._dev = _qml.device("default.qubit", wires=n_qubits)
            logger.info("Falling back to default.qubit (lightning.qubit unavailable)")

        # Trainable weights for the ansatz: (n_layers, n_qubits, 3) for RX/RY/RZ
        self._weights = np.random.uniform(
            0, 2 * np.pi,
            size=(n_layers, n_qubits, 3),
        ).astype(np.float64)

        # Build the QNode (quantum function → classical output)
        self._qnode = _qml.QNode(self._circuit_fn, self._dev)

        # Tracking
        self._forward_count: int = 0
        self._last_features: Optional[np.ndarray] = None
        self._last_outputs: Optional[np.ndarray] = None
        self._hebbian_history: List[Dict[str, Any]] = []

        logger.info(
            "QuantumCircuitLayer: %d qubits, %d layers, %d trainable params, "
            "state vector ~%.1f MB",
            n_qubits, n_layers, n_layers * n_qubits * 3,
            (2 ** n_qubits * 16) / (1024 * 1024),
        )

    # ── Circuit Definition ────────────────────────────────────────────────

    def _circuit_fn(self, features: np.ndarray, weights: np.ndarray):
        """The quantum circuit function for PennyLane QNode.

        Step 1: Angle embedding — each feature rotates its qubit on the Bloch sphere
        Step 2: Entanglement ansatz — CNOT chain + parameterized rotations (repeated)
        Step 3: Measurement — PauliZ expectation value per qubit
        """
        # Step 1: Angle Embedding
        # Each classical feature value becomes a rotation angle
        _qml.AngleEmbedding(features, wires=range(self.n_qubits), rotation="Y")

        # Step 2: Entanglement Ansatz (repeated n_layers times)
        for layer_idx in range(self.n_layers):
            # CNOT chain: link qubit 0→1, 1→2, ..., (N-1)→0
            for i in range(self.n_qubits - 1):
                _qml.CNOT(wires=[i, i + 1])
            # Loop back: last qubit controls first
            _qml.CNOT(wires=[self.n_qubits - 1, 0])

            # Parameterized rotations (trainable weights)
            for i in range(self.n_qubits):
                _qml.RX(weights[layer_idx, i, 0], wires=i)
                _qml.RY(weights[layer_idx, i, 1], wires=i)
                _qml.RZ(weights[layer_idx, i, 2], wires=i)

        # Step 3: Measurement — PauliZ expectation values
        return [_qml.expval(_qml.PauliZ(i)) for i in range(self.n_qubits)]

    # ── Forward Pass ──────────────────────────────────────────────────────

    def forward(self, features: np.ndarray) -> np.ndarray:
        """Run the quantum circuit with classical features.

        Args:
            features: Array of NUM_FEATURES classical values in [-1, 1]

        Returns:
            Array of n_qubits expectation values in [-1, 1]
        """
        if len(features) != self.n_qubits:
            raise ValueError(
                f"Expected {self.n_qubits} features, got {len(features)}"
            )

        # Scale features to [0, π] for angle embedding
        features = np.clip(np.asarray(features, dtype=np.float64), -1.0, 1.0)
        angles = (features + 1.0) * (np.pi / 2.0)  # [-1,1] → [0, π]

        # Run the quantum circuit
        outputs = np.array(self._qnode(angles, self._weights), dtype=np.float64)

        self._last_features = features.copy()
        self._last_outputs = outputs.copy()
        self._forward_count += 1

        return outputs

    # ── Concept Population Mapping ────────────────────────────────────────

    def outputs_to_concept_deltas(self, outputs: np.ndarray, scale: float = 0.05) -> np.ndarray:
        """Map 20 qubit outputs to 27 concept population adjustments.

        Each qubit's expectation value [-1, 1] is distributed to its mapped
        concepts via QUBIT_CONCEPT_MAP. Overlapping influences accumulate.

        Args:
            outputs: Array of n_qubits expectation values in [-1, 1]
            scale: Scaling factor for population adjustments

        Returns:
            Array of 27 concept population deltas
        """
        deltas = np.zeros(27, dtype=np.float64)
        concept_counts = np.zeros(27, dtype=np.float64)

        for qubit_idx, concept_ids in QUBIT_CONCEPT_MAP.items():
            if qubit_idx >= len(outputs):
                continue
            val = outputs[qubit_idx]
            for cid in concept_ids:
                if 0 <= cid < 27:
                    deltas[cid] += val
                    concept_counts[cid] += 1.0

        # Average where multiple qubits map to same concept
        mask = concept_counts > 0
        deltas[mask] /= concept_counts[mask]

        # Scale to small adjustments
        return deltas * scale

    # ── Hebbian Weight Update ─────────────────────────────────────────────

    def hebbian_update(self, reward: float) -> None:
        """Update circuit weights based on outcome reward signal.

        Hebbian principle: if recent forward pass led to a positive outcome,
        strengthen the weights that produced it. If negative, weaken them.

        This avoids gradient-based backpropagation (which would require
        multiple circuit evaluations per parameter and blow up RAM).

        Args:
            reward: Outcome signal in [-1, 1]. Positive = successful cycle.
        """
        if self._last_features is None or self._last_outputs is None:
            return

        reward = max(-1.0, min(1.0, reward))
        delta = self._learning_rate * reward

        # Modulate weights proportionally to output magnitude
        # Weights that produced strong outputs get reinforced/weakened more
        output_magnitude = np.abs(self._last_outputs)
        output_norm = output_magnitude / (output_magnitude.sum() + 1e-10)

        for layer_idx in range(self.n_layers):
            for qubit_idx in range(self.n_qubits):
                weight_scale = output_norm[qubit_idx]
                self._weights[layer_idx, qubit_idx, :] += delta * weight_scale

        # Keep weights in [0, 2π]
        self._weights = self._weights % (2 * np.pi)

        self._hebbian_history.append({
            "timestamp": time.time(),
            "reward": reward,
            "forward_count": self._forward_count,
        })

        # Trim history
        if len(self._hebbian_history) > 500:
            self._hebbian_history = self._hebbian_history[-200:]

    # ── State Info ────────────────────────────────────────────────────────

    def get_info(self) -> Dict[str, Any]:
        """Return circuit state info for diagnostics."""
        return {
            "n_qubits": self.n_qubits,
            "n_layers": self.n_layers,
            "trainable_params": self.n_layers * self.n_qubits * 3,
            "state_vector_mb": round((2 ** self.n_qubits * 16) / (1024 * 1024), 1),
            "forward_count": self._forward_count,
            "hebbian_updates": len(self._hebbian_history),
            "last_outputs": self._last_outputs.tolist() if self._last_outputs is not None else None,
        }

    # ── Persistence ───────────────────────────────────────────────────────

    def save(self) -> None:
        """Persist circuit weights to JSON."""
        if not self._persist_path:
            return
        try:
            data = {
                "n_qubits": self.n_qubits,
                "n_layers": self.n_layers,
                "weights": self._weights.tolist(),
                "learning_rate": self._learning_rate,
                "forward_count": self._forward_count,
                "hebbian_history": self._hebbian_history[-50:],
            }
            path = Path(self._persist_path)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(data, indent=2), encoding="utf-8")
            logger.debug("Quantum circuit weights saved to %s", self._persist_path)
        except Exception as exc:
            logger.warning("Failed to save quantum circuit: %s", exc)

    def load(self) -> None:
        """Restore circuit weights from JSON."""
        if not self._persist_path:
            return
        path = Path(self._persist_path)
        if not path.exists():
            return
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            saved_qubits = data.get("n_qubits", self.n_qubits)
            saved_layers = data.get("n_layers", self.n_layers)
            if saved_qubits == self.n_qubits and saved_layers == self.n_layers:
                self._weights = np.array(data["weights"], dtype=np.float64)
                self._forward_count = data.get("forward_count", 0)
                self._hebbian_history = data.get("hebbian_history", [])
                self._learning_rate = data.get("learning_rate", self._learning_rate)
                logger.info("Quantum circuit weights loaded from %s", self._persist_path)
            else:
                logger.warning(
                    "Circuit shape mismatch (saved %dx%d, current %dx%d) — using fresh weights",
                    saved_qubits, saved_layers, self.n_qubits, self.n_layers,
                )
        except Exception as exc:
            logger.warning("Failed to load quantum circuit (using fresh): %s", exc)


# ── Feature Extraction Helper ────────────────────────────────────────────────

def extract_consciousness_features(
    mode_outcomes: Dict[str, Any],
    thought_quality: Optional[float] = None,
    security_level: float = 0.0,
    metacognitive_health: float = 0.5,
    working_memory_load: float = 0.0,
    idle_probability: float = 0.5,
    goal_progress: float = 0.0,
    last_user_interaction_secs: float = 600.0,
    uptime_secs: float = 0.0,
    cycle_count: int = 0,
    prev_coherence: float = 0.0,
    prev_entropy: float = 0.0,
    max_entropy: float = 3.296,
) -> np.ndarray:
    """Extract 20 classical features from consciousness state.

    All features are normalized to [-1, 1] for angle embedding.

    Args:
        mode_outcomes: Dict mapping mode names to deques of booleans
        thought_quality: Average recent thought quality [0, 1]
        security_level: Current security alert level [0, 1]
        metacognitive_health: Health score [0, 1]
        working_memory_load: Items / max_capacity [0, 1]
        idle_probability: Temporal idle probability [0, 1]
        goal_progress: Current goal progress [0, 1]
        last_user_interaction_secs: Seconds since last user interaction
        uptime_secs: Session uptime in seconds
        cycle_count: Total consciousness cycles
        prev_coherence: Previous cycle's coherence [0, 1]
        prev_entropy: Previous cycle's entropy [0, max_entropy]
        max_entropy: Maximum entropy (ln(27) ≈ 3.296)
    """
    features = np.zeros(NUM_FEATURES, dtype=np.float64)

    # Mode success rates (features 0-6) → [-1, 1]
    mode_names = ["think", "learn", "reflect", "act", "plan", "consolidate", "research"]
    for i, mode_name in enumerate(mode_names):
        outcomes = mode_outcomes.get(mode_name, [])
        if outcomes:
            # Convert deque of booleans to success rate
            recent = list(outcomes)[-20:]
            rate = sum(1 for x in recent if x) / len(recent)
            features[i] = rate * 2.0 - 1.0  # [0,1] → [-1,1]
        # else: 0.0 (no data)

    # Consciousness metrics (features 7-12) → [-1, 1]
    features[7] = (thought_quality or 0.5) * 2.0 - 1.0
    features[8] = security_level * 2.0 - 1.0
    features[9] = metacognitive_health * 2.0 - 1.0
    features[10] = working_memory_load * 2.0 - 1.0
    features[11] = idle_probability * 2.0 - 1.0
    features[12] = goal_progress * 2.0 - 1.0

    # Temporal / session (features 13-17) → [-1, 1]
    # Conversation recency: exponential decay, 0s → 1.0, 3600s → ~0
    features[13] = max(-1.0, 1.0 - 2.0 * (1.0 - math.exp(-last_user_interaction_secs / 600.0)))

    # Uptime normalized: log scale, caps at 24h
    max_uptime = 86400.0  # 24 hours
    features[14] = min(1.0, math.log1p(uptime_secs) / math.log1p(max_uptime)) * 2.0 - 1.0

    # Time of day: cyclical encoding
    hour = time.localtime().tm_hour + time.localtime().tm_min / 60.0
    features[15] = math.sin(hour * 2 * math.pi / 24.0)
    features[16] = math.cos(hour * 2 * math.pi / 24.0)

    # Cycle count: log scale
    features[17] = min(1.0, math.log1p(cycle_count) / math.log1p(10000)) * 2.0 - 1.0

    # Self-referential (features 18-19)
    features[18] = prev_coherence * 2.0 - 1.0
    features[19] = (prev_entropy / max(max_entropy, 0.01)) * 2.0 - 1.0

    return np.clip(features, -1.0, 1.0)
