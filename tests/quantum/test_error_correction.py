"""Test the three-qubit bit-flip and phase-flip codes against their closed-form fidelities."""

import unittest

import numpy as np
from numpy.testing import assert_allclose

from quantum_simulator.quantum import bit_flip_code, phase_flip_code
from quantum_simulator.quantum.density_state import DensityMatrixState

AMPLITUDES = (0.6, 0.8j)
# Single-qubit error on data wire w: the error gate, and the syndrome each code reads.
SYNDROMES = {0: "10", 1: "11", 2: "01"}


def fresh(code, amplitudes=AMPLITUDES):
    state = DensityMatrixState(5)
    code.prepare(state, amplitudes)
    return state


def expected(p, amplitudes, rounds):
    """Fidelity after `rounds` rounds when a logical flip happens with probability q per round."""
    a, b = amplitudes
    overlap = abs(2 * (np.conj(a) * b).real) ** 2

    def fidelity(q_round):
        q = (1 - (1 - 2 * q_round) ** rounds) / 2
        return (1 - q) + q * overlap

    return fidelity(p), fidelity(bit_flip_code.logical_error_probability(p))


class CodeTests:
    """Tests shared by both codes. Subclasses set `code` and `error_gate`."""

    code = None
    error_gate = None

    def test_prepare_encodes_and_decode_undoes_it(self):
        """Decoding recovers both logical amplitudes on the first wire."""
        state = fresh(self.code)
        self.assertAlmostEqual(self.code.logical_fidelity(state, AMPLITUDES), 1.0, places=9)
        self.code.decode(state)
        assert_allclose(state.probabilities_of(0), [0.36, 0.64], atol=1e-9)
        assert_allclose(state.probabilities_of(1, 2), [1, 0, 0, 0], atol=1e-9)

    def test_every_single_error_is_corrected(self):
        """Recovery preserves the logical superposition after any single data error."""
        for wire in (0, 1, 2):
            with self.subTest(wire=wire):
                state = fresh(self.code)
                state.apply_gate(self.error_gate, wire)
                self.assertLess(self.code.logical_fidelity(state, AMPLITUDES), 1 - 1e-6)
                self.code.correct(state)
                self.assertAlmostEqual(self.code.logical_fidelity(state, AMPLITUDES), 1.0, places=9)
                self.assertAlmostEqual(state.trace, 1.0, places=9)
                assert_allclose(state.probabilities_of(3, 4), [1, 0, 0, 0], atol=1e-9)

    def test_measured_syndrome_names_the_flipped_qubit(self):
        """The parity pair identifies the damaged wire and the ancillas reset."""
        for wire, syndrome in SYNDROMES.items():
            with self.subTest(wire=wire):
                state = fresh(self.code)
                state.apply_gate(self.error_gate, wire)
                self.assertEqual(self.code.correct_measured(state), syndrome)
                self.assertAlmostEqual(self.code.logical_fidelity(state, AMPLITUDES), 1.0, places=9)
        state = fresh(self.code)
        self.assertEqual(self.code.correct_measured(state), "00")

    def test_two_errors_become_a_logical_error(self):
        """Two errors fool the majority vote and exchange the logical amplitudes."""
        state = fresh(self.code)
        state.apply_gate(self.error_gate, 0)
        state.apply_gate(self.error_gate, 2)
        self.code.correct(state)
        a, b = AMPLITUDES
        self.assertAlmostEqual(
            self.code.logical_fidelity(state, AMPLITUDES), abs(2 * (np.conj(a) * b).real) ** 2, places=9,
        )

    def test_memory_matches_closed_form_for_several_rounds(self):
        """Repeated recovery agrees with the probability of an odd number of logical flips."""
        for p, rounds in ((0.1, 1), (0.2, 3), (0.5, 2), (0.7, 4)):
            with self.subTest(p=p, rounds=rounds):
                result = self.code.memory_experiment(p, AMPLITUDES, rounds)
                bare, protected = expected(p, AMPLITUDES, rounds)
                self.assertAlmostEqual(result.unprotected, bare, places=9)
                self.assertAlmostEqual(result.protected, protected, places=9)

    def test_default_state_shows_the_code_helping(self):
        """At ten percent noise the repetition code improves storage fidelity."""
        result = self.code.memory_experiment(0.1)
        self.assertAlmostEqual(result.unprotected, 0.9, places=9)
        self.assertAlmostEqual(result.protected, 1 - self.code.logical_error_probability(0.1), places=9)

    def test_invalid_inputs_are_rejected_and_leave_the_state_alone(self):
        """Preparation and memory experiments enforce their register and input constraints."""
        state = DensityMatrixState(5)
        state.apply_gate("X", 3)
        before = state.density_matrix()
        with self.assertRaisesRegex(ValueError, "ancilla"):
            self.code.prepare(state, AMPLITUDES)
        assert_allclose(state.density_matrix(), before)
        for bad in ((1, 1), (1, 0, 0)):
            with self.assertRaises(ValueError):
                self.code.prepare(DensityMatrixState(5), bad)
        with self.assertRaises(ValueError):
            self.code.prepare(DensityMatrixState(5), AMPLITUDES, data=(0, 1, 1))
        with self.assertRaises(ValueError):
            self.code.prepare(DensityMatrixState(4), AMPLITUDES)
        for bad in (-0.1, 1.5):
            with self.assertRaises(ValueError):
                self.code.memory_experiment(bad)
        for bad in (0, 1.5, "x"):
            with self.assertRaises(ValueError):
                self.code.memory_experiment(0.1, rounds=bad)

    def test_invalid_ancillas_preserve_encoded_data(self):
        """Rejected syndrome operations preserve the logical state and the ancillas."""
        state = fresh(self.code)
        state.apply_gate("X", 3)
        before = state.density_matrix()
        for operation in (self.code.extract_syndrome, self.code.correct, self.code.correct_measured):
            with self.subTest(operation=operation.__name__):
                with self.assertRaisesRegex(ValueError, "ancilla"):
                    operation(state)
                assert_allclose(state.density_matrix(), before, atol=1e-12)

    def test_other_wires_can_be_used(self):
        """Recovery follows the supplied data and ancilla order on a larger register."""
        state = DensityMatrixState(6)
        self.code.prepare(state, AMPLITUDES, data=(5, 2, 0), ancillas=(1, 4))
        state.apply_gate(self.error_gate, 2)
        self.code.correct(state, data=(5, 2, 0), ancillas=(1, 4))
        self.assertAlmostEqual(self.code.logical_fidelity(state, AMPLITUDES, data=(5, 2, 0)), 1.0, places=9)


class TestBitFlipCode(CodeTests, unittest.TestCase):
    code = bit_flip_code
    error_gate = "X"

    def test_phase_errors_are_not_corrected(self):
        """A phase flip survives bit-flip recovery as a logical Z."""
        state = fresh(self.code)
        state.apply_gate("Z", 1)
        self.code.correct(state)
        # A single Z is a logical Z here, which the syndrome cannot see: (|a|^2 - |b|^2)^2.
        self.assertAlmostEqual(self.code.logical_fidelity(state, AMPLITUDES), 0.28**2, places=9)


class TestPhaseFlipCode(CodeTests, unittest.TestCase):
    code = phase_flip_code
    error_gate = "Z"

    def test_bit_errors_are_not_corrected(self):
        """A bit flip survives phase-flip recovery as a logical Z."""
        state = fresh(self.code)
        state.apply_gate("X", 1)
        self.code.correct(state)
        # A single X is a logical Z here, which the syndrome cannot see: (|a|^2 - |b|^2)^2.
        self.assertAlmostEqual(self.code.logical_fidelity(state, AMPLITUDES), 0.28**2, places=9)


if __name__ == "__main__":
    unittest.main()
