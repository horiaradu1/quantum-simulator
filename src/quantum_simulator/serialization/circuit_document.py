"""Convert circuits and their placements to and from JSON documents."""

from ..circuits.circuit import Circuit, PlacedGate, Superposition
from .gate_document import definition_from_dict, definition_to_dict


def circuit_to_dict(circuit: Circuit) -> dict:
    """Write the circuit document. Empty columns stay as empty lists, and a rotation keeps its angle in radians."""
    columns = [[] for _ in range(circuit.column_count)]
    for gate in circuit.gates:
        placement = {"gate": gate.name, "wires": list(gate.wires)}
        if gate.angle is not None:
            placement["angle"] = gate.angle
        columns[gate.step].append(placement)
    document = {
        "kind": "circuit",
        "qubits": circuit.qubits,
        "initial_bits": circuit.initial_bits,
        "columns": columns,
    }
    if circuit.initial_superpositions:
        document["superpositions"] = [
            {
                "wire": superposition.wire,
                "amplitudes": [
                    [superposition.alpha.real, superposition.alpha.imag],
                    [superposition.beta.real, superposition.beta.imag],
                ],
            }
            for superposition in circuit.initial_superpositions
        ]
    if circuit.definitions:
        document["definitions"] = [definition_to_dict(definition) for definition in circuit.definitions]
    return document


def circuit_from_dict(document: object, *, circuit_class: type[Circuit] = Circuit) -> Circuit:
    """Restore placements by column, including trailing empty columns."""
    if not isinstance(document, dict) or document.get("kind") != "circuit":
        raise ValueError('Expected a circuit document with "kind": "circuit".')

    definitions = document.get("definitions", [])
    if not isinstance(definitions, list):
        raise ValueError('"definitions" must be a list of gate definitions.')

    superpositions = document.get("superpositions", [])
    if not isinstance(superpositions, list):
        raise ValueError('"superpositions" must be a list of superpositions.')

    columns = document.get("columns")
    if not isinstance(columns, list):
        raise ValueError('"columns" must be a list of columns.')
    gates = []
    for step, column in enumerate(columns):
        if not isinstance(column, list):
            raise ValueError(f"columns[{step}] must be a list of gates.")
        for placement in column:
            gates.append(_read_placement(placement, step))

    return circuit_class(
        document.get("qubits"),
        document.get("initial_bits"),
        tuple(gates),
        column_count=len(columns),
        definitions=tuple(definition_from_dict(definition) for definition in definitions),
        initial_superpositions=tuple(_read_superposition(entry, index) for index, entry in enumerate(superpositions)),
    )


def _read_placement(placement: object, step: int) -> PlacedGate:
    location = f"columns[{step}]"
    if not isinstance(placement, dict):
        raise ValueError(f'{location}: each gate must be an object with "gate" and "wires".')
    gate_id = placement.get("gate")
    if not isinstance(gate_id, str):
        raise ValueError(f"{location}: unknown gate {gate_id!r}.")
    wires = placement.get("wires")
    if not isinstance(wires, list):
        raise ValueError(f'{location}: "wires" of {gate_id} must be a list of wire indices.')
    return PlacedGate(step, gate_id, tuple(wires), placement.get("angle"))


def _read_superposition(entry: object, index: int) -> Superposition:
    location = f"superpositions[{index}]"
    if not isinstance(entry, dict):
        raise ValueError(f'{location} must be an object with "wire" and "amplitudes".')
    amplitudes = entry.get("amplitudes")
    if not isinstance(amplitudes, list) or len(amplitudes) != 2:
        raise ValueError(f'{location}: "amplitudes" must hold the amplitudes of |0> and |1>.')
    alpha, beta = (_read_amplitude(pair, location) for pair in amplitudes)
    return Superposition(entry.get("wire"), alpha, beta)


def _read_amplitude(pair: object, location: str) -> complex:
    is_pair = isinstance(pair, list) and len(pair) == 2
    if not is_pair or not all(type(part) in (int, float) for part in pair):
        raise ValueError(f"{location}: encode each amplitude as a [real, imaginary] pair of numbers.")
    return complex(pair[0], pair[1])
