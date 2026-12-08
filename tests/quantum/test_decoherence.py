"""Test the T1 and T2 decoherence times under amplitude damping."""

import unittest

import numpy as np

from quantum_simulator.quantum.decoherence import (
    analytic_t1,
    analytic_t2,
    decoherence_times,
)


class TestDecoherence(unittest.TestCase):
    """Check the measured T1 and T2 against their closed forms."""

    def test_decoherence_times_match_closed_forms(self):
        """Amplitude damping with gamma = 0.1 has T1 = -1/ln(0.9) and T2 = 2 T1."""
        times = decoherence_times([[0.5, 0.5], [0.5, 0.5]], gamma=0.1)
        self.assertAlmostEqual(times.analytic_t1, -1 / np.log(0.9))
        self.assertAlmostEqual(times.t1, analytic_t1(0.1), places=6)
        self.assertAlmostEqual(times.t2, analytic_t2(0.1), places=6)


if __name__ == "__main__":
    unittest.main()
