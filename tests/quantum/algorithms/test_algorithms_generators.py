"""Compare generated algorithm circuits with their ideal predictions."""

from math import cos, pi, sin

import numpy as np
from numpy.testing import assert_allclose

from quantum_simulator import run
from quantum_simulator.algorithms import bernstein_vazirani, deutsch_jozsa, grover, quantum_teleportation

from ..case import CircuitTestCase, format_complex, format_probabilities


def _format_matrix(matrix: np.ndarray) -> str:
    """Write a small complex matrix on one line, such as "[[0.5, 0.5i], [-0.5i, 0.5]]"."""
    rows = []
    for row in matrix:
        entries = ", ".join(format_complex(value) for value in row)
        rows.append(f"[{entries}]")
    return f"[{', '.join(rows)}]"


def _format_marked(marks: tuple[str, ...], probabilities) -> str:
    """List the probability of each marked state, such as "001: 0.5, 110: 0.5"."""
    return ", ".join(f"{mark}: {probabilities[int(mark, 2)]:.4g}" for mark in marks)


class TestAlgorithmGenerators(CircuitTestCase):
    """Run each algorithm generator on a few inputs and compare the result with the ideal one."""

    def test_deutsch_jozsa_truth_tables(self):
        """Deutsch-Jozsa: constant truth tables give all zeros on the input wires, balanced ones never do, and other tables have no promised result."""
        for table, prediction, probabilities in (
            ("0000", "Constant", [1, 0, 0, 0]),
            ("1111", "Constant", [1, 0, 0, 0]),
            ("0011", "at least one 1", [0, 0, 1, 0]),
            ("0101", "at least one 1", [0, 1, 0, 0]),
            ("00010111", "at least one 1", [0, 0.25, 0.25, 0, 0.25, 0, 0, 0.25]),
            ("0001", "No promised result", [0.25] * 4),
        ):
            with self.subTest(table=table):
                generated = deutsch_jozsa(table)
                input_wires = range(generated.circuit.qubits - 1)
                received = run(generated.circuit).probabilities_of(*input_wires)
                self.report_circuit(
                    generated.circuit, format_probabilities(probabilities), format_probabilities(received)
                )
                self.assertEqual(generated.oracle_calls, 1)
                self.assertIn(prediction, generated.prediction)
                assert_allclose(received, probabilities, atol=1e-12)

    def test_bernstein_vazirani_recovers_the_hidden_string(self):
        """Bernstein-Vazirani: one query gives the hidden string on the input wires, including leading zeros."""
        for hidden in ("001", "110", "000"):
            with self.subTest(hidden=hidden):
                generated = bernstein_vazirani(hidden)
                received = run(generated.circuit).probabilities_of(0, 1, 2)
                self.report_circuit(generated.circuit, f"{hidden}: 1", format_probabilities(received))
                self.assertEqual(generated.oracle_calls, 1)
                self.assertAlmostEqual(received[int(hidden, 2)], 1)

    def test_grover_amplification(self):
        """Grover: 0, automatic and custom iteration counts give the ideal probability of each marked state."""
        for marks, iterations, calls, per_mark in (
            (("101",), 0, 0, 1 / 8),
            (("101",), None, 2, 121 / 128),
            (("001", "110"), 1, 1, 0.5),
        ):
            with self.subTest(marks=marks, iterations=iterations):
                generated = grover(marks, iterations)
                received = run(generated.circuit).probabilities
                expected = ", ".join(f"{mark}: {per_mark:.4g}" for mark in marks)
                self.report_circuit(generated.circuit, expected, _format_marked(marks, received))
                self.assertEqual(generated.oracle_calls, calls)
                self.assertIn(f"{per_mark * len(marks):.2%}", generated.prediction)
                for mark in marks:
                    self.assertAlmostEqual(received[int(mark, 2)], per_mark)

    def test_teleportation_moves_the_input_state_to_q2(self):
        """Teleportation: q2 ends in the input state of q0 for |0>, |1>, |+i> and a state with a complex phase."""
        for theta, phi in ((0, 0), (pi, 0), (pi / 2, pi / 2), (1.2, -0.75)):
            with self.subTest(theta=theta, phi=phi):
                generated = quantum_teleportation(theta, phi)
                input_state = np.array([cos(theta / 2), np.exp(1j * phi) * sin(theta / 2)])
                expected = np.outer(input_state, input_state.conj())
                received = run(generated.circuit).density_matrix(2)
                self.report_circuit(
                    generated.circuit, f"q2 = {_format_matrix(expected)}", f"q2 = {_format_matrix(received)}"
                )
                assert_allclose(received, expected, atol=1e-12)

    def test_invalid_algorithm_parameters(self):
        """Deutsch-Jozsa, Bernstein-Vazirani and Grover reject invalid truth tables, hidden strings, marked states, iteration counts and circuits over 1000 gates."""
        for build, args, reason in (
            (deutsch_jozsa, ("001",), "power of two"),
            (bernstein_vazirani, ("1x",), "bitstring"),
            (grover, (["01", "1"],), "same width"),
            (grover, (["01", "01"],), "distinct"),
            (grover, (["01"], -1), "non-negative"),
            (grover, (["01"], 1000), "1000 gates"),
        ):
            with self.subTest(generator=build.__name__, args=args):
                with self.assertRaisesRegex(ValueError, reason):
                    build(*args)
