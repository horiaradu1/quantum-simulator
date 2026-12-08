"""Build editor examples from the Amazon Braket Algorithm Library and its descriptions."""

import importlib
from collections.abc import Callable
from dataclasses import dataclass
from importlib.resources import files

import numpy as np

from ..application.gate_expressions import parse_angle, parse_complex
from ..circuits.circuit import Circuit

_LIBRARY = "braket.experimental.algorithms"
LIBRARY_URL = "https://github.com/amazon-braket/amazon-braket-algorithm-library"


@dataclass(frozen=True)
class Parameter:
    """One input of an algorithm: its key, its label, its kind and its starting value.

    Kinds: bits (a 0/1 string), integer, angle (radians, such as pi/2), integers and matrix (rows split by ';'),
    choice (one of options) and flag (true or false).
    """

    key: str
    label: str
    kind: str
    default: str | int | bool
    options: tuple[str, ...] = ()
    minimum: int = 1
    maximum: int = 12


@dataclass(frozen=True)
class BraketAlgorithm:
    """An algorithm folder of the library, the inputs it takes, and the library call that builds its circuit."""

    folder: str
    parameters: tuple[Parameter, ...]
    build: Callable[[dict], object]


@dataclass(frozen=True)
class AlgorithmText:
    """The library's name, description and source link for one algorithm, from its .md file."""

    name: str
    markdown: str
    url: str


def _library(module: str):
    return importlib.import_module(f"{_LIBRARY}.{module}")


def _bernstein_vazirani(values: dict):
    library = _library("bernstein_vazirani.bernstein_vazirani")
    return library.bernstein_vazirani_circuit(values["hidden_string"])


def _deutsch_jozsa(values: dict):
    library = _library("deutsch_jozsa.deutsch_jozsa")
    make_oracle = library.balanced_oracle if values["oracle"] == "Balanced" else library.constant_oracle
    return library.deutsch_jozsa_circuit(make_oracle(values["qubits"]))


def _grovers_search(values: dict):
    library = _library("grovers_search.grovers_search")
    solution, decompose = values["solution"], values["decompose_ccnot"]
    oracle = library.build_oracle(solution, decompose_ccnot=decompose)
    return library.grovers_search(oracle, n_qubits=len(solution), n_reps=values["repetitions"], decompose_ccnot=decompose)


def _simons(values: dict):
    library = _library("simons.simons")
    return library.simons_algorithm(library.simons_oracle(values["secret_string"]))


def _quantum_fourier_transform(values: dict):
    library = _library("quantum_fourier_transform.quantum_fourier_transform")
    if values["inverse"]:
        return library.inverse_quantum_fourier_transform_circuit(values["qubits"])
    return library.quantum_fourier_transform_circuit(values["qubits"])


def _quantum_phase_estimation(values: dict):
    from braket.circuits import Circuit as BraketCircuit

    library = _library("quantum_phase_estimation.quantum_phase_estimation")
    precision = list(range(values["precision_qubits"]))
    query = [len(precision)]
    phase = values["phase"]

    # U is a phase gate, U|1> = e^(i phase)|1>, so a query qubit prepared in |1> gives phase / 2pi.
    def apply_controlled_unitary(circuit, control, targets):
        circuit.cphaseshift(control, targets[0], phase)

    prepared = BraketCircuit()
    if values["query_in_one"]:
        prepared.x(query)
    return library.quantum_phase_estimation_circuit(prepared, precision, query, apply_controlled_unitary)


def _quantum_counting(values: dict):
    marked = values["marked_states"]
    search_size = 2 ** values["search_qubits"]
    if any(index < 0 or index >= search_size for index in marked):
        raise ValueError(f"Marked states must be indices from 0 to {search_size - 1}.")
    # Each marked state receives a phase of -1. Marking it twice would undo the oracle.
    if len(set(marked)) != len(marked):
        raise ValueError("Enter each marked state only once.")
    library = _library("quantum_counting.quantum_counting")
    counting = list(range(values["counting_qubits"]))
    search = list(range(len(counting), len(counting) + values["search_qubits"]))
    return library.quantum_counting(counting, search, marked, values["decompose_ccnot"])


def _quantum_walk(values: dict):
    library = _library("quantum_walk.quantum_walk")
    return library.quantum_walk(values["nodes"], values["steps"])


def _shors(values: dict):
    library = _library("shors.shors")
    return library.shors_algorithm(15, int(values["a"]))


def _bells_inequality(values: dict):
    library = _library("bells_inequality.bells_inequality")
    circuits = library.create_bell_inequality_circuits(0, 1, values["angle_a"], values["angle_b"], values["angle_c"])
    return circuits[_BELL_CIRCUITS.index(values["circuit"])]


def _chsh_inequality(values: dict):
    library = _library("chsh_inequality.chsh_inequality")
    angles = {key: values[key] for key in ("a1", "a2", "b1", "b2")}
    circuits = library.create_chsh_inequality_circuits(0, 1, **angles)
    return circuits[_CHSH_CIRCUITS.index(values["circuit"])]


def _rabi_oscillations(values: dict):
    library = _library("rabi_oscillations.rabi_oscillations")
    return library.rabi_circuit(values["theta"])


def _hhl(values: dict):
    library = _library("hhl.hhl")
    return library.hhl_circuit(values["matrix"], values["b_vector"].ravel(), values["clock_qubits"])


def _quantum_approximate_optimization(values: dict):
    ising = values["ising"]
    if ising.shape[0] != ising.shape[1] or np.any(ising.imag) or not np.isfinite(ising).all():
        raise ValueError("Ising couplings must form a square matrix of finite real numbers.")
    library = _library("quantum_approximate_optimization.quantum_approximate_optimization")
    return library.qaoa(len(ising), values["layers"], ising.real)


def _quantum_circuit_born_machine(values: dict):
    from braket.parametric import FreeParameter

    library = _library("quantum_circuit_born_machine.qcbm")
    qubits, layers = values["qubits"], values["layers"]
    neighbors = [(qubit, qubit + 1) for qubit in range(qubits - 1)]
    angles = [
        [[FreeParameter(f"theta_{layer}_{qubit}_{axis}") for axis in range(3)] for qubit in range(qubits)]
        for layer in range(layers)
    ]
    return library.qcbm_layers(neighbors, angles)


def _variational_quantum_eigensolver(values: dict):
    library = _library("variational_quantum_eigensolver.variational_quantum_eigensolver")
    initial_state = [int(bit) for bit in values["initial_state"]]
    return library.hardware_efficient_ansatz(len(initial_state), values["layers"], initial_state)


_BELL_CIRCUITS = ("A and B", "A and C", "B and C")
_CHSH_CIRCUITS = ("a1 and b1", "a1 and b2", "a2 and b1", "a2 and b2")
_SEED = Parameter("seed", "Seed for random angles", "integer", 1, minimum=0, maximum=1_000_000)
_DECOMPOSE = Parameter("decompose_ccnot", "Decompose Toffoli gates", "flag", False)

ALGORITHMS = (
    BraketAlgorithm("bells_inequality", (
        Parameter("angle_a", "Angle A", "angle", "0"),
        Parameter("angle_b", "Angle B", "angle", "pi/3"),
        Parameter("angle_c", "Angle C", "angle", "2*pi/3"),
        Parameter("circuit", "Measured pair", "choice", _BELL_CIRCUITS[0], _BELL_CIRCUITS),
    ), _bells_inequality),
    BraketAlgorithm("bernstein_vazirani", (Parameter("hidden_string", "Hidden string", "bits", "101"),), _bernstein_vazirani),
    BraketAlgorithm("chsh_inequality", (
        Parameter("a1", "Angle a1", "angle", "pi/2"),
        Parameter("a2", "Angle a2", "angle", "0"),
        Parameter("b1", "Angle b1", "angle", "pi/4"),
        Parameter("b2", "Angle b2", "angle", "3*pi/4"),
        Parameter("circuit", "Measured pair", "choice", _CHSH_CIRCUITS[0], _CHSH_CIRCUITS),
    ), _chsh_inequality),
    BraketAlgorithm("deutsch_jozsa", (
        Parameter("qubits", "Input qubits", "integer", 3),
        Parameter("oracle", "Oracle", "choice", "Balanced", ("Balanced", "Constant")),
    ), _deutsch_jozsa),
    BraketAlgorithm("grovers_search", (
        Parameter("solution", "Marked state", "bits", "101"),
        Parameter("repetitions", "Grover iterations", "integer", 1),
        _DECOMPOSE,
    ), _grovers_search),
    BraketAlgorithm("hhl", (
        Parameter("matrix", "Hermitian 2x2 matrix A", "matrix", "1, -1/3; -1/3, 1"),
        Parameter("b_vector", "Normalized vector b", "matrix", "0, 1"),
        Parameter("clock_qubits", "Clock qubits", "integer", 2),
    ), _hhl),
    BraketAlgorithm("quantum_approximate_optimization", (
        Parameter("ising", "Ising couplings J", "matrix", "0, 1, 0; 0, 0, 1; 0, 0, 0"),
        Parameter("layers", "Layers", "integer", 1),
        _SEED,
    ), _quantum_approximate_optimization),
    BraketAlgorithm("quantum_circuit_born_machine", (
        Parameter("qubits", "Qubits", "integer", 3, minimum=2),
        Parameter("layers", "Layers", "integer", 2),
        _SEED,
    ), _quantum_circuit_born_machine),
    BraketAlgorithm("quantum_counting", (
        Parameter("counting_qubits", "Counting qubits", "integer", 3),
        Parameter("search_qubits", "Search qubits", "integer", 2),
        Parameter("marked_states", "Marked states (indices)", "integers", "1, 2"),
        _DECOMPOSE,
    ), _quantum_counting),
    BraketAlgorithm("quantum_fourier_transform", (
        Parameter("qubits", "Qubits", "integer", 3),
        Parameter("inverse", "Inverse transform", "flag", False),
    ), _quantum_fourier_transform),
    BraketAlgorithm("quantum_phase_estimation", (
        Parameter("precision_qubits", "Precision qubits", "integer", 3),
        Parameter("phase", "Phase of U on |1>", "angle", "pi/2"),
        Parameter("query_in_one", "Query qubit starts in |1>", "flag", True),
    ), _quantum_phase_estimation),
    BraketAlgorithm("quantum_walk", (
        Parameter("nodes", "Nodes (a power of 2)", "integer", 4, minimum=2, maximum=1024),
        Parameter("steps", "Steps", "integer", 1),
    ), _quantum_walk),
    BraketAlgorithm("rabi_oscillations", (Parameter("theta", "Drive angle", "angle", "pi/2"),), _rabi_oscillations),
    BraketAlgorithm("shors", (Parameter("a", "a, to factor N = 15", "choice", "7", ("2", "7", "8", "11", "13")),), _shors),
    BraketAlgorithm("simons", (Parameter("secret_string", "Secret string", "bits", "101"),), _simons),
    BraketAlgorithm("variational_quantum_eigensolver", (
        Parameter("initial_state", "Initial state", "bits", "000"),
        Parameter("layers", "Layers", "integer", 2),
        _SEED,
    ), _variational_quantum_eigensolver),
)


def algorithm_text(algorithm: BraketAlgorithm) -> AlgorithmText:
    """Read the algorithm's .md file. Its name and link come from the metadata comment at the end."""
    markdown_file = files(_LIBRARY) / algorithm.folder / f"{algorithm.folder}.md"
    content = markdown_file.read_text(encoding="utf-8")
    description, _, comment = content.partition("<!--")
    metadata = {}
    for line in comment.splitlines():
        if line.startswith("[metadata-") and "]:" in line:
            key, _, value = line.removeprefix("[metadata-").partition("]:")
            metadata[key] = value.strip()
    name = metadata.get("name", algorithm.folder.replace("_", " ").title())
    return AlgorithmText(name, description.strip(), metadata.get("url", LIBRARY_URL))


def braket_circuit(algorithm: BraketAlgorithm, entries: dict):
    """Build the library's circuit from the dialog's entries. Free angles get random values from the seed.

    Raise ValueError for an entry that cannot be read. The library raises its own errors for values it rejects.
    """
    values = {parameter.key: _read(parameter, entries[parameter.key]) for parameter in algorithm.parameters}
    circuit = algorithm.build(values)
    if circuit.parameters:
        random = np.random.default_rng(values["seed"])
        names = sorted(parameter.name for parameter in circuit.parameters)
        circuit = circuit.make_bound_circuit({name: random.uniform(0, 2 * np.pi) for name in names})
    return circuit


def build_circuit(algorithm: BraketAlgorithm, entries: dict) -> Circuit:
    """The library's circuit for these entries, converted for the editor."""
    from .adapters.braket import circuit_from_braket

    return circuit_from_braket(braket_circuit(algorithm, entries))


def _read(parameter: Parameter, entry):
    if parameter.kind == "bits":
        if not entry or set(entry) - {"0", "1"}:
            raise ValueError(f"{parameter.label}: enter a string of 0s and 1s, such as 101.")
        return entry
    if parameter.kind == "angle":
        return parse_angle(entry)
    if parameter.kind == "integers":
        try:
            return [int(part) for part in entry.split(",")]
        except ValueError:
            raise ValueError(f"{parameter.label}: enter whole numbers separated by commas, such as 1, 2.") from None
    if parameter.kind == "matrix":
        rows = [[parse_complex(cell) for cell in row.split(",")] for row in entry.split(";")]
        if len({len(row) for row in rows}) != 1:
            raise ValueError(f"{parameter.label}: every row needs the same number of entries.")
        return np.array(rows)
    return entry
