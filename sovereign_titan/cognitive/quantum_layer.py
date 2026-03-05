"""Quantum-inspired entanglement layer for cross-subsystem cognitive correlation.

27 entangled concepts organized as a 3x3x3 cube (Domain x Modality x Temporal).
Measuring/updating one concept causes correlated state changes across entangled
partners — creating emergent cognitive behaviors.

Uses Lindblad master equation dynamics for open quantum system evolution:
- Density matrix is the primary state representation
- Liouvillian superoperator drives time evolution with decoherence
- Born rule measurement with Lüders collapse
- Von Neumann entropy for mixedness quantification
- Partial trace over 3-qutrit decomposition for subsystem analysis
- Hebbian entanglement learning from co-activation
"""
from __future__ import annotations

import json
import logging
import math
import time
from collections import deque
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
from scipy.linalg import expm

logger = logging.getLogger("QuantumLayer")

# ── Concept Labels ────────────────────────────────────────────────────────────

CONCEPT_LABELS: List[str] = [
    # Cognitive-Analytical
    "Instant Analysis",       # 0  C-A-X
    "Deep Reasoning",         # 1  C-A-D
    "Knowledge Forecasting",  # 2  C-A-P
    # Cognitive-Creative
    "Spontaneous Insight",    # 3  C-R-X
    "Creative Exploration",   # 4  C-R-D
    "Imagination",            # 5  C-R-P
    # Cognitive-Integrative
    "Pattern Recognition",    # 6  C-I-X
    "Knowledge Synthesis",    # 7  C-I-D
    "Wisdom Accumulation",    # 8  C-I-P
    # Operational-Analytical
    "Precise Execution",      # 9  O-A-X
    "Strategic Planning",     # 10 O-A-D
    "Capability Forecasting", # 11 O-A-P
    # Operational-Creative
    "Adaptive Response",      # 12 O-R-X
    "Novel Problem-Solving",  # 13 O-R-D
    "Innovation Planning",    # 14 O-R-P
    # Operational-Integrative
    "Coordinated Action",     # 15 O-I-X
    "Workflow Optimization",  # 16 O-I-D
    "System Evolution",       # 17 O-I-P
    # Environmental-Analytical
    "Threat Detection",       # 18 E-A-X
    "Security Analysis",      # 19 E-A-D
    "Risk Prediction",        # 20 E-A-P
    # Environmental-Creative
    "Adaptive Security",      # 21 E-R-X
    "Defense Strategy",       # 22 E-R-D
    "Threat Anticipation",    # 23 E-R-P
    # Environmental-Integrative
    "Situational Awareness",  # 24 E-I-X
    "Context Synthesis",      # 25 E-I-D
    "Strategic Foresight",    # 26 E-I-P
]

# ── Axis indices ──────────────────────────────────────────────────────────────
# Each concept's position in the 3x3x3 cube: (domain, modality, temporal)

def _cube_position(idx: int) -> tuple:
    """Return (domain, modality, temporal) for concept index."""
    domain = idx // 9          # 0=Cognitive, 1=Operational, 2=Environmental
    modality = (idx % 9) // 3  # 0=Analytical, 1=Creative, 2=Integrative
    temporal = idx % 3         # 0=Reactive, 1=Deliberative, 2=Prospective
    return (domain, modality, temporal)


def _shared_axes(a: int, b: int) -> int:
    """Return number of shared cube axes between two concepts."""
    pa, pb = _cube_position(a), _cube_position(b)
    return sum(1 for i in range(3) if pa[i] == pb[i])


# ── Callback Concept Maps ────────────────────────────────────────────────────

CONCEPT_MODE_MAP: Dict[str, List[int]] = {
    "think":       [0, 1, 2],
    "learn":       [4, 7, 8],
    "reflect":     [6, 7, 25],
    "act":         [9, 12, 15],
    "plan":        [1, 10, 16],
    "consolidate": [7, 8, 25],
    "research":    [4, 5, 14],
}

THOUGHT_CATEGORY_MAP: Dict[str, List[int]] = {
    "self_awareness":  [0, 6],
    "creativity":      [3, 4, 5],
    "knowledge":       [2, 7, 8],
    "problem_solving": [1, 9, 13],
    "security":        [18, 19, 20],
}


# ── Core Class ────────────────────────────────────────────────────────────────

class QuantumConceptLayer:
    """27-concept quantum entanglement layer with Lindblad master equation dynamics.

    The density matrix is the primary state. Evolution uses a Liouvillian
    superoperator built from a Hamiltonian (phase rotation) and Lindblad
    operators (decoherence toward uniform). Measurement follows the Born
    rule with Lüders collapse.
    """

    N = 27

    def __init__(
        self,
        decoherence_rate: float = 0.02,
        entanglement_strength: float = 0.5,
        learning_rate: float = 0.01,
        persist_path: Optional[str] = None,
    ):
        # Density matrix — primary state (starts as maximally mixed |uniform><uniform|)
        psi = np.full(self.N, 1.0 / math.sqrt(self.N), dtype=np.complex128)
        self._density_matrix = np.outer(psi, np.conj(psi))

        # Entanglement topology (correlation strengths)
        self._correlation = np.zeros((self.N, self.N), dtype=np.float64)
        self._entanglement_map: Dict[int, List[int]] = {i: [] for i in range(self.N)}
        self._entanglement_strength = entanglement_strength

        # Build default topology
        self._build_default_topology()

        # Decoherence
        self._decoherence_rate = decoherence_rate
        self._last_evolution = time.time()
        # Per-concept decoherence rates (gamma_k) — higher = faster decoherence
        self._gamma = np.full(self.N, decoherence_rate, dtype=np.float64)

        # Concept-specific rotation frequencies (rad/s) — Hamiltonian diagonal
        self._frequencies = np.linspace(0.01, 0.27, self.N)

        # Hebbian learning rate
        self._learning_rate = learning_rate

        # Liouvillian superoperator cache
        self._liouvillian: Optional[np.ndarray] = None
        self._liouvillian_dirty: bool = True
        self._cached_dt: Optional[float] = None
        self._propagator: Optional[np.ndarray] = None

        # History
        self._measurement_history: deque = deque(maxlen=200)
        self._evolution_count: int = 0

        # Persistence
        self._persist_path = persist_path

    # ── Default Topology ──────────────────────────────────────────────────

    def _build_default_topology(self) -> None:
        """Build entanglement based on shared cube axes."""
        for a in range(self.N):
            for b in range(a + 1, self.N):
                shared = _shared_axes(a, b)
                if shared == 2:
                    strength = 0.5
                elif shared == 1:
                    pa, pb = _cube_position(a), _cube_position(b)
                    if pa[0] == pb[0]:
                        strength = 0.3   # Same domain
                    elif pa[1] == pb[1]:
                        strength = 0.2   # Same modality
                    else:
                        strength = 0.15  # Same temporal
                else:
                    continue  # No shared axes → no entanglement

                self._correlation[a, b] = strength
                self._correlation[b, a] = strength
                if b not in self._entanglement_map[a]:
                    self._entanglement_map[a].append(b)
                if a not in self._entanglement_map[b]:
                    self._entanglement_map[b].append(a)

    # ── Liouvillian Superoperator ─────────────────────────────────────────

    def _build_liouvillian(self) -> np.ndarray:
        """Build the Liouvillian superoperator L for Lindblad master equation.

        L(rho) = -i[H, rho] + sum_k (L_k @ rho @ L_k† - 0.5 * {L_k†L_k, rho})

        As an N^2 x N^2 matrix acting on vectorized density matrices.
        For N=27, this is 729x729 — trivially fast.
        """
        N = self.N
        N2 = N * N
        I_N = np.eye(N, dtype=np.complex128)

        # Hamiltonian: diagonal with concept-specific frequencies
        H = np.diag(self._frequencies.astype(np.complex128))

        # Hamiltonian contribution: -i(H⊗I - I⊗H^T)
        L_super = -1j * (np.kron(H, I_N) - np.kron(I_N, H.T))

        # Lindblad operators: one per concept for decoherence
        # L_k = sqrt(gamma_k) * |uniform><k| (decay concept k toward uniform)
        uniform = np.full(N, 1.0 / math.sqrt(N), dtype=np.complex128)

        for k in range(N):
            gamma_k = self._gamma[k]
            if gamma_k < 1e-15:
                continue

            # L_k = sqrt(gamma_k) * |uniform><k|
            e_k = np.zeros(N, dtype=np.complex128)
            e_k[k] = 1.0
            L_k = math.sqrt(gamma_k) * np.outer(uniform, e_k)
            L_k_dag = L_k.conj().T
            L_dag_L = L_k_dag @ L_k

            # Dissipator: L_k⊗L_k* - 0.5*(L_k†L_k⊗I + I⊗(L_k†L_k)^T)
            L_super += (
                np.kron(L_k, L_k.conj())
                - 0.5 * np.kron(L_dag_L, I_N)
                - 0.5 * np.kron(I_N, L_dag_L.T)
            )

        # Add correlation-based coupling terms
        # For entangled pairs, add weak exchange interaction
        for a in range(N):
            for b in self._entanglement_map[a]:
                if b <= a:
                    continue  # Process each pair once
                corr = self._correlation[a, b]
                if corr < 1e-10:
                    continue
                # Weak exchange: sqrt(corr * entanglement_strength) * |a><b|
                rate = corr * self._entanglement_strength * 0.01
                if rate < 1e-15:
                    continue
                e_a = np.zeros(N, dtype=np.complex128)
                e_a[a] = 1.0
                e_b = np.zeros(N, dtype=np.complex128)
                e_b[b] = 1.0
                # Exchange operator: |a><b| (transfers population from b to a)
                L_ab = math.sqrt(rate) * np.outer(e_a, e_b)
                L_ab_dag = L_ab.conj().T
                L_dag_L_ab = L_ab_dag @ L_ab
                L_super += (
                    np.kron(L_ab, L_ab.conj())
                    - 0.5 * np.kron(L_dag_L_ab, I_N)
                    - 0.5 * np.kron(I_N, L_dag_L_ab.T)
                )
                # Reverse: |b><a|
                L_ba = math.sqrt(rate) * np.outer(e_b, e_a)
                L_ba_dag = L_ba.conj().T
                L_dag_L_ba = L_ba_dag @ L_ba
                L_super += (
                    np.kron(L_ba, L_ba.conj())
                    - 0.5 * np.kron(L_dag_L_ba, I_N)
                    - 0.5 * np.kron(I_N, L_dag_L_ba.T)
                )

        return L_super

    def _get_propagator(self, dt: float) -> np.ndarray:
        """Get or compute the matrix exponential propagator exp(L*dt)."""
        if self._liouvillian_dirty or self._liouvillian is None:
            self._liouvillian = self._build_liouvillian()
            self._liouvillian_dirty = False
            self._cached_dt = None  # Force propagator rebuild
            self._propagator = None

        if self._cached_dt is not None and abs(self._cached_dt - dt) < 1e-10 and self._propagator is not None:
            return self._propagator

        self._propagator = expm(self._liouvillian * dt)
        self._cached_dt = dt
        return self._propagator

    # ── State Evolution ───────────────────────────────────────────────────

    def evolve(self, dt: float = None) -> Dict[str, Any]:
        """Evolve quantum state by dt seconds using Lindblad master equation.

        Vectorizes the density matrix, applies the propagator exp(L*dt),
        and reshapes back. The density matrix is the primary state.
        """
        now = time.time()
        if dt is None:
            dt = now - self._last_evolution
        self._last_evolution = now
        dt = max(dt, 0.0)

        if dt > 0:
            N = self.N
            propagator = self._get_propagator(dt)

            # Vectorize density matrix (column-major stacking)
            rho_vec = self._density_matrix.reshape(N * N)
            rho_vec = propagator @ rho_vec
            self._density_matrix = rho_vec.reshape(N, N)

            # Ensure Hermiticity (numerical cleanup)
            self._density_matrix = 0.5 * (self._density_matrix + self._density_matrix.conj().T)

            # Ensure trace = 1
            tr = np.trace(self._density_matrix).real
            if tr > 1e-12:
                self._density_matrix /= tr

            # Ensure positive semi-definite (clip negative eigenvalues)
            eigenvalues, eigenvectors = np.linalg.eigh(self._density_matrix)
            eigenvalues = np.maximum(eigenvalues, 0.0)
            eigenvalues /= eigenvalues.sum() if eigenvalues.sum() > 1e-12 else 1.0
            self._density_matrix = (eigenvectors * eigenvalues) @ eigenvectors.conj().T

        self._evolution_count += 1

        return {
            "dt": dt,
            "evolution_count": self._evolution_count,
            "coherence": self.get_coherence(),
            "entropy": self.get_entropy(),
            "dominant": self.get_dominant_concepts(3),
        }

    # ── Measurement (Born Rule + Lüders Collapse) ─────────────────────────

    def measure(self, concept_id: int) -> Dict[str, Any]:
        """Measure a concept via Born rule with Lüders collapse.

        Probability: p_k = rho[k,k] (diagonal element)
        Post-measurement: rho -> P_k @ rho @ P_k / p_k (Lüders rule)
        """
        if not 0 <= concept_id < self.N:
            raise ValueError(f"concept_id must be 0-{self.N - 1}, got {concept_id}")

        # Born rule probability
        probability = float(self._density_matrix[concept_id, concept_id].real)

        # Build projector |k><k|
        P = np.zeros((self.N, self.N), dtype=np.complex128)
        P[concept_id, concept_id] = 1.0

        # Lüders collapse: rho -> P @ rho @ P / p
        collapsed = P @ self._density_matrix @ P
        norm = np.trace(collapsed).real
        if norm > 1e-12:
            self._density_matrix = collapsed / norm
        else:
            # Near-zero probability: set to pure state |k><k|
            self._density_matrix = P.copy()

        # Propagate excitation to entangled partners (partial re-coherence)
        entangled_effects = []
        for partner in self._entanglement_map[concept_id]:
            corr = self._correlation[concept_id, partner]
            old_p = float(self._density_matrix[partner, partner].real)
            # Inject correlation-weighted population into partner
            boost = 0.1 * corr * probability
            self._density_matrix[partner, partner] += boost
            new_p = float(self._density_matrix[partner, partner].real)
            if abs(new_p - old_p) > 1e-6:
                entangled_effects.append({
                    "id": partner,
                    "label": CONCEPT_LABELS[partner],
                    "old_probability": round(old_p, 4),
                    "new_probability": round(new_p, 4),
                })

        # Re-normalize after partner boosts
        tr = np.trace(self._density_matrix).real
        if tr > 1e-12:
            self._density_matrix /= tr

        # Ensure Hermiticity
        self._density_matrix = 0.5 * (self._density_matrix + self._density_matrix.conj().T)

        # Record measurement
        self._measurement_history.append({
            "concept_id": concept_id,
            "timestamp": time.time(),
            "probability": probability,
        })

        return {
            "concept_id": concept_id,
            "label": CONCEPT_LABELS[concept_id],
            "probability": round(probability, 4),
            "amplitude": round(math.sqrt(max(probability, 0)), 4),
            "phase": round(float(np.angle(self._density_matrix[concept_id, concept_id])), 4),
            "fidelity": round(float(self._density_matrix[concept_id, concept_id].real), 4),
            "entangled_effects": entangled_effects,
        }

    # ── Excitation ────────────────────────────────────────────────────────

    def excite(self, concept_id: int, energy: float = 0.1) -> None:
        """Increase (or decrease) a concept's population in the density matrix.

        Propagates partial energy to entangled partners.
        """
        if not 0 <= concept_id < self.N:
            raise ValueError(f"concept_id must be 0-{self.N - 1}, got {concept_id}")

        if energy == 0.0:
            return

        # Adjust diagonal (population)
        current = float(self._density_matrix[concept_id, concept_id].real)
        new_val = max(0.0, current + energy * 0.1)
        self._density_matrix[concept_id, concept_id] = new_val

        # Propagate to entangled partners
        for partner in self._entanglement_map[concept_id]:
            corr = self._correlation[concept_id, partner]
            partner_energy = energy * corr * 0.05  # Reduced propagation
            p_current = float(self._density_matrix[partner, partner].real)
            new_p = max(0.0, p_current + partner_energy)
            self._density_matrix[partner, partner] = new_p

        # Re-normalize trace to 1
        tr = np.trace(self._density_matrix).real
        if tr > 1e-12:
            self._density_matrix /= tr

        # Ensure Hermiticity
        self._density_matrix = 0.5 * (self._density_matrix + self._density_matrix.conj().T)

    # ── Entanglement ──────────────────────────────────────────────────────

    def entangle(self, concept_a: int, concept_b: int, strength: float = 0.5) -> None:
        """Create or strengthen entanglement between two concepts."""
        if concept_a == concept_b:
            raise ValueError("Cannot entangle a concept with itself")
        for c in (concept_a, concept_b):
            if not 0 <= c < self.N:
                raise ValueError(f"concept_id must be 0-{self.N - 1}, got {c}")

        strength = max(0.0, min(1.0, strength))
        self._correlation[concept_a, concept_b] = strength
        self._correlation[concept_b, concept_a] = strength

        if concept_b not in self._entanglement_map[concept_a]:
            self._entanglement_map[concept_a].append(concept_b)
        if concept_a not in self._entanglement_map[concept_b]:
            self._entanglement_map[concept_b].append(concept_a)

        self._liouvillian_dirty = True  # Rebuild Liouvillian

    def disentangle(self, concept_a: int, concept_b: int) -> None:
        """Remove entanglement between two concepts."""
        self._correlation[concept_a, concept_b] = 0.0
        self._correlation[concept_b, concept_a] = 0.0

        if concept_b in self._entanglement_map[concept_a]:
            self._entanglement_map[concept_a].remove(concept_b)
        if concept_a in self._entanglement_map[concept_b]:
            self._entanglement_map[concept_b].remove(concept_a)

        self._liouvillian_dirty = True

    # ── Hebbian Entanglement Learning ─────────────────────────────────────

    def _update_entanglement(self, concept_a: int, concept_b: int, co_activation: float) -> None:
        """Hebbian learning: strengthen entanglement between co-activated concepts."""
        if concept_a == concept_b:
            return
        delta = self._learning_rate * co_activation
        new_strength = min(1.0, max(0.0, self._correlation[concept_a, concept_b] + delta))
        self._correlation[concept_a, concept_b] = new_strength
        self._correlation[concept_b, concept_a] = new_strength

        # Ensure topology maps are updated
        if new_strength > 0.01:
            if concept_b not in self._entanglement_map[concept_a]:
                self._entanglement_map[concept_a].append(concept_b)
            if concept_a not in self._entanglement_map[concept_b]:
                self._entanglement_map[concept_b].append(concept_a)

        self._liouvillian_dirty = True  # Rebuild Liouvillian on next evolve()

    # ── Interference ──────────────────────────────────────────────────────

    def interfere(self, concept_ids: List[int]) -> float:
        """Compute interference from density matrix coherences between concepts.

        Uses off-diagonal elements (coherences) of the density matrix,
        which represent quantum-like interference between concept states.

        Returns interference_score — positive = constructive, negative = destructive.
        """
        if len(concept_ids) < 2:
            return 0.0

        total = 0.0
        n_pairs = 0
        for i in range(len(concept_ids)):
            for j in range(i + 1, len(concept_ids)):
                a, b = concept_ids[i], concept_ids[j]
                if 0 <= a < self.N and 0 <= b < self.N:
                    # Real part of off-diagonal density matrix element
                    total += self._density_matrix[a, b].real
                    n_pairs += 1

        if n_pairs == 0:
            return 0.0
        return total / n_pairs

    # ── Von Neumann Entropy ───────────────────────────────────────────────

    def get_entropy(self) -> float:
        """Von Neumann entropy S = -Tr(rho * log(rho)).

        Returns 0 for pure states, ln(27) ~ 3.30 for maximally mixed.
        """
        eigenvalues = np.linalg.eigvalsh(self._density_matrix)
        eigenvalues = eigenvalues[eigenvalues > 1e-12]  # Filter numerical zeros
        return float(-np.sum(eigenvalues * np.log(eigenvalues)))

    # ── Partial Trace ─────────────────────────────────────────────────────

    def partial_trace(self, keep: str) -> np.ndarray:
        """Partial trace over complement of 'keep' axis.

        3-qutrit decomposition: reshape 27x27 density matrix as (3,3,3,3,3,3)
        tensor, then contract out the two traced-over subsystems.

        Args:
            keep: Which axis to keep — 'domain' | 'modality' | 'temporal'

        Returns:
            3x3 reduced density matrix for the kept subsystem.
        """
        axis_map = {"domain": 0, "modality": 1, "temporal": 2}
        if keep not in axis_map:
            raise ValueError(f"keep must be one of {list(axis_map.keys())}, got '{keep}'")

        keep_idx = axis_map[keep]

        # Reshape to (d0, d1, d2, d0', d1', d2') where each di = 3
        rho_tensor = self._density_matrix.reshape(3, 3, 3, 3, 3, 3)

        # Trace out the other two axes
        # We need to contract (sum over) the axes we don't keep
        # For keep_idx=0: trace over axes 1,2 (and their primed versions 4,5)
        # For keep_idx=1: trace over axes 0,2 (and their primed versions 3,5)
        # For keep_idx=2: trace over axes 0,1 (and their primed versions 3,4)
        trace_axes = [i for i in range(3) if i != keep_idx]

        # Use einsum for clean partial trace
        # Map: domain=i, modality=j, temporal=k, domain'=l, modality'=m, temporal'=n
        labels = ['i', 'j', 'k', 'l', 'm', 'n']
        keep_label = labels[keep_idx]
        keep_label_prime = labels[keep_idx + 3]

        # Build einsum: contract traced axes (set them equal in bra and ket)
        input_labels = list(labels)
        # The traced axes must match their primed counterparts
        for ax in trace_axes:
            input_labels[ax + 3] = input_labels[ax]  # e.g., l -> i for axis 0

        input_str = ''.join(input_labels)
        output_str = keep_label + keep_label_prime
        result = np.einsum(f"{input_str}->{output_str}", rho_tensor)
        return np.asarray(result, dtype=np.complex128)

    # ── State Queries ─────────────────────────────────────────────────────

    def get_dominant_concepts(self, n: int = 5) -> List[Dict[str, Any]]:
        """Top-n concepts by population (diagonal of density matrix)."""
        populations = np.diag(self._density_matrix).real
        indices = np.argsort(-populations)[:n]
        return [
            {
                "id": int(idx),
                "label": CONCEPT_LABELS[idx],
                "fidelity": round(float(populations[idx]), 4),
                "amplitude": round(float(math.sqrt(max(populations[idx], 0))), 4),
                "phase": round(float(np.angle(self._density_matrix[idx, idx])), 4),
            }
            for idx in indices
        ]

    def get_entanglement_graph(self) -> Dict[str, Any]:
        """Full entanglement topology as adjacency list with strengths."""
        graph = {}
        for i in range(self.N):
            partners = []
            for j in self._entanglement_map[i]:
                partners.append({
                    "id": j,
                    "label": CONCEPT_LABELS[j],
                    "strength": round(float(self._correlation[i, j]), 4),
                })
            graph[CONCEPT_LABELS[i]] = partners
        return {"concepts": self.N, "graph": graph}

    def get_state_summary(self) -> str:
        """Human-readable summary for injection into thought prompts."""
        dominant = self.get_dominant_concepts(3)
        coherence = self.get_coherence()
        entropy = self.get_entropy()

        parts = [f"Coherence: {coherence:.2f}", f"Entropy: {entropy:.2f}"]
        for c in dominant:
            parts.append(f"{c['label']}({c['fidelity']:.2f})")

        return " | ".join(parts)

    def get_coherence(self) -> float:
        """Global coherence measure [0, 1] — average off-diagonal density matrix magnitude."""
        off_diag = np.abs(self._density_matrix) - np.diag(np.diag(np.abs(self._density_matrix)))
        n_off = self.N * (self.N - 1)
        if n_off == 0:
            return 0.0
        return float(np.sum(off_diag) / n_off)

    # ── Subsystem Signal Receivers ────────────────────────────────────────

    def on_thought_scored(self, category: str, score: float) -> None:
        """ThoughtQualityScorer callback — maps category to concept, excites it.

        Also performs Hebbian learning between co-activated concepts.
        """
        score = max(0.0, min(1.0, score))
        concept_ids = THOUGHT_CATEGORY_MAP.get(category, [])
        if not concept_ids:
            return
        energy = (score - 0.5) * 0.2  # Center around 0.5, scale to [-0.1, 0.1]
        for cid in concept_ids:
            self.excite(cid, energy)

        # Hebbian: strengthen entanglement between co-activated concepts
        for i, a in enumerate(concept_ids):
            for b in concept_ids[i + 1:]:
                self._update_entanglement(a, b, abs(score - 0.5) * 2)

    def on_mode_selected(self, mode: str, success: bool) -> None:
        """ThompsonSampler callback — maps mode to concept, updates fidelity."""
        concept_ids = CONCEPT_MODE_MAP.get(mode, [])
        if not concept_ids:
            return
        energy = 0.05 if success else -0.03
        for cid in concept_ids:
            self.excite(cid, energy)

        # Hebbian: co-activated mode concepts
        co_activation = 1.0 if success else 0.3
        for i, a in enumerate(concept_ids):
            for b in concept_ids[i + 1:]:
                self._update_entanglement(a, b, co_activation * 0.5)

    def on_security_event(self, severity: float) -> None:
        """Security subsystem callback — excites Environmental concepts."""
        severity = max(0.0, min(1.0, severity))
        energy = severity * 0.15
        for cid in range(18, self.N):
            self.excite(cid, energy)

        # Hebbian: security concepts co-activate
        if severity > 0.3:
            for i in range(18, self.N):
                for j in range(i + 1, self.N):
                    self._update_entanglement(i, j, severity * 0.3)

    def on_tool_outcome(self, tool_name: str, success: bool) -> None:
        """Tool execution callback — excites Operational concepts."""
        energy = 0.05 if success else -0.02
        for cid in range(9, 18):
            self.excite(cid, energy * 0.3)

        # Hebbian: operational concepts co-activate on success
        if success:
            for i in range(9, 18):
                for j in range(i + 1, min(i + 3, 18)):
                    self._update_entanglement(i, j, 0.2)

    def on_metacognitive_health(self, health_score: float) -> None:
        """MetacognitiveMonitor callback — adjusts entanglement strength.

        Low health → stronger entanglement (more cross-concept correlation).
        High health → weaker entanglement (concepts operate more independently).
        """
        health_score = max(0.0, min(1.0, health_score))
        self._entanglement_strength = 0.8 - 0.6 * health_score
        self._liouvillian_dirty = True  # Coupling terms depend on entanglement_strength

    # ── Quantum Circuit Integration ──────────────────────────────────────

    def attach_circuit(self, circuit) -> None:
        """Attach a QuantumCircuitLayer for hybrid evolution.

        When attached, evolve_circuit() uses the PennyLane circuit to process
        consciousness features through angle embedding + entanglement ansatz,
        then maps the 20-qubit measurements back to 27-concept population
        adjustments on the density matrix.
        """
        self._circuit = circuit
        logger.info("Quantum circuit attached: %d qubits, %d layers",
                     circuit.n_qubits, circuit.n_layers)

    def evolve_circuit(self, features: np.ndarray) -> Dict[str, Any]:
        """Evolve quantum state using PennyLane circuit + Lindblad hybrid.

        1. Run Lindblad evolution (physics-based decoherence/entanglement)
        2. Run PennyLane circuit on consciousness features
        3. Apply circuit output as population adjustments to density matrix

        This combines the principled physics of Lindblad with the expressive
        power of parameterized quantum circuits.

        Args:
            features: Array of 20 classical features in [-1, 1]

        Returns:
            Dict with evolution metrics including circuit outputs
        """
        circuit = getattr(self, '_circuit', None)
        if circuit is None:
            return self.evolve()

        # Step 1: Lindblad evolution (decoherence + entanglement dynamics)
        lindblad_result = self.evolve()

        # Step 2: PennyLane circuit forward pass
        try:
            outputs = circuit.forward(features)

            # Step 3: Map circuit outputs to concept population adjustments
            deltas = circuit.outputs_to_concept_deltas(outputs, scale=0.05)

            # Apply adjustments to density matrix diagonal (populations)
            for i in range(self.N):
                current = float(self._density_matrix[i, i].real)
                new_val = max(0.0, current + deltas[i])
                self._density_matrix[i, i] = new_val

            # Re-normalize trace to 1
            tr = np.trace(self._density_matrix).real
            if tr > 1e-12:
                self._density_matrix /= tr

            # Ensure Hermiticity
            self._density_matrix = 0.5 * (
                self._density_matrix + self._density_matrix.conj().T
            )

            # Ensure positive semi-definite (clip negative eigenvalues)
            eigenvalues, eigenvectors = np.linalg.eigh(self._density_matrix)
            eigenvalues = np.maximum(eigenvalues, 0.0)
            eig_sum = eigenvalues.sum()
            if eig_sum > 1e-12:
                eigenvalues /= eig_sum
            self._density_matrix = (eigenvectors * eigenvalues) @ eigenvectors.conj().T

            lindblad_result["circuit_outputs"] = outputs.tolist()
            lindblad_result["circuit_deltas"] = deltas.tolist()
            lindblad_result["circuit_forward_count"] = circuit._forward_count
        except Exception as exc:
            logger.debug("Quantum circuit forward pass failed: %s", exc)
            lindblad_result["circuit_error"] = str(exc)

        return lindblad_result

    def circuit_hebbian_update(self, reward: float) -> None:
        """Pass a reward signal to the attached circuit for Hebbian learning."""
        circuit = getattr(self, '_circuit', None)
        if circuit is not None:
            circuit.hebbian_update(reward)

    # ── Persistence ───────────────────────────────────────────────────────

    def save(self) -> None:
        """Persist quantum state to JSON (density matrix is primary state)."""
        if not self._persist_path:
            return
        try:
            data = {
                "density_matrix_real": self._density_matrix.real.tolist(),
                "density_matrix_imag": self._density_matrix.imag.tolist(),
                "correlation": self._correlation.tolist(),
                "entanglement_map": {str(k): v for k, v in self._entanglement_map.items()},
                "entanglement_strength": self._entanglement_strength,
                "decoherence_rate": self._decoherence_rate,
                "gamma": self._gamma.tolist(),
                "frequencies": self._frequencies.tolist(),
                "learning_rate": self._learning_rate,
                "evolution_count": self._evolution_count,
                "last_evolution": self._last_evolution,
                "measurement_history": list(self._measurement_history),
            }
            path = Path(self._persist_path)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(data, indent=2), encoding="utf-8")
            logger.debug("Quantum state saved to %s", self._persist_path)
        except Exception as exc:
            logger.warning("Failed to save quantum state: %s", exc)

        # Also save circuit weights if attached
        circuit = getattr(self, '_circuit', None)
        if circuit is not None:
            circuit.save()

    def load(self) -> None:
        """Restore quantum state from JSON."""
        if not self._persist_path:
            return
        path = Path(self._persist_path)
        if not path.exists():
            logger.debug("No quantum state file at %s", self._persist_path)
            return
        try:
            data = json.loads(path.read_text(encoding="utf-8"))

            # Support loading from either new (density_matrix) or legacy (amplitudes) format
            if "density_matrix_real" in data:
                self._density_matrix = (
                    np.array(data["density_matrix_real"], dtype=np.float64)
                    + 1j * np.array(data["density_matrix_imag"], dtype=np.float64)
                )
            elif "amplitudes_real" in data:
                # Legacy format: reconstruct density matrix from amplitudes
                amplitudes = (
                    np.array(data["amplitudes_real"], dtype=np.float64)
                    + 1j * np.array(data["amplitudes_imag"], dtype=np.float64)
                )
                self._density_matrix = np.outer(amplitudes, np.conj(amplitudes))
            else:
                logger.warning("Unrecognized quantum state format, using defaults")
                return

            self._correlation = np.array(data["correlation"], dtype=np.float64)
            self._entanglement_map = {int(k): v for k, v in data["entanglement_map"].items()}
            self._entanglement_strength = data.get("entanglement_strength", 0.5)
            self._decoherence_rate = data.get("decoherence_rate", 0.02)
            self._gamma = np.array(
                data.get("gamma", [self._decoherence_rate] * self.N),
                dtype=np.float64,
            )
            self._frequencies = np.array(
                data.get("frequencies", np.linspace(0.01, 0.27, self.N).tolist()),
                dtype=np.float64,
            )
            self._learning_rate = data.get("learning_rate", 0.01)
            self._evolution_count = data.get("evolution_count", 0)
            self._last_evolution = data.get("last_evolution", time.time())
            self._measurement_history = deque(data.get("measurement_history", []), maxlen=200)

            # Mark Liouvillian as needing rebuild
            self._liouvillian_dirty = True

            logger.info("Quantum state loaded from %s", self._persist_path)
        except Exception as exc:
            logger.warning("Failed to load quantum state (using defaults): %s", exc)
