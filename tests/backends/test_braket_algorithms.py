"""Build each Amazon Braket library algorithm for the editor and compare QuikQuak's state with Braket's."""

import unittest
import warnings

import numpy as np
from braket.circuits import Circuit as BraketCircuit

from quantum_simulator import run
from quantum_simulator.integrations.adapters.braket import circuit_from_braket
from quantum_simulator.integrations.braket_algorithms import ALGORITHMS, algorithm_text, braket_circuit


def braket_state(original: BraketCircuit, qubits: int) -> np.ndarray:
    """The state Braket's own circuit matrix gives from all zeros, with an identity on each unused wire."""
    gates_only = BraketCircuit()
    for instruction in original.instructions:
        gates_only.add_instruction(instruction)
    used = {int(qubit) for qubit in original.qubits}
    for wire in range(qubits):
        if wire not in used:
            gates_only.i(wire)
    # Braket's local simulator can misapply control modifiers, as in HHL, so its circuit matrix is the reference.
    return gates_only.to_unitary()[:, 0]


class TestBraketAlgorithms(unittest.TestCase):
    """Open every library algorithm with its starting values and keep Braket's final state."""

    def test_invalid_oracle_states_and_couplings(self):
        """Invalid marked states and Ising couplings are rejected before the library builds a different circuit."""
        cases = (
            ("quantum_counting", "marked_states", "1, 1", "only once"),
            ("quantum_counting", "marked_states", "4", "from 0 to 3"),
            ("quantum_approximate_optimization", "ising", "0, i; 0, 0", "real numbers"),
            ("quantum_approximate_optimization", "ising", "0, 1", "square matrix"),
        )
        for folder, key, value, message in cases:
            with self.subTest(folder=folder, value=value):
                algorithm = next(item for item in ALGORITHMS if item.folder == folder)
                entries = {parameter.key: parameter.default for parameter in algorithm.parameters}
                entries[key] = value
                with self.assertRaisesRegex(ValueError, message):
                    braket_circuit(algorithm, entries)

    def test_every_algorithm_keeps_braket_state(self):
        """Each algorithm has a name and link from its .md file, and its converted circuit gives Braket's state."""
        for algorithm in ALGORITHMS:
            with self.subTest(algorithm.folder):
                text = algorithm_text(algorithm)
                self.assertTrue(text.name and text.markdown)
                self.assertTrue(text.url.startswith("https://github.com/amazon-braket/amazon-braket-algorithm-library"))

                entries = {parameter.key: parameter.default for parameter in algorithm.parameters}
                with warnings.catch_warnings():
                    # Converting HHL from Qiskit warns that QPUs may not support every OpenQASM feature.
                    warnings.simplefilter("ignore")
                    original = braket_circuit(algorithm, entries)
                circuit = circuit_from_braket(original)
                expected = braket_state(original, circuit.qubits)
                # HHL's global phase gates are left out, so compare up to a global phase:
                # |<expected|actual>|^2 is 1 only when the states differ by at most a phase.
                overlap = abs(np.vdot(expected, run(circuit).amplitudes)) ** 2
                self.assertAlmostEqual(overlap, 1, places=9)


if __name__ == "__main__":
    unittest.main()
