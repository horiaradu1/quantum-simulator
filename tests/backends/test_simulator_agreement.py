"""Run the same ideal circuits on QuikQuak and every other simulator and compare the states they return."""

import tracemalloc
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from quantum_simulator import (
    Circuit,
    ControlledGate,
    PlacedGate,
    RunSettings,
    Superposition,
    run,
)
from quantum_simulator.integrations.qasm_file import export_qasm
from quantum_simulator.integrations.qasm_import import import_qasm
from quantum_simulator.simulation.simulators import (
    BRAKET,
    EXTERNAL_SIMULATORS,
    QISKIT,
    QSHARP,
    TKET,
    run_on,
)

from .circuits import (
    CIRCUITS,
    SWAP_WITH_PHASES,
    assert_same_state,
    random_circuit,
    uses_matrix_gate,
)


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
        """X on q0 of two qubits gives |10> on every simulator."""
        circuit = Circuit(2, "00", (PlacedGate(0, "X", (0,)),))
        for simulator in EXTERNAL_SIMULATORS:
            with self.subTest(simulator=simulator.name):
                state = run_on(simulator, circuit, RunSettings())
                nonzero = [outcome.basis for outcome in state.outcomes() if outcome.probability > 0]
                self.assertEqual(nonzero, ["10"])

    def test_superposed_wire_matches(self):
        """A wire starting in 0.6|0> + 0.8i|1> gives QuikQuak's state on every simulator and through QASM."""
        superposition = Superposition(0, 0.6, 0.8j)
        circuit = Circuit(2, "01", (PlacedGate(0, "CNOT", (0, 1)),), initial_superpositions=(superposition,))
        expected = run(circuit).amplitudes
        for simulator in EXTERNAL_SIMULATORS:
            with self.subTest(simulator=simulator.name):
                if simulator is QSHARP:
                    with self.assertRaisesRegex(ValueError, "custom matrix gate"):
                        run_on(simulator, circuit, RunSettings())
                    continue
                assert_same_state(run_on(simulator, circuit, RunSettings()).amplitudes, expected, simulator.name)

        # QASM prepares the wire with RY and RZ, which match up to a global phase.
        with TemporaryDirectory() as directory:
            path = Path(directory) / "superposed.qasm"
            export_qasm(path, circuit)
            imported = run(import_qasm(path)).amplitudes
        self.assertAlmostEqual(abs(np.vdot(imported, expected)), 1)

    def test_named_circuits_match(self):
        """Every simulator gives the same state as QuikQuak on the reference circuits."""
        for name, circuit in CIRCUITS.items():
            with self.subTest(circuit=name):
                self.assert_all_simulators_match(circuit)

    def test_random_circuits_match(self):
        """Every simulator gives the same state as QuikQuak on ten random circuits."""
        for seed in range(10):
            with self.subTest(seed=seed):
                self.assert_all_simulators_match(random_circuit(seed))

    def test_wide_controlled_gate_matches_or_is_refused(self):
        """A gate with ten controls on 12 wires runs on the simulators that support it, and TKET and Braket explain their limits."""
        circuit = _wide_controlled_circuit(12)
        limited = {TKET: (RuntimeError, "too many qubits"), BRAKET: (ValueError, "limited to 10 wires")}
        self.assert_all_simulators_match(circuit, [s for s in EXTERNAL_SIMULATORS if s not in limited])
        for simulator, (error, reason) in limited.items():
            with self.subTest(simulator=simulator.name), self.assertRaisesRegex(error, reason):
                run_on(simulator, circuit, RunSettings())

    def test_qiskit_runs_a_wide_controlled_gate_without_its_full_matrix(self):
        """Qiskit runs the 12-wire controlled gate in under 16 MiB, though its full matrix needs 256 MiB."""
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
