from django.db import models
from core.models.account import Account
"""

"""


class CashFlowEntry(models.Model):
    occurred_on = models.DateTimeField()
    amount = models.FloatField()
    category = models.CharField(null=True, blank=True)
    external_id = models.IntegerField(null=True, blank=True, unique=True)
    reconciled_at = models.DateTimeField(null=True, blank=True)
    is_reconciled = models.BooleanField(default=False)

    account = models.ForeignKey(Account,
                                on_delete=models.CASCADE,
                                related_name="cash_flow_entries",
                                null=True)

    def __str__(self):
        return f'{self.occurred_on} - {self.category} - {self.account}'

    def save(self, *args, **kwargs):

        super().save(*args, **kwargs)

        linked_account = self.account
        linked_account.current_balance += self.amount
        linked_account.save()
