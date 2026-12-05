# Test results

**✅ Passed** - 132 tests run

132 passed, 0 failed

## Quantum tests

### Gate properties

- <a id="test_all_builtin_gates_are_unitary"></a>✅ **[Every built-in gate is unitary.](quantum/test_gate_properties.py#L14)**
  - ✅ [`(gate='X')`](quantum/test_gate_properties.py#L14)
  - ✅ [`(gate='Y')`](quantum/test_gate_properties.py#L14)
  - ✅ [`(gate='Z')`](quantum/test_gate_properties.py#L14)
  - ✅ [`(gate='H')`](quantum/test_gate_properties.py#L14)
  - ✅ [`(gate='S')`](quantum/test_gate_properties.py#L14)
  - ✅ [`(gate='T')`](quantum/test_gate_properties.py#L14)
  - ✅ [`(gate='CNOT10')`](quantum/test_gate_properties.py#L14)
  - ✅ [`(gate='SWAP')`](quantum/test_gate_properties.py#L14)
  - ✅ [`(gate='CNOT')`](quantum/test_gate_properties.py#L14)
  - ✅ [`(gate='CH')`](quantum/test_gate_properties.py#L14)
  - ✅ [`(gate='CY')`](quantum/test_gate_properties.py#L14)
  - ✅ [`(gate='CZ')`](quantum/test_gate_properties.py#L14)
  - ✅ [`(gate='CS')`](quantum/test_gate_properties.py#L14)
  - ✅ [`(gate='CT')`](quantum/test_gate_properties.py#L14)
  - ✅ [`(gate='TOFFOLI')`](quantum/test_gate_properties.py#L14)
- <a id="test_builtin_gate_hermiticity"></a>✅ **[All built-in gates except S, T, CS and CT are Hermitian.](quantum/test_gate_properties.py#L23)**
  - ✅ [`(gate='H')`](quantum/test_gate_properties.py#L23)
  - ✅ [`(gate='X')`](quantum/test_gate_properties.py#L23)
  - ✅ [`(gate='Y')`](quantum/test_gate_properties.py#L23)
  - ✅ [`(gate='Z')`](quantum/test_gate_properties.py#L23)
  - ✅ [`(gate='CNOT')`](quantum/test_gate_properties.py#L23)
  - ✅ [`(gate='CNOT10')`](quantum/test_gate_properties.py#L23)
  - ✅ [`(gate='CH')`](quantum/test_gate_properties.py#L23)
  - ✅ [`(gate='CY')`](quantum/test_gate_properties.py#L23)
  - ✅ [`(gate='CZ')`](quantum/test_gate_properties.py#L23)
  - ✅ [`(gate='SWAP')`](quantum/test_gate_properties.py#L23)
  - ✅ [`(gate='TOFFOLI')`](quantum/test_gate_properties.py#L23)
  - ✅ [`(gate='S')`](quantum/test_gate_properties.py#L23)
  - ✅ [`(gate='T')`](quantum/test_gate_properties.py#L23)
  - ✅ [`(gate='CS')`](quantum/test_gate_properties.py#L23)
  - ✅ [`(gate='CT')`](quantum/test_gate_properties.py#L23)

### Gates

- <a id="test_1_qubit_h"></a>✅ **[H gate.](quantum/test_gates.py#L30)**
  - ✅ [`(input='0')`](quantum/test_gates.py#L30)
  - ✅ [`(input='1')`](quantum/test_gates.py#L30)
- <a id="test_1_qubit_s"></a>✅ **[S gate.](quantum/test_gates.py#L38)**
  - ✅ [`(input='0')`](quantum/test_gates.py#L38)
  - ✅ [`(input='1')`](quantum/test_gates.py#L38)
- <a id="test_1_qubit_t"></a>✅ **[T gate.](quantum/test_gates.py#L45)**
  - ✅ [`(input='0')`](quantum/test_gates.py#L45)
  - ✅ [`(input='1')`](quantum/test_gates.py#L45)
- <a id="test_1_qubit_x"></a>✅ **[X gate.](quantum/test_gates.py#L52)**
  - ✅ [`(input='0')`](quantum/test_gates.py#L52)
  - ✅ [`(input='1')`](quantum/test_gates.py#L52)
- <a id="test_1_qubit_x_and_y_on_superposition"></a>✅ **[X and Y on a superposition.](quantum/test_gates.py#L73)**
  - ✅ [`(gate='X')`](quantum/test_gates.py#L73)
  - ✅ [`(gate='Y')`](quantum/test_gates.py#L73)
- <a id="test_1_qubit_y"></a>✅ **[Y gate.](quantum/test_gates.py#L59)**
  - ✅ [`(input='0')`](quantum/test_gates.py#L59)
  - ✅ [`(input='1')`](quantum/test_gates.py#L59)
- <a id="test_1_qubit_z"></a>✅ **[Z gate.](quantum/test_gates.py#L66)**
  - ✅ [`(input='0')`](quantum/test_gates.py#L66)
  - ✅ [`(input='1')`](quantum/test_gates.py#L66)
- <a id="test_2_qubit_ch"></a>✅ **[Controlled-H gate.](quantum/test_gates.py#L87)**
  - ✅ [`(input='00')`](quantum/test_gates.py#L87)
  - ✅ [`(input='01')`](quantum/test_gates.py#L87)
  - ✅ [`(input='10')`](quantum/test_gates.py#L87)
  - ✅ [`(input='11')`](quantum/test_gates.py#L87)
- <a id="test_2_qubit_cnot"></a>✅ TO CHECK YOUR OWN CODE: **[CNOT truth table.](quantum/test_gates.py#L149)**
  - ✅ [`(input='00')`](quantum/test_gates.py#L149)
  - ✅ [`(input='01')`](quantum/test_gates.py#L149)
  - ✅ [`(input='10')`](quantum/test_gates.py#L149)
  - ✅ [`(input='11')`](quantum/test_gates.py#L149)
- <a id="test_2_qubit_cnot10"></a>✅ TO CHECK YOUR OWN CODE: **[Reverse CNOT truth table.](quantum/test_gates.py#L153)**
  - ✅ [`(input='00')`](quantum/test_gates.py#L153)
  - ✅ [`(input='01')`](quantum/test_gates.py#L153)
  - ✅ [`(input='10')`](quantum/test_gates.py#L153)
  - ✅ [`(input='11')`](quantum/test_gates.py#L153)
- <a id="test_2_qubit_controlled_gates_on_superposed_control"></a>✅ **[With the control in |+> and the target in |1>, only the control-1 branch changes.](quantum/test_gates.py#L133)**
  - ✅ [`(gate='CY')`](quantum/test_gates.py#L133)
  - ✅ [`(gate='CZ')`](quantum/test_gates.py#L133)
  - ✅ [`(gate='CS')`](quantum/test_gates.py#L133)
  - ✅ [`(gate='CT')`](quantum/test_gates.py#L133)
- <a id="test_2_qubit_cs"></a>✅ **[CS multiplies the amplitude of 11 by i.](quantum/test_gates.py#L115)**
  - ✅ [`(input='00')`](quantum/test_gates.py#L115)
  - ✅ [`(input='01')`](quantum/test_gates.py#L115)
  - ✅ [`(input='10')`](quantum/test_gates.py#L115)
  - ✅ [`(input='11')`](quantum/test_gates.py#L115)
- <a id="test_2_qubit_ct"></a>✅ **[CT multiplies the amplitude of 11 by e^(i*pi/4).](quantum/test_gates.py#L124)**
  - ✅ [`(input='00')`](quantum/test_gates.py#L124)
  - ✅ [`(input='01')`](quantum/test_gates.py#L124)
  - ✅ [`(input='10')`](quantum/test_gates.py#L124)
  - ✅ [`(input='11')`](quantum/test_gates.py#L124)
- <a id="test_2_qubit_cy"></a>✅ **[CY applies Y to the target only when the control is 1.](quantum/test_gates.py#L97)**
  - ✅ [`(input='00')`](quantum/test_gates.py#L97)
  - ✅ [`(input='01')`](quantum/test_gates.py#L97)
  - ✅ [`(input='10')`](quantum/test_gates.py#L97)
  - ✅ [`(input='11')`](quantum/test_gates.py#L97)
- <a id="test_2_qubit_cz"></a>✅ **[CZ negates the amplitude of 11 and leaves the other inputs unchanged.](quantum/test_gates.py#L106)**
  - ✅ [`(input='00')`](quantum/test_gates.py#L106)
  - ✅ [`(input='01')`](quantum/test_gates.py#L106)
  - ✅ [`(input='10')`](quantum/test_gates.py#L106)
  - ✅ [`(input='11')`](quantum/test_gates.py#L106)
- <a id="test_2_qubit_swap"></a>✅ **[SWAP truth table.](quantum/test_gates.py#L157)**
  - ✅ [`(input='00')`](quantum/test_gates.py#L157)
  - ✅ [`(input='01')`](quantum/test_gates.py#L157)
  - ✅ [`(input='10')`](quantum/test_gates.py#L157)
  - ✅ [`(input='11')`](quantum/test_gates.py#L157)
- <a id="test_3_qubit_toffoli"></a>✅ **[Toffoli truth table.](quantum/test_gates.py#L161)**
  - ✅ [`(input='000')`](quantum/test_gates.py#L161)
  - ✅ [`(input='001')`](quantum/test_gates.py#L161)
  - ✅ [`(input='010')`](quantum/test_gates.py#L161)
  - ✅ [`(input='011')`](quantum/test_gates.py#L161)
  - ✅ [`(input='100')`](quantum/test_gates.py#L161)
  - ✅ [`(input='101')`](quantum/test_gates.py#L161)
  - ✅ [`(input='110')`](quantum/test_gates.py#L161)
  - ✅ [`(input='111')`](quantum/test_gates.py#L161)
- <a id="test_control_wires"></a>✅ **[X with control wires, as a tuple or a NumPy array, flips the target only when every control is 1.](quantum/test_gates.py#L165)**
  - ✅ [`(controls=(0,), input='000')`](quantum/test_gates.py#L165)
  - ✅ [`(controls=array([0]), input='000')`](quantum/test_gates.py#L165)
  - ✅ [`(controls=array([0]), input='100')`](quantum/test_gates.py#L165)
  - ✅ [`(controls=array([2, 0]), input='100')`](quantum/test_gates.py#L165)
  - ✅ [`(controls=array([2, 0]), input='101')`](quantum/test_gates.py#L165)
- <a id="test_wire_order"></a>✅ TO CHECK YOUR OWN CODE: **[Reversed and nonadjacent wires.](quantum/test_gates.py#L184)**
  - ✅ [`(gate='CNOT', wires=(3, 0), input='0001')`](quantum/test_gates.py#L184)
  - ✅ [`(gate='CNOT', wires=(3, 0), input='1000')`](quantum/test_gates.py#L184)
  - ✅ [`(gate='CNOT10', wires=(0, 2), input='0010')`](quantum/test_gates.py#L184)
  - ✅ [`(gate='SWAP', wires=(2, 0), input='0011')`](quantum/test_gates.py#L184)
  - ✅ [`(gate='TOFFOLI', wires=(3, 0, 2), input='1101')`](quantum/test_gates.py#L184)
  - ✅ [`(gate='TOFFOLI', wires=(3, 0, 2), input='1100')`](quantum/test_gates.py#L184)
  - ✅ [`(gate='TOFFOLI', wires=(3, 0, 2), input='0101')`](quantum/test_gates.py#L184)

### Circuit equivalences

- <a id="test_controlled_phase_gate_powers"></a>✅ **[CT twice gives CS and CS twice gives CZ on reversed, nonadjacent wires.](quantum/test_circuit_equivalences.py#L32)**
  - ✅ [`(gate='CT')`](quantum/test_circuit_equivalences.py#L32)
  - ✅ [`(gate='CS')`](quantum/test_circuit_equivalences.py#L32)
- <a id="test_disjoint_gates_commute"></a>✅ **[Gates on disjoint wires commute.](quantum/test_circuit_equivalences.py#L62)**
- <a id="test_hadamard_conjugation"></a>✅ **[H, X, H gives Z.](quantum/test_circuit_equivalences.py#L38)**
- <a id="test_hadamard_twice"></a>✅ TO CHECK YOUR OWN CODE: **[Two Hadamards restore the state.](quantum/test_circuit_equivalences.py#L42)**
- <a id="test_phase_gate_powers"></a>✅ **[T squared gives S and S squared gives Z.](quantum/test_circuit_equivalences.py#L26)**
  - ✅ [`(gate='T')`](quantum/test_circuit_equivalences.py#L26)
  - ✅ [`(gate='S')`](quantum/test_circuit_equivalences.py#L26)
- <a id="test_reverse_cnot"></a>✅ **[Reverse CNOT matches CNOT with swapped wires.](quantum/test_circuit_equivalences.py#L53)**
- <a id="test_swap_decomposition"></a>✅ **[Three alternating CNOTs implement SWAP.](quantum/test_circuit_equivalences.py#L57)**

### Circuit results

- <a id="test_results_for_bell_state"></a>✅ TO CHECK YOUR OWN CODE: **[Bell-state results.](quantum/test_circuit_results.py#L15)**
- <a id="test_results_for_four_qubit_circuit"></a>✅ TO CHECK YOUR OWN CODE: **[Four-qubit circuit results.](quantum/test_circuit_results.py#L29)**

### Bloch

- <a id="test_pure_states_and_bell_pair"></a>✅ **[Zero, plus and positive Y lie on the surface, and both Bell wires lie at the center.](quantum/test_bloch.py#L13)**
  - ✅ [`(state='QuantumState')`](quantum/test_bloch.py#L13)
  - ✅ [`(state='DensityMatrixState')`](quantum/test_bloch.py#L13)

### Circuit gates

- <a id="test_bell_circuit_gate_on_separated_wires"></a>✅ **[A Bell gate from a circuit on q3 and q1 gives 1/sqrt(2) at 0000 and 0101 and nothing else.](quantum/test_circuit_gates.py#L28)**
- <a id="test_controlled_cnot_is_toffoli"></a>✅ **[One control added before CNOT gives Toffoli's matrix, with both controls before the target.](quantum/test_circuit_gates.py#L60)**
- <a id="test_controlled_nested_circuit_gate_matches_controlled_operations"></a>✅ **[Controlling a nested gate from a circuit equals controlling each of its operations, with the control in superposition.](quantum/test_circuit_gates.py#L36)**

### Density state

- <a id="test_fidelity"></a>✅ TO CHECK YOUR OWN CODE: **[A global phase gives fidelity 1. |0> gives 0 against |1>, and 1/2 against |+> or the maximally mixed state.](quantum/test_density_state.py#L71)**
- <a id="test_gates_match_the_state_vector"></a>✅ **[Gates on reversed, non-adjacent and controlled wires give |psi><psi| of the same state vector.](quantum/test_density_state.py#L22)**
- <a id="test_matrix_inspection_and_fidelity_validation"></a>✅ **[Inspection preserves complex coherences and fidelity rejects an unphysical target.](quantum/test_density_state.py#L53)**
- <a id="test_measuring_one_qubit_of_a_bell_pair"></a>✅ TO CHECK YOUR OWN CODE: **[Each qubit of a Bell pair alone is maximally mixed. Measuring q0 leaves q1 holding the same bit.](quantum/test_density_state.py#L40)**
  - ✅ [`(seed=0)`](quantum/test_density_state.py#L40)
  - ✅ [`(seed=1)`](quantum/test_density_state.py#L40)
  - ✅ [`(seed=2)`](quantum/test_density_state.py#L40)
  - ✅ [`(seed=3)`](quantum/test_density_state.py#L40)

### Measurement

- <a id="test_computational_basis"></a>✅ **[Computational-basis measurement.](quantum/test_measurement.py#L49)**
  - ✅ [`(basis='0')`](quantum/test_measurement.py#L49)
  - ✅ [`(basis='1')`](quantum/test_measurement.py#L49)
- <a id="test_ordered_partial_measurement_defaults_and_overrides"></a>✅ **[Non-adjacent wires follow caller order and a run basis can be overridden.](quantum/test_measurement.py#L35)**
- <a id="test_plus_minus_basis"></a>✅ **[In the +/- basis, |+> reads 0 and |-> reads 1. Sampling and measuring leave either state unchanged.](quantum/test_measurement.py#L65)**
  - ✅ [`(basis='0')`](quantum/test_measurement.py#L65)
  - ✅ [`(basis='1')`](quantum/test_measurement.py#L65)
- <a id="test_repeated_measurement_in_the_same_basis"></a>✅ TO CHECK YOUR OWN CODE: **[Measuring again in the same basis repeats the outcome, for state vectors and density matrices.](quantum/test_measurement.py#L79)**
  - ✅ [`(state='QuantumState', basis='computational')`](quantum/test_measurement.py#L79)
  - ✅ [`(state='QuantumState', basis='hadamard')`](quantum/test_measurement.py#L79)
  - ✅ [`(state='DensityMatrixState', basis='computational')`](quantum/test_measurement.py#L79)
  - ✅ [`(state='DensityMatrixState', basis='hadamard')`](quantum/test_measurement.py#L79)
- <a id="test_sampling"></a>✅ **[Sampling preserves the state.](quantum/test_measurement.py#L94)**
- <a id="test_sampling_then_measurement"></a>✅ **[Five-qubit measurement collapse.](quantum/test_measurement.py#L106)**
- <a id="test_selected_bell_wires_and_spectator"></a>✅ TO CHECK YOUR OWN CODE: **[Both Bell branches collapse correctly while a third qubit retains its coherence.](quantum/test_measurement.py#L20)**

### Noise

- <a id="test_certain_noise_on_a_state_vector"></a>✅ **[With p = 1, X on q0 turns |00> into |10>, then X and Z on both qubits give -|01>.](quantum/test_noise.py#L55)**
- <a id="test_density_noise_reaches_every_qubit"></a>✅ **[With p = 0.1, X on q0 reads 1 with probability 0.9, the idle q1 reads 1 with 0.1, and |+> reads - with 0.1.](quantum/test_noise.py#L15)**
- <a id="test_noise_skips_idle_qubits_by_default"></a>✅ **[With idle noise off, only the gate's wires get flips: the idle q1 stays 0 while X on q0 is flipped.](quantum/test_noise.py#L25)**
- <a id="test_random_runs_average_to_the_density_matrix"></a>✅ **[Seeded state-vector runs average to the exact density-matrix probabilities, and a seed replays its run.](quantum/test_noise.py#L60)**
- <a id="test_reported_flips_replay_the_noisy_run"></a>✅ **[Applying the flips a seeded state-vector run reports after each gate to an ideal run reproduces its state.](quantum/test_noise.py#L36)**

### State

- <a id="test_initialization_bit_order"></a>✅ **[Initialization preserves bit order.](quantum/test_state.py#L25)**
  - ✅ [`(bits='100')`](quantum/test_state.py#L25)
  - ✅ [`(bits='001')`](quantum/test_state.py#L25)
  - ✅ [`(bits='01100')`](quantum/test_state.py#L25)
- <a id="test_new_register"></a>✅ **[New registers start at zero.](quantum/test_state.py#L20)**
- <a id="test_reinitialization"></a>✅ **[Reinitialization clears the previous state.](quantum/test_state.py#L34)**

## Application tests

### Circuit files

- <a id="test_circuits_a_file_would_reject_cannot_be_built"></a>✅ **[Every rule checked when opening a file is checked when building a circuit, so it cannot be saved.](application/test_circuit_files.py#L84)**
  - ✅ [`(case='unknown gate')`](application/test_circuit_files.py#L84)
  - ✅ [`(case='CNOT on one wire')`](application/test_circuit_files.py#L84)
  - ✅ [`(case='bad initial bits')`](application/test_circuit_files.py#L84)
  - ✅ [`(case='too many qubits')`](application/test_circuit_files.py#L84)
  - ✅ [`(case='undefined base gate')`](application/test_circuit_files.py#L84)
- <a id="test_exported_gate_imports_into_empty_library"></a>✅ **[An exported gate carries each custom gate it needs once, and acts the same on every basis input.](application/test_circuit_files.py#L66)**
- <a id="test_saved_circuit_reopens_unchanged"></a>✅ TO CHECK YOUR OWN CODE: **[A circuit with nested custom gates reopens in a fresh session with the same columns, gates, settings and amplitudes.](application/test_circuit_files.py#L36)**
  - ✅ [`(settings=RunSettings(seed=5, p=0, density=False, basis='computational', idle_noise=False))`](application/test_circuit_files.py#L36)
  - ✅ [`(settings=None)`](application/test_circuit_files.py#L36)
- <a id="test_shared_bell_circuit_still_opens"></a>✅ **[The shared Bell circuit opens in the current format and gives 50% for 00 and 11.](application/test_circuit_files.py#L97)**

### Circuit view

- <a id="test_redraw_keeps_hover_and_drag_rules"></a>✅ **[Hover outlines an occupied cell, but a gate dragged onto it outlines nothing, even after a redraw.](application/test_circuit_view.py#L148)**
- <a id="test_controlled_matrix_gate_draws_control_dot_and_base_box"></a>✅ **[CU2 with its control on q3 draws a dot there and a U2 box on q0 and q1, numbered 1 and 2.](application/test_circuit_view.py#L98)**
- <a id="test_cy_draws_control_dot_and_y_box"></a>✅ **[CY from q3 to q0 draws a control dot on q3, a Y box on q0, and no symbol on q1 or q2.](application/test_circuit_view.py#L72)**
  - ✅ [`(wire=1, item='QGraphicsEllipseItem')`](application/test_circuit_view.py#L72)
  - ✅ [`(wire=1, item='QGraphicsRectItem')`](application/test_circuit_view.py#L72)
  - ✅ [`(wire=1, item='QGraphicsSimpleTextItem')`](application/test_circuit_view.py#L72)
  - ✅ [`(wire=2, item='QGraphicsEllipseItem')`](application/test_circuit_view.py#L72)
  - ✅ [`(wire=2, item='QGraphicsRectItem')`](application/test_circuit_view.py#L72)
  - ✅ [`(wire=2, item='QGraphicsSimpleTextItem')`](application/test_circuit_view.py#L72)
- <a id="test_gate_without_symbol_marks_only_its_wires"></a>✅ **[A two-wire matrix gate on q3 and q0 numbers those wires in gate order and leaves q1 and q2 unmarked.](application/test_circuit_view.py#L89)**
- <a id="test_long_gate_name_wraps_beside_wire_numbers"></a>✅ **[A wide gate name stays fully visible inside its box without covering the wire numbers.](application/test_circuit_view.py#L121)**
- <a id="test_unfinished_gate_shows_chosen_wires_as_placed"></a>✅ **[CU2 waiting for its last wire draws the control dot on q3 and wire number 1 on q0, as the placed gate will.](application/test_circuit_view.py#L109)**
- <a id="test_flip_is_marked_where_it_happened_in_a_shared_column"></a>✅ **[X on q0 runs before H on q1 in one column, so X's flip on q1 is marked before H and H's own flip after it.](application/test_circuit_view.py#L180)**

### Editor

- <a id="test_edits_discard_last_result"></a>✅ **[Placing, removing or clearing gates discards the last run's result.](application/test_editor.py#L61)**
  - ✅ [`(edit='place')`](application/test_editor.py#L61)
  - ✅ [`(edit='remove')`](application/test_editor.py#L61)
  - ✅ [`(edit='clear')`](application/test_editor.py#L61)
- <a id="test_fewer_qubits_remove_gates_on_missing_wires"></a>✅ **[Lowering the qubit count removes gates on missing wires and reselects H if needed.](application/test_editor.py#L112)**
- <a id="test_gate_is_opened_and_saved_like_a_circuit"></a>✅ **[Opening a gate replaces the circuit. Saving it changes the gate for every use, and a new circuit replaces it.](application/test_editor.py#L148)**
- <a id="test_gates_in_use_cannot_be_deleted"></a>✅ **[A custom gate can be deleted only when no placed gate, controlled gate or gate from a circuit uses it.](application/test_editor.py#L125)**
  - ✅ [`(gate='H')`](application/test_editor.py#L125)
  - ✅ [`(gate='CRot')`](application/test_editor.py#L125)
  - ✅ [`(gate='Rot')`](application/test_editor.py#L125)
- <a id="test_history_keeps_the_result_before_each_run_or_measurement"></a>✅ **[After an edit and a rerun, the earlier run is previous. Measuring keeps the unmeasured state as previous. Failed and cancelled runs change neither.](application/test_editor.py#L78)**
- <a id="test_invalid_cell_preserves_pending_control"></a>✅ **[An invalid cell leaves a pending CNOT ready for its original target.](application/test_editor.py#L50)**
  - ✅ [`(step=1, wire=2)`](application/test_editor.py#L50)
  - ✅ [`(step=1, wire=-1)`](application/test_editor.py#L50)
  - ✅ [`(step=1, wire=True)`](application/test_editor.py#L50)
  - ✅ [`(step=-1, wire=1)`](application/test_editor.py#L50)
  - ✅ [`(step=0.5, wire=1)`](application/test_editor.py#L50)
- <a id="test_obsolete_runs_cannot_publish_results"></a>✅ **[Editing or starting a newer run cancels an iterator even before its first step.](application/test_editor.py#L28)**

### Gate library

- <a id="test_import_reuses_identical_gates_and_renames_conflicts"></a>✅ **[An identical gate is reused. A clash renames the incoming gate, with gates built on it following, or uses the local gate.](application/test_gate_library.py#L124)**
- <a id="test_malformed_circuit_gates_are_rejected"></a>✅ **[Gates from circuits with unknown gates, measurements, bad wires, no operations or a cycle are rejected.](application/test_gate_library.py#L101)**
  - ✅ [`(case='unknown gate')`](application/test_gate_library.py#L101)
  - ✅ [`(case='measurement')`](application/test_gate_library.py#L101)
  - ✅ [`(case='too few wires')`](application/test_gate_library.py#L101)
  - ✅ [`(case='wire outside the gate')`](application/test_gate_library.py#L101)
  - ✅ [`(case='repeated wire')`](application/test_gate_library.py#L101)
  - ✅ [`(case='no operations')`](application/test_gate_library.py#L101)
  - ✅ [`(case='uses itself')`](application/test_gate_library.py#L101)
  - ✅ [`(case='cycle')`](application/test_gate_library.py#L101)
  - ✅ [`(case='operation without wires')`](application/test_gate_library.py#L101)
- <a id="test_cells_accept_numbers_and_simple_expressions"></a>✅ **[Matrix cells accept complex numbers, powers, sqrt, exp, pi, e and i, and nothing else.](application/test_gate_library.py#L56)**
  - ✅ [`(text='0.5-0.5i')`](application/test_gate_library.py#L56)
  - ✅ [`(text='-i')`](application/test_gate_library.py#L56)
  - ✅ [`(text='1/sqrt(2)')`](application/test_gate_library.py#L56)
  - ✅ [`(text='exp(i*pi/4)')`](application/test_gate_library.py#L56)
  - ✅ [`(text='e^(i*pi)')`](application/test_gate_library.py#L56)
  - ✅ [`(text='-1^2')`](application/test_gate_library.py#L56)
  - ✅ [`(text='2*3^2')`](application/test_gate_library.py#L56)
  - ✅ [`(text='sqrt(-1)')`](application/test_gate_library.py#L56)
  - ✅ [`(text='cos(pi)')`](application/test_gate_library.py#L56)
  - ✅ [`(text='-i*sin(pi/2)')`](application/test_gate_library.py#L56)
  - ✅ [`(text='')`](application/test_gate_library.py#L56)
  - ✅ [`(text='abc')`](application/test_gate_library.py#L56)
  - ✅ [`(text='1/0')`](application/test_gate_library.py#L56)
  - ✅ [`(text="__import__('os')")`](application/test_gate_library.py#L56)
- <a id="test_rounded_unitaries_are_accepted_and_others_rejected"></a>✅ **[Rounded unitaries become exact unitaries; wrong sizes, non-finite, nonunitary and taken names fail.](application/test_gate_library.py#L32)**
  - ✅ [`(entry=0.70710678)`](application/test_gate_library.py#L32)
  - ✅ [`(entry=0.7071)`](application/test_gate_library.py#L32)
  - ✅ [`(case='3 digits')`](application/test_gate_library.py#L32)
  - ✅ [`(case='diag(1, 1.001)')`](application/test_gate_library.py#L32)
  - ✅ [`(case='3x3 matrix')`](application/test_gate_library.py#L32)
  - ✅ [`(case='NaN entry')`](application/test_gate_library.py#L32)
  - ✅ [`(case='infinite entry')`](application/test_gate_library.py#L32)
  - ✅ [`(case='huge entry')`](application/test_gate_library.py#L32)
  - ✅ [`(case='built-in name')`](application/test_gate_library.py#L32)
  - ✅ [`(case='name of another gate')`](application/test_gate_library.py#L32)
- <a id="test_two_wire_matrix_gate_on_reversed_wires"></a>✅ **[A named two-wire matrix on q3 and q0 matches applying the matrix to those wires directly.](application/test_gate_library.py#L79)**

### Result labels

- <a id="test_measurement_outcomes_are_described_briefly"></a>✅ **[Every wire gives a ket. Up to four wires are named, and more become ranges. The +/- basis reads + and -.](application/test_result_labels.py#L11)**

### Runner

- <a id="test_column_count_preserves_empty_columns"></a>✅ **[Leading, internal and trailing empty columns retain their positions on import.](application/test_runner.py#L210)**
  - ✅ [`(columns=[])`](application/test_runner.py#L210)
  - ✅ [`(columns=[[], []])`](application/test_runner.py#L210)
  - ✅ [`(columns=[[], [{'gate': 'H', 'wires': [0]}], [], [{'gate': 'CNOT', 'wires': [0, 1]}], [], []])`](application/test_runner.py#L210)
- <a id="test_invalid_wires_are_rejected_before_running"></a>✅ **[Document import and Python construction reject invalid wires at placement validation.](application/test_runner.py#L200)**
  - ✅ [`(wires=(0, 0))`](application/test_runner.py#L200)
  - ✅ [`(wires=(0, 2))`](application/test_runner.py#L200)
  - ✅ [`(wires=(-1, 1))`](application/test_runner.py#L200)
  - ✅ [`(wires=(True, False))`](application/test_runner.py#L200)
  - ✅ [`(wires=(0, 1.0))`](application/test_runner.py#L200)
- <a id="test_bell_state_matches_python"></a>✅ **[The server returns every Bell-state outcome at full precision, as the Python run does.](application/test_runner.py#L120)**
- <a id="test_circuit_gate_in_a_request"></a>✅ **[A request defining a Bell gate from a circuit on q3 and q1 gives the same state as the Python definition.](application/test_runner.py#L149)**
- <a id="test_density_request_returns_probabilities_and_matrix"></a>✅ **[A density-matrix run returns each outcome's probability and the matrix, since it has no amplitudes.](application/test_runner.py#L164)**
- <a id="test_invalid_requests_return_an_error"></a>✅ **[Invalid circuits and settings, and registers too large for the chosen simulation, return status 400.](application/test_runner.py#L173)**
  - ✅ [`(case='unknown gate')`](application/test_runner.py#L173)
  - ✅ [`(case='missing wire')`](application/test_runner.py#L173)
  - ✅ [`(case='wire outside register')`](application/test_runner.py#L173)
  - ✅ [`(case='boolean wire')`](application/test_runner.py#L173)
  - ✅ [`(case='negative seed')`](application/test_runner.py#L173)
  - ✅ [`(case='noise above 1')`](application/test_runner.py#L173)
  - ✅ [`(case='density not a boolean')`](application/test_runner.py#L173)
  - ✅ [`(case='idle noise not a boolean')`](application/test_runner.py#L173)
  - ✅ [`(case='unknown basis')`](application/test_runner.py#L173)
  - ✅ [`(case='21 qubits as a state vector')`](application/test_runner.py#L173)
  - ✅ [`(case='11 qubits as a density matrix')`](application/test_runner.py#L173)
- <a id="test_measure_returned_state_twice"></a>✅ **[HTTP measurement retains every wire and repeats in the same basis on a second request.](application/test_runner.py#L131)**
- <a id="test_columns_run_in_order"></a>✅ **[Gates run by column, not in the order they were placed.](application/test_runner.py#L37)**
- <a id="test_simulator_and_server_import_without_qt"></a>✅ **[The simulator, editor session and server import while Qt is blocked.](application/test_runner.py#L43)**
- <a id="test_bad_lengths_are_rejected_before_read"></a>✅ **[Missing, malformed, ambiguous and oversized lengths get a client error before reading.](application/test_runner.py#L224)**
  - ✅ [`(lengths=[])`](application/test_runner.py#L224)
  - ✅ [`(lengths=['-1'])`](application/test_runner.py#L224)
  - ✅ [`(lengths=['1.5'])`](application/test_runner.py#L224)
  - ✅ [`(lengths=['1', '2'])`](application/test_runner.py#L224)
  - ✅ [`(lengths=['1048577'])`](application/test_runner.py#L224)
- <a id="test_shots_above_density_limit"></a>✅ **[Wide noisy state-vector circuits still return counts when the exact reference cannot fit.](application/test_runner.py#L83)**
- <a id="test_shots_use_selected_measurement_basis"></a>✅ **[H on zero always yields plus in the Hadamard basis in both simulation modes.](application/test_runner.py#L63)**
  - ✅ [`(density=False)`](application/test_runner.py#L63)
  - ✅ [`(density=True)`](application/test_runner.py#L63)
- <a id="test_trajectories_draw_fresh_noise_and_replay_by_seed"></a>✅ **[Noise after Z on zero gives both bit values and the same counts when replayed.](application/test_runner.py#L72)**

### Validation

- <a id="test_invalid_initialization"></a>✅ **[Invalid qubit counts and bits.](application/test_validation.py#L46)**
  - ✅ [`(count=0)`](application/test_validation.py#L46)
  - ✅ [`(count=-1)`](application/test_validation.py#L46)
  - ✅ [`(count=2.5)`](application/test_validation.py#L46)
  - ✅ [`(bits='0')`](application/test_validation.py#L46)
  - ✅ [`(bits='000')`](application/test_validation.py#L46)
  - ✅ [`(bits='0x')`](application/test_validation.py#L46)
  - ✅ [`(bits=[0, 2])`](application/test_validation.py#L46)
  - ✅ [`(bits=[0, 0.5])`](application/test_validation.py#L46)
- <a id="test_reject_invalid_gates"></a>✅ **[Invalid gates leave the state intact.](application/test_validation.py#L13)**
  - ✅ [`(gate='missing', wires=(0,))`](application/test_validation.py#L13)
  - ✅ [`(gate='H', wires=())`](application/test_validation.py#L13)
  - ✅ [`(gate='H', wires=(-1,))`](application/test_validation.py#L13)
  - ✅ [`(gate='X', wires=(2,))`](application/test_validation.py#L13)
  - ✅ [`(gate='CNOT', wires=(0,))`](application/test_validation.py#L13)
  - ✅ [`(gate='CNOT', wires=(0, 0))`](application/test_validation.py#L13)
  - ✅ [`(gate=[[1, 0], [0, 1]], wires=(0, 1))`](application/test_validation.py#L13)
  - ✅ [`(gate=[[0.5, 0.5], [0.5, 0.5]], wires=(0,))`](application/test_validation.py#L13)
  - ✅ [`(gate=[[5, 4], [3, 7]], wires=(0,))`](application/test_validation.py#L13)

### Window

- <a id="test_close_during_run"></a>✅ **[Closing during a run discards unfinished results.](application/test_window.py#L1294)**
- <a id="test_retry_after_error"></a>✅ **[A failed run returns to the editor and can be retried.](application/test_window.py#L1281)**
- <a id="test_run_then_measure"></a>✅ **[Run shows loading, then the Bell pair can be measured.](application/test_window.py#L1259)**
- <a id="test_wide_registers_can_be_edited_but_run_reports_the_limit"></a>✅ **[101 qubits is refused. 40 qubits takes a typed 40-bit initial state, and Run reports the state-vector limit.](application/test_window.py#L1239)**
- <a id="test_opened_circuit_shows_trailing_empty_columns"></a>✅ **[An opened circuit shows all 30 of its empty columns, so a gate can be dropped in the last one.](application/test_window.py#L311)**
- <a id="test_save_new_open_and_run"></a>✅ **[A saved circuit reopens after New circuit and runs the same, with its name in the heading. An invalid file leaves it open.](application/test_window.py#L269)**
- <a id="test_closing_asks_about_gates_saved_nowhere"></a>✅ **[Closing asks before losing a custom gate that no saved file holds. Saving a circuit that uses it settles it.](application/test_window.py#L615)**
- <a id="test_name_conflicts_and_bad_gate_files"></a>✅ **[A clashing gate in an opened circuit is renamed or replaced by mine. A cancel or a bad gate file changes nothing.](application/test_window.py#L486)**
- <a id="test_opening_a_gate_follows_the_gate_chosen"></a>✅ **[Use mine with a local matrix gate keeps the open circuit and edits nothing. Cancel leaves the palette alone.](application/test_window.py#L542)**
- <a id="test_overwriting_last_saved_copy_restores_close_warning"></a>✅ **[A gate survives overwriting one copy, but losing its last file triggers the close warning.](application/test_window.py#L591)**
- <a id="test_saving_a_gate_keeps_the_other_gates_in_its_file"></a>✅ **[Editing one of two independent gates in a file and saving it rewrites only that gate.](application/test_window.py#L568)**
- <a id="test_custom_gate_can_be_deleted_only_after_removing_it"></a>✅ **[A placed custom gate shows its matrix but cannot be deleted until it is removed from the circuit.](application/test_window.py#L682)**
- <a id="test_large_gate_shows_a_note_instead_of_its_matrix"></a>✅ **[A six-wire gate shows a note instead of building its 64x64 matrix table.](application/test_window.py#L708)**
- <a id="test_drag_bell_pair_after_removing_a_gate"></a>✅ **[Dragging H and CNOT after right-clicking away a stray X gives the Python Bell state.](application/test_window.py#L189)**
- <a id="test_drag_cy_onto_reversed_nonadjacent_wires"></a>✅ **[Dragging CY from q3 to q0 turns 0001 into +i on 1001. From q0 to q3, 0001 is unchanged.](application/test_window.py#L207)**
  - ✅ [`(wires=(3, 0))`](application/test_window.py#L207)
  - ✅ [`(wires=(0, 3))`](application/test_window.py#L207)
- <a id="test_restart_toffoli_in_another_step"></a>✅ **[Choosing a new column restarts Toffoli at its first control.](application/test_window.py#L248)**
- <a id="test_retry_cnot_target"></a>✅ **[A CNOT keeps its control after a duplicate or blocked target.](application/test_window.py#L229)**
- <a id="test_changing_sources_during_a_comparison_computes_only_the_last_choice"></a>✅ **[Choices made while a fidelity calculation runs replace each other, so only the last one runs next.](application/test_window.py#L1096)**
- <a id="test_compare_previous_and_current_results"></a>✅ **[Previous is the last run once the edited circuit runs, then the state just before a measurement. A measured Bell pair has fidelity 0.5 with the pair.](application/test_window.py#L1136)**
- <a id="test_compare_with_imported_circuits"></a>✅ **[An imported Bell circuit matches the current Bell pair. A one-qubit import runs once with its own gate and settings, shows the width mismatch, and leaves the editor alone.](application/test_window.py#L1177)**
- <a id="test_measure_counts_wires_whose_names_do_not_fit"></a>✅ **[Measure names four wires when it has room and counts them when squeezed. The tooltip always names them.](application/test_window.py#L1081)**
- <a id="test_measure_one_bell_wire_chosen_on_the_circuit"></a>✅ **[Clicked wires are named top to bottom. Measuring q0 alone settles both Bell wires and leaves q2 at 50%.](application/test_window.py#L1034)**
- <a id="test_wire_choice_lasts_until_a_new_circuit"></a>✅ **[Wires chosen with the keyboard stay chosen through Run and repeated measurements, lose a removed wire, and reset on New.](application/test_window.py#L1059)**
- <a id="test_disposing_window_destroys_run_timer"></a>✅ **[Disposing of a busy window destroys its timer.](application/test_window.py#L1352)**
- <a id="test_replacing_and_clearing_results"></a>✅ **[Rerunning keeps only the current and previous results to compare, and clearing the circuit keeps both.](application/test_window.py#L1332)**
- <a id="test_select_qubit_and_measure_with_bloch_sphere_open"></a>✅ **[Switch between an entangled wire and a pure wire, then see the measured state.](application/test_window.py#L961)**
- <a id="test_shot_plot_compares_bell_outcomes"></a>✅ **[The shot window plots exact and sampled Bell probabilities and preserves the editor result.](application/test_window.py#L988)**
- <a id="test_density_run_measured_in_plus_minus_basis_and_reopened"></a>✅ **[A density-matrix run shows probabilities only and measures in the +/- basis. Both choices reopen with the file.](application/test_window.py#L729)**
- <a id="test_inspect_matrix_and_wire_probabilities"></a>✅ **[Inspect the matrix and marginals, which follow a measurement of q1 and then of every wire, and clear after an edit.](application/test_window.py#L759)**
- <a id="test_mode_switch_preserves_loaded_noise"></a>✅ **[A mode-only edit preserves a small noise probability through save, reopen and run.](application/test_window.py#L852)**
- <a id="test_noisy_state_vector_run_is_labelled"></a>✅ **[With p = 1, X then Z follow the gate on every qubit, or on its wires only with idle noise off.](application/test_window.py#L868)**
- <a id="test_run_shows_each_wire_starting_state"></a>✅ **[Run settings retain the displayed output, while wire and gate edits clear it.](application/test_window.py#L796)**
- <a id="test_seed_replays_a_noisy_run"></a>✅ **[A random run shows its seed beside the empty input. Typing it replays the run and saves it with the circuit.](application/test_window.py#L916)**
- <a id="test_wire_returned_to_zero_reads_zero"></a>✅ **[A second H returns q0 to 0. Rounding leaves 1 a chance of about 1e-33, and the wire still reads 0.](application/test_window.py#L843)**
- <a id="test_lowering_qubits_asks_before_removing_gates"></a>✅ **[Lowering the qubit count asks before removing gates. Cancel keeps them, and OK removes them.](application/test_window.py#L660)**
- <a id="test_prompt_before_replacing_unsaved_changes"></a>✅ **[Opening, starting a new circuit or closing asks first. Cancel keeps the circuit, and Don't save goes ahead.](application/test_window.py#L642)**
- <a id="test_create_or_create_and_save"></a>✅ **[Create adds an unsaved gate. Create and save... stays open after a cancel or failed write, then saves the gate with its base.](application/test_window.py#L438)**
- <a id="test_define_matrix_gate_place_and_run"></a>✅ **[A typed matrix becomes a palette gate that runs like its matrix. A nonunitary one cannot be added.](application/test_window.py#L401)**
- <a id="test_define_open_edit_and_save_gate"></a>✅ **[A saved gate from a circuit opens for editing and saves back to its own file, and an older circuit can use mine.](application/test_window.py#L341)**
- <a id="test_logo_below_results"></a>✅ **[QuikQuak shows its duck icon and shares a footer with the course logo.](application/test_window.py#L1309)**
