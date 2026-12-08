"""Test backend comparisons against QuikQuak."""

import unittest
from unittest.mock import patch

import numpy as np
from numpy.testing import assert_allclose

from quantum_simulator import Circuit, PlacedGate, RunSettings, run
from quantum_simulator.application.backend_comparison import Status, compare_backends
from quantum_simulator.quantum.density_state import MAX_DENSITY_QUBITS
from quantum_simulator.simulation.simulators import (
    CIRQ,
    EXTERNAL_SIMULATORS,
    QISKIT,
    QISKIT_AER,
    QUIKQUAK,
    QSHARP,
    TKET,
    adapter,
)

from .circuits import ASYMMETRIC_WIRES, NON_ADJACENT_CONTROLLED_GATE, RELATIVE_PHASE


class TestBackendComparison(unittest.TestCase):
    """Check state agreement and per-backend status."""

    def test_every_simulator_matches_quikquak(self):
        """Every simulator matches QuikQuak on wire order, relative phase and a non-adjacent controlled gate."""
        circuits = {
            "asymmetric wire pattern": ASYMMETRIC_WIRES,
            "rotation with relative phase": RELATIVE_PHASE,
            "non-adjacent controlled custom gate": NON_ADJACENT_CONTROLLED_GATE,
        }
        for name, circuit in circuits.items():
            results = list(compare_backends(circuit, RunSettings()))
            self.assertEqual([result.simulator for result in results], [QUIKQUAK, *EXTERNAL_SIMULATORS])
            self.assertEqual(results[0].status, Status.REFERENCE)
            expected = run(circuit).amplitudes
            for result in results[1:]:
                with self.subTest(circuit=name, simulator=result.simulator.name):
                    if result.simulator is QSHARP and circuit is NON_ADJACENT_CONTROLLED_GATE:
                        self.assertEqual(result.status, Status.SKIPPED)
                        self.assertIn("custom matrix gate W", result.reason)
                        continue
                    self.assertEqual(result.status, Status.MATCHES, result.reason)
                    phase = np.exp(1j * result.global_phase)
                    assert_allclose(result.state.amplitudes, expected * phase, atol=1e-10)

    def test_global_phase_is_reported_but_a_relative_phase_differs(self):
        """A global phase still counts as a match, but a flipped relative phase does not."""
        cirq = adapter(CIRQ)
        final_state = cirq.final_state

        def with_global_phase(circuit):
            return final_state(circuit) * np.exp(0.3j)

        def with_relative_phase(circuit):
            amplitudes = final_state(circuit).copy()
            amplitudes[np.flatnonzero(np.abs(amplitudes) > 0.1)[0]] *= -1
            return amplitudes

        with patch.object(cirq, "final_state", with_global_phase):
            _, shifted = compare_backends(RELATIVE_PHASE, RunSettings(), [CIRQ])
        self.assertEqual(shifted.status, Status.MATCHES)
        self.assertAlmostEqual(shifted.global_phase, 0.3)

        with patch.object(cirq, "final_state", with_relative_phase):
            _, flipped = compare_backends(RELATIVE_PHASE, RunSettings(), [CIRQ])
        self.assertEqual(flipped.status, Status.DIFFERS)
        self.assertLess(flipped.fidelity, 0.99)
        assert_allclose(flipped.state.probabilities_of(), run(RELATIVE_PHASE).probabilities_of(), atol=1e-12)

    def test_density_reference_compares_with_the_density_matrix(self):
        """A noise-free state vector matches its own density matrix."""
        results = list(compare_backends(NON_ADJACENT_CONTROLLED_GATE, RunSettings(density=True), [QISKIT, CIRQ]))
        for result in results[1:]:
            with self.subTest(simulator=result.simulator.name):
                self.assertEqual(result.status, Status.MATCHES)
                self.assertIsNone(result.global_phase)

    def test_aer_compares_noise_as_a_density_matrix(self):
        """With noise, Aer's density matrix matches QuikQuak's, and a noisy state vector is skipped as one random run."""
        _, exact = compare_backends(NON_ADJACENT_CONTROLLED_GATE, RunSettings(density=True, p=0.1), [QISKIT_AER])
        self.assertEqual(exact.status, Status.MATCHES, exact.reason)
        _, random_run = compare_backends(NON_ADJACENT_CONTROLLED_GATE, RunSettings(p=0.1), [QISKIT_AER])
        self.assertEqual(random_run.status, Status.SKIPPED)
        self.assertIn("Choose Density matrix", random_run.reason)

    def test_runs_that_cannot_compare_say_why(self):
        """The comparison says why a run was skipped: unsupported settings, an SDK error or no reference result."""
        _, noisy = compare_backends(ASYMMETRIC_WIRES, RunSettings(p=0.1), [QISKIT])
        self.assertEqual((noisy.status, noisy.reason), (Status.SKIPPED, "No noise simulation. Set Noise p to 0 to compare."))

        wide = Circuit(12, "0" * 12, (PlacedGate(0, "H", (11,)),))
        _, tket = compare_backends(wide, RunSettings(), [TKET])
        self.assertEqual(tket.status, Status.FAILED)
        self.assertIn("too many qubits", tket.reason)

        with patch.object(adapter(CIRQ), "final_state", side_effect=RuntimeError("The SDK broke.")):
            results = list(compare_backends(ASYMMETRIC_WIRES, RunSettings(), [CIRQ, QISKIT]))
        self.assertEqual([result.status for result in results], [Status.REFERENCE, Status.FAILED, Status.MATCHES])
        self.assertEqual(results[1].reason, "RuntimeError: The SDK broke.")

        too_wide = Circuit(MAX_DENSITY_QUBITS + 1, "0" * (MAX_DENSITY_QUBITS + 1))
        results = list(compare_backends(too_wide, RunSettings(density=True)))
        self.assertEqual([(result.simulator, result.status) for result in results], [(QUIKQUAK, Status.FAILED)])
