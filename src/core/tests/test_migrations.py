import datetime

from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase

from core.models import FinancialPlan


class SchemaMigrationSafetyTests(TransactionTestCase):
    """Verify existing-row-safe schema evolution for FinancialPlan and CashFlowEntry."""

    migrate_from = [("core", "0007_financialplan_user")]

    def _get_latest_targets(self):
        executor = MigrationExecutor(connection)
        return executor.loader.graph.leaf_nodes("core")

    def _migrate_to(self, targets):
        executor = MigrationExecutor(connection)
        executor.migrate(targets)
        return executor

    def test_forward_migration_preserves_existing_financial_plans_and_cash_flow_entries(self):
        latest_targets = self._get_latest_targets()
        self.addCleanup(self._migrate_to, latest_targets)

        executor = self._migrate_to(self.migrate_from)
        old_apps = executor.loader.project_state(self.migrate_from).apps

        OldFinancialPlan = old_apps.get_model("core", "FinancialPlan")
        OldAccount = old_apps.get_model("core", "Account")
        OldCashFlowEntry = old_apps.get_model("core", "CashFlowEntry")

        plan_one = OldFinancialPlan.objects.create(
            title="Legacy Retirement Plan",
            montly_contribution_target=500.0,
            status="active",
        )
        plan_two = OldFinancialPlan.objects.create(
            title="Legacy Emergency Fund",
            montly_contribution_target=250.0,
            status="draft",
        )
        account = OldAccount.objects.create(
            name="Primary Checking",
            account_type="checking",
            current_balance=1000.0,
            currency="USD",
            last_synced_at=datetime.date(2026, 1, 15),
            financial_plan_id=plan_one.id,
        )
        unreconciled_entry = OldCashFlowEntry.objects.create(
            amount=150.0,
            category="salary",
            occurred_on=datetime.date(2026, 1, 10),
            external_id="1001",
            is_reconciled=False,
            account_id=account.id,
        )
        reconciled_entry = OldCashFlowEntry.objects.create(
            amount=-45.5,
            category="groceries",
            occurred_on=datetime.date(2026, 1, 12),
            external_id="1002",
            is_reconciled=True,
            account_id=account.id,
        )

        # Migrate forward to the latest migration with pre-existing rows present.
        forward_executor = self._migrate_to(latest_targets)
        new_apps = forward_executor.loader.project_state(latest_targets).apps

        NewFinancialPlan = new_apps.get_model("core", "FinancialPlan")
        NewCashFlowEntry = new_apps.get_model("core", "CashFlowEntry")

        migrated_plan_one = NewFinancialPlan.objects.get(pk=plan_one.id)
        migrated_plan_two = NewFinancialPlan.objects.get(pk=plan_two.id)
        self.assertEqual(migrated_plan_one.title, "Legacy Retirement Plan")
        self.assertEqual(migrated_plan_two.title, "Legacy Emergency Fund")
        self.assertIn(migrated_plan_one.base_currency, (None, "", "USD"))
        self.assertIn(migrated_plan_two.base_currency, (None, "", "USD"))

        migrated_unreconciled = NewCashFlowEntry.objects.get(pk=unreconciled_entry.id)
        migrated_reconciled = NewCashFlowEntry.objects.get(pk=reconciled_entry.id)
        self.assertEqual(migrated_unreconciled.amount, 150.0)
        self.assertFalse(migrated_unreconciled.is_reconciled)
        self.assertIsNone(migrated_unreconciled.reconciled_at)

        self.assertEqual(migrated_reconciled.amount, -45.5)
        self.assertTrue(migrated_reconciled.is_reconciled)
        self.assertIsNone(migrated_reconciled.reconciled_at)

    def test_financial_plan_base_currency_field_metadata(self):
        base_currency_field = FinancialPlan._meta.get_field("base_currency")
        self.assertEqual(base_currency_field.max_length, 3)
        self.assertTrue(
            base_currency_field.null or base_currency_field.has_default(),
            "base_currency must be nullable or define a default for non-breaking migrations",
        )
