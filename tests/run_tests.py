"""Run the suites in topic order and link the checklist results to their tests, circuit images and assignment checks."""

import os
import re
import sys
import unittest
from collections import Counter
from dataclasses import dataclass, field
from html import escape
from inspect import getsourcefile, getsourcelines, unwrap
from os.path import relpath
from pathlib import Path
from textwrap import indent
from urllib.parse import quote

from PySide6.QtCore import qInstallMessageHandler
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication

from quantum.case import ReportedCircuit
from quantum_simulator.gui.circuit_view import circuit_image

_REPORT_ICONS = {
    "PASS": "[PASS]",
    "FAIL": "[FAIL]",
    "ERROR": "[ERROR]",
    "SKIP": "[SKIP]",
    "EXPECTED FAILURE": "[EXPECTED FAILURE]",
    "UNEXPECTED PASS": "[UNEXPECTED PASS]",
}
_CHECK_LABEL = "TO CHECK YOUR OWN CODE: "
_SUITE_TITLES = {"quantum": "Quantum tests", "application": "Application tests", "backends": "Backend tests"}
_TASKS_PATH = Path(__file__).resolve().parents[1] / "docs" / "tasks.md"
_IMAGE_FOLDER = "circuit_images"
_IMAGE_SCALE = 2


@dataclass
class TestReportEntry:
    """One test result, the individual input cases shown beneath it and the circuits it ran."""

    description: str
    status: str = "PASS"
    detail: str = ""
    subtests: list[tuple[str, str, str]] = field(default_factory=list)
    circuits: list[ReportedCircuit] = field(default_factory=list)


def _method_name(test) -> str:
    return test.id().rsplit(".", 1)[-1]


def _assignment_check_tests(tasks_path: Path) -> frozenset[str]:
    """The test methods that the tracker's "Check your own code" list links to in the report."""
    try:
        tasks = tasks_path.read_text(encoding="utf-8")
    except OSError:
        return frozenset()
    _, _, checks = tasks.partition("#### Check your own code")
    # The list ends at the next heading.
    checks = checks.split("\n#", 1)[0]
    return frozenset(re.findall(r"test_results\.md#(test_\w+)", checks))


def _test_source_url(test, destination: Path) -> str | None:
    test = getattr(test, "test_case", None) or test
    method_name = _method_name(test)
    method = getattr(test, method_name, None)
    if method is None:
        return None

    try:
        method = unwrap(method)
        source_file = getsourcefile(method)
        if source_file is None:
            return None
        _, line = getsourcelines(method)
        relative_path = Path(relpath(source_file, start=destination.parent)).as_posix()
    except (OSError, TypeError, ValueError):
        return None

    return f"{quote(relative_path)}#L{line}"


def _test_anchor(test) -> str:
    """Name the entry after its test method, so other documents can link to test_results.md#test_name."""
    return f'<a id="{_method_name(test)}"></a>'


def _link_label(label: str, url: str | None) -> str:
    return f"[{label}]({url})" if url else label


def _group_title(group: str) -> str:
    return group.removeprefix("test_").replace("_", " ").strip().capitalize()


def _print_qt_message(mode, context, message: str) -> None:
    """Print Qt's warnings except the offscreen platform's notes that it cannot raise windows or pass size hints."""
    if not message.startswith("This plugin does not support"):
        print(message, file=sys.stderr)


def _start_offscreen_qt() -> None:
    """Start Qt without windows for the GUI tests and the circuit images.

    Qt's offscreen platform finds no fonts on Windows, so it reads the system fonts and uses Segoe UI as the app does.
    """
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    qInstallMessageHandler(_print_qt_message)
    on_windows = sys.platform == "win32"
    if on_windows:
        windows_folder = Path(os.environ.get("WINDIR", "C:/Windows"))
        os.environ.setdefault("QT_QPA_FONTDIR", str(windows_folder / "Fonts"))
    application = QApplication.instance() or QApplication([])
    if on_windows:
        application.setFont(QFont("Segoe UI", 9))


def _clear_circuit_images(folder: Path) -> None:
    folder.mkdir(exist_ok=True)
    for image in folder.glob("*.png"):
        image.unlink()


def _circuit_details(test_name: str, circuits: list[ReportedCircuit], folder: Path) -> str:
    """Save each circuit as an image and return a collapsed block that shows them, and any compared results, under the test."""
    items = []
    for number, reported in enumerate(circuits, start=1):
        image = circuit_image(reported.circuit, _IMAGE_SCALE)
        path = folder / f"{test_name}_{number}.png"
        if not image.save(str(path)):
            raise OSError(f"Could not save {path}")
        width = image.width() // _IMAGE_SCALE
        item = f'<img src="{_IMAGE_FOLDER}/{path.name}" width="{width}" alt="Circuit">'
        if reported.expected is not None:
            item += f"<br>Expected: <code>{escape(reported.expected)}</code>"
        if reported.received is not None:
            item += f"<br>Received: <code>{escape(reported.received)}</code>"
        items.append(item)
    summary = "Circuit" if len(circuits) == 1 else "Circuits"
    separator = "<br>"
    if any(reported.expected is not None for reported in circuits):
        summary += ", expected vs received"
        separator = "<br><br>"
    return f"<details><summary>{summary}</summary>{separator.join(items)}</details>"


class ChecklistResult(unittest.TextTestResult):
    """Collect checklist entries for the terminal and Markdown report."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._report_groups: dict[tuple[str, str], dict[unittest.TestCase, TestReportEntry]] = {}
        self._console_section = None
        self.check_tests: frozenset[str] = frozenset()

    def _check_label(self, test) -> str:
        return _CHECK_LABEL if _method_name(test) in self.check_tests else ""

    def _report(self, test, marker, status, detail=""):
        entry = self._report_entry(test)
        entry.status = status
        entry.detail = detail
        self._write_console(test, marker, status, detail)

    def _report_entry(self, test) -> TestReportEntry:
        module = type(test).__module__
        package, _, topic = module.partition(".")
        if package in _SUITE_TITLES:
            section = _SUITE_TITLES[package]
            title = _group_title(topic.rsplit(".", 1)[-1])
        else:
            section = "Test runner"
            title = _group_title(module.rsplit(".", 1)[-1])
        group = (section, title)
        if group not in self._report_groups:
            if self._report_groups:
                self.stream.writeln()
            if section != self._console_section:
                self.stream.writeln(section)
                self.stream.writeln()
                self._console_section = section
            self.stream.writeln(title)
            self._report_groups[group] = {}
        entries = self._report_groups[group]
        if test not in entries:
            entries[test] = TestReportEntry(test.shortDescription() or str(test))
        return entries[test]

    def _record_subtest(self, test, subtest, status, detail=""):
        entry = self._report_entry(test)
        label = str(subtest).removeprefix(f"{test} ")
        entry.subtests.append((status, label, detail))
        if status in ("FAIL", "ERROR"):
            entry.status = status
            entry.detail = " (subtest failed)"
        elif status == "SKIP" and entry.status == "PASS":
            entry.status = status
            entry.detail = " (subtest skipped)"

    def _write_console(self, test, marker, status, detail):
        description = test.shortDescription() or str(test)
        try:
            self.stream.writeln(f"{marker} {self._check_label(test)}{description}{detail}")
        except UnicodeEncodeError:
            encoding = self.stream.encoding
            text = f"{self._check_label(test)}{description}{detail}".encode(encoding, errors="backslashreplace")
            self.stream.writeln(f"[{status}] {text.decode(encoding)}")

    def addSuccess(self, test):
        super().addSuccess(test)
        self._report(test, "+", "PASS")

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self._report(test, "X", "FAIL")

    def addError(self, test, err):
        super().addError(test, err)
        self._report(test, "X", "ERROR", " (error)")

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        detail = f" (skipped: {reason})"
        parent = getattr(test, "test_case", None)
        if parent is None:
            self._report(test, "-", "SKIP", detail)
        else:
            self._record_subtest(parent, test, "SKIP", detail)
            self._write_console(test, "-", "SKIP", detail)

    def addExpectedFailure(self, test, err):
        super().addExpectedFailure(test, err)
        self._report(test, "-", "EXPECTED FAILURE", " (expected failure)")

    def addUnexpectedSuccess(self, test):
        super().addUnexpectedSuccess(test)
        self._report(test, "X", "UNEXPECTED PASS", " (unexpected pass)")

    def stopTest(self, test):
        super().stopTest(test)
        circuits = getattr(test, "report_circuits", [])
        if circuits:
            self._report_entry(test).circuits = circuits

    def addSubTest(self, test, subtest, err):
        super().addSubTest(test, subtest, err)
        if err is None:
            self._record_subtest(test, subtest, "PASS")
        else:
            status = "FAIL" if issubclass(err[0], test.failureException) else "ERROR"
            self._record_subtest(test, subtest, status)
            self._write_console(test, "X", status, " (subtest failed)")

    def outcome_summary(self) -> str:
        counts = Counter(entry.status for group in self._report_groups.values() for entry in group.values())
        failed = counts["FAIL"] + counts["ERROR"] + counts["UNEXPECTED PASS"]
        summary = f"{counts['PASS']} passed, {failed} failed"
        if counts["SKIP"]:
            summary += f", {counts['SKIP']} skipped"
        if counts["EXPECTED FAILURE"]:
            summary += f", {counts['EXPECTED FAILURE']} expected failures"
        return summary

    def write_markdown(self, destination: Path) -> None:
        outcome = "Passed" if self.wasSuccessful() else "Failed"
        count = f"{self.testsRun} {'test' if self.testsRun == 1 else 'tests'}"
        lines = ["# Test results", "", f"**{outcome}** - {count} run", "", self.outcome_summary()]
        image_folder = destination.parent / _IMAGE_FOLDER
        _clear_circuit_images(image_folder)
        previous_section = None
        for (section, title), entries in self._report_groups.items():
            if section != previous_section:
                lines.extend(("", f"## {section}"))
                previous_section = section
            lines.extend(("", f"### {title}", ""))
            for test, entry in entries.items():
                source = _test_source_url(test, destination)
                label = _link_label(entry.description, source)
                icon = _REPORT_ICONS[entry.status]
                line = f"- {_test_anchor(test)}{icon} {self._check_label(test)}**{label}**{entry.detail}"
                if entry.circuits:
                    # On a line of its own, the HTML block would run on into the next entries until a blank line.
                    line += " " + _circuit_details(_method_name(test), entry.circuits, image_folder)
                lines.append(line)
                for status, description, detail in entry.subtests:
                    subtest_label = _link_label(f"`{description}`", source)
                    lines.append(f"  - {_REPORT_ICONS[status]} {subtest_label}{detail}")


        failures = [*self.failures, *self.errors]
        if failures:
            lines.extend(("", "## Failure details"))
        for test, traceback in failures:
            label = _link_label(str(test), _test_source_url(test, destination))
            lines.extend(("", f"### {label}", "", indent(traceback.rstrip(), "    ")))

        destination.write_text("\n".join(lines) + "\n", encoding="utf-8")


class ChecklistRunner(unittest.TextTestRunner):
    """Print each test's short description and collect the results for the report."""

    resultclass = ChecklistResult

    def __init__(self, *, stream=None, check_tests: frozenset[str] = frozenset()):
        super().__init__(stream=stream, verbosity=0)
        self.check_tests = check_tests

    def _makeResult(self) -> ChecklistResult:
        result = super()._makeResult()
        result.check_tests = self.check_tests
        return result


def _first_test(suite: unittest.TestSuite) -> unittest.TestCase | None:
    """Find a module suite's first test. A base class such as CircuitTestCase adds an empty suite to the modules that import it."""
    for item in suite:
        test = _first_test(item) if isinstance(item, unittest.TestSuite) else item
        if test is not None:
            return test
    return None


def _checklist_order(suite: unittest.TestSuite) -> tuple[int, int]:
    first_topics = ("test_gate_properties", "test_gates", "test_circuit_equivalences", "test_circuit_results")
    package, _, topic = type(_first_test(suite)).__module__.partition(".")
    priority = first_topics.index(topic) if topic in first_topics else len(first_topics)
    suites = list(_SUITE_TITLES)
    suite_rank = suites.index(package) if package in suites else len(suites)
    return suite_rank, priority


def main() -> int:
    _start_offscreen_qt()
    test_directory = Path(__file__).resolve().parent
    discovered = unittest.defaultTestLoader.discover(str(test_directory))
    suite = unittest.TestSuite(sorted(discovered, key=_checklist_order))
    runner = ChecklistRunner(stream=sys.stdout, check_tests=_assignment_check_tests(_TASKS_PATH))
    result = runner.run(suite)
    print(result.outcome_summary())
    report_path = test_directory / "test_results.md"
    result.write_markdown(report_path)
    print(f"Markdown report saved to {report_path}")
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
