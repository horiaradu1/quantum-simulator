"""Generate the Q# operation used by both the Python export and the local QDK simulator."""

import os

# The QDK sends usage data to Microsoft unless this is set. Keep the user's own choice.
os.environ.setdefault("QDK_PYTHON_TELEMETRY", "none")

import numpy as np
from numpy.typing import NDArray
from qdk import Context

from ...circuits.circuit import Circuit
from . import python_source
from .instructions import Instruction, circuit_steps

OPERATION_NAME = "QuikQuakCircuit"
# Editor gate ID: the Q# operation, and how many of the editor gate's wires are its controls.
_OPERATIONS = {
    "H": ("H", 0),
    "X": ("X", 0),
    "Y": ("Y", 0),
    "Z": ("Z", 0),
    "S": ("S", 0),
    "T": ("T", 0),
    "RX": ("Rx", 0),
    "RY": ("Ry", 0),
    "RZ": ("Rz", 0),
    "CNOT": ("CNOT", 0),
    "CY": ("CY", 0),
    "CZ": ("CZ", 0),
    "SWAP": ("SWAP", 0),
    "TOFFOLI": ("CCNOT", 0),
    "CH": ("H", 1),
    "CS": ("S", 1),
    "CT": ("T", 1),
}


def program(circuit: Circuit) -> str:
    """Write Q# that defines an operation applying the circuit to a qubit array in wire order."""
    steps = circuit_steps(circuit)
    body = python_source.gate_lines(steps, lambda instruction: f"{_call(instruction)};", indent="    ", comment_mark="//")
    return "\n".join([f"operation {OPERATION_NAME}(qs : Qubit[]) : Unit {{", *body, "}", ""])


def _call(instruction: Instruction) -> str:
    if instruction.matrix is not None:
        raise ValueError(f"Q# does not support custom matrix gate {instruction.gate}.")
    name, own_controls = _OPERATIONS[instruction.gate]
    arguments = [f"qs[{wire}]" for wire in instruction.wires[own_controls:]]
    if instruction.angle is not None:
        arguments.insert(0, repr(float(instruction.angle)))
    controls = [*instruction.controls, *instruction.wires[:own_controls]]
    if not controls:
        return f"{name}({', '.join(arguments)})"
    argument = arguments[0] if len(arguments) == 1 else f"({', '.join(arguments)})"
    return f"Controlled {name}([{', '.join(f'qs[{wire}]' for wire in controls)}], {argument})"


def final_state(circuit: Circuit) -> NDArray[np.complex128]:
    """Compile and run the program in a new QDK context, so runs never share simulator state."""
    context = Context()
    try:
        context.eval(program(circuit))
        context.eval(f"use qs = Qubit[{circuit.qubits}]; {OPERATION_NAME}(qs);")
        return np.array(context.dump_machine().as_dense_state(), dtype=np.complex128)
    finally:
        # The callables QDK adds to context.code refer back to the context, so only the garbage
        # collector could free it, on any thread. QDK objects must be freed on the thread that made them.
        vars(context.code).clear()


def script(circuit: Circuit, title: str) -> str:
    """Write a Python script that compiles the Q# operation, keeps its circuit diagram, then runs it from editable zero bits."""
    new_interpreter = ["qsharp.init()"]
    compile_operation = ['qsharp.eval("""', *program(circuit).splitlines(), '""")']
    diagram = [f'diagram = qsharp.circuit("{{ use qs = Qubit[{circuit.qubits}]; {OPERATION_NAME}(qs); }}")']
    zeros = ", ".join(["false"] * circuit.qubits)
    run_circuit = [
        f'qsharp.eval("use qs = Qubit[{circuit.qubits}]; ApplyPauliFromBitString(PauliX, true, [{zeros}], qs); {OPERATION_NAME}(qs);")',
        "state = qsharp.dump_machine()",
        "print(state)",
    ]
    sections = [new_interpreter, compile_operation, diagram, run_circuit]
    return python_source.write_script(title, "Q#", ["from qdk import qsharp"], sections)
