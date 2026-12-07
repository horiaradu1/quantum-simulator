"""Verify exported scripts against the native simulator."""

import io
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from quantum_simulator import run
from quantum_simulator.integrations.qasm_file import export_qasm
from quantum_simulator.integrations.qasm_import import import_qasm
from quantum_simulator.simulation.simulators import PYTHON_EXPORT_SIMULATORS, QISKIT, QSHARP, Simulator, adapter

from .circuits import CIRCUITS, assert_same_state, uses_matrix_gate


def _exported_state(simulator: Simulator, source: str) -> np.ndarray:
    """Execute the script and return the state its own run gives, in q0-left order."""
    script = {"__name__": "__main__"}
    with redirect_stdout(io.StringIO()):
        exec(compile(source, "<exported script>", "exec"), script)
    state = script["state"]
    if simulator is QISKIT:
        return state.reverse_qargs().data
    if simulator is QSHARP:
        return np.array(state.as_dense_state())
    return state


class TestPythonExport(unittest.TestCase):
    """Check Python exports from editor circuits and imported QASM."""

    def test_scripts_build_each_circuit(self):
        """Each exported script starts from all zeros and its run reproduces QuikQuak's amplitudes."""
        for name, circuit in CIRCUITS.items():
            expected = run(circuit).amplitudes
            for simulator in PYTHON_EXPORT_SIMULATORS:
                with self.subTest(circuit=name, simulator=simulator.name):
                    if simulator is QSHARP and uses_matrix_gate(circuit):
                        with self.assertRaisesRegex(ValueError, "custom matrix gate"):
                            adapter(simulator).script(circuit, name)
                        continue
                    source = adapter(simulator).script(circuit, name)
                    assert_same_state(_exported_state(simulator, source), expected, simulator.name)

    def test_imported_qasm_exports_to_python(self):
        """A QASM round trip followed by Python export preserves the state."""
        with TemporaryDirectory() as directory:
            path = Path(directory) / "circuit.qasm"
            for name, circuit in CIRCUITS.items():
                export_qasm(path, circuit)
                imported = import_qasm(path)
                expected = run(circuit).amplitudes
                for simulator in PYTHON_EXPORT_SIMULATORS:
                    with self.subTest(circuit=name, simulator=simulator.name):
                        if simulator is QSHARP and uses_matrix_gate(imported):
                            with self.assertRaisesRegex(ValueError, "custom matrix gate"):
                                adapter(simulator).script(imported, name)
                            continue
                        source = adapter(simulator).script(imported, name)
                        assert_same_state(_exported_state(simulator, source), expected, simulator.name)
