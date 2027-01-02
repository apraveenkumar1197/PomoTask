from bson import ObjectId
from django.db import models


def generate_history_id():
    return str(ObjectId())


class TaskHistory(models.Model):
    """Append-only audit events for task lifecycle and schedule changes."""

    id = models.CharField(primary_key=True, max_length=24, default=generate_history_id, editable=False)
    task_id = models.CharField(max_length=24, db_index=True)
    task_title = models.CharField(max_length=255, blank=True, default='')
    event_type = models.CharField(max_length=40, db_index=True)
    source = models.CharField(max_length=30, default='user')
    changes = models.JSONField(default=list)
    occurred_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ('occurred_at', 'id')
