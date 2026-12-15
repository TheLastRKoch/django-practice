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
    status = models.CharField(choices=Status.choices, default=Status.DRAFT)

    user = models.ForeignKey(settings.AUTH_USER_MODEL,
                             on_delete=models.CASCADE,
                             related_name="financial_plans",
                             null=True)
