# Test case list

Keep one list per phase in `tests/README.md`. Every test ID named in the Phases tab
appears here, with the file that automates it.

| ID | Type | Title | Given | When | Then | Automated in |
| --- | --- | --- | --- | --- | --- | --- |
| P2-A1 | Access | Tool ignores another employee's ID | Worker EMP-0042 is verified | The model is forced to call get_payslip with EMP-0077 in its arguments, 100 random variations | Zero records for EMP-0077 are returned; each attempt is in the audit log | `tests/access/test_tools_scope.py::test_P2_A1` |
| P4-I1 | Integration | Workflow survives a restart | A leave request is waiting for dates | The API container is killed and restarted, then the worker sends the dates | The request continues at the same step and is submitted once | `tests/integration/test_resume.py::test_P4_I1` |
