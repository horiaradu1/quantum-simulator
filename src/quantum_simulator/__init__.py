"""Expose circuits, runs, state vectors and density matrices for simulations in Python."""

import logging

from .circuits.circuit import Circuit, PlacedGate, Superposition
from .circuits.gate_library import (
    CircuitGate,
    ControlledGate,
    GateOperation,
    MatrixGate,
)
from .quantum.channels import ChannelNoise
from .quantum.density_state import DensityMatrixState
from .quantum.fidelity import fidelity
from .quantum.purity import purity, reduced_purity
from .quantum.state import Outcome, QuantumState
from .serialization.state_document import state_to_dict
from .simulation.runner import run
from .simulation.settings import RunSettings

__all__ = [
    "ChannelNoise", "Circuit", "CircuitGate", "ControlledGate", "DensityMatrixState", "GateOperation", "MatrixGate",
    "Outcome", "PlacedGate", "QuantumState", "RunSettings", "Superposition", "fidelity", "purity", "reduced_purity",
    "run", "state_to_dict",
]

# As a library, QuikQuak leaves printing log records to the app's event log or the caller's own handlers.
logging.getLogger(__name__).addHandler(logging.NullHandler())
