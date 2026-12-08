"""Submit circuits to Amazon Braket devices and read back each task's state and counts.

The AWS keys are kept in the operating system's credential store, never in circuit files, exports or logs.
"""

import logging
import re
from dataclasses import dataclass, field

import boto3
import keyring
from botocore.exceptions import BotoCoreError, ClientError
from braket.aws import AwsDevice, AwsDeviceType, AwsQuantumTask, AwsSession
from keyring.errors import PasswordDeleteError

from ...circuits.circuit import Circuit
from ..adapters.braket import convert

logger = logging.getLogger(__name__)

_CREDENTIAL_SERVICE = "QuikQuak Amazon Braket"
_ACCESS_KEY_ID = "access_key_id"
_SECRET_ACCESS_KEY = "secret_access_key"
_REGION = "region"
_RESULTS_FOLDER = "results_folder"
# Devices that run gate circuits accept OpenQASM programs. Analog devices such as QuEra Aquila do not.
_GATE_MODEL_ACTION = "braket.ir.openqasm.program"
# The folder AwsDevice.run uses in the results bucket when it is given none.
_DEFAULT_FOLDER = "tasks"
DEFAULT_SHOTS = 1000


@dataclass(frozen=True)
class BraketAccount:
    """AWS access keys, the region for Braket and where results go in S3, written bucket/folder.

    An empty region uses the AWS configuration's default. An empty results folder uses Braket's default bucket.
    """

    access_key_id: str
    # Left out of repr so a traceback or log line never shows the secret.
    secret_access_key: str = field(repr=False)
    region: str = ""
    results_folder: str = ""


@dataclass(frozen=True)
class Device:
    """A gate-based device or simulator the account can submit tasks to."""

    name: str
    arn: str
    provider: str
    qubits: int


@dataclass(frozen=True)
class TaskReport:
    """A task's state and device, and its counts once the state is COMPLETED.

    Count keys hold one bit per circuit wire with q0 on the left, as QuikQuak writes basis states.
    """

    task_arn: str
    state: str
    device: str
    counts: dict[str, int] | None = None


def saved_account() -> BraketAccount | None:
    """The account remembered on this computer, or None."""
    access_key_id = keyring.get_password(_CREDENTIAL_SERVICE, _ACCESS_KEY_ID)
    secret_access_key = keyring.get_password(_CREDENTIAL_SERVICE, _SECRET_ACCESS_KEY)
    if access_key_id is None or secret_access_key is None:
        return None
    region = keyring.get_password(_CREDENTIAL_SERVICE, _REGION) or ""
    results_folder = keyring.get_password(_CREDENTIAL_SERVICE, _RESULTS_FOLDER) or ""
    return BraketAccount(access_key_id, secret_access_key, region, results_folder)


def remember_account(account: BraketAccount) -> None:
    """Keep the account in the operating system's credential store for the next session."""
    forget_account()
    keyring.set_password(_CREDENTIAL_SERVICE, _ACCESS_KEY_ID, account.access_key_id)
    keyring.set_password(_CREDENTIAL_SERVICE, _SECRET_ACCESS_KEY, account.secret_access_key)
    if account.region:
        keyring.set_password(_CREDENTIAL_SERVICE, _REGION, account.region)
    if account.results_folder:
        keyring.set_password(_CREDENTIAL_SERVICE, _RESULTS_FOLDER, account.results_folder)


def forget_account() -> None:
    """Remove the remembered account, if there is one."""
    for name in (_ACCESS_KEY_ID, _SECRET_ACCESS_KEY, _REGION, _RESULTS_FOLDER):
        try:
            keyring.delete_password(_CREDENTIAL_SERVICE, name)
        except PasswordDeleteError:
            pass


class BraketConnection:
    """A signed-in AWS session for Braket. Every call makes network requests, so keep them off the GUI thread."""

    def __init__(self, account: BraketAccount):
        boto_session = boto3.Session(
            aws_access_key_id=account.access_key_id,
            aws_secret_access_key=account.secret_access_key,
            region_name=account.region or None,
        )
        # Wrong keys fail here, rather than as an empty device list after every region refuses them.
        boto_session.client("sts").get_caller_identity()
        self._session = AwsSession(boto_session=boto_session)
        bucket, _, folder = account.results_folder.strip("/ ").partition("/")
        self._bucket = bucket
        self._folder = folder or _DEFAULT_FOLDER
        logger.info("Signed in to Amazon Braket in %s", boto_session.region_name)

    @property
    def results_location(self) -> str:
        """Where task results go, for the user to read."""
        if not self._bucket:
            return "Braket's default bucket"
        return f"s3://{self._bucket}/{self._folder}"

    def devices(self) -> list[Device]:
        """The online gate-based devices, simulators first, then by name. Regions the keys cannot search are skipped."""
        found = AwsDevice.get_devices(statuses=["ONLINE"], aws_session=self._session)
        simulators_first = sorted(found, key=lambda device: device.type != AwsDeviceType.SIMULATOR)
        devices = []
        for device in simulators_first:
            properties = device.properties
            if _GATE_MODEL_ACTION in properties.action:
                qubits = properties.paradigm.qubitCount
                devices.append(Device(device.name, device.arn, device.provider_name, qubits))
        return devices

    def submit(self, circuit: Circuit, device_arn: str, shots: int) -> TaskReport:
        """Queue the circuit with the given number of shots. Braket measures every wire at the end."""
        device = AwsDevice(device_arn, aws_session=self._session)
        # With no destination, Braket selects its default bucket in the device's region.
        destination = (self._bucket, self._folder) if self._bucket else None
        task = device.run(convert(circuit), s3_destination_folder=destination, shots=shots)
        logger.info("Submitted task %s to %s with %d shots", task.id, device.name, shots)
        # The task already exists. A status lookup failure must still leave the user with its ARN.
        try:
            state = task.state()
        except (BotoCoreError, ClientError) as error:
            logger.warning("Could not read the status of submitted task %s: %s", task.id, error)
            state = "SUBMITTED"
        return TaskReport(task.id, state, device.name)

    def tasks(self) -> list[tuple[str, str]]:
        """List the account's tasks in every Braket region, newest first. Regions the keys cannot search are skipped."""
        found = []
        for region in AwsDevice.REGIONS:
            client = self._session_in(region).braket_client
            try:
                for page in client.get_paginator("search_quantum_tasks").paginate(filters=[]):
                    found.extend(page["quantumTasks"])
            except (BotoCoreError, ClientError) as error:
                logger.warning("Could not list Amazon Braket tasks in %s: %s", region, error)
        found.sort(key=lambda task: task["createdAt"], reverse=True)
        entries = []
        for task in found:
            device = task["deviceArn"].split("/")[-1]
            label = f"{task['createdAt']:%Y-%m-%d %H:%M}   {device}   {task['status']}"
            entries.append((task["quantumTaskArn"], label))
        return entries

    def task(self, task_arn: str) -> TaskReport:
        """Look up a task by its ARN, with its counts once it is completed."""
        match = re.fullmatch(r"arn:aws:braket:(?P<region>[^:]+):[^:]+:quantum-task/[^/:]+", task_arn)
        if match is None:
            raise ValueError("A task ARN looks like arn:aws:braket:<region>:<account>:quantum-task/<id>.")
        session = self._session_in(match["region"])
        task = AwsQuantumTask(task_arn, aws_session=session)
        state = task.state()
        device = AwsDevice(task.metadata()["deviceArn"], aws_session=session)
        # Account history also includes analytic and analog tasks without gate-model shot counts.
        counts = None
        if state == "COMPLETED":
            measurements = getattr(task.result(), "measurement_counts", None)
            if measurements is not None:
                counts = dict(measurements)
        return TaskReport(task_arn, state, device.name, counts)

    def _session_in(self, region: str) -> AwsSession:
        if region == self._session.boto_session.region_name:
            return self._session
        return self._session.copy_session(region)
