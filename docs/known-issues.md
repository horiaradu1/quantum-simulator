# Known issues

**Gate layout.** When you reopen a gate made from a circuit, operations that shared a column appear in separate columns. The gate still gives the same result.

## Debugger pauses between columns

Both debuggers show the register after every occupied column. If two gates share a column, the intermediate state after the first gate is unavailable for inspection. This matters when an idle-qubit flip after that gate affects the input to the second gate. Gate-by-gate stepping is a possible follow-up. To inspect that boundary today, place the gates in consecutive columns in their original placement order.

## Noise badges can cover gates, and per-gate versus per-column timing affects their placement

The simulator runs columns from left to right. Within a column, gates run in the order you placed them. Noise is applied immediately after each gate, with X before Z when both occur. With idle noise enabled, a flip on another wire can happen before that wire's gate runs. The canvas shows that flip to the left of the gate and later flips to its right.

To reproduce the overlap:

1. Start a blank eight-qubit circuit in **State vector** mode.
2. In the first column, place one H on each wire, starting at q0 and ending at q7, in that order.
3. Set **Noise p** to **1**, enable **Apply noise to idle qubits** (off by default), and click **Run**. Any seed works.

On q0, all eight `XZ` pairs happen after H. The badge is centered to the right of H, but its text extends left and covers the gate. On q7, seven pairs belong before H and one after it. The overlap affects the drawing only.

**Badge placement.** Flips from one noise event on different wires commute and can be shown at the same time. With idle noise off, each badge can sit to the right of its gate. With idle noise on, preserve the order on each wire when shortening a badge. For example, on a wire starting in `|0>`, an X flip before H gives `|->`, while the same flip after H gives `|+>`.

**Open design question.** Should a column optionally represent one simultaneous time step, with noise applied once per qubit after all its gates? In the example above, that would give each wire one noise event instead of eight. Qiskit Aer supports errors attached to gates, and Cirq also supports noise per moment. [Qiskit Aer noise models](https://quantum.cloud.ibm.com/docs/en/qiskit/build-noise-models) - [Cirq per-moment noise](https://quantumai.google/reference/python/cirq/ConstantQubitNoiseModel)

## Closing during a backend run

The window closes immediately. An active SDK call finishes in the background before Python exits. Closing **Compare backends** also stops the remaining runs.

## Backend comparison in density-matrix mode

At zero noise, external state vectors can match QuikQuak's density matrix. Noise skips external runs, except Qiskit Aer in Density matrix mode, which compares its noisy density matrix. A failed QuikQuak run stops the comparison.

## TKET runs at most 11 qubits

TKET's `get_statevector()` supports up to 11 qubits. For wider circuits, Run and Compare backends report the error from pytket.

## Amazon Braket runs controlled gates as matrices of up to 10 wires

Braket's local simulator (1.43) can apply control modifiers incorrectly on some wire layouts. QuikQuak uses a dense matrix for controlled gates without a named Braket operation and caps these at 10 wires.

## Q# can return the state times -1

QDK 1.34 can add a global phase of pi when Y follows H. The states are equivalent, so **Compare backends** reports a match.

## Retired issues

The old shared `data/custom_gates.json` file could lose changes when two windows saved at once. Invalid UTF-8 in that file could also block saves. The app now stores custom gates in circuit files or individual gate files.
