"""Build standard algorithm circuits using the simulator's existing gates and circuit model."""

from collections.abc import Iterable
from dataclasses import dataclass
from math import asin, floor, pi, sqrt

from ..circuits.circuit import MAX_QUBITS, Circuit, PlacedGate
from ..circuits.gate_library import ControlledGate

_MAX_GENERATED_GATES = 1000


@dataclass(frozen=True)
class GeneratedAlgorithm:
    """A generated circuit and the algorithm facts the application can display."""

    name: str
    circuit: Circuit
    oracle_calls: int | None
    expected_inputs: tuple[str, ...] | None


def deutsch_jozsa(truth_table: str) -> GeneratedAlgorithm:
    """Build the Deutsch-Jozsa circuit for a Boolean function's ordered truth table.

    The truth table is ordered by input bitstring from all-zero to all-one. For a constant
    or balanced function, the expected input-register result is all zero. Other functions
    are still generated, but have no promised result.
    """
    input_qubits = _truth_table_width(truth_table)
    if input_qubits + 1 > MAX_QUBITS:
        raise ValueError(f"Deutsch-Jozsa needs at most {MAX_QUBITS - 1} input qubits.")

    placements: list[PlacedGate] = []
    _place_parallel(placements, "H", range(input_qubits + 1))

    control_gate = _controlled_gate_name("X", input_qubits + 1)
    for input_value, output_bit in enumerate(truth_table):
        if output_bit == "0":
            continue
        bits = format(input_value, f"0{input_qubits}b")
        flipped_wires = tuple(wire for wire, bit in enumerate(bits) if bit == "0")
        _place_parallel(placements, "X", flipped_wires)
        _place(placements, control_gate, *range(input_qubits), input_qubits)
        _place_parallel(placements, "X", reversed(flipped_wires))

    _place_parallel(placements, "H", range(input_qubits))

    is_constant = len(set(truth_table)) == 1
    is_balanced = truth_table.count("1") * 2 == len(truth_table)
    expected = ("0" * input_qubits,) if is_constant or is_balanced else None
    circuit = Circuit(
        input_qubits + 1,
        "0" * input_qubits + "1",
        tuple(placements),
        definitions=_controlled_gate_definitions("X", input_qubits + 1),
    )
    return GeneratedAlgorithm("Deutsch-Jozsa", circuit, 1, expected)


def bernstein_vazirani(hidden_string: str) -> GeneratedAlgorithm:
    """Build Bernstein-Vazirani for a non-empty hidden bitstring."""
    input_qubits = _binary_width(hidden_string, "The hidden string")
    if input_qubits + 1 > MAX_QUBITS:
        raise ValueError(f"Bernstein-Vazirani needs at most {MAX_QUBITS - 1} input qubits.")

    placements: list[PlacedGate] = []
    _place_parallel(placements, "H", range(input_qubits + 1))
    for wire, bit in enumerate(hidden_string):
        if bit == "1":
            _place(placements, "CNOT", wire, input_qubits)
    _place_parallel(placements, "H", range(input_qubits))

    circuit = Circuit(input_qubits + 1, "0" * input_qubits + "1", tuple(placements))
    return GeneratedAlgorithm("Bernstein-Vazirani", circuit, 1, (hidden_string,))


def quantum_teleportation(theta: float = pi / 2, phi: float = pi / 3) -> GeneratedAlgorithm:
    """Build a coherent teleportation circuit for cos(theta/2)|0> + exp(i*phi)sin(theta/2)|1>.

    The circuit prepares the input on q0, creates a Bell pair on q1 and q2, then uses
    coherent correction gates so q2 receives the input state without mid-circuit measurement.
    """
    placements: list[PlacedGate] = []
    _place(placements, "RY", 0, angle=theta)
    _place(placements, "RZ", 0, angle=phi)
    _place(placements, "H", 1)
    _place(placements, "CNOT", 1, 2)
    _place(placements, "CNOT", 0, 1)
    _place(placements, "H", 0)
    _place(placements, "CNOT", 1, 2)
    _place(placements, "CZ", 0, 2)

    circuit = Circuit(3, "000", tuple(placements))
    return GeneratedAlgorithm("Quantum Teleportation", circuit, None, None)


def grover(marked_states: Iterable[str], iterations: int | None = None) -> GeneratedAlgorithm:
    """Build Grover search for one or more marked computational-basis states.

    When iterations is None, choose the iteration count nearest the first success peak.
    """
    if isinstance(marked_states, str):
        states = (marked_states,)
    else:
        try:
            states = tuple(marked_states)
        except TypeError:
            raise ValueError("Provide one or more marked bitstrings.") from None
    if not states:
        raise ValueError("Provide at least one marked bitstring.")

    input_qubits = _binary_width(states[0], "A marked state")
    if input_qubits > MAX_QUBITS:
        raise ValueError(f"Grover supports at most {MAX_QUBITS} input qubits.")
    for state in states:
        if _binary_width(state, "A marked state") != input_qubits:
            raise ValueError("All marked bitstrings must have the same width.")
    if len(set(states)) != len(states):
        raise ValueError("Marked bitstrings must be distinct.")
    if len(states) > 2**input_qubits:
        raise ValueError("The number of marked states cannot exceed the search space.")

    if iterations is None:
        angle = asin(sqrt(len(states) / 2**input_qubits))
        iterations = floor(pi / (4 * angle))
    elif type(iterations) is not int or iterations < 0:
        raise ValueError("Grover iterations must be a non-negative integer.")

    placements: list[PlacedGate] = []
    wires = tuple(range(input_qubits))
    _place_parallel(placements, "H", wires)

    for _ in range(iterations):
        _append_phase_oracle(placements, states)
        _place_parallel(placements, "H", wires)
        _place_parallel(placements, "X", wires)
        _place(placements, _controlled_gate_name("Z", input_qubits), *wires)
        _place_parallel(placements, "X", wires)
        _place_parallel(placements, "H", wires)

    definitions = _controlled_gate_definitions("Z", input_qubits)
    circuit = Circuit(input_qubits, "0" * input_qubits, tuple(placements), definitions=definitions)
    return GeneratedAlgorithm("Grover", circuit, iterations, states)


def _append_phase_oracle(placements: list[PlacedGate], marked_states: tuple[str, ...]) -> None:
    wire_count = len(marked_states[0])
    gate_id = _controlled_gate_name("Z", wire_count)
    wires = tuple(range(wire_count))
    for state in marked_states:
        flipped_wires = tuple(wire for wire, bit in enumerate(state) if bit == "0")
        _place_parallel(placements, "X", flipped_wires)
        _place(placements, gate_id, *wires)
        _place_parallel(placements, "X", reversed(flipped_wires))


def _controlled_gate_name(base_gate: str, wire_count: int) -> str:
    return base_gate if wire_count == 1 else f"MC{base_gate}{wire_count}"


def _controlled_gate_definitions(base_gate: str, wire_count: int) -> tuple[ControlledGate, ...]:
    definitions = []
    for width in range(2, wire_count + 1):
        gate_id = _controlled_gate_name(base_gate, width)
        base = _controlled_gate_name(base_gate, width - 1)
        definitions.append(ControlledGate(gate_id, base, width))
    return tuple(definitions)


def _truth_table_width(truth_table: str) -> int:
    if not isinstance(truth_table, str) or not truth_table or set(truth_table) - {"0", "1"}:
        raise ValueError("The truth table must contain only 0 and 1.")
    if len(truth_table) < 2 or len(truth_table) & (len(truth_table) - 1):
        raise ValueError("The truth table length must be a power of two for at least one input qubit.")
    return len(truth_table).bit_length() - 1


def _binary_width(bits: str, label: str) -> int:
    if not isinstance(bits, str) or not bits or set(bits) - {"0", "1"}:
        raise ValueError(f"{label} must be a non-empty bitstring.")
    return len(bits)


def _place(
    placements: list[PlacedGate], name: str, *wires: int, angle: float | None = None
) -> None:
    """Place an operation after earlier operations on its wires and avoid crossed symbols."""
    if len(placements) >= _MAX_GENERATED_GATES:
        raise ValueError(
            f"Generated algorithm circuits are limited to {_MAX_GENERATED_GATES} gates. "
            "Use fewer input qubits, fewer marked states, or fewer Grover iterations."
        )
    wire_set = set(wires)
    step = max(
        (placed.step + 1 for placed in placements if wire_set.intersection(placed.wires)),
        default=0,
    )
    gate = PlacedGate(step, name, tuple(wires), angle)
    while any(gate.overlaps(placed) for placed in placements):
        step += 1
        gate = PlacedGate(step, name, tuple(wires), angle)
    placements.append(gate)


def _place_parallel(placements: list[PlacedGate], name: str, wires: Iterable[int]) -> None:
    """Place the same single-wire gate on independent wires in one column."""
    wire_list = tuple(wires)
    if not wire_list:
        return
    if len(placements) + len(wire_list) > _MAX_GENERATED_GATES:
        raise ValueError(
            f"Generated algorithm circuits are limited to {_MAX_GENERATED_GATES} gates. "
            "Use fewer input qubits, fewer marked states, or fewer Grover iterations."
        )
    if len(set(wire_list)) != len(wire_list):
        raise ValueError("Parallel gate placements must use distinct wires.")

    wire_set = set(wire_list)
    step = max(
        (placed.step + 1 for placed in placements if wire_set.intersection(placed.wires)),
        default=0,
    )
    gates = tuple(PlacedGate(step, name, (wire,)) for wire in wire_list)
    while any(gate.overlaps(placed) for gate in gates for placed in placements):
        step += 1
        gates = tuple(PlacedGate(step, name, (wire,)) for wire in wire_list)
    placements.extend(gates)
