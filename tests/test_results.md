# Test results

**Passed** - 186 tests run

186 passed, 0 failed

## Quantum tests

### Gate properties

- <a id="test_all_builtin_gates_are_unitary"></a>[PASS] **[Each fixed built-in matrix satisfies U.conj().T @ U = I.](quantum/test_gate_properties.py#L14)**
  - [PASS] [`(gate='X')`](quantum/test_gate_properties.py#L14)
  - [PASS] [`(gate='Y')`](quantum/test_gate_properties.py#L14)
  - [PASS] [`(gate='Z')`](quantum/test_gate_properties.py#L14)
  - [PASS] [`(gate='H')`](quantum/test_gate_properties.py#L14)
  - [PASS] [`(gate='S')`](quantum/test_gate_properties.py#L14)
  - [PASS] [`(gate='T')`](quantum/test_gate_properties.py#L14)
  - [PASS] [`(gate='CNOT10')`](quantum/test_gate_properties.py#L14)
  - [PASS] [`(gate='SWAP')`](quantum/test_gate_properties.py#L14)
  - [PASS] [`(gate='CNOT')`](quantum/test_gate_properties.py#L14)
  - [PASS] [`(gate='CH')`](quantum/test_gate_properties.py#L14)
  - [PASS] [`(gate='CY')`](quantum/test_gate_properties.py#L14)
  - [PASS] [`(gate='CZ')`](quantum/test_gate_properties.py#L14)
  - [PASS] [`(gate='CS')`](quantum/test_gate_properties.py#L14)
  - [PASS] [`(gate='CT')`](quantum/test_gate_properties.py#L14)
  - [PASS] [`(gate='TOFFOLI')`](quantum/test_gate_properties.py#L14)
- <a id="test_builtin_gate_hermiticity"></a>[PASS] **[Among the fixed built-in gates, only S, T, CS and CT differ from their adjoints.](quantum/test_gate_properties.py#L23)**
  - [PASS] [`(gate='H')`](quantum/test_gate_properties.py#L23)
  - [PASS] [`(gate='X')`](quantum/test_gate_properties.py#L23)
  - [PASS] [`(gate='Y')`](quantum/test_gate_properties.py#L23)
  - [PASS] [`(gate='Z')`](quantum/test_gate_properties.py#L23)
  - [PASS] [`(gate='CNOT')`](quantum/test_gate_properties.py#L23)
  - [PASS] [`(gate='CNOT10')`](quantum/test_gate_properties.py#L23)
  - [PASS] [`(gate='CH')`](quantum/test_gate_properties.py#L23)
  - [PASS] [`(gate='CY')`](quantum/test_gate_properties.py#L23)
  - [PASS] [`(gate='CZ')`](quantum/test_gate_properties.py#L23)
  - [PASS] [`(gate='SWAP')`](quantum/test_gate_properties.py#L23)
  - [PASS] [`(gate='TOFFOLI')`](quantum/test_gate_properties.py#L23)
  - [PASS] [`(gate='S')`](quantum/test_gate_properties.py#L23)
  - [PASS] [`(gate='T')`](quantum/test_gate_properties.py#L23)
  - [PASS] [`(gate='CS')`](quantum/test_gate_properties.py#L23)
  - [PASS] [`(gate='CT')`](quantum/test_gate_properties.py#L23)

### Gates

- <a id="test_1_qubit_h"></a>[PASS] **[H maps |0> to |+> and |1> to |->.](quantum/test_gates.py#L30)**
  - [PASS] [`(input='0')`](quantum/test_gates.py#L30)
  - [PASS] [`(input='1')`](quantum/test_gates.py#L30)
- <a id="test_1_qubit_s"></a>[PASS] **[S multiplies the |1> amplitude by i.](quantum/test_gates.py#L38)**
  - [PASS] [`(input='0')`](quantum/test_gates.py#L38)
  - [PASS] [`(input='1')`](quantum/test_gates.py#L38)
- <a id="test_1_qubit_t"></a>[PASS] **[T adds a phase of pi/4 to |1>.](quantum/test_gates.py#L45)**
  - [PASS] [`(input='0')`](quantum/test_gates.py#L45)
  - [PASS] [`(input='1')`](quantum/test_gates.py#L45)
- <a id="test_1_qubit_x"></a>[PASS] **[X exchanges |0> and |1>.](quantum/test_gates.py#L52)**
  - [PASS] [`(input='0')`](quantum/test_gates.py#L52)
  - [PASS] [`(input='1')`](quantum/test_gates.py#L52)
- <a id="test_1_qubit_x_and_y_on_superposition"></a>[PASS] **[X exchanges the amplitudes, and Y also gives them opposite imaginary phases.](quantum/test_gates.py#L73)**
  - [PASS] [`(gate='X')`](quantum/test_gates.py#L73)
  - [PASS] [`(gate='Y')`](quantum/test_gates.py#L73)
- <a id="test_1_qubit_y"></a>[PASS] **[Y maps |0> to i|1> and |1> to -i|0>.](quantum/test_gates.py#L59)**
  - [PASS] [`(input='0')`](quantum/test_gates.py#L59)
  - [PASS] [`(input='1')`](quantum/test_gates.py#L59)
- <a id="test_1_qubit_z"></a>[PASS] **[Z leaves |0> fixed and negates |1>.](quantum/test_gates.py#L66)**
  - [PASS] [`(input='0')`](quantum/test_gates.py#L66)
  - [PASS] [`(input='1')`](quantum/test_gates.py#L66)
- <a id="test_2_qubit_ch"></a>[PASS] **[CH applies H to the second wire only when the first bit is 1.](quantum/test_gates.py#L87)**
  - [PASS] [`(input='00')`](quantum/test_gates.py#L87)
  - [PASS] [`(input='01')`](quantum/test_gates.py#L87)
  - [PASS] [`(input='10')`](quantum/test_gates.py#L87)
  - [PASS] [`(input='11')`](quantum/test_gates.py#L87)
- <a id="test_2_qubit_cnot"></a>[PASS] TO CHECK YOUR OWN CODE: **[CNOT flips the second bit when the first bit is 1.](quantum/test_gates.py#L149)**
  - [PASS] [`(input='00')`](quantum/test_gates.py#L149)
  - [PASS] [`(input='01')`](quantum/test_gates.py#L149)
  - [PASS] [`(input='10')`](quantum/test_gates.py#L149)
  - [PASS] [`(input='11')`](quantum/test_gates.py#L149)
- <a id="test_2_qubit_cnot10"></a>[PASS] TO CHECK YOUR OWN CODE: **[CNOT10 flips the first bit when the second bit is 1.](quantum/test_gates.py#L153)**
  - [PASS] [`(input='00')`](quantum/test_gates.py#L153)
  - [PASS] [`(input='01')`](quantum/test_gates.py#L153)
  - [PASS] [`(input='10')`](quantum/test_gates.py#L153)
  - [PASS] [`(input='11')`](quantum/test_gates.py#L153)
- <a id="test_2_qubit_controlled_gates_on_superposed_control"></a>[PASS] **[With the control in |+> and the target in |1>, only the control-1 branch changes.](quantum/test_gates.py#L133)**
  - [PASS] [`(gate='CY')`](quantum/test_gates.py#L133)
  - [PASS] [`(gate='CZ')`](quantum/test_gates.py#L133)
  - [PASS] [`(gate='CS')`](quantum/test_gates.py#L133)
  - [PASS] [`(gate='CT')`](quantum/test_gates.py#L133)
- <a id="test_2_qubit_cs"></a>[PASS] **[CS multiplies the amplitude of 11 by i.](quantum/test_gates.py#L115)**
  - [PASS] [`(input='00')`](quantum/test_gates.py#L115)
  - [PASS] [`(input='01')`](quantum/test_gates.py#L115)
  - [PASS] [`(input='10')`](quantum/test_gates.py#L115)
  - [PASS] [`(input='11')`](quantum/test_gates.py#L115)
- <a id="test_2_qubit_ct"></a>[PASS] **[CT multiplies the amplitude of 11 by e^(i*pi/4).](quantum/test_gates.py#L124)**
  - [PASS] [`(input='00')`](quantum/test_gates.py#L124)
  - [PASS] [`(input='01')`](quantum/test_gates.py#L124)
  - [PASS] [`(input='10')`](quantum/test_gates.py#L124)
  - [PASS] [`(input='11')`](quantum/test_gates.py#L124)
- <a id="test_2_qubit_cy"></a>[PASS] **[CY applies Y to the target only when the control is 1.](quantum/test_gates.py#L97)**
  - [PASS] [`(input='00')`](quantum/test_gates.py#L97)
  - [PASS] [`(input='01')`](quantum/test_gates.py#L97)
  - [PASS] [`(input='10')`](quantum/test_gates.py#L97)
  - [PASS] [`(input='11')`](quantum/test_gates.py#L97)
- <a id="test_2_qubit_cz"></a>[PASS] **[CZ negates the amplitude of 11 and leaves the other inputs unchanged.](quantum/test_gates.py#L106)**
  - [PASS] [`(input='00')`](quantum/test_gates.py#L106)
  - [PASS] [`(input='01')`](quantum/test_gates.py#L106)
  - [PASS] [`(input='10')`](quantum/test_gates.py#L106)
  - [PASS] [`(input='11')`](quantum/test_gates.py#L106)
- <a id="test_2_qubit_swap"></a>[PASS] **[SWAP exchanges |01> and |10> and preserves |00> and |11>.](quantum/test_gates.py#L157)**
  - [PASS] [`(input='00')`](quantum/test_gates.py#L157)
  - [PASS] [`(input='01')`](quantum/test_gates.py#L157)
  - [PASS] [`(input='10')`](quantum/test_gates.py#L157)
  - [PASS] [`(input='11')`](quantum/test_gates.py#L157)
- <a id="test_3_qubit_toffoli"></a>[PASS] **[Toffoli flips the third bit only when both controls are 1.](quantum/test_gates.py#L161)**
  - [PASS] [`(input='000')`](quantum/test_gates.py#L161)
  - [PASS] [`(input='001')`](quantum/test_gates.py#L161)
  - [PASS] [`(input='010')`](quantum/test_gates.py#L161)
  - [PASS] [`(input='011')`](quantum/test_gates.py#L161)
  - [PASS] [`(input='100')`](quantum/test_gates.py#L161)
  - [PASS] [`(input='101')`](quantum/test_gates.py#L161)
  - [PASS] [`(input='110')`](quantum/test_gates.py#L161)
  - [PASS] [`(input='111')`](quantum/test_gates.py#L161)
- <a id="test_control_wires"></a>[PASS] **[X with control wires, as a tuple or a NumPy array, flips the target only when every control is 1.](quantum/test_gates.py#L165)**
  - [PASS] [`(controls=(0,), input='000')`](quantum/test_gates.py#L165)
  - [PASS] [`(controls=array([0]), input='000')`](quantum/test_gates.py#L165)
  - [PASS] [`(controls=array([0]), input='100')`](quantum/test_gates.py#L165)
  - [PASS] [`(controls=array([2, 0]), input='100')`](quantum/test_gates.py#L165)
  - [PASS] [`(controls=array([2, 0]), input='101')`](quantum/test_gates.py#L165)
- <a id="test_wire_order"></a>[PASS] TO CHECK YOUR OWN CODE: **[Gates on separated wires use the supplied wire order for controls and targets.](quantum/test_gates.py#L184)**
  - [PASS] [`(gate='CNOT', wires=(3, 0), input='0001')`](quantum/test_gates.py#L184)
  - [PASS] [`(gate='CNOT', wires=(3, 0), input='1000')`](quantum/test_gates.py#L184)
  - [PASS] [`(gate='CNOT10', wires=(0, 2), input='0010')`](quantum/test_gates.py#L184)
  - [PASS] [`(gate='SWAP', wires=(2, 0), input='0011')`](quantum/test_gates.py#L184)
  - [PASS] [`(gate='TOFFOLI', wires=(3, 0, 2), input='1101')`](quantum/test_gates.py#L184)
  - [PASS] [`(gate='TOFFOLI', wires=(3, 0, 2), input='1100')`](quantum/test_gates.py#L184)
  - [PASS] [`(gate='TOFFOLI', wires=(3, 0, 2), input='0101')`](quantum/test_gates.py#L184)

### Circuit equivalences

- <a id="test_controlled_phase_gate_powers"></a>[PASS] **[CT twice gives CS and CS twice gives CZ on reversed, nonadjacent wires.](quantum/test_circuit_equivalences.py#L32)**
  - [PASS] [`(gate='CT')`](quantum/test_circuit_equivalences.py#L32)
  - [PASS] [`(gate='CS')`](quantum/test_circuit_equivalences.py#L32)
- <a id="test_disjoint_gates_commute"></a>[PASS] **[Gates on disjoint wires commute.](quantum/test_circuit_equivalences.py#L62)**
- <a id="test_hadamard_conjugation"></a>[PASS] **[H, X, H gives Z.](quantum/test_circuit_equivalences.py#L38)**
- <a id="test_hadamard_twice"></a>[PASS] TO CHECK YOUR OWN CODE: **[Two Hadamards restore the state.](quantum/test_circuit_equivalences.py#L42)**
- <a id="test_phase_gate_powers"></a>[PASS] **[T squared gives S and S squared gives Z.](quantum/test_circuit_equivalences.py#L26)**
  - [PASS] [`(gate='T')`](quantum/test_circuit_equivalences.py#L26)
  - [PASS] [`(gate='S')`](quantum/test_circuit_equivalences.py#L26)
- <a id="test_reverse_cnot"></a>[PASS] **[Reverse CNOT matches CNOT with swapped wires.](quantum/test_circuit_equivalences.py#L53)**
- <a id="test_swap_decomposition"></a>[PASS] **[Three alternating CNOTs implement SWAP.](quantum/test_circuit_equivalences.py#L57)**

### Circuit results

- <a id="test_results_for_bell_state"></a>[PASS] TO CHECK YOUR OWN CODE: **[The Bell circuit gives |00> and |11> equal positive amplitudes and probability 1/2 each.](quantum/test_circuit_results.py#L15)**
- <a id="test_results_for_four_qubit_circuit"></a>[PASS] TO CHECK YOUR OWN CODE: **[The four-qubit circuit reproduces the expected complex amplitudes and joint probabilities.](quantum/test_circuit_results.py#L29)**

### Bloch

- <a id="test_pure_states_and_bell_pair"></a>[PASS] **[Zero, plus and positive Y lie on the surface, and both Bell wires lie at the center.](quantum/test_bloch.py#L13)**
  - [PASS] [`(state='QuantumState')`](quantum/test_bloch.py#L13)
  - [PASS] [`(state='DensityMatrixState')`](quantum/test_bloch.py#L13)

### Circuit gates

- <a id="test_bell_circuit_gate_on_separated_wires"></a>[PASS] **[A Bell gate from a circuit on q3 and q1 gives 1/sqrt(2) at 0000 and 0101 and nothing else.](quantum/test_circuit_gates.py#L28)**
- <a id="test_controlled_cnot_is_toffoli"></a>[PASS] **[One control added before CNOT gives Toffoli's matrix, with both controls before the target.](quantum/test_circuit_gates.py#L60)**
- <a id="test_controlled_nested_circuit_gate_matches_controlled_operations"></a>[PASS] **[Controlling a nested gate from a circuit equals controlling each of its operations, with the control in superposition.](quantum/test_circuit_gates.py#L36)**

### Density state

- <a id="test_controlled_gate_matches_kronecker_product"></a>[PASS] **[A Y on q0 controlled by q2 acts on both amplitudes and off-diagonal coherences.](quantum/test_density_state.py#L22)**
- <a id="test_fidelity"></a>[PASS] TO CHECK YOUR OWN CODE: **[A global phase gives fidelity 1. |0> gives 0 against |1>, and 1/2 against |+> or the maximally mixed state.](quantum/test_density_state.py#L124)**
- <a id="test_fidelity_of_noncommuting_mixed_states"></a>[PASS] **[Two mixed qubits obey F = Tr(rho sigma) + 2 sqrt(det(rho) det(sigma)).](quantum/test_density_state.py#L138)**
- <a id="test_gates_match_the_state_vector"></a>[PASS] **[Gates on reversed, non-adjacent and controlled wires give |psi><psi| of the same state vector.](quantum/test_density_state.py#L75)**
- <a id="test_kraus_channel_on_one_bell_wire"></a>[PASS] **[Damping q1 transfers population from |11> to |10> and reduces Bell coherence.](quantum/test_density_state.py#L57)**
- <a id="test_matrix_inspection_and_fidelity_validation"></a>[PASS] **[Inspection preserves complex coherences and fidelity rejects an unphysical target.](quantum/test_density_state.py#L106)**
- <a id="test_measuring_one_qubit_of_a_bell_pair"></a>[PASS] TO CHECK YOUR OWN CODE: **[Each qubit of a Bell pair alone is maximally mixed. Measuring q0 leaves q1 holding the same bit.](quantum/test_density_state.py#L93)**
  - [PASS] [`(seed=0)`](quantum/test_density_state.py#L93)
  - [PASS] [`(seed=1)`](quantum/test_density_state.py#L93)
  - [PASS] [`(seed=2)`](quantum/test_density_state.py#L93)
  - [PASS] [`(seed=3)`](quantum/test_density_state.py#L93)
- <a id="test_partial_trace_with_reordered_wires"></a>[PASS] **[Tracing out q1 sums its two diagonal blocks in the requested q2, q0 order.](quantum/test_density_state.py#L44)**

### Measurement

- <a id="test_computational_basis"></a>[PASS] **[A computational-basis measurement collapses the state to the reported bit.](quantum/test_measurement.py#L49)**
  - [PASS] [`(basis='0')`](quantum/test_measurement.py#L49)
  - [PASS] [`(basis='1')`](quantum/test_measurement.py#L49)
- <a id="test_ordered_partial_measurement_defaults_and_overrides"></a>[PASS] **[Non-adjacent wires follow caller order and a run basis can be overridden.](quantum/test_measurement.py#L35)**
- <a id="test_plus_minus_basis"></a>[PASS] **[In the +/- basis, |+> reads 0 and |-> reads 1. Sampling and measuring leave either state unchanged.](quantum/test_measurement.py#L65)**
  - [PASS] [`(basis='0')`](quantum/test_measurement.py#L65)
  - [PASS] [`(basis='1')`](quantum/test_measurement.py#L65)
- <a id="test_repeated_measurement_in_the_same_basis"></a>[PASS] TO CHECK YOUR OWN CODE: **[Measuring again in the same basis repeats the outcome, for state vectors and density matrices.](quantum/test_measurement.py#L79)**
  - [PASS] [`(state='QuantumState', basis='computational')`](quantum/test_measurement.py#L79)
  - [PASS] [`(state='QuantumState', basis='hadamard')`](quantum/test_measurement.py#L79)
  - [PASS] [`(state='DensityMatrixState', basis='computational')`](quantum/test_measurement.py#L79)
  - [PASS] [`(state='DensityMatrixState', basis='hadamard')`](quantum/test_measurement.py#L79)
- <a id="test_sampling"></a>[PASS] **[Sampling preserves the state.](quantum/test_measurement.py#L94)**
- <a id="test_sampling_then_measurement"></a>[PASS] **[Sampling preserves both five-qubit branches until measurement selects one.](quantum/test_measurement.py#L106)**
- <a id="test_selected_bell_wires_and_spectator"></a>[PASS] TO CHECK YOUR OWN CODE: **[Both Bell branches collapse correctly while a third qubit retains its coherence.](quantum/test_measurement.py#L20)**

### Noise

- <a id="test_certain_noise_on_a_state_vector"></a>[PASS] **[With p = 1, X on q0 turns |00> into |10>, then X and Z on both qubits give -|01>.](quantum/test_noise.py#L55)**
- <a id="test_density_noise_reaches_every_qubit"></a>[PASS] **[With p = 0.1, X on q0 reads 1 with probability 0.9, the idle q1 reads 1 with 0.1, and |+> reads - with 0.1.](quantum/test_noise.py#L15)**
- <a id="test_noise_skips_idle_qubits_by_default"></a>[PASS] **[With idle noise off, only the gate's wires get flips: the idle q1 stays 0 while X on q0 is flipped.](quantum/test_noise.py#L25)**
- <a id="test_random_runs_average_to_the_density_matrix"></a>[PASS] **[Seeded state-vector runs average to the exact density-matrix probabilities, and a seed replays its run.](quantum/test_noise.py#L60)**
- <a id="test_reported_flips_replay_the_noisy_run"></a>[PASS] **[Applying the flips a seeded state-vector run reports after each gate to an ideal run reproduces its state.](quantum/test_noise.py#L36)**

### Rotations

- <a id="test_controlled_full_turn_keeps_its_sign"></a>[PASS] **[Rx(2*pi) is -I, so controlled from |+> it gives |->|0>. An angle reduced to 0 would leave |+>|0>.](quantum/test_rotations.py#L33)**
- <a id="test_rx_half_turn_gives_minus_i_one"></a>[PASS] **[Rx(pi)|0> is -i|1>, phase included.](quantum/test_rotations.py#L20)**
- <a id="test_ry_third_turn_gives_one_a_quarter_of_the_time"></a>[PASS] **[Ry(pi/3)|0> gives 1 with probability sin^2(pi/6) = 25%.](quantum/test_rotations.py#L15)**
- <a id="test_rz_changes_relative_phase_only"></a>[PASS] **[Rz(pi)|+> is (-i|0> + i|1>)/sqrt(2): the 0/1 probabilities stay 50%, but the state is now |-> up to phase.](quantum/test_rotations.py#L25)**

### State

- <a id="test_initialization_bit_order"></a>[PASS] **[Initialization preserves bit order.](quantum/test_state.py#L25)**
  - [PASS] [`(bits='100')`](quantum/test_state.py#L25)
  - [PASS] [`(bits='001')`](quantum/test_state.py#L25)
  - [PASS] [`(bits='01100')`](quantum/test_state.py#L25)
- <a id="test_new_register"></a>[PASS] **[New registers start at zero.](quantum/test_state.py#L20)**
- <a id="test_reinitialization"></a>[PASS] **[Reinitialization clears the previous state.](quantum/test_state.py#L34)**

## Application tests

### Circuit files

- <a id="test_circuits_a_file_would_reject_cannot_be_built"></a>[PASS] **[Circuit construction rejects invalid wires, gate references and rotation angles before saving.](application/test_circuit_files.py#L111)**
  - [PASS] [`(case='unknown gate')`](application/test_circuit_files.py#L111)
  - [PASS] [`(case='CNOT on one wire')`](application/test_circuit_files.py#L111)
  - [PASS] [`(case='bad initial bits')`](application/test_circuit_files.py#L111)
  - [PASS] [`(case='too many qubits')`](application/test_circuit_files.py#L111)
  - [PASS] [`(case='undefined base gate')`](application/test_circuit_files.py#L111)
  - [PASS] [`(case='rotation without an angle')`](application/test_circuit_files.py#L111)
  - [PASS] [`(case='angle on a fixed gate')`](application/test_circuit_files.py#L111)
  - [PASS] [`(case='infinite angle')`](application/test_circuit_files.py#L111)
  - [PASS] [`(case='controlled rotation without an angle')`](application/test_circuit_files.py#L111)
  - [PASS] [`(case='custom gate named Rx')`](application/test_circuit_files.py#L111)
- <a id="test_exported_gate_imports_into_empty_library"></a>[PASS] **[An exported gate carries each custom gate it needs once, and acts the same on every basis input.](application/test_circuit_files.py#L66)**
- <a id="test_rotation_angles_follow_custom_gates_through_gate_files"></a>[PASS] **[Each rotation keeps its angle in a gate from the circuit, when that gate reopens for editing, and in a gate file imported under a new name.](application/test_circuit_files.py#L84)**
  - [PASS] [`(gate='CTurns')`](application/test_circuit_files.py#L84)
  - [PASS] [`(gate='CRY')`](application/test_circuit_files.py#L84)
- <a id="test_saved_circuit_reopens_unchanged"></a>[PASS] TO CHECK YOUR OWN CODE: **[A circuit with nested custom gates reopens in a fresh session with the same columns, gates, settings and amplitudes.](application/test_circuit_files.py#L36)**
  - [PASS] [`(settings=RunSettings(seed=5, p=0, density=False, basis='computational', idle_noise=False))`](application/test_circuit_files.py#L36)
  - [PASS] [`(settings=None)`](application/test_circuit_files.py#L36)
- <a id="test_shared_bell_circuit_still_opens"></a>[PASS] **[The shared Bell circuit opens in the current format and gives 50% for 00 and 11.](application/test_circuit_files.py#L132)**

### Circuit view

- <a id="test_redraw_keeps_hover_and_drag_rules"></a>[PASS] **[Hover outlines an occupied cell, but a gate dragged onto it outlines nothing, even after a redraw.](application/test_circuit_view.py#L148)**
- <a id="test_controlled_matrix_gate_draws_control_dot_and_base_box"></a>[PASS] **[CU2 with its control on q3 draws a dot there and a U2 box on q0 and q1, numbered 1 and 2.](application/test_circuit_view.py#L98)**
- <a id="test_cy_draws_control_dot_and_y_box"></a>[PASS] **[CY from q3 to q0 draws a control dot on q3, a Y box on q0, and no symbol on q1 or q2.](application/test_circuit_view.py#L72)**
  - [PASS] [`(wire=1, item='QGraphicsEllipseItem')`](application/test_circuit_view.py#L72)
  - [PASS] [`(wire=1, item='QGraphicsRectItem')`](application/test_circuit_view.py#L72)
  - [PASS] [`(wire=1, item='QGraphicsSimpleTextItem')`](application/test_circuit_view.py#L72)
  - [PASS] [`(wire=2, item='QGraphicsEllipseItem')`](application/test_circuit_view.py#L72)
  - [PASS] [`(wire=2, item='QGraphicsRectItem')`](application/test_circuit_view.py#L72)
  - [PASS] [`(wire=2, item='QGraphicsSimpleTextItem')`](application/test_circuit_view.py#L72)
- <a id="test_gate_without_symbol_marks_only_its_wires"></a>[PASS] **[A two-wire matrix gate on q3 and q0 numbers those wires in gate order and leaves q1 and q2 unmarked.](application/test_circuit_view.py#L89)**
- <a id="test_long_gate_name_wraps_beside_wire_numbers"></a>[PASS] **[A wide gate name stays fully visible inside its box without covering the wire numbers.](application/test_circuit_view.py#L121)**
- <a id="test_unfinished_gate_shows_chosen_wires_as_placed"></a>[PASS] **[CU2 waiting for its last wire draws the control dot on q3 and wire number 1 on q0, as the placed gate will.](application/test_circuit_view.py#L109)**
- <a id="test_flip_is_marked_where_it_happened_in_a_shared_column"></a>[PASS] **[X on q0 runs before H on q1 in one column, so X's flip on q1 is marked before H and H's own flip after it.](application/test_circuit_view.py#L180)**

### Config

- <a id="test_invalid_overrides"></a>[PASS] **[Unknown keys, malformed TOML and unusable values identify the configuration file.](application/test_config.py#L30)**
  - [PASS] [`(setting='max_qubit = 2')`](application/test_config.py#L30)
  - [PASS] [`(setting='max_qubits = true')`](application/test_config.py#L30)
  - [PASS] [`(setting='max_qubits = 0')`](application/test_config.py#L30)
  - [PASS] [`(setting='max_plot_shots = ')`](application/test_config.py#L30)
  - [PASS] [`(setting='default_plot_shots = 10\nmax_plot_shots = 5')`](application/test_config.py#L30)
- <a id="test_launch_directory_controls_runtime_limits"></a>[PASS] **[A fresh Python process enforces demo limits for circuit, state and matrix creation.](application/test_config.py#L39)**
- <a id="test_optional_overrides"></a>[PASS] **[Removing the file restores defaults, and related limits follow partial overrides.](application/test_config.py#L21)**

### Editor

- <a id="test_edits_discard_last_result"></a>[PASS] **[Placing, removing or clearing gates discards the last run's result.](application/test_editor.py#L98)**
  - [PASS] [`(edit='place')`](application/test_editor.py#L98)
  - [PASS] [`(edit='remove')`](application/test_editor.py#L98)
  - [PASS] [`(edit='clear')`](application/test_editor.py#L98)
- <a id="test_fewer_qubits_remove_gates_on_missing_wires"></a>[PASS] **[Lowering the qubit count removes gates on missing wires and reselects H if needed.](application/test_editor.py#L149)**
- <a id="test_gate_is_opened_and_saved_like_a_circuit"></a>[PASS] **[Opening a gate replaces the circuit. Saving it changes the gate for every use, and a new circuit replaces it.](application/test_editor.py#L185)**
- <a id="test_gates_in_use_cannot_be_deleted"></a>[PASS] **[A custom gate can be deleted only when no placed gate, controlled gate or gate from a circuit uses it.](application/test_editor.py#L162)**
  - [PASS] [`(gate='H')`](application/test_editor.py#L162)
  - [PASS] [`(gate='CRot')`](application/test_editor.py#L162)
  - [PASS] [`(gate='Rot')`](application/test_editor.py#L162)
- <a id="test_history_keeps_the_result_before_each_run_or_measurement"></a>[PASS] **[After an edit and a rerun, the earlier run is previous. Measuring keeps the unmeasured state as previous. Failed and cancelled runs change neither.](application/test_editor.py#L115)**
- <a id="test_invalid_cell_preserves_pending_control"></a>[PASS] **[An invalid cell leaves a pending CNOT ready for its original target.](application/test_editor.py#L87)**
  - [PASS] [`(step=1, wire=2)`](application/test_editor.py#L87)
  - [PASS] [`(step=1, wire=-1)`](application/test_editor.py#L87)
  - [PASS] [`(step=1, wire=True)`](application/test_editor.py#L87)
  - [PASS] [`(step=-1, wire=1)`](application/test_editor.py#L87)
  - [PASS] [`(step=0.5, wire=1)`](application/test_editor.py#L87)
- <a id="test_obsolete_runs_cannot_publish_results"></a>[PASS] **[Editing or starting a newer run cancels an iterator even before its first step.](application/test_editor.py#L31)**
- <a id="test_older_qiskit_run_cannot_replace_a_newer_one"></a>[PASS] **[An obsolete SDK run cannot replace a newer result, and a cancelled queued run never starts.](application/test_editor.py#L53)**

### Gate library

- <a id="test_import_reuses_identical_gates_and_renames_conflicts"></a>[PASS] **[An identical gate is reused. A clash renames the incoming gate, with gates built on it following, or uses the local gate.](application/test_gate_library.py#L124)**
- <a id="test_malformed_circuit_gates_are_rejected"></a>[PASS] **[Gates from circuits with unknown gates, measurements, bad wires, no operations or a cycle are rejected.](application/test_gate_library.py#L101)**
  - [PASS] [`(case='unknown gate')`](application/test_gate_library.py#L101)
  - [PASS] [`(case='measurement')`](application/test_gate_library.py#L101)
  - [PASS] [`(case='too few wires')`](application/test_gate_library.py#L101)
  - [PASS] [`(case='wire outside the gate')`](application/test_gate_library.py#L101)
  - [PASS] [`(case='repeated wire')`](application/test_gate_library.py#L101)
  - [PASS] [`(case='no operations')`](application/test_gate_library.py#L101)
  - [PASS] [`(case='uses itself')`](application/test_gate_library.py#L101)
  - [PASS] [`(case='cycle')`](application/test_gate_library.py#L101)
  - [PASS] [`(case='operation without wires')`](application/test_gate_library.py#L101)
- <a id="test_cells_accept_numbers_and_simple_expressions"></a>[PASS] **[Matrix cells evaluate supported complex expressions and reject unknown names and invalid arithmetic.](application/test_gate_library.py#L56)**
  - [PASS] [`(text='0.5-0.5i')`](application/test_gate_library.py#L56)
  - [PASS] [`(text='-i')`](application/test_gate_library.py#L56)
  - [PASS] [`(text='1/sqrt(2)')`](application/test_gate_library.py#L56)
  - [PASS] [`(text='exp(i*pi/4)')`](application/test_gate_library.py#L56)
  - [PASS] [`(text='e^(i*pi)')`](application/test_gate_library.py#L56)
  - [PASS] [`(text='-1^2')`](application/test_gate_library.py#L56)
  - [PASS] [`(text='2*3^2')`](application/test_gate_library.py#L56)
  - [PASS] [`(text='sqrt(-1)')`](application/test_gate_library.py#L56)
  - [PASS] [`(text='cos(pi)')`](application/test_gate_library.py#L56)
  - [PASS] [`(text='-i*sin(pi/2)')`](application/test_gate_library.py#L56)
  - [PASS] [`(text='')`](application/test_gate_library.py#L56)
  - [PASS] [`(text='abc')`](application/test_gate_library.py#L56)
  - [PASS] [`(text='1/0')`](application/test_gate_library.py#L56)
  - [PASS] [`(text="__import__('os')")`](application/test_gate_library.py#L56)
- <a id="test_rounded_unitaries_are_accepted_and_others_rejected"></a>[PASS] **[Rounded H passes validation. Invalid matrices and conflicting gate names are rejected.](application/test_gate_library.py#L32)**
  - [PASS] [`(entry=0.70710678)`](application/test_gate_library.py#L32)
  - [PASS] [`(entry=0.7071)`](application/test_gate_library.py#L32)
  - [PASS] [`(case='3 digits')`](application/test_gate_library.py#L32)
  - [PASS] [`(case='diag(1, 1.001)')`](application/test_gate_library.py#L32)
  - [PASS] [`(case='3x3 matrix')`](application/test_gate_library.py#L32)
  - [PASS] [`(case='NaN entry')`](application/test_gate_library.py#L32)
  - [PASS] [`(case='infinite entry')`](application/test_gate_library.py#L32)
  - [PASS] [`(case='huge entry')`](application/test_gate_library.py#L32)
  - [PASS] [`(case='built-in name')`](application/test_gate_library.py#L32)
  - [PASS] [`(case='name of another gate')`](application/test_gate_library.py#L32)
- <a id="test_two_wire_matrix_gate_on_reversed_wires"></a>[PASS] **[A named two-wire matrix on q3 and q0 matches applying the matrix to those wires directly.](application/test_gate_library.py#L79)**

### Qasm file

- <a id="test_controlled_custom_matrix_preserves_wire_order_and_phase"></a>[PASS] **[A controlled composite on reordered wires preserves the matrix's relative phase.](application/test_qasm_file.py#L34)**
- <a id="test_controlled_phase_gates"></a>[PASS] **[CS and CT keep their pi / 2 and pi / 4 phases, also with an added control.](application/test_qasm_file.py#L61)**
- <a id="test_dense_matrix_definitions"></a>[PASS] **[One-, two- and three-wire OpenQASM definitions preserve every matrix entry and phase.](application/test_qasm_file.py#L19)**
  - [PASS] [`(width=1)`](application/test_qasm_file.py#L19)
  - [PASS] [`(width=2)`](application/test_qasm_file.py#L19)
  - [PASS] [`(width=3)`](application/test_qasm_file.py#L19)

### Qasm import

- <a id="test_exported_circuit_imports_with_the_same_state"></a>[PASS] **[Round trips preserve amplitudes and custom gates. Initial bits become X gates.](application/test_qasm_import.py#L33)**
- <a id="test_gates_take_the_first_column_after_the_gates_crossing_their_wires"></a>[PASS] **[Preserve register order and place gates after earlier gates crossing their wires.](application/test_qasm_import.py#L60)**
- <a id="test_invalid_registers_and_unsupported_barriers_are_located"></a>[PASS] **[Reject oversized registers before allocation and report unsupported operations at the source.](application/test_qasm_import.py#L100)**
  - [PASS] [`(statement='qubit[2 ** 80] other;')`](application/test_qasm_import.py#L100)
  - [PASS] [`(statement='qubit q;')`](application/test_qasm_import.py#L100)
  - [PASS] [`(statement='barrier q;')`](application/test_qasm_import.py#L100)
  - [PASS] [`(statement='rx((-1) ** 0.5) q;')`](application/test_qasm_import.py#L100)
- <a id="test_unsupported_statements_are_reported_with_their_lines"></a>[PASS] **[Report source lines for unsupported statements and syntax errors.](application/test_qasm_import.py#L80)**

### Result labels

- <a id="test_measurement_outcomes_are_described_briefly"></a>[PASS] **[Full measurements show a ket. Partial measurements label the selected wires in their measurement basis.](application/test_result_labels.py#L35)**
- <a id="test_wire_state_labels"></a>[PASS] **[Reduced states distinguish plus, minus, other pure states and mixed wires with identical marginals. Every pure state shares one explanation and mixed wires get another.](application/test_result_labels.py#L17)**
  - [PASS] [`(density=False, initial='0', gates=())`](application/test_result_labels.py#L17)
  - [PASS] [`(density=False, initial='1', gates=())`](application/test_result_labels.py#L17)
  - [PASS] [`(density=False, initial='0', gates=('H',))`](application/test_result_labels.py#L17)
  - [PASS] [`(density=False, initial='1', gates=('H',))`](application/test_result_labels.py#L17)
  - [PASS] [`(density=False, initial='0', gates=('H', 'S'))`](application/test_result_labels.py#L17)
  - [PASS] [`(density=True, initial='0', gates=())`](application/test_result_labels.py#L17)
  - [PASS] [`(density=True, initial='1', gates=())`](application/test_result_labels.py#L17)
  - [PASS] [`(density=True, initial='0', gates=('H',))`](application/test_result_labels.py#L17)
  - [PASS] [`(density=True, initial='1', gates=('H',))`](application/test_result_labels.py#L17)
  - [PASS] [`(density=True, initial='0', gates=('H', 'S'))`](application/test_result_labels.py#L17)

### Runner

- <a id="test_column_count_preserves_empty_columns"></a>[PASS] **[Leading, internal and trailing empty columns retain their positions on import.](application/test_runner.py#L225)**
  - [PASS] [`(columns=[])`](application/test_runner.py#L225)
  - [PASS] [`(columns=[[], []])`](application/test_runner.py#L225)
  - [PASS] [`(columns=[[], [{'gate': 'H', 'wires': [0]}], [], [{'gate': 'CNOT', 'wires': [0, 1]}], [], []])`](application/test_runner.py#L225)
- <a id="test_invalid_wires_are_rejected_before_running"></a>[PASS] **[Document import and Python construction reject invalid wires at placement validation.](application/test_runner.py#L215)**
  - [PASS] [`(wires=(0, 0))`](application/test_runner.py#L215)
  - [PASS] [`(wires=(0, 2))`](application/test_runner.py#L215)
  - [PASS] [`(wires=(-1, 1))`](application/test_runner.py#L215)
  - [PASS] [`(wires=(True, False))`](application/test_runner.py#L215)
  - [PASS] [`(wires=(0, 1.0))`](application/test_runner.py#L215)
- <a id="test_bell_state_matches_python"></a>[PASS] **[The server returns every Bell-state outcome at full precision, as the Python run does.](application/test_runner.py#L134)**
- <a id="test_circuit_gate_in_a_request"></a>[PASS] **[A request defining a Bell gate from a circuit on q3 and q1 gives the same state as the Python definition.](application/test_runner.py#L163)**
- <a id="test_density_request_returns_probabilities_and_matrix"></a>[PASS] **[A density-matrix run returns each outcome's probability and the matrix, since it has no amplitudes.](application/test_runner.py#L178)**
- <a id="test_invalid_requests_return_an_error"></a>[PASS] **[Invalid circuits and settings, and registers too large for the chosen simulation, return status 400.](application/test_runner.py#L187)**
  - [PASS] [`(case='unknown gate')`](application/test_runner.py#L187)
  - [PASS] [`(case='missing wire')`](application/test_runner.py#L187)
  - [PASS] [`(case='wire outside register')`](application/test_runner.py#L187)
  - [PASS] [`(case='boolean wire')`](application/test_runner.py#L187)
  - [PASS] [`(case='oversized angle')`](application/test_runner.py#L187)
  - [PASS] [`(case='negative seed')`](application/test_runner.py#L187)
  - [PASS] [`(case='noise above 1')`](application/test_runner.py#L187)
  - [PASS] [`(case='density not a boolean')`](application/test_runner.py#L187)
  - [PASS] [`(case='idle noise not a boolean')`](application/test_runner.py#L187)
  - [PASS] [`(case='unknown basis')`](application/test_runner.py#L187)
  - [PASS] [`(case='21 qubits as a state vector')`](application/test_runner.py#L187)
  - [PASS] [`(case='11 qubits as a density matrix')`](application/test_runner.py#L187)
- <a id="test_measure_returned_state_twice"></a>[PASS] **[HTTP measurement retains every wire and repeats in the same basis on a second request.](application/test_runner.py#L145)**
- <a id="test_columns_run_in_order"></a>[PASS] **[Gates run by column, not in the order they were placed.](application/test_runner.py#L45)**
- <a id="test_qiskit_refuses_settings_it_cannot_run"></a>[PASS] **[Called directly, an external simulator such as Qiskit rejects noise and a density matrix instead of returning an ideal state.](application/test_runner.py#L51)**
- <a id="test_simulator_and_server_import_without_qt"></a>[PASS] **[The simulator, editor session and server import while Qt is blocked.](application/test_runner.py#L57)**
- <a id="test_bad_lengths_are_rejected_before_read"></a>[PASS] **[Missing, malformed, ambiguous and oversized lengths get a client error before reading.](application/test_runner.py#L239)**
  - [PASS] [`(lengths=[])`](application/test_runner.py#L239)
  - [PASS] [`(lengths=['-1'])`](application/test_runner.py#L239)
  - [PASS] [`(lengths=['1.5'])`](application/test_runner.py#L239)
  - [PASS] [`(lengths=['1', '2'])`](application/test_runner.py#L239)
  - [PASS] [`(lengths=['1048577'])`](application/test_runner.py#L239)
- <a id="test_shots_above_density_limit"></a>[PASS] **[Wide noisy state-vector circuits still return counts when the exact reference cannot fit.](application/test_runner.py#L97)**
- <a id="test_shots_use_selected_measurement_basis"></a>[PASS] **[H on zero always yields plus in the Hadamard basis in both simulation modes.](application/test_runner.py#L77)**
  - [PASS] [`(density=False)`](application/test_runner.py#L77)
  - [PASS] [`(density=True)`](application/test_runner.py#L77)
- <a id="test_trajectories_draw_fresh_noise_and_replay_by_seed"></a>[PASS] **[Noise after Z on zero gives both bit values and the same counts when replayed.](application/test_runner.py#L86)**

### Validation

- <a id="test_invalid_initialization"></a>[PASS] **[Invalid register sizes are rejected, and invalid input bits preserve the previous state.](application/test_validation.py#L46)**
  - [PASS] [`(count=0)`](application/test_validation.py#L46)
  - [PASS] [`(count=-1)`](application/test_validation.py#L46)
  - [PASS] [`(count=2.5)`](application/test_validation.py#L46)
  - [PASS] [`(bits='0')`](application/test_validation.py#L46)
  - [PASS] [`(bits='000')`](application/test_validation.py#L46)
  - [PASS] [`(bits='0x')`](application/test_validation.py#L46)
  - [PASS] [`(bits=[0, 2])`](application/test_validation.py#L46)
  - [PASS] [`(bits=[0, 0.5])`](application/test_validation.py#L46)
- <a id="test_reject_invalid_gates"></a>[PASS] **[Invalid gates leave the state intact.](application/test_validation.py#L13)**
  - [PASS] [`(gate='missing', wires=(0,))`](application/test_validation.py#L13)
  - [PASS] [`(gate='H', wires=())`](application/test_validation.py#L13)
  - [PASS] [`(gate='H', wires=(-1,))`](application/test_validation.py#L13)
  - [PASS] [`(gate='X', wires=(2,))`](application/test_validation.py#L13)
  - [PASS] [`(gate='CNOT', wires=(0,))`](application/test_validation.py#L13)
  - [PASS] [`(gate='CNOT', wires=(0, 0))`](application/test_validation.py#L13)
  - [PASS] [`(gate=[[1, 0], [0, 1]], wires=(0, 1))`](application/test_validation.py#L13)
  - [PASS] [`(gate=[[0.5, 0.5], [0.5, 0.5]], wires=(0,))`](application/test_validation.py#L13)
  - [PASS] [`(gate=[[5, 4], [3, 7]], wires=(0,))`](application/test_validation.py#L13)

### Backends

- <a id="test_compare_backends_shows_every_simulators_state"></a>[PASS] **[Backend comparison shows Bell amplitudes alongside the reference and explains skipped noisy runs.](application/window/test_backends.py#L83)**
- <a id="test_export_python_saves_a_script_for_each_simulator"></a>[PASS] **[The Integration menu holds both imports and exports and Compare backends. Each simulator's export saves a named script in the exports folder, and the Qiskit script builds qc and runs it.](application/window/test_backends.py#L67)**
- <a id="test_import_qasm_replaces_the_circuit_only_once_read"></a>[PASS] **[A failed QASM import preserves the editor. A valid import opens as an unsaved circuit.](application/window/test_backends.py#L28)**
- <a id="test_closing_during_a_qiskit_run_drops_its_result"></a>[PASS] **[Closing while a Qiskit call is held stops the run at once. The call returns later without publishing a result or touching the deleted window.](application/window/test_backends.py#L194)**
- <a id="test_held_qiskit_run_keeps_the_window_responsive"></a>[PASS] **[While Qiskit runs, the window handles events and blocks duplicate runs and circuit edits.](application/window/test_backends.py#L161)**
- <a id="test_qiskit_aer_runs_noise_as_a_density_matrix_and_plots_noisy_shots"></a>[PASS] **[Aer shows exact noisy probabilities in density mode and sampled noisy counts in state-vector mode.](application/window/test_backends.py#L265)**
- <a id="test_qiskit_explains_each_conflict_then_runs"></a>[PASS] **[Qiskit reports incompatible settings and shows results after a valid state-vector run.](application/window/test_backends.py#L213)**
- <a id="test_result_keeps_its_simulator_until_another_run_succeeds"></a>[PASS] **[A QuikQuak result still says QuikQuak after choosing Qiskit and after a Qiskit run fails. A successful Qiskit run takes over, and Compare states names both simulators.](application/window/test_backends.py#L301)**
- <a id="test_without_qiskit_the_app_explains_how_to_install_it"></a>[PASS] **[Without the qiskit package the app opens with QuikQuak selected and still lists Qiskit. Choosing it shows how to install the dependencies and disables Run, and QuikQuak still runs.](application/window/test_backends.py#L342)**

### Custom gates

- <a id="test_closing_asks_about_gates_saved_nowhere"></a>[PASS] **[Closing asks before losing a custom gate that no saved file holds. Saving a circuit that uses it settles it.](application/window/test_custom_gates.py#L304)**
- <a id="test_name_conflicts_and_bad_gate_files"></a>[PASS] **[A clashing gate in an opened circuit is renamed or replaced by mine. A cancel or a bad gate file changes nothing.](application/window/test_custom_gates.py#L175)**
- <a id="test_opening_a_gate_follows_the_gate_chosen"></a>[PASS] **[Use mine with a local matrix gate keeps the open circuit and edits nothing. Cancel leaves the palette alone.](application/window/test_custom_gates.py#L231)**
- <a id="test_overwriting_last_saved_copy_restores_close_warning"></a>[PASS] **[A gate survives overwriting one copy, but losing its last file triggers the close warning.](application/window/test_custom_gates.py#L280)**
- <a id="test_saving_a_gate_keeps_the_other_gates_in_its_file"></a>[PASS] **[Editing one of two independent gates in a file and saving it rewrites only that gate.](application/window/test_custom_gates.py#L257)**
- <a id="test_custom_gate_can_be_deleted_only_after_removing_it"></a>[PASS] **[A placed custom gate shows its matrix but cannot be deleted until it is removed from the circuit.](application/window/test_custom_gates.py#L331)**
- <a id="test_large_gate_shows_a_note_instead_of_its_matrix"></a>[PASS] **[A six-wire gate shows a note instead of building its 64x64 matrix table.](application/window/test_custom_gates.py#L356)**
- <a id="test_create_or_create_and_save"></a>[PASS] **[Create adds an unsaved gate. Create and save... stays open after a cancel or failed write, then saves the gate with its base.](application/window/test_custom_gates.py#L127)**
- <a id="test_define_matrix_gate_place_and_run"></a>[PASS] **[A typed matrix becomes a palette gate that runs like its matrix. A nonunitary one cannot be added.](application/window/test_custom_gates.py#L92)**
- <a id="test_define_open_edit_and_save_gate"></a>[PASS] **[A saved gate from a circuit opens for editing and saves back to its own file, and an older circuit can use mine.](application/window/test_custom_gates.py#L32)**

### Debugger

- <a id="test_change_basis_after_measurement"></a>[PASS] **[Switching basis measures the collapsed Bell pair and preserves its spectator wire in both run modes.](application/window/test_debugger.py#L117)**
  - [PASS] [`(density=False, inline=False)`](application/window/test_debugger.py#L117)
  - [PASS] [`(density=False, inline=True)`](application/window/test_debugger.py#L117)
  - [PASS] [`(density=True, inline=False)`](application/window/test_debugger.py#L117)
  - [PASS] [`(density=True, inline=True)`](application/window/test_debugger.py#L117)
- <a id="test_debug_menu_opens_independent_window"></a>[PASS] **[Both debuggers group gates in occupied columns and navigate their results independently.](application/window/test_debugger.py#L150)**
- <a id="test_debug_phase_and_matrix"></a>[PASS] **[Run and debug share amplitude and phase formatting, and an open matrix follows Back and Next.](application/window/test_debugger.py#L24)**
- <a id="test_debug_seed_and_bell_wires"></a>[PASS] **[Bell wire readouts and their hover explanations track each gate, and a seeded noisy run reproduces its state after Back.](application/window/test_debugger.py#L59)**
- <a id="test_measure_paused_editor_state"></a>[PASS] **[A paused measurement respects wire and basis selection and survives backward and forward stepping.](application/window/test_debugger.py#L87)**

### Editing

- <a id="test_export_qasm_keeps_unsaved_editor_state"></a>[PASS] **[Export from Integration into the default folder without saving the project.](application/window/test_editing.py#L171)**
- <a id="test_opened_circuit_shows_trailing_empty_columns"></a>[PASS] **[An opened circuit shows all 30 of its empty columns, so a gate can be dropped in the last one.](application/window/test_editing.py#L236)**
- <a id="test_save_new_open_and_run"></a>[PASS] **[A saved circuit reopens after New circuit and runs the same, with its name in the heading. An invalid file leaves it open.](application/window/test_editing.py#L194)**
- <a id="test_drag_bell_pair_after_removing_a_gate"></a>[PASS] **[Dragging H and CNOT after right-clicking away a stray X gives the Python Bell state.](application/window/test_editing.py#L26)**
- <a id="test_drag_cy_onto_reversed_nonadjacent_wires"></a>[PASS] **[Dragging CY from q3 to q0 turns 0001 into +i on 1001. From q0 to q3, 0001 is unchanged.](application/window/test_editing.py#L44)**
  - [PASS] [`(wires=(3, 0))`](application/window/test_editing.py#L44)
  - [PASS] [`(wires=(0, 3))`](application/window/test_editing.py#L44)
- <a id="test_restart_toffoli_in_another_step"></a>[PASS] **[Choosing a new column restarts Toffoli at its first control.](application/window/test_editing.py#L85)**
- <a id="test_retry_cnot_target"></a>[PASS] **[A CNOT keeps its control after a duplicate or blocked target.](application/window/test_editing.py#L66)**
- <a id="test_rotation_angles_are_edited_saved_and_exported"></a>[PASS] **[Edited rotation angles survive save, reopen and QASM export. Cancelling an angle discards the placement.](application/window/test_editing.py#L106)**
  - [PASS] [`(source='QASM')`](application/window/test_editing.py#L106)
  - [PASS] [`(source='Qiskit')`](application/window/test_editing.py#L106)
- <a id="test_lowering_qubits_asks_before_removing_gates"></a>[PASS] **[Lowering the qubit count asks before removing gates. Cancel keeps them, and OK removes them.](application/window/test_editing.py#L284)**
- <a id="test_prompt_before_replacing_unsaved_changes"></a>[PASS] **[Opening, starting a new circuit or closing asks first. Cancel keeps the circuit, and Don't save goes ahead.](application/window/test_editing.py#L266)**

### Ibm

- <a id="test_api_key_stays_in_the_credential_store"></a>[PASS] **[Connect keeps the key in the credential store only: no log line, saved circuit or export contains it. Forget key removes it.](application/window/test_ibm.py#L206)**
- <a id="test_submit_to_a_chosen_device_then_reopen_the_job_by_id"></a>[PASS] **[Submit a compiled circuit to the selected device and reopen its job to retrieve counts in wire order.](application/window/test_ibm.py#L143)**

### Results

- <a id="test_changing_sources_during_a_comparison_computes_only_the_last_choice"></a>[PASS] **[Choices made while a fidelity calculation runs replace each other, so only the last one runs next.](application/window/test_results.py#L409)**
- <a id="test_compare_previous_and_current_results"></a>[PASS] **[Previous is the last run once the edited circuit runs, then the state just before a measurement. A measured Bell pair has fidelity 0.5 with the pair.](application/window/test_results.py#L449)**
- <a id="test_compare_with_imported_circuits"></a>[PASS] **[An imported circuit uses its saved settings once, and a width mismatch leaves the editor result intact.](application/window/test_results.py#L490)**
- <a id="test_measure_counts_wires_whose_names_do_not_fit"></a>[PASS] **[Measure names four wires when it has room and counts them when squeezed. The tooltip always names them.](application/window/test_results.py#L394)**
- <a id="test_measure_one_bell_wire_chosen_on_the_circuit"></a>[PASS] **[Clicked wires are named top to bottom. Measuring q0 alone settles both Bell wires and leaves q2 at 50%.](application/window/test_results.py#L341)**
- <a id="test_wire_choice_lasts_until_a_new_circuit"></a>[PASS] **[Wires chosen with the keyboard stay chosen through Run and repeated measurements, lose a removed wire, and reset on New.](application/window/test_results.py#L372)**
- <a id="test_select_qubit_and_measure_with_bloch_sphere_open"></a>[PASS] **[Switch between an entangled wire and a pure wire, then see the measured state.](application/window/test_results.py#L260)**
- <a id="test_shot_plot_compares_bell_outcomes"></a>[PASS] **[The shot window plots exact and sampled Bell probabilities, repeats the same counts for a seed typed in it, and preserves the editor result.](application/window/test_results.py#L287)**
- <a id="test_density_run_measured_in_plus_minus_basis_and_reopened"></a>[PASS] **[A density-matrix run shows probabilities only and measures in the +/- basis. Both choices reopen with the file.](application/window/test_results.py#L32)**
- <a id="test_inspect_matrix_and_wire_probabilities"></a>[PASS] **[Inspect the matrix and marginals, which follow a measurement of q1 and then of every wire, and clear after an edit.](application/window/test_results.py#L62)**
- <a id="test_mode_switch_preserves_loaded_noise"></a>[PASS] **[A mode-only edit preserves a small noise probability through save, reopen and run.](application/window/test_results.py#L155)**
- <a id="test_noisy_state_vector_run_is_labelled"></a>[PASS] **[Flip marks follow the last run, respect the saved idle-noise setting and clear on a gate edit.](application/window/test_results.py#L171)**
- <a id="test_run_shows_each_wire_starting_state"></a>[PASS] **[Starting bits survive settings changes and clear on wire or gate edits.](application/window/test_results.py#L99)**
- <a id="test_seed_replays_a_noisy_run"></a>[PASS] **[A random run shows its seed beside the empty input. Typing it replays the run and saves it with the circuit.](application/window/test_results.py#L215)**
- <a id="test_wire_returned_to_zero_reads_zero"></a>[PASS] **[After two Hadamards, q0 displays zero despite floating-point roundoff.](application/window/test_results.py#L146)**

### Window

- <a id="test_close_during_run"></a>[PASS] **[Closing during a run discards unfinished results.](application/window/test_window.py#L83)**
- <a id="test_retry_after_error"></a>[PASS] **[A failed run returns to the editor and can be retried.](application/window/test_window.py#L70)**
- <a id="test_run_then_measure"></a>[PASS] **[Run shows loading, then the Bell pair can be measured.](application/window/test_window.py#L48)**
- <a id="test_wide_registers_can_be_edited_but_run_reports_the_limit"></a>[PASS] **[101 qubits is refused. 40 qubits takes a typed 40-bit initial state, and Run reports the state-vector limit.](application/window/test_window.py#L20)**
- <a id="test_disposing_window_destroys_run_timer"></a>[PASS] **[Disposing of a busy window destroys its timer.](application/window/test_window.py#L141)**
- <a id="test_replacing_and_clearing_results"></a>[PASS] **[Rerunning keeps only the current and previous results to compare, and clearing the circuit keeps both.](application/window/test_window.py#L121)**
- <a id="test_logo_below_results"></a>[PASS] **[QuikQuak shows its duck icon and shares a footer with the course logo.](application/window/test_window.py#L98)**

## Backend tests

### Aer

- <a id="test_density_matrices_match_quikquak"></a>[PASS] **[Without noise, with noise on each gate's wires, and with idle noise, Aer's density matrix equals QuikQuak's.](backends/test_aer.py#L31)**
  - [PASS] [`(p=0, idle_noise=False)`](backends/test_aer.py#L31)
  - [PASS] [`(p=0.1, idle_noise=False)`](backends/test_aer.py#L31)
  - [PASS] [`(p=0.1, idle_noise=True)`](backends/test_aer.py#L31)
- <a id="test_noisy_shot_counts_approach_the_exact_probabilities"></a>[PASS] **[20,000 noisy state-vector shots, each drawing its own flips, come within 0.02 of QuikQuak's exact probabilities in either basis.](backends/test_aer.py#L39)**
  - [PASS] [`(basis='computational')`](backends/test_aer.py#L39)
  - [PASS] [`(basis='hadamard')`](backends/test_aer.py#L39)

### Backend comparison

- <a id="test_aer_compares_noise_as_a_density_matrix"></a>[PASS] **[With noise, Qiskit Aer's density matrix matches QuikQuak's. A noisy state vector is one random run, so Aer skips it.](backends/test_backend_comparison.py#L83)**
- <a id="test_density_reference_compares_with_the_density_matrix"></a>[PASS] **[An ideal state vector matches its density matrix.](backends/test_backend_comparison.py#L75)**
  - [PASS] [`(simulator='Qiskit')`](backends/test_backend_comparison.py#L75)
  - [PASS] [`(simulator='Cirq')`](backends/test_backend_comparison.py#L75)
- <a id="test_every_simulator_matches_quikquak"></a>[PASS] **[All backends agree on wire order, relative phase and a non-adjacent controlled gate.](backends/test_backend_comparison.py#L29)**
  - [PASS] [`(circuit='asymmetric wire pattern', simulator='Qiskit')`](backends/test_backend_comparison.py#L29)
  - [PASS] [`(circuit='asymmetric wire pattern', simulator='Qiskit Aer')`](backends/test_backend_comparison.py#L29)
  - [PASS] [`(circuit='asymmetric wire pattern', simulator='TKET (WIP)')`](backends/test_backend_comparison.py#L29)
  - [PASS] [`(circuit='asymmetric wire pattern', simulator='Cirq')`](backends/test_backend_comparison.py#L29)
  - [PASS] [`(circuit='asymmetric wire pattern', simulator='Q# (WIP)')`](backends/test_backend_comparison.py#L29)
  - [PASS] [`(circuit='asymmetric wire pattern', simulator='PennyLane')`](backends/test_backend_comparison.py#L29)
  - [PASS] [`(circuit='asymmetric wire pattern', simulator='Amazon Braket')`](backends/test_backend_comparison.py#L29)
  - [PASS] [`(circuit='rotation with relative phase', simulator='Qiskit')`](backends/test_backend_comparison.py#L29)
  - [PASS] [`(circuit='rotation with relative phase', simulator='Qiskit Aer')`](backends/test_backend_comparison.py#L29)
  - [PASS] [`(circuit='rotation with relative phase', simulator='TKET (WIP)')`](backends/test_backend_comparison.py#L29)
  - [PASS] [`(circuit='rotation with relative phase', simulator='Cirq')`](backends/test_backend_comparison.py#L29)
  - [PASS] [`(circuit='rotation with relative phase', simulator='Q# (WIP)')`](backends/test_backend_comparison.py#L29)
  - [PASS] [`(circuit='rotation with relative phase', simulator='PennyLane')`](backends/test_backend_comparison.py#L29)
  - [PASS] [`(circuit='rotation with relative phase', simulator='Amazon Braket')`](backends/test_backend_comparison.py#L29)
  - [PASS] [`(circuit='non-adjacent controlled custom gate', simulator='Qiskit')`](backends/test_backend_comparison.py#L29)
  - [PASS] [`(circuit='non-adjacent controlled custom gate', simulator='Qiskit Aer')`](backends/test_backend_comparison.py#L29)
  - [PASS] [`(circuit='non-adjacent controlled custom gate', simulator='TKET (WIP)')`](backends/test_backend_comparison.py#L29)
  - [PASS] [`(circuit='non-adjacent controlled custom gate', simulator='Cirq')`](backends/test_backend_comparison.py#L29)
  - [PASS] [`(circuit='non-adjacent controlled custom gate', simulator='Q# (WIP)')`](backends/test_backend_comparison.py#L29)
  - [PASS] [`(circuit='non-adjacent controlled custom gate', simulator='PennyLane')`](backends/test_backend_comparison.py#L29)
  - [PASS] [`(circuit='non-adjacent controlled custom gate', simulator='Amazon Braket')`](backends/test_backend_comparison.py#L29)
- <a id="test_global_phase_is_reported_but_a_relative_phase_differs"></a>[PASS] **[A global phase matches. A relative phase flip changes the state.](backends/test_backend_comparison.py#L51)**
- <a id="test_runs_that_cannot_compare_say_why"></a>[PASS] **[Distinguish unsupported runs, SDK failures and a missing reference result.](backends/test_backend_comparison.py#L91)**

### Python export

- <a id="test_imported_qasm_exports_to_python"></a>[PASS] **[A QASM round trip followed by Python export preserves the state.](backends/test_python_export.py#L48)**
  - [PASS] [`(circuit='no gates', simulator='Qiskit')`](backends/test_python_export.py#L48)
  - [PASS] [`(circuit='no gates', simulator='TKET (WIP)')`](backends/test_python_export.py#L48)
  - [PASS] [`(circuit='no gates', simulator='Cirq')`](backends/test_python_export.py#L48)
  - [PASS] [`(circuit='no gates', simulator='Q# (WIP)')`](backends/test_python_export.py#L48)
  - [PASS] [`(circuit='no gates', simulator='PennyLane')`](backends/test_python_export.py#L48)
  - [PASS] [`(circuit='no gates', simulator='Amazon Braket')`](backends/test_python_export.py#L48)
  - [PASS] [`(circuit='asymmetric wire pattern', simulator='Qiskit')`](backends/test_python_export.py#L48)
  - [PASS] [`(circuit='asymmetric wire pattern', simulator='TKET (WIP)')`](backends/test_python_export.py#L48)
  - [PASS] [`(circuit='asymmetric wire pattern', simulator='Cirq')`](backends/test_python_export.py#L48)
  - [PASS] [`(circuit='asymmetric wire pattern', simulator='Q# (WIP)')`](backends/test_python_export.py#L48)
  - [PASS] [`(circuit='asymmetric wire pattern', simulator='PennyLane')`](backends/test_python_export.py#L48)
  - [PASS] [`(circuit='asymmetric wire pattern', simulator='Amazon Braket')`](backends/test_python_export.py#L48)
  - [PASS] [`(circuit='rotations with relative phase', simulator='Qiskit')`](backends/test_python_export.py#L48)
  - [PASS] [`(circuit='rotations with relative phase', simulator='TKET (WIP)')`](backends/test_python_export.py#L48)
  - [PASS] [`(circuit='rotations with relative phase', simulator='Cirq')`](backends/test_python_export.py#L48)
  - [PASS] [`(circuit='rotations with relative phase', simulator='Q# (WIP)')`](backends/test_python_export.py#L48)
  - [PASS] [`(circuit='rotations with relative phase', simulator='PennyLane')`](backends/test_python_export.py#L48)
  - [PASS] [`(circuit='rotations with relative phase', simulator='Amazon Braket')`](backends/test_python_export.py#L48)
  - [PASS] [`(circuit='non-adjacent controlled custom gate', simulator='Qiskit')`](backends/test_python_export.py#L48)
  - [PASS] [`(circuit='non-adjacent controlled custom gate', simulator='TKET (WIP)')`](backends/test_python_export.py#L48)
  - [PASS] [`(circuit='non-adjacent controlled custom gate', simulator='Cirq')`](backends/test_python_export.py#L48)
  - [PASS] [`(circuit='non-adjacent controlled custom gate', simulator='Q# (WIP)')`](backends/test_python_export.py#L48)
  - [PASS] [`(circuit='non-adjacent controlled custom gate', simulator='PennyLane')`](backends/test_python_export.py#L48)
  - [PASS] [`(circuit='non-adjacent controlled custom gate', simulator='Amazon Braket')`](backends/test_python_export.py#L48)
  - [PASS] [`(circuit='nested controls and an idle wire', simulator='Qiskit')`](backends/test_python_export.py#L48)
  - [PASS] [`(circuit='nested controls and an idle wire', simulator='TKET (WIP)')`](backends/test_python_export.py#L48)
  - [PASS] [`(circuit='nested controls and an idle wire', simulator='Cirq')`](backends/test_python_export.py#L48)
  - [PASS] [`(circuit='nested controls and an idle wire', simulator='Q# (WIP)')`](backends/test_python_export.py#L48)
  - [PASS] [`(circuit='nested controls and an idle wire', simulator='PennyLane')`](backends/test_python_export.py#L48)
  - [PASS] [`(circuit='nested controls and an idle wire', simulator='Amazon Braket')`](backends/test_python_export.py#L48)
  - [PASS] [`(circuit='every built-in gate', simulator='Qiskit')`](backends/test_python_export.py#L48)
  - [PASS] [`(circuit='every built-in gate', simulator='TKET (WIP)')`](backends/test_python_export.py#L48)
  - [PASS] [`(circuit='every built-in gate', simulator='Cirq')`](backends/test_python_export.py#L48)
  - [PASS] [`(circuit='every built-in gate', simulator='Q# (WIP)')`](backends/test_python_export.py#L48)
  - [PASS] [`(circuit='every built-in gate', simulator='PennyLane')`](backends/test_python_export.py#L48)
  - [PASS] [`(circuit='every built-in gate', simulator='Amazon Braket')`](backends/test_python_export.py#L48)
- <a id="test_scripts_build_each_circuit"></a>[PASS] **[Each exported script starts from all zeros and its run reproduces QuikQuak's amplitudes.](backends/test_python_export.py#L35)**
  - [PASS] [`(circuit='no gates', simulator='Qiskit')`](backends/test_python_export.py#L35)
  - [PASS] [`(circuit='no gates', simulator='TKET (WIP)')`](backends/test_python_export.py#L35)
  - [PASS] [`(circuit='no gates', simulator='Cirq')`](backends/test_python_export.py#L35)
  - [PASS] [`(circuit='no gates', simulator='Q# (WIP)')`](backends/test_python_export.py#L35)
  - [PASS] [`(circuit='no gates', simulator='PennyLane')`](backends/test_python_export.py#L35)
  - [PASS] [`(circuit='no gates', simulator='Amazon Braket')`](backends/test_python_export.py#L35)
  - [PASS] [`(circuit='asymmetric wire pattern', simulator='Qiskit')`](backends/test_python_export.py#L35)
  - [PASS] [`(circuit='asymmetric wire pattern', simulator='TKET (WIP)')`](backends/test_python_export.py#L35)
  - [PASS] [`(circuit='asymmetric wire pattern', simulator='Cirq')`](backends/test_python_export.py#L35)
  - [PASS] [`(circuit='asymmetric wire pattern', simulator='Q# (WIP)')`](backends/test_python_export.py#L35)
  - [PASS] [`(circuit='asymmetric wire pattern', simulator='PennyLane')`](backends/test_python_export.py#L35)
  - [PASS] [`(circuit='asymmetric wire pattern', simulator='Amazon Braket')`](backends/test_python_export.py#L35)
  - [PASS] [`(circuit='rotations with relative phase', simulator='Qiskit')`](backends/test_python_export.py#L35)
  - [PASS] [`(circuit='rotations with relative phase', simulator='TKET (WIP)')`](backends/test_python_export.py#L35)
  - [PASS] [`(circuit='rotations with relative phase', simulator='Cirq')`](backends/test_python_export.py#L35)
  - [PASS] [`(circuit='rotations with relative phase', simulator='Q# (WIP)')`](backends/test_python_export.py#L35)
  - [PASS] [`(circuit='rotations with relative phase', simulator='PennyLane')`](backends/test_python_export.py#L35)
  - [PASS] [`(circuit='rotations with relative phase', simulator='Amazon Braket')`](backends/test_python_export.py#L35)
  - [PASS] [`(circuit='non-adjacent controlled custom gate', simulator='Qiskit')`](backends/test_python_export.py#L35)
  - [PASS] [`(circuit='non-adjacent controlled custom gate', simulator='TKET (WIP)')`](backends/test_python_export.py#L35)
  - [PASS] [`(circuit='non-adjacent controlled custom gate', simulator='Cirq')`](backends/test_python_export.py#L35)
  - [PASS] [`(circuit='non-adjacent controlled custom gate', simulator='Q# (WIP)')`](backends/test_python_export.py#L35)
  - [PASS] [`(circuit='non-adjacent controlled custom gate', simulator='PennyLane')`](backends/test_python_export.py#L35)
  - [PASS] [`(circuit='non-adjacent controlled custom gate', simulator='Amazon Braket')`](backends/test_python_export.py#L35)
  - [PASS] [`(circuit='nested controls and an idle wire', simulator='Qiskit')`](backends/test_python_export.py#L35)
  - [PASS] [`(circuit='nested controls and an idle wire', simulator='TKET (WIP)')`](backends/test_python_export.py#L35)
  - [PASS] [`(circuit='nested controls and an idle wire', simulator='Cirq')`](backends/test_python_export.py#L35)
  - [PASS] [`(circuit='nested controls and an idle wire', simulator='Q# (WIP)')`](backends/test_python_export.py#L35)
  - [PASS] [`(circuit='nested controls and an idle wire', simulator='PennyLane')`](backends/test_python_export.py#L35)
  - [PASS] [`(circuit='nested controls and an idle wire', simulator='Amazon Braket')`](backends/test_python_export.py#L35)
  - [PASS] [`(circuit='every built-in gate', simulator='Qiskit')`](backends/test_python_export.py#L35)
  - [PASS] [`(circuit='every built-in gate', simulator='TKET (WIP)')`](backends/test_python_export.py#L35)
  - [PASS] [`(circuit='every built-in gate', simulator='Cirq')`](backends/test_python_export.py#L35)
  - [PASS] [`(circuit='every built-in gate', simulator='Q# (WIP)')`](backends/test_python_export.py#L35)
  - [PASS] [`(circuit='every built-in gate', simulator='PennyLane')`](backends/test_python_export.py#L35)
  - [PASS] [`(circuit='every built-in gate', simulator='Amazon Braket')`](backends/test_python_export.py#L35)

### Simulator agreement

- <a id="test_named_circuits_match"></a>[PASS] **[Backend states agree on wire order, relative phases and supported gate definitions.](backends/test_simulator_agreement.py#L53)**
  - [PASS] [`(simulator='Qiskit', circuit='no gates')`](backends/test_simulator_agreement.py#L53)
  - [PASS] [`(simulator='Qiskit Aer', circuit='no gates')`](backends/test_simulator_agreement.py#L53)
  - [PASS] [`(simulator='TKET (WIP)', circuit='no gates')`](backends/test_simulator_agreement.py#L53)
  - [PASS] [`(simulator='Cirq', circuit='no gates')`](backends/test_simulator_agreement.py#L53)
  - [PASS] [`(simulator='Q# (WIP)', circuit='no gates')`](backends/test_simulator_agreement.py#L53)
  - [PASS] [`(simulator='PennyLane', circuit='no gates')`](backends/test_simulator_agreement.py#L53)
  - [PASS] [`(simulator='Amazon Braket', circuit='no gates')`](backends/test_simulator_agreement.py#L53)
  - [PASS] [`(circuit='no gates')`](backends/test_simulator_agreement.py#L53)
  - [PASS] [`(simulator='Qiskit', circuit='asymmetric wire pattern')`](backends/test_simulator_agreement.py#L53)
  - [PASS] [`(simulator='Qiskit Aer', circuit='asymmetric wire pattern')`](backends/test_simulator_agreement.py#L53)
  - [PASS] [`(simulator='TKET (WIP)', circuit='asymmetric wire pattern')`](backends/test_simulator_agreement.py#L53)
  - [PASS] [`(simulator='Cirq', circuit='asymmetric wire pattern')`](backends/test_simulator_agreement.py#L53)
  - [PASS] [`(simulator='Q# (WIP)', circuit='asymmetric wire pattern')`](backends/test_simulator_agreement.py#L53)
  - [PASS] [`(simulator='PennyLane', circuit='asymmetric wire pattern')`](backends/test_simulator_agreement.py#L53)
  - [PASS] [`(simulator='Amazon Braket', circuit='asymmetric wire pattern')`](backends/test_simulator_agreement.py#L53)
  - [PASS] [`(circuit='asymmetric wire pattern')`](backends/test_simulator_agreement.py#L53)
  - [PASS] [`(simulator='Qiskit', circuit='rotations with relative phase')`](backends/test_simulator_agreement.py#L53)
  - [PASS] [`(simulator='Qiskit Aer', circuit='rotations with relative phase')`](backends/test_simulator_agreement.py#L53)
  - [PASS] [`(simulator='TKET (WIP)', circuit='rotations with relative phase')`](backends/test_simulator_agreement.py#L53)
  - [PASS] [`(simulator='Cirq', circuit='rotations with relative phase')`](backends/test_simulator_agreement.py#L53)
  - [PASS] [`(simulator='Q# (WIP)', circuit='rotations with relative phase')`](backends/test_simulator_agreement.py#L53)
  - [PASS] [`(simulator='PennyLane', circuit='rotations with relative phase')`](backends/test_simulator_agreement.py#L53)
  - [PASS] [`(simulator='Amazon Braket', circuit='rotations with relative phase')`](backends/test_simulator_agreement.py#L53)
  - [PASS] [`(circuit='rotations with relative phase')`](backends/test_simulator_agreement.py#L53)
  - [PASS] [`(simulator='Qiskit', circuit='non-adjacent controlled custom gate')`](backends/test_simulator_agreement.py#L53)
  - [PASS] [`(simulator='Qiskit Aer', circuit='non-adjacent controlled custom gate')`](backends/test_simulator_agreement.py#L53)
  - [PASS] [`(simulator='TKET (WIP)', circuit='non-adjacent controlled custom gate')`](backends/test_simulator_agreement.py#L53)
  - [PASS] [`(simulator='Cirq', circuit='non-adjacent controlled custom gate')`](backends/test_simulator_agreement.py#L53)
  - [PASS] [`(simulator='Q# (WIP)', circuit='non-adjacent controlled custom gate')`](backends/test_simulator_agreement.py#L53)
  - [PASS] [`(simulator='PennyLane', circuit='non-adjacent controlled custom gate')`](backends/test_simulator_agreement.py#L53)
  - [PASS] [`(simulator='Amazon Braket', circuit='non-adjacent controlled custom gate')`](backends/test_simulator_agreement.py#L53)
  - [PASS] [`(circuit='non-adjacent controlled custom gate')`](backends/test_simulator_agreement.py#L53)
  - [PASS] [`(simulator='Qiskit', circuit='nested controls and an idle wire')`](backends/test_simulator_agreement.py#L53)
  - [PASS] [`(simulator='Qiskit Aer', circuit='nested controls and an idle wire')`](backends/test_simulator_agreement.py#L53)
  - [PASS] [`(simulator='TKET (WIP)', circuit='nested controls and an idle wire')`](backends/test_simulator_agreement.py#L53)
  - [PASS] [`(simulator='Cirq', circuit='nested controls and an idle wire')`](backends/test_simulator_agreement.py#L53)
  - [PASS] [`(simulator='Q# (WIP)', circuit='nested controls and an idle wire')`](backends/test_simulator_agreement.py#L53)
  - [PASS] [`(simulator='PennyLane', circuit='nested controls and an idle wire')`](backends/test_simulator_agreement.py#L53)
  - [PASS] [`(simulator='Amazon Braket', circuit='nested controls and an idle wire')`](backends/test_simulator_agreement.py#L53)
  - [PASS] [`(circuit='nested controls and an idle wire')`](backends/test_simulator_agreement.py#L53)
  - [PASS] [`(simulator='Qiskit', circuit='every built-in gate')`](backends/test_simulator_agreement.py#L53)
  - [PASS] [`(simulator='Qiskit Aer', circuit='every built-in gate')`](backends/test_simulator_agreement.py#L53)
  - [PASS] [`(simulator='TKET (WIP)', circuit='every built-in gate')`](backends/test_simulator_agreement.py#L53)
  - [PASS] [`(simulator='Cirq', circuit='every built-in gate')`](backends/test_simulator_agreement.py#L53)
  - [PASS] [`(simulator='Q# (WIP)', circuit='every built-in gate')`](backends/test_simulator_agreement.py#L53)
  - [PASS] [`(simulator='PennyLane', circuit='every built-in gate')`](backends/test_simulator_agreement.py#L53)
  - [PASS] [`(simulator='Amazon Braket', circuit='every built-in gate')`](backends/test_simulator_agreement.py#L53)
  - [PASS] [`(circuit='every built-in gate')`](backends/test_simulator_agreement.py#L53)
- <a id="test_qiskit_runs_a_wide_controlled_gate_without_its_full_matrix"></a>[PASS] **[Qiskit runs the 12-wire controlled W in less than 16 MiB, though the gate's full matrix needs 256 MiB.](backends/test_simulator_agreement.py#L74)**
- <a id="test_random_circuits_match"></a>[PASS] **[Backends reproduce the reference amplitudes on ten seeded random circuits with supported gates.](backends/test_simulator_agreement.py#L59)**
  - [PASS] [`(simulator='Qiskit', seed=0)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='Qiskit Aer', seed=0)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='TKET (WIP)', seed=0)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='Cirq', seed=0)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='Q# (WIP)', seed=0)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='PennyLane', seed=0)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='Amazon Braket', seed=0)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(seed=0)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='Qiskit', seed=1)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='Qiskit Aer', seed=1)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='TKET (WIP)', seed=1)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='Cirq', seed=1)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='Q# (WIP)', seed=1)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='PennyLane', seed=1)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='Amazon Braket', seed=1)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(seed=1)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='Qiskit', seed=2)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='Qiskit Aer', seed=2)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='TKET (WIP)', seed=2)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='Cirq', seed=2)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='Q# (WIP)', seed=2)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='PennyLane', seed=2)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='Amazon Braket', seed=2)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(seed=2)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='Qiskit', seed=3)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='Qiskit Aer', seed=3)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='TKET (WIP)', seed=3)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='Cirq', seed=3)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='Q# (WIP)', seed=3)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='PennyLane', seed=3)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='Amazon Braket', seed=3)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(seed=3)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='Qiskit', seed=4)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='Qiskit Aer', seed=4)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='TKET (WIP)', seed=4)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='Cirq', seed=4)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='Q# (WIP)', seed=4)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='PennyLane', seed=4)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='Amazon Braket', seed=4)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(seed=4)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='Qiskit', seed=5)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='Qiskit Aer', seed=5)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='TKET (WIP)', seed=5)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='Cirq', seed=5)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='Q# (WIP)', seed=5)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='PennyLane', seed=5)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='Amazon Braket', seed=5)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(seed=5)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='Qiskit', seed=6)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='Qiskit Aer', seed=6)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='TKET (WIP)', seed=6)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='Cirq', seed=6)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='Q# (WIP)', seed=6)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='PennyLane', seed=6)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='Amazon Braket', seed=6)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(seed=6)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='Qiskit', seed=7)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='Qiskit Aer', seed=7)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='TKET (WIP)', seed=7)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='Cirq', seed=7)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='Q# (WIP)', seed=7)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='PennyLane', seed=7)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='Amazon Braket', seed=7)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(seed=7)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='Qiskit', seed=8)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='Qiskit Aer', seed=8)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='TKET (WIP)', seed=8)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='Cirq', seed=8)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='Q# (WIP)', seed=8)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='PennyLane', seed=8)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='Amazon Braket', seed=8)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(seed=8)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='Qiskit', seed=9)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='Qiskit Aer', seed=9)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='TKET (WIP)', seed=9)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='Cirq', seed=9)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='Q# (WIP)', seed=9)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='PennyLane', seed=9)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(simulator='Amazon Braket', seed=9)`](backends/test_simulator_agreement.py#L59)
  - [PASS] [`(seed=9)`](backends/test_simulator_agreement.py#L59)
- <a id="test_wide_controlled_gate_matches_or_is_refused"></a>[PASS] **[W under ten nested controls spans 12 wires. Simulators that apply controls run it; TKET and Braket explain their limits.](backends/test_simulator_agreement.py#L65)**
  - [PASS] [`(simulator='Qiskit')`](backends/test_simulator_agreement.py#L65)
  - [PASS] [`(simulator='Qiskit Aer')`](backends/test_simulator_agreement.py#L65)
  - [PASS] [`(simulator='Cirq')`](backends/test_simulator_agreement.py#L65)
  - [PASS] [`(simulator='Q# (WIP)')`](backends/test_simulator_agreement.py#L65)
  - [PASS] [`(simulator='PennyLane')`](backends/test_simulator_agreement.py#L65)
  - [PASS] [`(simulator='TKET (WIP)')`](backends/test_simulator_agreement.py#L65)
  - [PASS] [`(simulator='Amazon Braket')`](backends/test_simulator_agreement.py#L65)
- <a id="test_x_on_q0_gives_10_on_every_simulator"></a>[PASS] **[X on q0 of two qubits gives |10> on every simulator, with q0 as the left bit.](backends/test_simulator_agreement.py#L44)**
  - [PASS] [`(simulator='Qiskit')`](backends/test_simulator_agreement.py#L44)
  - [PASS] [`(simulator='Qiskit Aer')`](backends/test_simulator_agreement.py#L44)
  - [PASS] [`(simulator='TKET (WIP)')`](backends/test_simulator_agreement.py#L44)
  - [PASS] [`(simulator='Cirq')`](backends/test_simulator_agreement.py#L44)
  - [PASS] [`(simulator='Q# (WIP)')`](backends/test_simulator_agreement.py#L44)
  - [PASS] [`(simulator='PennyLane')`](backends/test_simulator_agreement.py#L44)
  - [PASS] [`(simulator='Amazon Braket')`](backends/test_simulator_agreement.py#L44)

## B. Minor tasks

- [PASS] [Each fixed built-in matrix satisfies U.conj().T @ U = I.](#test_all_builtin_gates_are_unitary)
- [PASS] [Among the fixed built-in gates, only S, T, CS and CT differ from their adjoints.](#test_builtin_gate_hermiticity)
- [PASS] [H maps |0> to |+> and |1> to |->.](#test_1_qubit_h)
- [PASS] [S multiplies the |1> amplitude by i.](#test_1_qubit_s)
- [PASS] [T adds a phase of pi/4 to |1>.](#test_1_qubit_t)
- [PASS] [X exchanges |0> and |1>.](#test_1_qubit_x)
- [PASS] [X exchanges the amplitudes, and Y also gives them opposite imaginary phases.](#test_1_qubit_x_and_y_on_superposition)
- [PASS] [Y maps |0> to i|1> and |1> to -i|0>.](#test_1_qubit_y)
- [PASS] [Z leaves |0> fixed and negates |1>.](#test_1_qubit_z)
- [PASS] [CH applies H to the second wire only when the first bit is 1.](#test_2_qubit_ch)
- [PASS] [CNOT flips the second bit when the first bit is 1.](#test_2_qubit_cnot)
- [PASS] [CNOT10 flips the first bit when the second bit is 1.](#test_2_qubit_cnot10)
- [PASS] [With the control in |+> and the target in |1>, only the control-1 branch changes.](#test_2_qubit_controlled_gates_on_superposed_control)
- [PASS] [CS multiplies the amplitude of 11 by i.](#test_2_qubit_cs)
- [PASS] [CT multiplies the amplitude of 11 by e^(i*pi/4).](#test_2_qubit_ct)
- [PASS] [CY applies Y to the target only when the control is 1.](#test_2_qubit_cy)
- [PASS] [CZ negates the amplitude of 11 and leaves the other inputs unchanged.](#test_2_qubit_cz)
- [PASS] [SWAP exchanges |01> and |10> and preserves |00> and |11>.](#test_2_qubit_swap)
- [PASS] [Toffoli flips the third bit only when both controls are 1.](#test_3_qubit_toffoli)
- [PASS] [X with control wires, as a tuple or a NumPy array, flips the target only when every control is 1.](#test_control_wires)
- [PASS] [Gates on separated wires use the supplied wire order for controls and targets.](#test_wire_order)
- [PASS] [CT twice gives CS and CS twice gives CZ on reversed, nonadjacent wires.](#test_controlled_phase_gate_powers)
- [PASS] [Gates on disjoint wires commute.](#test_disjoint_gates_commute)
- [PASS] [H, X, H gives Z.](#test_hadamard_conjugation)
- [PASS] [Two Hadamards restore the state.](#test_hadamard_twice)
- [PASS] [T squared gives S and S squared gives Z.](#test_phase_gate_powers)
- [PASS] [Reverse CNOT matches CNOT with swapped wires.](#test_reverse_cnot)
- [PASS] [Three alternating CNOTs implement SWAP.](#test_swap_decomposition)
- [PASS] [The Bell circuit gives |00> and |11> equal positive amplitudes and probability 1/2 each.](#test_results_for_bell_state)
- [PASS] [The four-qubit circuit reproduces the expected complex amplitudes and joint probabilities.](#test_results_for_four_qubit_circuit)
- [PASS] [Zero, plus and positive Y lie on the surface, and both Bell wires lie at the center.](#test_pure_states_and_bell_pair)
- [PASS] [A Bell gate from a circuit on q3 and q1 gives 1/sqrt(2) at 0000 and 0101 and nothing else.](#test_bell_circuit_gate_on_separated_wires)
- [PASS] [One control added before CNOT gives Toffoli's matrix, with both controls before the target.](#test_controlled_cnot_is_toffoli)
- [PASS] [Controlling a nested gate from a circuit equals controlling each of its operations, with the control in superposition.](#test_controlled_nested_circuit_gate_matches_controlled_operations)
- [PASS] [A Y on q0 controlled by q2 acts on both amplitudes and off-diagonal coherences.](#test_controlled_gate_matches_kronecker_product)
- [PASS] [A global phase gives fidelity 1. |0> gives 0 against |1>, and 1/2 against |+> or the maximally mixed state.](#test_fidelity)
- [PASS] [Two mixed qubits obey F = Tr(rho sigma) + 2 sqrt(det(rho) det(sigma)).](#test_fidelity_of_noncommuting_mixed_states)
- [PASS] [Gates on reversed, non-adjacent and controlled wires give |psi><psi| of the same state vector.](#test_gates_match_the_state_vector)
- [PASS] [Damping q1 transfers population from |11> to |10> and reduces Bell coherence.](#test_kraus_channel_on_one_bell_wire)
- [PASS] [Inspection preserves complex coherences and fidelity rejects an unphysical target.](#test_matrix_inspection_and_fidelity_validation)
- [PASS] [Each qubit of a Bell pair alone is maximally mixed. Measuring q0 leaves q1 holding the same bit.](#test_measuring_one_qubit_of_a_bell_pair)
- [PASS] [Tracing out q1 sums its two diagonal blocks in the requested q2, q0 order.](#test_partial_trace_with_reordered_wires)
- [PASS] [A computational-basis measurement collapses the state to the reported bit.](#test_computational_basis)
- [PASS] [Non-adjacent wires follow caller order and a run basis can be overridden.](#test_ordered_partial_measurement_defaults_and_overrides)
- [PASS] [In the +/- basis, |+> reads 0 and |-> reads 1. Sampling and measuring leave either state unchanged.](#test_plus_minus_basis)
- [PASS] [Measuring again in the same basis repeats the outcome, for state vectors and density matrices.](#test_repeated_measurement_in_the_same_basis)
- [PASS] [Sampling preserves the state.](#test_sampling)
- [PASS] [Sampling preserves both five-qubit branches until measurement selects one.](#test_sampling_then_measurement)
- [PASS] [Both Bell branches collapse correctly while a third qubit retains its coherence.](#test_selected_bell_wires_and_spectator)
- [PASS] [With p = 1, X on q0 turns |00> into |10>, then X and Z on both qubits give -|01>.](#test_certain_noise_on_a_state_vector)
- [PASS] [With p = 0.1, X on q0 reads 1 with probability 0.9, the idle q1 reads 1 with 0.1, and |+> reads - with 0.1.](#test_density_noise_reaches_every_qubit)
- [PASS] [With idle noise off, only the gate's wires get flips: the idle q1 stays 0 while X on q0 is flipped.](#test_noise_skips_idle_qubits_by_default)
- [PASS] [Seeded state-vector runs average to the exact density-matrix probabilities, and a seed replays its run.](#test_random_runs_average_to_the_density_matrix)
- [PASS] [Applying the flips a seeded state-vector run reports after each gate to an ideal run reproduces its state.](#test_reported_flips_replay_the_noisy_run)
- [PASS] [Circuit construction rejects invalid wires, gate references and rotation angles before saving.](#test_circuits_a_file_would_reject_cannot_be_built)
- [PASS] [An exported gate carries each custom gate it needs once, and acts the same on every basis input.](#test_exported_gate_imports_into_empty_library)
- [PASS] [Each rotation keeps its angle in a gate from the circuit, when that gate reopens for editing, and in a gate file imported under a new name.](#test_rotation_angles_follow_custom_gates_through_gate_files)
- [PASS] [A circuit with nested custom gates reopens in a fresh session with the same columns, gates, settings and amplitudes.](#test_saved_circuit_reopens_unchanged)
- [PASS] [The shared Bell circuit opens in the current format and gives 50% for 00 and 11.](#test_shared_bell_circuit_still_opens)
- [PASS] [An identical gate is reused. A clash renames the incoming gate, with gates built on it following, or uses the local gate.](#test_import_reuses_identical_gates_and_renames_conflicts)
- [PASS] [Gates from circuits with unknown gates, measurements, bad wires, no operations or a cycle are rejected.](#test_malformed_circuit_gates_are_rejected)
- [PASS] [Matrix cells evaluate supported complex expressions and reject unknown names and invalid arithmetic.](#test_cells_accept_numbers_and_simple_expressions)
- [PASS] [Rounded H passes validation. Invalid matrices and conflicting gate names are rejected.](#test_rounded_unitaries_are_accepted_and_others_rejected)
- [PASS] [A named two-wire matrix on q3 and q0 matches applying the matrix to those wires directly.](#test_two_wire_matrix_gate_on_reversed_wires)
- [PASS] [HTTP measurement retains every wire and repeats in the same basis on a second request.](#test_measure_returned_state_twice)
- [PASS] [Invalid register sizes are rejected, and invalid input bits preserve the previous state.](#test_invalid_initialization)
- [PASS] [Invalid gates leave the state intact.](#test_reject_invalid_gates)
- [PASS] [Closing asks before losing a custom gate that no saved file holds. Saving a circuit that uses it settles it.](#test_closing_asks_about_gates_saved_nowhere)
- [PASS] [A clashing gate in an opened circuit is renamed or replaced by mine. A cancel or a bad gate file changes nothing.](#test_name_conflicts_and_bad_gate_files)
- [PASS] [Use mine with a local matrix gate keeps the open circuit and edits nothing. Cancel leaves the palette alone.](#test_opening_a_gate_follows_the_gate_chosen)
- [PASS] [A gate survives overwriting one copy, but losing its last file triggers the close warning.](#test_overwriting_last_saved_copy_restores_close_warning)
- [PASS] [Editing one of two independent gates in a file and saving it rewrites only that gate.](#test_saving_a_gate_keeps_the_other_gates_in_its_file)
- [PASS] [A placed custom gate shows its matrix but cannot be deleted until it is removed from the circuit.](#test_custom_gate_can_be_deleted_only_after_removing_it)
- [PASS] [A six-wire gate shows a note instead of building its 64x64 matrix table.](#test_large_gate_shows_a_note_instead_of_its_matrix)
- [PASS] [Create adds an unsaved gate. Create and save... stays open after a cancel or failed write, then saves the gate with its base.](#test_create_or_create_and_save)
- [PASS] [A typed matrix becomes a palette gate that runs like its matrix. A nonunitary one cannot be added.](#test_define_matrix_gate_place_and_run)
- [PASS] [A saved gate from a circuit opens for editing and saves back to its own file, and an older circuit can use mine.](#test_define_open_edit_and_save_gate)
- [PASS] [Choices made while a fidelity calculation runs replace each other, so only the last one runs next.](#test_changing_sources_during_a_comparison_computes_only_the_last_choice)
- [PASS] [Previous is the last run once the edited circuit runs, then the state just before a measurement. A measured Bell pair has fidelity 0.5 with the pair.](#test_compare_previous_and_current_results)
- [PASS] [An imported circuit uses its saved settings once, and a width mismatch leaves the editor result intact.](#test_compare_with_imported_circuits)
- [PASS] [Measure names four wires when it has room and counts them when squeezed. The tooltip always names them.](#test_measure_counts_wires_whose_names_do_not_fit)
- [PASS] [Clicked wires are named top to bottom. Measuring q0 alone settles both Bell wires and leaves q2 at 50%.](#test_measure_one_bell_wire_chosen_on_the_circuit)
- [PASS] [Wires chosen with the keyboard stay chosen through Run and repeated measurements, lose a removed wire, and reset on New.](#test_wire_choice_lasts_until_a_new_circuit)
- [PASS] [Switch between an entangled wire and a pure wire, then see the measured state.](#test_select_qubit_and_measure_with_bloch_sphere_open)
- [PASS] [The shot window plots exact and sampled Bell probabilities, repeats the same counts for a seed typed in it, and preserves the editor result.](#test_shot_plot_compares_bell_outcomes)
- [PASS] [A density-matrix run shows probabilities only and measures in the +/- basis. Both choices reopen with the file.](#test_density_run_measured_in_plus_minus_basis_and_reopened)
- [PASS] [Inspect the matrix and marginals, which follow a measurement of q1 and then of every wire, and clear after an edit.](#test_inspect_matrix_and_wire_probabilities)
- [PASS] [A mode-only edit preserves a small noise probability through save, reopen and run.](#test_mode_switch_preserves_loaded_noise)
- [PASS] [Flip marks follow the last run, respect the saved idle-noise setting and clear on a gate edit.](#test_noisy_state_vector_run_is_labelled)
- [PASS] [Starting bits survive settings changes and clear on wire or gate edits.](#test_run_shows_each_wire_starting_state)
- [PASS] [A random run shows its seed beside the empty input. Typing it replays the run and saves it with the circuit.](#test_seed_replays_a_noisy_run)
- [PASS] [After two Hadamards, q0 displays zero despite floating-point roundoff.](#test_wire_returned_to_zero_reads_zero)
- [PASS] [Without noise, with noise on each gate's wires, and with idle noise, Aer's density matrix equals QuikQuak's.](#test_density_matrices_match_quikquak)
- [PASS] [20,000 noisy state-vector shots, each drawing its own flips, come within 0.02 of QuikQuak's exact probabilities in either basis.](#test_noisy_shot_counts_approach_the_exact_probabilities)

## C1. Interactive circuit GUI and debugger

- [PASS] [Hover outlines an occupied cell, but a gate dragged onto it outlines nothing, even after a redraw.](#test_redraw_keeps_hover_and_drag_rules)
- [PASS] [CU2 with its control on q3 draws a dot there and a U2 box on q0 and q1, numbered 1 and 2.](#test_controlled_matrix_gate_draws_control_dot_and_base_box)
- [PASS] [CY from q3 to q0 draws a control dot on q3, a Y box on q0, and no symbol on q1 or q2.](#test_cy_draws_control_dot_and_y_box)
- [PASS] [A two-wire matrix gate on q3 and q0 numbers those wires in gate order and leaves q1 and q2 unmarked.](#test_gate_without_symbol_marks_only_its_wires)
- [PASS] [A wide gate name stays fully visible inside its box without covering the wire numbers.](#test_long_gate_name_wraps_beside_wire_numbers)
- [PASS] [CU2 waiting for its last wire draws the control dot on q3 and wire number 1 on q0, as the placed gate will.](#test_unfinished_gate_shows_chosen_wires_as_placed)
- [PASS] [X on q0 runs before H on q1 in one column, so X's flip on q1 is marked before H and H's own flip after it.](#test_flip_is_marked_where_it_happened_in_a_shared_column)
- [PASS] [Placing, removing or clearing gates discards the last run's result.](#test_edits_discard_last_result)
- [PASS] [Lowering the qubit count removes gates on missing wires and reselects H if needed.](#test_fewer_qubits_remove_gates_on_missing_wires)
- [PASS] [Opening a gate replaces the circuit. Saving it changes the gate for every use, and a new circuit replaces it.](#test_gate_is_opened_and_saved_like_a_circuit)
- [PASS] [A custom gate can be deleted only when no placed gate, controlled gate or gate from a circuit uses it.](#test_gates_in_use_cannot_be_deleted)
- [PASS] [After an edit and a rerun, the earlier run is previous. Measuring keeps the unmeasured state as previous. Failed and cancelled runs change neither.](#test_history_keeps_the_result_before_each_run_or_measurement)
- [PASS] [An invalid cell leaves a pending CNOT ready for its original target.](#test_invalid_cell_preserves_pending_control)
- [PASS] [Editing or starting a newer run cancels an iterator even before its first step.](#test_obsolete_runs_cannot_publish_results)
- [PASS] [An obsolete SDK run cannot replace a newer result, and a cancelled queued run never starts.](#test_older_qiskit_run_cannot_replace_a_newer_one)
- [PASS] [Full measurements show a ket. Partial measurements label the selected wires in their measurement basis.](#test_measurement_outcomes_are_described_briefly)
- [PASS] [Reduced states distinguish plus, minus, other pure states and mixed wires with identical marginals. Every pure state shares one explanation and mixed wires get another.](#test_wire_state_labels)
- [PASS] [Closing asks before losing a custom gate that no saved file holds. Saving a circuit that uses it settles it.](#test_closing_asks_about_gates_saved_nowhere)
- [PASS] [A clashing gate in an opened circuit is renamed or replaced by mine. A cancel or a bad gate file changes nothing.](#test_name_conflicts_and_bad_gate_files)
- [PASS] [Use mine with a local matrix gate keeps the open circuit and edits nothing. Cancel leaves the palette alone.](#test_opening_a_gate_follows_the_gate_chosen)
- [PASS] [A gate survives overwriting one copy, but losing its last file triggers the close warning.](#test_overwriting_last_saved_copy_restores_close_warning)
- [PASS] [Editing one of two independent gates in a file and saving it rewrites only that gate.](#test_saving_a_gate_keeps_the_other_gates_in_its_file)
- [PASS] [A placed custom gate shows its matrix but cannot be deleted until it is removed from the circuit.](#test_custom_gate_can_be_deleted_only_after_removing_it)
- [PASS] [A six-wire gate shows a note instead of building its 64x64 matrix table.](#test_large_gate_shows_a_note_instead_of_its_matrix)
- [PASS] [Create adds an unsaved gate. Create and save... stays open after a cancel or failed write, then saves the gate with its base.](#test_create_or_create_and_save)
- [PASS] [A typed matrix becomes a palette gate that runs like its matrix. A nonunitary one cannot be added.](#test_define_matrix_gate_place_and_run)
- [PASS] [A saved gate from a circuit opens for editing and saves back to its own file, and an older circuit can use mine.](#test_define_open_edit_and_save_gate)
- [PASS] [Switching basis measures the collapsed Bell pair and preserves its spectator wire in both run modes.](#test_change_basis_after_measurement)
- [PASS] [Both debuggers group gates in occupied columns and navigate their results independently.](#test_debug_menu_opens_independent_window)
- [PASS] [Run and debug share amplitude and phase formatting, and an open matrix follows Back and Next.](#test_debug_phase_and_matrix)
- [PASS] [Bell wire readouts and their hover explanations track each gate, and a seeded noisy run reproduces its state after Back.](#test_debug_seed_and_bell_wires)
- [PASS] [A paused measurement respects wire and basis selection and survives backward and forward stepping.](#test_measure_paused_editor_state)
- [PASS] [Export from Integration into the default folder without saving the project.](#test_export_qasm_keeps_unsaved_editor_state)
- [PASS] [An opened circuit shows all 30 of its empty columns, so a gate can be dropped in the last one.](#test_opened_circuit_shows_trailing_empty_columns)
- [PASS] [A saved circuit reopens after New circuit and runs the same, with its name in the heading. An invalid file leaves it open.](#test_save_new_open_and_run)
- [PASS] [Dragging H and CNOT after right-clicking away a stray X gives the Python Bell state.](#test_drag_bell_pair_after_removing_a_gate)
- [PASS] [Dragging CY from q3 to q0 turns 0001 into +i on 1001. From q0 to q3, 0001 is unchanged.](#test_drag_cy_onto_reversed_nonadjacent_wires)
- [PASS] [Choosing a new column restarts Toffoli at its first control.](#test_restart_toffoli_in_another_step)
- [PASS] [A CNOT keeps its control after a duplicate or blocked target.](#test_retry_cnot_target)
- [PASS] [Edited rotation angles survive save, reopen and QASM export. Cancelling an angle discards the placement.](#test_rotation_angles_are_edited_saved_and_exported)
- [PASS] [Lowering the qubit count asks before removing gates. Cancel keeps them, and OK removes them.](#test_lowering_qubits_asks_before_removing_gates)
- [PASS] [Opening, starting a new circuit or closing asks first. Cancel keeps the circuit, and Don't save goes ahead.](#test_prompt_before_replacing_unsaved_changes)
- [PASS] [Choices made while a fidelity calculation runs replace each other, so only the last one runs next.](#test_changing_sources_during_a_comparison_computes_only_the_last_choice)
- [PASS] [Previous is the last run once the edited circuit runs, then the state just before a measurement. A measured Bell pair has fidelity 0.5 with the pair.](#test_compare_previous_and_current_results)
- [PASS] [An imported circuit uses its saved settings once, and a width mismatch leaves the editor result intact.](#test_compare_with_imported_circuits)
- [PASS] [Measure names four wires when it has room and counts them when squeezed. The tooltip always names them.](#test_measure_counts_wires_whose_names_do_not_fit)
- [PASS] [Clicked wires are named top to bottom. Measuring q0 alone settles both Bell wires and leaves q2 at 50%.](#test_measure_one_bell_wire_chosen_on_the_circuit)
- [PASS] [Wires chosen with the keyboard stay chosen through Run and repeated measurements, lose a removed wire, and reset on New.](#test_wire_choice_lasts_until_a_new_circuit)
- [PASS] [Switch between an entangled wire and a pure wire, then see the measured state.](#test_select_qubit_and_measure_with_bloch_sphere_open)
- [PASS] [The shot window plots exact and sampled Bell probabilities, repeats the same counts for a seed typed in it, and preserves the editor result.](#test_shot_plot_compares_bell_outcomes)
- [PASS] [A density-matrix run shows probabilities only and measures in the +/- basis. Both choices reopen with the file.](#test_density_run_measured_in_plus_minus_basis_and_reopened)
- [PASS] [Inspect the matrix and marginals, which follow a measurement of q1 and then of every wire, and clear after an edit.](#test_inspect_matrix_and_wire_probabilities)
- [PASS] [A mode-only edit preserves a small noise probability through save, reopen and run.](#test_mode_switch_preserves_loaded_noise)
- [PASS] [Flip marks follow the last run, respect the saved idle-noise setting and clear on a gate edit.](#test_noisy_state_vector_run_is_labelled)
- [PASS] [Starting bits survive settings changes and clear on wire or gate edits.](#test_run_shows_each_wire_starting_state)
- [PASS] [A random run shows its seed beside the empty input. Typing it replays the run and saves it with the circuit.](#test_seed_replays_a_noisy_run)
- [PASS] [After two Hadamards, q0 displays zero despite floating-point roundoff.](#test_wire_returned_to_zero_reads_zero)
- [PASS] [Closing during a run discards unfinished results.](#test_close_during_run)
- [PASS] [A failed run returns to the editor and can be retried.](#test_retry_after_error)
- [PASS] [Run shows loading, then the Bell pair can be measured.](#test_run_then_measure)
- [PASS] [101 qubits is refused. 40 qubits takes a typed 40-bit initial state, and Run reports the state-vector limit.](#test_wide_registers_can_be_edited_but_run_reports_the_limit)
- [PASS] [Disposing of a busy window destroys its timer.](#test_disposing_window_destroys_run_timer)
- [PASS] [Rerunning keeps only the current and previous results to compare, and clearing the circuit keeps both.](#test_replacing_and_clearing_results)
- [PASS] [QuikQuak shows its duck icon and shares a footer with the course logo.](#test_logo_below_results)

## C2. Integrations

- [PASS] [Backend comparison shows Bell amplitudes alongside the reference and explains skipped noisy runs.](#test_compare_backends_shows_every_simulators_state)
- [PASS] [The Integration menu holds both imports and exports and Compare backends. Each simulator's export saves a named script in the exports folder, and the Qiskit script builds qc and runs it.](#test_export_python_saves_a_script_for_each_simulator)
- [PASS] [A failed QASM import preserves the editor. A valid import opens as an unsaved circuit.](#test_import_qasm_replaces_the_circuit_only_once_read)
- [PASS] [Closing while a Qiskit call is held stops the run at once. The call returns later without publishing a result or touching the deleted window.](#test_closing_during_a_qiskit_run_drops_its_result)
- [PASS] [While Qiskit runs, the window handles events and blocks duplicate runs and circuit edits.](#test_held_qiskit_run_keeps_the_window_responsive)
- [PASS] [Aer shows exact noisy probabilities in density mode and sampled noisy counts in state-vector mode.](#test_qiskit_aer_runs_noise_as_a_density_matrix_and_plots_noisy_shots)
- [PASS] [Qiskit reports incompatible settings and shows results after a valid state-vector run.](#test_qiskit_explains_each_conflict_then_runs)
- [PASS] [A QuikQuak result still says QuikQuak after choosing Qiskit and after a Qiskit run fails. A successful Qiskit run takes over, and Compare states names both simulators.](#test_result_keeps_its_simulator_until_another_run_succeeds)
- [PASS] [Without the qiskit package the app opens with QuikQuak selected and still lists Qiskit. Choosing it shows how to install the dependencies and disables Run, and QuikQuak still runs.](#test_without_qiskit_the_app_explains_how_to_install_it)
- [PASS] [Connect keeps the key in the credential store only: no log line, saved circuit or export contains it. Forget key removes it.](#test_api_key_stays_in_the_credential_store)
- [PASS] [Submit a compiled circuit to the selected device and reopen its job to retrieve counts in wire order.](#test_submit_to_a_chosen_device_then_reopen_the_job_by_id)
- [PASS] [With noise, Qiskit Aer's density matrix matches QuikQuak's. A noisy state vector is one random run, so Aer skips it.](#test_aer_compares_noise_as_a_density_matrix)
- [PASS] [An ideal state vector matches its density matrix.](#test_density_reference_compares_with_the_density_matrix)
- [PASS] [All backends agree on wire order, relative phase and a non-adjacent controlled gate.](#test_every_simulator_matches_quikquak)
- [PASS] [A global phase matches. A relative phase flip changes the state.](#test_global_phase_is_reported_but_a_relative_phase_differs)
- [PASS] [Distinguish unsupported runs, SDK failures and a missing reference result.](#test_runs_that_cannot_compare_say_why)
- [PASS] [A QASM round trip followed by Python export preserves the state.](#test_imported_qasm_exports_to_python)
- [PASS] [Each exported script starts from all zeros and its run reproduces QuikQuak's amplitudes.](#test_scripts_build_each_circuit)
- [PASS] [Backend states agree on wire order, relative phases and supported gate definitions.](#test_named_circuits_match)
- [PASS] [Qiskit runs the 12-wire controlled W in less than 16 MiB, though the gate's full matrix needs 256 MiB.](#test_qiskit_runs_a_wide_controlled_gate_without_its_full_matrix)
- [PASS] [Backends reproduce the reference amplitudes on ten seeded random circuits with supported gates.](#test_random_circuits_match)
- [PASS] [W under ten nested controls spans 12 wires. Simulators that apply controls run it; TKET and Braket explain their limits.](#test_wide_controlled_gate_matches_or_is_refused)
- [PASS] [X on q0 of two qubits gives |10> on every simulator, with q0 as the left bit.](#test_x_on_q0_gives_10_on_every_simulator)
