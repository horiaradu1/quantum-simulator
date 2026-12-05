"""Describe how an editor lists, places, draws and explains each built-in gate.

Gate IDs match the names that gate_matrix accepts. GATE_CATALOG lists them in palette order.
"""

from dataclasses import dataclass
from enum import Enum, auto


class WireMark(Enum):
    """A circuit symbol that a gate draws on one of its wires."""

    CONTROL = auto()
    NOT = auto()
    SWAP = auto()


@dataclass(frozen=True)
class GateSpec:
    """A gate's palette label, its number of wires, and its circuit symbol.

    Each symbol is a mark or the text of a box drawn on that wire, in the gate's wire order.
    A gate without symbols is drawn as a control dot on each of its first control_count wires
    and one box over the other wires, labelled box_label or, without one, the gate's label.
    """

    label: str
    wire_count: int
    symbols: tuple[WireMark | str, ...] | None = None
    description: str = ""
    control_count: int = 0
    box_label: str | None = None


GATE_CATALOG: dict[str, GateSpec] = {
    "H": GateSpec("H", 1, description="Hadamard. Maps |0> to |+> and |1> to |->."),
    "X": GateSpec("X", 1, description="Pauli-X, or NOT. Swaps |0> and |1>."),
    "Y": GateSpec("Y", 1, description="Pauli-Y. Maps |0> to i|1> and |1> to -i|0>."),
    "Z": GateSpec("Z", 1, description="Pauli-Z. Multiplies |1> by -1."),
    "S": GateSpec("S", 1, description="Phase gate. Multiplies |1> by i."),
    "T": GateSpec("T", 1, description="T gate. Multiplies |1> by e^(i*pi/4)."),
    "CNOT": GateSpec(
        "CNOT", 2, (WireMark.CONTROL, WireMark.NOT),
        description="Controlled-X. Flips the target when the control is 1.",
    ),
    "CH": GateSpec(
        "CH", 2, (WireMark.CONTROL, "H"),
        description="Controlled-H. Applies H to the target when the control is 1.",
    ),
    "CY": GateSpec(
        "CY", 2, (WireMark.CONTROL, "Y"),
        description="Controlled-Y. Applies Y to the target when the control is 1.",
    ),
    "CZ": GateSpec(
        "CZ", 2, (WireMark.CONTROL, "Z"),
        description="Controlled-Z. Multiplies |11> by -1.",
    ),
    "CS": GateSpec(
        "CS", 2, (WireMark.CONTROL, "S"),
        description="Controlled-S. Multiplies |11> by i.",
    ),
    "CT": GateSpec(
        "CT", 2, (WireMark.CONTROL, "T"),
        description="Controlled-T. Multiplies |11> by e^(i*pi/4).",
    ),
    "SWAP": GateSpec(
        "SWAP", 2, (WireMark.SWAP, WireMark.SWAP),
        description="Exchanges the states of its two wires.",
    ),
    "TOFFOLI": GateSpec(
        "Toffoli", 3, (WireMark.CONTROL, WireMark.CONTROL, WireMark.NOT),
        description="Controlled-controlled-X. Flips the target when both controls are 1.",
    ),
}
