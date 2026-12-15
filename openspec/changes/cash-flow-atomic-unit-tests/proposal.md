# Proposal

## Why

Exercise 1 introduces schema evolution (`FinancialPlan.base_currency`, `CashFlowEntry.reconciled_at`) and an atomic, concurrency-safe, idempotent domain service for recording `CashFlowEntry` items and updating `Account.current_balance`. Creating a dedicated unit test suite up front (TDD red-phase) establishes executable acceptance criteria before any production code in `src/core/` is refactored or implemented.

## What Changes

- Add a Django unit test package under `src/core/tests/` (executable via `python src/manage.py test`) covering:
  - Schema and migration safety tests for `FinancialPlan.base_currency` and `CashFlowEntry.reconciled_at` with existing rows.
  - Domain service unit tests targeting `core.services.record_cash_flow_entries` for single- and multi-entry atomic balance updates and rollback on mid-operation failure.
  - Concurrency tests verifying no lost updates when multiple threads/requests update the same `Account` balance concurrently.
  - Idempotency tests verifying duplicate `external_id` submissions act as an idempotent no-op (returning/preserving the existing `CashFlowEntry` without double-counting `Account.current_balance` or raising unhandled `IntegrityError` / 500 errors).
- **Strict scope boundary**: No production source files in `src/core/models/`, `src/core/migrations/`, `src/core/services/`, `src/core/settings.py`, or `src/core/urls.py` are created or modified by this change.

## Capabilities

### New Capabilities
- `schema-migration-safety-tests`: Unit and migration-state tests verifying `FinancialPlan.base_currency` and `CashFlowEntry.reconciled_at` field definitions, safe defaults/nullability on populated rows, backfill expectations, and forward/reverse migration safety.
- `cash-flow-ledger-tests`: Unit and `TransactionTestCase` concurrency tests verifying the `core.services.record_cash_flow_entries` contract for atomic batch persistence, rollback on exception, race-free `Account.current_balance` updates, and idempotent no-op handling for duplicate `external_id` values.

### Modified Capabilities
<!-- None: openspec/specs/ has no existing capabilities. -->

## Impact

- **Added files (on apply)**: New test modules inside `src/core/tests/` only (`__init__.py`, migration/schema test module, and cash-flow service/concurrency/idempotency test modules).
- **Unchanged code**: All main application code in `src/core/` remains untouched; service-layer tests are expected to fail (red phase) until the domain service and migration/model refinements are implemented in a follow-up change.
- **Dependencies**: Uses Django's built-in `django.test.TestCase`, `django.test.TransactionTestCase`, and `django.db.migrations.executor.MigrationExecutor` (no new packages required in `requirements.txt`).
