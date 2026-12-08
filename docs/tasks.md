# Assignment

## AI use

You may use AI to develop the simulator if you understand the code. The team must create the presentation without AI (p. 4).

## Simulator conventions

The register starts in `|00...0>`. Basis labels put `q0` on the left. Gate calls list wires in matrix order. Controlled gates such as CNOT, CH and CY take the control first, CNOT10 takes it second, and Toffoli takes both controls before the target.

The simulator returns fixed-width basis labels from `sample()` and `measure()`. Sampling preserves the state. Measurement projects the measured wires onto the outcome and leaves the other wires in their conditional state. `outcomes()` supplies basis labels, complex amplitudes, and probabilities for display.

Measurement uses the computational (0/1) or Hadamard (+/-) basis.


Noise with probability `p`: after each placed gate, each wire the gate acts on gets a bit flip (X) and then a phase flip (Z), each with probability `p`.
Enable `idle_noise` to apply the flips to every qubit.
A gate from a circuit or a controlled gate counts once.
A state-vector run draws one random outcome of the noise from its seed.
A density-matrix run gives the exact average, which many state-vector runs approach.

Noise channels run only in QuikQuak, as density matrices. After each gate, each channel matching the gate's ID and column acts on the gate's wires, or on every wire with `idle_noise`, limited to its own wire if it has one. Channels run in their listed order, after the flips.
A wire can start in `alpha|0> + beta|1>` instead of its bit. Other simulators prepare it with a matrix gate, so Q# cannot run it. Run all basis inputs is disabled while a wire is superposed.

## TLDR

* PPT, prezentare feature map , 
* ⁠how much is covered , 
* ⁠the code / GitHub , 
* ⁠tine o ora , 
* ⁠trb sa vorbească toti , 
* ⁠se face live presentation , 
* ⁠întrebări din sală , 
* ⁠cele mai mare challenge uri , 
* ⁠ce a făcut fiecare membru , 
* ⁠aceasta arhiva trb trimisă înainte sau in ziua prezentării


## Assignment Tasks

[Assignment PDF](assignment/IQC_QuantumSimulatorTasks.pdf)

✅ Complete · ⚪ To do

### A. Minimal implementation (mandatory)

- ✅ Support for N-qubit states · `QuantumState` in [state.py](../src/quantum_simulator/quantum/state.py) · [register tests](../tests/quantum/test_state.py)
- ✅ Support for state initialization (by attributing a 0/1 value to each qubit) · `QuantumState.initialize()` in [state.py](../src/quantum_simulator/quantum/state.py) · [initialization test](../tests/test_results.md#test_initialization_bit_order)
- ✅ Single-qubit gates implementation: H, X, S · `_SINGLE_QUBIT_GATES` in [gates.py](../src/quantum_simulator/quantum/gates.py) · [gate matrices](../tests/quantum/test_gates.py)
- ✅ Multi-qubit gates implementation: CNOT, CH, SWAP, TOFFOLI · `_MULTI_QUBIT_GATES` and `_CONTROLLED_GATES` in [gates.py](../src/quantum_simulator/quantum/gates.py) · [controlled gates and SWAP](../tests/quantum/test_gates.py)
- ✅ State amplitudes calculation and display · `QuantumState.apply_gate()` in [state.py](../src/quantum_simulator/quantum/state.py) and `SimulatorWindow._display_results()` in [window.py](../src/quantum_simulator/gui/window.py) · [amplitude tests](../tests/quantum/test_circuit_results.py)
- ✅ Measurement · `QuantumState.sample()` and `QuantumState.measure()` in [state.py](../src/quantum_simulator/quantum/state.py) · [measurement tests](../tests/quantum/test_measurement.py)

### B. Minor tasks (0.5p)

- ✅ Add the following gates: Y, Z, T, CY, CZ, CT, CS · `_SINGLE_QUBIT_GATES` and `_CONTROLLED_GATES` in [gates.py](../src/quantum_simulator/quantum/gates.py) · [gate matrices](../tests/quantum/test_gates.py), [unitarity](../tests/quantum/test_gate_properties.py), [gate equivalences](../tests/quantum/test_circuit_equivalences.py)
- ✅ Support for user-defined gates given in matrix form · `MatrixGate` and `GateLibrary` in [gate_library.py](../src/quantum_simulator/circuits/gate_library.py), dialog in [gate_dialogs.py](../src/quantum_simulator/gui/gate_dialogs.py) · [matrix entry and validation tests](../tests/application/test_gate_library.py), [invalid inputs](../tests/application/test_validation.py)
- ✅ Support for user-defined gates given as series of other defined gates · `CircuitGate` in [gate_library.py](../src/quantum_simulator/circuits/gate_library.py) · [composite gate tests](../tests/quantum/test_circuit_gates.py)
- ✅ Support for Controlled-U gate (where U is any already defined gate) · `ControlledGate` in [gate_library.py](../src/quantum_simulator/circuits/gate_library.py) · [controlled gate tests](../tests/quantum/test_circuit_gates.py)
- ✅ Support for user-defined gates export and import · [gate_file.py](../src/quantum_simulator/serialization/gate_file.py) · [file round trips](../tests/application/test_circuit_files.py), [gate-file workflows](../tests/application/window/test_custom_gates.py)
- ✅ Allow controlled gates to have the control and the target on any of the N qubit (not necessarily adjacent) · `QuantumState.apply_gate()` in [state.py](../src/quantum_simulator/quantum/state.py) · [wire order](../tests/test_results.md#test_wire_order), [controlled Y](../tests/test_results.md#test_controlled_gate_matches_kronecker_product)
- ✅ Allow measurement to be applied to any of the N qubits (not necessarily on the entire state) · `measure(*qubits)` in [state.py](../src/quantum_simulator/quantum/state.py) and [density_state.py](../src/quantum_simulator/quantum/density_state.py), wire labels in [circuit_view.py](../src/quantum_simulator/gui/circuit_view.py), `POST /measure` in [server.py](../src/quantum_simulator/server.py) · [partial measurement](../tests/quantum/test_measurement.py), [wire selection](../tests/test_results.md#test_measure_one_bell_wire_chosen_on_the_circuit), [HTTP measurement](../tests/test_results.md#test_measure_returned_state_twice)
- ✅ Support for circuit export and import · [circuit_file.py](../src/quantum_simulator/serialization/circuit_file.py) · [circuit-file tests](../tests/application/test_circuit_files.py)
- ✅ Support for computing the density matrix of a given state · `DensityMatrixState` in [density_state.py](../src/quantum_simulator/quantum/density_state.py), `RunSettings.density` in [settings.py](../src/quantum_simulator/simulation/settings.py), `MatrixViewer` in [result_tools.py](../src/quantum_simulator/gui/result_tools.py) · [density matrix tests](../tests/quantum/test_density_state.py), [reduced states](../tests/quantum/test_bloch.py)
- ✅ Add ability to measure in +/- basis · `measure(basis="hadamard")` in [state.py](../src/quantum_simulator/quantum/state.py) and [density_state.py](../src/quantum_simulator/quantum/density_state.py), Measure basis in [window.py](../src/quantum_simulator/gui/window.py) · [basis and collapse tests](../tests/quantum/test_measurement.py)
- ✅ Add ability to simulate quantum noise: random bit-flip (X gate) and random phase-flip (Z gate) for each qubit after each gate applied, with probability p (configurable) · `apply_flip_noise()` in [state.py](../src/quantum_simulator/quantum/state.py) and [density_state.py](../src/quantum_simulator/quantum/density_state.py), `apply_gates()` in [runner.py](../src/quantum_simulator/simulation/runner.py), Noise p in [window.py](../src/quantum_simulator/gui/window.py) · [flip noise tests](../tests/quantum/test_noise.py), [Aer noise agreement](../tests/backends/test_aer.py)
- ✅ Add ability to compute the quantum fidelity between two states · `fidelity()` in [fidelity.py](../src/quantum_simulator/quantum/fidelity.py), `CompareStatesDialog` in [result_tools.py](../src/quantum_simulator/gui/result_tools.py) · [pure and mixed fidelity](../tests/test_results.md#test_fidelity), [mixed-state fidelity](../tests/test_results.md#test_fidelity_of_noncommuting_mixed_states), [comparison dialog](../tests/test_results.md#test_compare_with_imported_circuits), [measurement and comparison workflows](../tests/application/window/test_results.py)

#### Check your own code with the following:

- ✅ H followed by H should restore the state · [`test_hadamard_twice`](../tests/test_results.md#test_hadamard_twice) in [test_circuit_equivalences.py](../tests/quantum/test_circuit_equivalences.py)
- ✅ A phase-sensitive circuit should give the expected result · [`test_results_for_four_qubit_circuit`](../tests/test_results.md#test_results_for_four_qubit_circuit) in [test_circuit_results.py](../tests/quantum/test_circuit_results.py)
- ✅ Bell-state preparation should give the correct joint probabilities · [`test_results_for_bell_state`](../tests/test_results.md#test_results_for_bell_state) in [test_circuit_results.py](../tests/quantum/test_circuit_results.py)
- ✅ Reversing a CNOT’s control and target should change the appropriate inputs · [`test_2_qubit_cnot`](../tests/test_results.md#test_2_qubit_cnot) and [`test_2_qubit_cnot10`](../tests/test_results.md#test_2_qubit_cnot10) in [test_gates.py](../tests/quantum/test_gates.py)
- ✅ Non-adjacent operations should act on the intended wires · [`test_wire_order`](../tests/test_results.md#test_wire_order) in [test_gates.py](../tests/quantum/test_gates.py)
- ✅ Repeated measurements one after another in the same basis should return the same outcome · [`test_repeated_measurement_in_the_same_basis`](../tests/test_results.md#test_repeated_measurement_in_the_same_basis) in [test_measurement.py](../tests/quantum/test_measurement.py)
- ✅ Measuring one qubit of a Bell pair should produce the correct conditional state · [`test_measuring_one_qubit_of_a_bell_pair`](../tests/test_results.md#test_measuring_one_qubit_of_a_bell_pair) in [test_density_state.py](../tests/quantum/test_density_state.py) and [state-vector collapse](../tests/test_results.md#test_selected_bell_wires_and_spectator)
- ✅ A saved and reloaded circuit should behave identically · [`test_saved_circuit_reopens_unchanged`](../tests/test_results.md#test_saved_circuit_reopens_unchanged) in [test_circuit_files.py](../tests/application/test_circuit_files.py)
- ✅ A state and its globally phase-shifted version should have fidelity one · [`test_fidelity`](../tests/test_results.md#test_fidelity) in [test_density_state.py](../tests/quantum/test_density_state.py)

### C. Major tasks (2p) – pick at least 4 major tasks

#### 1. Interactive circuit GUI and debugger

- ✅ Package the simulator as a desktop or web application with a graphical user interface · [Python desktop app](../README.md#desktop-app) · [desktop entry point](../src/quantum_simulator/__main__.py), [desktop workflows](../tests/application/window/test_window.py)
- ✅ Allow the user to create and edit circuits, configure operations and run simulations using buttons and drag-and-drop interactions · [drag-and-drop Bell circuit test](../tests/test_results.md#test_drag_bell_pair_after_removing_a_gate) · [EditorSession](../src/quantum_simulator/application/editor.py), [CircuitView](../src/quantum_simulator/gui/circuit_view.py), [editing workflows](../tests/application/window/test_editing.py), [editor state](../tests/application/test_editor.py), [custom gates](../tests/application/window/test_custom_gates.py)
- ✅ Represent circuits, state amplitudes, qubit states and measurement results visually · [OutcomesTable](../src/quantum_simulator/gui/outcomes_table.py), [wire results](../src/quantum_simulator/gui/circuit_view.py), [BlochSphere](../src/quantum_simulator/gui/bloch_sphere.py), [canvas tests](../tests/application/test_circuit_view.py), [measurement labels](../tests/application/test_result_labels.py), [results workflows](../tests/application/window/test_results.py)
- ✅ Implement a circuit debugger that allows the user to step through operations and inspect intermediate states · [debug mode](../README.md#circuit-debugger) · [DebugSession](../src/quantum_simulator/application/debugger.py), [DebugDialog](../src/quantum_simulator/gui/debug_dialog.py), [debugger workflows](../tests/application/window/test_debugger.py)
- ⚪ Allow the debugger to record measurement outcomes, reproduce runs and evaluate user-defined assertions · Measurement replay is implemented in [DebugSession](../src/quantum_simulator/application/debugger.py) and checked by [paused measurement replay](../tests/test_results.md#test_measure_paused_editor_state). User-defined assertions are pending.

#### 2. Integrations

- ✅ Implement circuit export to at least three of the following: Qiskit, TKET, Cirq, Q#, PyQuil · [script test](../tests/test_results.md#test_scripts_build_each_circuit) · [script generation](../src/quantum_simulator/integrations/adapters/python_source.py), [SDK export tests](../tests/backends/test_python_export.py)
- ✅ Allow circuits to be executed using each of the integrated tools and display the returned results · [agreement test](../tests/test_results.md#test_named_circuits_match) · [run_on](../src/quantum_simulator/simulation/simulators.py), [compare_backends](../src/quantum_simulator/application/backend_comparison.py), [SDK agreement](../tests/backends/test_simulator_agreement.py), [comparison results](../tests/backends/test_backend_comparison.py), [backend workflows](../tests/application/window/test_backends.py), [SDK adapters](../src/quantum_simulator/integrations/adapters/)
- ✅ Add support for configuring the API keys and connection settings required to access IBM quantum hardware · `IbmAccount` and `remember_account()` in [ibm.py](../src/quantum_simulator/integrations/hardware/ibm.py), account fields in [ibm_dialog.py](../src/quantum_simulator/gui/ibm_dialog.py), [Run on Real Quantum Devices > IBM Quantum](../README.md#ibm-quantum-hardware) · [credential-store test](../tests/test_results.md#test_api_key_stays_in_the_credential_store)
- ✅ Allow the user to select an available IBM quantum device, submit a circuit for execution and retrieve its results · `IbmConnection` in [ibm.py](../src/quantum_simulator/integrations/hardware/ibm.py), [mock workflow test](../tests/application/window/test_ibm.py)

OpenQASM: https://arxiv.org/abs/1707.03429

OpenQASM 3: https://arxiv.org/abs/2104.14722

#### 6. Quantum noise and error correction

- ✅ Add the ability to simulate bit-flip, phase-flip, depolarizing and amplitude-damping noise with configurable probabilities · Kraus channels in [density_state.py](../src/quantum_simulator/quantum/density_state.py), [channels.py](../src/quantum_simulator/quantum/channels.py), Noise channels... in [channel_dialog.py](../src/quantum_simulator/gui/channel_dialog.py) · [channel tests](../tests/quantum/test_channels.py)
- ✅ Allow noise to be assigned to specific qubits and gates, with a clearly defined rule for when it is applied · [rule](#simulator-conventions), `ChannelNoise` and `apply_channels()` in [channels.py](../src/quantum_simulator/quantum/channels.py) · [matching gates test](../tests/test_results.md#test_channel_runs_only_after_matching_gates)
- ✅ Simulate noisy evolution using density matrices or repeated stochastic trajectories, and collect averaged output statistics · channels on density matrices and flip-noise trajectories in [shots.py](../src/quantum_simulator/simulation/shots.py) · [GUI workflow](../tests/test_results.md#test_superposed_bell_pair_with_amplitude_damping), [trajectory test](../tests/test_results.md#test_trajectories_draw_fresh_noise_and_replay_by_seed)
- ⚪ Implement the three-qubit bit-flip and phase-flip correction codes, including encoding, syndrome extraction, correction and decoding
- ⚪ Compare protected and unprotected circuits at different noise levels, using arbitrary input states, and demonstrate which errors each code can and cannot correct

#### 7. Quantum algorithms and oracle construction

- ✅ Implement configurable circuit generators for the Deutsch–Jozsa, Bernstein–Vazirani and Grover algorithms · `deutsch_jozsa()`, `bernstein_vazirani()` and `grover()` in [basic.py](../src/quantum_simulator/algorithms/basic.py), Algorithms menu in [window.py](../src/quantum_simulator/gui/window.py) · [generator tests](../tests/quantum/algorithms/test_algorithms_generators.py)
- ✅ Allow the user to define Boolean functions through truth tables or Boolean expressions, and generate the corresponding reversible or phase oracles · `deutsch_jozsa()` builds a reversible oracle from an ordered truth table and `_append_phase_oracle()` builds Grover's phase oracle, both in [basic.py](../src/quantum_simulator/algorithms/basic.py) · [truth table test](../tests/test_results.md#test_deutsch_jozsa_truth_tables)
- ✅ Allow algorithm parameters to be configured, including register size, hidden strings, marked states and the number of Grover iterations · `_create_*_circuit()` in [window.py](../src/quantum_simulator/gui/window.py), register size taken from the input length · [Grover iterations](../tests/test_results.md#test_grover_amplification), [invalid parameters](../tests/test_results.md#test_invalid_algorithm_parameters), [menu workflows](../tests/application/window/test_algorithms.py)
- ⚪ Display the generated circuits, number of oracle calls and probabilities of obtaining the expected results · `GeneratedAlgorithm` in [basic.py](../src/quantum_simulator/algorithms/basic.py) and `_generate_algorithm()` in [window.py](../src/quantum_simulator/gui/window.py) show the circuit, query count and ideal prediction. Run shows joint probabilities. A combined simulated success probability for the expected outcomes is pending. · [balanced run](../tests/test_results.md#test_balanced_circuit_run_and_unsaved_prompt)
- ✅ Provide experiments with different inputs and parameters, comparing the simulated results with theoretical predictions and demonstrating cases where an algorithm’s assumptions are not satisfied · [experiments](../README.md#algorithm-experiments) · [generator tests](../tests/quantum/algorithms/test_algorithms_generators.py), [table outside the promise](../tests/test_results.md#test_deutsch_jozsa_truth_tables), [teleportation inputs](../tests/test_results.md#test_teleportation_moves_the_input_state_to_q2)
