"""Basis indexing and local matrix multiplication for ordered qubit wires."""

from collections.abc import Iterable, Sequence
from operator import index

import numpy as np
from numpy.typing import NDArray

from .gates import gate_matrix


def register_width(n_qubits: int, maximum: int, representation: str) -> int:
    try:
        width = index(n_qubits)
    except TypeError:
        raise ValueError("The qubit count must be a positive integer.") from None
    if width < 1:
        raise ValueError("The qubit count must be a positive integer.")
    if width > maximum:
        raise ValueError(f"{representation} supports at most {maximum} qubits, not {width}.")
    return width


def basis_index(bits: str | Iterable[int], n_qubits: int) -> int:
    """Index of |q0 q1 ...>, with q0 as the most significant bit."""
    if not isinstance(bits, str):
        try:
            values = tuple(index(bit) for bit in bits)
        except TypeError:
            raise ValueError("Basis bits must be 0 or 1.") from None
        if any(bit not in (0, 1) for bit in values):
            raise ValueError("Basis bits must be 0 or 1.")
        bits = "".join(str(bit) for bit in values)
    if len(bits) != n_qubits or any(bit not in "01" for bit in bits):
        raise ValueError(f"Provide exactly {n_qubits} basis bits (0 or 1).")
    return int(bits, 2)


def validate_wires(qubits: Iterable[int], n_qubits: int) -> tuple[int, ...]:
    try:
        wires = tuple(index(qubit) for qubit in qubits)
    except TypeError:
        raise ValueError("Gate wires must be integer indices.") from None
    if not wires or any(wire < 0 or wire >= n_qubits for wire in wires):
        raise ValueError("Gate wires must be within the register.")
    if len(set(wires)) != len(wires):
        raise ValueError("Gate wires must be distinct.")
    return wires


def gate_wires(
    targets: Iterable[int], controls: Iterable[int], n_qubits: int
) -> tuple[tuple[int, ...], tuple[int, ...]]:
    targets = validate_wires(targets, n_qubits)
    controls = tuple(controls)
    if controls:
        controls = validate_wires(controls, n_qubits)
        if set(controls).intersection(targets):
            raise ValueError("Control wires must differ from the gate's wires.")
    return targets, controls


def select_bits(tensor: NDArray, conditions: Iterable[tuple[int, int]]) -> NDArray:
    """Select a view with the given wire values, keeping each wire's axis number."""
    selection = [slice(None)] * tensor.ndim
    for wire, bit in conditions:
        selection[wire] = slice(bit, bit + 1)
    return tensor[tuple(selection)]


def apply_to_axes(tensor: NDArray, matrix: NDArray, targets: Sequence[int]) -> None:
    """Apply a local matrix in place to the targets in the given wire order."""
    targets_first = np.moveaxis(tensor, targets, range(len(targets)))
    # Rows index the selected wires in gate order. Each column fixes all remaining indices.
    columns = targets_first.reshape(matrix.shape[1], -1)
    updated = matrix @ columns
    targets_first[...] = updated.reshape(targets_first.shape)


def apply_hadamards(tensor: NDArray, axes: Iterable[int]) -> None:
    """Change between 0/1 and +/- coordinates on each axis."""
    hadamard = gate_matrix("H", 1)
    for axis in axes:
        apply_to_axes(tensor, hadamard, (axis,))
