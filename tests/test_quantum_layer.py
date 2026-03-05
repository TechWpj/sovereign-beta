"""Tests for the quantum entanglement layer (Lindblad master equation dynamics)."""
from __future__ import annotations

import json
import math
import os
import tempfile
from pathlib import Path

import numpy as np
import pytest

from sovereign_titan.cognitive.quantum_layer import (
    CONCEPT_LABELS,
    CONCEPT_MODE_MAP,
    THOUGHT_CATEGORY_MAP,
    QuantumConceptLayer,
    _cube_position,
    _shared_axes,
)
from sovereign_titan.tools.quantum_state import QuantumStateTool


# ── TestQuantumConceptLayerInit ───────────────────────────────────────────────

class TestQuantumConceptLayerInit:
    """Verify initial state of the 27-concept layer."""

    def test_density_matrix_shape(self):
        q = QuantumConceptLayer()
        assert q._density_matrix.shape == (27, 27)

    def test_density_matrix_hermitian(self):
        q = QuantumConceptLayer()
        rho = q._density_matrix
        np.testing.assert_allclose(rho, rho.conj().T, atol=1e-10)

    def test_density_matrix_trace_one(self):
        q = QuantumConceptLayer()
        assert np.trace(q._density_matrix).real == pytest.approx(1.0, abs=1e-10)

    def test_density_matrix_positive_semidefinite(self):
        q = QuantumConceptLayer()
        eigenvalues = np.linalg.eigvalsh(q._density_matrix)
        assert np.all(eigenvalues >= -1e-10)

    def test_correlation_matrix_symmetric(self):
        q = QuantumConceptLayer()
        np.testing.assert_allclose(q._correlation, q._correlation.T, atol=1e-10)

    def test_initial_populations_uniform(self):
        q = QuantumConceptLayer()
        populations = np.diag(q._density_matrix).real
        expected = 1.0 / 27
        np.testing.assert_allclose(populations, expected, atol=1e-10)

    def test_default_topology_connects_same_axis_concepts(self):
        q = QuantumConceptLayer()
        # Concepts 0 and 1 share 2 axes → strength 0.5
        assert 1 in q._entanglement_map[0]
        assert 0 in q._entanglement_map[1]
        assert q._correlation[0, 1] == pytest.approx(0.5)

    def test_concept_labels_count(self):
        assert len(CONCEPT_LABELS) == 27


# ── TestLiouvillian ──────────────────────────────────────────────────────────

class TestLiouvillian:
    """Verify Liouvillian superoperator construction."""

    def test_liouvillian_shape(self):
        q = QuantumConceptLayer()
        L = q._build_liouvillian()
        assert L.shape == (729, 729)

    def test_liouvillian_preserves_trace(self):
        """L should map to traceless: Tr(L(rho)) = 0 for any rho."""
        q = QuantumConceptLayer()
        L = q._build_liouvillian()
        # The trace vector: [1,0,...,0,1,0,...] extracts Tr(rho) from vec(rho)
        N = 27
        trace_vec = np.zeros(N * N, dtype=np.complex128)
        for i in range(N):
            trace_vec[i * N + i] = 1.0
        # trace_vec @ L should be zero (trace preservation)
        result = trace_vec @ L
        np.testing.assert_allclose(np.abs(result), 0.0, atol=1e-10)

    def test_propagator_cached(self):
        q = QuantumConceptLayer()
        p1 = q._get_propagator(1.0)
        p2 = q._get_propagator(1.0)
        assert p1 is p2  # Same object (cached)

    def test_propagator_different_dt(self):
        q = QuantumConceptLayer()
        p1 = q._get_propagator(1.0)
        p2 = q._get_propagator(2.0)
        assert not np.allclose(p1, p2)


# ── TestQuantumEvolution ──────────────────────────────────────────────────────

class TestQuantumEvolution:
    """Verify Lindblad evolve() mechanics."""

    def test_evolve_preserves_trace(self):
        q = QuantumConceptLayer()
        q.excite(0, 0.5)
        q.evolve(dt=5.0)
        assert np.trace(q._density_matrix).real == pytest.approx(1.0, abs=1e-8)

    def test_evolve_preserves_hermiticity(self):
        q = QuantumConceptLayer()
        q.excite(0, 0.5)
        q.evolve(dt=5.0)
        np.testing.assert_allclose(
            q._density_matrix, q._density_matrix.conj().T, atol=1e-10,
        )

    def test_evolve_preserves_positivity(self):
        q = QuantumConceptLayer()
        q.excite(0, 0.5)
        q.evolve(dt=5.0)
        eigenvalues = np.linalg.eigvalsh(q._density_matrix)
        assert np.all(eigenvalues >= -1e-10)

    def test_decoherence_drives_toward_mixed(self):
        """Strong decoherence should increase entropy (toward maximally mixed)."""
        q = QuantumConceptLayer(decoherence_rate=5.0)
        # Start near pure state
        q._density_matrix = np.zeros((27, 27), dtype=np.complex128)
        q._density_matrix[0, 0] = 1.0
        q._liouvillian_dirty = True
        entropy_before = q.get_entropy()
        q.evolve(dt=10.0)
        entropy_after = q.get_entropy()
        assert entropy_after > entropy_before

    def test_evolve_returns_summary_dict(self):
        q = QuantumConceptLayer()
        result = q.evolve(dt=1.0)
        assert "dt" in result
        assert "evolution_count" in result
        assert "coherence" in result
        assert "entropy" in result
        assert "dominant" in result
        assert result["evolution_count"] == 1

    def test_multiple_evolutions_converge(self):
        """Many evolution steps should converge toward steady state."""
        q = QuantumConceptLayer(decoherence_rate=1.0)
        q.excite(0, 0.9)
        for _ in range(20):
            q.evolve(dt=5.0)
        # Population variance should be low (near uniform)
        populations = np.diag(q._density_matrix).real
        assert np.var(populations) < 0.01


# ── TestVonNeumannEntropy ────────────────────────────────────────────────────

class TestVonNeumannEntropy:
    """Verify Von Neumann entropy calculation."""

    def test_pure_state_zero_entropy(self):
        q = QuantumConceptLayer()
        # Set to pure state |0><0|
        q._density_matrix = np.zeros((27, 27), dtype=np.complex128)
        q._density_matrix[0, 0] = 1.0
        assert q.get_entropy() == pytest.approx(0.0, abs=1e-10)

    def test_maximally_mixed_max_entropy(self):
        q = QuantumConceptLayer()
        # Set to maximally mixed: I/N
        q._density_matrix = np.eye(27, dtype=np.complex128) / 27
        expected = math.log(27)
        assert q.get_entropy() == pytest.approx(expected, abs=1e-6)

    def test_entropy_bounded(self):
        q = QuantumConceptLayer()
        entropy = q.get_entropy()
        assert 0 <= entropy <= math.log(27) + 1e-6


# ── TestPartialTrace ─────────────────────────────────────────────────────────

class TestPartialTrace:
    """Verify partial trace over 3-qutrit decomposition."""

    def test_partial_trace_shape(self):
        q = QuantumConceptLayer()
        for axis in ("domain", "modality", "temporal"):
            rho_sub = q.partial_trace(axis)
            assert rho_sub.shape == (3, 3)

    def test_partial_trace_hermitian(self):
        q = QuantumConceptLayer()
        for axis in ("domain", "modality", "temporal"):
            rho_sub = q.partial_trace(axis)
            np.testing.assert_allclose(rho_sub, rho_sub.conj().T, atol=1e-10)

    def test_partial_trace_trace_one(self):
        q = QuantumConceptLayer()
        for axis in ("domain", "modality", "temporal"):
            rho_sub = q.partial_trace(axis)
            assert np.trace(rho_sub).real == pytest.approx(1.0, abs=1e-8)

    def test_partial_trace_positive(self):
        q = QuantumConceptLayer()
        for axis in ("domain", "modality", "temporal"):
            rho_sub = q.partial_trace(axis)
            eigenvalues = np.linalg.eigvalsh(rho_sub)
            assert np.all(eigenvalues >= -1e-10)

    def test_invalid_axis_raises(self):
        q = QuantumConceptLayer()
        with pytest.raises(ValueError):
            q.partial_trace("invalid")


# ── TestBornRuleMeasurement ──────────────────────────────────────────────────

class TestBornRuleMeasurement:
    """Verify Born rule measurement with Lüders collapse."""

    def test_measure_returns_probability(self):
        q = QuantumConceptLayer()
        result = q.measure(0)
        assert "probability" in result
        assert 0 <= result["probability"] <= 1.0

    def test_measure_collapses_state(self):
        q = QuantumConceptLayer()
        q.measure(0)
        # After measurement, concept 0 should dominate
        p0 = float(q._density_matrix[0, 0].real)
        assert p0 > 0.5

    def test_measure_preserves_trace(self):
        q = QuantumConceptLayer()
        q.measure(5)
        assert np.trace(q._density_matrix).real == pytest.approx(1.0, abs=1e-8)

    def test_entangled_partners_affected(self):
        q = QuantumConceptLayer()
        # Concept 1 is entangled with concept 0
        p1_before = float(q._density_matrix[1, 1].real)
        q.measure(0)
        p1_after = float(q._density_matrix[1, 1].real)
        assert p1_after != p1_before

    def test_measurement_history_recorded(self):
        q = QuantumConceptLayer()
        q.measure(5)
        assert len(q._measurement_history) == 1
        assert q._measurement_history[0]["concept_id"] == 5

    def test_invalid_concept_raises(self):
        q = QuantumConceptLayer()
        with pytest.raises(ValueError):
            q.measure(27)
        with pytest.raises(ValueError):
            q.measure(-1)

    def test_measure_returns_concept_info(self):
        q = QuantumConceptLayer()
        result = q.measure(0)
        assert result["concept_id"] == 0
        assert result["label"] == "Instant Analysis"
        assert "amplitude" in result
        assert "fidelity" in result


# ── TestHebbianLearning ──────────────────────────────────────────────────────

class TestHebbianLearning:
    """Verify Hebbian entanglement learning."""

    def test_hebbian_strengthens_correlation(self):
        q = QuantumConceptLayer(learning_rate=0.1)
        old_corr = float(q._correlation[0, 1])
        q._update_entanglement(0, 1, co_activation=1.0)
        new_corr = float(q._correlation[0, 1])
        assert new_corr > old_corr

    def test_hebbian_symmetric(self):
        q = QuantumConceptLayer(learning_rate=0.1)
        q._update_entanglement(3, 20, co_activation=0.5)
        assert q._correlation[3, 20] == q._correlation[20, 3]

    def test_hebbian_marks_liouvillian_dirty(self):
        q = QuantumConceptLayer()
        q._liouvillian_dirty = False
        q._update_entanglement(0, 1, co_activation=0.5)
        assert q._liouvillian_dirty is True

    def test_hebbian_clamps_to_one(self):
        q = QuantumConceptLayer(learning_rate=10.0)
        q._update_entanglement(0, 1, co_activation=1.0)
        assert q._correlation[0, 1] <= 1.0

    def test_thought_scored_triggers_hebbian(self):
        q = QuantumConceptLayer(learning_rate=0.1)
        # security concepts: 18, 19, 20
        old_corr = float(q._correlation[18, 19])
        q.on_thought_scored("security", 0.9)
        new_corr = float(q._correlation[18, 19])
        assert new_corr > old_corr


# ── TestQuantumExcitation ─────────────────────────────────────────────────────

class TestQuantumExcitation:
    """Verify excite() mechanics."""

    def test_excite_increases_population(self):
        q = QuantumConceptLayer()
        pop_before = float(q._density_matrix[5, 5].real)
        q.excite(5, 0.3)
        pop_after = float(q._density_matrix[5, 5].real)
        assert pop_after > pop_before

    def test_excite_preserves_trace(self):
        q = QuantumConceptLayer()
        q.excite(0, 0.5)
        assert np.trace(q._density_matrix).real == pytest.approx(1.0, abs=1e-8)

    def test_zero_energy_is_noop(self):
        q = QuantumConceptLayer()
        rho_before = q._density_matrix.copy()
        q.excite(0, 0.0)
        np.testing.assert_allclose(q._density_matrix, rho_before)

    def test_negative_energy_decreases(self):
        q = QuantumConceptLayer()
        q.excite(0, 0.5)  # First boost
        pop_high = float(q._density_matrix[0, 0].real)
        q.excite(0, -0.3)  # Then decrease
        pop_low = float(q._density_matrix[0, 0].real)
        assert pop_low < pop_high

    def test_excite_invalid_concept_raises(self):
        q = QuantumConceptLayer()
        with pytest.raises(ValueError):
            q.excite(27, 0.1)


# ── TestQuantumInterference ───────────────────────────────────────────────────

class TestQuantumInterference:
    """Verify interference from density matrix coherences."""

    def test_single_concept_returns_zero(self):
        q = QuantumConceptLayer()
        assert q.interfere([0]) == 0.0

    def test_empty_list_returns_zero(self):
        q = QuantumConceptLayer()
        assert q.interfere([]) == 0.0

    def test_coherent_state_positive_interference(self):
        """A pure state should have positive off-diagonal elements (constructive)."""
        q = QuantumConceptLayer()
        # Initial pure state |uniform> has positive off-diagonals
        result = q.interfere([0, 1])
        assert result > 0  # Constructive interference for initial coherent state

    def test_interference_returns_float(self):
        q = QuantumConceptLayer()
        result = q.interfere([0, 1, 2])
        assert isinstance(result, float)


# ── TestQuantumEntanglement ───────────────────────────────────────────────────

class TestQuantumEntanglement:
    """Verify entangle/disentangle mechanics."""

    def test_entangle_creates_bidirectional(self):
        q = QuantumConceptLayer()
        q.disentangle(0, 26)
        q.entangle(0, 26, 0.7)
        assert q._correlation[0, 26] == pytest.approx(0.7)
        assert q._correlation[26, 0] == pytest.approx(0.7)
        assert 26 in q._entanglement_map[0]
        assert 0 in q._entanglement_map[26]

    def test_disentangle_removes_correlation(self):
        q = QuantumConceptLayer()
        q.entangle(0, 26, 0.7)
        q.disentangle(0, 26)
        assert q._correlation[0, 26] == 0.0
        assert 26 not in q._entanglement_map[0]
        assert 0 not in q._entanglement_map[26]

    def test_entangle_marks_liouvillian_dirty(self):
        q = QuantumConceptLayer()
        q._liouvillian_dirty = False
        q.entangle(0, 26, 0.7)
        assert q._liouvillian_dirty is True

    def test_cannot_entangle_with_self(self):
        q = QuantumConceptLayer()
        with pytest.raises(ValueError):
            q.entangle(5, 5)

    def test_entanglement_is_symmetric(self):
        q = QuantumConceptLayer()
        q.entangle(3, 20, 0.65)
        assert q._correlation[3, 20] == q._correlation[20, 3]


# ── TestQuantumPersistence ────────────────────────────────────────────────────

class TestQuantumPersistence:
    """Verify save/load mechanics (density matrix format)."""

    def test_save_and_load_roundtrip(self):
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
            path = f.name
        try:
            q1 = QuantumConceptLayer(persist_path=path)
            q1.excite(5, 0.3)
            q1.measure(10)
            q1.evolve(dt=2.0)
            q1.save()

            q2 = QuantumConceptLayer(persist_path=path)
            q2.load()

            np.testing.assert_allclose(
                q1._density_matrix, q2._density_matrix, atol=1e-10,
            )
            assert q1._evolution_count == q2._evolution_count
        finally:
            os.unlink(path)

    def test_load_missing_file_graceful(self):
        q = QuantumConceptLayer(persist_path="/nonexistent/path/quantum.json")
        q.load()  # Should not raise
        assert q._evolution_count == 0

    def test_load_corrupted_file_graceful(self):
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False, mode="w") as f:
            f.write("not valid json {{{")
            path = f.name
        try:
            q = QuantumConceptLayer(persist_path=path)
            q.load()  # Should not raise
            assert q._evolution_count == 0
        finally:
            os.unlink(path)

    def test_save_creates_parent_dirs(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, "sub", "dir", "quantum.json")
            q = QuantumConceptLayer(persist_path=path)
            q.save()
            assert os.path.exists(path)

    def test_load_legacy_format(self):
        """Loading from old amplitude-based format should work."""
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False, mode="w") as f:
            # Write legacy format
            legacy = {
                "amplitudes_real": [1.0 / math.sqrt(27)] * 27,
                "amplitudes_imag": [0.0] * 27,
                "phases": list(np.linspace(0, 2 * np.pi, 27, endpoint=False)),
                "fidelity": [1.0 / 27] * 27,
                "correlation": np.zeros((27, 27)).tolist(),
                "entanglement_map": {str(i): [] for i in range(27)},
            }
            json.dump(legacy, f)
            path = f.name
        try:
            q = QuantumConceptLayer(persist_path=path)
            q.load()
            assert np.trace(q._density_matrix).real == pytest.approx(1.0, abs=1e-6)
        finally:
            os.unlink(path)


# ── TestQuantumSubsystemCallbacks ─────────────────────────────────────────────

class TestQuantumSubsystemCallbacks:
    """Verify subsystem signal receivers."""

    def test_on_thought_scored_excites_concepts(self):
        q = QuantumConceptLayer()
        pop_before = float(q._density_matrix[0, 0].real)
        q.on_thought_scored("self_awareness", 0.9)
        pop_after = float(q._density_matrix[0, 0].real)
        # Concepts 0 and 6 should be affected
        assert pop_after != pop_before

    def test_on_mode_selected_excites_mapped_concepts(self):
        q = QuantumConceptLayer()
        rho_before = q._density_matrix.copy()
        q.on_mode_selected("think", True)
        # State should have changed
        assert not np.allclose(q._density_matrix, rho_before)

    def test_on_security_event_excites_environmental(self):
        q = QuantumConceptLayer()
        rho_before = q._density_matrix.copy()
        q.on_security_event(0.8)
        assert not np.allclose(q._density_matrix, rho_before)

    def test_on_tool_outcome_excites_operational(self):
        q = QuantumConceptLayer()
        rho_before = q._density_matrix.copy()
        q.on_tool_outcome("web_search", True)
        assert not np.allclose(q._density_matrix, rho_before)

    def test_on_metacognitive_health_adjusts_strength(self):
        q = QuantumConceptLayer()
        q.on_metacognitive_health(0.2)
        assert q._entanglement_strength > 0.5
        q.on_metacognitive_health(0.9)
        assert q._entanglement_strength < 0.5

    def test_unknown_category_handled(self):
        q = QuantumConceptLayer()
        q.on_thought_scored("nonexistent_category", 0.5)
        q.on_mode_selected("nonexistent_mode", True)

    def test_callback_clamps_score(self):
        q = QuantumConceptLayer()
        q.on_thought_scored("security", 5.0)
        q.on_thought_scored("security", -2.0)
        q.on_security_event(100.0)
        q.on_metacognitive_health(-1.0)


# ── TestQuantumStateTool ──────────────────────────────────────────────────────

class TestQuantumStateTool:
    """Verify the QuantumStateTool wrapper."""

    def test_summary_returns_state(self):
        q = QuantumConceptLayer()
        tool = QuantumStateTool(quantum_layer=q)
        result = tool.execute(action="summary")
        assert result.success
        assert "Coherence" in result.output

    def test_dominant_returns_top_concepts(self):
        q = QuantumConceptLayer()
        tool = QuantumStateTool(quantum_layer=q)
        result = tool.execute(action="dominant")
        assert result.success
        assert "fidelity=" in result.output

    def test_measure_with_concept_id(self):
        q = QuantumConceptLayer()
        tool = QuantumStateTool(quantum_layer=q)
        result = tool.execute(action="measure", concept_id=0)
        assert result.success
        assert "Instant Analysis" in result.output

    def test_coherence_returns_float(self):
        q = QuantumConceptLayer()
        tool = QuantumStateTool(quantum_layer=q)
        result = tool.execute(action="coherence")
        assert result.success
        assert "Global coherence" in result.output

    def test_entropy_action(self):
        q = QuantumConceptLayer()
        tool = QuantumStateTool(quantum_layer=q)
        result = tool.execute(action="entropy")
        assert result.success
        assert "Von Neumann entropy" in result.output
        assert "purity" in result.output

    def test_partial_trace_action(self):
        q = QuantumConceptLayer()
        tool = QuantumStateTool(quantum_layer=q)
        result = tool.execute(action="partial_trace", axis="domain")
        assert result.success
        assert "domain" in result.output
        assert "Subsystem entropy" in result.output

    def test_partial_trace_all_axes(self):
        q = QuantumConceptLayer()
        tool = QuantumStateTool(quantum_layer=q)
        for axis in ("domain", "modality", "temporal"):
            result = tool.execute(action="partial_trace", axis=axis)
            assert result.success

    def test_invalid_action_returns_error(self):
        q = QuantumConceptLayer()
        tool = QuantumStateTool(quantum_layer=q)
        result = tool.execute(action="invalid_action")
        assert not result.success
        assert "Unknown action" in result.error

    def test_no_quantum_layer_returns_error(self):
        tool = QuantumStateTool(quantum_layer=None)
        result = tool.execute(action="summary")
        assert not result.success

    def test_measure_without_concept_id_returns_error(self):
        q = QuantumConceptLayer()
        tool = QuantumStateTool(quantum_layer=q)
        result = tool.execute(action="measure")
        assert not result.success


# ── TestCubeHelpers ───────────────────────────────────────────────────────────

class TestCubeHelpers:
    """Verify cube position and axis sharing helpers."""

    def test_cube_positions(self):
        assert _cube_position(0) == (0, 0, 0)   # C-A-X
        assert _cube_position(13) == (1, 1, 1)   # O-R-D
        assert _cube_position(26) == (2, 2, 2)   # E-I-P

    def test_shared_axes_same_domain(self):
        assert _shared_axes(0, 4) == 1

    def test_shared_axes_adjacent(self):
        assert _shared_axes(0, 1) == 2

    def test_shared_axes_none(self):
        assert _shared_axes(0, 13) == 0
