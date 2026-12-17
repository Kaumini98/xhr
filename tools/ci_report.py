"""Build the phase test report (sections 1-4) from JUnit XML files and coverage XML.

JUnit XML comes from pytest (backend) and Vitest (web app); pass one or more files.

CI runs this after the tests (see .github/workflows/ci.yml). You can also run it locally:

    make test PYTEST_ARGS="--junitxml=reports/junit.xml --cov-report=xml:reports/coverage.xml"
    uv run python tools/ci_report.py --junit reports/junit.xml \
        --coverage reports/coverage.xml

The phase is the highest one in the test IDs, so the report is called "Phase 2" as soon as the
first Phase 2 test exists. Use --phase to choose it yourself.

The format follows "Phase test report" in docs/reference/Templates.pdf.
Only the Python standard library is used, so there is nothing extra to install.
"""

from __future__ import annotations

import argparse
import os
import re
import xml.etree.ElementTree as ET
from collections import Counter
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

# test_T0_1_...  -> task ID "T0.1"      test_P0_U1_... -> test ID "P0-U1"
TASK_ID = re.compile(r"^test_(T[0-9F])_(\d+)(?:_|$)")
TEST_ID = re.compile(r"^test_(P[0-9F])_([A-Z]+)(\d+)(?:_|$)")

# Letter(s) in a test ID -> the "Type" column used in Phases.pdf.
TYPES = {
    "U": "Unit",
    "I": "Integration",
    "S": "Security",
    "A": "Access",
    "P": "Privacy",
    "E": "Conversation",
    "V": "LLM eval",
    "L": "Load",
    "R": "Resilience",
    "C": "CI",
    "T": "Handover",
    "UAT": "User acceptance",
}
ACCESS_TYPES = {"Access", "Privacy", "Security"}


@dataclass
class Result:
    test_id: str
    type: str
    result: str  # Pass, Fail or Skipped
    duration: float
    name: str


def parse_test_id(name: str) -> tuple[str, str]:
    """Return (test ID, type) taken from a test function name, or ("no ID", "-")."""
    base = name.split("[", 1)[0]  # drop pytest parameters like "[case-1]"
    if match := TASK_ID.match(base):
        return f"{match[1]}.{match[2]}", "Task check"
    if match := TEST_ID.match(base):
        return f"{match[1]}-{match[2]}{match[3]}", TYPES.get(match[2], "Other")
    return "no ID", "-"


def read_junit(path: Path) -> list[Result]:
    """Read every <testcase> from a JUnit XML file (pytest or Vitest)."""
    results = []
    for case in ET.parse(path).getroot().iter("testcase"):
        if case.find("failure") is not None or case.find("error") is not None:
            outcome = "Fail"
        elif case.find("skipped") is not None:
            outcome = "Skipped"
        else:
            outcome = "Pass"
        name = case.get("name", "")
        test_id, test_type = parse_test_id(name)
        duration = float(case.get("time", "0") or 0)
        results.append(Result(test_id, test_type, outcome, duration, name))
    return sorted(results, key=lambda r: (r.test_id, r.name))


def read_all_junit(paths: list[Path]) -> list[Result]:
    """Read several JUnit files (e.g. pytest and Vitest) into one sorted list."""
    results = [r for path in paths for r in read_junit(path)]
    return sorted(results, key=lambda r: (r.test_id, r.name))


def read_coverage(path: Path) -> str:
    """Return total line coverage from a coverage.py XML file, e.g. "87.5%"."""
    if not path.exists():
        return "n/a"
    rate = float(ET.parse(path).getroot().get("line-rate", "0"))
    return f"{rate * 100:.1f}%"


def latest_phase(results: list[Result]) -> str:
    """The highest phase number in the test IDs: P1-U1 and T1.5 are both phase 1."""
    return max((r.test_id[1] for r in results if r.test_id[1:2].isdigit()), default="0")


def scan_result(results: list[Result]) -> str:
    """What the privacy tests (P1-P1) found in the logs and the audit rows."""
    scans = [r for r in results if r.type == "Privacy"]
    if not scans:
        return "not run"
    return "clean" if all(r.result == "Pass" for r in scans) else "FAILED"


def build_report(phase: str, results: list[Result], coverage: str) -> str:
    """Return the report as Markdown text."""
    commit = os.environ.get("GITHUB_SHA", "local")[:7]
    server = os.environ.get("GITHUB_SERVER_URL")
    repo = os.environ.get("GITHUB_REPOSITORY")
    run_id = os.environ.get("GITHUB_RUN_ID")
    run = f"{server}/{repo}/actions/runs/{run_id}" if server and repo and run_id else "local run"
    date = datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC")

    passed = sum(r.result == "Pass" for r in results)
    failed = sum(r.result == "Fail" for r in results)
    skipped = sum(r.result == "Skipped" for r in results)
    access = [r for r in results if r.type in ACCESS_TYPES]
    access_failed = sum(r.result == "Fail" for r in access)

    lines = [
        f"# Phase {phase} test report",
        "",
        f"Generated: {date} | Commit: {commit} | CI run: {run}",
        "",
        "## 1. Summary",
        "| Total | Passed | Failed | Skipped (must be 0) | Coverage |",
        "| --- | --- | --- | --- | --- |",
        f"| {len(results)} | {passed} | {failed} | {skipped} | {coverage} |",
        "",
        "## 2. Results by test ID",
        "| Test ID | Type | Result | Duration |",
        "| --- | --- | --- | --- |",
    ]
    id_counts = Counter(r.test_id for r in results)
    for r in results:
        # Add the function name when the ID alone does not tell rows apart.
        unique = id_counts[r.test_id] == 1 and r.test_id != "no ID"
        label = r.test_id if unique else f"{r.test_id} (`{r.name}`)"
        lines.append(f"| {label} | {r.type} | {r.result} | {r.duration:.2f}s |")
    lines += [
        "",
        "## 3. Eval results",
        "No evals in this run.",
        "",
        "## 4. Privacy and access",
        f"Access, privacy and security tests: {len(access)} run, {access_failed} failed. "
        f"Log and audit row scan: {scan_result(results)}.",
        "",
        "## 5. Failures found during the phase",
        "_Written by the developer._",
        "",
        "## 6. Manual and UAT results",
        "_Written by the developer._",
        "",
        "## 7. Sign-off",
        "_Written by the developer._",
        "",
    ]
    return "\n".join(lines)


def skipped_tests(results: list[Result]) -> list[str]:
    """Return the names of skipped tests. The template says this must be empty."""
    return [r.name for r in results if r.result == "Skipped"]


def main() -> int:
    """Write the report. Return 1 (CI fails) if any test was skipped, else 0."""
    parser = argparse.ArgumentParser(description="Build the phase test report.")
    parser.add_argument("--phase", help="Phase number; default: from the test IDs")
    parser.add_argument(
        "--junit", type=Path, nargs="+", required=True, help="JUnit XML file(s): pytest, Vitest"
    )
    parser.add_argument("--coverage", type=Path, required=True, help="coverage XML file")
    parser.add_argument("--out", type=Path, help="default: reports/phase-N-test-report.md")
    args = parser.parse_args()

    results = read_all_junit(args.junit)
    phase = args.phase or latest_phase(results)
    out = args.out or Path(f"reports/phase-{phase}-test-report.md")
    report = build_report(phase, results, read_coverage(args.coverage))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(report, encoding="utf-8")
    print(f"Wrote {out}")

    # On GitHub, tell the next step which phase it is.
    if output := os.environ.get("GITHUB_OUTPUT"):
        with open(output, "a", encoding="utf-8") as f:
            f.write(f"phase={phase}\n")

    # On GitHub, also show the report on the run's Summary page.
    if summary := os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(summary, "a", encoding="utf-8") as f:
            f.write(report)

    # The report is written first, so a skipped test is still visible in it.
    if skipped := skipped_tests(results):
        print(f"ERROR: {len(skipped)} test(s) skipped; skipped must be 0: {', '.join(skipped)}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
