"""Compare gate sequences that should produce the same final state."""

from numpy.testing import assert_allclose

from quantum_simulator import QuantumState

from .case import CircuitTestCase, apply_operations, format_amplitudes

# The asymmetric complex amplitudes make swapping q0 and q3 observable.
_PREPARATION = (("H", 0), ("CNOT", 0, 3), ("S", 3), ("H", 0), ("H", 1), ("T", 1))


class TestCircuitEquivalences(CircuitTestCase):
    """Check gate sequences that should give the same state."""

    def assert_circuits_match(self, operations, expected):
        state = self.run_operations("0010", _PREPARATION + operations)
        expected_state = apply_operations("0010", _PREPARATION + expected)
        self.report_result(format_amplitudes(expected_state.amplitudes), format_amplitudes(state.amplitudes))
        assert_allclose(state.amplitudes, expected_state.amplitudes, rtol=0, atol=1e-12)

    def test_hadamard_conjugation(self):
        """H, X, H gives the same state as Z."""
        self.assert_circuits_match((("H", 1), ("X", 1), ("H", 1)), (("Z", 1),))

    def test_hadamard_twice(self):
        """H twice restores the starting state."""
        initial_state = QuantumState(3)
        initial_state.initialize("110")

        state = self.run_operations("110", (("H", 1), ("H", 1)))
        self.report_result(format_amplitudes(initial_state.amplitudes), format_amplitudes(state.amplitudes))

        assert_allclose(state.amplitudes, initial_state.amplitudes, atol=1e-12)

    def test_swap_decomposition(self):
        """Three CNOTs with alternating control give the same state as SWAP."""
        alternating_cnots = (("CNOT", 0, 3), ("CNOT", 3, 0), ("CNOT", 0, 3))
        self.assert_circuits_match(alternating_cnots, (("SWAP", 0, 3),))
