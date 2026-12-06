"""Build editor circuits as OpenQASM 3 programs and write them with the reference printer."""

from collections.abc import Sequence
from pathlib import Path

from openqasm3 import ast, dumps

from ..circuits.circuit import Circuit
from ..circuits.gate_catalog import GATE_CATALOG
from ..circuits.gate_library import CircuitGate, ControlledGate, GateDefinition
from ..serialization.text_file import write_text
from .qasm_matrix import matrix_statements

type Qubit = ast.Identifier | ast.IndexedIdentifier

_STANDARD_NAMES = {"CNOT": "cx", "TOFFOLI": "ccx"}
# CS and CT are cp(pi / divisor) in stdgates.inc.
_CONTROLLED_PHASE_DIVISORS = {"CS": 2, "CT": 4}


def _gate_name(gate_id: str) -> str:
    if gate_id in GATE_CATALOG:
        return _STANDARD_NAMES.get(gate_id, gate_id.lower())
    return f"custom_{gate_id}"


def _gate_call(
    gate_id: str, qubits: Sequence[Qubit], modifiers: Sequence[ast.QuantumGateModifier] = ()
) -> ast.QuantumGate:
    if gate_id in _CONTROLLED_PHASE_DIVISORS:
        divisor = ast.IntegerLiteral(_CONTROLLED_PHASE_DIVISORS[gate_id])
        angle = ast.BinaryExpression(ast.BinaryOperator["/"], ast.Identifier("pi"), divisor)
        return ast.QuantumGate(list(modifiers), ast.Identifier("cp"), [angle], list(qubits))
    return ast.QuantumGate(list(modifiers), ast.Identifier(_gate_name(gate_id)), [], list(qubits))


def _gate_definition(definition: GateDefinition) -> ast.QuantumGateDefinition:
    wires = [ast.Identifier(f"w{index}") for index in range(definition.wire_count)]
    if isinstance(definition, CircuitGate):
        body = [
            _gate_call(operation.gate, [wires[index] for index in operation.wires])
            for operation in definition.operations
        ]
    elif isinstance(definition, ControlledGate):
        control = ast.QuantumGateModifier(ast.GateModifierName.ctrl)
        body = [_gate_call(definition.base, wires, [control])]
    else:
        body = list(matrix_statements(definition.matrix, wires))
    return ast.QuantumGateDefinition(ast.Identifier(_gate_name(definition.gate_id)), [], wires, body)


def _register_qubit(index: int) -> ast.IndexedIdentifier:
    return ast.IndexedIdentifier(ast.Identifier("q"), [[ast.IntegerLiteral(index)]])


def circuit_program(circuit: Circuit) -> ast.Program:
    """Build gate definitions, initial-state preparation and placed gates in execution order."""
    statements: list[ast.Statement] = [ast.Include("stdgates.inc")]
    library = circuit.gate_library()
    for definition in library.definitions_for(gate.name for gate in circuit.gates):
        statements.append(_gate_definition(definition))
    statements.append(ast.QubitDeclaration(ast.Identifier("q"), ast.IntegerLiteral(circuit.qubits)))
    for index, bit in enumerate(circuit.initial_bits):
        if bit == "1":
            statements.append(_gate_call("X", [_register_qubit(index)]))
    for gate in circuit.execution_order():
        statements.append(_gate_call(gate.name, [_register_qubit(wire) for wire in gate.wires]))
    return ast.Program(statements, version="3.0")


def export_qasm(path: Path, circuit: Circuit) -> None:
    """Write the circuit as an OpenQASM 3 file."""
    write_text(path, dumps(circuit_program(circuit)))
