"""Test bit-flip and phase-flip noise after each gate, exact on density matrices and random on state vectors."""

import unittest

import numpy as np
from numpy.testing import assert_allclose, assert_array_equal

from quantum_simulator import Circuit, PlacedGate, QuantumState, RunSettings, run
from quantum_simulator.simulation.runner import apply_gates, prepare_state


class TestNoise(unittest.TestCase):
    """After each placed gate, every qubit gets a bit flip and then a phase flip, each with probability p."""

    def test_density_noise_reaches_every_qubit(self):
        """With p = 0.1, X on q0 reads 1 with probability 0.9, the idle q1 reads 1 with 0.1, and |+> reads - with 0.1."""
        settings = RunSettings(density=True, p=0.1, idle_noise=True)
        flipped = run(Circuit(2, "00", (PlacedGate(0, "X", (0,)),)), settings)
        assert_allclose(flipped.probabilities_of(0), [0.1, 0.9])
        assert_allclose(flipped.probabilities_of(1), [0.9, 0.1])

        plus = run(Circuit(1, "0", (PlacedGate(0, "H", (0,)),)), settings)
        assert_allclose(plus.probabilities_of(basis="hadamard"), [0.9, 0.1])

    def test_noise_skips_idle_qubits_by_default(self):
        """With idle noise off, only the gate's wires get flips: the idle q1 stays 0 while X on q0 is flipped."""
        circuit = Circuit(2, "00", (PlacedGate(0, "X", (0,)),))
        exact = run(circuit, RunSettings(density=True, p=0.1))
        assert_allclose(exact.probabilities_of(0), [0.1, 0.9])
        assert_allclose(exact.probabilities_of(1), [1, 0])

        # X makes |10>. The certain bit flip on q0 returns it to |00>, which the phase flip leaves unchanged.
        certain = run(circuit, RunSettings(p=1))
        assert_allclose(certain.amplitudes, [1, 0, 0, 0])

    def test_reported_flips_replay_the_noisy_run(self):
        """Applying the flips a seeded state-vector run reports after each gate to an ideal run reproduces its state."""
        circuit = Circuit(3, "000", (
            PlacedGate(0, "H", (0,)),
            PlacedGate(1, "CNOT", (0, 1)),
            PlacedGate(2, "T", (2,)),
        ))
        noisy = prepare_state(circuit, RunSettings(seed=2, p=0.3))
        reported = list(apply_gates(noisy, circuit, 0.3))
        self.assertTrue(any(flips for _, flips in reported))

        replay = QuantumState(3)
        for gate, flips in reported:
            replay.apply_gate(gate.name, *gate.wires)
            for wire, drawn in flips.items():
                for flip in drawn:
                    replay.apply_gate(flip, wire)
        assert_allclose(replay.amplitudes, noisy.amplitudes, atol=1e-12)

    def test_certain_noise_on_a_state_vector(self):
        """With p = 1, X on q0 turns |00> into |10>, then X and Z on both qubits give -|01>."""
        state = run(Circuit(2, "00", (PlacedGate(0, "X", (0,)),)), RunSettings(p=1, idle_noise=True))
        assert_allclose(state.amplitudes, [0, -1, 0, 0])

    def test_random_runs_average_to_the_density_matrix(self):
        """Seeded state-vector runs average to the exact density-matrix probabilities, and a seed replays its run."""
        # Ideally this gives 01. Each qubit has three flips that change its reading: Z after the first two
        # gates and X after the last for q0, X after every gate for q1. An even number of them keeps
        # the ideal bit, with probability (1 + 0.8**3) / 2 = 0.756.
        circuit = Circuit(2, "00", (
            PlacedGate(0, "H", (0,)),
            PlacedGate(1, "X", (1,)),
            PlacedGate(2, "H", (0,)),
        ))
        exact = run(circuit, RunSettings(density=True, p=0.1, idle_noise=True)).probabilities
        assert_allclose(exact[1], 0.756**2)
        random_runs = [run(circuit, RunSettings(seed=seed, p=0.1, idle_noise=True)).probabilities for seed in range(2000)]
        assert_allclose(np.mean(random_runs, axis=0), exact, atol=0.03)

        replay = RunSettings(seed=7, p=0.1)
        assert_array_equal(run(circuit, replay).amplitudes, run(circuit, replay).amplitudes)
