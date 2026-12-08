# QuikQuak

A quantum circuit simulator developed as a team project for the Introduction to Quantum Computing course.

- [Assignment PDF](docs/assignment/IQC_QuantumSimulatorTasks.pdf)
- [Assignment task tracker](docs/tasks.md)
- [Course reference materials](docs/references/README.md)
- [Known issues](docs/known-issues.md)

## Setup

Install [uv](https://docs.astral.sh/uv/getting-started/installation/). No separate Python installation is required.

From the repository root, run:

```sh
uv sync --locked
uv run --locked python -c "import quantum_simulator"
```

`uv` installs the pinned Python version, creates a local `.venv` and installs the project dependencies from `uv.lock`.

## Desktop app

```sh
uv run --locked python -m quantum_simulator
```

Simulation limits can be configured in [quikquak.toml](quikquak.toml). Restart the application after changing them.

### Circuit editor

- Configure the number of qubits and their initial states.
- Add gates using drag and drop or click-to-place. Right-click to remove them.
- Place multi-qubit gates by selecting their wires in order, controls first.
- Configure Rx, Ry and Rz angles in radians, e.g. `pi/2`. Double-click to edit.
- Use **Superposition...** to initialize qubits in custom superposition states.
- Switch between light and dark mode under **Settings**.

### Simulation and measurement

- **Run:** Calculate state amplitudes and probabilities.
- **Measure:** Measure all or selected qubits and collapse their state.
- **Basis:** Choose computational (0/1) or Hadamard (+/-) measurement.
- **Seed:** Reproduce simulation runs.
- **Simulation:** Choose between state-vector and density-matrix simulation.

| Component | Default qubit limit |
|---|---:|
| Circuit editor | 200 |
| State vector | 20 |
| Density matrix | 10 |
| Density matrix viewer | 5 |
| All basis inputs | 8 |

Each additional qubit doubles state-vector storage and quadruples density-matrix storage.

### Simulation backends

| Backend | Supported functionality |
|---|---|
| QuikQuak | State vector, density matrix, noise, shots, measurement and debugging |
| Qiskit | Ideal state vector |
| Qiskit Aer | State vector, density matrix, noise and shots |
| Cirq | Ideal state vector |
| PennyLane | Ideal state vector |
| Amazon Braket | Ideal state vector |
| TKET | Work in progress |
| Q# | Work in progress |

Select a simulator beside **Run**.

Use **Integration > Compare backends...** to compare simulation results up to global phase.

See [density-matrix comparison](docs/known-issues.md#backend-comparison-in-density-matrix-mode) for limitations.

### State visualization and analysis

- **Outcomes:** Inspect amplitudes, phases and probabilities.
- **Density matrix:** Inspect populations and coherences.
- **Bloch sphere:** Visualize individual qubit states.
- **Compare states...:** Calculate fidelity between current, previous or imported states.
- **Simulation plots...:** Compare shot frequencies with exact probabilities when available. Run up to 1,000,000 shots.
- **Run all basis inputs...:** Evaluate every computational basis input and reconstruct the circuit matrix for ideal state-vector simulations.
- **Export CSV...:** Save the shown outcomes as a CSV file.

### Quantum noise

- **Noise p:** Apply independent bit-flip and phase-flip errors after each gate.
- **Apply noise to idle qubits:** Include qubits not acted on by the gate.
- **Noise channels...:** Configure noise for specific gates, columns or wires in QuikQuak's density-matrix mode.
- **Decoherence time...:** Estimate T1 and T2 under amplitude damping and perform one- or two-qubit state tomography.
- **Tomography...:** Rebuild one or two qubits of the last run or an example state, compare with the exact state and plot a shot sweep.

Supported configurable noise channels:

- Bit flip
- Phase flip
- Bit-phase flip
- Depolarizing
- Amplitude damping
- Generalized amplitude damping
- Phase damping

State-vector simulation produces individual stochastic noise trajectories. Density-matrix simulation calculates the exact ensemble evolution.

See [simulator conventions](docs/tasks.md#simulator-conventions) for the noise application rules.

### Custom gates

- Create gates from unitary matrices or existing circuits.
- Add controls to existing gates.
- Import, export and manage custom gates.
- Use **Visualize gate** to inspect the internal structure of custom gates.

### Quantum algorithms

Generate configurable circuits from the **Algorithms** menu.

| Algorithm | Configurable input |
|---|---|
| Deutsch-Jozsa | Truth table |
| Bernstein-Vazirani | Hidden bitstring |
| Grover | Marked states and iteration count |
| Quantum teleportation | Input-state angles |

Generated circuits can be edited, simulated and inspected using the debugger. The status bar displays the expected result and oracle query count where applicable.

### Example circuits

Open example circuits from **File > Examples**.

- Bell states
- Superdense coding ([Lab 1](docs/references/quantum_lab_1/Lab_univqgates_student.ipynb))
- Quantum teleportation ([Lab 4](docs/references/quantum_lab_4/Lab_Teleportation.ipynb))
- [Amazon Braket Algorithm Library](https://github.com/amazon-braket/amazon-braket-algorithm-library) (Apache-2.0)

### Algorithm experiments

Set noise to zero before running these experiments.

| Algorithm | Input | Expected result |
|---|---|---|
| Deutsch-Jozsa | Truth table `0000` | Constant function |
| Deutsch-Jozsa | Truth table `0011` | Balanced function |
| Bernstein-Vazirani | Hidden string `001` | `001` after one query |
| Grover | Mark `101`, 0 iterations | 12.5% success probability |
| Grover | Mark `101`, 2 iterations | Approximately 94.53% success probability |
| Grover | Mark `001,110`, 1 iteration | 50% probability for each marked state |

For Deutsch-Jozsa and Bernstein-Vazirani, read the input register separately from the final ancilla qubit.

### Import and export

| Format | Import | Export |
|---|:---:|:---:|
| Circuit JSON | Yes | Yes |
| Custom gate JSON | Yes | Yes |
| OpenQASM 3 | Yes | Yes |
| Python (selected SDK) | No | Yes |
| Circuit PNG | No | Yes |

Circuit files include their custom gates and simulation settings.

Use the **File**, **Gates** and **Integration** menus to access the corresponding import and export options.

### Logging

Open **Logging > Show log** to inspect:

- Simulation runs
- Measurement results
- File operations
- Warnings and exceptions

Logs can be filtered, cleared or exported.

## Circuit debugger

Open **Debug > Start debugger** for a separate debugger window, or enable **Debug Mode** before running the circuit.

- Step forward and backward through circuit columns.
- Inspect intermediate amplitudes, probabilities and density matrices.
- Visualize individual qubit states using the Bloch sphere.
- Measure selected qubits at intermediate steps.
- Reproduce noise and measurement outcomes using a seed.

The debugger currently steps through occupied columns rather than individual gates.

See [debugger limitations](docs/known-issues.md#debugger-pauses-between-columns).

## IBM Quantum hardware

Open **Run on Real Quantum Devices > IBM Quantum...**.

1. Enter your API key and optional instance.
2. Connect and select a quantum device or **Least busy**.
3. Configure the number of shots and submit the circuit.
4. Retrieve results using a job ID or **List jobs**.
5. Use **View circuit** to inspect the compiled circuit.

All qubits are measured in the computational basis.

Python scripts can also be exported for local Qiskit Aer or IBM Quantum execution.

API keys are stored in the OS credential store. Use **Forget key** to remove them.

## Amazon Braket hardware

Open **Run on Real Quantum Devices > Amazon Braket...**.

1. Enter your AWS access key ID, secret access key and region.
2. Configure an optional S3 results folder using `bucket/folder`.
3. Connect and select a quantum device.
4. Configure the number of shots and submit the circuit.
5. Retrieve results using a task ARN or **List tasks**.

All qubits are measured in the computational basis.

Custom and controlled gate matrices may not be supported by all quantum devices.

AWS credentials are stored in the OS credential store. Use **Forget keys** to remove them.

## Local AI assistant

Install [Ollama](https://ollama.com) and download a model.

For example:

```sh
ollama pull qwen2.5:7b
```

Open **AI > Local assistant (Ollama)...**.

- **Build circuit:** Generate a quantum circuit from a description.
- **Open last proposal in editor:** Load the generated circuit.
- **Ask:** Ask questions about the current circuit.
- **Clear chat:** Reset the conversation and generated proposal.

When using the default local Ollama server, questions and circuit data stay on your computer.

## Python API

The desktop app and HTTP server use the same simulation engine.

Basis labels use `q0` as the leftmost bit.

### Example: Bell state

```python
from quantum_simulator import Circuit, PlacedGate, run

bell = Circuit(
    2,
    "00",
    (
        PlacedGate(0, "H", (0,)),
        PlacedGate(1, "CNOT", (0, 1)),
    ),
)

state = run(bell)

for outcome in state.outcomes():
    print(
        outcome.basis,
        outcome.amplitude,
        outcome.probability,
    )
```

### Simulation settings

```python
from quantum_simulator import RunSettings

settings = RunSettings(
    seed=42,
    p=0.01,
    density=True,
    basis="computational",
    idle_noise=False,
)

state = run(bell, settings)
```

| Parameter | Description |
|---|---|
| `seed` | Reproducible random seed |
| `p` | Noise probability from 0 to 1 |
| `density` | Enable density-matrix simulation |
| `basis` | Computational or Hadamard measurement basis |
| `idle_noise` | Apply noise to all qubits |

### State operations

| Operation | Description |
|---|---|
| `state.probabilities` | Computational basis probabilities |
| `state.sample()` | Sample without collapsing the state |
| `state.measure()` | Measure and collapse the state |
| `state.measure(1, 0)` | Measure selected qubits in the specified order |
| `state.measure(basis="hadamard")` | Measure in the Hadamard basis |
| `state.bloch_vector(0)` | Bloch coordinates of q0 |
| `state.density_matrix(0)` | Reduced density matrix of q0 |

Use `quantum_simulator.fidelity(first, second)` to compare two equal-width simulated states.

Density-matrix states also support `state.density_matrix()` to retrieve the full density matrix.

Custom gates can be passed through the circuit's `definitions` argument using `MatrixGate`, `ControlledGate` and `CircuitGate`.

Rotation gates accept an angle in radians:

```python
from math import pi

PlacedGate(0, "RX", (0,), pi / 2)
```

## HTTP server

Start the local HTTP server:

```sh
uv run --locked python -m quantum_simulator.server --port 8000
```

Default address: `http://127.0.0.1:8000`

### Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/simulate` | Execute a quantum circuit |
| POST | `/measure` | Measure a simulation result |

### Simulation request

Send a JSON request to `/simulate`.

```json
{
  "kind": "circuit",
  "qubits": 2,
  "initial_bits": "00",
  "columns": [
    [{"gate": "H", "wires": [0]}],
    [{"gate": "CNOT", "wires": [0, 1]}]
  ]
}
```

The optional `settings` object supports the same basic simulation settings as the Python API.

Custom gates can be included in `definitions`. Complex matrix entries use `[real, imaginary]`.

The response contains basis states, amplitudes and probabilities. Density-matrix simulations return probabilities and the density matrix.

### Measurement request

Send the complete simulation response as `state` to `/measure`.

Optional parameters:

- `wires`: Selected qubits in measurement order.
- `basis`: Computational or Hadamard basis.
- `seed`: Random seed.

The response contains the measurement outcome and collapsed state.

### HTTP constraints

- Maximum request body: 1 MiB.
- Requests require a `Content-Length` header.
- HTTP 400: Invalid circuit or unsupported simulation size.
- HTTP 413: Request body too large.
- The server listens on localhost and allows requests from any browser origin.

## Tests

From the repository root, run the checklist runner:

```sh
uv run --locked python -X utf8 tests/run_tests.py
```

Results are displayed in the terminal and saved to the [test report](tests/test_results.md).

The report includes test results, circuit details, expected and received values where recorded, and tracebacks for failures.

### Test suites

| Suite | Coverage |
|---|---|
| [Quantum tests](tests/quantum/) | Gates, circuit equivalences, states, noise and measurement |
| [Application tests](tests/application/) | Validation, file handling, editor, HTTP API and GUI |
| [Backend tests](tests/backends/) | Local execution, Python exports and backend agreement |

### Run all tests

```sh
uv run --locked python -m unittest discover -s tests -v
```

### Run individual test suites

Quantum tests:

```sh
uv run --locked python -m unittest discover -s tests/quantum -t tests -v
```

Application tests:

```sh
uv run --locked python -m unittest discover -s tests/application -v
```

Backend tests:

```sh
uv run --locked python -m unittest discover -s tests/backends -t tests -v
```

## Project layout

```text
quantum-simulator/
|-- src/
|   `-- quantum_simulator/
|       |-- quantum/
|       |-- circuits/
|       |-- simulation/
|       |-- application/
|       |-- integrations/
|       |   |-- adapters/
|       |   `-- hardware/
|       |-- serialization/
|       |-- gui/
|       |-- resources/
|       `-- server.py
|-- tests/
|   |-- quantum/
|   |-- application/
|   |-- backends/
|   |-- run_tests.py
|   `-- test_results.md
|-- docs/
|   |-- assignment/
|   |-- references/
|   |-- tasks.md
|   `-- known-issues.md
|-- data/
|   |-- circuits/
|   |-- gates/
|   `-- hardware/
|-- pyproject.toml
|-- quikquak.toml
|-- uv.lock
`-- README.md
```

### Source modules

| Module | Responsibility |
|---|---|
| `quantum/` | State vectors, density matrices, gates, measurement, noise and fidelity |
| `circuits/` | Circuit model, custom gates and gate lookup |
| `simulation/` | Simulation settings, execution and noise application |
| `application/` | Editor state, run history, backend comparison, logging and AI assistant |
| `integrations/` | OpenQASM import/export, matrix decomposition and Ollama client |
| `integrations/adapters/` | External SDK execution and Python export |
| `integrations/hardware/` | IBM Quantum and Amazon Braket hardware integration |
| `serialization/` | Circuit, gate and result serialization |
| `gui/` | Qt widgets, event handling and visualization |
| `resources/` | Example circuits and application images |
| `server.py` | HTTP server |

The desktop app, Python API and HTTP server share the same simulation engine.

The quantum engine is independent of the GUI.

### Documentation

| Path | Description |
|---|---|
| `docs/assignment/` | Original project assignment |
| `docs/references/` | Course and laboratory materials |
| `docs/tasks.md` | Assignment requirements and implementation status |
| `docs/known-issues.md` | Known limitations and open issues |

### Local data

| Path | Description |
|---|---|
| `data/circuits/` | Saved circuits |
| `data/gates/` | Saved custom gates |
| `data/hardware/` | IBM Quantum Python exports |

## Python tooling

The project uses `uv` for Python version management, virtual environments and dependency management.

- `.python-version`: Pinned Python version.
- `pyproject.toml`: Project configuration and dependencies.
- `uv.lock`: Locked dependency versions.
- `quikquak.toml`: Simulator configuration.

Use `uv sync --locked` to reproduce the project environment.
