"""Describe how an editor lists, places, draws and explains each built-in gate.

Gate IDs match the names that gate_matrix accepts. GATE_CATALOG lists them in palette order.
"""

from dataclasses import dataclass
from enum import Enum, auto
from math import pi

_PI_DENOMINATORS = (1, 2, 3, 4, 6, 8, 12)
_PI_FRACTION_TOLERANCE = 1e-9


class WireMark(Enum):
    """A circuit symbol that a gate draws on one of its wires."""

    CONTROL = auto()
    NOT = auto()
    SWAP = auto()


@dataclass(frozen=True)
class GateSpec:
    """A gate's palette label, its number of wires, and its circuit symbol.

    Each symbol is a mark or the text of a box drawn on that wire, in the gate's wire order.
    A box's text may have a second line, such as a rotation angle, drawn below its label.
    A gate without symbols is drawn as a control dot on each of its first control_count wires
    and one box over the other wires, labelled box_label or, without one, the gate's label.
    A gate that takes an angle gets it from each placement.
    """

    label: str
    wire_count: int
    symbols: tuple[WireMark | str, ...] | None = None
    description: str = ""
    control_count: int = 0
    box_label: str | None = None
    takes_angle: bool = False


def format_angle(angle: float, *, explicit_product: bool = False) -> str:
    """Format radians."""
    turns = angle / pi
    for denominator in _PI_DENOMINATORS:
        numerator = round(turns * denominator)
        if numerator != 0 and abs(turns * denominator - numerator) < _PI_FRACTION_TOLERANCE:
            sign = "-" if numerator < 0 else ""
            coefficient = "" if abs(numerator) == 1 else str(abs(numerator))
            if coefficient and explicit_product:
                coefficient += "*"
            fraction = "" if denominator == 1 else f"/{denominator}"
            return f"{sign}{coefficient}pi{fraction}"
    rounded = round(angle, 4)
    if rounded == 0:
        return "0" if angle == 0 else f"{angle:.4g}".replace("e-0", "e-")
    return f"{rounded:.4f}".rstrip("0").rstrip(".")


def angle_label(label: str, angle: float) -> str:
    """Name a rotation with its angle, such as Rx(pi/2)."""
    return f"{label}({format_angle(angle)})"


def box_text(label: str, angle: float | None) -> str:
    """The text of a gate's box: its label, with any angle as a second line."""
    return label if angle is None else f"{label}\n{format_angle(angle)}"


GATE_CATALOG: dict[str, GateSpec] = {
    "H": GateSpec("H", 1, description="Hadamard. Maps |0> to |+> and |1> to |->."),
    "X": GateSpec("X", 1, description="Pauli-X, or NOT. Swaps |0> and |1>."),
    "Y": GateSpec("Y", 1, description="Pauli-Y. Maps |0> to i|1> and |1> to -i|0>."),
    "Z": GateSpec("Z", 1, description="Pauli-Z. Multiplies |1> by -1."),
    "S": GateSpec("S", 1, description="Phase gate. Multiplies |1> by i."),
    "T": GateSpec("T", 1, description="T gate. Multiplies |1> by e^(i*pi/4)."),
    "RX": GateSpec(
        "Rx", 1, takes_angle=True,
        description="Rotation about the X axis by theta: cos(theta/2) I - i sin(theta/2) X.",
    ),
    "RY": GateSpec(
        "Ry", 1, takes_angle=True,
        description="Rotation about the Y axis by theta: cos(theta/2) I - i sin(theta/2) Y.",
    ),
    "RZ": GateSpec(
        "Rz", 1, takes_angle=True,
        description="Rotation about the Z axis by theta: cos(theta/2) I - i sin(theta/2) Z.",
    ),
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
