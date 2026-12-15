from django.db import models
from core.models.financial_plan import FinancialPlan


class AccountType(models.TextChoices):
    CHECKING = "checking",
    SAVINGS = "savings",
    BROKERAGE = "brokerage",
    DEBT = "debt"


class Account(models.Model):
    name = models.CharField()
    account_type = models.CharField(choices=AccountType.choices,
                                    default=AccountType.CHECKING)
    current_balance = models.FloatField()
    currency = models.CharField(max_length=3)
    last_synced_at = models.DateField()

    financial_plan = models.ForeignKey(FinancialPlan,
                                       on_delete=models.CASCADE,
                                       related_name="accounts",
                                       null=True)
