"""Run the same ideal circuits on QuikQuak and every other simulator and compare the states they return."""

import tracemalloc
import unittest

from quantum_simulator import Circuit, ControlledGate, PlacedGate, RunSettings, run
from quantum_simulator.simulation.simulators import (
    BRAKET,
    EXTERNAL_SIMULATORS,
    QISKIT,
    QSHARP,
    TKET,
    run_on,
)

from .circuits import CIRCUITS, SWAP_WITH_PHASES, assert_same_state, random_circuit, uses_matrix_gate


def _wide_controlled_circuit(wires: int) -> Circuit:
    """W under nested controls on every wire, after an H on each wire."""
    definitions = [SWAP_WITH_PHASES]
    base = "W"
    for wire_count in range(3, wires + 1):
        definitions.append(ControlledGate(f"C{wire_count}", base, wire_count))
        base = f"C{wire_count}"
    gates = (*(PlacedGate(0, "H", (wire,)) for wire in range(wires)), PlacedGate(1, base, tuple(range(wires))))
    return Circuit(wires, "0" * wires, gates, definitions=tuple(definitions))


class TestSimulatorAgreement(unittest.TestCase):
    """Every simulator returns QuikQuak's amplitudes in QuikQuak's wire order, with the same global phase except on Q#."""

    def assert_all_simulators_match(self, circuit, simulators=EXTERNAL_SIMULATORS):
        expected = run(circuit).amplitudes
        for simulator in simulators:
            with self.subTest(simulator=simulator.name):
                if simulator is QSHARP and uses_matrix_gate(circuit):
                    with self.assertRaisesRegex(ValueError, "custom matrix gate"):
                        run_on(simulator, circuit, RunSettings())
                    continue
                actual = run_on(simulator, circuit, RunSettings()).amplitudes
                assert_same_state(actual, expected, simulator.name)

    def test_x_on_q0_gives_10_on_every_simulator(self):
        """X on q0 of two qubits gives |10> on every simulator, with q0 as the left bit."""
        circuit = Circuit(2, "00", (PlacedGate(0, "X", (0,)),))
        for simulator in EXTERNAL_SIMULATORS:
            with self.subTest(simulator=simulator.name):
                state = run_on(simulator, circuit, RunSettings())
                nonzero = [outcome.basis for outcome in state.outcomes() if outcome.probability > 0]
                self.assertEqual(nonzero, ["10"])

    def test_named_circuits_match(self):
        """An asymmetric wire pattern, relative phases, a non-adjacent controlled custom gate, nested controls with an idle wire, and every built-in gate."""
        for name, circuit in CIRCUITS.items():
            with self.subTest(circuit=name):
                self.assert_all_simulators_match(circuit)

    def test_random_circuits_match(self):
        """Ten random circuits of built-in gates and nested custom gates on random wires and initial bits."""
        for seed in range(10):
            with self.subTest(seed=seed):
                self.assert_all_simulators_match(random_circuit(seed))

    def test_wide_controlled_gate_matches_or_is_refused(self):
        """W under ten nested controls spans 12 wires. Simulators that apply controls run it; TKET and Braket explain their limits."""
        circuit = _wide_controlled_circuit(12)
        limited = {TKET: (RuntimeError, "too many qubits"), BRAKET: (ValueError, "limited to 10 wires")}
        self.assert_all_simulators_match(circuit, [s for s in EXTERNAL_SIMULATORS if s not in limited])
        for simulator, (error, reason) in limited.items():
            with self.subTest(simulator=simulator.name), self.assertRaisesRegex(error, reason):
                run_on(simulator, circuit, RunSettings())

    def test_qiskit_runs_a_wide_controlled_gate_without_its_full_matrix(self):
        """Qiskit runs the 12-wire controlled W in less than 16 MiB, though the gate's full matrix needs 256 MiB."""
        circuit = _wide_controlled_circuit(12)
        # The first run imports Qiskit's transpiler, which would count toward the peak.
        run_on(QISKIT, circuit, RunSettings())
        tracemalloc.start()
        try:
            run_on(QISKIT, circuit, RunSettings())
            _, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        self.assertLess(peak, 16 * 2**20)
