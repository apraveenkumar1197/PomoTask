from datetime import date, datetime, time
from bson import ObjectId
from django.db import connections
from django.utils import timezone

from Task.models import TaskHistory


def _serialise(value):
    if isinstance(value, (date, datetime, time)):
        return value.isoformat()
    if isinstance(value, dict):
        return {str(key): _serialise(item) for key, item in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_serialise(item) for item in value]
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return str(value)


def record_task_event(task, event_type, changes, source='user'):
    """Append one structured event. Each change is {field, from, to}."""
    normalised_changes = []
    for change in changes:
        field = str(change['field'])
        before = _normalise_field_value(field, change.get('from'))
        after = _normalise_field_value(field, change.get('to'))
        if before == after:
            continue
        normalised_changes.append({'field': field, 'from': before, 'to': after})

    if not normalised_changes:
        return None

    # Djongo's JSONField adapter encodes lists as JSON strings. Insert through
    # PyMongo so `changes` remains a native BSON array of embedded documents.
    event_id = str(ObjectId())
    connection = connections['default']
    connection.ensure_connection()
    collection = connection.connection[TaskHistory._meta.db_table]
    document = {
        '_id': ObjectId(event_id),
        'id': event_id,
        'task_id': str(task.id),
        'task_title': task.title or '',
        'event_type': event_type,
        'source': source,
        'changes': normalised_changes,
        'occurred_at': timezone.now(),
    }
    collection.insert_one(document)
    return document


def _normalise_field_value(field, value):
    value = _serialise(value)
    if field == 'tags':
        if value in (None, ''):
            return []
        if isinstance(value, list):
            return sorted(value, key=str)
    if value == '' and field in {
        'description', 'cancellation_reason', 'goal', 'due_date', 'from_time',
        'to_time', 'reminder_date_time', 'my_day_date', 'initial_due_date',
    }:
        return None
    return value


def task_changes(before, after, fields):
    changes = []
    for field in fields:
        old_value = getattr(before, field, None)
        new_value = getattr(after, field, None)
        old_serialised = _normalise_field_value(field, old_value)
        new_serialised = _normalise_field_value(field, new_value)
        if old_serialised != new_serialised:
            changes.append({'field': field, 'from': old_serialised, 'to': new_serialised})
    return changes


TASK_AUDITED_FIELDS = (
    'title', 'important_flag', 'my_day_date', 'due_date', 'from_time', 'to_time',
    'reminder_date_time', 'estimate', 'description', 'status', 'cancellation_reason',
    'schedule_change_status', 'tags', 'goal',
)
