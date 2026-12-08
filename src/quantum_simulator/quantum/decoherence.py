"""Decoherence times of one qubit under repeated general amplitude damping.

One step applies DensityMatrixState.general_amplitude_damping with the decay probability gamma per
step and the equilibrium |0> population p. The times are found by evolving the density matrix and
looking for the 1/e decay, then compared with the closed forms:

    population  <Z> - (2p - 1)  decays as (1 - gamma)**n        so T1 = -1/ln(1 - gamma)
    coherence   |rho01|         decays as (1 - gamma)**(n / 2)  so T2 = 2 T1

Both are independent of p, which only sets the equilibrium state.
"""

from dataclasses import dataclass
from math import asin, e, isclose, log, sqrt

import numpy as np
from numpy.typing import ArrayLike, NDArray

from .density_state import DensityMatrixState
from .state import check_probability

MAX_SEARCH_STEPS = 10**9
_TOLERANCE = 1e-12


@dataclass(frozen=True)
class DecoherenceTimes:
    """Measured and closed-form decay times, in steps of the channel."""

    t1: float
    t2: float
    analytic_t1: float
    analytic_t2: float
    gamma: float
    thermal_p: float

    def in_units(self, step_duration: float) -> "DecoherenceTimes":
        """The same times multiplied by the duration of one step."""
        return DecoherenceTimes(
            self.t1 * step_duration, self.t2 * step_duration, self.analytic_t1 * step_duration,
            self.analytic_t2 * step_duration, self.gamma, self.thermal_p,
        )


def damping_angle(gamma: float) -> float:
    """The angle theta with sin(theta)**2 = gamma, which is the parameter of the damping channels."""
    check_probability(gamma)
    return asin(sqrt(gamma))


def analytic_t1(gamma: float) -> float:
    """Population relaxation time -1/ln(1 - gamma) in steps. Infinite for gamma = 0, zero for gamma = 1."""
    check_probability(gamma)
    if gamma == 0:
        return float("inf")
    if gamma == 1:
        return 0.0
    return -1 / log(1 - gamma)


def analytic_t2(gamma: float) -> float:
    """Coherence time, which is twice T1 for pure amplitude damping."""
    return 2 * analytic_t1(gamma)


def evolve(
    matrix: ArrayLike, gamma: float, thermal_p: float, steps: float = 1.0,
) -> NDArray[np.complex128]:
    """Return the 2x2 matrix after `steps` steps of general amplitude damping.

    Steps need not be whole. A semigroup of n steps equals one channel with 1 - (1 - gamma)**n.
    """
    check_probability(gamma)
    check_probability(thermal_p)
    if steps < 0:
        raise ValueError("The number of steps must not be negative.")
    state = DensityMatrixState.from_matrix(matrix)
    if state.n_qubits != 1:
        raise ValueError("Provide a single-qubit density matrix.")
    effective = 1 - (1 - gamma) ** steps
    state.general_amplitude_damping(thermal_p, damping_angle(min(max(effective, 0.0), 1.0)), 0)
    return state.density_matrix()


def _population_offset(matrix: NDArray[np.complex128], thermal_p: float) -> float:
    """<Z> minus its equilibrium value 2p - 1. It decays as (1 - gamma)**n."""
    return float(np.real(matrix[0, 0] - matrix[1, 1])) - (2 * thermal_p - 1)


def _coherence(matrix: NDArray[np.complex128], thermal_p: float) -> float:
    return float(abs(matrix[0, 1]))


def _decay_time(measure, initial: float, gamma: float) -> float:
    """Smallest step count at which measure(n) falls to initial/e, by doubling and bisection."""
    target = abs(initial) / e
    if gamma == 0:
        return float("inf")
    low, high = 0.0, 1.0
    while measure(high) > target:
        low, high = high, high * 2
        if high > MAX_SEARCH_STEPS:
            return float("inf")
    for _ in range(100):
        middle = (low + high) / 2
        if measure(middle) > target:
            low = middle
        else:
            high = middle
        if high - low <= _TOLERANCE * max(high, 1.0):
            break
    return (low + high) / 2


def decoherence_times(matrix: ArrayLike, gamma: float, thermal_p: float = 1.0) -> DecoherenceTimes:
    """Measure T1 and T2 of a single-qubit state under general amplitude damping.

    T1 is when <Z> has covered 1 - 1/e of the way to its equilibrium 2p - 1. T2 is when |rho01| has
    fallen to 1/e of its start. The state must have something to decay: a coherence for T2 and a
    population away from equilibrium for T1.
    """
    check_probability(gamma)
    check_probability(thermal_p)
    start = np.asarray(matrix, dtype=np.complex128)
    if start.shape != (2, 2):
        raise ValueError("Provide a single-qubit density matrix.")
    offset = _population_offset(start, thermal_p)
    coherence = _coherence(start, thermal_p)
    if isclose(offset, 0, abs_tol=1e-9):
        raise ValueError("The population is already at equilibrium, so T1 is undefined. Choose another state.")
    if coherence < 1e-9:
        raise ValueError("The state has no coherence, so T2 is undefined. Choose a superposition.")

    t1 = _decay_time(lambda n: abs(_population_offset(evolve(start, gamma, thermal_p, n), thermal_p)), offset, gamma)
    t2 = _decay_time(lambda n: _coherence(evolve(start, gamma, thermal_p, n), thermal_p), coherence, gamma)
    return DecoherenceTimes(t1, t2, analytic_t1(gamma), analytic_t2(gamma), gamma, thermal_p)
