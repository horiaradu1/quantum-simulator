"""Read the OpenQASM 3 subset QuikQuak exports into a validated editor circuit."""

import cmath
import io
import math
import operator
from collections.abc import Callable, Sequence
from contextlib import redirect_stderr
from pathlib import Path

import numpy as np
from numpy.typing import NDArray
from openqasm3 import ast, parse
from openqasm3.parser import QASM3ParsingError

from ..circuits.circuit import MAX_QUBITS, Circuit, PlacedGate
from ..circuits.gate_library import (
    MAX_MATRIX_WIRES,
    CircuitGate,
    ControlledGate,
    GateDefinition,
    GateLibrary,
    GateOperation,
    MatrixGate,
)
from ..serialization.text_file import read_text

_STANDARD_GATES = {
    "h": "H",
    "x": "X",
    "y": "Y",
    "z": "Z",
    "s": "S",
    "t": "T",
    "rx": "RX",
    "ry": "RY",
    "rz": "RZ",
    "cx": "CNOT",
    "ch": "CH",
    "cy": "CY",
    "cz": "CZ",
    "swap": "SWAP",
    "ccx": "TOFFOLI",
}
_CONTROLLED_PHASES = {"CS": math.pi / 2, "CT": math.pi / 4}
_CONSTANTS = {
    "pi": math.pi,
    "\u03c0": math.pi,
    "tau": math.tau,
    "\u03c4": math.tau,
    "euler": math.e,
    "\u2107": math.e,
}
_BINARY_OPERATIONS = {
    "+": operator.add,
    "-": operator.sub,
    "*": operator.mul,
    "/": operator.truediv,
    "**": math.pow,
}
_CONTROL_BITS = {ast.GateModifierName.ctrl: 1, ast.GateModifierName.negctrl: 0}
_UNSUPPORTED = {
    ast.QuantumMeasurementStatement: "Measurement",
    ast.QuantumReset: "Reset",
    ast.QuantumBarrier: "A barrier",
    ast.BranchingStatement: "Classical control (if)",
    ast.ForInLoop: "A for loop",
    ast.WhileLoop: "A while loop",
    ast.ClassicalDeclaration: "A classical variable",
    ast.ConstantDeclaration: "A constant",
    ast.ClassicalAssignment: "A classical assignment",
    ast.QuantumPhase: "A global phase outside a gate definition",
    ast.SubroutineDefinition: "A subroutine",
}
_QUIKQUAK_PREFIX = "custom_"
_MAX_REPORTED_PROBLEMS = 10

type WireOf = Callable[[ast.Expression], int]


class QasmImportError(ValueError):
    """The program cannot become an editor circuit. The message lists each problem with its line."""


def import_qasm(path: Path) -> Circuit:
    """Read the file into a validated circuit. Raise QasmImportError naming each unsupported statement."""
    return circuit_from_qasm(read_text(path))


def circuit_from_qasm(text: str) -> Circuit:
    """Build a validated circuit from OpenQASM 3 text. Raise QasmImportError naming each unsupported statement."""
    try:
        # The parser also prints each syntax error. The error raised below reports it instead.
        with redirect_stderr(io.StringIO()):
            program = parse(text)
    except QASM3ParsingError as error:
        raise QasmImportError(f"{_parse_error_location(error)}: this is not valid OpenQASM 3.") from None
    return _Reader().read(program)


def _parse_error_location(error: QASM3ParsingError) -> str:
    if error.line is not None:
        return f"Line {error.line}"
    # A syntax error carries the token ANTLR stopped at.
    cause = error.__cause__
    recognition = cause.args[0] if cause is not None and cause.args else None
    token = getattr(recognition, "offendingToken", None)
    return f"Line {token.line}" if token is not None else "The program"


class _Problem(Exception):
    """One statement or expression the editor cannot represent, located by its line."""

    def __init__(self, node: ast.QASMNode, message: str):
        line = node.span.start_line if node.span is not None else None
        super().__init__(f"Line {line}: {message}" if line is not None else message)


def _evaluate(expression: ast.Expression) -> float:
    """Evaluate a number, a named constant such as pi, or arithmetic on them."""
    try:
        if isinstance(expression, (ast.IntegerLiteral, ast.FloatLiteral)):
            value = float(expression.value)
        elif isinstance(expression, ast.Identifier) and expression.name in _CONSTANTS:
            value = _CONSTANTS[expression.name]
        elif isinstance(expression, ast.UnaryExpression) and expression.op.name == "-":
            value = -_evaluate(expression.expression)
        elif isinstance(expression, ast.BinaryExpression) and expression.op.name in _BINARY_OPERATIONS:
            operation = _BINARY_OPERATIONS[expression.op.name]
            value = operation(_evaluate(expression.lhs), _evaluate(expression.rhs))
        else:
            raise _Problem(expression, "Only numbers, pi, tau, euler and arithmetic on them are supported here.")
    except (ArithmeticError, ValueError):
        raise _Problem(expression, "The expression cannot be evaluated.") from None
    if not math.isfinite(value):
        raise _Problem(expression, "The expression must give a finite real number.")
    return value


def _editor_name(name: str) -> str:
    """QuikQuak writes a custom gate W as custom_W. Other names are used as they are."""
    return name.removeprefix(_QUIKQUAK_PREFIX)


class _Reader:
    """Read top-level statements in order, collecting every problem before reporting them together."""

    def __init__(self):
        self.registers: dict[str, tuple[int, int]] = {}
        self.gate_names: dict[str, str] = {}
        self.qubits = 0
        self.library = GateLibrary()
        self.calls: list[GateOperation] = []

    def read(self, program: ast.Program) -> Circuit:
        problems = []
        for statement in program.statements:
            try:
                self._statement(statement)
            except _Problem as problem:
                problems.append(str(problem))
        if not problems and self.qubits == 0:
            problems.append("The program declares no qubits.")
        if problems:
            shown = problems[:_MAX_REPORTED_PROBLEMS]
            more = [f"...and {len(problems) - len(shown)} more."] if len(problems) > len(shown) else []
            raise QasmImportError("\n".join(["The circuit cannot be imported:", *shown, *more]))
        try:
            return Circuit(
                self.qubits, "0" * self.qubits, tuple(self._placements()), definitions=self.library.user_definitions
            )
        except ValueError as error:
            raise QasmImportError(f"The circuit cannot be imported: {error}") from None

    def _statement(self, statement: ast.Statement) -> None:
        if isinstance(statement, ast.Statement) and statement.annotations:
            raise _Problem(statement.annotations[0], "Statement annotations cannot be shown in the editor.")
        if isinstance(statement, ast.Include):
            if statement.filename != "stdgates.inc":
                raise _Problem(statement, f'Only "stdgates.inc" can be included, not "{statement.filename}".')
        elif isinstance(statement, ast.QubitDeclaration):
            self._declare(statement)
        elif isinstance(statement, ast.QuantumGateDefinition):
            self._define(statement)
        elif isinstance(statement, ast.QuantumGate):
            if statement.modifiers:
                raise _Problem(statement, "A gate modifier such as ctrl is only supported inside a gate definition.")
            self.calls.append(self._call(statement, self._register_wire))
        else:
            description = _UNSUPPORTED.get(type(statement), f"A {type(statement).__name__} statement")
            raise _Problem(statement, f"{description} cannot be shown in the editor.")

    def _declare(self, declaration: ast.QubitDeclaration) -> None:
        size = 1 if declaration.size is None else _evaluate(declaration.size)
        if size != int(size) or size < 1:
            raise _Problem(declaration, "A qubit register needs a positive whole size.")
        if declaration.qubit.name in self.registers:
            raise _Problem(declaration, f"Register {declaration.qubit.name} is already declared.")
        if self.qubits + size > MAX_QUBITS:
            raise _Problem(declaration, f"The editor supports at most {MAX_QUBITS} qubits in total.")
        self.registers[declaration.qubit.name] = (self.qubits, int(size))
        self.qubits += int(size)

    def _register_wire(self, qubit: ast.Expression) -> int:
        if isinstance(qubit, ast.IndexedIdentifier):
            match qubit.indices:
                case [[index_expression]]:
                    name, index = qubit.name.name, _evaluate(index_expression)
                case _:
                    raise _Problem(qubit, "Only one qubit index is supported.")
        elif isinstance(qubit, ast.Identifier):
            name, index = qubit.name, 0
            if self.registers.get(name, (0, 1))[1] != 1:
                raise _Problem(qubit, f"Applying a gate to the whole register {name} is not supported.")
        else:
            raise _Problem(qubit, "Only qubits such as q[0] can be gate arguments.")
        if name not in self.registers:
            raise _Problem(qubit, f"Unknown qubit register {name}.")
        start, size = self.registers[name]
        if index != int(index) or not 0 <= index < size:
            raise _Problem(qubit, f"{name}[{index}] is outside the register.")
        return start + int(index)

    def _call(self, gate: ast.QuantumGate, wire_of: WireOf) -> GateOperation:
        """Read a call without modifiers as an editor gate, on the wires that wire_of gives."""
        wires = tuple(wire_of(qubit) for qubit in gate.qubits)
        gate_id, angle = self._resolve(gate, len(wires))
        if len(set(wires)) != len(wires):
            raise _Problem(gate, "Gate wires must be distinct.")
        return GateOperation(gate_id, wires, angle)

    def _resolve(self, gate: ast.QuantumGate, wire_count: int) -> tuple[str, float | None]:
        """Read a gate's name and angles as an editor gate and its angle, for a call on wire_count qubits."""
        if gate.duration is not None:
            raise _Problem(gate, "Timed gates cannot be shown in the editor.")
        name = gate.name.name
        angles = [_evaluate(argument) for argument in gate.arguments]
        if name == "cp" and len(angles) == 1 and wire_count == 2:
            for gate_id, phase in _CONTROLLED_PHASES.items():
                if math.isclose(angles[0], phase, rel_tol=0, abs_tol=1e-12):
                    return gate_id, None
            raise _Problem(gate, "cp is supported for the angles pi / 2 (CS) and pi / 4 (CT).")
        gate_id = _STANDARD_GATES.get(name) or self.gate_names.get(name)
        if gate_id is None:
            raise _Problem(gate, f"The gate {name} is not supported.")
        spec = self.library.spec(gate_id)
        angle_count = 1 if spec.takes_angle else 0
        if len(angles) != angle_count:
            raise _Problem(gate, f"{name} takes {angle_count} angle(s), not {len(angles)}.")
        if wire_count != spec.wire_count:
            raise _Problem(gate, f"{name} acts on {spec.wire_count} qubit(s), not {wire_count}.")
        return gate_id, angles[0] if angles else None

    def _define(self, definition: ast.QuantumGateDefinition) -> None:
        name = definition.name.name
        if definition.arguments:
            raise _Problem(definition, f"The gate {name} takes parameters, which editor gates cannot.")
        if name in _STANDARD_GATES or name in {"cp", "U"}:
            raise _Problem(definition, f"The gate {name} redefines a standard gate.")
        if name in self.gate_names:
            raise _Problem(definition, f"Gate {name} is already defined.")
        local = {qubit.name: index for index, qubit in enumerate(definition.qubits)}
        if len(local) != len(definition.qubits):
            raise _Problem(definition, "Gate parameters must name distinct wires.")
        for statement in definition.body:
            if isinstance(statement, ast.Statement) and statement.annotations:
                raise _Problem(statement.annotations[0], "Statement annotations cannot be shown in the editor.")
            if isinstance(statement, ast.QuantumGate) and statement.duration is not None:
                raise _Problem(statement, "Timed gates cannot be shown in the editor.")

        def local_wire(qubit: ast.Expression) -> int:
            if not isinstance(qubit, ast.Identifier) or qubit.name not in local:
                raise _Problem(qubit, f"The gate {name} can only use its own qubits.")
            return local[qubit.name]

        if not definition.body:
            raise _Problem(definition, f"The gate {name} has an empty body.")
        gate_id = _editor_name(name)
        if gate_id in self.library:
            raise _Problem(definition, f"The editor gate name {gate_id} is already in use.")
        gate = self._editor_gate(gate_id, len(local), definition.body, local_wire)
        try:
            self.library.add(gate)
        except ValueError as error:
            raise _Problem(definition, str(error)) from None
        self.gate_names[name] = gate_id

    def _editor_gate(
        self, gate_id: str, wire_count: int, body: Sequence[ast.QuantumStatement], local_wire: WireOf
    ) -> GateDefinition:
        """Choose the editor gate a definition body describes."""
        try:
            first = body[0]
            if len(body) == 1 and isinstance(first, ast.QuantumGate) and _is_one_control(first.modifiers):
                if tuple(local_wire(qubit) for qubit in first.qubits) == tuple(range(wire_count)):
                    base, angle = self._resolve(first, wire_count - 1)
                    return ControlledGate(gate_id, base, wire_count, angle)
            if all(isinstance(statement, ast.QuantumGate) and not statement.modifiers for statement in body):
                operations = tuple(self._call(statement, local_wire) for statement in body)
                return CircuitGate(gate_id, wire_count, operations)
        except _Problem:
            # A body such as a decomposed matrix uses U and modifiers, which only a matrix gate represents.
            pass
        except ValueError as error:
            raise _Problem(body[0], str(error)) from None
        if wire_count > MAX_MATRIX_WIRES:
            raise _Problem(
                body[0],
                f"The gate {gate_id} needs a matrix on {wire_count} wires, but matrix gates have at most {MAX_MATRIX_WIRES}.",
            )
        try:
            return MatrixGate(gate_id, self._body_matrix(body, wire_count, local_wire))
        except ValueError as error:
            raise _Problem(body[0], str(error)) from None

    def _body_matrix(
        self, body: Sequence[ast.QuantumStatement], wire_count: int, local_wire: WireOf
    ) -> NDArray[np.complex128]:
        """Apply the body to every basis state of its wires. Column j of the result is the state from input j."""
        columns = np.eye(2**wire_count, dtype=complex).reshape((2,) * wire_count + (2**wire_count,))
        for statement in body:
            if not isinstance(statement, (ast.QuantumGate, ast.QuantumPhase)):
                raise _Problem(statement, "A gate definition can only apply gates and phases.")
            controls, targets = _split_controls(statement, local_wire)
            if isinstance(statement, ast.QuantumPhase):
                if targets:
                    raise _Problem(statement, "gphase takes only its control wires.")
                _select(columns, controls)[...] *= cmath.exp(1j * _evaluate(statement.argument))
                continue
            for matrix, matrix_targets, matrix_controls in self._matrices(statement, targets):
                _apply(columns, matrix, matrix_targets, [*controls, *((wire, 1) for wire in matrix_controls)])
        return columns.reshape(2**wire_count, 2**wire_count)

    def _matrices(self, gate: ast.QuantumGate, targets: tuple[int, ...]):
        """The matrices a gate applies to its target wires, each with its own targets and controls."""
        if gate.name.name == "U" and len(gate.arguments) == 3 and len(targets) == 1:
            theta, phi, lam = (_evaluate(argument) for argument in gate.arguments)
            yield _u_matrix(theta, phi, lam), targets, ()
            return
        gate_id, angle = self._resolve(gate, len(targets))
        for operation in self.library.matrix_operations(gate_id, targets, angle):
            yield operation.matrix, operation.targets, operation.controls

    def _placements(self) -> list[PlacedGate]:
        """Place each call in the first column after every earlier call that crosses its wires."""
        next_free_column = [0] * self.qubits
        placements = []
        for call in self.calls:
            span = range(min(call.wires), max(call.wires) + 1)
            column = max(next_free_column[wire] for wire in span)
            for wire in span:
                next_free_column[wire] = column + 1
            placements.append(PlacedGate(column, call.gate, call.wires, call.angle))
        return placements


def _is_one_control(modifiers: Sequence[ast.QuantumGateModifier]) -> bool:
    if len(modifiers) != 1 or modifiers[0].modifier != ast.GateModifierName.ctrl:
        return False
    argument = modifiers[0].argument
    return argument is None or _evaluate(argument) == 1


def _split_controls(
    statement: ast.QuantumGate | ast.QuantumPhase, local_wire: WireOf
) -> tuple[list[tuple[int, int]], tuple[int, ...]]:
    """Return the control wires with the bit each needs, and the remaining target wires."""
    wires = [local_wire(qubit) for qubit in statement.qubits]
    if len(set(wires)) != len(wires):
        raise _Problem(statement, "Gate wires must be distinct.")
    controls = []
    for modifier in statement.modifiers:
        if modifier.modifier not in _CONTROL_BITS:
            raise _Problem(modifier, f"The {modifier.modifier.name} modifier is not supported.")
        count = 1 if modifier.argument is None else _evaluate(modifier.argument)
        if count != int(count) or not 1 <= count <= len(wires) - len(controls):
            raise _Problem(modifier, "A control modifier needs that many qubits before the target.")
        for wire in wires[len(controls):len(controls) + int(count)]:
            controls.append((wire, _CONTROL_BITS[modifier.modifier]))
    return controls, tuple(wires[len(controls):])


def _u_matrix(theta: float, phi: float, lam: float) -> NDArray[np.complex128]:
    """OpenQASM 3's U gate, which has no extra global phase."""
    cos, sin = math.cos(theta / 2), math.sin(theta / 2)
    return np.array([
        [cos, -cmath.exp(1j * lam) * sin],
        [cmath.exp(1j * phi) * sin, cmath.exp(1j * (phi + lam)) * cos],
    ])


def _select(columns: NDArray[np.complex128], controls: list[tuple[int, int]]) -> NDArray[np.complex128]:
    """A view of the basis states where every control wire has its bit. Control axes are removed."""
    index = [slice(None)] * columns.ndim
    for wire, bit in controls:
        index[wire] = bit
    return columns[tuple(index)]


def _apply(
    columns: NDArray[np.complex128], matrix: NDArray[np.complex128], targets: Sequence[int],
    controls: list[tuple[int, int]],
) -> None:
    """Apply the matrix to the target wires of every column, where each control wire has its bit."""
    control_wires = {wire for wire, _ in controls}
    remaining = [wire for wire in range(columns.ndim - 1) if wire not in control_wires]
    axes = [remaining.index(target) for target in targets]
    count = len(targets)
    tensor = matrix.reshape((2,) * 2 * count)
    selected = _select(columns, controls)
    # tensordot puts the matrix's output axes first, so move them back to the target axes.
    product = np.tensordot(tensor, selected, axes=(list(range(count, 2 * count)), axes))
    selected[...] = np.moveaxis(product, list(range(count)), axes)
