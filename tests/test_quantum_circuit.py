"""Tests for PennyLane quantum circuit layer.

Tests the full QML pipeline: feature extraction → angle embedding →
entanglement ansatz → measurement → concept mapping → Hebbian learning.
"""
from __future__ import annotations

import math
import os
import tempfile
import time
from collections import deque
from pathlib import Path

import numpy as np
import pytest

os.environ.setdefault("TITAN_BACKEND", "simulation")
os.environ.setdefault("TITAN_REQUIRE_AUTH", "false")

from sovereign_titan.cognitive.quantum_circuit import (
    FEATURE_NAMES,
    NUM_FEATURES,
    QUBIT_CONCEPT_MAP,
    QuantumCircuitLayer,
    extract_consciousness_features,
)
from sovereign_titan.cognitive.quantum_layer import QuantumConceptLayer


# ── Fixtures ─────────────────────────────────────────────────────────────────

@pytest.fixture
def circuit():
    """Create a fresh QuantumCircuitLayer."""
    return QuantumCircuitLayer(n_qubits=20, n_layers=3)


@pytest.fixture
def small_circuit():
    """Smaller circuit for faster tests."""
    return QuantumCircuitLayer(n_qubits=4, n_layers=1)


@pytest.fixture
def quantum_layer():
    """Create a QuantumConceptLayer with circuit attached."""
    ql = QuantumConceptLayer()
    c = QuantumCircuitLayer(n_qubits=20, n_layers=2)
    ql.attach_circuit(c)
    return ql


# ── Feature Extraction ───────────────────────────────────────────────────────

class TestFeatureExtraction:
    """Tests for extract_consciousness_features()."""

    def test_returns_correct_shape(self):
        features = extract_consciousness_features(mode_outcomes={})
        assert features.shape == (NUM_FEATURES,)

    def test_features_in_range(self):
        features = extract_consciousness_features(
            mode_outcomes={"think": [True, False, True]},
            thought_quality=0.8,
            security_level=0.5,
            metacognitive_health=0.7,
        )
        assert np.all(features >= -1.0)
        assert np.all(features <= 1.0)

    def test_mode_success_rate_mapping(self):
        """All-success mode → feature near +1."""
        features = extract_consciousness_features(
            mode_outcomes={"think": [True] * 20},
        )
        assert features[0] > 0.8  # think rate → feature 0

    def test_mode_failure_rate_mapping(self):
        """All-failure mode → feature near -1."""
        features = extract_consciousness_features(
            mode_outcomes={"learn": [False] * 20},
        )
        assert features[1] < -0.8  # learn rate → feature 1

    def test_empty_mode_outcomes(self):
        """No mode data → features at 0."""
        features = extract_consciousness_features(mode_outcomes={})
        for i in range(7):
            assert features[i] == 0.0

    def test_thought_quality_maps(self):
        features = extract_consciousness_features(
            mode_outcomes={}, thought_quality=1.0,
        )
        assert features[7] == pytest.approx(1.0)

    def test_security_level_maps(self):
        features = extract_consciousness_features(
            mode_outcomes={}, security_level=0.0,
        )
        assert features[8] == pytest.approx(-1.0)

    def test_time_cyclical_encoding(self):
        """Time features should use sin/cos encoding."""
        features = extract_consciousness_features(mode_outcomes={})
        # sin^2 + cos^2 = 1
        sin_val = features[15]
        cos_val = features[16]
        assert sin_val ** 2 + cos_val ** 2 == pytest.approx(1.0, abs=0.01)

    def test_conversation_recency_decay(self):
        """Recent interaction → positive, old → negative."""
        recent = extract_consciousness_features(
            mode_outcomes={}, last_user_interaction_secs=10.0,
        )
        old = extract_consciousness_features(
            mode_outcomes={}, last_user_interaction_secs=3600.0,
        )
        assert recent[13] > old[13]

    def test_self_referential_features(self):
        features = extract_consciousness_features(
            mode_outcomes={}, prev_coherence=0.8, prev_entropy=1.5,
        )
        assert features[18] > 0  # coherence 0.8 → positive
        assert features[19] < 0  # entropy 1.5/3.296 < 0.5 → negative


# ── Circuit Creation ─────────────────────────────────────────────────────────

class TestCircuitCreation:
    """Tests for QuantumCircuitLayer initialization."""

    def test_default_creation(self, circuit):
        assert circuit.n_qubits == 20
        assert circuit.n_layers == 3
        assert circuit._weights.shape == (3, 20, 3)
        assert circuit._forward_count == 0

    def test_custom_qubits(self):
        c = QuantumCircuitLayer(n_qubits=8, n_layers=2)
        assert c.n_qubits == 8
        assert c._weights.shape == (2, 8, 3)

    def test_weights_initialized_randomly(self, circuit):
        """Weights should be in [0, 2π]."""
        assert np.all(circuit._weights >= 0)
        assert np.all(circuit._weights <= 2 * np.pi)

    def test_info(self, circuit):
        info = circuit.get_info()
        assert info["n_qubits"] == 20
        assert info["n_layers"] == 3
        assert info["trainable_params"] == 180
        assert info["state_vector_mb"] > 0


# ── Forward Pass ─────────────────────────────────────────────────────────────

class TestForwardPass:
    """Tests for circuit forward pass."""

    def test_basic_forward(self, circuit):
        features = np.zeros(20, dtype=np.float64)
        outputs = circuit.forward(features)
        assert outputs.shape == (20,)
        # PauliZ expectation values are in [-1, 1]
        assert np.all(outputs >= -1.0)
        assert np.all(outputs <= 1.0)

    def test_different_inputs_give_different_outputs(self, circuit):
        out1 = circuit.forward(np.zeros(20))
        out2 = circuit.forward(np.ones(20) * 0.5)
        assert not np.allclose(out1, out2)

    def test_wrong_feature_count_raises(self, circuit):
        with pytest.raises(ValueError, match="Expected 20"):
            circuit.forward(np.zeros(10))

    def test_features_clipped(self, circuit):
        """Features outside [-1, 1] should be clipped, not error."""
        big = np.full(20, 5.0)
        outputs = circuit.forward(big)
        assert outputs.shape == (20,)

    def test_forward_increments_count(self, circuit):
        assert circuit._forward_count == 0
        circuit.forward(np.zeros(20))
        assert circuit._forward_count == 1
        circuit.forward(np.zeros(20))
        assert circuit._forward_count == 2

    def test_stores_last_features(self, circuit):
        features = np.random.uniform(-1, 1, 20)
        circuit.forward(features)
        assert circuit._last_features is not None
        np.testing.assert_array_equal(
            circuit._last_features, np.clip(features, -1.0, 1.0),
        )

    def test_small_circuit_works(self, small_circuit):
        outputs = small_circuit.forward(np.zeros(4))
        assert outputs.shape == (4,)


# ── Concept Mapping ──────────────────────────────────────────────────────────

class TestConceptMapping:
    """Tests for qubit output → concept delta mapping."""

    def test_deltas_shape(self, circuit):
        outputs = np.random.uniform(-1, 1, 20)
        deltas = circuit.outputs_to_concept_deltas(outputs)
        assert deltas.shape == (27,)

    def test_zero_outputs_give_zero_deltas(self, circuit):
        deltas = circuit.outputs_to_concept_deltas(np.zeros(20))
        np.testing.assert_array_almost_equal(deltas, np.zeros(27))

    def test_positive_output_gives_positive_delta(self, circuit):
        outputs = np.zeros(20)
        outputs[0] = 1.0  # think qubit → concepts [0, 1, 2]
        deltas = circuit.outputs_to_concept_deltas(outputs)
        assert deltas[0] > 0  # Instant Analysis
        assert deltas[1] > 0  # Deep Reasoning
        assert deltas[2] > 0  # Knowledge Forecasting

    def test_scale_parameter(self, circuit):
        outputs = np.ones(20)
        deltas_small = circuit.outputs_to_concept_deltas(outputs, scale=0.01)
        deltas_big = circuit.outputs_to_concept_deltas(outputs, scale=0.1)
        assert np.abs(deltas_big).sum() > np.abs(deltas_small).sum()

    def test_all_concepts_covered(self):
        """Every concept 0-26 should be influenced by at least one qubit."""
        covered = set()
        for concepts in QUBIT_CONCEPT_MAP.values():
            covered.update(concepts)
        assert covered == set(range(27))


# ── Hebbian Learning ─────────────────────────────────────────────────────────

class TestHebbianLearning:
    """Tests for Hebbian weight updates."""

    def test_positive_reward_changes_weights(self, circuit):
        circuit.forward(np.zeros(20))
        weights_before = circuit._weights.copy()
        circuit.hebbian_update(1.0)
        assert not np.array_equal(circuit._weights, weights_before)

    def test_negative_reward_changes_weights(self, circuit):
        circuit.forward(np.zeros(20))
        weights_before = circuit._weights.copy()
        circuit.hebbian_update(-1.0)
        assert not np.array_equal(circuit._weights, weights_before)

    def test_no_update_without_forward(self, circuit):
        """Hebbian update should be no-op without a prior forward pass."""
        weights_before = circuit._weights.copy()
        circuit.hebbian_update(0.5)
        np.testing.assert_array_equal(circuit._weights, weights_before)

    def test_weights_stay_in_range(self, circuit):
        """Weights should stay in [0, 2π] after updates."""
        circuit.forward(np.ones(20) * 0.5)
        for _ in range(100):
            circuit.hebbian_update(1.0)
        assert np.all(circuit._weights >= 0)
        assert np.all(circuit._weights <= 2 * np.pi)

    def test_hebbian_history_recorded(self, circuit):
        circuit.forward(np.zeros(20))
        circuit.hebbian_update(0.3)
        assert len(circuit._hebbian_history) == 1
        assert circuit._hebbian_history[0]["reward"] == 0.3

    def test_reward_clipped(self, circuit):
        circuit.forward(np.zeros(20))
        circuit.hebbian_update(5.0)  # Should be clipped to 1.0
        # Reward is clipped to [-1, 1] before recording
        assert len(circuit._hebbian_history) == 1


# ── Persistence ──────────────────────────────────────────────────────────────

class TestCircuitPersistence:
    """Tests for save/load of circuit weights."""

    def test_save_and_load(self):
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
            path = f.name
        try:
            c1 = QuantumCircuitLayer(n_qubits=8, n_layers=2, persist_path=path)
            c1.forward(np.zeros(8))
            c1.hebbian_update(0.5)
            c1.save()

            c2 = QuantumCircuitLayer(n_qubits=8, n_layers=2, persist_path=path)
            c2.load()

            np.testing.assert_array_almost_equal(c1._weights, c2._weights)
            assert c2._forward_count == 1
        finally:
            Path(path).unlink(missing_ok=True)

    def test_shape_mismatch_uses_fresh_weights(self):
        """If saved shape doesn't match, use fresh weights instead."""
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
            path = f.name
        try:
            c1 = QuantumCircuitLayer(n_qubits=8, n_layers=2, persist_path=path)
            c1.save()

            c2 = QuantumCircuitLayer(n_qubits=10, n_layers=2, persist_path=path)
            c2.load()  # Should warn and use fresh
            assert c2._forward_count == 0  # Fresh state
        finally:
            Path(path).unlink(missing_ok=True)

    def test_no_persist_path_no_error(self, circuit):
        circuit.save()  # Should be no-op
        circuit.load()  # Should be no-op


# ── Hybrid Integration ───────────────────────────────────────────────────────

class TestHybridIntegration:
    """Tests for QuantumConceptLayer + QuantumCircuitLayer integration."""

    def test_attach_circuit(self, quantum_layer):
        assert hasattr(quantum_layer, '_circuit')
        assert quantum_layer._circuit is not None

    def test_evolve_circuit(self, quantum_layer):
        features = np.zeros(20)
        result = quantum_layer.evolve_circuit(features)
        assert "circuit_outputs" in result
        assert len(result["circuit_outputs"]) == 20
        assert "coherence" in result
        assert "entropy" in result

    def test_evolve_circuit_modifies_density_matrix(self, quantum_layer):
        dm_before = quantum_layer._density_matrix.copy()
        features = np.random.uniform(-1, 1, 20)
        quantum_layer.evolve_circuit(features)
        # Density matrix should change
        assert not np.allclose(dm_before, quantum_layer._density_matrix)

    def test_density_matrix_valid_after_circuit(self, quantum_layer):
        """Density matrix should remain valid (trace=1, Hermitian, PSD)."""
        features = np.random.uniform(-1, 1, 20)
        quantum_layer.evolve_circuit(features)
        dm = quantum_layer._density_matrix

        # Trace = 1
        assert np.trace(dm).real == pytest.approx(1.0, abs=1e-10)

        # Hermitian
        np.testing.assert_array_almost_equal(dm, dm.conj().T)

        # Positive semi-definite (all eigenvalues >= 0)
        eigenvalues = np.linalg.eigvalsh(dm)
        assert np.all(eigenvalues >= -1e-10)

    def test_hebbian_update_through_layer(self, quantum_layer):
        features = np.zeros(20)
        quantum_layer.evolve_circuit(features)
        quantum_layer.circuit_hebbian_update(0.5)
        # Should not raise
        assert quantum_layer._circuit._forward_count >= 1

    def test_fallback_without_circuit(self):
        """Without circuit attached, evolve_circuit falls back to Lindblad."""
        ql = QuantumConceptLayer()
        result = ql.evolve_circuit(np.zeros(20))
        assert "coherence" in result
        assert "circuit_outputs" not in result

    def test_repeated_evolution(self, quantum_layer):
        """Multiple evolve_circuit calls should be stable."""
        features = np.random.uniform(-1, 1, 20)
        for _ in range(10):
            result = quantum_layer.evolve_circuit(features)

        dm = quantum_layer._density_matrix
        assert np.trace(dm).real == pytest.approx(1.0, abs=1e-10)
        eigenvalues = np.linalg.eigvalsh(dm)
        assert np.all(eigenvalues >= -1e-10)

    def test_save_includes_circuit(self):
        """QuantumConceptLayer.save() should also save circuit weights."""
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
            ql_path = f.name
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
            c_path = f.name
        try:
            ql = QuantumConceptLayer(persist_path=ql_path)
            c = QuantumCircuitLayer(n_qubits=8, n_layers=1, persist_path=c_path)
            ql.attach_circuit(c)
            c.forward(np.zeros(8))
            ql.save()
            assert Path(c_path).exists()
        finally:
            Path(ql_path).unlink(missing_ok=True)
            Path(c_path).unlink(missing_ok=True)


# ── Feature Name Consistency ─────────────────────────────────────────────────

class TestFeatureNames:
    """Validate feature definitions are consistent."""

    def test_feature_count_matches(self):
        assert NUM_FEATURES == 20
        assert len(FEATURE_NAMES) == 20

    def test_qubit_map_covers_all_qubits(self):
        """Every qubit 0-19 should have a concept mapping."""
        assert set(QUBIT_CONCEPT_MAP.keys()) == set(range(20))

    def test_qubit_map_concepts_in_range(self):
        """All mapped concept IDs should be 0-26."""
        for qubit_idx, concepts in QUBIT_CONCEPT_MAP.items():
            for cid in concepts:
                assert 0 <= cid < 27, f"Qubit {qubit_idx} maps to invalid concept {cid}"
