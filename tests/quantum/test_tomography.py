"""Test one- and two-qubit tomography against known states and closed-form expectation values."""

import unittest

import numpy as np
from numpy.testing import assert_allclose

from quantum_simulator.quantum.density_state import DensityMatrixState
from quantum_simulator.quantum.purity import purity
from quantum_simulator.quantum.state import QuantumState
from quantum_simulator.quantum.tomography import (
    compare,
    density_from_expectations,
    exact_density_matrix,
    example_states,
    nearest_physical,
    parse_shot_counts,
    pauli_string_matrix,
    shot_sweep,
    tomography,
    trace_distance,
    two_qubit_entropies,
    von_neumann_entropy,
)


def bell_state() -> QuantumState:
    state = QuantumState(2)
    state.apply_gate("H", 0)
    state.apply_gate("CNOT", 0, 1)
    return state


def exact_expectations(rho, n_qubits):
    from itertools import product
    return {
        "".join(label): float(np.real(np.trace(rho @ pauli_string_matrix("".join(label)))))
        for label in product("IXYZ", repeat=n_qubits) if set(label) != {"I"}
    }


class TestReconstruction(unittest.TestCase):
    def test_exact_expectations_give_back_the_matrix(self):
        rng = np.random.default_rng(1)
        for n_qubits in (1, 2):
            vector = rng.normal(size=2**n_qubits) + 1j * rng.normal(size=2**n_qubits)
            vector /= np.linalg.norm(vector)
            mixed = 0.7 * np.outer(vector, vector.conj()) + 0.3 * np.eye(2**n_qubits) / 2**n_qubits
            rebuilt = density_from_expectations(exact_expectations(mixed, n_qubits), n_qubits)
            assert_allclose(rebuilt, mixed, atol=1e-12)

    def test_nearest_physical(self):
        valid = np.diag([0.7, 0.3]).astype(complex)
        assert_allclose(nearest_physical(valid), valid, atol=1e-12)
        invalid = np.diag([0.8, 0.4, 0.1, -0.3]).astype(complex)
        fixed = nearest_physical(invalid)
        eigenvalues = np.linalg.eigvalsh(fixed)
        self.assertGreaterEqual(eigenvalues.min(), -1e-12)
        self.assertAlmostEqual(np.trace(fixed).real, 1.0, places=12)
        assert_allclose(np.sort(eigenvalues)[::-1], [0.7, 0.3, 0, 0], atol=1e-9)


class TestOneQubit(unittest.TestCase):
    def test_bloch_vector_states(self):
        cases = {"|+i>": (0.6, 0.8j), "|1>": (0, 1), "|0>": (1, 0), "tilted": (np.cos(0.4), np.exp(0.9j) * np.sin(0.4))}
        for name, amplitudes in cases.items():
            with self.subTest(state=name):
                state = DensityMatrixState(1)
                state.apply_gate(np.array([[amplitudes[0], -np.conj(amplitudes[1])],
                                           [amplitudes[1], np.conj(amplitudes[0])]]), 0)
                result = tomography(state, (0,), shots=100_000, rng=3)
                assert_allclose(result.rho, state.density_matrix(0), atol=0.02)
                self.assertGreater(result.fidelity(np.array(amplitudes)), 0.99)

    def test_the_y_setting_distinguishes_the_two_y_eigenstates(self):
        plus_i = QuantumState(1)
        plus_i.apply_gate("H", 0)
        plus_i.apply_gate("S", 0)
        result = tomography(plus_i, (0,), shots=2000, rng=0)
        self.assertEqual(result.counts["Y"].tolist(), [2000, 0])
        minus_i = QuantumState(1)
        minus_i.apply_gate("X", 0)
        minus_i.apply_gate("H", 0)
        minus_i.apply_gate("S", 0)
        self.assertEqual(tomography(minus_i, (0,), shots=2000, rng=0).counts["Y"].tolist(), [0, 2000])

    def test_state_is_not_changed(self):
        state = QuantumState(2)
        state.apply_gate("H", 0)
        before = state.amplitudes.copy()
        tomography(state, (0,), shots=50, rng=0)
        assert_allclose(state.amplitudes, before)


class TestTwoQubit(unittest.TestCase):
    def test_bell_state(self):
        result = tomography(bell_state(), (0, 1), shots=50_000, rng=5)
        self.assertEqual(len(result.counts), 9)
        for label, value in {"XX": 1, "YY": -1, "ZZ": 1, "XY": 0, "ZX": 0}.items():
            self.assertAlmostEqual(result.expectations[label], value, delta=5 * result.standard_errors[label] + 1e-9)
        self.assertGreater(result.fidelity(bell_state()), 0.99)
        self.assertAlmostEqual(np.trace(result.rho).real, 1.0, places=9)

    def test_subset_of_a_larger_register_and_qubit_order(self):
        state = QuantumState(3)
        state.apply_gate("H", 2)
        state.apply_gate("CNOT", 2, 0)
        state.apply_gate("X", 1)
        result = tomography(state, (1, 2), shots=20_000, rng=7)
        assert_allclose(result.rho, DensityMatrixState.from_state(state).density_matrix(1, 2), atol=0.03)
        swapped = tomography(state, (2, 1), shots=20_000, rng=7)
        assert_allclose(swapped.rho, DensityMatrixState.from_state(state).density_matrix(2, 1), atol=0.03)

    def test_mixed_state_and_physical_projection(self):
        state = DensityMatrixState.from_state(bell_state())
        state.bit_flip(0.2, 0)
        state.phase_flip(0.1, 1)
        result = tomography(state, (0, 1), shots=30, rng=11)  # few shots: linear inversion may leave the valid set
        self.assertGreaterEqual(np.linalg.eigvalsh(result.rho).min(), -1e-12)
        self.assertAlmostEqual(np.trace(result.rho).real, 1.0, places=9)
        precise = tomography(state, (0, 1), shots=100_000, rng=11)
        assert_allclose(precise.rho, state.density_matrix(), atol=0.02)

    def test_seed_makes_runs_repeatable(self):
        first = tomography(bell_state(), (0, 1), shots=100, rng=4)
        second = tomography(bell_state(), (0, 1), shots=100, rng=4)
        assert_allclose(first.rho, second.rho)


class TestValidation(unittest.TestCase):
    def test_bad_arguments(self):
        state = QuantumState(2)
        for qubits in ((), (0, 1, 1), (0, 5), (-1,), "a"):
            with self.subTest(qubits=qubits), self.assertRaises(ValueError):
                tomography(state, qubits, shots=10)
        for shots in (0, -3, 1.5, "x"):
            with self.subTest(shots=shots), self.assertRaises(ValueError):
                tomography(state, (0,), shots=shots)



class TestEntropy(unittest.TestCase):
    def test_known_values(self):
        self.assertAlmostEqual(von_neumann_entropy(np.diag([1.0, 0.0])), 0.0)
        self.assertAlmostEqual(von_neumann_entropy(np.eye(2) / 2), 1.0)
        self.assertAlmostEqual(von_neumann_entropy(np.eye(4) / 4), 2.0)
        self.assertAlmostEqual(von_neumann_entropy(np.diag([0.75, 0.25])), 0.811278124, places=8)
        self.assertAlmostEqual(von_neumann_entropy(np.eye(2) / 2, base=np.e), np.log(2))

    def test_unitary_invariance(self):
        rho = np.diag([0.7, 0.3]).astype(complex)
        hadamard = np.array([[1, 1], [1, -1]]) / np.sqrt(2)
        self.assertAlmostEqual(von_neumann_entropy(hadamard @ rho @ hadamard.conj().T), von_neumann_entropy(rho))

    def test_base_is_validated(self):
        for base in (1, 0, -2):
            with self.assertRaises(ValueError):
                von_neumann_entropy(np.eye(2) / 2, base)

    def test_pure_two_qubit_states(self):
        parts = two_qubit_entropies(exact_density_matrix(bell_state(), (0, 1)))
        self.assertAlmostEqual(parts["AB"], 0.0)
        self.assertAlmostEqual(parts["A"], 1.0)
        self.assertAlmostEqual(parts["B"], 1.0)
        self.assertAlmostEqual(parts["mutual"], 2.0)

    def test_product_and_mixture(self):
        examples = example_states()
        product_parts = two_qubit_entropies(examples["Product state"].density_matrix(0, 1))
        for key in ("AB", "A", "B", "mutual"):
            self.assertAlmostEqual(product_parts[key], 0.0, places=8)
        mixture = two_qubit_entropies(examples["Classical mixture"].density_matrix(0, 1))
        self.assertAlmostEqual(mixture["AB"], 1.0)
        self.assertAlmostEqual(mixture["mutual"], 1.0)

    def test_requires_a_two_qubit_matrix(self):
        with self.assertRaises(ValueError):
            two_qubit_entropies(np.eye(2) / 2)

    def test_reduced_entropy_of_a_larger_register(self):
        state = QuantumState(3)
        state.apply_gate("H", 0)
        state.apply_gate("CNOT", 0, 1)
        self.assertAlmostEqual(von_neumann_entropy(exact_density_matrix(state, (0,))), 1.0)
        self.assertAlmostEqual(von_neumann_entropy(exact_density_matrix(state, (2,))), 0.0)
        self.assertAlmostEqual(von_neumann_entropy(exact_density_matrix(state, (0, 1))), 0.0)

    def test_exact_matrix_agrees_for_both_state_types(self):
        vector_state = bell_state()
        density = DensityMatrixState.from_matrix(np.outer(vector_state.amplitudes, vector_state.amplitudes.conj()))
        for qubits in ((0,), (1,), (1, 0), (0, 1)):
            assert_allclose(exact_density_matrix(vector_state, qubits), exact_density_matrix(density, qubits), atol=1e-12)

    def test_reconstructed_entropy_method(self):
        result = tomography(bell_state(), (0,), 20000, rng=3)
        self.assertAlmostEqual(result.entropy(), 1.0, places=2)


class TestPurityInTomography(unittest.TestCase):
    def test_two_qubit_purities(self):
        """A Bell pair is pure with each qubit fully mixed, a product state is pure everywhere, a mixture has purity 1/2."""
        bell = two_qubit_entropies(exact_density_matrix(bell_state(), (0, 1)))
        self.assertAlmostEqual(bell["P_AB"], 1.0)
        self.assertAlmostEqual(bell["P_A"], 0.5)
        self.assertAlmostEqual(bell["P_B"], 0.5)
        examples = example_states()
        product = two_qubit_entropies(examples["Product state"].density_matrix(0, 1))
        for key in ("P_AB", "P_A", "P_B"):
            self.assertAlmostEqual(product[key], 1.0, msg=key)
        mixture = two_qubit_entropies(examples["Classical mixture"].density_matrix(0, 1))
        self.assertAlmostEqual(mixture["P_AB"], 0.5)

    def test_purity_and_entropy_agree_on_which_states_are_pure(self):
        """The examples have purity 1 exactly when their entropy is 0."""
        for state in example_states().values():
            rho = state.density_matrix(0, 1)
            self.assertEqual(abs(purity(rho) - 1) < 1e-9, von_neumann_entropy(rho) < 1e-9)

    def test_compare_reports_purity(self):
        """The comparison gives the purity of the reconstructed matrix and of the exact one."""
        rho = example_states()["Classical mixture"].density_matrix(0, 1)
        measured = compare(rho, np.eye(4) / 4)
        self.assertAlmostEqual(measured.purity, 0.5)
        self.assertAlmostEqual(measured.exact_purity, 0.25)


class TestErrorMeasures(unittest.TestCase):
    def test_trace_distance(self):
        zero, one = np.diag([1.0, 0.0]), np.diag([0.0, 1.0])
        self.assertAlmostEqual(trace_distance(zero, zero), 0.0)
        self.assertAlmostEqual(trace_distance(zero, one), 1.0)
        self.assertAlmostEqual(trace_distance(zero, np.eye(2) / 2), 0.5)

    def test_compare_identical_matrices(self):
        rho = example_states()["Entangled (Bell) state"].density_matrix(0, 1)
        measured = compare(rho, rho)
        self.assertAlmostEqual(measured.fidelity, 1.0)
        self.assertAlmostEqual(measured.trace_distance, 0.0)
        self.assertAlmostEqual(measured.frobenius_distance, 0.0)
        self.assertAlmostEqual(measured.entropy, measured.exact_entropy)

    def test_result_compare_matches_function(self):
        state = bell_state()
        result = tomography(state, (0, 1), 500, rng=2)
        exact = exact_density_matrix(state, (0, 1))
        self.assertEqual(result.compare(exact), compare(result.rho, exact))
        self.assertAlmostEqual(result.compare(exact).fidelity, result.fidelity(exact))


class TestShotSweep(unittest.TestCase):
    def test_error_shrinks_with_shots_for_each_example(self):
        for name, state in example_states().items():
            points = shot_sweep(state, (0, 1), [10, 10000], repeats=15, rng=5)
            low, high = points
            self.assertGreater(high.fidelity, low.fidelity, name)
            self.assertLess(high.trace_distance, low.trace_distance, name)
            self.assertGreater(high.fidelity, 0.99, name)

    def test_trace_distance_scales_like_one_over_root_n(self):
        points = shot_sweep(bell_state(), (0, 1), [100, 10000], repeats=30, rng=11)
        ratio = points[0].trace_distance / points[1].trace_distance
        self.assertGreater(ratio, 5)
        self.assertLess(ratio, 20)

    def test_seeded_sweeps_repeat(self):
        state = example_states()["Classical mixture"]
        self.assertEqual(shot_sweep(state, (0, 1), [50], 5, rng=9), shot_sweep(state, (0, 1), [50], 5, rng=9))

    def test_one_qubit_sweep(self):
        points = shot_sweep(bell_state(), (0,), [20, 2000], repeats=10, rng=1)
        self.assertEqual([p.shots for p in points], [20, 2000])
        self.assertAlmostEqual(points[1].entropy, 1.0, places=1)

    def test_sweep_validation(self):
        state = bell_state()
        for counts, repeats in (([], 5), ([0], 5), ([10], 0)):
            with self.assertRaises(ValueError):
                shot_sweep(state, (0, 1), counts, repeats)
        with self.assertRaises(ValueError):
            shot_sweep(state, (0, 0), [10], 5)

    def test_parse_shot_counts(self):
        self.assertEqual(parse_shot_counts("10, 100 1000"), [10, 100, 1000])
        for bad in ("", "ten", "10, 0", "-5", "1.5", " ".join(["10"] * 13)):
            with self.assertRaises(ValueError, msg=bad):
                parse_shot_counts(bad)


class TestExamples(unittest.TestCase):
    def test_examples_are_valid_two_qubit_states(self):
        for name, state in example_states().items():
            rho = state.density_matrix(0, 1)
            self.assertAlmostEqual(np.trace(rho).real, 1.0, msg=name)
            self.assertGreater(np.linalg.eigvalsh(rho).min(), -1e-12, msg=name)

    def test_classical_mixture_has_no_coherence_and_is_not_a_bell_state(self):
        examples = example_states()
        mixture = examples["Classical mixture"].density_matrix(0, 1)
        bell = examples["Entangled (Bell) state"].density_matrix(0, 1)
        self.assertAlmostEqual(abs(mixture[0, 3]), 0.0)
        self.assertAlmostEqual(abs(bell[0, 3]), 0.5)
        self.assertAlmostEqual(compare(mixture, bell).fidelity, 0.5)


if __name__ == "__main__":
    unittest.main()
