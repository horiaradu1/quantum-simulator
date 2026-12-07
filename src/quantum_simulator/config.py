"""Load limits once from quikquak.toml in the launch directory."""

import tomllib
from dataclasses import dataclass, fields
from pathlib import Path


@dataclass(frozen=True)
class Limits:
    """Resource and display limits shared by the simulator and its frontends."""

    max_qubits: int = 100

    max_state_qubits: int = 20
    max_density_qubits: int = 10

    max_matrix_view_qubits: int = 5
    max_gate_preview_wires: int = 5

    max_circuit_gate_wires: int = 20
    max_matrix_wires: int = 3

    max_plot_shots: int = 1_000_000
    default_plot_shots: int = 1000
    max_plotted_outcomes: int = 12

    qiskit_decomposition_threshold: int = 10

    max_request_bytes: int = 1_048_576


def load_limits(path: Path) -> Limits:
    """Read partial overrides, reporting invalid settings with the file and key."""
    try:
        with path.open("rb") as stream:
            document = tomllib.load(stream)
    except FileNotFoundError:
        return Limits()
    except tomllib.TOMLDecodeError as error:
        raise ValueError(f"{path}: {error}") from error

    for key in document:
        if key != "limits":
            raise ValueError(f"{path}: unexpected {key!r}. Put overrides under [limits].")
    values = document.get("limits", {})
    if not isinstance(values, dict):
        raise ValueError(f"{path}: expected a [limits] table.")
    names = {field.name for field in fields(Limits)}
    for key, value in values.items():
        if key not in names:
            raise ValueError(f"{path}: unknown limit {key!r}.")
        if type(value) is not int or value < 1:
            raise ValueError(f"{path}: {key} must be a positive integer.")
        if key in {"max_qubits", "max_matrix_wires", "max_plot_shots", "default_plot_shots"} and value > 2**31 - 1:
            raise ValueError(f"{path}: {key} exceeds the Qt spin box maximum of {2**31 - 1}.")

    state_limit = values.get("max_state_qubits", Limits.max_state_qubits)
    shot_limit = values.get("max_plot_shots", Limits.max_plot_shots)
    values.setdefault("max_circuit_gate_wires", state_limit)
    values.setdefault("default_plot_shots", min(Limits.default_plot_shots, shot_limit))
    limits = Limits(**values)
    if limits.default_plot_shots > limits.max_plot_shots:
        raise ValueError(f"{path}: default_plot_shots exceeds max_plot_shots.")
    return limits


LIMITS = load_limits(Path("quikquak.toml"))
