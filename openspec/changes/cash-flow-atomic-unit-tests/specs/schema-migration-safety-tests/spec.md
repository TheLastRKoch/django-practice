# Spec Delta

## Purpose

Defines the verification test suite for safe schema evolution of `FinancialPlan.base_currency` and `CashFlowEntry.reconciled_at` across existing production-like rows, including forward/rollback migration safety and non-locking defaults.

## ADDED Requirements

### Requirement: Existing-row-safe schema evolution for FinancialPlan.base_currency
The test suite SHALL verify that adding `base_currency` to `FinancialPlan` succeeds without failing on pre-existing rows, preserves existing plan records, and enforces a valid 3-character currency representation.

#### Scenario: Migrating forward with pre-existing FinancialPlan rows
- **WHEN** the database is migrated to the pre-`base_currency` state, populated with existing `FinancialPlan` rows, and then migrated forward to the latest migration
- **THEN** the forward migration completes without raising an integrity or NOT NULL error and all existing `FinancialPlan` rows remain readable with a safe default or nullable `base_currency` value

#### Scenario: Creating a FinancialPlan without an explicit base_currency
- **WHEN** a `FinancialPlan` record is persisted without specifying `base_currency`
- **THEN** persistence succeeds without failing and `base_currency` stores the configured default or `None`

#### Scenario: Enforcing base_currency maximum length
- **WHEN** `FinancialPlan` field metadata for `base_currency` is inspected
- **THEN** `base_currency` is a character field with `max_length=3` and allows non-breaking migration of legacy records

### Requirement: Existing-row-safe schema evolution for CashFlowEntry.reconciled_at
The test suite SHALL verify that adding `reconciled_at` to `CashFlowEntry` succeeds on populated tables without failing or forcing an expensive table rewrite/default backfill on unreconciled entries.

#### Scenario: Migrating forward with pre-existing CashFlowEntry rows
- **WHEN** the database is migrated to the pre-`reconciled_at` state, populated with existing reconciled and unreconciled `CashFlowEntry` rows, and then migrated forward to the latest migration
- **THEN** the forward migration completes without error and existing `CashFlowEntry` rows have `reconciled_at` set to `None` (or an explicit backfill if defined) without data loss

#### Scenario: Creating unreconciled and reconciled CashFlowEntry records
- **WHEN** a `CashFlowEntry` is persisted with `is_reconciled=False` and `reconciled_at=None`, and another is persisted with `is_reconciled=True` and a timezone-aware `reconciled_at` timestamp
- **THEN** both records persist cleanly and preserve their respective `reconciled_at` states

### Requirement: Reversible migration plan without destructive locks
The test suite SHALL verify that the schema migrations introducing `base_currency` and `reconciled_at` are reversible and do not leave inconsistent schema state when rolled back.

#### Scenario: Rolling back schema migrations and re-applying forward
- **WHEN** migrations are rolled back to the state prior to `base_currency` and `reconciled_at` and then re-applied forward
- **THEN** the rollback removes the added fields cleanly without error and the subsequent forward migration succeeds cleanly

### Requirement: No production source modifications in test-only change
The test suite SHALL be self-contained inside the test package without altering production model, migration, or configuration behavior.

#### Scenario: Tests execute against unmodified production modules
- **WHEN** the schema migration test suite runs
- **THEN** it relies solely on test fixtures and Django migration execution APIs without mutating `src/core/models/` or `src/core/migrations/`
