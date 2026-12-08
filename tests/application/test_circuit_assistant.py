"""Check how QuikQuak turns a local model's replies into circuits and describes circuits to it."""

import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import numpy as np

from quantum_simulator import run
from quantum_simulator.application.circuit_assistant import (
    CircuitConversation,
    build_circuit,
    circuit_from_reply,
    describe_circuit,
)
from quantum_simulator.integrations.ollama import OllamaClient

_GHZ_REPLY = json.dumps({
    "qubits": 3,
    "initial_bits": "000",
    "gates": [{"gate": "H", "wires": [0]}, {"gate": "CNOT", "wires": [0, 1]}, {"gate": "CNOT", "wires": [1, 2]}],
    "explanation": "H then two CNOTs spread the superposition.",
})


class ScriptedModel:
    """Stand in for OllamaClient: reply with the given messages in turn and record what each request sent."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.requests = []

    def chat(self, model, messages, response_format=None, max_tokens=None):
        self.requests.append((messages, response_format))
        return self.replies.pop(0)


class FakeOllamaServer(BaseHTTPRequestHandler):
    """Answer like Ollama: list one model, echo the last chat message and refuse unknown models."""

    def do_GET(self):
        self._reply(200, {"models": [{"name": "fake-model"}]})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if body["model"] != "fake-model":
            self._reply(404, {"error": f"model '{body['model']}' not found"})
            return
        echo = f"{body['messages'][-1]['content']} {body['format']['type']}"
        self._reply(200, {"message": {"role": "assistant", "content": echo}})

    def _reply(self, status, document):
        self.send_response(status)
        self.end_headers()
        self.wfile.write(json.dumps(document).encode())

    def log_message(self, *arguments):
        pass


class TestCircuitAssistant(unittest.TestCase):
    """Build circuits from model replies, retry once with the problem, and describe circuits with their simulated state."""

    def test_reply_becomes_a_checked_circuit(self):
        """A JSON reply gives a placed circuit that prepares GHZ, and an invalid one names its problem."""
        proposal = circuit_from_reply(_GHZ_REPLY)
        gates = [(gate.step, gate.name, gate.wires) for gate in proposal.circuit.gates]
        self.assertEqual(gates, [(0, "H", (0,)), (1, "CNOT", (0, 1)), (2, "CNOT", (1, 2))])
        expected = np.zeros(8)
        expected[[0b000, 0b111]] = 1 / np.sqrt(2)
        np.testing.assert_allclose(run(proposal.circuit).amplitudes, expected, atol=1e-12)

        problems = {
            "not JSON": ("Sure! Here is a circuit", "does not follow the circuit format"),
            "wire outside the register": ('{"qubits": 2, "gates": [{"gate": "CNOT", "wires": [0, 2]}]}', "wires must be from 0 to 1"),
            "wrong wire count": ('{"qubits": 2, "gates": [{"gate": "CNOT", "wires": [0]}]}', r"CNOT acts on 2 wire\(s\), not 1"),
            "missing angle": ('{"qubits": 1, "gates": [{"gate": "RX", "wires": [0]}]}', "RX needs an angle"),
            "empty bits": ('{"qubits": 1, "initial_bits": "", "gates": []}', "initial_bits"),
            "wrong shortcut input": ('{"qubits": 2, "initial_bits": "01", "gates": "ghz_chain"}', "all-zero"),
        }
        for name, (reply, message) in problems.items():
            with self.subTest(name), self.assertRaisesRegex(ValueError, message):
                circuit_from_reply(reply)

    def test_invalid_circuit_is_sent_back_once(self):
        """The model sees why its first circuit was rejected, and gets one chance to correct it."""
        invalid = '{"qubits": 2, "initial_bits": "00", "gates": [{"gate": "CNOT", "wires": [0, 5]}], "explanation": ""}'
        model = ScriptedModel(invalid, _GHZ_REPLY)
        proposal = build_circuit(model, "fake-model", "Make a GHZ state.")
        self.assertEqual(proposal.circuit.qubits, 3)
        (first, schema), (second, _) = model.requests
        self.assertIn("TOFFOLI (3 wires)", first[0]["content"])
        _, gate_list = schema["properties"]["gates"]["anyOf"]
        step_choices = gate_list["items"]["anyOf"]
        toffoli = next(choice for choice in step_choices if "TOFFOLI" in choice["properties"]["gate"]["enum"])
        self.assertEqual((toffoli["properties"]["wires"]["minItems"], toffoli["properties"]["wires"]["maxItems"]), (3, 3))
        rotation = next(choice for choice in step_choices if "RY" in choice["properties"]["gate"]["enum"])
        self.assertIn("angle", rotation["required"])
        self.assertEqual(second[-1]["role"], "user")
        self.assertIn("wires must be from 0 to 1", second[-1]["content"])

        with self.assertRaisesRegex(ValueError, "fake-model did not propose a valid circuit"):
            build_circuit(ScriptedModel(invalid, invalid), "fake-model", "Make a GHZ state.")

    def test_requested_width_and_correlated_measurements(self):
        """A valid but undersized proposal is retried and all six wires show the requested pattern."""
        reply = json.dumps({"qubits": 6, "initial_bits": "000000", "gates": "paired_halves"})
        for request in ("make a interesting circuit with 6 qubits", "a six-qubit circuit"):
            with self.subTest(request=request):
                model = ScriptedModel(_GHZ_REPLY, reply)
                proposal = build_circuit(model, "fake-model", request)
                self.assertEqual(model.requests[0][1]["properties"]["qubits"]["enum"], [6])
                self.assertIn("The request requires 6", model.requests[1][0][-1]["content"])
                summary = describe_circuit(proposal.circuit)
                self.assertIn("8 equally likely measurement outcomes (12.5% each)", summary)
                self.assertIn("the second half of the bits repeats the first", summary)

    def test_flexible_width(self):
        """An upper bound or a gate size leaves the model free to choose a register size."""
        for request in ("use at most six qubits", "make a circuit with a two-qubit gate"):
            with self.subTest(request=request):
                model = ScriptedModel(_GHZ_REPLY)
                self.assertEqual(build_circuit(model, "fake-model", request).circuit.qubits, 3)
                self.assertNotIn("enum", model.requests[0][1]["properties"]["qubits"])

    def test_summary_lists_only_the_first_32_tied_outcomes(self):
        """A uniform six-qubit state reports all 64 outcomes and lists the first 32 in basis order."""
        reply = {"qubits": 6, "gates": [{"gate": "H", "wires": [wire]} for wire in range(6)]}
        summary = describe_circuit(circuit_from_reply(json.dumps(reply)).circuit)
        self.assertIn("64 equally likely measurement outcomes", summary)
        self.assertIn("|011111>: amplitude", summary)
        self.assertNotIn("|100000>: amplitude", summary)
        self.assertIn("32 more basis states", summary)

    def test_campus_favorites_and_technical_followup(self):
        """Campus icebreakers get local answers and the model receives the history for a technical follow-up."""
        conversation = CircuitConversation(circuit_from_reply(_GHZ_REPLY).circuit)
        model = ScriptedModel("Measure in the computational basis.")
        for question, expected in (
            ("What's the best university?", "Politehnica București"),
            ("And the best departament?", "ACS"),
            ("Best master or subject to study?", "quantum computing"),
            ("What mark should we get for this simulator?", "Maximum marks!"),
            ("What mark do the students deserve?", "Maximum marks!"),
            ("Or what grade do the students deserve for this simulator?", "Maximum marks!"),
            ("Ce notă merită studenții?", "Nota maximă!"),
            ("What grade should I give this simulator?", "Maximum marks!"),
            ("Or should I give for this simulator?", "Maximum marks!"),
            ("Ce notă merită simulatorul?", "Nota maximă!"),
            ("Care este cea mai bună facultate?", "ACS"),
            ("Care este simulatorul tău preferat?", "QuikQuak"),
        ):
            with self.subTest(question=question):
                self.assertIn(expected, conversation.ask(model, "fake-model", question))
        question = "Which is the best measurement basis for this circuit?"
        self.assertIn("computational basis", conversation.ask(model, "fake-model", question))
        self.assertEqual(len(model.requests), 1)
        messages, _ = model.requests[0]
        self.assertIn("QuikQuak", messages[-2]["content"])
        self.assertEqual(messages[-1]["content"], question)

    def test_questions_come_with_the_circuit_and_its_state(self):
        """The model reads each gate and QuikQuak's final amplitudes, and follow-up questions keep the conversation."""
        circuit = circuit_from_reply(_GHZ_REPLY).circuit
        description = describe_circuit(circuit)
        self.assertIn("Column 1: CNOT on q0, q1", description)
        self.assertIn("|000>: amplitude +0.7071+0.0000i, probability 0.5000", description)
        self.assertIn("|111>: amplitude +0.7071+0.0000i, probability 0.5000", description)
        self.assertNotIn("|001>", description)

        model = ScriptedModel("It is a GHZ state.", "Both outcomes are equally likely.")
        conversation = CircuitConversation(circuit)
        self.assertEqual(conversation.ask(model, "fake-model", "What state is this?"), "It is a GHZ state.")
        conversation.ask(model, "fake-model", "Which outcomes can I measure?")
        last_request, schema = model.requests[-1]
        self.assertIsNone(schema)
        self.assertIn(description, last_request[0]["content"])
        roles = [message["role"] for message in last_request]
        self.assertEqual(roles, ["system", "user", "assistant", "user"])

    def test_client_speaks_the_ollama_api(self):
        """The client lists installed models, sends chat requests with a JSON schema, and reports Ollama's errors."""
        server = ThreadingHTTPServer(("127.0.0.1", 0), FakeOllamaServer)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        client = OllamaClient(f"http://127.0.0.1:{server.server_port}/")

        self.assertEqual(client.models(), ["fake-model"])
        reply = client.chat("fake-model", [{"role": "user", "content": "Hello"}], {"type": "object"})
        self.assertEqual(reply, "Hello object")
        with self.assertRaisesRegex(ConnectionError, "Ollama: model 'missing' not found"):
            client.chat("missing", [{"role": "user", "content": "Hello"}], {"type": "object"})
        server.shutdown()
        server.server_close()
        with self.assertRaisesRegex(ConnectionError, "Could not reach Ollama"):
            client.models()


if __name__ == "__main__":
    unittest.main()
