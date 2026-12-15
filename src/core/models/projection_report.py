from django.db import models
from core.models.financial_plan import FinancialPlan


class Status(models.TextChoices):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class ProjectionReport(models.Model):
    celery_task_id = models.IntegerField()
    status = models.CharField(choices=Status.choices)
    horizon_years = models.CharField()
    result_payload = models.JSONField(default=dict)
    error_message = models.CharField()
    completion_timestamp = models.DateTimeField()

    financial_plan = models.ForeignKey(FinancialPlan,
                                       on_delete=models.CASCADE,
                                       related_name="projection_reports",
                                       null=True)
