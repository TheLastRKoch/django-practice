# Design

## Context

See `proposal.md` for motivation and scope. Current state observed in `src/core/`:
- `FinancialPlan` (`src/core/models/financial_plan.py`) defines `title`, `montly_contribution_target`, `base_currency = models.CharField(max_length=3, null=True)`, `status`, and `user`. (Note: `target_retirement_age = models.IntegerField` lacks parentheses in the unmodified model and is not a migrated column.)
- `Account` (`src/core/models/account.py`) defines `name`, `account_type`, `current_balance = models.FloatField(blank=True, default=0)`, `currency` (`max_length=3`), `last_synced_at` (`DateTimeField`), and `financial_plan`.
- `CashFlowEntry` (`src/core/models/cash_flow_entry.py`) defines `occurred_on` (`DateTimeField`), `amount` (`FloatField`), `category` (`null=True, blank=True`), `external_id` (`IntegerField(null=True, blank=True, unique=True)`), `reconciled_at` (`DateTimeField(null=True, blank=True)`), `is_reconciled` (`BooleanField(default=False)`), and `account`. Its `save()` method currently mutates `linked_account.current_balance += self.amount` directly without `transaction.atomic()`, `select_for_update()`, or `F()`.
- Migrations `0008` through `0016` exist after `0007_financialplan_user`, introducing and altering `base_currency`, `reconciled_at`, and `external_id`.
- Neither `src/core/services` nor `src/core/tests` exists yet, and `src/core/settings.py` configures SQLite (`django.db.backends.sqlite3`).

## Goals / Non-Goals

**Goals:**
- Define a self-contained Django test suite under `src/core/tests/` runnable via `python src/manage.py test core`.
- Provide executable red-phase tests for:
  1. Schema and migration safety (`0007` -> latest -> `0007` -> latest) with pre-existing `FinancialPlan` and `CashFlowEntry` rows.
  2. Atomic single- and multi-entry recording via `core.services.record_cash_flow_entries`, including full rollback on mid-batch failure.
  3. Concurrent `Account.current_balance` update safety under multi-threaded contention.
  4. Idempotent no-op handling for duplicate `external_id` submissions (single and mixed batches) and non-deduplicated `external_id=None` entries.

**Non-Goals:**
- Creating or editing any production module in `src/core/` (`models/`, `migrations/`, `services/`, `settings.py`, `urls.py`).
- Installing new test runners (`pytest-django`) or switching the database backend from SQLite.
- Covering Exercise 2–5 endpoints, Celery tasks, or query-optimization exercises.

## Decisions

### 1. Test package layout and runner
- **Decision**: Place tests in `src/core/tests/__init__.py`, `src/core/tests/test_migrations.py`, and `src/core/tests/test_cash_flow_service.py` using `django.test.TestCase` and `django.test.TransactionTestCase`.
- **Rationale**: Standard Django discovery works out of the box with `python src/manage.py test core` and requires no extra dependencies.
- **Alternative considered**: Top-level `tests/` with `pytest-django`; rejected because `requirements.txt` only pins `django==6.1.4`.

### 2. Lazy import of the unimplemented domain service inside test helpers
- **Decision**: Import `record_cash_flow_entries` from `core.services` inside a test helper method rather than at module import time in `test_cash_flow_service.py`.
- **Rationale**: Because `core.services` does not exist yet while production code in `src/` is untouched, a top-level import would abort Django test discovery for the entire `core.tests` package (preventing `test_migrations.py` from executing). Lazy import allows migration tests to run normally while service tests fail cleanly in the TDD red phase.
- **Alternative considered**: Top-level import; rejected because it blocks running `test_migrations.py` during `manage.py test core`.

### 3. Standardized domain service contract under test
- **Decision**: Target `core.services.record_cash_flow_entries(account_id: int, entries: Sequence[Mapping[str, Any]]) -> list[CashFlowEntry]`, where each entry dict specifies `amount`, `occurred_on`, and optional `category`, `external_id`, `is_reconciled`, and `reconciled_at`.
- **Rationale**: Accepting `account_id` and plain mappings aligns with transactional locking (`Account.objects.select_for_update().get(pk=account_id)`) inside `transaction.atomic()`, avoids stale in-memory `Account` instances, and supports batching in a single transaction.
- **Alternative considered**: Passing an `Account` model instance; rejected because callers holding a pre-fetched `Account` invite stale-balance bugs under concurrency.

### 4. Migration testing via `MigrationExecutor`
- **Decision**: Use `TransactionTestCase` with `django.db.migrations.executor.MigrationExecutor(connection)` to migrate from `("core", "0007_financialplan_user")` to latest, populate historical rows via `executor.loader.project_state(...).apps.get_model(...)`, migrate forward to latest, assert field/row state, test migrating backward to `0007` and forward again, and restore the latest migration state.
- **Rationale**: `MigrationExecutor` tests real schema operations against historical data without modifying any files in `src/core/migrations/`.
- **Alternative considered**: Only testing current `Model.objects.create()`; rejected because it cannot catch `NOT NULL` failures or destructive changes on pre-existing rows.

### 5. Multi-threaded concurrency verification with `TransactionTestCase`
- **Decision**: Use `TransactionTestCase`, `threading.Barrier`, and `threading.Thread` workers that each call `connections.close_all()` in `finally` to simulate simultaneous requests against the same `Account`.
- **Rationale**: `TestCase` wraps each test in an outer transaction that hides cross-thread visibility and blocks true concurrent transactions; `TransactionTestCase` commits real transactions across threads.
- **Alternative considered**: Mocking `select_for_update()` on a single thread; rejected because mocks do not verify real database-level serialization or absence of lost updates.

### 6. Fixture compatibility with current unmodified models
- **Decision**: Use `montly_contribution_target` on `FinancialPlan` fixtures, `last_synced_at` (timezone-aware `datetime`) on `Account` fixtures, and integer `external_id` values (e.g. `1001`, `1002`) in `CashFlowEntry` payloads.
- **Rationale**: Matches the current unmodified field definitions in `src/core/models/` so tests fail only on missing/broken Exercise 1 behavior rather than fixture schema mismatches.

## Risks / Trade-offs

- **SQLite write-lock contention during threaded tests** → Under SQLite, concurrent writers without retry/busy-timeout can raise `OperationalError: database is locked` rather than cleanly serializing; mitigate by testing with a modest worker count (e.g. 2–4 threads), closing thread connections cleanly in `finally`, and documenting that full row-level `SELECT FOR UPDATE` lock behavior is best verified on PostgreSQL in CI.
- **Red-phase failure until implementation change** → Service tests in `test_cash_flow_service.py` will fail (`ModuleNotFoundError: No module named 'core.services'`) until a follow-up change implements `src/core/services.py` and updates `CashFlowEntry.save()`/`Account` locking; mitigate by isolating migration tests in `test_migrations.py` so they can execute independently (`manage.py test core.tests.test_migrations`).
- **Float precision on existing `FloatField` columns** → `Account.current_balance` and `CashFlowEntry.amount` currently use `FloatField`; tests should use exact binary-representable values (e.g. `100.0`, `25.5`, `-10.25`) or `assertAlmostEqual` where appropriate so unrelated float-representation noise does not mask transaction/concurrency assertions.
