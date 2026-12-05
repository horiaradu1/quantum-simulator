"""Format run sources and measurement outcomes for display."""

from collections.abc import Sequence

from ..application.result_history import ResultSnapshot
from ..quantum.state import Basis

# More selected wires than this are listed as ranges, so outcome descriptions stay short.
MAX_NAMED_WIRES = 4
_KET_SYMBOLS: dict[Basis, str] = {"computational": "01", "hadamard": "+-"}


def describe_outcome(wires: Sequence[int], bits: str, basis: Basis, n_qubits: int) -> str:
    """Describe a measurement outcome briefly. No wires means every wire, in order.

    Measuring every wire leaves a basis state, shown as a ket such as |10>, or |+-> in the +/- basis.
    A few wires are named, such as q0 = 1 | q2 = 0. More are listed as ranges, such as q0-q3, q5 = 10010.
    In the +/- basis each outcome reads + or -, so the description keeps the basis.
    """
    every_wire = tuple(range(n_qubits))
    wires = tuple(wires) or every_wire
    outcomes = "".join(_KET_SYMBOLS[basis][int(bit)] for bit in bits)
    if wires == every_wire:
        return f"|{outcomes}>"
    if len(wires) <= MAX_NAMED_WIRES:
        return " | ".join(f"q{wire} = {outcome}" for wire, outcome in zip(wires, outcomes, strict=True))
    return f"{_wire_ranges(wires)} = {outcomes}"


def _wire_ranges(wires: Sequence[int]) -> str:
    """List wires in order, shortening each run of three or more consecutive wires, such as q0-q3, q5."""
    runs: list[list[int]] = []
    for wire in wires:
        if runs and wire == runs[-1][-1] + 1:
            runs[-1].append(wire)
        else:
            runs.append([wire])
    parts = []
    for run in runs:
        if len(run) >= 3:
            parts.append(f"q{run[0]}-q{run[-1]}")
        else:
            parts.extend(f"q{wire}" for wire in run)
    return ", ".join(parts)


def describe_result(snapshot: ResultSnapshot) -> str:
    """Describe the source, such as Bell | Run 3 | 2 qubits | after measuring q0 = 1."""
    origin = "imported" if snapshot.run_number is None else f"Run {snapshot.run_number}"
    qubits = snapshot.state.n_qubits
    parts = [snapshot.name, origin, f"{qubits} {'qubit' if qubits == 1 else 'qubits'}"]
    if snapshot.settings.density:
        parts.append("density matrix")
    elif snapshot.settings.p > 0:
        seed = "" if snapshot.settings.seed is None else f", seed {snapshot.settings.seed}"
        parts.append(f"noisy state vector{seed}")
    if snapshot.measurements:
        outcomes = [
            describe_outcome(measurement.wires, measurement.bits, measurement.basis, qubits)
            for measurement in snapshot.measurements
        ]
        parts.append("after measuring " + ", then ".join(outcomes))
    return " | ".join(parts)
