"""Verify optional demo settings and their use at process startup."""

import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from textwrap import dedent

from quantum_simulator.config import Limits, load_limits


class ConfigTests(unittest.TestCase):
    """Check defaults, partial overrides and configuration errors."""

    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "quikquak.toml"

    def test_optional_overrides(self):
        """Without a config file the defaults apply, and limits that depend on an overridden one follow it."""
        self.assertEqual(load_limits(self.path), Limits())
        self.path.write_text("[limits]\nmax_state_qubits = 8\nmax_plot_shots = 100\n")
        limits = load_limits(self.path)
        self.assertEqual(limits.max_circuit_gate_wires, 8)
        self.assertEqual(limits.default_plot_shots, 100)
        self.assertEqual(limits.max_density_qubits, 10)

    def test_invalid_overrides(self):
        """Unknown keys, broken TOML and invalid values give an error that names the config file."""
        for setting in ("max_qubit = 2", "max_qubits = true", "max_qubits = 0", "max_plot_shots = ",
                        "default_plot_shots = 10\nmax_plot_shots = 5"):
            with self.subTest(setting=setting):
                self.path.write_text(f"[limits]\n{setting}\n")
                with self.assertRaisesRegex(ValueError, r"quikquak\.toml"):
                    load_limits(self.path)

    def test_launch_directory_controls_runtime_limits(self):
        """The config file in the launch folder sets the qubit and matrix limits of a new process."""
        self.path.write_text("[limits]\nmax_qubits = 3\nmax_state_qubits = 2\nmax_density_qubits = 1\nmax_matrix_wires = 4\n")
        script = dedent("""\
            from unittest import TestCase
            import numpy as np
            from quantum_simulator import Circuit
            from quantum_simulator.circuits.gate_library import MatrixGate
            from quantum_simulator.quantum.density_state import DensityMatrixState
            from quantum_simulator.quantum.state import QuantumState

            check = TestCase()
            Circuit(3, '000')
            with check.assertRaisesRegex(ValueError, 'from 1 to 3'):
                Circuit(4, '0000')
            with check.assertRaisesRegex(ValueError, 'at most 2'):
                QuantumState(3)
            with check.assertRaisesRegex(ValueError, 'at most 1'):
                DensityMatrixState(2)
            check.assertEqual(MatrixGate('Demo', np.eye(16)).wire_count, 4)
        """)
        result = subprocess.run([sys.executable, "-c", script], cwd=self.path.parent, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
