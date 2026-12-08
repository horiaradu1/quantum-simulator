"""Build editor circuits as OpenQASM 3 programs and write them with the reference printer."""

from collections.abc import Sequence
from pathlib import Path

from openqasm3 import ast, dumps

from ..circuits.circuit import Circuit, Superposition
from ..circuits.gate_catalog import GATE_CATALOG
from ..circuits.gate_library import CircuitGate, ControlledGate, GateDefinition
from ..serialization.text_file import write_text
from .qasm_matrix import matrix_statements, real_expression

type Qubit = ast.Identifier | ast.IndexedIdentifier

# Other built-in gates use their lowercase ID in stdgates.inc.
_STANDARD_NAMES = {"CNOT": "cx", "TOFFOLI": "ccx"}
# CS and CT are cp(pi / divisor) in stdgates.inc.
_CONTROLLED_PHASE_DIVISORS = {"CS": 2, "CT": 4}


def _gate_name(gate_id: str) -> str:
    if gate_id in GATE_CATALOG:
        return _STANDARD_NAMES.get(gate_id, gate_id.lower())
    return f"custom_{gate_id}"


def _gate_call(
    gate_id: str,
    qubits: Sequence[Qubit],
    modifiers: Sequence[ast.QuantumGateModifier] = (),
    angle: float | None = None,
) -> ast.QuantumGate:
    if gate_id in _CONTROLLED_PHASE_DIVISORS:
        divisor = ast.IntegerLiteral(_CONTROLLED_PHASE_DIVISORS[gate_id])
        arguments = [ast.BinaryExpression(ast.BinaryOperator["/"], ast.Identifier("pi"), divisor)]
        name = "cp"
    else:
        arguments = [] if angle is None else [real_expression(angle)]
        name = _gate_name(gate_id)
    return ast.QuantumGate(list(modifiers), ast.Identifier(name), arguments, list(qubits))


def _gate_definition(definition: GateDefinition) -> ast.QuantumGateDefinition:
    wires = [ast.Identifier(f"w{index}") for index in range(definition.wire_count)]
    if isinstance(definition, CircuitGate):
        body = [
            _gate_call(operation.gate, [wires[index] for index in operation.wires], angle=operation.angle)
            for operation in definition.operations
        ]
    elif isinstance(definition, ControlledGate):
        control = ast.QuantumGateModifier(ast.GateModifierName.ctrl)
        body = [_gate_call(definition.base, wires, [control], definition.angle)]
    else:
        body = list(matrix_statements(definition.matrix, wires))
    return ast.QuantumGateDefinition(ast.Identifier(_gate_name(definition.gate_id)), [], wires, body)


def _register_qubit(index: int) -> ast.IndexedIdentifier:
    return ast.IndexedIdentifier(ast.Identifier("q"), [[ast.IntegerLiteral(index)]])


def _superposition_statements(superposition: Superposition, qubit: Qubit) -> list[ast.QuantumGate]:
    """Prepare the wire's superposition from |0> with Ry and Rz, up to a global phase, skipping zero angles."""
    theta, phi = superposition.bloch_angles
    statements = []
    if theta:
        statements.append(_gate_call("RY", [qubit], angle=theta))
    if phi:
        statements.append(_gate_call("RZ", [qubit], angle=phi))
    return statements


def circuit_program(circuit: Circuit) -> ast.Program:
    """Build gate definitions, initial-state preparation and placed gates in execution order.

    A wire that starts in a superposition is prepared by rotations, so it matches up to a global phase.
    """
    statements: list[ast.Statement] = [ast.Include("stdgates.inc")]
    library = circuit.gate_library()
    for definition in library.definitions_for(gate.name for gate in circuit.gates):
        statements.append(_gate_definition(definition))
    statements.append(ast.QubitDeclaration(ast.Identifier("q"), ast.IntegerLiteral(circuit.qubits)))
    superpositions = {superposition.wire: superposition for superposition in circuit.initial_superpositions}
    for index, bit in enumerate(circuit.initial_bits):
        if index in superpositions:
            statements.extend(_superposition_statements(superpositions[index], _register_qubit(index)))
        elif bit == "1":
            statements.append(_gate_call("X", [_register_qubit(index)]))
    for gate in circuit.execution_order():
        qubits = [_register_qubit(wire) for wire in gate.wires]
        statements.append(_gate_call(gate.name, qubits, angle=gate.angle))
    return ast.Program(statements, version="3.0")


def export_qasm(path: Path, circuit: Circuit) -> None:
    """Write the circuit as an OpenQASM 3 file."""
    write_text(path, dumps(circuit_program(circuit)))
