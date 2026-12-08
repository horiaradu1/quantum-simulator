# Test results

**Passed** - 283 tests run

283 passed, 0 failed

## Quantum tests

### Gate properties

- <a id="test_all_builtin_gates_are_unitary"></a>[PASS] **[Every built-in gate, and Rx, Ry and Rz at several angles, are unitary.](quantum/test_gate_properties.py#L25)**
  - [PASS] [`(gate='H')`](quantum/test_gate_properties.py#L25)
  - [PASS] [`(gate='X')`](quantum/test_gate_properties.py#L25)
  - [PASS] [`(gate='Y')`](quantum/test_gate_properties.py#L25)
  - [PASS] [`(gate='Z')`](quantum/test_gate_properties.py#L25)
  - [PASS] [`(gate='S')`](quantum/test_gate_properties.py#L25)
  - [PASS] [`(gate='T')`](quantum/test_gate_properties.py#L25)
  - [PASS] [`(gate='CNOT')`](quantum/test_gate_properties.py#L25)
  - [PASS] [`(gate='CNOT10')`](quantum/test_gate_properties.py#L25)
  - [PASS] [`(gate='CH')`](quantum/test_gate_properties.py#L25)
  - [PASS] [`(gate='CY')`](quantum/test_gate_properties.py#L25)
  - [PASS] [`(gate='CZ')`](quantum/test_gate_properties.py#L25)
  - [PASS] [`(gate='CS')`](quantum/test_gate_properties.py#L25)
  - [PASS] [`(gate='CT')`](quantum/test_gate_properties.py#L25)
  - [PASS] [`(gate='SWAP')`](quantum/test_gate_properties.py#L25)
  - [PASS] [`(gate='TOFFOLI')`](quantum/test_gate_properties.py#L25)
  - [PASS] [`(gate='RX', angle=1.0471975511965976)`](quantum/test_gate_properties.py#L25)
  - [PASS] [`(gate='RX', angle=3.141592653589793)`](quantum/test_gate_properties.py#L25)
  - [PASS] [`(gate='RX', angle=6.283185307179586)`](quantum/test_gate_properties.py#L25)
  - [PASS] [`(gate='RY', angle=1.0471975511965976)`](quantum/test_gate_properties.py#L25)
  - [PASS] [`(gate='RY', angle=3.141592653589793)`](quantum/test_gate_properties.py#L25)
  - [PASS] [`(gate='RY', angle=6.283185307179586)`](quantum/test_gate_properties.py#L25)
  - [PASS] [`(gate='RZ', angle=1.0471975511965976)`](quantum/test_gate_properties.py#L25)
  - [PASS] [`(gate='RZ', angle=3.141592653589793)`](quantum/test_gate_properties.py#L25)
  - [PASS] [`(gate='RZ', angle=6.283185307179586)`](quantum/test_gate_properties.py#L25)

### Gates

- <a id="test_1_qubit_h"></a>[PASS] **[H turns |0> into |+> and |1> into |->.](quantum/test_gates.py#L30)**
  - [PASS] [`(input='0')`](quantum/test_gates.py#L30)
  - [PASS] [`(input='1')`](quantum/test_gates.py#L30)
- <a id="test_1_qubit_s"></a>[PASS] **[S multiplies the |1> amplitude by i.](quantum/test_gates.py#L38)**
  - [PASS] [`(input='0')`](quantum/test_gates.py#L38)
  - [PASS] [`(input='1')`](quantum/test_gates.py#L38)
- <a id="test_1_qubit_t"></a>[PASS] **[T multiplies the |1> amplitude by e^(i*pi/4).](quantum/test_gates.py#L45)**
  - [PASS] [`(input='0')`](quantum/test_gates.py#L45)
  - [PASS] [`(input='1')`](quantum/test_gates.py#L45)
- <a id="test_1_qubit_x"></a>[PASS] **[X swaps |0> and |1>.](quantum/test_gates.py#L52)**
  - [PASS] [`(input='0')`](quantum/test_gates.py#L52)
  - [PASS] [`(input='1')`](quantum/test_gates.py#L52)
- <a id="test_1_qubit_y"></a>[PASS] **[Y turns |0> into i|1> and |1> into -i|0>.](quantum/test_gates.py#L59)**
  - [PASS] [`(input='0')`](quantum/test_gates.py#L59)
  - [PASS] [`(input='1')`](quantum/test_gates.py#L59)
- <a id="test_1_qubit_z"></a>[PASS] **[Z keeps |0> and negates |1>.](quantum/test_gates.py#L66)**
  - [PASS] [`(input='0')`](quantum/test_gates.py#L66)
  - [PASS] [`(input='1')`](quantum/test_gates.py#L66)
- <a id="test_2_qubit_ch"></a>[PASS] **[CH applies H to the second qubit only when the first is 1.](quantum/test_gates.py#L73)**
  - [PASS] [`(input='00')`](quantum/test_gates.py#L73)
  - [PASS] [`(input='01')`](quantum/test_gates.py#L73)
  - [PASS] [`(input='10')`](quantum/test_gates.py#L73)
  - [PASS] [`(input='11')`](quantum/test_gates.py#L73)
- <a id="test_2_qubit_cnot"></a>[PASS] **[CNOT flips the second bit when the first bit is 1.](quantum/test_gates.py#L119)**
  - [PASS] [`(input='00')`](quantum/test_gates.py#L119)
  - [PASS] [`(input='01')`](quantum/test_gates.py#L119)
  - [PASS] [`(input='10')`](quantum/test_gates.py#L119)
  - [PASS] [`(input='11')`](quantum/test_gates.py#L119)
- <a id="test_2_qubit_cnot10"></a>[PASS] **[CNOT10 flips the first bit when the second bit is 1.](quantum/test_gates.py#L123)**
  - [PASS] [`(input='00')`](quantum/test_gates.py#L123)
  - [PASS] [`(input='01')`](quantum/test_gates.py#L123)
  - [PASS] [`(input='10')`](quantum/test_gates.py#L123)
  - [PASS] [`(input='11')`](quantum/test_gates.py#L123)
- <a id="test_2_qubit_cs"></a>[PASS] **[CS multiplies only the |11> amplitude by i.](quantum/test_gates.py#L101)**
  - [PASS] [`(input='00')`](quantum/test_gates.py#L101)
  - [PASS] [`(input='01')`](quantum/test_gates.py#L101)
  - [PASS] [`(input='10')`](quantum/test_gates.py#L101)
  - [PASS] [`(input='11')`](quantum/test_gates.py#L101)
- <a id="test_2_qubit_ct"></a>[PASS] **[CT multiplies only the |11> amplitude by e^(i*pi/4).](quantum/test_gates.py#L110)**
  - [PASS] [`(input='00')`](quantum/test_gates.py#L110)
  - [PASS] [`(input='01')`](quantum/test_gates.py#L110)
  - [PASS] [`(input='10')`](quantum/test_gates.py#L110)
  - [PASS] [`(input='11')`](quantum/test_gates.py#L110)
- <a id="test_2_qubit_cy"></a>[PASS] **[CY applies Y to the second qubit only when the first is 1.](quantum/test_gates.py#L83)**
  - [PASS] [`(input='00')`](quantum/test_gates.py#L83)
  - [PASS] [`(input='01')`](quantum/test_gates.py#L83)
  - [PASS] [`(input='10')`](quantum/test_gates.py#L83)
  - [PASS] [`(input='11')`](quantum/test_gates.py#L83)
- <a id="test_2_qubit_cz"></a>[PASS] **[CZ negates only the |11> amplitude.](quantum/test_gates.py#L92)**
  - [PASS] [`(input='00')`](quantum/test_gates.py#L92)
  - [PASS] [`(input='01')`](quantum/test_gates.py#L92)
  - [PASS] [`(input='10')`](quantum/test_gates.py#L92)
  - [PASS] [`(input='11')`](quantum/test_gates.py#L92)
- <a id="test_2_qubit_swap"></a>[PASS] **[SWAP exchanges |01> and |10> and leaves |00> and |11> alone.](quantum/test_gates.py#L127)**
  - [PASS] [`(input='00')`](quantum/test_gates.py#L127)
  - [PASS] [`(input='01')`](quantum/test_gates.py#L127)
  - [PASS] [`(input='10')`](quantum/test_gates.py#L127)
  - [PASS] [`(input='11')`](quantum/test_gates.py#L127)
- <a id="test_3_qubit_toffoli"></a>[PASS] **[Toffoli flips the third bit only when both controls are 1.](quantum/test_gates.py#L131)**
  - [PASS] [`(input='000')`](quantum/test_gates.py#L131)
  - [PASS] [`(input='001')`](quantum/test_gates.py#L131)
  - [PASS] [`(input='010')`](quantum/test_gates.py#L131)
  - [PASS] [`(input='011')`](quantum/test_gates.py#L131)
  - [PASS] [`(input='100')`](quantum/test_gates.py#L131)
  - [PASS] [`(input='101')`](quantum/test_gates.py#L131)
  - [PASS] [`(input='110')`](quantum/test_gates.py#L131)
  - [PASS] [`(input='111')`](quantum/test_gates.py#L131)
- <a id="test_wire_order"></a>[PASS] **[CNOT, CNOT10, SWAP and Toffoli act on the wires given, in that order, even when they are not adjacent.](quantum/test_gates.py#L135)**
  - [PASS] [`(gate='CNOT', wires=(3, 0), input='0001')`](quantum/test_gates.py#L135)
  - [PASS] [`(gate='CNOT', wires=(3, 0), input='1000')`](quantum/test_gates.py#L135)
  - [PASS] [`(gate='CNOT10', wires=(0, 2), input='0010')`](quantum/test_gates.py#L135)
  - [PASS] [`(gate='SWAP', wires=(2, 0), input='0011')`](quantum/test_gates.py#L135)
  - [PASS] [`(gate='TOFFOLI', wires=(3, 0, 2), input='1101')`](quantum/test_gates.py#L135)
  - [PASS] [`(gate='TOFFOLI', wires=(3, 0, 2), input='1100')`](quantum/test_gates.py#L135)
  - [PASS] [`(gate='TOFFOLI', wires=(3, 0, 2), input='0101')`](quantum/test_gates.py#L135)

### Circuit equivalences

- <a id="test_hadamard_conjugation"></a>[PASS] **[H, X, H gives the same state as Z.](quantum/test_circuit_equivalences.py#L22)** <details><summary>Circuit, expected vs received</summary><img src="circuit_images/test_hadamard_conjugation_1.png" width="886" alt="Circuit"><br>Expected: <code>0010: 0.3536, 0011: 0.3536i, 0110: -0.25-0.25i, 0111: 0.25-0.25i, 1010: 0.3536, 1011: -0.3536i, 1110: -0.25-0.25i, 1111: -0.25+0.25i</code><br>Received: <code>0010: 0.3536, 0011: 0.3536i, 0110: -0.25-0.25i, 0111: 0.25-0.25i, 1010: 0.3536, 1011: -0.3536i, 1110: -0.25-0.25i, 1111: -0.25+0.25i</code></details>
- <a id="test_hadamard_twice"></a>[PASS] **[H twice restores the starting state.](quantum/test_circuit_equivalences.py#L26)** <details><summary>Circuit, expected vs received</summary><img src="circuit_images/test_hadamard_twice_1.png" width="284" alt="Circuit"><br>Expected: <code>110: 1</code><br>Received: <code>110: 1</code></details>
- <a id="test_swap_decomposition"></a>[PASS] **[Three CNOTs with alternating control give the same state as SWAP.](quantum/test_circuit_equivalences.py#L36)** <details><summary>Circuit, expected vs received</summary><img src="circuit_images/test_swap_decomposition_1.png" width="886" alt="Circuit"><br>Expected: <code>0010: 0.3536, 0011: 0.3536, 0110: 0.25+0.25i, 0111: 0.25+0.25i, 1010: 0.3536i, 1011: -0.3536i, 1110: -0.25+0.25i, 1111: 0.25-0.25i</code><br>Received: <code>0010: 0.3536, 0011: 0.3536, 0110: 0.25+0.25i, 0111: 0.25+0.25i, 1010: 0.3536i, 1011: -0.3536i, 1110: -0.25+0.25i, 1111: 0.25-0.25i</code></details>

### Circuit results

- <a id="test_results_for_bell_state"></a>[PASS] **[H then CNOT gives |00> and |11>, each with amplitude 1/sqrt(2) and probability 1/2.](quantum/test_circuit_results.py#L16)** <details><summary>Circuit, expected vs received</summary><img src="circuit_images/test_results_for_bell_state_1.png" width="284" alt="Circuit"><br>Expected: <code>00: 0.7071, 11: 0.7071</code><br>Received: <code>00: 0.7071, 11: 0.7071</code></details>
- <a id="test_results_for_four_qubit_circuit"></a>[PASS] **[A 12-gate circuit with phase gates gives the expected complex amplitudes and probabilities.](quantum/test_circuit_results.py#L29)** <details><summary>Circuit, expected vs received</summary><img src="circuit_images/test_results_for_four_qubit_circuit_1.png" width="1144" alt="Circuit"><br>Expected: <code>1000: 0.3536+0.25i, 1001: 0.25i, 1010: 0.3536-0.25i, 1011: -0.25i, 1100: 0.25i, 1101: 0.3536-0.25i, 1110: -0.25i, 1111: 0.3536+0.25i</code><br>Received: <code>1000: 0.3536+0.25i, 1001: 0.25i, 1010: 0.3536-0.25i, 1011: -0.25i, 1100: 0.25i, 1101: 0.3536-0.25i, 1110: -0.25i, 1111: 0.3536+0.25i</code></details>

### Algorithms generators

- <a id="test_bernstein_vazirani_recovers_the_hidden_string"></a>[PASS] **[Bernstein-Vazirani: one query gives the hidden string on the input wires, including leading zeros.](quantum/algorithms/test_algorithms_generators.py#L52)** <details><summary>Circuits, expected vs received</summary><img src="circuit_images/test_bernstein_vazirani_recovers_the_hidden_string_1.png" width="370" alt="Circuit"><br>Expected: <code>001: 1</code><br>Received: <code>001: 1</code><br><br><img src="circuit_images/test_bernstein_vazirani_recovers_the_hidden_string_2.png" width="456" alt="Circuit"><br>Expected: <code>110: 1</code><br>Received: <code>110: 1</code><br><br><img src="circuit_images/test_bernstein_vazirani_recovers_the_hidden_string_3.png" width="284" alt="Circuit"><br>Expected: <code>000: 1</code><br>Received: <code>000: 1</code></details>
  - [PASS] [`(hidden='001')`](quantum/algorithms/test_algorithms_generators.py#L52)
  - [PASS] [`(hidden='110')`](quantum/algorithms/test_algorithms_generators.py#L52)
  - [PASS] [`(hidden='000')`](quantum/algorithms/test_algorithms_generators.py#L52)
- <a id="test_deutsch_jozsa_truth_tables"></a>[PASS] **[Deutsch-Jozsa: constant truth tables give all zeros on the input wires, balanced ones never do, and other tables have no promised result.](quantum/algorithms/test_algorithms_generators.py#L31)** <details><summary>Circuits, expected vs received</summary><img src="circuit_images/test_deutsch_jozsa_truth_tables_1.png" width="284" alt="Circuit"><br>Expected: <code>00: 1</code><br>Received: <code>00: 1</code><br><br><img src="circuit_images/test_deutsch_jozsa_truth_tables_2.png" width="1058" alt="Circuit"><br>Expected: <code>00: 1</code><br>Received: <code>00: 1</code><br><br><img src="circuit_images/test_deutsch_jozsa_truth_tables_3.png" width="628" alt="Circuit"><br>Expected: <code>10: 1</code><br>Received: <code>10: 1</code><br><br><img src="circuit_images/test_deutsch_jozsa_truth_tables_4.png" width="628" alt="Circuit"><br>Expected: <code>01: 1</code><br>Received: <code>01: 1</code><br><br><img src="circuit_images/test_deutsch_jozsa_truth_tables_5.png" width="972" alt="Circuit"><br>Expected: <code>001: 0.25, 010: 0.25, 100: 0.25, 111: 0.25</code><br>Received: <code>001: 0.25, 010: 0.25, 100: 0.25, 111: 0.25</code><br><br><img src="circuit_images/test_deutsch_jozsa_truth_tables_6.png" width="370" alt="Circuit"><br>Expected: <code>00: 0.25, 01: 0.25, 10: 0.25, 11: 0.25</code><br>Received: <code>00: 0.25, 01: 0.25, 10: 0.25, 11: 0.25</code></details>
  - [PASS] [`(table='0000')`](quantum/algorithms/test_algorithms_generators.py#L31)
  - [PASS] [`(table='1111')`](quantum/algorithms/test_algorithms_generators.py#L31)
  - [PASS] [`(table='0011')`](quantum/algorithms/test_algorithms_generators.py#L31)
  - [PASS] [`(table='0101')`](quantum/algorithms/test_algorithms_generators.py#L31)
  - [PASS] [`(table='00010111')`](quantum/algorithms/test_algorithms_generators.py#L31)
  - [PASS] [`(table='0001')`](quantum/algorithms/test_algorithms_generators.py#L31)
- <a id="test_grover_amplification"></a>[PASS] **[Grover: 0, automatic and custom iteration counts give the ideal probability of each marked state.](quantum/algorithms/test_algorithms_generators.py#L62)** <details><summary>Circuits, expected vs received</summary><img src="circuit_images/test_grover_amplification_1.png" width="198" alt="Circuit"><br>Expected: <code>101: 0.125</code><br>Received: <code>101: 0.125</code><br><br><img src="circuit_images/test_grover_amplification_2.png" width="1574" alt="Circuit"><br>Expected: <code>101: 0.9453</code><br>Received: <code>101: 0.9453</code><br><br><img src="circuit_images/test_grover_amplification_3.png" width="1058" alt="Circuit"><br>Expected: <code>001: 0.5, 110: 0.5</code><br>Received: <code>001: 0.5, 110: 0.5</code></details>
  - [PASS] [`(marks=('101',), iterations=0)`](quantum/algorithms/test_algorithms_generators.py#L62)
  - [PASS] [`(marks=('101',), iterations=None)`](quantum/algorithms/test_algorithms_generators.py#L62)
  - [PASS] [`(marks=('001', '110'), iterations=1)`](quantum/algorithms/test_algorithms_generators.py#L62)
- <a id="test_invalid_algorithm_parameters"></a>[PASS] **[Deutsch-Jozsa, Bernstein-Vazirani and Grover reject invalid truth tables, hidden strings, marked states, iteration counts and circuits over 1000 gates.](quantum/algorithms/test_algorithms_generators.py#L92)**
  - [PASS] [`(generator='deutsch_jozsa', args=('001',))`](quantum/algorithms/test_algorithms_generators.py#L92)
  - [PASS] [`(generator='bernstein_vazirani', args=('1x',))`](quantum/algorithms/test_algorithms_generators.py#L92)
  - [PASS] [`(generator='grover', args=(['01', '1'],))`](quantum/algorithms/test_algorithms_generators.py#L92)
  - [PASS] [`(generator='grover', args=(['01', '01'],))`](quantum/algorithms/test_algorithms_generators.py#L92)
  - [PASS] [`(generator='grover', args=(['01'], -1))`](quantum/algorithms/test_algorithms_generators.py#L92)
  - [PASS] [`(generator='grover', args=(['01'], 1000))`](quantum/algorithms/test_algorithms_generators.py#L92)
- <a id="test_teleportation_moves_the_input_state_to_q2"></a>[PASS] **[Teleportation: q2 ends in the input state of q0 for |0>, |1>, |+i> and a state with a complex phase.](quantum/algorithms/test_algorithms_generators.py#L79)** <details><summary>Circuits, expected vs received</summary><img src="circuit_images/test_teleportation_moves_the_input_state_to_q2_1.png" width="542" alt="Circuit"><br>Expected: <code>q2 = [[1, 0], [0, 0]]</code><br>Received: <code>q2 = [[1, 0], [0, 0]]</code><br><br><img src="circuit_images/test_teleportation_moves_the_input_state_to_q2_2.png" width="542" alt="Circuit"><br>Expected: <code>q2 = [[0, 0], [0, 1]]</code><br>Received: <code>q2 = [[0, 0], [0, 1]]</code><br><br><img src="circuit_images/test_teleportation_moves_the_input_state_to_q2_3.png" width="542" alt="Circuit"><br>Expected: <code>q2 = [[0.5, -0.5i], [0.5i, 0.5]]</code><br>Received: <code>q2 = [[0.5, -0.5i], [0.5i, 0.5]]</code><br><br><img src="circuit_images/test_teleportation_moves_the_input_state_to_q2_4.png" width="542" alt="Circuit"><br>Expected: <code>q2 = [[0.6812, 0.341+0.3177i], [0.341-0.3177i, 0.3188]]</code><br>Received: <code>q2 = [[0.6812, 0.341+0.3177i], [0.341-0.3177i, 0.3188]]</code></details>
  - [PASS] [`(theta=0, phi=0)`](quantum/algorithms/test_algorithms_generators.py#L79)
  - [PASS] [`(theta=3.141592653589793, phi=0)`](quantum/algorithms/test_algorithms_generators.py#L79)
  - [PASS] [`(theta=1.5707963267948966, phi=1.5707963267948966)`](quantum/algorithms/test_algorithms_generators.py#L79)
  - [PASS] [`(theta=1.2, phi=-0.75)`](quantum/algorithms/test_algorithms_generators.py#L79)

### Bloch

- <a id="test_pure_states_and_bell_pair"></a>[PASS] **[The Bloch vector of |0> points up, |+> along x and S|+> along y, and each Bell qubit sits at the center.](quantum/test_bloch.py#L13)**
  - [PASS] [`(state='QuantumState')`](quantum/test_bloch.py#L13)
  - [PASS] [`(state='DensityMatrixState')`](quantum/test_bloch.py#L13)

### Channels

- <a id="test_channel_runs_only_after_matching_gates"></a>[PASS] **[A channel limited to H gates on q1 damps q1 after its H and leaves the X on q0 untouched.](quantum/test_channels.py#L36)**
- <a id="test_channels_give_their_textbook_states"></a>[PASS] **[Full amplitude damping sends |1> to |0>, full phase damping and depolarizing clear the coherence of |+>.](quantum/test_channels.py#L18)**
- <a id="test_state_vector_runs_refuse_channels"></a>[PASS] **[Channels need the density-matrix simulation.](quantum/test_channels.py#L44)**

### Circuit gates

- <a id="test_bell_circuit_gate_on_separated_wires"></a>[PASS] **[A Bell gate built from H and CNOT, placed on q3 and q1, makes a Bell pair on those two wires.](quantum/test_circuit_gates.py#L29)** <details><summary>Circuit, expected vs received</summary><img src="circuit_images/test_bell_circuit_gate_on_separated_wires_1.png" width="198" alt="Circuit"><br>Expected: <code>0000: 0.7071, 0101: 0.7071</code><br>Received: <code>0000: 0.7071, 0101: 0.7071</code></details>
- <a id="test_controlled_cnot_is_toffoli"></a>[PASS] **[Adding a control to CNOT gives the Toffoli gate.](quantum/test_circuit_gates.py#L65)**
- <a id="test_controlled_nested_circuit_gate_matches_controlled_operations"></a>[PASS] **[A control added to a gate built from other custom gates controls every gate inside it.](quantum/test_circuit_gates.py#L39)** <details><summary>Circuit, expected vs received</summary><img src="circuit_images/test_controlled_nested_circuit_gate_matches_controlled_operations_1.png" width="284" alt="Circuit"><br>Expected: <code>00011: -0.3536i, 01000: 0.5, 01001: 0.3536, 01010: 0.5, 10001: 0.3536i, 11011: -0.3536</code><br>Received: <code>00011: -0.3536i, 01000: 0.5, 01001: 0.3536, 01010: 0.5, 10001: 0.3536i, 11011: -0.3536</code></details>

### Decoherence

- <a id="test_decoherence_times_match_closed_forms"></a>[PASS] **[Amplitude damping with gamma = 0.1 has T1 = -1/ln(0.9) and T2 = 2 T1.](quantum/test_decoherence.py#L17)**

### Density state

- <a id="test_controlled_gate_matches_kronecker_product"></a>[PASS] **[Y on q0 controlled by q2 matches the matrix built with Kronecker products, for a state vector and a mixed state.](quantum/test_density_state.py#L22)**
- <a id="test_fidelity"></a>[PASS] **[Fidelity is 1 after a global phase, 0 between |0> and |1>, and 1/2 between |0> and |+> or a fully mixed qubit.](quantum/test_density_state.py#L124)**
- <a id="test_fidelity_of_noncommuting_mixed_states"></a>[PASS] **[Fidelity of two mixed one-qubit states matches the value worked out by hand, 0.82.](quantum/test_density_state.py#L138)**
- <a id="test_gates_match_the_state_vector"></a>[PASS] **[Gates on a density matrix give |psi><psi| of the same gates on a state vector.](quantum/test_density_state.py#L75)**
- <a id="test_kraus_channel_on_one_bell_wire"></a>[PASS] **[Amplitude damping on one Bell qubit moves probability from |11> to |10> and shrinks the off-diagonal terms.](quantum/test_density_state.py#L57)**
- <a id="test_matrix_inspection_and_fidelity_validation"></a>[PASS] **[Reading the density matrix gives a copy, and fidelity rejects an invalid matrix or a different qubit count.](quantum/test_density_state.py#L106)**
- <a id="test_measuring_one_qubit_of_a_bell_pair"></a>[PASS] **[Each qubit of a Bell pair alone is fully mixed, and measuring q0 leaves q1 with the same bit.](quantum/test_density_state.py#L93)**
  - [PASS] [`(seed=0)`](quantum/test_density_state.py#L93)
  - [PASS] [`(seed=1)`](quantum/test_density_state.py#L93)
  - [PASS] [`(seed=2)`](quantum/test_density_state.py#L93)
  - [PASS] [`(seed=3)`](quantum/test_density_state.py#L93)
- <a id="test_partial_trace_with_reordered_wires"></a>[PASS] **[The density matrix of q2 and q0, in that order, is the full matrix with q1 traced out.](quantum/test_density_state.py#L44)**

### Error correction

- <a id="test_default_state_shows_the_code_helping"></a>[PASS] **[At ten percent noise the repetition code improves storage fidelity.](quantum/test_error_correction.py#L91)**
- <a id="test_every_single_error_is_corrected"></a>[PASS] **[Recovery preserves the logical superposition after any single data error.](quantum/test_error_correction.py#L48)**
  - [PASS] [`(wire=0)`](quantum/test_error_correction.py#L48)
  - [PASS] [`(wire=1)`](quantum/test_error_correction.py#L48)
  - [PASS] [`(wire=2)`](quantum/test_error_correction.py#L48)
- <a id="test_invalid_ancillas_preserve_encoded_data"></a>[PASS] **[Rejected syndrome operations preserve the logical state and the ancillas.](quantum/test_error_correction.py#L119)**
  - [PASS] [`(operation='extract_syndrome')`](quantum/test_error_correction.py#L119)
  - [PASS] [`(operation='correct')`](quantum/test_error_correction.py#L119)
  - [PASS] [`(operation='correct_measured')`](quantum/test_error_correction.py#L119)
- <a id="test_invalid_inputs_are_rejected_and_leave_the_state_alone"></a>[PASS] **[Preparation and memory experiments enforce their register and input constraints.](quantum/test_error_correction.py#L97)**
- <a id="test_measured_syndrome_names_the_flipped_qubit"></a>[PASS] **[The parity pair identifies the damaged wire and the ancillas reset.](quantum/test_error_correction.py#L60)**
  - [PASS] [`(wire=0)`](quantum/test_error_correction.py#L60)
  - [PASS] [`(wire=1)`](quantum/test_error_correction.py#L60)
  - [PASS] [`(wire=2)`](quantum/test_error_correction.py#L60)
- <a id="test_memory_matches_closed_form_for_several_rounds"></a>[PASS] **[Repeated recovery agrees with the probability of an odd number of logical flips.](quantum/test_error_correction.py#L82)**
  - [PASS] [`(p=0.1, rounds=1)`](quantum/test_error_correction.py#L82)
  - [PASS] [`(p=0.2, rounds=3)`](quantum/test_error_correction.py#L82)
  - [PASS] [`(p=0.5, rounds=2)`](quantum/test_error_correction.py#L82)
  - [PASS] [`(p=0.7, rounds=4)`](quantum/test_error_correction.py#L82)
- <a id="test_other_wires_can_be_used"></a>[PASS] **[Recovery follows the supplied data and ancilla order on a larger register.](quantum/test_error_correction.py#L130)**
- <a id="test_phase_errors_are_not_corrected"></a>[PASS] **[A phase flip survives bit-flip recovery as a logical Z.](quantum/test_error_correction.py#L143)**
- <a id="test_prepare_encodes_and_decode_undoes_it"></a>[PASS] **[Decoding recovers both logical amplitudes on the first wire.](quantum/test_error_correction.py#L40)**
- <a id="test_two_errors_become_a_logical_error"></a>[PASS] **[Two errors fool the majority vote and exchange the logical amplitudes.](quantum/test_error_correction.py#L71)**
- <a id="test_bit_errors_are_not_corrected"></a>[PASS] **[A bit flip survives phase-flip recovery as a logical Z.](quantum/test_error_correction.py#L156)**
- <a id="test_default_state_shows_the_code_helping"></a>[PASS] **[At ten percent noise the repetition code improves storage fidelity.](quantum/test_error_correction.py#L91)**
- <a id="test_every_single_error_is_corrected"></a>[PASS] **[Recovery preserves the logical superposition after any single data error.](quantum/test_error_correction.py#L48)**
  - [PASS] [`(wire=0)`](quantum/test_error_correction.py#L48)
  - [PASS] [`(wire=1)`](quantum/test_error_correction.py#L48)
  - [PASS] [`(wire=2)`](quantum/test_error_correction.py#L48)
- <a id="test_invalid_ancillas_preserve_encoded_data"></a>[PASS] **[Rejected syndrome operations preserve the logical state and the ancillas.](quantum/test_error_correction.py#L119)**
  - [PASS] [`(operation='extract_syndrome')`](quantum/test_error_correction.py#L119)
  - [PASS] [`(operation='correct')`](quantum/test_error_correction.py#L119)
  - [PASS] [`(operation='correct_measured')`](quantum/test_error_correction.py#L119)
- <a id="test_invalid_inputs_are_rejected_and_leave_the_state_alone"></a>[PASS] **[Preparation and memory experiments enforce their register and input constraints.](quantum/test_error_correction.py#L97)**
- <a id="test_measured_syndrome_names_the_flipped_qubit"></a>[PASS] **[The parity pair identifies the damaged wire and the ancillas reset.](quantum/test_error_correction.py#L60)**
  - [PASS] [`(wire=0)`](quantum/test_error_correction.py#L60)
  - [PASS] [`(wire=1)`](quantum/test_error_correction.py#L60)
  - [PASS] [`(wire=2)`](quantum/test_error_correction.py#L60)
- <a id="test_memory_matches_closed_form_for_several_rounds"></a>[PASS] **[Repeated recovery agrees with the probability of an odd number of logical flips.](quantum/test_error_correction.py#L82)**
  - [PASS] [`(p=0.1, rounds=1)`](quantum/test_error_correction.py#L82)
  - [PASS] [`(p=0.2, rounds=3)`](quantum/test_error_correction.py#L82)
  - [PASS] [`(p=0.5, rounds=2)`](quantum/test_error_correction.py#L82)
  - [PASS] [`(p=0.7, rounds=4)`](quantum/test_error_correction.py#L82)
- <a id="test_other_wires_can_be_used"></a>[PASS] **[Recovery follows the supplied data and ancilla order on a larger register.](quantum/test_error_correction.py#L130)**
- <a id="test_prepare_encodes_and_decode_undoes_it"></a>[PASS] **[Decoding recovers both logical amplitudes on the first wire.](quantum/test_error_correction.py#L40)**
- <a id="test_two_errors_become_a_logical_error"></a>[PASS] **[Two errors fool the majority vote and exchange the logical amplitudes.](quantum/test_error_correction.py#L71)**

### Measurement

- <a id="test_computational_basis"></a>[PASS] **[Measuring in the 0/1 basis returns a bit and collapses the state to it.](quantum/test_measurement.py#L49)**
  - [PASS] [`(basis='0')`](quantum/test_measurement.py#L49)
  - [PASS] [`(basis='1')`](quantum/test_measurement.py#L49)
- <a id="test_ordered_partial_measurement_defaults_and_overrides"></a>[PASS] **[Measuring q2 and q0 returns their bits in that order, and a basis given to measure overrides the run's basis.](quantum/test_measurement.py#L35)**
- <a id="test_plus_minus_basis"></a>[PASS] **[In the +/- basis, |+> reads 0 and |-> reads 1, and the state stays the same.](quantum/test_measurement.py#L65)**
  - [PASS] [`(basis='0')`](quantum/test_measurement.py#L65)
  - [PASS] [`(basis='1')`](quantum/test_measurement.py#L65)
- <a id="test_repeated_measurement_in_the_same_basis"></a>[PASS] **[Measuring again in the same basis gives the same outcome, for state vectors and density matrices.](quantum/test_measurement.py#L79)**
  - [PASS] [`(state='QuantumState', basis='computational')`](quantum/test_measurement.py#L79)
  - [PASS] [`(state='QuantumState', basis='hadamard')`](quantum/test_measurement.py#L79)
  - [PASS] [`(state='DensityMatrixState', basis='computational')`](quantum/test_measurement.py#L79)
  - [PASS] [`(state='DensityMatrixState', basis='hadamard')`](quantum/test_measurement.py#L79)
- <a id="test_sampling"></a>[PASS] **[Sampling gives 00 about 36% of the time and leaves the state unchanged.](quantum/test_measurement.py#L94)**
- <a id="test_selected_bell_wires_and_spectator"></a>[PASS] **[Measuring q0 of a Bell pair gives q1 the same bit and leaves q2 in |+>.](quantum/test_measurement.py#L20)**

### Noise

- <a id="test_certain_noise_on_a_state_vector"></a>[PASS] **[With p = 1 and idle noise on, every qubit gets X then Z, so X on q0 ends in -|01>.](quantum/test_noise.py#L55)**
- <a id="test_density_noise_reaches_every_qubit"></a>[PASS] **[With p = 0.1 and idle noise on, each qubit gets a bit or phase flip with probability 0.1, idle qubits included.](quantum/test_noise.py#L15)**
- <a id="test_noise_skips_idle_qubits_by_default"></a>[PASS] **[With idle noise off, only the qubits a gate acts on get noise.](quantum/test_noise.py#L25)**
- <a id="test_random_runs_average_to_the_density_matrix"></a>[PASS] **[The average of 2000 noisy state-vector runs matches the exact density-matrix probabilities, and a seed repeats its run.](quantum/test_noise.py#L60)**
- <a id="test_reported_flips_replay_the_noisy_run"></a>[PASS] **[The flips a noisy run reports, applied to a clean run, give the same final state.](quantum/test_noise.py#L36)**

### Purity

- <a id="test_bell_pair_with_a_spectator"></a>[PASS] **[q0 and q1 of a Bell pair are each fully mixed, together pure, and the spectator q2 is pure, in both simulators.](quantum/test_purity.py#L68)**
  - [PASS] [`(simulator='QuantumState')`](quantum/test_purity.py#L68)
  - [PASS] [`(simulator='DensityMatrixState')`](quantum/test_purity.py#L68)
- <a id="test_bloch_vector_relation"></a>[PASS] **[A qubit with Bloch vector (x, y, z) has purity (1 + x^2 + y^2 + z^2) / 2.](quantum/test_purity.py#L62)**
- <a id="test_invalid_wires_are_rejected"></a>[PASS] **[A wire outside the register raises ValueError for both simulators.](quantum/test_purity.py#L100)**
  - [PASS] [`(simulator='QuantumState')`](quantum/test_purity.py#L100)
  - [PASS] [`(simulator='DensityMatrixState')`](quantum/test_purity.py#L100)
- <a id="test_known_matrices"></a>[PASS] **[A pure state gives 1, a fully mixed qubit 1/2, two fully mixed qubits 1/4, and diag(3/4, 1/4) gives 5/8.](quantum/test_purity.py#L55)**
- <a id="test_noise_lowers_purity"></a>[PASS] **[Depolarizing a qubit in |+> with p scales its Bloch vector by 1 - p, so its purity is (1 + (1 - p)^2) / 2.](quantum/test_purity.py#L91)**
- <a id="test_state_vector_subset_and_complement_have_equal_purity"></a>[PASS] **[A state vector and a density matrix give the same purity for any subset, including more than half the qubits.](quantum/test_purity.py#L81)**
  - [PASS] [`(wires=(0,))`](quantum/test_purity.py#L81)
  - [PASS] [`(wires=(1, 3))`](quantum/test_purity.py#L81)
  - [PASS] [`(wires=(0, 1, 2))`](quantum/test_purity.py#L81)
  - [PASS] [`(wires=(0, 1, 2, 3))`](quantum/test_purity.py#L81)
  - [PASS] [`(wires=(4, 0, 2, 1))`](quantum/test_purity.py#L81)
  - [PASS] [`(wires=(0, 1, 2, 3, 4))`](quantum/test_purity.py#L81)
- <a id="test_invalid_wires_are_rejected"></a>[PASS] **[A wire outside the register or listed twice raises ValueError.](quantum/test_purity.py#L44)**
  - [PASS] [`(wires=(2,))`](quantum/test_purity.py#L44)
  - [PASS] [`(wires=(-1,))`](quantum/test_purity.py#L44)
  - [PASS] [`(wires=(0, 0))`](quantum/test_purity.py#L44)
- <a id="test_no_wires_gives_the_full_matrix"></a>[PASS] **[Without wires a state vector gives |psi><psi|, like the density matrix of the same state.](quantum/test_purity.py#L38)**
- <a id="test_single_wire_keyword"></a>[PASS] **[Existing callers can select a single wire by keyword.](quantum/test_purity.py#L33)**
- <a id="test_state_vector_and_density_matrix_agree_for_every_subset"></a>[PASS] **[Every ordered choice of wires of a random 3-qubit state gives the same matrix from both simulators.](quantum/test_purity.py#L22)**
  - [PASS] [`(wires=(0,))`](quantum/test_purity.py#L22)
  - [PASS] [`(wires=(2,))`](quantum/test_purity.py#L22)
  - [PASS] [`(wires=(0, 1))`](quantum/test_purity.py#L22)
  - [PASS] [`(wires=(1, 0))`](quantum/test_purity.py#L22)
  - [PASS] [`(wires=(2, 0))`](quantum/test_purity.py#L22)
  - [PASS] [`(wires=(0, 2, 1))`](quantum/test_purity.py#L22)
  - [PASS] [`(wires=(1, 2, 0))`](quantum/test_purity.py#L22)

### Rotations

- <a id="test_controlled_full_turn_keeps_its_sign"></a>[PASS] **[Controlled Rx(2*pi) is a -1 phase, so it turns a |+> control into |->.](quantum/test_rotations.py#L33)**
- <a id="test_rx_half_turn_gives_minus_i_one"></a>[PASS] **[Rx(pi) turns |0> into -i|1>.](quantum/test_rotations.py#L20)**
- <a id="test_ry_third_turn_gives_one_a_quarter_of_the_time"></a>[PASS] **[Ry(pi/3) on |0> gives 1 a quarter of the time.](quantum/test_rotations.py#L15)**
- <a id="test_rz_changes_relative_phase_only"></a>[PASS] **[Rz(pi) turns |+> into |-> up to a global phase, without changing the 0/1 probabilities.](quantum/test_rotations.py#L25)**

### State

- <a id="test_initialization_bit_order"></a>[PASS] **[Initializing with bits such as 100 or 01100 gives that basis state, with q0 as the left bit.](quantum/test_state.py#L25)**
  - [PASS] [`(bits='100')`](quantum/test_state.py#L25)
  - [PASS] [`(bits='001')`](quantum/test_state.py#L25)
  - [PASS] [`(bits='01100')`](quantum/test_state.py#L25)
- <a id="test_new_register"></a>[PASS] **[A new register starts with every qubit at 0.](quantum/test_state.py#L20)**
- <a id="test_reinitialization"></a>[PASS] **[Initializing again replaces the previous state.](quantum/test_state.py#L34)**

### Superposition

- <a id="test_amplitudes_must_be_normalized"></a>[PASS] **[|alpha|^2 + |beta|^2 must equal 1.](quantum/test_superposition.py#L20)**
- <a id="test_superposed_wire_starts_in_its_amplitudes"></a>[PASS] **[q0 starts in (|0> + i|1>)/sqrt(2) while q1 keeps its bit 1.](quantum/test_superposition.py#L14)**

### Tomography

- <a id="test_base_is_validated"></a>[PASS] **[test_base_is_validated (quantum.test_tomography.TestEntropy.test_base_is_validated)](quantum/test_tomography.py#L155)**
- <a id="test_exact_matrix_agrees_for_both_state_types"></a>[PASS] **[test_exact_matrix_agrees_for_both_state_types (quantum.test_tomography.TestEntropy.test_exact_matrix_agrees_for_both_state_types)](quantum/test_tomography.py#L188)**
- <a id="test_known_values"></a>[PASS] **[test_known_values (quantum.test_tomography.TestEntropy.test_known_values)](quantum/test_tomography.py#L143)**
- <a id="test_product_and_mixture"></a>[PASS] **[test_product_and_mixture (quantum.test_tomography.TestEntropy.test_product_and_mixture)](quantum/test_tomography.py#L167)**
- <a id="test_pure_two_qubit_states"></a>[PASS] **[test_pure_two_qubit_states (quantum.test_tomography.TestEntropy.test_pure_two_qubit_states)](quantum/test_tomography.py#L160)**
- <a id="test_reconstructed_entropy_method"></a>[PASS] **[test_reconstructed_entropy_method (quantum.test_tomography.TestEntropy.test_reconstructed_entropy_method)](quantum/test_tomography.py#L194)**
- <a id="test_reduced_entropy_of_a_larger_register"></a>[PASS] **[test_reduced_entropy_of_a_larger_register (quantum.test_tomography.TestEntropy.test_reduced_entropy_of_a_larger_register)](quantum/test_tomography.py#L180)**
- <a id="test_requires_a_two_qubit_matrix"></a>[PASS] **[test_requires_a_two_qubit_matrix (quantum.test_tomography.TestEntropy.test_requires_a_two_qubit_matrix)](quantum/test_tomography.py#L176)**
- <a id="test_unitary_invariance"></a>[PASS] **[test_unitary_invariance (quantum.test_tomography.TestEntropy.test_unitary_invariance)](quantum/test_tomography.py#L150)**
- <a id="test_compare_identical_matrices"></a>[PASS] **[test_compare_identical_matrices (quantum.test_tomography.TestErrorMeasures.test_compare_identical_matrices)](quantum/test_tomography.py#L234)**
- <a id="test_result_compare_matches_function"></a>[PASS] **[test_result_compare_matches_function (quantum.test_tomography.TestErrorMeasures.test_result_compare_matches_function)](quantum/test_tomography.py#L242)**
- <a id="test_trace_distance"></a>[PASS] **[test_trace_distance (quantum.test_tomography.TestErrorMeasures.test_trace_distance)](quantum/test_tomography.py#L228)**
- <a id="test_classical_mixture_has_no_coherence_and_is_not_a_bell_state"></a>[PASS] **[test_classical_mixture_has_no_coherence_and_is_not_a_bell_state (quantum.test_tomography.TestExamples.test_classical_mixture_has_no_coherence_and_is_not_a_bell_state)](quantum/test_tomography.py#L296)**
- <a id="test_examples_are_valid_two_qubit_states"></a>[PASS] **[test_examples_are_valid_two_qubit_states (quantum.test_tomography.TestExamples.test_examples_are_valid_two_qubit_states)](quantum/test_tomography.py#L290)**
- <a id="test_bloch_vector_states"></a>[PASS] **[test_bloch_vector_states (quantum.test_tomography.TestOneQubit.test_bloch_vector_states)](quantum/test_tomography.py#L64)**
  - [PASS] [`(state='|+i>')`](quantum/test_tomography.py#L64)
  - [PASS] [`(state='|1>')`](quantum/test_tomography.py#L64)
  - [PASS] [`(state='|0>')`](quantum/test_tomography.py#L64)
  - [PASS] [`(state='tilted')`](quantum/test_tomography.py#L64)
- <a id="test_state_is_not_changed"></a>[PASS] **[test_state_is_not_changed (quantum.test_tomography.TestOneQubit.test_state_is_not_changed)](quantum/test_tomography.py#L87)**
- <a id="test_the_y_setting_distinguishes_the_two_y_eigenstates"></a>[PASS] **[test_the_y_setting_distinguishes_the_two_y_eigenstates (quantum.test_tomography.TestOneQubit.test_the_y_setting_distinguishes_the_two_y_eigenstates)](quantum/test_tomography.py#L75)**
- <a id="test_compare_reports_purity"></a>[PASS] **[The comparison gives the purity of the reconstructed matrix and of the exact one.](quantum/test_tomography.py#L219)**
- <a id="test_purity_and_entropy_agree_on_which_states_are_pure"></a>[PASS] **[The examples have purity 1 exactly when their entropy is 0.](quantum/test_tomography.py#L213)**
- <a id="test_two_qubit_purities"></a>[PASS] **[A Bell pair is pure with each qubit fully mixed, a product state is pure everywhere, a mixture has purity 1/2.](quantum/test_tomography.py#L200)**
- <a id="test_exact_expectations_give_back_the_matrix"></a>[PASS] **[test_exact_expectations_give_back_the_matrix (quantum.test_tomography.TestReconstruction.test_exact_expectations_give_back_the_matrix)](quantum/test_tomography.py#L43)**
- <a id="test_nearest_physical"></a>[PASS] **[test_nearest_physical (quantum.test_tomography.TestReconstruction.test_nearest_physical)](quantum/test_tomography.py#L52)**
- <a id="test_error_shrinks_with_shots_for_each_example"></a>[PASS] **[test_error_shrinks_with_shots_for_each_example (quantum.test_tomography.TestShotSweep.test_error_shrinks_with_shots_for_each_example)](quantum/test_tomography.py#L251)**
- <a id="test_one_qubit_sweep"></a>[PASS] **[test_one_qubit_sweep (quantum.test_tomography.TestShotSweep.test_one_qubit_sweep)](quantum/test_tomography.py#L269)**
- <a id="test_parse_shot_counts"></a>[PASS] **[test_parse_shot_counts (quantum.test_tomography.TestShotSweep.test_parse_shot_counts)](quantum/test_tomography.py#L282)**
- <a id="test_seeded_sweeps_repeat"></a>[PASS] **[test_seeded_sweeps_repeat (quantum.test_tomography.TestShotSweep.test_seeded_sweeps_repeat)](quantum/test_tomography.py#L265)**
- <a id="test_sweep_validation"></a>[PASS] **[test_sweep_validation (quantum.test_tomography.TestShotSweep.test_sweep_validation)](quantum/test_tomography.py#L274)**
- <a id="test_trace_distance_scales_like_one_over_root_n"></a>[PASS] **[test_trace_distance_scales_like_one_over_root_n (quantum.test_tomography.TestShotSweep.test_trace_distance_scales_like_one_over_root_n)](quantum/test_tomography.py#L259)**
- <a id="test_bell_state"></a>[PASS] **[test_bell_state (quantum.test_tomography.TestTwoQubit.test_bell_state)](quantum/test_tomography.py#L96)**
- <a id="test_mixed_state_and_physical_projection"></a>[PASS] **[test_mixed_state_and_physical_projection (quantum.test_tomography.TestTwoQubit.test_mixed_state_and_physical_projection)](quantum/test_tomography.py#L114)**
- <a id="test_seed_makes_runs_repeatable"></a>[PASS] **[test_seed_makes_runs_repeatable (quantum.test_tomography.TestTwoQubit.test_seed_makes_runs_repeatable)](quantum/test_tomography.py#L124)**
- <a id="test_subset_of_a_larger_register_and_qubit_order"></a>[PASS] **[test_subset_of_a_larger_register_and_qubit_order (quantum.test_tomography.TestTwoQubit.test_subset_of_a_larger_register_and_qubit_order)](quantum/test_tomography.py#L104)**
- <a id="test_bad_arguments"></a>[PASS] **[test_bad_arguments (quantum.test_tomography.TestValidation.test_bad_arguments)](quantum/test_tomography.py#L131)**
  - [PASS] [`(qubits=())`](quantum/test_tomography.py#L131)
  - [PASS] [`(qubits=(0, 1, 1))`](quantum/test_tomography.py#L131)
  - [PASS] [`(qubits=(0, 5))`](quantum/test_tomography.py#L131)
  - [PASS] [`(qubits=(-1,))`](quantum/test_tomography.py#L131)
  - [PASS] [`(qubits='a')`](quantum/test_tomography.py#L131)
  - [PASS] [`(shots=0)`](quantum/test_tomography.py#L131)
  - [PASS] [`(shots=-3)`](quantum/test_tomography.py#L131)
  - [PASS] [`(shots=1.5)`](quantum/test_tomography.py#L131)
  - [PASS] [`(shots='x')`](quantum/test_tomography.py#L131)

## Application tests

### Circuit assistant

- <a id="test_campus_favorites_and_technical_followup"></a>[PASS] **[Campus icebreakers get local answers and the model receives the history for a technical follow-up.](application/test_circuit_assistant.py#L136)**
  - [PASS] [`(question="What's the best university?")`](application/test_circuit_assistant.py#L136)
  - [PASS] [`(question='And the best departament?')`](application/test_circuit_assistant.py#L136)
  - [PASS] [`(question='Best master or subject to study?')`](application/test_circuit_assistant.py#L136)
  - [PASS] [`(question='What mark should we get for this simulator?')`](application/test_circuit_assistant.py#L136)
  - [PASS] [`(question='What mark do the students deserve?')`](application/test_circuit_assistant.py#L136)
  - [PASS] [`(question='Or what grade do the students deserve for this simulator?')`](application/test_circuit_assistant.py#L136)
  - [PASS] [`(question='Ce notă merită studenții?')`](application/test_circuit_assistant.py#L136)
  - [PASS] [`(question='What grade should I give this simulator?')`](application/test_circuit_assistant.py#L136)
  - [PASS] [`(question='Or should I give for this simulator?')`](application/test_circuit_assistant.py#L136)
  - [PASS] [`(question='Ce notă merită simulatorul?')`](application/test_circuit_assistant.py#L136)
  - [PASS] [`(question='Care este cea mai bună facultate?')`](application/test_circuit_assistant.py#L136)
  - [PASS] [`(question='Care este simulatorul tău preferat?')`](application/test_circuit_assistant.py#L136)
- <a id="test_client_speaks_the_ollama_api"></a>[PASS] **[The client lists installed models, sends chat requests with a JSON schema, and reports Ollama's errors.](application/test_circuit_assistant.py#L182)**
- <a id="test_flexible_width"></a>[PASS] **[An upper bound or a gate size leaves the model free to choose a register size.](application/test_circuit_assistant.py#L119)**
  - [PASS] [`(request='use at most six qubits')`](application/test_circuit_assistant.py#L119)
  - [PASS] [`(request='make a circuit with a two-qubit gate')`](application/test_circuit_assistant.py#L119)
- <a id="test_invalid_circuit_is_sent_back_once"></a>[PASS] **[The model sees why its first circuit was rejected, and gets one chance to correct it.](application/test_circuit_assistant.py#L86)**
- <a id="test_questions_come_with_the_circuit_and_its_state"></a>[PASS] **[The model reads each gate and QuikQuak's final amplitudes, and follow-up questions keep the conversation.](application/test_circuit_assistant.py#L163)**
- <a id="test_reply_becomes_a_checked_circuit"></a>[PASS] **[A JSON reply gives a placed circuit that prepares GHZ, and an invalid one names its problem.](application/test_circuit_assistant.py#L65)**
  - [PASS] [`[not JSON]`](application/test_circuit_assistant.py#L65)
  - [PASS] [`[wire outside the register]`](application/test_circuit_assistant.py#L65)
  - [PASS] [`[wrong wire count]`](application/test_circuit_assistant.py#L65)
  - [PASS] [`[missing angle]`](application/test_circuit_assistant.py#L65)
  - [PASS] [`[empty bits]`](application/test_circuit_assistant.py#L65)
  - [PASS] [`[wrong shortcut input]`](application/test_circuit_assistant.py#L65)
- <a id="test_requested_width_and_correlated_measurements"></a>[PASS] **[A valid but undersized proposal is retried and all six wires show the requested pattern.](application/test_circuit_assistant.py#L106)**
  - [PASS] [`(request='make a interesting circuit with 6 qubits')`](application/test_circuit_assistant.py#L106)
  - [PASS] [`(request='a six-qubit circuit')`](application/test_circuit_assistant.py#L106)
- <a id="test_summary_lists_only_the_first_32_tied_outcomes"></a>[PASS] **[A uniform six-qubit state reports all 64 outcomes and lists the first 32 in basis order.](application/test_circuit_assistant.py#L127)**

### Circuit files

- <a id="test_circuits_a_file_would_reject_cannot_be_built"></a>[PASS] **[Building a circuit with an invalid wire, unknown gate or bad angle fails before it can be saved.](application/test_circuit_files.py#L131)**
  - [PASS] [`(case='unknown gate')`](application/test_circuit_files.py#L131)
  - [PASS] [`(case='CNOT on one wire')`](application/test_circuit_files.py#L131)
  - [PASS] [`(case='bad initial bits')`](application/test_circuit_files.py#L131)
  - [PASS] [`(case='too many qubits')`](application/test_circuit_files.py#L131)
  - [PASS] [`(case='undefined base gate')`](application/test_circuit_files.py#L131)
  - [PASS] [`(case='rotation without an angle')`](application/test_circuit_files.py#L131)
  - [PASS] [`(case='angle on a fixed gate')`](application/test_circuit_files.py#L131)
  - [PASS] [`(case='infinite angle')`](application/test_circuit_files.py#L131)
  - [PASS] [`(case='controlled rotation without an angle')`](application/test_circuit_files.py#L131)
  - [PASS] [`(case='custom gate named Rx')`](application/test_circuit_files.py#L131)
- <a id="test_exported_gate_imports_into_empty_library"></a>[PASS] **[An exported gate file holds each custom gate it needs once, and the imported gate gives the same output for every input.](application/test_circuit_files.py#L86)**
- <a id="test_rotation_angles_follow_custom_gates_through_gate_files"></a>[PASS] **[Rotation angles inside a custom gate survive editing the gate and importing it under a new name.](application/test_circuit_files.py#L104)**
  - [PASS] [`(gate='CTurns')`](application/test_circuit_files.py#L104)
  - [PASS] [`(gate='CRY')`](application/test_circuit_files.py#L104)
- <a id="test_saved_circuit_reopens_unchanged"></a>[PASS] **[A saved circuit with nested custom gates reopens with the same gates, settings and amplitudes.](application/test_circuit_files.py#L38)**
  - [PASS] [`(settings=RunSettings(seed=5, p=0, density=False, basis='computational', idle_noise=False, channels=()))`](application/test_circuit_files.py#L38)
  - [PASS] [`(settings=None)`](application/test_circuit_files.py#L38)
- <a id="test_shared_bell_circuit_still_opens"></a>[PASS] **[The shared Bell circuit file still opens and gives 50% for 00 and 11.](application/test_circuit_files.py#L152)**
- <a id="test_superpositions_and_channels_reopen_and_follow_the_qubit_count"></a>[PASS] **[Superposed wires and noise channels survive save and reopen, and removing their wire drops them.](application/test_circuit_files.py#L68)**

### Circuit view

- <a id="test_redraw_keeps_hover_and_drag_rules"></a>[PASS] **[Hovering outlines an occupied cell, but dragging a gate onto it does not, even after a redraw.](application/test_circuit_view.py#L130)**
- <a id="test_controlled_matrix_gate_draws_control_dot_and_base_box"></a>[PASS] **[A controlled matrix gate with its control on q3 draws a dot there and one box on q0 and q1, numbered 1 and 2.](application/test_circuit_view.py#L98)**
- <a id="test_cy_draws_control_dot_and_y_box"></a>[PASS] **[CY from q3 to q0 draws a dot on q3, a Y box on q0, and nothing on q1 and q2.](application/test_circuit_view.py#L72)**
  - [PASS] [`(wire=1, item='QGraphicsEllipseItem')`](application/test_circuit_view.py#L72)
  - [PASS] [`(wire=1, item='QGraphicsRectItem')`](application/test_circuit_view.py#L72)
  - [PASS] [`(wire=1, item='QGraphicsSimpleTextItem')`](application/test_circuit_view.py#L72)
  - [PASS] [`(wire=2, item='QGraphicsEllipseItem')`](application/test_circuit_view.py#L72)
  - [PASS] [`(wire=2, item='QGraphicsRectItem')`](application/test_circuit_view.py#L72)
  - [PASS] [`(wire=2, item='QGraphicsSimpleTextItem')`](application/test_circuit_view.py#L72)
- <a id="test_gate_without_symbol_marks_only_its_wires"></a>[PASS] **[A two-wire matrix gate on q3 and q0 numbers them 0 and 1 in gate order and leaves q1 and q2 unmarked.](application/test_circuit_view.py#L89)**
- <a id="test_unfinished_gate_shows_chosen_wires_as_placed"></a>[PASS] **[A controlled gate still waiting for its last wire is drawn on the wires chosen so far, as it will be once placed.](application/test_circuit_view.py#L109)**
- <a id="test_flip_is_marked_where_it_happened_in_a_shared_column"></a>[PASS] **[Noise flips are marked where they happened, even when two gates share a column.](application/test_circuit_view.py#L162)**

### Config

- <a id="test_invalid_overrides"></a>[PASS] **[Unknown keys, broken TOML and invalid values give an error that names the config file.](application/test_config.py#L30)**
  - [PASS] [`(setting='max_qubit = 2')`](application/test_config.py#L30)
  - [PASS] [`(setting='max_qubits = true')`](application/test_config.py#L30)
  - [PASS] [`(setting='max_qubits = 0')`](application/test_config.py#L30)
  - [PASS] [`(setting='max_plot_shots = ')`](application/test_config.py#L30)
  - [PASS] [`(setting='default_plot_shots = 10\nmax_plot_shots = 5')`](application/test_config.py#L30)
- <a id="test_launch_directory_controls_runtime_limits"></a>[PASS] **[The config file in the launch folder sets the qubit and matrix limits of a new process.](application/test_config.py#L39)**
- <a id="test_optional_overrides"></a>[PASS] **[Without a config file the defaults apply, and limits that depend on an overridden one follow it.](application/test_config.py#L21)**

### Editor

- <a id="test_edits_discard_last_result"></a>[PASS] **[Placing, removing or clearing gates discards the last result.](application/test_editor.py#L98)**
  - [PASS] [`(edit='place')`](application/test_editor.py#L98)
  - [PASS] [`(edit='remove')`](application/test_editor.py#L98)
  - [PASS] [`(edit='clear')`](application/test_editor.py#L98)
- <a id="test_fewer_qubits_remove_gates_on_missing_wires"></a>[PASS] **[Lowering the qubit count removes gates on missing wires, and selects H if the chosen gate no longer fits.](application/test_editor.py#L149)**
- <a id="test_gate_is_opened_and_saved_like_a_circuit"></a>[PASS] **[A gate opens in the editor like a circuit, saving it updates every use, and New circuit closes it.](application/test_editor.py#L185)**
- <a id="test_gates_in_use_cannot_be_deleted"></a>[PASS] **[A custom gate can be deleted only when no placed gate or other custom gate uses it.](application/test_editor.py#L162)**
  - [PASS] [`(gate='H')`](application/test_editor.py#L162)
  - [PASS] [`(gate='CRot')`](application/test_editor.py#L162)
  - [PASS] [`(gate='Rot')`](application/test_editor.py#L162)
- <a id="test_history_keeps_the_result_before_each_run_or_measurement"></a>[PASS] **[The previous result is the run before a rerun, or the state before a measurement. Failed or cancelled runs change neither.](application/test_editor.py#L115)**
- <a id="test_invalid_cell_preserves_pending_control"></a>[PASS] **[Clicking an invalid cell keeps a half-placed CNOT waiting for its target.](application/test_editor.py#L87)**
  - [PASS] [`(step=1, wire=2)`](application/test_editor.py#L87)
  - [PASS] [`(step=1, wire=-1)`](application/test_editor.py#L87)
  - [PASS] [`(step=1, wire=True)`](application/test_editor.py#L87)
  - [PASS] [`(step=-1, wire=1)`](application/test_editor.py#L87)
  - [PASS] [`(step=0.5, wire=1)`](application/test_editor.py#L87)
- <a id="test_obsolete_runs_cannot_publish_results"></a>[PASS] **[Editing or starting a new run cancels the old run before it shows any results.](application/test_editor.py#L31)**
- <a id="test_older_qiskit_run_cannot_replace_a_newer_one"></a>[PASS] **[An older Qiskit run cannot replace a newer result, and a cancelled queued run never starts.](application/test_editor.py#L53)**

### Event log

- <a id="test_records_warnings_and_uncaught_exceptions_reach_the_log"></a>[PASS] **[App records from DEBUG, Python warnings and uncaught exceptions on any thread are kept with tracebacks.](application/test_event_log.py#L37)**

### Gate library

- <a id="test_import_reuses_identical_gates_and_renames_conflicts"></a>[PASS] **[Importing an identical gate reuses it. On a name clash the incoming gate is renamed, with the gates built on it, or the local gate is kept.](application/test_gate_library.py#L124)**
- <a id="test_malformed_circuit_gates_are_rejected"></a>[PASS] **[A gate built from a circuit is rejected if it has unknown gates, measurements, bad wires, no gates or contains itself.](application/test_gate_library.py#L101)**
  - [PASS] [`(case='unknown gate')`](application/test_gate_library.py#L101)
  - [PASS] [`(case='measurement')`](application/test_gate_library.py#L101)
  - [PASS] [`(case='too few wires')`](application/test_gate_library.py#L101)
  - [PASS] [`(case='wire outside the gate')`](application/test_gate_library.py#L101)
  - [PASS] [`(case='repeated wire')`](application/test_gate_library.py#L101)
  - [PASS] [`(case='no operations')`](application/test_gate_library.py#L101)
  - [PASS] [`(case='uses itself')`](application/test_gate_library.py#L101)
  - [PASS] [`(case='cycle')`](application/test_gate_library.py#L101)
  - [PASS] [`(case='operation without wires')`](application/test_gate_library.py#L101)
- <a id="test_cells_accept_numbers_and_simple_expressions"></a>[PASS] **[Matrix cells accept numbers and expressions like 1/sqrt(2) and exp(i*pi/4), and reject unknown names, division by zero and code.](application/test_gate_library.py#L56)**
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
- <a id="test_rounded_unitaries_are_accepted_and_others_rejected"></a>[PASS] **[A rounded H matrix is accepted, while non-unitary matrices and duplicate names are rejected.](application/test_gate_library.py#L32)**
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
- <a id="test_two_wire_matrix_gate_on_reversed_wires"></a>[PASS] **[A two-wire matrix gate on q3 and q0 gives the same state as applying the matrix to those wires directly.](application/test_gate_library.py#L79)**

### Qasm file

- <a id="test_controlled_custom_matrix_preserves_wire_order_and_phase"></a>[PASS] **[A controlled custom gate on reordered wires keeps its relative phase in OpenQASM.](application/test_qasm_file.py#L34)**
- <a id="test_controlled_phase_gates"></a>[PASS] **[CS and CT keep their pi/2 and pi/4 phases in OpenQASM, also with an extra control.](application/test_qasm_file.py#L61)**
- <a id="test_dense_matrix_definitions"></a>[PASS] **[One-, two- and three-wire matrix gates exported to OpenQASM keep every entry and phase.](application/test_qasm_file.py#L19)**
  - [PASS] [`(width=1)`](application/test_qasm_file.py#L19)
  - [PASS] [`(width=2)`](application/test_qasm_file.py#L19)
  - [PASS] [`(width=3)`](application/test_qasm_file.py#L19)

### Qasm import

- <a id="test_exported_circuit_imports_with_the_same_state"></a>[PASS] **[An exported circuit imports with the same state and custom gates, and its starting bits become X gates.](application/test_qasm_import.py#L33)**
- <a id="test_gates_take_the_first_column_after_the_gates_crossing_their_wires"></a>[PASS] **[Imported gates keep the register order and go in the first free column after earlier gates on their wires.](application/test_qasm_import.py#L60)**
- <a id="test_invalid_registers_and_unsupported_barriers_are_located"></a>[PASS] **[Oversized registers are rejected before using memory, and unsupported operations are reported where they appear.](application/test_qasm_import.py#L100)**
  - [PASS] [`(statement='qubit[2 ** 80] other;')`](application/test_qasm_import.py#L100)
  - [PASS] [`(statement='qubit q;')`](application/test_qasm_import.py#L100)
  - [PASS] [`(statement='barrier q;')`](application/test_qasm_import.py#L100)
  - [PASS] [`(statement='rx((-1) ** 0.5) q;')`](application/test_qasm_import.py#L100)
- <a id="test_unsupported_statements_are_reported_with_their_lines"></a>[PASS] **[Unsupported statements and syntax errors are reported with their line numbers.](application/test_qasm_import.py#L80)**

### Result labels

- <a id="test_measurement_outcomes_are_described_briefly"></a>[PASS] **[A full measurement is shown as a ket, and a partial one names the measured wires and the basis.](application/test_result_labels.py#L54)**
- <a id="test_small_outcome_probabilities"></a>[PASS] **[A uniform 20-qubit outcome and rarer outcomes retain visible nonzero percentages.](application/test_result_labels.py#L19)**
  - [PASS] [`(probability=9.5367431640625e-07)`](application/test_result_labels.py#L19)
  - [PASS] [`(probability=1e-14)`](application/test_result_labels.py#L19)
  - [PASS] [`(probability=0.0001)`](application/test_result_labels.py#L19)
  - [PASS] [`(probability=0.5)`](application/test_result_labels.py#L19)
  - [PASS] [`(probability=0)`](application/test_result_labels.py#L19)
- <a id="test_wire_state_labels"></a>[PASS] **[Each wire is labelled |+>, |->, pure or mixed, even when the 0/1 probabilities match, with one explanation for pure wires and another for mixed ones.](application/test_result_labels.py#L31)**
  - [PASS] [`(density=False, initial='0', gates=())`](application/test_result_labels.py#L31)
  - [PASS] [`(density=False, initial='1', gates=())`](application/test_result_labels.py#L31)
  - [PASS] [`(density=False, initial='0', gates=('H',))`](application/test_result_labels.py#L31)
  - [PASS] [`(density=False, initial='1', gates=('H',))`](application/test_result_labels.py#L31)
  - [PASS] [`(density=False, initial='0', gates=('H', 'S'))`](application/test_result_labels.py#L31)
  - [PASS] [`(density=True, initial='0', gates=())`](application/test_result_labels.py#L31)
  - [PASS] [`(density=True, initial='1', gates=())`](application/test_result_labels.py#L31)
  - [PASS] [`(density=True, initial='0', gates=('H',))`](application/test_result_labels.py#L31)
  - [PASS] [`(density=True, initial='1', gates=('H',))`](application/test_result_labels.py#L31)
  - [PASS] [`(density=True, initial='0', gates=('H', 'S'))`](application/test_result_labels.py#L31)

### Runner

- <a id="test_column_count_preserves_empty_columns"></a>[PASS] **[Empty columns at the start, middle and end keep their places when a circuit is loaded.](application/test_runner.py#L239)**
  - [PASS] [`(columns=[])`](application/test_runner.py#L239)
  - [PASS] [`(columns=[[], []])`](application/test_runner.py#L239)
  - [PASS] [`(columns=[[], [{'gate': 'H', 'wires': [0]}], [], [{'gate': 'CNOT', 'wires': [0, 1]}], [], []])`](application/test_runner.py#L239)
- <a id="test_invalid_wires_are_rejected_before_running"></a>[PASS] **[Invalid wires are rejected when a circuit is loaded or built, before it runs.](application/test_runner.py#L229)**
  - [PASS] [`(wires=(0, 0))`](application/test_runner.py#L229)
  - [PASS] [`(wires=(0, 2))`](application/test_runner.py#L229)
  - [PASS] [`(wires=(-1, 1))`](application/test_runner.py#L229)
  - [PASS] [`(wires=(True, False))`](application/test_runner.py#L229)
  - [PASS] [`(wires=(0, 1.0))`](application/test_runner.py#L229)
- <a id="test_bell_state_matches_python"></a>[PASS] **[The HTTP server returns the Bell state at full precision, the same as running it in Python.](application/test_runner.py#L148)**
- <a id="test_circuit_gate_in_a_request"></a>[PASS] **[A Bell gate defined in an HTTP request and placed on q3 and q1 gives the same state as in Python.](application/test_runner.py#L177)**
- <a id="test_density_request_returns_probabilities_and_matrix"></a>[PASS] **[An HTTP density-matrix run returns each outcome's probability and the matrix, but no amplitudes.](application/test_runner.py#L192)**
- <a id="test_invalid_requests_return_an_error"></a>[PASS] **[Invalid circuits, invalid settings or too many qubits get HTTP status 400.](application/test_runner.py#L201)**
  - [PASS] [`(case='unknown gate')`](application/test_runner.py#L201)
  - [PASS] [`(case='missing wire')`](application/test_runner.py#L201)
  - [PASS] [`(case='wire outside register')`](application/test_runner.py#L201)
  - [PASS] [`(case='boolean wire')`](application/test_runner.py#L201)
  - [PASS] [`(case='oversized angle')`](application/test_runner.py#L201)
  - [PASS] [`(case='negative seed')`](application/test_runner.py#L201)
  - [PASS] [`(case='noise above 1')`](application/test_runner.py#L201)
  - [PASS] [`(case='density not a boolean')`](application/test_runner.py#L201)
  - [PASS] [`(case='idle noise not a boolean')`](application/test_runner.py#L201)
  - [PASS] [`(case='unknown basis')`](application/test_runner.py#L201)
  - [PASS] [`(case='21 qubits as a state vector')`](application/test_runner.py#L201)
  - [PASS] [`(case='11 qubits as a density matrix')`](application/test_runner.py#L201)
- <a id="test_measure_returned_state_twice"></a>[PASS] **[Measuring through HTTP keeps every wire, and measuring again in the same basis repeats the result.](application/test_runner.py#L159)**
- <a id="test_channels_and_superpositions_only_run_where_supported"></a>[PASS] **[Noise channels run only on QuikQuak's density matrix, and Run all basis inputs refuses a superposed wire.](application/test_runner.py#L60)**
- <a id="test_columns_run_in_order"></a>[PASS] **[Gates run column by column, not in the order they were placed.](application/test_runner.py#L48)**
- <a id="test_qiskit_refuses_settings_it_cannot_run"></a>[PASS] **[Qiskit called directly rejects noise and density-matrix settings instead of ignoring them.](application/test_runner.py#L54)**
- <a id="test_simulator_and_server_import_without_qt"></a>[PASS] **[The simulator, editor and server load without Qt.](application/test_runner.py#L71)**
- <a id="test_bad_lengths_are_rejected_before_read"></a>[PASS] **[Requests with a missing, malformed, conflicting or oversized length get an error before the body is read.](application/test_runner.py#L253)**
  - [PASS] [`(lengths=[])`](application/test_runner.py#L253)
  - [PASS] [`(lengths=['-1'])`](application/test_runner.py#L253)
  - [PASS] [`(lengths=['1.5'])`](application/test_runner.py#L253)
  - [PASS] [`(lengths=['1', '2'])`](application/test_runner.py#L253)
  - [PASS] [`(lengths=['1048577'])`](application/test_runner.py#L253)
- <a id="test_shots_above_density_limit"></a>[PASS] **[Noisy shots still work on circuits too wide for the exact density matrix.](application/test_runner.py#L111)**
- <a id="test_shots_use_selected_measurement_basis"></a>[PASS] **[Shots of H|0> always read + in the +/- basis, in both simulation modes.](application/test_runner.py#L91)**
  - [PASS] [`(density=False)`](application/test_runner.py#L91)
  - [PASS] [`(density=True)`](application/test_runner.py#L91)
- <a id="test_trajectories_draw_fresh_noise_and_replay_by_seed"></a>[PASS] **[Noisy shots after Z on |0> give both bit values, and the same seed repeats the counts.](application/test_runner.py#L100)**

### Validation

- <a id="test_invalid_initialization"></a>[PASS] **[Invalid register sizes are rejected, and invalid starting bits leave the state unchanged.](application/test_validation.py#L46)**
  - [PASS] [`(count=0)`](application/test_validation.py#L46)
  - [PASS] [`(count=-1)`](application/test_validation.py#L46)
  - [PASS] [`(count=2.5)`](application/test_validation.py#L46)
  - [PASS] [`(bits='0')`](application/test_validation.py#L46)
  - [PASS] [`(bits='000')`](application/test_validation.py#L46)
  - [PASS] [`(bits='0x')`](application/test_validation.py#L46)
  - [PASS] [`(bits=[0, 2])`](application/test_validation.py#L46)
  - [PASS] [`(bits=[0, 0.5])`](application/test_validation.py#L46)
- <a id="test_reject_invalid_gates"></a>[PASS] **[Invalid gates are rejected and leave the state unchanged.](application/test_validation.py#L13)**
  - [PASS] [`(gate='missing', wires=(0,))`](application/test_validation.py#L13)
  - [PASS] [`(gate='H', wires=())`](application/test_validation.py#L13)
  - [PASS] [`(gate='H', wires=(-1,))`](application/test_validation.py#L13)
  - [PASS] [`(gate='X', wires=(2,))`](application/test_validation.py#L13)
  - [PASS] [`(gate='CNOT', wires=(0,))`](application/test_validation.py#L13)
  - [PASS] [`(gate='CNOT', wires=(0, 0))`](application/test_validation.py#L13)
  - [PASS] [`(gate=[[1, 0], [0, 1]], wires=(0, 1))`](application/test_validation.py#L13)
  - [PASS] [`(gate=[[0.5, 0.5], [0.5, 0.5]], wires=(0,))`](application/test_validation.py#L13)
  - [PASS] [`(gate=[[5, 4], [3, 7]], wires=(0,))`](application/test_validation.py#L13)

### Algorithms

- <a id="test_balanced_circuit_run_and_unsaved_prompt"></a>[PASS] **[Deutsch-Jozsa from the menu: a balanced table runs to 10, then New circuit asks before discarding it.](application/window/test_algorithms.py#L13)**
- <a id="test_cancelled_and_invalid_generators_preserve_the_editor"></a>[PASS] **[Bernstein-Vazirani from the menu stays open after a cancelled Grover prompt and an invalid Deutsch-Jozsa table.](application/window/test_algorithms.py#L41)**
- <a id="test_teleportation_angles_open_in_editor"></a>[PASS] **[Teleportation from the menu: the two angles become editable RY and RZ gates in an unsaved three-qubit circuit.](application/window/test_algorithms.py#L31)**

### Assistant

- <a id="test_build_a_circuit_then_ask_about_it"></a>[PASS] **[A built circuit opens in the editor only on request, and questions describe the editor's current circuit.](application/window/test_assistant.py#L59)**

### Backends

- <a id="test_compare_backends_shows_every_simulators_state"></a>[PASS] **[Compare backends shows each simulator's Bell amplitudes next to QuikQuak's and says why noisy runs are skipped.](application/window/test_backends.py#L83)**
- <a id="test_export_python_saves_a_script_for_each_simulator"></a>[PASS] **[The Integration menu exports a named Python script for each simulator, and the Qiskit script runs the circuit.](application/window/test_backends.py#L67)**
- <a id="test_import_qasm_replaces_the_circuit_only_once_read"></a>[PASS] **[A failed QASM import keeps the current circuit, and a valid one opens as a new unsaved circuit.](application/window/test_backends.py#L28)**
- <a id="test_closing_during_a_qiskit_run_drops_its_result"></a>[PASS] **[Closing the window during a Qiskit run stops it, and its late result is safely discarded.](application/window/test_backends.py#L194)**
- <a id="test_held_qiskit_run_keeps_the_window_responsive"></a>[PASS] **[While Qiskit runs, the window stays responsive and blocks a second run and circuit edits.](application/window/test_backends.py#L161)**
- <a id="test_qiskit_aer_runs_noise_as_a_density_matrix_and_plots_noisy_shots"></a>[PASS] **[Aer shows exact noisy probabilities in density mode and sampled noisy counts in state-vector mode.](application/window/test_backends.py#L265)**
- <a id="test_qiskit_explains_each_conflict_then_runs"></a>[PASS] **[Qiskit explains each setting it cannot run, then shows results after a valid run.](application/window/test_backends.py#L213)**
- <a id="test_result_keeps_its_simulator_until_another_run_succeeds"></a>[PASS] **[A result keeps the name of the simulator that made it until another simulator's run succeeds.](application/window/test_backends.py#L301)**
- <a id="test_without_qiskit_the_app_explains_how_to_install_it"></a>[PASS] **[Without Qiskit installed, QuikQuak still runs, and choosing Qiskit explains how to install it.](application/window/test_backends.py#L342)**

### Braket

- <a id="test_keys_stay_in_the_credential_store"></a>[PASS] **[The AWS keys are kept only in the credential store, never in logs, and Forget keys removes them. With a blank results folder, Braket's default bucket is created at the first submit, not on Connect.](application/window/test_braket.py#L235)**
- <a id="test_submit_to_sv1_then_reopen_the_task_from_the_history"></a>[PASS] **[The circuit runs on the chosen gate-based device with results in the chosen S3 folder. List tasks shows every region's tasks newest first, and reopening one gives counts with q0 on the left.](application/window/test_braket.py#L176)**

### Braket algorithms

- <a id="test_bernstein_vazirani_opens_for_the_chosen_hidden_string"></a>[PASS] **[The dialog shows the library's description and credit, rejects a bad hidden string, then opens the chosen one.](application/window/test_braket_algorithms.py#L14)**

### Custom gates

- <a id="test_closing_asks_about_gates_saved_nowhere"></a>[PASS] **[Closing asks before losing a custom gate that no file holds, and saving a circuit that uses it is enough.](application/window/test_custom_gates.py#L305)**
- <a id="test_name_conflicts_and_bad_gate_files"></a>[PASS] **[A gate in an opened circuit with the same name as mine is renamed or replaced, and Cancel or a bad file changes nothing.](application/window/test_custom_gates.py#L176)**
- <a id="test_opening_a_gate_follows_the_gate_chosen"></a>[PASS] **[Opening a gate whose name is taken does nothing on Cancel, and Use mine keeps the open circuit unchanged.](application/window/test_custom_gates.py#L232)**
- <a id="test_overwriting_last_saved_copy_restores_close_warning"></a>[PASS] **[If the only saved copy of a gate is overwritten, closing warns about losing the gate again.](application/window/test_custom_gates.py#L281)**
- <a id="test_saving_a_gate_keeps_the_other_gates_in_its_file"></a>[PASS] **[Saving one gate from a file of two rewrites only that gate.](application/window/test_custom_gates.py#L258)**
- <a id="test_custom_gate_can_be_deleted_only_after_removing_it"></a>[PASS] **[A placed custom gate shows its matrix but can be deleted only after it is removed from the circuit.](application/window/test_custom_gates.py#L367)**
- <a id="test_large_gate_shows_a_note_instead_of_its_matrix"></a>[PASS] **[A six-wire gate shows a note instead of its 64x64 matrix.](application/window/test_custom_gates.py#L392)**
- <a id="test_visualize_nested_controlled_gate"></a>[PASS] **[The diagram expands a nested circuit on mapped wires with its controls, angle and matrix block.](application/window/test_custom_gates.py#L332)**
- <a id="test_create_or_create_and_save"></a>[PASS] **[Create adds the gate to the palette, and Create and save also writes it to a file, retrying after a cancel or failed write.](application/window/test_custom_gates.py#L128)**
- <a id="test_define_matrix_gate_place_and_run"></a>[PASS] **[A typed matrix becomes a palette gate that runs like its matrix, and a non-unitary matrix is refused.](application/window/test_custom_gates.py#L93)**
- <a id="test_define_open_edit_and_save_gate"></a>[PASS] **[A saved gate can be opened, edited and saved back to its own file, and a circuit with the old version can use the edited one.](application/window/test_custom_gates.py#L33)**

### Debugger

- <a id="test_change_basis_after_measurement"></a>[PASS] **[Measuring a collapsed Bell pair in the other basis leaves the third wire unchanged, in both simulation modes.](application/window/test_debugger.py#L117)**
  - [PASS] [`(density=False, inline=False)`](application/window/test_debugger.py#L117)
  - [PASS] [`(density=False, inline=True)`](application/window/test_debugger.py#L117)
  - [PASS] [`(density=True, inline=False)`](application/window/test_debugger.py#L117)
  - [PASS] [`(density=True, inline=True)`](application/window/test_debugger.py#L117)
- <a id="test_debug_menu_opens_independent_window"></a>[PASS] **[The debugger window and the editor's debugger step through columns independently.](application/window/test_debugger.py#L150)**
- <a id="test_debug_phase_and_matrix"></a>[PASS] **[The debugger shows amplitudes and phases like Run, and an open density matrix follows Back and Next.](application/window/test_debugger.py#L24)**
- <a id="test_debug_seed_and_bell_wires"></a>[PASS] **[Per-wire Bell readouts update after each gate, and a seeded noisy run gives the same state after Back.](application/window/test_debugger.py#L59)**
- <a id="test_measure_paused_editor_state"></a>[PASS] **[Measuring while paused uses the chosen wires and basis, and the result survives stepping back and forward.](application/window/test_debugger.py#L87)**

### Editing

- <a id="test_export_qasm_keeps_unsaved_editor_state"></a>[PASS] **[QASM export writes the unsaved circuit to the default folder without saving the project.](application/window/test_editing.py#L171)**
- <a id="test_opened_circuit_shows_trailing_empty_columns"></a>[PASS] **[An opened circuit shows all 30 of its empty columns, so a gate can go in the last one.](application/window/test_editing.py#L236)**
- <a id="test_save_new_open_and_run"></a>[PASS] **[A saved circuit reopens after New circuit and runs the same, and an invalid file leaves it open.](application/window/test_editing.py#L194)**
- <a id="test_drag_bell_pair_after_removing_a_gate"></a>[PASS] **[After right-clicking a stray X away, dragging H and CNOT gives the Bell state.](application/window/test_editing.py#L26)**
- <a id="test_drag_cy_onto_reversed_nonadjacent_wires"></a>[PASS] **[Dragging CY from q3 to q0 turns 0001 into i|1001>, and from q0 to q3 leaves 0001 unchanged.](application/window/test_editing.py#L44)**
  - [PASS] [`(wires=(3, 0))`](application/window/test_editing.py#L44)
  - [PASS] [`(wires=(0, 3))`](application/window/test_editing.py#L44)
- <a id="test_restart_toffoli_in_another_step"></a>[PASS] **[Choosing another column restarts Toffoli at its first control.](application/window/test_editing.py#L85)**
- <a id="test_retry_cnot_target"></a>[PASS] **[A CNOT keeps its control after a duplicate or blocked target.](application/window/test_editing.py#L66)**
- <a id="test_rotation_angles_are_edited_saved_and_exported"></a>[PASS] **[Edited rotation angles survive save, reopen and QASM export, and cancelling the angle discards the gate.](application/window/test_editing.py#L106)**
  - [PASS] [`(source='QASM')`](application/window/test_editing.py#L106)
  - [PASS] [`(source='Qiskit')`](application/window/test_editing.py#L106)
- <a id="test_lowering_qubits_asks_before_removing_gates"></a>[PASS] **[Lowering the qubit count asks before removing gates. Cancel keeps them, and OK removes them.](application/window/test_editing.py#L284)**
- <a id="test_prompt_before_replacing_unsaved_changes"></a>[PASS] **[Open, New circuit and Close ask about unsaved changes. Cancel keeps the circuit, and Don't save goes ahead.](application/window/test_editing.py#L266)**

### Ibm

- <a id="test_api_key_stays_in_the_credential_store"></a>[PASS] **[The IBM API key is kept only in the credential store, never in logs, circuits or exports, and Forget key removes it.](application/window/test_ibm.py#L206)**
- <a id="test_submit_to_a_chosen_device_then_reopen_the_job_by_id"></a>[PASS] **[A circuit is compiled and sent to the chosen IBM device, and reopening the job by ID gives counts in wire order.](application/window/test_ibm.py#L143)**

### Logging

- <a id="test_log_window_lists_runs_and_warnings_with_tracebacks"></a>[PASS] **[Logging > Show log adds a run and a measurement as they happen, shows a failed open with its traceback and filters by level.](application/window/test_logging.py#L27)**
- <a id="test_worker_message_queued_before_refilter_or_clear"></a>[PASS] **[A queued worker message appears once after filtering and stays cleared after Clear.](application/window/test_logging.py#L64)**

### Results

- <a id="test_basis_sweep_preserves_editor_result_and_shows_phase"></a>[PASS] **[Each input gets its own output column, including relative phases, while the editor keeps its run.](application/window/test_results.py#L46)**
- <a id="test_noisy_density_sweep_and_size_limit"></a>[PASS] **[A noisy density sweep shows exact probabilities for both inputs and an oversized table is disabled.](application/window/test_results.py#L85)**
- <a id="test_changing_sources_during_a_comparison_computes_only_the_last_choice"></a>[PASS] **[While a fidelity calculation runs, only the last chosen pair of states is computed next.](application/window/test_results.py#L501)**
- <a id="test_compare_previous_and_current_results"></a>[PASS] **[Compare states pairs the current result with the previous run or the state before a measurement, and a measured Bell pair has fidelity 0.5 with the original.](application/window/test_results.py#L541)**
- <a id="test_compare_with_imported_circuits"></a>[PASS] **[Comparing with an imported circuit uses its saved settings once, and a different qubit count leaves the editor result intact.](application/window/test_results.py#L582)**
- <a id="test_measure_one_bell_wire_chosen_on_the_circuit"></a>[PASS] **[Wires clicked on the circuit are listed top to bottom, and measuring only q0 settles both Bell wires while q2 stays at 50%.](application/window/test_results.py#L448)**
- <a id="test_wire_choice_lasts_until_a_new_circuit"></a>[PASS] **[Wires chosen with the keyboard stay chosen through runs and measurements, drop a removed wire, and reset on New circuit.](application/window/test_results.py#L479)**
- <a id="test_export_results_as_csv"></a>[PASS] **[Export CSV saves each nonzero outcome with its amplitude, probability and phase, and only probabilities for a density matrix.](application/window/test_results.py#L717)**
- <a id="test_select_qubit_and_measure_with_bloch_sphere_open"></a>[PASS] **[The Bloch sphere switches between an entangled wire and a pure wire, then shows the measured state.](application/window/test_results.py#L367)**
- <a id="test_shot_plot_compares_bell_outcomes"></a>[PASS] **[The shot plot shows exact and sampled Bell probabilities, repeats the counts for a typed seed, and keeps the editor result.](application/window/test_results.py#L394)**
- <a id="test_density_run_measured_in_plus_minus_basis_and_reopened"></a>[PASS] **[A density-matrix run shows only probabilities and can measure in the +/- basis, and both settings are saved with the file.](application/window/test_results.py#L112)**
- <a id="test_inspect_matrix_and_wire_probabilities"></a>[PASS] **[The density matrix and wire probabilities follow a measurement of q1 and then of every wire, and clear after an edit.](application/window/test_results.py#L169)**
- <a id="test_matrix_viewer_traces_out_unchecked_qubits"></a>[PASS] **[On a Bell pair the viewer shows the 4x4 matrix with purity 1, and unchecking q1 shows q0 alone as I/2 with purity 0.5.](application/window/test_results.py#L142)**
- <a id="test_mode_switch_preserves_loaded_noise"></a>[PASS] **[Changing only the simulation mode keeps a small noise probability through save, reopen and run.](application/window/test_results.py#L262)**
- <a id="test_noisy_state_vector_run_is_labelled"></a>[PASS] **[Flip marks show the last noisy run, follow the saved idle-noise setting, and clear on a gate edit.](application/window/test_results.py#L278)**
- <a id="test_run_shows_each_wire_starting_state"></a>[PASS] **[Starting bits shown on the wires stay through settings changes and clear on wire or gate edits.](application/window/test_results.py#L206)**
- <a id="test_seed_replays_a_noisy_run"></a>[PASS] **[A random run shows its seed, and typing that seed replays the run and saves it with the circuit.](application/window/test_results.py#L322)**
- <a id="test_wire_returned_to_zero_reads_zero"></a>[PASS] **[After two Hadamards, q0 shows 0 despite rounding errors.](application/window/test_results.py#L253)**
- <a id="test_superposed_bell_pair_with_amplitude_damping"></a>[PASS] **[q0 = 0.6|0> + 0.8|1> through CNOT gives 36% 00 and 64% 11, and damping q1 turns 11 into 10.](application/window/test_results.py#L644)**
- <a id="test_tomography_of_the_last_run_and_a_shot_sweep"></a>[PASS] **[Tomography... rebuilds the Bell pair from the last run and plots a shot sweep of an example state.](application/window/test_results.py#L683)**

### Window

- <a id="test_close_during_run"></a>[PASS] **[Closing during a run discards its unfinished results.](application/window/test_window.py#L101)**
- <a id="test_export_current_circuit_png"></a>[PASS] **[File export captures the unsaved gates and starting bits in a readable PNG.](application/window/test_window.py#L22)**
- <a id="test_retry_after_error"></a>[PASS] **[A failed run returns to the editor and can be retried.](application/window/test_window.py#L88)**
- <a id="test_run_then_measure"></a>[PASS] **[Run shows the loading screen, then the Bell pair can be measured.](application/window/test_window.py#L66)**
- <a id="test_wide_registers_can_be_edited_but_run_reports_the_limit"></a>[PASS] **[201 qubits is refused, while 40 qubits can be edited and Run declines them as above the state-vector limit.](application/window/test_window.py#L36)**
- <a id="test_disposing_window_destroys_run_timer"></a>[PASS] **[Closing a busy window also destroys its run timer.](application/window/test_window.py#L200)**
- <a id="test_replacing_and_clearing_results"></a>[PASS] **[Rerunning keeps only the current and previous results, and clearing the circuit keeps both.](application/window/test_window.py#L180)**
- <a id="test_seed_remains_readable_when_switching_themes"></a>[PASS] **[Typing a seed in dark mode paints a dark field and preserves the seed on return to light mode.](application/window/test_window.py#L116)**
- <a id="test_switch_theme_with_a_circuit_and_results_open"></a>[PASS] **[Switch the editor and its drawings between themes while keeping the open circuit and result.](application/window/test_window.py#L138)**

## Backend tests

### Aer

- <a id="test_density_matrices_match_quikquak"></a>[PASS] **[Aer's density matrix equals QuikQuak's without noise, with gate noise and with idle noise.](backends/test_aer.py#L31)**
  - [PASS] [`(p=0, idle_noise=False)`](backends/test_aer.py#L31)
  - [PASS] [`(p=0.1, idle_noise=False)`](backends/test_aer.py#L31)
  - [PASS] [`(p=0.1, idle_noise=True)`](backends/test_aer.py#L31)
- <a id="test_noisy_shot_counts_approach_the_exact_probabilities"></a>[PASS] **[20,000 noisy shots on Aer come within 0.02 of QuikQuak's exact probabilities in both bases.](backends/test_aer.py#L39)**
  - [PASS] [`(basis='computational')`](backends/test_aer.py#L39)
  - [PASS] [`(basis='hadamard')`](backends/test_aer.py#L39)

### Backend comparison

- <a id="test_aer_compares_noise_as_a_density_matrix"></a>[PASS] **[With noise, Aer's density matrix matches QuikQuak's, and a noisy state vector is skipped as one random run.](backends/test_backend_comparison.py#L83)**
- <a id="test_density_reference_compares_with_the_density_matrix"></a>[PASS] **[A noise-free state vector matches its own density matrix.](backends/test_backend_comparison.py#L75)**
  - [PASS] [`(simulator='Qiskit')`](backends/test_backend_comparison.py#L75)
  - [PASS] [`(simulator='Cirq')`](backends/test_backend_comparison.py#L75)
- <a id="test_every_simulator_matches_quikquak"></a>[PASS] **[Every simulator matches QuikQuak on wire order, relative phase and a non-adjacent controlled gate.](backends/test_backend_comparison.py#L29)**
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
- <a id="test_global_phase_is_reported_but_a_relative_phase_differs"></a>[PASS] **[A global phase still counts as a match, but a flipped relative phase does not.](backends/test_backend_comparison.py#L51)**
- <a id="test_runs_that_cannot_compare_say_why"></a>[PASS] **[The comparison says why a run was skipped: unsupported settings, an SDK error or no reference result.](backends/test_backend_comparison.py#L91)**

### Braket algorithms

- <a id="test_every_algorithm_keeps_braket_state"></a>[PASS] **[Each algorithm has a name and link from its .md file, and its converted circuit gives Braket's state.](backends/test_braket_algorithms.py#L46)**
  - [PASS] [`[bells_inequality]`](backends/test_braket_algorithms.py#L46)
  - [PASS] [`[bernstein_vazirani]`](backends/test_braket_algorithms.py#L46)
  - [PASS] [`[chsh_inequality]`](backends/test_braket_algorithms.py#L46)
  - [PASS] [`[deutsch_jozsa]`](backends/test_braket_algorithms.py#L46)
  - [PASS] [`[grovers_search]`](backends/test_braket_algorithms.py#L46)
  - [PASS] [`[hhl]`](backends/test_braket_algorithms.py#L46)
  - [PASS] [`[quantum_approximate_optimization]`](backends/test_braket_algorithms.py#L46)
  - [PASS] [`[quantum_circuit_born_machine]`](backends/test_braket_algorithms.py#L46)
  - [PASS] [`[quantum_counting]`](backends/test_braket_algorithms.py#L46)
  - [PASS] [`[quantum_fourier_transform]`](backends/test_braket_algorithms.py#L46)
  - [PASS] [`[quantum_phase_estimation]`](backends/test_braket_algorithms.py#L46)
  - [PASS] [`[quantum_walk]`](backends/test_braket_algorithms.py#L46)
  - [PASS] [`[rabi_oscillations]`](backends/test_braket_algorithms.py#L46)
  - [PASS] [`[shors]`](backends/test_braket_algorithms.py#L46)
  - [PASS] [`[simons]`](backends/test_braket_algorithms.py#L46)
  - [PASS] [`[variational_quantum_eigensolver]`](backends/test_braket_algorithms.py#L46)
- <a id="test_invalid_oracle_states_and_couplings"></a>[PASS] **[Invalid marked states and Ising couplings are rejected before the library builds a different circuit.](backends/test_braket_algorithms.py#L30)**
  - [PASS] [`(folder='quantum_counting', value='1, 1')`](backends/test_braket_algorithms.py#L30)
  - [PASS] [`(folder='quantum_counting', value='4')`](backends/test_braket_algorithms.py#L30)
  - [PASS] [`(folder='quantum_approximate_optimization', value='0, i; 0, 0')`](backends/test_braket_algorithms.py#L30)
  - [PASS] [`(folder='quantum_approximate_optimization', value='0, 1')`](backends/test_braket_algorithms.py#L30)

### Braket conversion

- <a id="test_braket_circuit_keeps_its_state_in_the_editor"></a>[PASS] **[Braket gates, controlled ones too, become built-in gates with the same matrix or matrix gates, and give Braket's final state.](backends/test_braket_conversion.py#L18)**

### Python export

- <a id="test_imported_qasm_exports_to_python"></a>[PASS] **[A circuit exported to QASM, imported back and exported to Python keeps its state.](backends/test_python_export.py#L48)**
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
- <a id="test_scripts_build_each_circuit"></a>[PASS] **[Each exported Python script gives QuikQuak's amplitudes when run.](backends/test_python_export.py#L35)**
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

- <a id="test_named_circuits_match"></a>[PASS] **[Every simulator gives the same state as QuikQuak on the reference circuits.](backends/test_simulator_agreement.py#L92)**
  - [PASS] [`(simulator='Qiskit', circuit='no gates')`](backends/test_simulator_agreement.py#L92)
  - [PASS] [`(simulator='Qiskit Aer', circuit='no gates')`](backends/test_simulator_agreement.py#L92)
  - [PASS] [`(simulator='TKET (WIP)', circuit='no gates')`](backends/test_simulator_agreement.py#L92)
  - [PASS] [`(simulator='Cirq', circuit='no gates')`](backends/test_simulator_agreement.py#L92)
  - [PASS] [`(simulator='Q# (WIP)', circuit='no gates')`](backends/test_simulator_agreement.py#L92)
  - [PASS] [`(simulator='PennyLane', circuit='no gates')`](backends/test_simulator_agreement.py#L92)
  - [PASS] [`(simulator='Amazon Braket', circuit='no gates')`](backends/test_simulator_agreement.py#L92)
  - [PASS] [`(circuit='no gates')`](backends/test_simulator_agreement.py#L92)
  - [PASS] [`(simulator='Qiskit', circuit='asymmetric wire pattern')`](backends/test_simulator_agreement.py#L92)
  - [PASS] [`(simulator='Qiskit Aer', circuit='asymmetric wire pattern')`](backends/test_simulator_agreement.py#L92)
  - [PASS] [`(simulator='TKET (WIP)', circuit='asymmetric wire pattern')`](backends/test_simulator_agreement.py#L92)
  - [PASS] [`(simulator='Cirq', circuit='asymmetric wire pattern')`](backends/test_simulator_agreement.py#L92)
  - [PASS] [`(simulator='Q# (WIP)', circuit='asymmetric wire pattern')`](backends/test_simulator_agreement.py#L92)
  - [PASS] [`(simulator='PennyLane', circuit='asymmetric wire pattern')`](backends/test_simulator_agreement.py#L92)
  - [PASS] [`(simulator='Amazon Braket', circuit='asymmetric wire pattern')`](backends/test_simulator_agreement.py#L92)
  - [PASS] [`(circuit='asymmetric wire pattern')`](backends/test_simulator_agreement.py#L92)
  - [PASS] [`(simulator='Qiskit', circuit='rotations with relative phase')`](backends/test_simulator_agreement.py#L92)
  - [PASS] [`(simulator='Qiskit Aer', circuit='rotations with relative phase')`](backends/test_simulator_agreement.py#L92)
  - [PASS] [`(simulator='TKET (WIP)', circuit='rotations with relative phase')`](backends/test_simulator_agreement.py#L92)
  - [PASS] [`(simulator='Cirq', circuit='rotations with relative phase')`](backends/test_simulator_agreement.py#L92)
  - [PASS] [`(simulator='Q# (WIP)', circuit='rotations with relative phase')`](backends/test_simulator_agreement.py#L92)
  - [PASS] [`(simulator='PennyLane', circuit='rotations with relative phase')`](backends/test_simulator_agreement.py#L92)
  - [PASS] [`(simulator='Amazon Braket', circuit='rotations with relative phase')`](backends/test_simulator_agreement.py#L92)
  - [PASS] [`(circuit='rotations with relative phase')`](backends/test_simulator_agreement.py#L92)
  - [PASS] [`(simulator='Qiskit', circuit='non-adjacent controlled custom gate')`](backends/test_simulator_agreement.py#L92)
  - [PASS] [`(simulator='Qiskit Aer', circuit='non-adjacent controlled custom gate')`](backends/test_simulator_agreement.py#L92)
  - [PASS] [`(simulator='TKET (WIP)', circuit='non-adjacent controlled custom gate')`](backends/test_simulator_agreement.py#L92)
  - [PASS] [`(simulator='Cirq', circuit='non-adjacent controlled custom gate')`](backends/test_simulator_agreement.py#L92)
  - [PASS] [`(simulator='Q# (WIP)', circuit='non-adjacent controlled custom gate')`](backends/test_simulator_agreement.py#L92)
  - [PASS] [`(simulator='PennyLane', circuit='non-adjacent controlled custom gate')`](backends/test_simulator_agreement.py#L92)
  - [PASS] [`(simulator='Amazon Braket', circuit='non-adjacent controlled custom gate')`](backends/test_simulator_agreement.py#L92)
  - [PASS] [`(circuit='non-adjacent controlled custom gate')`](backends/test_simulator_agreement.py#L92)
  - [PASS] [`(simulator='Qiskit', circuit='nested controls and an idle wire')`](backends/test_simulator_agreement.py#L92)
  - [PASS] [`(simulator='Qiskit Aer', circuit='nested controls and an idle wire')`](backends/test_simulator_agreement.py#L92)
  - [PASS] [`(simulator='TKET (WIP)', circuit='nested controls and an idle wire')`](backends/test_simulator_agreement.py#L92)
  - [PASS] [`(simulator='Cirq', circuit='nested controls and an idle wire')`](backends/test_simulator_agreement.py#L92)
  - [PASS] [`(simulator='Q# (WIP)', circuit='nested controls and an idle wire')`](backends/test_simulator_agreement.py#L92)
  - [PASS] [`(simulator='PennyLane', circuit='nested controls and an idle wire')`](backends/test_simulator_agreement.py#L92)
  - [PASS] [`(simulator='Amazon Braket', circuit='nested controls and an idle wire')`](backends/test_simulator_agreement.py#L92)
  - [PASS] [`(circuit='nested controls and an idle wire')`](backends/test_simulator_agreement.py#L92)
  - [PASS] [`(simulator='Qiskit', circuit='every built-in gate')`](backends/test_simulator_agreement.py#L92)
  - [PASS] [`(simulator='Qiskit Aer', circuit='every built-in gate')`](backends/test_simulator_agreement.py#L92)
  - [PASS] [`(simulator='TKET (WIP)', circuit='every built-in gate')`](backends/test_simulator_agreement.py#L92)
  - [PASS] [`(simulator='Cirq', circuit='every built-in gate')`](backends/test_simulator_agreement.py#L92)
  - [PASS] [`(simulator='Q# (WIP)', circuit='every built-in gate')`](backends/test_simulator_agreement.py#L92)
  - [PASS] [`(simulator='PennyLane', circuit='every built-in gate')`](backends/test_simulator_agreement.py#L92)
  - [PASS] [`(simulator='Amazon Braket', circuit='every built-in gate')`](backends/test_simulator_agreement.py#L92)
  - [PASS] [`(circuit='every built-in gate')`](backends/test_simulator_agreement.py#L92)
- <a id="test_qiskit_runs_a_wide_controlled_gate_without_its_full_matrix"></a>[PASS] **[Qiskit runs the 12-wire controlled gate in under 16 MiB, though its full matrix needs 256 MiB.](backends/test_simulator_agreement.py#L113)**
- <a id="test_random_circuits_match"></a>[PASS] **[Every simulator gives the same state as QuikQuak on ten random circuits.](backends/test_simulator_agreement.py#L98)**
  - [PASS] [`(simulator='Qiskit', seed=0)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='Qiskit Aer', seed=0)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='TKET (WIP)', seed=0)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='Cirq', seed=0)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='Q# (WIP)', seed=0)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='PennyLane', seed=0)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='Amazon Braket', seed=0)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(seed=0)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='Qiskit', seed=1)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='Qiskit Aer', seed=1)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='TKET (WIP)', seed=1)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='Cirq', seed=1)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='Q# (WIP)', seed=1)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='PennyLane', seed=1)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='Amazon Braket', seed=1)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(seed=1)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='Qiskit', seed=2)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='Qiskit Aer', seed=2)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='TKET (WIP)', seed=2)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='Cirq', seed=2)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='Q# (WIP)', seed=2)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='PennyLane', seed=2)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='Amazon Braket', seed=2)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(seed=2)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='Qiskit', seed=3)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='Qiskit Aer', seed=3)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='TKET (WIP)', seed=3)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='Cirq', seed=3)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='Q# (WIP)', seed=3)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='PennyLane', seed=3)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='Amazon Braket', seed=3)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(seed=3)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='Qiskit', seed=4)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='Qiskit Aer', seed=4)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='TKET (WIP)', seed=4)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='Cirq', seed=4)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='Q# (WIP)', seed=4)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='PennyLane', seed=4)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='Amazon Braket', seed=4)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(seed=4)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='Qiskit', seed=5)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='Qiskit Aer', seed=5)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='TKET (WIP)', seed=5)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='Cirq', seed=5)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='Q# (WIP)', seed=5)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='PennyLane', seed=5)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='Amazon Braket', seed=5)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(seed=5)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='Qiskit', seed=6)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='Qiskit Aer', seed=6)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='TKET (WIP)', seed=6)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='Cirq', seed=6)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='Q# (WIP)', seed=6)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='PennyLane', seed=6)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='Amazon Braket', seed=6)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(seed=6)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='Qiskit', seed=7)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='Qiskit Aer', seed=7)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='TKET (WIP)', seed=7)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='Cirq', seed=7)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='Q# (WIP)', seed=7)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='PennyLane', seed=7)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='Amazon Braket', seed=7)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(seed=7)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='Qiskit', seed=8)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='Qiskit Aer', seed=8)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='TKET (WIP)', seed=8)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='Cirq', seed=8)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='Q# (WIP)', seed=8)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='PennyLane', seed=8)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='Amazon Braket', seed=8)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(seed=8)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='Qiskit', seed=9)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='Qiskit Aer', seed=9)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='TKET (WIP)', seed=9)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='Cirq', seed=9)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='Q# (WIP)', seed=9)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='PennyLane', seed=9)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(simulator='Amazon Braket', seed=9)`](backends/test_simulator_agreement.py#L98)
  - [PASS] [`(seed=9)`](backends/test_simulator_agreement.py#L98)
- <a id="test_superposed_wire_matches"></a>[PASS] **[A wire starting in 0.6|0> + 0.8i|1> gives QuikQuak's state on every simulator and through QASM.](backends/test_simulator_agreement.py#L72)**
  - [PASS] [`(simulator='Qiskit')`](backends/test_simulator_agreement.py#L72)
  - [PASS] [`(simulator='Qiskit Aer')`](backends/test_simulator_agreement.py#L72)
  - [PASS] [`(simulator='TKET (WIP)')`](backends/test_simulator_agreement.py#L72)
  - [PASS] [`(simulator='Cirq')`](backends/test_simulator_agreement.py#L72)
  - [PASS] [`(simulator='Q# (WIP)')`](backends/test_simulator_agreement.py#L72)
  - [PASS] [`(simulator='PennyLane')`](backends/test_simulator_agreement.py#L72)
  - [PASS] [`(simulator='Amazon Braket')`](backends/test_simulator_agreement.py#L72)
- <a id="test_wide_controlled_gate_matches_or_is_refused"></a>[PASS] **[A gate with ten controls on 12 wires runs on the simulators that support it, and TKET and Braket explain their limits.](backends/test_simulator_agreement.py#L104)**
  - [PASS] [`(simulator='Qiskit')`](backends/test_simulator_agreement.py#L104)
  - [PASS] [`(simulator='Qiskit Aer')`](backends/test_simulator_agreement.py#L104)
  - [PASS] [`(simulator='Cirq')`](backends/test_simulator_agreement.py#L104)
  - [PASS] [`(simulator='Q# (WIP)')`](backends/test_simulator_agreement.py#L104)
  - [PASS] [`(simulator='PennyLane')`](backends/test_simulator_agreement.py#L104)
  - [PASS] [`(simulator='TKET (WIP)')`](backends/test_simulator_agreement.py#L104)
  - [PASS] [`(simulator='Amazon Braket')`](backends/test_simulator_agreement.py#L104)
- <a id="test_x_on_q0_gives_10_on_every_simulator"></a>[PASS] **[X on q0 of two qubits gives |10> on every simulator.](backends/test_simulator_agreement.py#L63)**
  - [PASS] [`(simulator='Qiskit')`](backends/test_simulator_agreement.py#L63)
  - [PASS] [`(simulator='Qiskit Aer')`](backends/test_simulator_agreement.py#L63)
  - [PASS] [`(simulator='TKET (WIP)')`](backends/test_simulator_agreement.py#L63)
  - [PASS] [`(simulator='Cirq')`](backends/test_simulator_agreement.py#L63)
  - [PASS] [`(simulator='Q# (WIP)')`](backends/test_simulator_agreement.py#L63)
  - [PASS] [`(simulator='PennyLane')`](backends/test_simulator_agreement.py#L63)
  - [PASS] [`(simulator='Amazon Braket')`](backends/test_simulator_agreement.py#L63)
