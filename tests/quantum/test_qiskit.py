"""Run the same ideal circuits with QuikQuak and Qiskit and compare the states they return."""

import unittest
from math import pi

from numpy.testing import assert_allclose

from quantum_simulator import Circuit, ControlledGate, MatrixGate, PlacedGate, RunSettings, run
from quantum_simulator.simulation.simulators import run_on_qiskit


class TestQiskit(unittest.TestCase):
    """Qiskit results use QuikQuak's wire order and keep every phase."""

    def test_x_on_q0_gives_10_in_both_simulators(self):
        """X on q0 of two qubits gives |10> in both simulators, with q0 as the left bit."""
        circuit = Circuit(2, "00", (PlacedGate(0, "X", (0,)),))
        for name, state in (("QuikQuak", run(circuit)), ("Qiskit", run_on_qiskit(circuit, RunSettings()))):
            with self.subTest(simulator=name):
                nonzero = [outcome.basis for outcome in state.outcomes() if outcome.probability > 0]
                self.assertEqual(nonzero, ["10"])

    def test_amplitudes_match_including_global_phase(self):
        """Nonzero initial bits, a rotation and a controlled two-wire custom gate give the same complex amplitudes."""
        # W is not symmetric in its two wires, so a reversed wire order would change the result.
        swap_with_phases = MatrixGate(
            "W",
            [
                [1, 0, 0, 0],
                [0, 0, 1j, 0],
                [0, 1, 0, 0],
                [0, 0, 0, -1],
            ],
        )
        gates = (
            PlacedGate(0, "RY", (0,), pi / 3),
            PlacedGate(0, "H", (1,)),
            PlacedGate(1, "CW", (2, 0, 1)),
        )
        definitions = (swap_with_phases, ControlledGate("CW", "W", 3))
        circuit = Circuit(3, "101", gates, definitions=definitions)

        assert_allclose(run_on_qiskit(circuit, RunSettings()).amplitudes, run(circuit).amplitudes, atol=1e-12)
