"""Test state tomography and the T1 and T2 decoherence times."""

import unittest

import numpy as np

from quantum_simulator import Circuit, PlacedGate, run
from quantum_simulator.quantum.decoherence import (
    analytic_t1,
    analytic_t2,
    decoherence_times,
)
from quantum_simulator.quantum.tomography import tomography


class TestTomographyAndDecoherence(unittest.TestCase):
    """Check the rebuilt state and the T1 and T2 times."""

    def test_tomography_rebuilds_a_bell_state(self):
        """Two-qubit tomography with 20,000 shots per setting gives a Bell state with fidelity above 0.99."""
        bell = run(Circuit(2, "00", (PlacedGate(0, "H", (0,)), PlacedGate(1, "CNOT", (0, 1)))))
        result = tomography(bell, (0, 1), shots=20_000, rng=7)
        self.assertGreater(result.fidelity(bell), 0.99)
        self.assertGreaterEqual(np.linalg.eigvalsh(result.rho).min(), -1e-12)

    def test_decoherence_times_match_closed_forms(self):
        """Amplitude damping with gamma = 0.1 has T1 = -1/ln(0.9) and T2 = 2 T1."""
        times = decoherence_times([[0.5, 0.5], [0.5, 0.5]], gamma=0.1)
        self.assertAlmostEqual(times.analytic_t1, -1 / np.log(0.9))
        self.assertAlmostEqual(times.t1, analytic_t1(0.1), places=6)
        self.assertAlmostEqual(times.t2, analytic_t2(0.1), places=6)


if __name__ == "__main__":
    unittest.main()
