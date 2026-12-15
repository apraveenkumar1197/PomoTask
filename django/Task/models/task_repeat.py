from django.db import models


class TaskRepeatSeries(models.Model):
    id = models.CharField(primary_key=True, max_length=24, serialize=False)
    revisions = models.JSONField(default=list)
    task_defaults = models.JSONField(default=dict)
    materialized_through = models.CharField(max_length=10, null=True, blank=True)
