"""Verify exported scripts against the native simulator."""

import io
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

import cirq
import numpy as np
from braket.devices import LocalSimulator
from qdk import qsharp
from qiskit.quantum_info import Statevector

from quantum_simulator import run
from quantum_simulator.integrations.qasm_file import export_qasm
from quantum_simulator.integrations.qasm_import import import_qasm
from quantum_simulator.simulation.simulators import (
    CIRQ,
    EXTERNAL_SIMULATORS,
    PENNYLANE,
    QISKIT,
    QSHARP,
    TKET,
    Simulator,
    adapter,
)

from .circuits import CIRCUITS, assert_same_state, uses_matrix_gate


def _exported_state(simulator: Simulator, source: str, qubits: int) -> np.ndarray:
    """Execute the script and return its circuit's amplitudes in q0-left order."""
    if simulator is QSHARP:
        # A new interpreter, so no qubits or operations remain from the previous script.
        qsharp.init()
    script = {"__name__": "__main__"}
    with redirect_stdout(io.StringIO()):
        exec(compile(source, "<exported script>", "exec"), script)
    if simulator is QISKIT:
        return Statevector.from_instruction(script["qc"]).reverse_qargs().data
    if simulator is TKET:
        return script["qc"].get_statevector()
    if simulator is CIRQ:
        cirq_simulator = cirq.Simulator(dtype=np.complex128)
        return cirq_simulator.simulate(script["qc"], qubit_order=script["q"]).final_state_vector
    if simulator is QSHARP:
        qsharp.eval(f"use qs = Qubit[{qubits}]; QuikQuakCircuit(qs);")
        return np.array(qsharp.dump_machine().as_dense_state())
    if simulator is PENNYLANE:
        return script["circuit"]()
    return LocalSimulator("braket_sv").run(script["qc"].state_vector(), shots=0).result().values[0]


class TestPythonExport(unittest.TestCase):
    """Check Python exports from editor circuits and imported QASM."""

    def test_scripts_build_each_circuit(self):
        """Each exported circuit reproduces QuikQuak's amplitudes."""
        for name, circuit in CIRCUITS.items():
            expected = run(circuit).amplitudes
            for simulator in EXTERNAL_SIMULATORS:
                with self.subTest(circuit=name, simulator=simulator.name):
                    if simulator is QSHARP and uses_matrix_gate(circuit):
                        with self.assertRaisesRegex(ValueError, "custom matrix gate"):
                            adapter(simulator).script(circuit, name)
                        continue
                    source = adapter(simulator).script(circuit, name)
                    assert_same_state(_exported_state(simulator, source, circuit.qubits), expected, simulator.name)

    def test_imported_qasm_exports_to_python(self):
        """A QASM round trip followed by Python export preserves the state."""
        with TemporaryDirectory() as directory:
            path = Path(directory) / "circuit.qasm"
            for name, circuit in CIRCUITS.items():
                export_qasm(path, circuit)
                imported = import_qasm(path)
                expected = run(circuit).amplitudes
                for simulator in EXTERNAL_SIMULATORS:
                    with self.subTest(circuit=name, simulator=simulator.name):
                        if simulator is QSHARP and uses_matrix_gate(imported):
                            with self.assertRaisesRegex(ValueError, "custom matrix gate"):
                                adapter(simulator).script(imported, name)
                            continue
                        source = adapter(simulator).script(imported, name)
                        assert_same_state(_exported_state(simulator, source, circuit.qubits), expected, simulator.name)
