"""Test the Kraus noise channels on density matrices and the rule for which gates they follow."""

import unittest
from math import pi

import numpy as np
from numpy.testing import assert_allclose

from quantum_simulator import ChannelNoise, Circuit, PlacedGate, RunSettings, run
from quantum_simulator.quantum.density_state import DensityMatrixState

PLUS = np.array([[1, 1], [1, 1]]) / 2


class TestChannels(unittest.TestCase):
    """Check each Kraus channel on a one-qubit density matrix and in a run."""

    def test_channels_give_their_textbook_states(self):
        """Full amplitude damping sends |1> to |0>, full phase damping and depolarizing clear the coherence of |+>."""
        excited = DensityMatrixState.from_matrix([[0, 0], [0, 1]])
        excited.amplitude_damping(pi / 2, 0)
        assert_allclose(excited.density_matrix(), [[1, 0], [0, 0]], atol=1e-12)

        dephased = DensityMatrixState.from_matrix(PLUS)
        dephased.phase_damping(pi / 2, 0)
        assert_allclose(dephased.density_matrix(), np.eye(2) / 2, atol=1e-12)

        depolarized = DensityMatrixState.from_matrix(PLUS)
        depolarized.depolarizing(1, 0)
        assert_allclose(depolarized.density_matrix(), np.eye(2) / 2, atol=1e-12)

        flipped = DensityMatrixState.from_matrix([[1, 0], [0, 0]])
        flipped.bit_phase_flip(1, 0)
        assert_allclose(flipped.density_matrix(), [[0, 0], [0, 1]], atol=1e-12)

    def test_channel_runs_only_after_matching_gates(self):
        """A channel limited to H gates on q1 damps q1 after its H and leaves the X on q0 untouched."""
        circuit = Circuit(2, "00", (PlacedGate(0, "X", (0,)), PlacedGate(0, "H", (1,))))
        damping = ChannelNoise("phase_damping", (pi / 2,), wire=1, gate="H")
        state = run(circuit, RunSettings(density=True, channels=(damping,)))
        assert_allclose(state.probabilities_of(0), [0, 1], atol=1e-12)
        assert_allclose(state.probabilities_of(1, basis="hadamard"), [0.5, 0.5], atol=1e-12)

    def test_state_vector_runs_refuse_channels(self):
        """Channels need the density-matrix simulation."""
        circuit = Circuit(1, "0", (PlacedGate(0, "H", (0,)),))
        with self.assertRaisesRegex(ValueError, "Choose Density matrix"):
            run(circuit, RunSettings(channels=(ChannelNoise("depolarizing", (0.1,)),)))


if __name__ == "__main__":
    unittest.main()
