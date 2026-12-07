"""Run Qiskit Aer with QuikQuak's flip noise and compare its density matrices and shot counts with QuikQuak's."""

import unittest
from dataclasses import replace

from numpy.testing import assert_allclose

from quantum_simulator import Circuit, ControlledGate, PlacedGate, RunSettings, run
from quantum_simulator.circuits.gate_library import CircuitGate, GateOperation
from quantum_simulator.simulation.simulators import QISKIT_AER, run_on, shots_on

# Tangle is a gate from a circuit of three operations, and CTangle adds a control to it, so each
# placed gate expands into several instructions. q1 only acts as a control, and q3 stays idle.
NOISE_RULE_CIRCUIT = Circuit(4, "0100", (
    PlacedGate(0, "H", (0,)),
    PlacedGate(1, "Tangle", (0, 2)),
    PlacedGate(2, "CTangle", (1, 2, 0)),
), definitions=(
    CircuitGate("Tangle", 2, (
        GateOperation("CNOT", (0, 1)),
        GateOperation("T", (1,)),
        GateOperation("H", (0,)),
    )),
    ControlledGate("CTangle", "Tangle", 3),
))


class TestAer(unittest.TestCase):
    """Aer applies X then Z, each with probability p, after each placed gate, as QuikQuak does."""

    def test_density_matrices_match_quikquak(self):
        """Without noise, with noise on each gate's wires, and with idle noise, Aer's density matrix equals QuikQuak's."""
        for p, idle_noise in ((0, False), (0.1, False), (0.1, True)):
            settings = RunSettings(density=True, p=p, idle_noise=idle_noise)
            with self.subTest(p=p, idle_noise=idle_noise):
                aer = run_on(QISKIT_AER, NOISE_RULE_CIRCUIT, settings).density_matrix()
                assert_allclose(aer, run(NOISE_RULE_CIRCUIT, settings).density_matrix(), atol=1e-10)

    def test_noisy_shot_counts_approach_the_exact_probabilities(self):
        """20,000 noisy state-vector shots, each drawing its own flips, come within 0.02 of QuikQuak's exact probabilities in either basis."""
        shots = 20_000
        for basis in ("computational", "hadamard"):
            settings = RunSettings(seed=11, p=0.1, basis=basis, idle_noise=True)
            with self.subTest(basis=basis):
                result = shots_on(QISKIT_AER, NOISE_RULE_CIRCUIT, settings, shots)
                exact = run(NOISE_RULE_CIRCUIT, replace(settings, density=True)).probabilities_of(basis=basis)
                assert_allclose(result.exact, exact, atol=1e-10)
                assert_allclose(result.counts / shots, exact, atol=0.02)
