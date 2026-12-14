# Test Baseline (Phase 1, executed 2026-12-15)

Environment note: the shipped `backend/.venv` was non-functional on this
machine (hardcoded paths from the machine where it was created). A fresh venv
was created (`python3 -m venv --without-pip` + get-pip bootstrap; system lacks
`python3-venv`/sudo) and deps installed from `pyproject.toml` (`pip install -e ".[dev]"`).

| Check | Command | Result |
|---|---|---|
| Backend tests | `.venv/bin/python -m pytest` | **277 passed**, 1 warning (Starlette httpx deprecation), 32 s |
| Lint | `.venv/bin/python -m ruff check .` | All checks passed |
| Format | `.venv/bin/python -m ruff format --check .` | 91 files already formatted |
| Types | `.venv/bin/python -m mypy app tests` | Success, 90 source files |
| Dataset validation | existing `validation/validation_report.json` + independent Phase 1 audit script | 0 errors, 5 documented warnings |
| Browser tests (`client-testing/tests/browser_test.py`) | not re-run in Phase 1 (needs live server + Playwright/Chrome); HTML clients unchanged by later phases except additive API changes | — |

All later phases must keep these green (mock-mode suite) and add:
Phase 2 regression tests (quarantine stripping, settings propagation, search cap),
Phase 4/5 PostgreSQL integration tests (migrations, import idempotency,
persistence across restart, provider parity, journey planner, trips/tickets),
Phase 6 Flutter widget/unit tests + `flutter analyze`.
