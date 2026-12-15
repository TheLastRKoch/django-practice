from django.db import models
from core.models.account import Account
"""

"""


class CashFlowEntry(models.Model):
    amount = models.FloatField()
    category = models.CharField()
    occurred_on = models.DateField()
    external_id = models.CharField(blank=True)
    is_reconciled = models.BooleanField(default=False)

    account = models.ForeignKey(Account,
                                on_delete=models.CASCADE,
                                related_name="cash_flow_entries",
                                null=True)
