# Changelog

## 2026-12-08

- Density matrix viewer: tick qubits to show their reduced matrix; shows purity Tr(rho^2).
- Purity in wire tooltips, tomography and decoherence results.
- Three-qubit bit-flip and phase-flip codes (library only).
- Circuit and results sit side by side; the result message sits under Measure all. Outcome columns: State, Amplitude, Prob, Phase.
- Export CSV... saves the shown outcomes.
- Noise channels (bit-phase flip, depolarizing, amplitude and phase damping) for density matrices, with per-wire, gate and column rules.
- Superposition start states, tomography and T1/T2 decoherence tool.
- Tomography... compares the rebuilt state with the exact one, with entropies and a shot sweep.
- Fix phase damping's second Kraus operator.
- Generate native Deutsch–Jozsa, Bernstein–Vazirani, Grover and teleportation circuits from the Algorithms menu.
- Test report shows circuit images for the quantum circuit tests.
- build the Amazon Braket Algorithm Library
- Add Logging
- Run circuits on Amazon Braket devices
- Add AI Local assistant with a local Ollama model.

## 2026-12-07

- Code and comments improvements

## 2026-12-07

- Run circuits on IBM quantum devices and reopen jobs by ID.
- Add Qiskit Aer, with noise.
- Compare backends includes Aer's noisy density matrix.
- Python exports run the circuit and print its state. Qiskit, Cirq, PennyLane and Q# take editable start bits.

## 2026-12-07

- Import OpenQASM 3 and export Python for all six simulators.
- Add local TKET, Cirq, Q#, PennyLane and Braket runs.
- Compare backend results against QuikQuak in the app and test suite.
- Set a seed for shot plots.

## 2026-12-06

- Qiskit run performance improvements, and add more info for the run
- Make limitations configurable for the simulator, add a config.py and config quikquak.toml

## 2026-12-06

- Fix Qiskit run on thread
- Run controlled gates wider than 10 wires on Qiskit without building their full matrix, possible out of memory from that many controlls
- Reject noise and density settings when the Qiskit runner is called directly

## 2026-12-06

- Add a Simulator selector to run circuits with multiple backends (QuikQuak, Qiksit, to add more)

## 2026-12-06

- Add Rx Ry and Rz gates

## 2026-12-06

- Build OpenQASM 3 export

## 2026-12-06

- Add column stepping in the editor through debug toggle
- Add a separate debugger window, plus bloch sphere representation - not finished, still WIP
- Add +/- states to circuit and phase in the joint 0/1 basis table

## 2026-12-05

- Add name and logo
- Improve GUI readability for qubits, results, columns

## 2026-12-05

- Restructure code into nested folders

## 2026-12-05

- GUI improvements for displaying states

## 2026-12-05

- Measure selected wires by clicking their names on the circuit
- Partial measurement for state vectors
- `POST /measure` endpoint
- Per-wire 0/1 probabilities
- Density matrix viewer
- Compare states dialog for fidelity between current, previous and imported results
- Noise flips marked on the circuit and counted in Results
- Option to turn off noise on idle qubits
- Seed box to repeat runs; random noisy runs show their seed
- Fixed: run basis ignored when measuring, noise p rounded to 0, writable density matrix, unphysical fidelity targets accepted
- Fixed: noise marks in shared columns, queued stale comparisons, +/- partial outcomes shown as 0/1

## 2026-12-05

- Density matrix simulation, +/- basis measurement, bit/phase-flip noise, fidelity

## 2026-11-28

- Circuit saving, custom gates, gates from circuits, Save As, test report

## 2026-11-27

- Named and controlled gates, GUI/backend split, HTTP server, test workflow

## 2026-11-25

- First simulator with Qt GUI
