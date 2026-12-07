"""Submit circuits to IBM Quantum devices and read back each job's status and counts.

The account is kept in the operating system's credential store, never in circuit files, exports or logs.
"""

from dataclasses import dataclass, field

import keyring
from keyring.errors import PasswordDeleteError
from qiskit import QuantumCircuit
from qiskit.primitives import BitArray, PrimitiveResult, SamplerPubResult
from qiskit.providers import BackendV2
from qiskit.transpiler import generate_preset_pass_manager
from qiskit_ibm_runtime import (
    QiskitRuntimeService,
    QuantumProgram,
    RuntimeJobV2,
    SamplerV2,
)

from ...circuits.circuit import Circuit
from ...quantum.state import MAX_STATE_QUBITS
from ..adapters.qiskit import script, to_qiskit

_CREDENTIAL_SERVICE = "QuikQuak IBM Quantum"
_API_KEY = "api_key"
_INSTANCE = "instance"
_CHANNEL = "ibm_quantum_platform"
_OPTIMIZATION_LEVEL = 1
DEFAULT_SHOTS = 1000


@dataclass(frozen=True)
class IbmAccount:
    """An IBM Quantum API key and, optionally, the instance (CRN or name) that runs its jobs."""

    # Left out of repr so a traceback or log line never shows the key.
    api_key: str = field(repr=False)
    instance: str = ""


@dataclass(frozen=True)
class Device:
    """A device the account can submit jobs to."""

    name: str
    qubits: int


@dataclass(frozen=True)
class JobReport:
    """A job's status and device, and its counts once the status is DONE.

    Count keys hold one bit per circuit wire with q0 on the left, as QuikQuak writes basis states.
    """

    job_id: str
    status: str
    device: str
    counts: dict[str, int] | None = None


def saved_account() -> IbmAccount | None:
    """The account remembered on this computer, or None."""
    api_key = keyring.get_password(_CREDENTIAL_SERVICE, _API_KEY)
    if api_key is None:
        return None
    instance = keyring.get_password(_CREDENTIAL_SERVICE, _INSTANCE) or ""
    return IbmAccount(api_key, instance)


def remember_account(account: IbmAccount) -> None:
    """Keep the account in the operating system's credential store for the next session."""
    forget_account()
    keyring.set_password(_CREDENTIAL_SERVICE, _API_KEY, account.api_key)
    if account.instance:
        keyring.set_password(_CREDENTIAL_SERVICE, _INSTANCE, account.instance)


def forget_account() -> None:
    """Remove the remembered account, if there is one."""
    for name in (_API_KEY, _INSTANCE):
        try:
            keyring.delete_password(_CREDENTIAL_SERVICE, name)
        except PasswordDeleteError:
            pass


def compile_for(circuit: Circuit, backend: BackendV2) -> QuantumCircuit:
    """Measure every wire, then rewrite the circuit in the device's own gates and qubit connections."""
    measured = to_qiskit(circuit)
    measured.measure_all()
    pass_manager = generate_preset_pass_manager(optimization_level=_OPTIMIZATION_LEVEL, backend=backend)
    return pass_manager.run(measured)


def _counts_q0_left(result: PrimitiveResult) -> dict[str, int] | None:
    if not isinstance(result, PrimitiveResult) or len(result) != 1 or not isinstance(result[0], SamplerPubResult):
        return None
    registers = list(result[0].data.values())
    if not registers or any(not isinstance(bits, BitArray) or bits.shape for bits in registers):
        return None
    counts = result[0].join_data().get_counts()
    return {bits[::-1]: count for bits, count in counts.items()}


def _job_report(job: RuntimeJobV2) -> JobReport:
    status = job.status()
    counts = None
    if status == "DONE" and job.primitive_id in {"executor", "sampler"}:
        counts = _counts_q0_left(job.result())
    return JobReport(job.job_id(), status, job.backend().name, counts)


def run_script(circuit: Circuit, device: str | None, shots: int) -> str:
    """Export the editor circuit with local and hardware execution options."""
    return script(circuit, "IBM Quantum", run_state=False) + f'''
qc.measure_all()
RUN_ON_HARDWARE = False
SHOTS = {shots}
DEVICE = {device!r}
INSTANCE = None  # Optional IBM instance name or CRN.

if RUN_ON_HARDWARE:
    from getpass import getpass
    from qiskit.transpiler import generate_preset_pass_manager
    from qiskit_ibm_runtime import QiskitRuntimeService, SamplerV2

    service = QiskitRuntimeService(channel={_CHANNEL!r}, token=getpass("IBM Quantum API key: "), instance=INSTANCE)
    if DEVICE:
        backend = service.backend(DEVICE)
    else:
        backend = service.least_busy(min_num_qubits=qc.num_qubits, operational=True)
    compiled = generate_preset_pass_manager(optimization_level={_OPTIMIZATION_LEVEL}, backend=backend).run(qc)
    job = SamplerV2(mode=backend).run([compiled], shots=SHOTS)
    print("Job ID:", job.job_id())
else:
    if qc.num_qubits > {MAX_STATE_QUBITS}:
        raise ValueError("This local run supports at most {MAX_STATE_QUBITS} qubits.")
    from qiskit import transpile
    from qiskit_aer import AerSimulator

    backend = AerSimulator()
    compiled = transpile(qc, backend)
    print(backend.run(compiled, shots=SHOTS).result().get_counts())
'''


class IbmConnection:
    """A signed-in IBM Quantum session. Every call makes network requests, so keep them off the GUI thread."""

    def __init__(self, account: IbmAccount):
        # QiskitRuntimeService.save_account() would write the key to a plain-text file, so it is passed directly.
        self._service = QiskitRuntimeService(
            channel=_CHANNEL, token=account.api_key, instance=account.instance or None
        )

    def devices(self) -> list[Device]:
        """The devices that are running, by name."""
        backends = self._service.backends(operational=True)
        devices = [Device(backend.name, backend.num_qubits) for backend in backends]
        return sorted(devices, key=lambda device: device.name)

    def submit(self, circuit: Circuit, device: str | None, shots: int) -> JobReport:
        """Compile the circuit for the device and queue it with the given number of shots."""
        if device is None:
            backend = self._service.least_busy(min_num_qubits=circuit.qubits, operational=True)
        else:
            backend = self._service.backend(device)
        job = SamplerV2(mode=backend).run([compile_for(circuit, backend)], shots=shots)
        return JobReport(job.job_id(), "SUBMITTED", backend.name)

    def jobs(self) -> list[tuple[str, str]]:
        """List accessible jobs newest first in the active instance."""
        entries = []
        for job in self._service.jobs(limit=None):
            date = job.creation_date
            label = f"{date:%Y-%m-%d %H:%M}   {job.job_id()}" if date else job.job_id()
            entries.append((job.job_id(), label))
        return entries

    def job_circuits(self, job_id: str) -> str:
        """Draw the compiled circuit inputs retained by IBM."""
        inputs = self._service.job(job_id).inputs or {}
        program = inputs.get("quantum_program")
        if isinstance(program, QuantumProgram):
            circuits = [item.circuit for item in program.items]
        elif program is not None:
            return "IBM returned circuit inputs, but the installed Qiskit Runtime could not decode them."
        else:
            circuits = [pub.circuit if hasattr(pub, "circuit") else pub[0] for pub in inputs.get("pubs", [])]
        diagrams = [str(circuit.draw(output="text", idle_wires=False, fold=-1)) for circuit in circuits]
        return "\n\n".join(diagrams) or "IBM returned no circuit inputs for this job."

    def job(self, job_id: str) -> JobReport:
        """Look up a job by its ID, with its counts once it is done."""
        return _job_report(self._service.job(job_id))
