"""List the nonzero outcomes of a result and write them as CSV."""

import csv
import io
from collections.abc import Iterator
from math import atan2, degrees
from pathlib import Path

from ..quantum import SimulatedState
from ..quantum.density_state import DensityMatrixState
from .text_file import write_text

MIN_SHOWN_PROBABILITY = 1e-24
CSV_HEADER = ("State", "Real", "Imag", "Prob", "Phase (deg)")


def result_rows(state: SimulatedState) -> Iterator[tuple[str, complex | None, float]]:
    """Each basis label with its amplitude and probability. A density matrix has no amplitudes."""
    if isinstance(state, DensityMatrixState):
        for basis_index, probability in enumerate(state.probabilities):
            yield format(basis_index, f"0{state.n_qubits}b"), None, float(probability)
    else:
        for outcome in state.outcomes():
            yield outcome.basis, outcome.amplitude, outcome.probability


def results_csv(state: SimulatedState) -> str:
    """One row per nonzero outcome. A density matrix leaves the amplitude and phase cells empty."""
    text = io.StringIO()
    writer = csv.writer(text, lineterminator="\n")
    writer.writerow(CSV_HEADER)
    for basis, amplitude, probability in result_rows(state):
        if probability <= MIN_SHOWN_PROBABILITY:
            continue
        # A ket label keeps spreadsheets from reading 001 as the number 1.
        state_label = f"|{basis}>"
        if amplitude is None:
            writer.writerow((state_label, "", "", _number(probability), ""))
            continue
        phase = degrees(atan2(amplitude.imag, amplitude.real))
        writer.writerow(
            (state_label, _number(amplitude.real), _number(amplitude.imag), _number(probability), _number(phase))
        )
    return text.getvalue()


def save_results_csv(path: Path, state: SimulatedState) -> None:
    write_text(path, results_csv(state))


def _number(value: float) -> str:
    return f"{value:z.10g}"
