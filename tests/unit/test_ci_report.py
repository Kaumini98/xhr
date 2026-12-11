from pathlib import Path

from tools.ci_report import (
    build_report,
    parse_test_id,
    read_coverage,
    read_junit,
    skipped_tests,
)

JUNIT = """<?xml version="1.0" encoding="utf-8"?>
<testsuites><testsuite name="pytest" tests="4">
  <testcase classname="tests.unit.test_a" name="test_T0_1_health_returns_ok" time="0.010"/>
  <testcase classname="tests.unit.test_b" name="test_P0_U1_valid_signature_accepted" time="0.020">
    <failure message="assert False">boom</failure>
  </testcase>
  <testcase classname="tests.access.test_c" name="test_P0_A1_other_employee_blocked" time="0.030"/>
  <testcase classname="tests.unit.test_d" name="test_without_an_id" time="0.001">
    <skipped message="later"/>
  </testcase>
</testsuite></testsuites>
"""

COVERAGE = '<?xml version="1.0" ?><coverage line-rate="0.875"></coverage>'


def test_T0_6_parse_test_id_from_function_name() -> None:
    assert parse_test_id("test_T0_6_something") == ("T0.6", "Task check")
    assert parse_test_id("test_P0_U1_valid_signature") == ("P0-U1", "Unit")
    assert parse_test_id("test_P4_UAT1_leave[case-2]") == ("P4-UAT1", "User acceptance")
    assert parse_test_id("test_plain_name") == ("no ID", "-")


def test_T0_6_report_lists_test_ids_and_coverage(tmp_path: Path) -> None:
    junit = tmp_path / "junit.xml"
    coverage = tmp_path / "coverage.xml"
    junit.write_text(JUNIT, encoding="utf-8")
    coverage.write_text(COVERAGE, encoding="utf-8")

    report = build_report("0", read_junit(junit), read_coverage(coverage))

    assert "# Phase 0 test report" in report
    assert "| 4 | 2 | 1 | 1 | 87.5% |" in report
    assert "| T0.1 | Task check | Pass | 0.01s |" in report
    assert "| P0-U1 | Unit | Fail | 0.02s |" in report
    assert "no ID (`test_without_an_id`) | - | Skipped" in report
    assert "Access, privacy and security tests: 1 run, 0 failed." in report


def test_T0_6_skipped_tests_are_reported_so_ci_fails(tmp_path: Path) -> None:
    junit = tmp_path / "junit.xml"
    junit.write_text(JUNIT, encoding="utf-8")

    assert skipped_tests(read_junit(junit)) == ["test_without_an_id"]
