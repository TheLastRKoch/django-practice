# Backend Engineering Practice Lab: Financial Planning Platform

**Target Stack:** Python, Django, Django REST Framework (DRF), SQL (PostgreSQL), Celery  
**Scenario:** You are maintaining and extending the backend of a financial planning platform that helps users track accounts, project cash flow, and generate recurring financial reports. The codebase mixes established modules with newer features and handles sensitive financial records where accuracy, idempotency, and query performance are critical.

---

## Lab Overview & Core Objectives

By completing this lab, you will practice:
1. **Django ORM, Transactions & Migrations:** Modeling financial entities safely, executing atomic balance updates, and writing zero-downtime or reversible schema migrations.
2. **SQL & Query Performance:** Eliminating N+1 query patterns, designing composite indexes, and inspecting execution plans (`EXPLAIN ANALYZE`).
3. **DRF API Design:** Building clean, validated, permission-guarded REST endpoints for asynchronous workflows and financial projections.
4. **Celery Tasks:** Designing idempotent, retriable background tasks with proper serialization, timeouts, error handling, and task status tracking.
5. **Legacy Refactoring & AI-Assisted Workflows:** Safely extending legacy-style service/view code and using AI coding tools (such as Cursor or Claude Code) to audit edge cases, generate tests, and review SQL/task safety.

---

## Domain Model (Reference Schema)

Assume a Django application named `planning` with the following conceptual models:

* **`FinancialPlan`**: Belongs to a `User`; holds `title`, `target_retirement_age`, `monthly_contribution_target`, `status` (`draft`, `active`, `archived`), and timestamps.
* **`Account`**: Belongs to a `FinancialPlan`; holds `name`, `account_type` (`checking`, `savings`, `brokerage`, `debt`), `current_balance` (decimal), `currency` (ISO 3-letter code), and `last_synced_at`.
* **`CashFlowEntry`**: Belongs to an `Account`; holds `amount` (positive for inflow, negative for outflow), `category`, `occurred_on` (date), `external_id` (nullable unique string for deduplication), and `is_reconciled` (boolean).
* **`ProjectionReport`**: Belongs to a `FinancialPlan`; tracks async report generation with `status` (`pending`, `processing`, `completed`, `failed`), `celery_task_id`, `horizon_years`, `result_payload` (JSON), `error_message`, and completion timestamp.

---

## Exercise 1: Atomic Transactions & Safe Schema Evolution

### Business Requirement
When a user records a transfer or batch of cash-flow entries against an account, account balances must stay consistent with ledger entries even if a downstream validation step fails mid-request. Additionally, product wants to support multi-currency plans without breaking existing single-currency records.

### Tasks
1. Design a schema change adding a `base_currency` field to `FinancialPlan` and a `reconciled_at` timestamp to `CashFlowEntry`. Account for existing production rows so migrations do not fail or lock tables unnecessarily.
2. Implement a domain service function that records one or more `CashFlowEntry` items and updates `Account.current_balance` inside a database transaction.
3. Handle race conditions when two concurrent requests modify the same `Account` balance simultaneously.
4. Ensure duplicate `external_id` submissions do not double-count balances or raise unhandled `500` errors.

### Acceptance Criteria
* Partial writes never persist if an exception occurs mid-operation.
* Concurrent balance updates do not suffer from lost updates.
* Duplicate `external_id` payloads behave predictably (e.g., return existing record or conflict response cleanly).
* Migration plan covers default values, backfilling, and rollback safety.

---

## Exercise 2: SQL Optimization, Indexing & Legacy Code Audit

### Business Requirement
The dashboard endpoint that loads a user's active financial plans, accounts, and recent cash-flow totals has become slow as users accumulate years of transaction history. A legacy helper function computes totals inside nested Python loops.

### Tasks
1. Audit a legacy query/service pattern that fetches plans, accounts, and cash-flow entries and computes category summaries in Python. Identify N+1 queries and unnecessary memory usage.
2. Refactor the query using appropriate Django ORM techniques (`select_related`, `prefetch_related` with `Prefetch`, `annotate`, `Sum`, `Q`, or `Subquery`/`OuterRef` as appropriate).
3. Propose SQL indexes for `Account` and `CashFlowEntry` tailored to filtering by plan/account, date ranges, and reconciliation state.
4. Write down the exact `EXPLAIN` / `EXPLAIN (ANALYZE, BUFFERS)` checks you would run to verify index usage and confirm sequential scans were replaced where expected.

### Acceptance Criteria
* Query count per dashboard request is reduced to a small, predictable number regardless of entry count.
* Aggregations are pushed to the database rather than summed in Python loops.
* Index choices include justification for column order and trade-offs on write performance.

---

## Exercise 3: Celery Tasks for Financial Projections & Statement Sync

### Business Requirement
Generating a multi-year wealth projection report and syncing external account transactions can take several seconds and call external market/rate services. These operations must run asynchronously via Celery without blocking API threads.

### Tasks
1. Create a Celery task (`generate_projection_report`) that takes a `ProjectionReport` ID, computes a multi-year projection across all linked `Account` records, updates `status` through `processing` -> `completed` (or `failed`), and stores `result_payload`.
2. Configure retry behavior for transient errors (e.g., network timeouts or temporary rate limits) using exponential backoff and jitter, while failing fast on permanent domain/validation errors.
3. Make the task **idempotent** so re-running or redelivering the same task does not corrupt `result_payload` or duplicate side effects.
4. Set explicit task time limits (`soft_time_limit` and `time_limit`) and handle `SoftTimeLimitExceeded` cleanly so reports do not remain stuck in `processing`.
5. Pass only JSON-serializable primitives (such as primary keys) rather than ORM model instances or complex objects.

### Acceptance Criteria
* Task transitions `ProjectionReport.status` reliably and records failure reasons when retries are exhausted.
* Re-executing the task with the same report ID produces consistent output without side-effect drift.
* Timeouts leave the database record in a clean terminal/recoverable state rather than orphaned `processing`.
* Unit/integration tests cover success, transient retry, permanent failure, and idempotency.

---

## Exercise 4: DRF Endpoints for Async Jobs & Read Models

### Business Requirement
Frontend and mobile clients need REST endpoints to trigger a projection report, poll its status/result, and fetch paginated cash-flow entries with filtering.

### Tasks
1. Build DRF views/viewsets and serializers for:
   * `POST /api/plans/{plan_id}/projections/` — creates a `ProjectionReport` (`pending`), enqueues the Celery task after transaction commit (`transaction.on_commit`), and returns `202 Accepted` with job metadata and `celery_task_id`.
   * `GET /api/plans/{plan_id}/projections/{report_id}/` — returns current status, timestamps, and result payload once completed.
   * `GET /api/accounts/{account_id}/entries/` — returns paginated, filterable cash-flow entries (`date_from`, `date_to`, `category`, `is_reconciled`).
2. Enforce object-level authorization so users can only access or trigger actions on plans and accounts they own.
3. Validate input payloads cleanly (e.g., `horizon_years` bounds, valid date ranges, non-zero amounts) and return structured `400`/`403`/`404` responses.

### Acceptance Criteria
* Celery task is dispatched only after the database transaction commits (preventing worker race conditions where the task runs before the row exists).
* Cross-user access attempts are rejected with proper HTTP status codes.
* Pagination, filtering, and serializer field exposure (no leaked internal/sensitive fields) are verified.

---

## Exercise 5: Production Troubleshooting & AI-Assisted Workflow

### Business Requirement
On-call alerts report intermittent `MaxRetriesExceededError` spikes on Celery workers during peak hours and occasional `409`/lock contention spikes during batch imports. You will also use an AI coding assistant (such as Cursor or Claude Code) as part of your development and code-review loop.

### Tasks
1. **Incident Triage Playbook:** Outline a step-by-step investigation across Django application logs, Celery worker/broker metrics, and relational database lock/connection/query metrics.
2. **AI Coding Tool Workflow:**
   * Draft a focused prompt for an AI coding tool to audit your cash-flow service and Celery task for edge cases (timezone handling, `Decimal` vs. `float` rounding, `on_commit` ordering, and partial failure states).
   * Review the AI's output critically: list at least three potential hallucinations, over-engineered abstractions, or subtle bugs you must verify manually before merging.

### Acceptance Criteria
* Troubleshooting steps map specific symptoms (stuck tasks, DB locks, high latency, memory bloat) to concrete checks and mitigations.
* AI prompt is specific, grounded in constraints, and avoids asking the tool to blindly rewrite unrelated modules.
* Manual verification checklist highlights financial precision (`Decimal`), concurrency, and security checks.

---

## Self-Assessment Checklist

Before wrapping up the lab, verify that you can explain and defend:
* Why `transaction.on_commit` matters when enqueuing Celery tasks from a view or service.
* When to use `select_for_update()` vs. atomic SQL expressions (`F()`) vs. unique constraints.
* How `prefetch_related` with `Prefetch` differs from `select_related` and how both affect SQL queries.
* Why passing model instances or `float` values into Celery tasks causes subtle production bugs.
* How to roll back a bad migration or bad task deployment safely in production.
