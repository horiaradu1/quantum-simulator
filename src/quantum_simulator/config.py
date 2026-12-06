"""Load limits once from quikquak.toml in the launch directory."""

import tomllib
from dataclasses import dataclass, fields
from pathlib import Path


@dataclass(frozen=True)
class Limits:
    """Resource and display limits shared by the simulator and its frontends."""

    #### GUI ####
    max_qubits: int = 100  ## Maximum wires in the circuit editor and circuit files.

    #### State simulation ####
    max_state_qubits: int = 20    ## Maximum qubits in a native or local Qiskit state-vector run.
    max_density_qubits: int = 10  ## Maximum qubits in a density-matrix run.

    #### Matrix display ####
    max_matrix_view_qubits: int = 5  ## Maximum qubits in the density matrix viewer, capped by max_density_qubits.
    max_gate_preview_wires: int = 5  ## Maximum wires in a Gate Manager matrix preview, capped by max_state_qubits.

    #### Custom gates ####
    max_circuit_gate_wires: int = 20  ## Maximum wires in a gate built from a circuit. Defaults to max_state_qubits.
    max_matrix_wires: int = 3         ## Maximum wires in a gate entered as a matrix (3 wires = 8 by 8).

    #### Simulation plots ####
    max_plot_shots: int = 1_000_000  ## Maximum shots per plot.
    default_plot_shots: int = 1000   ## Initial shots per plot. Defaults to the smaller of 1000 and max_plot_shots.
    max_plotted_outcomes: int = 12   ## Maximum individual outcome bars. Remaining outcomes share the Other bar.

    #### Local Qiskit execution ####
    qiskit_decomposition_threshold: int = 10  ## Split instructions wider than this many wires into smaller gates before running.

    #### HTTP server ####
    max_request_bytes: int = 1_048_576  ## Maximum HTTP request body size in bytes.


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
