# Spec Delta

## Purpose

Defines the unit and concurrency test suite verifying atomic multi-entry cash-flow recording, balance consistency, race-condition protection, and idempotent duplicate `external_id` handling for `Account` and `CashFlowEntry`.

## ADDED Requirements

### Requirement: Atomic batch recording of CashFlowEntry items and balance update
The test suite SHALL verify that recording one or more `CashFlowEntry` items against an `Account` executes inside an atomic database transaction so that entries and the updated `Account.current_balance` commit together or roll back completely.

#### Scenario: Recording a single inflow entry updates account balance
- **WHEN** the cash-flow recording service is called with a single positive `CashFlowEntry` payload for an `Account` with an initial balance
- **THEN** one `CashFlowEntry` row is persisted linked to that `Account` and `Account.current_balance` equals the initial balance plus the entry amount

#### Scenario: Recording a batch of mixed inflow and outflow entries
- **WHEN** the cash-flow recording service is called with multiple `CashFlowEntry` payloads (positive inflows and negative outflows) for an `Account`
- **THEN** all `CashFlowEntry` rows are persisted and `Account.current_balance` equals the initial balance plus the exact net sum of all entry amounts

#### Scenario: Mid-batch failure rolls back all partial writes
- **WHEN** a batch contains a valid `CashFlowEntry` followed by an invalid payload or a downstream validation/persistence exception after the first row is written
- **THEN** the transaction rolls back completely so zero new `CashFlowEntry` rows from the batch exist in the database and `Account.current_balance` remains unchanged at its pre-operation value

### Requirement: Concurrency safety against lost balance updates
The test suite SHALL verify that concurrent balance modifications targeting the same `Account` do not suffer from lost updates.

#### Scenario: Two concurrent workers record entries against the same Account
- **WHEN** two concurrent threads/workers simultaneously invoke the cash-flow recording service for the same `Account` with distinct `external_id` values and amounts `A` and `B`
- **THEN** both entries are persisted and the final `Account.current_balance` equals `initial_balance + A + B`, never `initial_balance + A` or `initial_balance + B`

#### Scenario: Multiple concurrent workers under contention
- **WHEN** N concurrent workers each submit a distinct `CashFlowEntry` for the same `Account`
- **THEN** all N committed entries are reflected in `Account.current_balance` with zero lost updates

### Requirement: Idempotent no-op handling for duplicate external_id submissions
The test suite SHALL verify that submitting a `CashFlowEntry` with an `external_id` that already exists behaves as an idempotent no-op, never double-counting `Account.current_balance` and never raising an unhandled database integrity error.

#### Scenario: Resubmitting an existing external_id for a single entry
- **WHEN** the cash-flow recording service is called with an `external_id` that already exists in `CashFlowEntry`
- **THEN** no unhandled `IntegrityError` (500-class failure) is raised, no duplicate `CashFlowEntry` row is created, the existing `CashFlowEntry` is returned/preserved, and `Account.current_balance` is not incremented a second time

#### Scenario: Batch containing both a duplicate external_id and a new external_id
- **WHEN** a batch submission includes an entry whose `external_id` already exists alongside a new unique entry
- **THEN** the duplicate entry is skipped as an idempotent no-op (not double-counted), the new entry is recorded once, and `Account.current_balance` increases only by the new entry's amount

#### Scenario: Multiple entries with null external_id are not treated as duplicates
- **WHEN** multiple `CashFlowEntry` items are submitted with `external_id=None`
- **THEN** each entry is recorded independently and `Account.current_balance` reflects every entry's amount

### Requirement: Test-only scope preserving unmodified production code
The test suite SHALL target the planned domain service contract without creating or modifying production modules in `src/core/`.

#### Scenario: Red-phase readiness before service implementation
- **WHEN** the unit test suite is added while `src/core/` production code remains unchanged
- **THEN** the tests reside exclusively in `src/core/tests/` and assert the planned contract cleanly (failing only because the production service and refinements have not yet been implemented)
