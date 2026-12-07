"""Primitive instructions produced by expanding a circuit's user gates."""

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

# A built-in controlled gate is its base gate with this many of its own wires as controls.
_BASES = {
    "CNOT": ("X", 1),
    "CH": ("H", 1),
    "CY": ("Y", 1),
    "CZ": ("Z", 1),
    "CS": ("S", 1),
    "CT": ("T", 1),
    "TOFFOLI": ("X", 2),
}


@dataclass(frozen=True, eq=False)
class Instruction:
    """A named or matrix gate on ordered targets, conditioned on its enclosing controls."""

    gate: str
    wires: tuple[int, ...]
    controls: tuple[int, ...] = ()
    angle: float | None = None
    matrix: NDArray[np.complex128] | None = None

    def base_form(self) -> tuple[str, tuple[int, ...], tuple[int, ...]]:
        """Return the uncontrolled base gate, every control wire and the target wires.

        For example, CNOT on (0, 1) under a control on 2 is X on 1, controlled by 2 and 0.
        """
        base, own_controls = _BASES.get(self.gate, (self.gate, 0))
        return base, (*self.controls, *self.wires[:own_controls]), self.wires[own_controls:]
