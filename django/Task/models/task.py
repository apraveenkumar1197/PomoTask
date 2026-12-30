from bson import ObjectId
from django.db.models import Q
from django.utils import timezone

from django.db import models

from Goal.models.goal import Goal
from Task.enums.status import Status

from Task.models.tags import Tags


class TaskManager(models.Manager):
    pass


class TaskQuerySet(models.query.QuerySet):
    def search(self, search_term):
        return self.filter(title__regex=search_term)

    def not_done(self):
        return (self.exclude(status__in=[Status.Done, Status.Deleted, Status.Cancelled])
                    .exclude(record_type__in=[Task.RECORD_TYPE_ACTIVITY, *Task.HIDDEN_RECORD_TYPES])
                    .order_by('due_date', 'from_time'))

    def not_live(self):
        return (self.filter(status__in=[Status.Done, Status.Deleted, Status.Cancelled])
                    .exclude(record_type__in=[Task.RECORD_TYPE_ACTIVITY, *Task.HIDDEN_RECORD_TYPES])
                    .order_by('updated_at', 'due_date').reverse())

    def done(self):
        return self.filter(status__in=[Status.Done]).exclude(record_type__in=Task.HIDDEN_RECORD_TYPES)

    def important(self):
        return self.not_done().filter(important_flag__in=[True])

    def my_day(self, day, point_tasks):
        regular_tasks = ~Q(record_type=Task.RECORD_TYPE_POINT)
        return self.filter((regular_tasks & (Q(due_date=day) | Q(my_day_date=day))) | point_tasks)

    def planned(self):
        return self.not_done().exclude(due_date=None)

    def planned_today_with_timing(self):
        return (self.not_done()
                .exclude(from_time=None, to_time=None)
                .filter(due_date=timezone.now().date().strftime("%Y-%m-%d"))
                .order_by('id'))

    def detail_planned(self):
        return self.not_done().exclude(due_date=None, from_time=None, to_time=None)


def generate_object_id():
    return str(ObjectId())

class Task(models.Model):
    RECORD_TYPE_TASK = 'task'
    RECORD_TYPE_ACTIVITY = 'activity'
    RECORD_TYPE_POINT = 'point_task'
    RECORD_TYPE_HIDDEN_POINT = 'point_hidden'
    RECORD_TYPE_HIDDEN_REPEAT = 'repeat_hidden'
    HIDDEN_RECORD_TYPES = (RECORD_TYPE_HIDDEN_POINT, RECORD_TYPE_HIDDEN_REPEAT)
    POINT_RECORD_TYPES = (RECORD_TYPE_POINT, RECORD_TYPE_HIDDEN_POINT)
    SCHEDULE_ON_TIME = 'on_time'
    SCHEDULE_POSTPONED = 'postponed'
    SCHEDULE_PREPONED = 'preponed'
    SCHEDULE_CHANGE_CHOICES = (
        (SCHEDULE_ON_TIME, 'On Time'),
        (SCHEDULE_POSTPONED, 'Postponed'),
        (SCHEDULE_PREPONED, 'Preponed'),
    )

    objects = TaskQuerySet.as_manager()

    id = models.CharField(primary_key=True, max_length=24, default=generate_object_id, editable=False)
    title = models.CharField(max_length=255)
    record_type = models.CharField(max_length=20, default=RECORD_TYPE_TASK)
    important_flag = models.BooleanField(default=False, null=True)
    my_day_date = models.DateField(null=True)
    reminder_date_time = models.DateTimeField(null=True)
    due_date = models.DateField(null=True)
    initial_due_date = models.DateField(null=True, blank=True)
    schedule_change_status = models.CharField(
        max_length=20,
        choices=SCHEDULE_CHANGE_CHOICES,
        default=SCHEDULE_ON_TIME,
    )
    repeat_series_id = models.CharField(max_length=24, null=True, blank=True)
    repeat_date = models.CharField(max_length=10, null=True, blank=True)
    from_time = models.TimeField(null=True)
    to_time = models.TimeField(null=True)
    estimate = models.BigIntegerField(null=True)
    total_seconds = models.BigIntegerField(null=True)
    description = models.TextField(null=True)
    status = models.IntegerField(
        choices=Status.choices,
        default=Status.ToDo,
    )
    cancellation_reason = models.TextField(null=True, blank=True)
    view_order = models.JSONField(blank=True, default=dict)
    tags = models.Field(models.ManyToManyField(Tags, related_name='tasks'))
    goal = models.Field(models.OneToOneField(Goal, related_name='goals', on_delete=models.RESTRICT))
    created_at = models.DateTimeField(auto_now_add=True)  # Set only when created
    updated_at = models.DateTimeField(auto_now=True)  # Updated every save

    @property
    def is_my_day(self):
        return self.my_day_date == timezone.now().date()

    def is_today(self):
        return self.due_date == timezone.now().date()

    def start_datetime(self):
        return f"{self.due_date} {self.from_time}" if self.from_time is not None else None

    def end_datetime(self):
        return f"{self.due_date} {self.to_time}" if self.to_time is not None else None
