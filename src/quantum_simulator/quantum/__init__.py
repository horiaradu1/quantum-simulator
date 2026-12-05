"""Represent quantum states, gates, noise and measurement."""

from .density_state import DensityMatrixState
from .state import QuantumState

type SimulatedState = QuantumState | DensityMatrixState
