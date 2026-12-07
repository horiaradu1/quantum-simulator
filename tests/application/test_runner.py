"""Run circuits through the Python API and the HTTP server, without Qt."""

import json
import subprocess
import sys
import threading
import unittest
from email.message import Message
from math import sqrt
from unittest.mock import Mock, patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import numpy as np
from numpy.testing import assert_allclose, assert_array_equal

from quantum_simulator import (
    Circuit,
    CircuitGate,
    GateOperation,
    PlacedGate,
    RunSettings,
    run,
)
from quantum_simulator.quantum.density_state import MAX_DENSITY_QUBITS
from quantum_simulator.server import MAX_REQUEST_BYTES, SimulationHandler, create_server
from quantum_simulator.simulation.shots import shot_steps
from quantum_simulator.simulation.simulators import QISKIT, run_on

BELL_DOCUMENT = {
    "kind": "circuit",
    "qubits": 2,
    "initial_bits": "00",
    "columns": [
        [{"gate": "H", "wires": [0]}],
        [{"gate": "CNOT", "wires": [0, 1]}],
    ],
    "settings": {"seed": 7, "p": 0},
}


class TestPythonRun(unittest.TestCase):
    """Run circuits with the Python call that the desktop app also uses."""

    def test_columns_run_in_order(self):
        """Gates run by column, not in the order they were placed."""
        # H then X keeps |+>. X then H would give |->.
        circuit = Circuit(1, "0", (PlacedGate(1, "X", (0,)), PlacedGate(0, "H", (0,))))
        assert_allclose(run(circuit).amplitudes, np.array([1, 1]) / sqrt(2))

    def test_qiskit_refuses_settings_it_cannot_run(self):
        """Called directly, an external simulator such as Qiskit rejects noise and a density matrix instead of returning an ideal state."""
        circuit = Circuit(1, "0", (PlacedGate(0, "H", (0,)),))
        with self.assertRaisesRegex(ValueError, "set Noise p to 0 and choose State vector"):
            run_on(QISKIT, circuit, RunSettings(p=1, density=True))

    def test_simulator_and_server_import_without_qt(self):
        """The simulator, editor session and server import while Qt is blocked."""
        script = (
            "import sys; sys.modules['PySide6'] = None; "
            "import quantum_simulator.application.editor, quantum_simulator.server"
        )
        result = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)


class TestShotRuns(unittest.TestCase):
    """Check how shot batches use the configured basis, noise and seed."""

    def collect_shots(self, circuit, settings, shots):
        steps = shot_steps(circuit, settings, shots)
        with self.assertRaises(StopIteration) as finished:
            while True:
                next(steps)
        return finished.exception.value

    def test_shots_use_selected_measurement_basis(self):
        """H on zero always yields plus in the Hadamard basis in both simulation modes."""
        circuit = Circuit(1, "0", (PlacedGate(0, "H", (0,)),))
        for density in (False, True):
            with self.subTest(density=density):
                result = self.collect_shots(circuit, RunSettings(seed=7, density=density, basis="hadamard"), 23)
                assert_array_equal(result.counts, [23, 0])
                assert_allclose(result.exact, [1, 0], atol=1e-12)

    def test_trajectories_draw_fresh_noise_and_replay_by_seed(self):
        """Noise after Z on zero gives both bit values and the same counts when replayed."""
        circuit = Circuit(1, "0", (PlacedGate(0, "Z", (0,)),))
        settings = RunSettings(seed=7, p=0.25)
        result = self.collect_shots(circuit, settings, 1200)
        replay = self.collect_shots(circuit, settings, 1200)
        self.assertEqual(result.counts.sum(), 1200)
        assert_array_equal(result.counts, replay.counts)
        assert_allclose(result.exact, [0.75, 0.25])
        assert_allclose(result.counts / 1200, result.exact, atol=0.05)

    def test_shots_above_density_limit(self):
        """Wide noisy state-vector circuits still return counts when the exact reference cannot fit."""
        width = MAX_DENSITY_QUBITS + 1
        circuit = Circuit(width, "0" * width, (PlacedGate(0, "Z", (0,)),))
        result = self.collect_shots(circuit, RunSettings(seed=5, p=1), 5)
        self.assertIsNone(result.exact)
        self.assertEqual(result.counts.sum(), 5)
        self.assertEqual(result.counts[2 ** (width - 1)], 5)


class TestHttpServer(unittest.TestCase):
    """Send circuit documents to POST /simulate on a local server."""

    def setUp(self):
        quiet_logging = patch.object(SimulationHandler, "log_message")
        quiet_logging.start()
        self.addCleanup(quiet_logging.stop)

        server = create_server(port=0)
        thread = threading.Thread(target=server.serve_forever)
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        host, port = server.server_address
        self.url = f"http://{host}:{port}/simulate"

    def post(self, document, path="/simulate"):
        body = json.dumps(document).encode("utf-8")
        request = Request(self.url.removesuffix("/simulate") + path, data=body, headers={"Content-Type": "application/json"})
        try:
            with urlopen(request) as response:
                return response.status, json.load(response)
        except HTTPError as error:
            with error:
                return error.code, json.load(error)

    def test_bell_state_matches_python(self):
        """The server returns every Bell-state outcome at full precision, as the Python run does."""
        status, body = self.post(BELL_DOCUMENT)
        self.assertEqual(status, 200)

        outcomes = body["outcomes"]
        self.assertEqual([outcome["basis"] for outcome in outcomes], ["00", "01", "10", "11"])
        amplitudes = [complex(*outcome["amplitude"]) for outcome in outcomes]
        assert_array_equal(amplitudes, run(Circuit.from_dict(BELL_DOCUMENT)).amplitudes)
        assert_allclose([outcome["probability"] for outcome in outcomes], [0.5, 0, 0, 0.5])

    def test_measure_returned_state_twice(self):
        """HTTP measurement retains every wire and repeats in the same basis on a second request."""
        for density in (False, True):
            for basis in ("computational", "hadamard"):
                status, state = self.post(BELL_DOCUMENT | {"settings": {"density": density, "basis": basis}})
                self.assertEqual(status, 200)
                status, first = self.post({"state": state, "wires": [1], "seed": 5}, "/measure")
                self.assertEqual(status, 200)
                status, second = self.post({"state": first["state"], "seed": 8}, "/measure")
                self.assertEqual(status, 200)
                self.assertEqual(second["outcome"], first["outcome"] * 2)
                self.assertEqual(second["state"]["qubits"], 2)
                if basis == "hadamard":
                    assert_allclose([r["probability"] for r in first["state"]["outcomes"]], [0.25] * 4)
                for invalid_wires in ([], [2]):
                    status, _ = self.post({"state": state, "wires": invalid_wires}, "/measure")
                    self.assertEqual(status, 400)

    def test_circuit_gate_in_a_request(self):
        """A request defining a Bell gate from a circuit on q3 and q1 gives the same state as the Python definition."""
        bell = CircuitGate("Bell", 2, (GateOperation("H", (0,)), GateOperation("CNOT", (0, 1))))
        circuit = Circuit(4, "0000", (PlacedGate(0, "Bell", (3, 1)),), definitions=(bell,))
        document = circuit.to_dict()
        self.assertEqual(document["definitions"], [{
            "id": "Bell", "kind": "circuit_gate", "wire_count": 2,
            "operations": [{"gate": "H", "wires": [0]}, {"gate": "CNOT", "wires": [0, 1]}],
        }])

        status, body = self.post(document)
        self.assertEqual(status, 200)
        amplitudes = [complex(*outcome["amplitude"]) for outcome in body["outcomes"]]
        assert_array_equal(amplitudes, run(circuit).amplitudes)

    def test_density_request_returns_probabilities_and_matrix(self):
        """A density-matrix run returns each outcome's probability and the matrix, since it has no amplitudes."""
        status, body = self.post(BELL_DOCUMENT | {"settings": {"density": True}})
        self.assertEqual(status, 200)
        self.assertEqual(body["kind"], "density")
        assert_allclose([outcome["probability"] for outcome in body["outcomes"]], [0.5, 0, 0, 0.5])
        matrix = np.array([[complex(*entry) for entry in row] for row in body["matrix"]])
        assert_allclose(matrix, [[0.5, 0, 0, 0.5], [0, 0, 0, 0], [0, 0, 0, 0], [0.5, 0, 0, 0.5]], atol=1e-12)

    def test_invalid_requests_return_an_error(self):
        """Invalid circuits and settings, and registers too large for the chosen simulation, return status 400."""
        cases = {
            "unknown gate": {"columns": [[{"gate": "CNOT10", "wires": [0, 1]}]]},
            "missing wire": {"columns": [[{"gate": "CNOT", "wires": [0]}]]},
            "wire outside register": {"columns": [[{"gate": "H", "wires": [2]}]]},
            "boolean wire": {"columns": [[{"gate": "X", "wires": [True]}]]},
            "oversized angle": {"columns": [[{"gate": "RX", "wires": [0], "angle": 10**400}]]},
            "negative seed": {"settings": {"seed": -1, "p": 0}},
            "noise above 1": {"settings": {"p": 1.5}},
            "density not a boolean": {"settings": {"density": "yes"}},
            "idle noise not a boolean": {"settings": {"idle_noise": 0}},
            "unknown basis": {"settings": {"basis": "z"}},
            "21 qubits as a state vector": {"qubits": 21, "initial_bits": "0" * 21, "columns": []},
            "11 qubits as a density matrix": {
                "qubits": 11, "initial_bits": "0" * 11, "columns": [], "settings": {"density": True},
            },
        }
        for case, changes in cases.items():
            with self.subTest(case=case):
                status, body = self.post(BELL_DOCUMENT | changes)
                self.assertEqual(status, 400)
                self.assertIn("error", body)


class TestCircuitModel(unittest.TestCase):
    """Check the circuit data accepted before simulation."""

    def test_invalid_wires_are_rejected_before_running(self):
        """Document import and Python construction reject invalid wires at placement validation."""
        for wires in ((0, 0), (0, 2), (-1, 1), (True, False), (0, 1.0)):
            with self.subTest(wires=wires):
                document = BELL_DOCUMENT | {"columns": [[{"gate": "CNOT", "wires": list(wires)}]]}
                with self.assertRaisesRegex(ValueError, r"columns\[0\]"):
                    Circuit.from_dict(document)
                with self.assertRaisesRegex(ValueError, r"columns\[0\]"):
                    Circuit(2, "00", (PlacedGate(0, "CNOT", wires),))

    def test_column_count_preserves_empty_columns(self):
        """Leading, internal and trailing empty columns retain their positions on import."""
        h, cnot = BELL_DOCUMENT["columns"]
        cases = (([], []), ([[], []], []), ([[], h, [], cnot, [], []], [1, 3]))
        for columns, occupied_steps in cases:
            with self.subTest(columns=columns):
                circuit = Circuit.from_dict(BELL_DOCUMENT | {"columns": columns})
                self.assertEqual(circuit.column_count, len(columns))
                self.assertEqual([gate.step for gate in circuit.gates], occupied_steps)


class TestRequestLength(unittest.TestCase):
    """Check framing errors before the handler touches the request stream."""

    def test_bad_lengths_are_rejected_before_read(self):
        """Missing, malformed, ambiguous and oversized lengths get a client error before reading."""
        cases = (
            ([], 411),
            (["-1"], 400),
            (["1.5"], 400),
            (["1", "2"], 400),
            ([str(MAX_REQUEST_BYTES + 1)], 413),
        )
        for lengths, status in cases:
            with self.subTest(lengths=lengths):
                handler = Mock()
                handler.path = "/simulate"
                handler.headers = Message()
                for length in lengths:
                    handler.headers["Content-Length"] = length
                SimulationHandler.do_POST(handler)
                handler.rfile.read.assert_not_called()
                actual_status, payload = handler._send_json.call_args.args
                self.assertEqual(actual_status, status)
                self.assertIn("error", payload)
