"""Build standard algorithm circuits using the simulator's existing gates and circuit model."""

from collections.abc import Iterable
from dataclasses import dataclass
from math import asin, floor, pi, sin, sqrt

from ..circuits.circuit import MAX_QUBITS, Circuit, place_in_columns
from ..circuits.gate_library import ControlledGate, GateOperation

_MAX_GENERATED_GATES = 1000


@dataclass(frozen=True)
class GeneratedAlgorithm:
    """A generated circuit and the algorithm facts the application can display."""

    name: str
    circuit: Circuit
    oracle_calls: int | None
    prediction: str


def deutsch_jozsa(truth_table: str) -> GeneratedAlgorithm:
    """Build the Deutsch-Jozsa circuit for a Boolean function's ordered truth table.

    The truth table is ordered by input bitstring from all-zero to all-one. Constant functions
    produce all zeros on the input wires. Balanced functions produce at least one 1.
    Other functions have no promised result.
    """
    input_qubits = _truth_table_width(truth_table)
    if input_qubits + 1 > MAX_QUBITS:
        raise ValueError(f"Deutsch-Jozsa needs at most {MAX_QUBITS - 1} input qubits.")

    operations: list[GateOperation] = []
    _place_parallel(operations, "H", range(input_qubits + 1))

    control_gate = _controlled_gate_name("X", input_qubits + 1)
    for input_value, output_bit in enumerate(truth_table):
        if output_bit == "0":
            continue
        bits = format(input_value, f"0{input_qubits}b")
        flipped_wires = tuple(wire for wire, bit in enumerate(bits) if bit == "0")
        _place_parallel(operations, "X", flipped_wires)
        _place(operations, control_gate, *range(input_qubits), input_qubits)
        _place_parallel(operations, "X", reversed(flipped_wires))

    _place_parallel(operations, "H", range(input_qubits))

    ones = truth_table.count("1")
    if ones == 0 or ones == len(truth_table):
        prediction = f"Constant function. Expect {'0' * input_qubits} on the input wires."
    elif ones * 2 == len(truth_table):
        prediction = "Balanced function. Expect at least one 1 on the input wires."
    else:
        prediction = "This function is neither constant nor balanced. No promised result."
    circuit = Circuit(
        input_qubits + 1,
        "0" * input_qubits + "1",
        place_in_columns(operations, input_qubits + 1),
        definitions=_controlled_gate_definitions("X", input_qubits + 1) if ones else (),
    )
    return GeneratedAlgorithm("Deutsch-Jozsa", circuit, 1, prediction)


def bernstein_vazirani(hidden_string: str) -> GeneratedAlgorithm:
    """Build Bernstein-Vazirani for a non-empty hidden bitstring."""
    input_qubits = _binary_width(hidden_string, "The hidden string")
    if input_qubits + 1 > MAX_QUBITS:
        raise ValueError(f"Bernstein-Vazirani needs at most {MAX_QUBITS - 1} input qubits.")

    operations: list[GateOperation] = []
    _place_parallel(operations, "H", range(input_qubits + 1))
    for wire, bit in enumerate(hidden_string):
        if bit == "1":
            _place(operations, "CNOT", wire, input_qubits)
    _place_parallel(operations, "H", range(input_qubits))

    circuit = Circuit(input_qubits + 1, "0" * input_qubits + "1", place_in_columns(operations, input_qubits + 1))
    return GeneratedAlgorithm("Bernstein-Vazirani", circuit, 1, f"Expect {hidden_string} on the input wires.")


def quantum_teleportation(theta: float = pi / 2, phi: float = pi / 3) -> GeneratedAlgorithm:
    """Build a coherent teleportation circuit for cos(theta/2)|0> + exp(i*phi)sin(theta/2)|1>.

    The circuit prepares the input on q0, creates a Bell pair on q1 and q2, then uses
    coherent correction gates so q2 receives the input state without mid-circuit measurement.
    """
    operations: list[GateOperation] = []
    _place(operations, "RY", 0, angle=theta)
    _place(operations, "RZ", 0, angle=phi)
    _place(operations, "H", 1)
    _place(operations, "CNOT", 1, 2)
    _place(operations, "CNOT", 0, 1)
    _place(operations, "H", 0)
    _place(operations, "CNOT", 1, 2)
    _place(operations, "CZ", 0, 2)

    circuit = Circuit(3, "000", place_in_columns(operations, 3))
    return GeneratedAlgorithm("Quantum Teleportation", circuit, None, "Expect q2 to reproduce the input state of q0.")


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

    angle = asin(sqrt(len(states) / 2**input_qubits))
    if iterations is None:
        iterations = floor(pi / (4 * angle))
    elif type(iterations) is not int or iterations < 0:
        raise ValueError("Grover iterations must be a non-negative integer.")

    operations: list[GateOperation] = []
    wires = tuple(range(input_qubits))
    _place_parallel(operations, "H", wires)

    for _ in range(iterations):
        _append_phase_oracle(operations, states)
        _place_parallel(operations, "H", wires)
        _place_parallel(operations, "X", wires)
        _place(operations, _controlled_gate_name("Z", input_qubits), *wires)
        _place_parallel(operations, "X", wires)
        _place_parallel(operations, "H", wires)

    definitions = _controlled_gate_definitions("Z", input_qubits) if iterations else ()
    circuit = Circuit(input_qubits, "0" * input_qubits, place_in_columns(operations, input_qubits), definitions=definitions)
    success_probability = sin((2 * iterations + 1) * angle) ** 2
    prediction = f"Ideal probability of measuring a marked state ({', '.join(states)}): {success_probability:.2%}."
    return GeneratedAlgorithm("Grover", circuit, iterations, prediction)


def _append_phase_oracle(operations: list[GateOperation], marked_states: tuple[str, ...]) -> None:
    wire_count = len(marked_states[0])
    gate_id = _controlled_gate_name("Z", wire_count)
    wires = tuple(range(wire_count))
    for state in marked_states:
        flipped_wires = tuple(wire for wire, bit in enumerate(state) if bit == "0")
        _place_parallel(operations, "X", flipped_wires)
        _place(operations, gate_id, *wires)
        _place_parallel(operations, "X", reversed(flipped_wires))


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
    operations: list[GateOperation], name: str, *wires: int, angle: float | None = None
) -> None:
    if len(operations) >= _MAX_GENERATED_GATES:
        raise ValueError(f"Generated algorithm circuits are limited to {_MAX_GENERATED_GATES} gates.")
    operations.append(GateOperation(name, wires, angle))


def _place_parallel(operations: list[GateOperation], name: str, wires: Iterable[int]) -> None:
    for wire in wires:
        _place(operations, name, wire)
