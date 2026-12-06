"""Convert custom gate definitions to and from their JSON representation."""

from ..circuits.gate_library import (
    CircuitGate,
    ControlledGate,
    GateDefinition,
    GateOperation,
    MatrixGate,
)


def definition_to_dict(definition: GateDefinition) -> dict:
    """Encode one gate, the names of the gates it uses, and each rotation's angle in radians."""
    document = {"id": definition.gate_id, "kind": definition.kind, "wire_count": definition.wire_count}
    if isinstance(definition, MatrixGate):
        document["matrix"] = [
            [[float(entry.real), float(entry.imag)] for entry in row]
            for row in definition.matrix
        ]
    elif isinstance(definition, ControlledGate):
        document["base"] = definition.base
        if definition.angle is not None:
            document["angle"] = definition.angle
    else:
        document["operations"] = [_operation_to_dict(operation) for operation in definition.operations]
    return document


def _operation_to_dict(operation: GateOperation) -> dict:
    document = {"gate": operation.gate, "wires": list(operation.wires)}
    if operation.angle is not None:
        document["angle"] = operation.angle
    return document


def definition_from_dict(document: object) -> GateDefinition:
    """Read one gate definition. Raise ValueError with a readable message if it is invalid."""
    if not isinstance(document, dict):
        raise ValueError("Each gate definition must be an object.")
    gate_id = document.get("id")
    kind = document.get("kind")
    if kind == "matrix":
        definition = MatrixGate(gate_id, _read_matrix(gate_id, document.get("matrix")))
    elif kind == "controlled":
        definition = ControlledGate(gate_id, document.get("base"), document.get("wire_count"), document.get("angle"))
    elif kind == "circuit_gate":
        operations = _read_operations(gate_id, document.get("operations"))
        definition = CircuitGate(gate_id, document.get("wire_count"), operations)
    else:
        raise ValueError(f"{gate_id}: unknown definition kind {kind!r}.")

    if document.get("wire_count") != definition.wire_count:
        raise ValueError(f"{gate_id}: wire_count must be {definition.wire_count}.")
    return definition


def _read_matrix(gate_id: object, rows: object) -> list[list[complex]]:
    if not isinstance(rows, list) or not all(isinstance(row, list) for row in rows):
        raise ValueError(f"{gate_id}: the matrix must be a list of rows.")
    matrix = []
    for row in rows:
        matrix.append([_complex_from_pair(gate_id, entry) for entry in row])
    return matrix


def _complex_from_pair(gate_id: object, entry: object) -> complex:
    is_pair = isinstance(entry, list) and len(entry) == 2
    if not is_pair or not all(type(part) in (int, float) for part in entry):
        raise ValueError(f"{gate_id}: each matrix entry must be a [real, imaginary] pair of numbers.")
    real, imaginary = entry
    return complex(real, imaginary)


def _read_operations(gate_id: object, operations: object) -> tuple[GateOperation, ...]:
    if not isinstance(operations, list):
        raise ValueError(f'{gate_id}: "operations" must be a list.')
    read = []
    for number, operation in enumerate(operations, start=1):
        if not isinstance(operation, dict) or not isinstance(operation.get("wires"), list):
            raise ValueError(f'{gate_id}: operation {number} must be an object with "gate" and "wires".')
        read.append(GateOperation(operation.get("gate"), tuple(operation["wires"]), operation.get("angle")))
    return tuple(read)
