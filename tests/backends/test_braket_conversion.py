"""Read a Braket circuit into the editor and compare QuikQuak's state with Braket's."""

import unittest
from cmath import exp
from math import pi

from braket.circuits import Circuit as BraketCircuit

from quantum_simulator import run
from quantum_simulator.integrations.adapters.braket import circuit_from_braket

from .circuits import assert_same_state


class TestBraketConversion(unittest.TestCase):
    """Convert Braket gates to editor gates in order, keeping the final state."""

    def test_braket_circuit_keeps_its_state_in_the_editor(self):
        """Braket gates, controlled ones too, become built-in gates with the same matrix or matrix gates, and give Braket's final state."""
        braket_circuit = (
            BraketCircuit()
            .h(0)
            .cnot(2, 0)
            .rx(1, 0.3)
            .i(1)
            .cphaseshift(0, 1, pi / 2)
            .cphaseshift(1, 2, pi / 8)
            .ti(2)
            .cswap(0, 1, 2)
            .ry(2, 0.4, control=0)
            .gphase(0.3)
        )
        circuit = circuit_from_braket(braket_circuit)

        names = [gate.name for gate in circuit.execution_order()]
        self.assertEqual(names, ["H", "CNOT", "RX", "CS", "CP", "Tdg", "CSWAP", "CRy"])
        self.assertEqual(circuit.gates[-1].wires, (0, 2))

        # Braket's local simulator can misapply control modifiers, so its own circuit matrix is the reference.
        # The global phase gate is left out, so QuikQuak's state is e^(-0.3i) times Braket's.
        expected = braket_circuit.to_unitary()[:, 0] * exp(-0.3j)
        assert_same_state(run(circuit).amplitudes, expected, "Amazon Braket")


if __name__ == "__main__":
    unittest.main()
