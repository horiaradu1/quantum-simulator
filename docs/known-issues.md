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

## The app can keep running after you close it during a long Qiskit run

The window closes at once and the run's result is dropped. The Qiskit call cannot be interrupted, so it finishes in the background, and Python waits for it before the process exits. With an extreme circuit, such as a gate under nested controls across 20 wires, this takes about 40 s.

**Possible fix.** Python does not wait for a daemon thread at exit. Running Qiskit on one would need a small custom worker in place of the `ThreadPoolExecutor` in [editor.py](../src/quantum_simulator/application/editor.py).

## Retired issues

The old shared `data/custom_gates.json` file could lose changes when two windows saved at once. Invalid UTF-8 in that file could also block saves. The app now stores custom gates in circuit files or individual gate files.
