from hashlib import sha256
from copy import copy

from django.db import DatabaseError

from Points.schedule import DAY, dates, occurrence_on, parse_date, rule_at, today, validate_repeat
from Task.enums.status import Status
from Task.models import Task, TaskRepeatSeries
from Task.services.task_history_writer import record_task_event
from Task.services.task_history_writer import task_changes


def validate_task_repeat(data, due_date):
    if not isinstance(data, dict):
        raise ValueError('Choose a repeat schedule.')
    try:
        parse_date(due_date)
    except ValueError:
        raise ValueError('Set a due date for the repeating task.') from None
    return validate_repeat(data)


def scheduled_on(series, day):
    rule = rule_at(series, day)
    if rule is None or rule['repeat'] is None:
        return False
    start = parse_date(rule['start_date'])
    if day == start:
        return True

    planned_rule = rule
    if rule['repeat'] == 'weekly' and rule['weekday'] is None:
        planned_rule = {**rule, 'weekday': (start.weekday() + 1) % 7}
    elif rule['repeat'] == 'monthly' and rule['month_day'] is None:
        planned_rule = {**rule, 'month_day': start.day}

    occurrence = occurrence_on(series, day, planned_rule)
    return bool(occurrence and not occurrence.start <= start <= occurrence.end
                and occurrence.planned_date == day)


def occurrence_id(series, day):
    if day.isoformat() == series.revisions[0]['start_date']:
        return series.id
    return sha256(f'task-repeat:{series.id}:{day.isoformat()}'.encode()).hexdigest()[:24]


def update_series(task, settings):
    if settings is None and task.repeat_series_id is None:
        return
    first = task.repeat_date or task.due_date.isoformat()
    series_id = task.repeat_series_id or task.id
    manager = TaskRepeatSeries.objects
    series = manager.filter(id=series_id).first()
    day = today()
    if series is None:
        if settings is None:
            return
        rule = {**settings, 'start_date': first, 'effective': max(day, parse_date(first)).isoformat()}
        defaults = {
            'title': task.title,
            'from_time': task.from_time.isoformat() if task.from_time is not None else None,
            'to_time': task.to_time.isoformat() if task.to_time is not None else None,
            'estimate': task.estimate, 'important_flag': task.important_flag,
            'description': task.description, 'tags': task.tags, 'goal': task.goal,
        }
        try:
            manager.create(id=series_id, revisions=[rule], task_defaults=defaults)
        except DatabaseError:
            if manager.filter(id=series_id).first() is None:
                raise
        Task.objects.filter(id=task.id).update(repeat_series_id=series_id, repeat_date=first)
        return

    previous = series.revisions[-1]
    settings = settings or {'repeat': None}
    if all(settings[key] == previous.get(key) for key in settings):
        effective = previous['effective']
    else:
        effective = (max(day, parse_date(first)) + DAY).isoformat()
        rule = {**settings, 'start_date': series.revisions[0]['start_date'], 'effective': effective}
        earlier = [revision for revision in series.revisions if revision['effective'] < effective]
        series.revisions = earlier + [rule]
        series.save(update_fields=['revisions'])

    hide_unscheduled_tasks(series, effective)


def hide_unscheduled_tasks(series, start, end=None):
    upcoming = Task.objects.filter(repeat_series_id=series.id, repeat_date__gte=start, status=Status.ToDo)
    if end is not None:
        upcoming = upcoming.filter(repeat_date__lte=end)
    for occurrence in upcoming:
        if occurrence.record_type == Task.RECORD_TYPE_TASK and not scheduled_on(series, parse_date(occurrence.repeat_date)):
            upcoming.filter(id=occurrence.id).update(record_type=Task.RECORD_TYPE_HIDDEN_REPEAT)
            occurrence.record_type = Task.RECORD_TYPE_HIDDEN_REPEAT
            record_task_event(occurrence, 'hidden', [
                {'field': 'record_type', 'from': Task.RECORD_TYPE_TASK, 'to': Task.RECORD_TYPE_HIDDEN_REPEAT}
            ], source='repeat_system')


def repeat_settings(task):
    if task.repeat_series_id is None:
        return None
    series = TaskRepeatSeries.objects.filter(id=task.repeat_series_id).first()
    if series is None or series.revisions[-1]['repeat'] is None:
        return None
    rule = series.revisions[-1]
    return {key: rule[key] for key in ('repeat', 'weekday', 'weekdays', 'month_day', 'interval')}


def update_repeat_occurrences_from_task(task, updates):
    """Apply repeatable task fields to series defaults and open future occurrences."""
    if not task.repeat_series_id or not task.repeat_date:
        raise ValueError('This task is not a repeat occurrence.')

    series = TaskRepeatSeries.objects.filter(id=task.repeat_series_id).first()
    if series is None:
        raise ValueError('Repeat series not found.')

    repeatable_fields = (
        'title', 'important_flag', 'from_time', 'to_time', 'estimate',
        'description', 'tags', 'goal',
    )
    occurrence_updates = {field: updates[field] for field in repeatable_fields if field in updates}
    if not occurrence_updates:
        return

    defaults = dict(series.task_defaults or {})
    changes = []
    for field in occurrence_updates:
        old_value = defaults.get(field)
        value = getattr(task, field)
        new_value = value.isoformat() if hasattr(value, 'isoformat') else value
        if old_value != new_value:
            changes.append({'field': f'task_defaults.{field}', 'from': old_value, 'to': new_value})
            defaults[field] = new_value

    if defaults != (series.task_defaults or {}):
        series.task_defaults = defaults
        series.save(update_fields=['task_defaults'])
        if changes:
            record_task_event(task, 'repeat_defaults_updated', changes, source='user')

    future = (Task.objects
              .filter(
                  repeat_series_id=series.id,
                  repeat_date__gte=task.repeat_date,
                  status__in=[Status.ToDo, Status.InProgress],
                  record_type=Task.RECORD_TYPE_TASK,
              )
              .exclude(id=task.id))
    for occurrence in future:
        before = copy(occurrence)
        Task.objects.filter(id=occurrence.id).update(**occurrence_updates)
        occurrence.refresh_from_db()
        occurrence_changes = task_changes(before, occurrence, tuple(occurrence_updates))
        if occurrence_changes:
            record_task_event(occurrence, 'repeat_occurrence_updated', occurrence_changes, source='user')


def create_occurrence(series, day, identifier):
    try:
        task = Task.objects.create(
            id=identifier, due_date=day, **series.task_defaults,
            repeat_series_id=series.id, repeat_date=day.isoformat(),
            initial_due_date=day, schedule_change_status=Task.SCHEDULE_ON_TIME,
        )
        record_task_event(task, 'created', [
            {'field': 'title', 'from': None, 'to': task.title},
            {'field': 'due_date', 'from': None, 'to': task.due_date},
            {'field': 'repeat_series_id', 'from': None, 'to': series.id},
        ], source='repeat_system')
    except DatabaseError:
        if Task.objects.filter(id=identifier).first() is None:
            raise


def materialize_repeating_tasks(start, end, catch_up=False):
    for series in TaskRepeatSeries.objects.all():
        first = parse_date(series.revisions[0]['effective'])
        series_start = start
        if catch_up:
            series_start = parse_date(series.materialized_through) + DAY if series.materialized_through else first
        slots = {
            occurrence_id(series, day): day
            for day in dates(max(series_start, first), end) if scheduled_on(series, day)
        }
        changed = False
        if slots:
            existing = {task.id: task for task in Task.objects.filter(id__in=list(slots))}
            for identifier, day in slots.items():
                task = existing.get(identifier)
                if task is None:
                    create_occurrence(series, day, identifier)
                    changed = True
                elif task.record_type == Task.RECORD_TYPE_HIDDEN_REPEAT:
                    Task.objects.filter(id=identifier).update(record_type=Task.RECORD_TYPE_TASK)
                    record_task_event(task, 'restored', [
                        {'field': 'record_type', 'from': Task.RECORD_TYPE_HIDDEN_REPEAT, 'to': Task.RECORD_TYPE_TASK}
                    ], source='repeat_system')
                    changed = True
        if changed:
            latest = TaskRepeatSeries.objects.filter(id=series.id).first()
            if latest.revisions != series.revisions:
                hide_unscheduled_tasks(latest, series_start.isoformat(), end.isoformat())
                continue
        if catch_up and series_start <= end:
            TaskRepeatSeries.objects.filter(id=series.id, materialized_through=series.materialized_through).update(
                materialized_through=end.isoformat(),
            )
