"""Test sampling, measurement in the 0/1 and +/- bases, and the state after measurement."""

import unittest
from math import sqrt

import numpy as np
from numpy.testing import assert_allclose, assert_array_equal

from quantum_simulator import Circuit, DensityMatrixState, PlacedGate, QuantumState, RunSettings, run

STATE_PREPARATION_GATE = [
    [0.6, -0.8],
    [0.8,  0.6],
]


class TestMeasurement(unittest.TestCase):
    """Check sampled frequencies and collapse on single- and multi-qubit registers."""

    def test_selected_bell_wires_and_spectator(self):
        """Both Bell branches collapse correctly while a third qubit retains its coherence."""
        circuit = Circuit(3, "000", (PlacedGate(0, "H", (0,)), PlacedGate(1, "CNOT", (0, 1)),
                                     PlacedGate(2, "H", (2,))))
        counts = [0, 0]
        for seed in range(512):
            state = run(circuit, RunSettings(seed=seed))
            bit = int(state.measure(0))
            counts[bit] += 1
            self.assertEqual(state.measure(1), str(bit))
            expected = np.zeros(8)
            expected[6 * bit:6 * bit + 2] = 1 / sqrt(2)
            assert_allclose(state.amplitudes, expected)
        self.assertAlmostEqual(counts[0] / sum(counts), 0.5, delta=0.09)

    def test_ordered_partial_measurement_defaults_and_overrides(self):
        """Non-adjacent wires follow caller order and a run basis can be overridden."""
        circuit = Circuit(3, "001", (PlacedGate(0, "H", (0,)), PlacedGate(1, "H", (2,)),
                                     PlacedGate(2, "H", (1,))))
        for density in (False, True):
            state = run(circuit, RunSettings(density=density, basis="hadamard", seed=1))
            self.assertEqual(state.sample(2, 0), "10")
            self.assertEqual(state.measure(2, 0), "10")
            self.assertEqual(state.measure(), "001")
            zero = run(Circuit(1, "0"), RunSettings(density=density, basis="hadamard"))
            self.assertEqual(zero.measure(basis="computational"), "0")
        vector = run(circuit)
        self.assertEqual(vector.measure("hadamard"), "001")

    def test_computational_basis(self):
        """A computational-basis measurement collapses the state to the reported bit."""
        for bits in ("0", "1"):
            with self.subTest(basis=bits):
                state = QuantumState(1)
                state.initialize(bits)
                self.assertEqual(state.measure(), bits)

        state = QuantumState(1, rng=np.random.default_rng(2026))
        state.apply_gate(STATE_PREPARATION_GATE, 0)
        measured = state.measure()
        self.assertIn(measured, ("0", "1"))
        expected = [1, 0] if measured == "0" else [0, 1]
        assert_array_equal(state.amplitudes, expected)
        self.assertEqual(state.measure(), measured)

    def test_plus_minus_basis(self):
        """In the +/- basis, |+> reads 0 and |-> reads 1. Sampling and measuring leave either state unchanged."""
        for bits, sign in (("0", 1), ("1", -1)):
            with self.subTest(basis=bits):
                state = QuantumState(1, rng=np.random.default_rng(2026))
                state.initialize(bits)
                state.apply_gate("H", 0)
                expected = np.array([1, sign]) / sqrt(2)

                self.assertEqual(state.sample(basis="hadamard"), bits)
                assert_allclose(state.amplitudes, expected)
                self.assertEqual(state.measure(basis="hadamard"), bits)
                assert_allclose(state.amplitudes, expected)

    def test_repeated_measurement_in_the_same_basis(self):
        """Measuring again in the same basis repeats the outcome, for state vectors and density matrices."""
        for state_class in (QuantumState, DensityMatrixState):
            for basis in ("computational", "hadamard"):
                with self.subTest(state=state_class.__name__, basis=basis):
                    # Both qubits have two possible outcomes in either basis.
                    state = state_class(2, rng=np.random.default_rng(2026))
                    state.apply_gate(STATE_PREPARATION_GATE, 0)
                    state.apply_gate("H", 1)
                    state.apply_gate("T", 1)

                    first = state.measure(basis=basis)
                    for _ in range(5):
                        self.assertEqual(state.measure(basis=basis), first)

    def test_sampling(self):
        """Sampling preserves the state."""
        state = QuantumState(2, rng=np.random.default_rng(2026))
        state.apply_gate(STATE_PREPARATION_GATE, 1)
        state.apply_gate("S", 1)
        samples = [state.sample() for _ in range(4096)]

        self.assertEqual(set(samples), {"00", "01"})
        frequency_of_00 = samples.count("00") / len(samples)
        self.assertAlmostEqual(frequency_of_00, 0.6**2, delta=0.035)
        assert_allclose(state.amplitudes, [0.6, 0.8j, 0, 0])

    def test_sampling_then_measurement(self):
        """Sampling preserves both five-qubit branches until measurement selects one."""
        state = QuantumState(5, rng=np.random.default_rng(2026))
        state.initialize("01100")
        state.apply_gate("H", 0)
        state.apply_gate("X", 1)
        state.apply_gate("CNOT10", 0, 1)

        before_sampling = state.amplitudes
        possible_results = {"00100", "10100"}
        for _ in range(6):
            self.assertIn(state.sample(), possible_results)
        assert_array_equal(state.amplitudes, before_sampling)

        measured = state.measure()
        self.assertIn(measured, possible_results)
        expected = np.zeros(32)
        expected[int(measured, 2)] = 1
        assert_array_equal(state.amplitudes, expected)
        self.assertEqual(state.measure(), measured)
        self.assertEqual(state.sample(), measured)
