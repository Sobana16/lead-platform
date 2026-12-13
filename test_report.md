# Test Report

Run: `python -m pytest -v` on 2026-12-11 with Python 3.12.3.

```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /usr/bin/python3
cachedir: .pytest_cache
rootdir: /home/claude/lead-platform
configfile: pytest.ini
plugins: platformdirs-4.13.0, anyio-4.16.0
collecting ... collected 11 items
tests/test_api.py::test_form_validation_rejects_bad_email_and_phone PASSED [  9%]
tests/test_api.py::test_capture_classify_score_and_duplicate_detection PASSED [ 18%]
tests/test_api.py::test_score_is_explainable_and_sums PASSED             [ 27%]
tests/test_api.py::test_behavioural_rescoring_on_email_open PASSED       [ 36%]
tests/test_api.py::test_budget_parser_and_fallback_classifier PASSED     [ 45%]
tests/test_api.py::test_stage_change_updates_crm PASSED                  [ 54%]
tests/test_api.py::test_simulation_5000_visitors PASSED                  [ 63%]
tests/test_api.py::test_funnel_and_dropoff PASSED                        [ 72%]
tests/test_api.py::test_which_channels_and_campaigns PASSED              [ 81%]
tests/test_api.py::test_hot_leads_convert_better_than_cold PASSED        [ 90%]
tests/test_api.py::test_reengagement_has_basis_and_report PASSED         [100%]
```

**Result: 11 passed, 0 failed.**

Covered: form validation, duplicate detection (email and phone), source tracking, AI classification, explainable scoring, behavioural re-scoring, nurture workflow, CRM sync, 5,000-visitor simulation, funnel and drop-off, channel/campaign attribution, hot-vs-cold conversion check, re-engagement recommendations.
