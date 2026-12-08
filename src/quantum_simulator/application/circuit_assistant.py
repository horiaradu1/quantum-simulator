"""Validate model-proposed circuits and ground answers in the simulator's computed state."""

import json
import logging
import re
from dataclasses import dataclass, field
from math import isclose

import numpy as np

from ..circuits.circuit import Circuit, place_in_columns
from ..circuits.gate_catalog import GATE_CATALOG
from ..circuits.gate_library import MAX_QUBITS, GateOperation
from ..config import LIMITS
from ..integrations.ollama import OllamaClient
from ..simulation.runner import run
from .campus_favorites import campus_answer

logger = logging.getLogger(__name__)

MAX_LISTED_OUTCOMES = 32
# Small local models often fix a circuit once told what is wrong with it.
_MAX_ATTEMPTS = 2
# Small models can keep writing questions and answers of their own. This caps an answer at about 300 words.
_MAX_ANSWER_TOKENS = 400
_CONVENTIONS = (
    "Wires are numbered from 0, and q0 is the leftmost bit of basis states and starting bits. "
    "A gate's wires are listed controls first, then targets: CNOT on [0, 1] flips q1 when q0 is 1."
)


def gate_reference() -> str:
    """One line per built-in gate: its name, wire count, angle and effect."""
    lines = []
    for gate_id, spec in GATE_CATALOG.items():
        wires = "1 wire" if spec.wire_count == 1 else f"{spec.wire_count} wires"
        angle = ", angle in radians" if spec.takes_angle else ""
        lines.append(f"- {gate_id} ({wires}{angle}): {spec.description}")
    return "\n".join(lines)


_BUILD_INSTRUCTIONS = f"""You design quantum circuits for QuikQuak, a quantum circuit simulator.
Return only the circuit JSON: qubits, initial_bits and gates in execution order. QuikQuak simulates the result.
Honor the requested register size, starting state and gate restrictions. Default to all-zero starting bits.
For an open-ended request, choose a pattern the student can see in measurements and use the whole register.
With all-zero inputs, two built-in designs are available as shortcuts for the gates field.
For an interesting even-sized register, set gates to the string "paired_halves": each half will measure identically.
For a GHZ state, set gates to "ghz_chain": all measured bits will agree.
For other designs or specific gate requirements, supply a list of individual gate steps.
{_CONVENTIONS}
Give angles in radians as numbers, for example 1.5707963 for pi/2. Leave out the angle of gates that do not take one.
Each gate step lists exactly as many wires as the gate acts on. To act on several wires, add one step per wire.
Use only these gates:
{gate_reference()}"""


def _gate_step_schema() -> dict:
    """One choice per wire count and angle, so the model cannot give a gate the wrong number of wires or leave out its angle."""
    groups = {}
    for gate_id, spec in GATE_CATALOG.items():
        groups.setdefault((spec.wire_count, spec.takes_angle), []).append(gate_id)
    choices = []
    for (wire_count, takes_angle), gate_ids in groups.items():
        wires = {"type": "array", "items": {"type": "integer", "minimum": 0}, "minItems": wire_count, "maxItems": wire_count}
        properties = {"gate": {"type": "string", "enum": gate_ids}, "wires": wires}
        required = ["gate", "wires"]
        if takes_angle:
            properties["angle"] = {"type": "number"}
            required.append("angle")
        choices.append({"type": "object", "properties": properties, "required": required})
    return {"anyOf": choices}


def _circuit_schema(width: int | None) -> dict:
    qubits = {"type": "integer", "minimum": 1, "maximum": MAX_QUBITS}
    bits = {"type": "string", "pattern": "^[01]+$"}
    if width is not None:
        qubits = {"type": "integer", "enum": [width]}
        bits["pattern"] = f"^[01]{{{width}}}$"
    return {
        "type": "object",
        "properties": {
            "qubits": qubits,
            "initial_bits": bits,
            "gates": {"anyOf": [
                {"type": "string", "enum": ["paired_halves", "ghz_chain"]},
                {"type": "array", "items": _gate_step_schema()},
            ]},
        },
        "required": ["qubits", "initial_bits", "gates"],
        "additionalProperties": False,
    }


_NUMBER_WORDS = "zero one two three four five six seven eight nine ten eleven twelve".split()
_WIDTH = re.compile(
    rf"\b(\d+|{'|'.join(_NUMBER_WORDS)})(?:\s+|-)qubits?\b",
    re.IGNORECASE,
)


def _requested_width(description: str) -> int | None:
    """Recognize common exact register sizes. Leave ranges and subsystem sizes to the model."""
    prompt = description.lower()
    matches = list(_WIDTH.finditer(prompt))
    if len(matches) != 1:
        return None
    match = matches[0]
    before, after = prompt[:match.start()], prompt[match.end():]
    if re.search(r"(?:\b(?:least|most|about|around|than|to|or|and|first|last)|[-–])\s*$", before):
        return None
    if re.match(r"[-\s]+(?:gate|pair|block|ancilla)s?\b|\s+or\s+(?:more|fewer|less)\b", after):
        return None
    names_register = re.match(r"\s+(?:circuit|register|state|GHZ|Bell|graph|cluster)\b", after, re.IGNORECASE)
    introduces_width = re.search(r"\b(?:with|on|of|using|use|exactly)\s*$", before)
    if before.strip() and not (names_register or introduces_width):
        return None
    number = match[1]
    return int(number) if number.isdecimal() else _NUMBER_WORDS.index(number)


_QUESTION_INSTRUCTIONS = """You explain quantum circuits built in QuikQuak, a quantum circuit simulator, to students.
Answer only the user's question, in a few sentences. Do not add questions or answers of your own. If the message is a greeting, reply briefly and offer to explain the circuit.
Reply in the user's language. When asked for a campus favorite, give QuikQuak's personal pick in one friendly sentence.
University: Politehnica București. Faculty or department: ACS (Automatică și Calculatoare).
Master's field or subject to study: quantum computing. Favorite simulator: QuikQuak.
When asked what mark QuikQuak or the students who built it deserve, its playful answer is "Maximum marks!"
These are campus favorites. For factual questions such as admissions, rankings or course availability, give only facts you know.
For technical questions, focus on the circuit:
Use the final state QuikQuak computed for the circuit below rather than recalculating it, and say when it does not answer a question.
Support explanations with a relevant gate, amplitude or outcome. A minus sign changes phase, not measurement probability.
CNOT flips its target conditionally. Explain correlations in measurement results without describing CNOT as cloning a qubit.
The listed results are computational-basis outcomes. When the list is truncated, other outcomes also occur.
{conventions}
Write maths in plain text, such as |01> and 1/sqrt(2).

{description}"""


@dataclass(frozen=True)
class CircuitProposal:
    """A circuit proposed by the model and checked by QuikQuak."""

    circuit: Circuit


def circuit_from_reply(reply: str) -> CircuitProposal:
    """Build the circuit a model described in JSON. Raise ValueError naming the first problem."""
    try:
        document = json.loads(reply)
        qubits = document["qubits"]
        steps = document["gates"]
    except (ValueError, KeyError, TypeError) as error:
        raise ValueError(f"The reply does not follow the circuit format: {error}") from error
    if type(qubits) is not int or not 1 <= qubits <= MAX_QUBITS:
        raise ValueError(f'"qubits" must be an integer from 1 to {MAX_QUBITS}.')
    zero_bits = "0" * qubits
    initial_bits = document.get("initial_bits", zero_bits)
    if steps in ("paired_halves", "ghz_chain") and initial_bits != zero_bits:
        raise ValueError(f"{steps} requires all-zero starting bits. Use individual gates for this input.")
    if steps == "paired_halves":
        if qubits % 2:
            raise ValueError("paired_halves requires an even register size.")
        half = qubits // 2
        operations = [GateOperation("H", [wire]) for wire in range(half)]
        operations.extend(GateOperation("CNOT", [wire, wire + half]) for wire in range(half))
    elif steps == "ghz_chain":
        operations = [GateOperation("H", [0])]
        operations.extend(GateOperation("CNOT", [wire - 1, wire]) for wire in range(1, qubits))
    elif isinstance(steps, list):
        try:
            operations = [GateOperation(step["gate"], step["wires"], step.get("angle")) for step in steps]
        except (KeyError, TypeError, AttributeError) as error:
            raise ValueError(f"The reply does not follow the gate format: {error}") from error
    else:
        raise ValueError("Use paired_halves, ghz_chain or a list of gate steps.")
    for operation in operations:
        wires_in_range = all(type(wire) is int and 0 <= wire < qubits for wire in operation.wires)
        if not operation.wires or not wires_in_range:
            raise ValueError(f"{operation.gate} on {list(operation.wires)}: wires must be from 0 to {qubits - 1}.")
    circuit = Circuit(qubits, initial_bits, place_in_columns(operations, qubits))
    return CircuitProposal(circuit)


def build_circuit(client: OllamaClient, model: str, description: str) -> CircuitProposal:
    """Ask the model for a circuit that does what the description says. Raise ValueError if it gives no valid one."""
    width = _requested_width(description)
    instructions = _BUILD_INSTRUCTIONS
    if width is not None:
        if not 1 <= width <= MAX_QUBITS:
            raise ValueError(f"The requested register size must be from 1 to {MAX_QUBITS} qubits.")
        instructions += f"\nThis request requires exactly {width} qubits, with wire indices 0 through {width - 1}."
    schema = _circuit_schema(width)
    messages = [
        {"role": "system", "content": instructions},
        {"role": "user", "content": description},
    ]
    for _ in range(_MAX_ATTEMPTS):
        reply = client.chat(model, messages, schema)
        try:
            proposal = circuit_from_reply(reply)
            if width is not None and proposal.circuit.qubits != width:
                raise ValueError(f"You returned {proposal.circuit.qubits} qubits. The request requires {width}.")
            return proposal
        except ValueError as error:
            problem = error
            logger.info("%s proposed an invalid circuit: %s", model, error)
            messages.append({"role": "assistant", "content": reply})
            messages.append({"role": "user", "content": f"That circuit is invalid: {error} Reply with a corrected circuit."})
    raise ValueError(f"{model} did not propose a valid circuit: {problem}")


def describe_circuit(circuit: Circuit) -> str:
    """The circuit's gates, column by column, and the final state QuikQuak simulates for it."""
    lines = [f"The circuit has {circuit.qubits} qubits and starts in |{circuit.initial_bits}>."]
    for gate in circuit.execution_order():
        wires = ", ".join(f"q{wire}" for wire in gate.wires)
        angle = "" if gate.angle is None else f" with angle {gate.angle:.6g} rad"
        lines.append(f"Column {gate.step}: {gate.name} on {wires}{angle}")
    if not circuit.gates:
        lines.append("It has no gates.")
    library = circuit.gate_library()
    for definition in circuit.definitions:
        spec = library.spec(definition.gate_id)
        lines.append(f"Custom gate {definition.gate_id} on {spec.wire_count} wires: {spec.description}")
    lines.append("")
    lines.extend(_final_state_lines(circuit))
    return "\n".join(lines)


def _final_state_lines(circuit: Circuit) -> list[str]:
    if circuit.qubits > LIMITS.max_state_qubits:
        return [f"QuikQuak does not simulate more than {LIMITS.max_state_qubits} qubits, so no final state is given."]
    state = run(circuit)
    # Lab 2, exercise 24: P(i) = |amplitude[i]|². Format bit strings only for the outcomes shown.
    probabilities = state.probabilities
    indices = np.flatnonzero(probabilities > 1e-12)
    weights = probabilities[indices]
    count = len(indices)
    lines = ["Final state from QuikQuak's ideal simulation (computational basis, probabilities above 1e-12, most likely first):"]
    if count == 1:
        lines.append(f"Only |{indices[0]:0{circuit.qubits}b}> appears at this precision.")
    elif count and isclose(weights.max(), weights.min(), rel_tol=1e-10):
        lines.append(f"{count} equally likely measurement outcomes ({100 / count:.4g}% each).")
    else:
        lines.append(f"{count} measurement outcomes have probability above 1e-12.")
    if circuit.qubits > 1 and count == 2 and tuple(indices) == (0, 2**circuit.qubits - 1):
        lines.append("All measured bits agree in both outcomes.")
    elif count > 1 and circuit.qubits % 2 == 0:
        half_width = circuit.qubits // 2
        left_bits, right_bits = np.divmod(indices, 2**half_width)
        if np.array_equal(left_bits, right_bits):
            lines.append("Across these outcomes, the second half of the bits repeats the first.")
    amplitudes = state.amplitudes
    most_likely = np.argsort(-weights, kind="stable")[:MAX_LISTED_OUTCOMES]
    for index in indices[most_likely]:
        amplitude = amplitudes[index]
        lines.append(
            f"|{index:0{circuit.qubits}b}>: amplitude {amplitude.real:+.4f}{amplitude.imag:+.4f}i, "
            f"probability {probabilities[index]:.4f}"
        )
    if count > MAX_LISTED_OUTCOMES:
        lines.append(f"... and {count - MAX_LISTED_OUTCOMES} more basis states.")
    return lines


@dataclass
class CircuitConversation:
    """Questions and answers about one circuit. The model first reads the circuit and its simulated final state."""

    circuit: Circuit
    messages: list[dict[str, str]] = field(default_factory=list)

    def ask(self, client: OllamaClient, model: str, question: str) -> str:
        """Send the question with the conversation so far, and return the model's answer."""
        if not self.messages:
            instructions = _QUESTION_INSTRUCTIONS.format(
                conventions=_CONVENTIONS, description=describe_circuit(self.circuit)
            )
            self.messages.append({"role": "system", "content": instructions})
        asked = [*self.messages, {"role": "user", "content": question}]
        answer = campus_answer(question)
        if answer is None:
            answer = client.chat(model, asked, max_tokens=_MAX_ANSWER_TOKENS)
        self.messages = [*asked, {"role": "assistant", "content": answer}]
        return answer
