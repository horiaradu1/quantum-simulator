"""Write the numbers, matrices and shared parts of exported Python scripts, so each reads back exactly."""

import re
from collections.abc import Callable, Sequence
from math import pi

from .instructions import Instruction, Step, matrices_used

_PI_DENOMINATORS = (1, 2, 3, 4, 6, 8, 12)
_PI_NAME = re.compile(r"\bpi\b")


def number(value: complex) -> str:
    """Write a number exactly and briefly, such as 1, -0.5, 1j or (0.5 - 0.5j)."""
    value = complex(value)
    if value.imag == 0:
        return _real(value.real)
    imaginary = f"{_real(abs(value.imag))}j"
    if value.real == 0:
        return imaginary if value.imag > 0 else f"-{imaginary}"
    sign = "+" if value.imag > 0 else "-"
    return f"({_real(value.real)} {sign} {imaginary})"


def _real(value: float) -> str:
    if value.is_integer() and abs(value) < 2**53:
        return str(int(value))
    return repr(value)


def angle(value: float) -> str:
    """Write an angle in radians, as a multiple of pi such as 3 * pi / 4 when that evaluates to the same float."""
    for denominator in _PI_DENOMINATORS:
        numerator = round(value / pi * denominator)
        if numerator != 0 and numerator * pi / denominator == value:
            return _pi_multiple(numerator, denominator)
    return _real(value)


def _pi_multiple(numerator: int, denominator: int) -> str:
    sign = "-" if numerator < 0 else ""
    product = "pi" if abs(numerator) == 1 else f"{abs(numerator)} * pi"
    return f"{sign}{product}" if denominator == 1 else f"{sign}{product} / {denominator}"


def matrix_name(gate_id: str) -> str:
    """The constant that holds a matrix gate's matrix. Gate names differ ignoring case, so these differ too."""
    return f"{gate_id.upper()}_MATRIX"


def matrix_assignments(steps: list[Step]) -> list[list[str]]:
    """Write one constant for each custom matrix used by the circuit."""
    sections = []
    for gate_id, matrix in matrices_used(steps).items():
        rows = [f"    [{', '.join(number(entry) for entry in row)}]," for row in matrix]
        sections.append([f"{matrix_name(gate_id)} = np.array([", *rows, "], dtype=complex)"])
    return sections


def uses_pi(lines: list[str]) -> bool:
    """Whether any code line, as opposed to a comment, refers to pi."""
    return any(_PI_NAME.search(line) for line in lines if not line.lstrip().startswith("#"))


def calls(code: str, name: str) -> bool:
    """Whether the code calls name or one of its methods, such as Op.create, so a script imports only what it uses."""
    return re.search(rf"\b{re.escape(name)}[(.]", code) is not None


def gate_lines(
    steps: list[Step], write_gate: Callable[[Instruction], str], indent: str = "", comment_mark: str = "#"
) -> list[str]:
    """Keep instructions from the same custom gate together in the export."""
    lines = []
    previous_commented = False
    for step in steps:
        commented = step.comment is not None
        if lines and (commented or previous_commented):
            lines.append("")
        if commented:
            lines.append(f"{indent}{comment_mark} {step.comment}")
        lines.extend(f"{indent}{write_gate(instruction)}" for instruction in step.instructions)
        previous_commented = commented
    return lines


def write_script(title: str, framework: str, imports: list[str], sections: list[list[str]], notes: Sequence[str] = ()) -> str:
    """Assemble the standalone script from its imports and nonempty sections."""
    safe_title = " ".join(title.split()).replace("\\", "\\\\").replace('"', '\\"')
    summary = f"{safe_title} circuit in {framework}."
    docstring = [f'"""{summary}', "", *notes, '"""'] if notes else [f'"""{summary}"""']

    blocks = [docstring, imports, *(section for section in sections if section)]
    text = "\n".join(docstring)
    for previous, block in zip(blocks, blocks[1:]):
        defines_function = any(lines[0].startswith(("def ", "@")) for lines in (previous, block))
        text += ("\n\n\n" if defines_function else "\n\n") + "\n".join(block)
    return text + "\n"
