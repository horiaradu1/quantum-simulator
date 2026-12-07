# QuikQuak

An Introduction to Quantum Computing team project to build a quantum circuit simulator.

- [Assignment PDF](docs/assignment/IQC_QuantumSimulatorTasks.pdf)
- [Course reference materials](docs/references/README.md)

## Setup

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) using its standalone installer or a package manager. No separate Python installation is required.

From the repository root, run:

```sh
uv sync --locked
uv run --locked python -c "import quantum_simulator"
```

`uv sync --locked` downloads the Python version pinned in `.python-version` if needed, creates a local `.venv`, and installs the project and its dependencies using `uv.lock`. The second command checks that the package imports successfully. No output is expected.

## Desktop app

Configurable limits in [quikquak.toml](quikquak.toml). The desktop app, Python API and HTTP server read this optional file from the working directory at startup. Restart after modifying. Missing settings use the defaults described below. *Each extra qubit doubles state-vector storage and quadruples the number of cells in a full matrix*.

```sh
uv run --locked python -m quantum_simulator
```

- Set the qubit count (up to 100) and initial bits. Choose from the **Single-qubit**, **Multi-qubit** and **Custom** gate groups. Drag gates onto the circuit or select a gate and click a cell. For a gate on several wires, click its other wires in the same column, in the gate's wire order: controls first. Each chosen wire shows its symbol. Right-click to remove a gate.
- **Rx**, **Ry** and **Rz** ask for an angle in radians before they are placed, such as `pi/2`, `-pi/4` or `0.5`, and show it under the gate. Cancel to place nothing. Double-click a placed rotation to change its angle. A controlled gate built on a rotation sets its angle when you create it.
- Pick a **Simulator** beside **Run**. QuikQuak supports noise, measurement, shots and debugging. Qiskit, Cirq, PennyLane and Amazon Braket run ideal state vectors. TKET and Q# are WIP. **Qiskit Aer** also runs noise, as a density matrix or in **Simulation plots...**.
- **Run** shows joint outcomes, and each wire's 0/1 probabilities at its end. **Measure all** measures every wire. To measure only some wires, click their names, such as `q2`, at the left of the circuit, or Tab to the circuit and use Up, Down and Space. The button then names them top to bottom, whatever the click order, such as **Measure q0, q2**, or counts them when the names do not fit. Its tooltip lists them. Click a selected name again to remove it. The selection lasts through Run and repeated measurements and resets on New or Open.
- After measurement the summary shows the outcome: `q0 = 1 | q2 = 0` for up to four selected wires, `q0-q3, q5 = 10010` for more, or the collapsed state, such as `|1000>` or `|+->`, when every wire is measured. Each wire measured in the latest shot also shows its outcome and basis below its 0/1 probabilities, for example `Measured - (+/-)`. The table shows the full collapsed register in computational basis order. Measure again to use that state.
- Changes to the initial state, simulator, simulation mode, noise, or seed keep the previous output visible as **Last run**. A run that fails keeps it too. Adding or removing wires or gates clears the displayed output. **Run** shows the new output and enables **Measure**.
- **Density matrix** displays complex entries for up to five qubits. Row <i| and column |j> hold <i|rho|j>. **Compare states...** shows the fidelity of two results. Each side can be the current result, the previous result or an imported circuit. The previous result is the one just before the latest Run or Measure: the last run before an edit, or the state before a measurement. After an edit, the current result is listed as **Last run** until the next run. An imported circuit runs once with its own initial bits, gates and settings and leaves the editor unchanged. Both results must have the same width.
- Open **Results > Bloch sphere** and choose a qubit. Run and Measure refresh its reduced state. Starting with `00`, run with no gates, then add H on q0 and run, then add CNOT from q0 to q1 and run. The dot for q0 moves from the north pole to +X and then to the center.
- **Simulation plots...** compares shot counts with exact probabilities when available. Choose a basis and run 1-1,000,000 shots. Reuse the displayed seed to repeat a batch. Outcomes beyond the 12 largest are grouped under **Other**.
- **Simulation** runs a state vector (amplitudes, up to 20 qubits) or a density matrix (populations and coherences, up to 10 qubits). Run reports a circuit that is too large for the chosen simulation.
- **Noise p** gives each wire acted on by a gate a bit flip and then a phase flip after each gate, each with probability p. Select **Apply noise to idle qubits** to include every wire. A state vector shows one random noisy run: the circuit marks each drawn flip (X, Z or XZ) on the column line where it happened, and the summary counts them. A flip drawn before a later gate in the same column is marked on that gate's left. A density matrix shows the exact average.
- **Seed** replays a run. Leave it blank for a random seed.
- **Basis**, beside Measure, chooses 0/1 or +/-. In Python and HTTP, a +/- outcome reads `0` for `|+>` and `1` for `|->`. These settings are saved with the circuit.
- Use **File** to start a circuit, open a saved circuit or try an example. **Save** (Ctrl+S) writes the open circuit or gate to its current file. **Save As...** lets you choose a new path.
- **Integration > Import OpenQASM 3...** opens a `.qasm` circuit. Unsupported statements show their line number. Save as JSON to keep editing.
- **Integration > Export OpenQASM 3...** writes a `.qasm` file.
- **Integration > Export Python** writes a script that builds and runs the circuit with the selected SDK. Except in TKET and Braket, edit its zero bits to start from another state. Paste it into a notebook to work with the circuit. For Q# scripts, set `QDK_PYTHON_TELEMETRY=none` to disable QDK telemetry.
- **Integration > Compare backends...** shows each backend's outputs and whether its state matches QuikQuak's up to global phase. [Density-matrix comparison](docs/known-issues.md#backend-comparison-in-density-matrix-mode)
- Under **Gates**, enter a matrix for 1-3 qubits, add a control to a gate or turn the current circuit into a gate. **Create** adds it to the palette. **Create and save...** also writes a gate file.
- Use **Manage gates** to inspect gates, save a custom gate to its own file or delete an unused gate.
- **File -> Open gate** loads gates into the palette. Gates made from circuits also open for editing. Circuit and gate files include the custom gates they use.

## IBM Quantum hardware

Open **Run on Real Quantum Devices > IBM Quantum...**.

1. Enter your API key, and optionally an instance, then click **Connect**. The key is kept in your OS credential store, never in files or logs. **Forget key** removes it.
2. Choose a device or **Least busy**, set **Shots** and click **Submit circuit**. Every wire is measured in the 0/1 basis.
3. Paste a job ID or use **List jobs**, then click **Open job** for its status and counts. **View circuit** shows the compiled circuit IBM ran.
4. **Export Python...**, or **Export Python (Qiskit Aer / IBM)...** in the menu, saves a script that runs on local Aer, or on IBM with `RUN_ON_HARDWARE = True`.

## Circuit debugger

Open **Debug > Start debugger** for a separate window with a selectable column timeline. It starts at the initial state using the editor's circuit and run settings and keeps the editor's current results and step intact. To step directly in the editor, check **Debug Mode** beside **Seed**, then click **Run**.

**Next** runs every gate in the next occupied column, in placement order, with the usual noise after each gate. Empty columns are skipped. **Back** reconstructs the previous column boundary using the same seed. Enter a seed before starting either debugger to repeat a noisy circuit, or leave it blank to draw and display one. [Gate-level inspection limitation](docs/known-issues.md#debugger-pauses-between-columns)

In the main window, **Measure** uses the selected wires and **Basis** at the current step. The results show the collapsed register and **Next** continues from it. Revisiting a step reproduces its measurements. Measuring at an earlier step replaces measurements from later steps.

The highlighted column, wire probabilities, results table and Bloch sphere follow the paused register. Each wire shows its reduced state above its probabilities: `|0>`, `|1>`, `|+>`, `|->`, **Pure** for another pure state, or **Mixed**. Open **Density matrix** to watch its entries change as you step. Both run modes show amplitudes and their phase in degrees for state vectors. The table uses computational basis labels for either measurement basis.

## Python API

The desktop app and the HTTP server use the same call. Basis labels put `q0` on the left.

```python
from quantum_simulator import Circuit, PlacedGate, run

# PlacedGate(column, gate ID, wires in gate order)
bell = Circuit(2, "00", (PlacedGate(0, "H", (0,)), PlacedGate(1, "CNOT", (0, 1))))
state = run(bell)
for outcome in state.outcomes():
    print(outcome.basis, outcome.amplitude, outcome.probability)
```

`run(circuit, settings)` also accepts `RunSettings(seed=..., p=..., density=..., basis=..., idle_noise=...)`. `seed` is a non-negative integer that fixes noise and measurement outcomes. `p` is the noise probability from 0 to 1. By default, `idle_noise=False` limits the noise to each gate's wires. With `density=True`, `run` returns a `DensityMatrixState`, which offers `probabilities`, `density_matrix()` for all or some qubits, and `fidelity()`. Either state measures in the +/- basis with `measure(basis="hadamard")`.

With either state representation, `state.measure(2, 0)` returns two bits ordered q2 then q0. `state.sample(2, 0)` preserves the state. Omitting wires selects all wires. Omitting `basis` uses `RunSettings.basis` (Z by default). `quantum_simulator.fidelity(first, second)` accepts any pair of equal-width simulated states.

`state.bloch_vector(0)` returns the X, Y and Z expectation values of the reduced state on q0. Pure states have vector length 1, and mixed states have length less than 1.

Pass `MatrixGate`, `ControlledGate` or `CircuitGate` objects to `Circuit` through its `definitions` argument.

`RX`, `RY` and `RZ` take an angle in radians after the wires, such as `PlacedGate(0, "RX", (0,), pi / 2)`. `GateOperation` takes one the same way, and `ControlledGate("CRX", "RX", 2, pi / 2)` fixes the angle of a controlled rotation.

## HTTP server

```sh
uv run --locked python -m quantum_simulator.server --port 8000
```

POST a circuit document to `/simulate` with a `Content-Length` header. The server accepts JSON bodies up to 1 MiB and returns HTTP 413 for larger requests. The optional `settings` object takes `seed`, `p`, `density`, `basis` and `idle_noise`, as in the Python API.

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

List custom gates in `definitions`. Matrix entries use `[real, imaginary]`. Gates from circuits use `"kind": "circuit_gate"` and list their operations in order, e.g. `{"gate": "H", "wires": [0]}` for H on the first local wire. A rotation placement or operation adds its angle in radians, e.g. `{"gate": "RX", "wires": [0], "angle": 1.5707963267948966}`. A controlled gate built on a rotation stores `"angle"` beside `"base"`.

The response lists every basis state with its amplitude as `[real, imaginary]` and its probability. With `"density": true`, it has `"kind": "density"`, lists each basis state with its probability only, and adds the `matrix` as rows of `[real, imaginary]` entries. An invalid circuit, or one too large for the chosen simulation, returns status 400 with an `error` message. The server listens on `127.0.0.1` and allows requests from any browser origin.

To measure a result, POST `{"state": RESULT, "wires": [1, 0], "basis": "hadamard", "seed": 7}` to `/measure`, substituting the complete `/simulate` response for `RESULT`. The response contains `outcome` and `state`. Send that `state` in a subsequent request to measure the collapsed register. Wires, basis and seed are optional. Their defaults are all wires, the state's configured basis and a fresh random generator.

## Tests

From the repository root, run the checklist runner:

```sh
uv run --locked python -X utf8 tests/run_tests.py
```

The terminal checklist and [test report](tests/test_results.md) group results by suite and then by file. The report links to each test, shows the circuits of quantum tests that use `CircuitTestCase`, and includes tracebacks for failures.

| Suite | What it checks | Run separately |
|---|---|---|
| [Quantum tests](tests/quantum/) | Gates, circuit equivalences, states and measurement | `uv run --locked python -m unittest discover -s tests/quantum -t tests -v` |
| [Application tests](tests/application/) | Validation, file handling, editor, HTTP API and GUI | `uv run --locked python -m unittest discover -s tests/application -v` |
| [Backend tests](tests/backends/) | Local runs, Python exports and backend agreement | `uv run --locked python -m unittest discover -s tests/backends -t tests -v` |

To run all suites directly with unittest, use `uv run --locked python -m unittest discover -s tests -v`.

## Project layout

- `src/quantum_simulator/quantum/` - state vectors, density matrices, gate matrices, measurement, noise and fidelity
- `src/quantum_simulator/circuits/` - circuit layout, custom gate definitions and gate lookup
- `src/quantum_simulator/simulation/` - run settings, gate execution order, when to apply noise, and what each simulator supports
- `src/quantum_simulator/integrations/` - OpenQASM import/export and matrix decomposition
- `src/quantum_simulator/integrations/adapters/` - SDK execution and Python export
- `src/quantum_simulator/integrations/hardware/` - hardware providers: IBM Quantum accounts, devices and jobs
- `src/quantum_simulator/serialization/` - JSON documents and file reads and writes for circuits, gates and results
- `src/quantum_simulator/application/` - editor state, run history and backend comparison
- `src/quantum_simulator/gui/` - Qt widgets, event handling and display labels
- `src/quantum_simulator/server.py` - HTTP server
- `src/quantum_simulator/resources/` - example circuits and images
- `tests/` - [test suites and runner](#tests)
- `data/circuits/` - locally saved circuits
- `data/gates/` - saved gates
- `data/hardware/` - IBM Python exports
- `pyproject.toml` - package configuration and dependency declarations

The runner takes a circuit and settings and applies operations to a quantum state.
The desktop app uses the editor session to track runs and measurements.
The HTTP server calls the runner and converts results through `serialization/`.
Numeric constructors such as `DensityMatrixState.from_matrix()` validate quantum data.
The result document decoder handles JSON fields and complex-number encoding.

## Python tooling (TBD)

We use `uv` so the team can set up the pinned Python version and locked dependencies with `uv sync --locked`.
