# Tasks

## 1. Test Package Setup

- [x] 1.1 Create `src/core/tests/__init__.py` without modifying any production files in `src/core/`, and verify Django discovers the test package via `./venv/bin/python src/manage.py test core --verbosity=2`.

## 2. Schema and Migration Safety Tests

- [x] 2.1 Create `src/core/tests/test_migrations.py` with `TransactionTestCase` tests using `MigrationExecutor` to populate pre-existing `FinancialPlan` and `CashFlowEntry` rows at `0007_financialplan_user`, migrate forward to latest, and verify `FinancialPlan.base_currency` (`max_length=3`, safe nullable/default behavior) and `CashFlowEntry.reconciled_at` (preserved existing rows without `IntegrityError`), verifying via `./venv/bin/python src/manage.py test core.tests.test_migrations`.
- [ ] 2.2 Add reversibility and model-level persistence tests in `src/core/tests/test_migrations.py` covering rollback to `0007_financialplan_user` and re-migration forward, plus creating `FinancialPlan` without `base_currency` and `CashFlowEntry` with reconciled (`reconciled_at` set) and unreconciled (`reconciled_at=None`) states, verifying via `./venv/bin/python src/manage.py test core.tests.test_migrations`.

## 3. Atomic Transaction, Concurrency, and Idempotency Tests

- [ ] 3.1 Create `src/core/tests/test_cash_flow_service.py` using lazy import of `core.services.record_cash_flow_entries` inside a helper, adding `TestCase` tests for single-entry inflow, multi-entry mixed inflow/outflow batch balance updates, and full transaction rollback on mid-batch failure (verifying zero partial `CashFlowEntry` rows and unchanged `Account.current_balance`). Verify test discovery and expected TDD red-phase execution via `./venv/bin/python src/manage.py test core.tests.test_cash_flow_service`.
- [ ] 3.2 Add duplicate `external_id` idempotency tests in `src/core/tests/test_cash_flow_service.py` covering single-entry duplicate resubmission (idempotent no-op returning existing entry with no balance double-count and no unhandled `IntegrityError`), mixed batch containing duplicate and new `external_id` entries, and multiple `external_id=None` entries persisted independently. Verify via `./venv/bin/python src/manage.py test core.tests.test_cash_flow_service`.
- [ ] 3.3 Add `TransactionTestCase` multi-threaded concurrency tests in `src/core/tests/test_cash_flow_service.py` using `threading.Barrier` and per-thread `connections.close_all()` cleanup to test simultaneous `record_cash_flow_entries` calls (2-worker race and N-worker contention) against the same `Account`, asserting zero lost updates. Verify via `./venv/bin/python src/manage.py test core.tests.test_cash_flow_service`.

## 4. Boundary and Suite Verification

- [ ] 4.1 Verify via `git status` and `git diff` that no production source files in `src/core/models/`, `src/core/migrations/`, `src/core/services/`, `src/core/settings.py`, or `src/core/urls.py` were created or modified, and run `./venv/bin/python src/manage.py test core` to confirm `test_migrations` runs cleanly and `test_cash_flow_service` reports the expected TDD red-phase assertions.
