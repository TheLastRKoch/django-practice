from django.conf import settings
from django.db import models


class Status(models.TextChoices):
    DRAFT = "draft"
    ACTIVE = "active"
    ARCHIVED = "achived"


class FinancialPlan(models.Model):
    title = models.CharField()
    target_retirement_age = models.IntegerField
    montly_contribution_target = models.FloatField()
    base_currency = models.CharField(max_length=3, null=True)
    status = models.CharField(choices=Status.choices, default=Status.DRAFT)

    user = models.ForeignKey(settings.AUTH_USER_MODEL,
                             on_delete=models.CASCADE,
                             related_name="financial_plans",
                             null=True)

    def __str__(self):
        return self.title
