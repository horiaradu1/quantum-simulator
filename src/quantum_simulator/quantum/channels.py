"""Noise channels of DensityMatrixState that a run can apply after each gate, with custom parameters.

Each kind names a DensityMatrixState method and its parameters: a probability p in [0, 1], or an
angle in [0, pi/2] (amplitude damping has gamma = sin(angle)**2). ChannelNoise pairs a kind and its
parameters with one wire, or with every wire. It can also be limited to the gates with one catalog ID,
and to the gate in one circuit column.
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from math import isfinite, pi
from numbers import Real

from .state import check_probability


@dataclass(frozen=True)
class ChannelKind:
    """A channel's label and its parameters, in the order DensityMatrixState's method takes them."""

    label: str
    parameters: tuple[str, ...]


CHANNEL_KINDS: Mapping[str, ChannelKind] = {
    "bit_flip": ChannelKind("Bit flip (X)", ("p",)),
    "phase_flip": ChannelKind("Phase flip (Z)", ("p",)),
    "bit_phase_flip": ChannelKind("Bit-phase flip (Y)", ("p",)),
    "depolarizing": ChannelKind("Depolarizing", ("p",)),
    "amplitude_damping": ChannelKind("Amplitude damping", ("angle",)),
    "general_amplitude_damping": ChannelKind("General amplitude damping", ("p", "angle")),
    "phase_damping": ChannelKind("Phase damping", ("angle",)),
}


def check_channel_parameter(name: str, value: float) -> None:
    """Raise ValueError unless value suits the parameter: a probability for p, 0 to pi/2 for an angle."""
    if isinstance(value, bool) or not isinstance(value, Real) or not isfinite(value):
        raise ValueError(f"The channel parameter {name} must be a finite number.")
    if name == "p":
        check_probability(value)
    elif not 0 <= value <= pi / 2:
        raise ValueError("The channel angle must be between 0 and pi/2.")


@dataclass(frozen=True)
class ChannelNoise:
    """One channel applied after the gates it matches.

    wire is None for every qubit of the gate (or every qubit with idle noise), else only that qubit.
    gate is None for every gate, else only gates with that catalog ID, such as "H". step is None for every
    column, else only gates in that column.
    """

    kind: str
    parameters: tuple[float, ...]
    wire: int | None = None
    gate: str | None = None
    step: int | None = None

    def __post_init__(self):
        if self.kind not in CHANNEL_KINDS:
            raise ValueError(f"Unknown noise channel {self.kind!r}.")
        names = CHANNEL_KINDS[self.kind].parameters
        object.__setattr__(self, "parameters", tuple(self.parameters))
        if len(self.parameters) != len(names):
            raise ValueError(f"{CHANNEL_KINDS[self.kind].label} takes {len(names)} parameter(s): {', '.join(names)}.")
        for name, value in zip(names, self.parameters):
            check_channel_parameter(name, value)
        if self.wire is not None and (type(self.wire) is not int or self.wire < 0):
            raise ValueError("A channel wire must be a non-negative integer, or none for every qubit.")
        if self.gate is not None and (not isinstance(self.gate, str) or not self.gate):
            raise ValueError("A channel gate must be a gate ID, or none for every gate.")
        if self.step is not None and (type(self.step) is not int or self.step < 0):
            raise ValueError("A channel column must be a non-negative integer, or none for every column.")

    def matches(self, placed_gate) -> bool:
        """Whether this channel follows the placed gate."""
        return (self.gate is None or self.gate == placed_gate.name) and (
            self.step is None or self.step == placed_gate.step
        )

    @property
    def is_identity(self) -> bool:
        """Whether the channel leaves every state unchanged."""
        if self.kind == "general_amplitude_damping":
            return self.parameters[1] == 0
        return not any(self.parameters)

    def describe(self) -> str:
        values = ", ".join(f"{name} = {value:g}" for name, value in zip(CHANNEL_KINDS[self.kind].parameters, self.parameters))
        where = "all qubits" if self.wire is None else f"q{self.wire}"
        after = "every gate" if self.gate is None else f"{self.gate} gates"
        if self.step is not None:
            after += f" in column {self.step}"
        return f"{CHANNEL_KINDS[self.kind].label} ({values}) on {where} after {after}"


def check_channel_wires(n_qubits: int, channels: Iterable[ChannelNoise]) -> None:
    """Raise ValueError if a channel names a wire outside the register."""
    for channel in channels:
        if channel.wire is not None and channel.wire >= n_qubits:
            noun = "qubit" if n_qubits == 1 else "qubits"
            raise ValueError(f"A noise channel is set for q{channel.wire}, but the register has {n_qubits} {noun}.")


def apply_channels(state, channels: Iterable[ChannelNoise], wires: Iterable[int], placed_gate) -> None:
    """After placed_gate, apply each channel that matches it, in order, to the listed wires it covers."""
    wires = tuple(wires)
    for channel in channels:
        if channel.is_identity or not channel.matches(placed_gate):
            continue
        method = getattr(state, channel.kind)
        for wire in wires:
            if channel.wire is None or channel.wire == wire:
                method(*channel.parameters, wire)
