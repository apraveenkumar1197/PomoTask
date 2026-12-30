from datetime import date, datetime, time
from copy import copy
from zoneinfo import ZoneInfo

from decouple import config
from django.utils import timezone
from PomoTask.contants import TASK_TIMING_STATUS_STOPPED
from Task.constants import HTTP_ERROR
from Task.formatters.task_update_formatter import TaskUpdateFormatter
from Task.models import Task
from Task.services.service_response import ServiceResponse
from Task.services.task_repeat import update_series, update_repeat_occurrences_from_task, validate_task_repeat
from Task.services.task_repeat import repeat_settings
from Task.services.task_timer_status_updater import TaskTimerStatusUpdater
from Task.services.task_timing_calculator import TaskTimingCalculator
from Task.services.task_history_writer import TASK_AUDITED_FIELDS, record_task_event, task_changes
from Points.schedule import parse_date, parse_time
from Task.enums.status import Status


def _as_date(value):
    if value is None or isinstance(value, date):
        return value
    return parse_date(value)


def _schedule_status_for_move(previous_date, new_date):
    if previous_date is None or new_date is None or previous_date == new_date:
        return Task.SCHEDULE_ON_TIME
    return Task.SCHEDULE_POSTPONED if new_date > previous_date else Task.SCHEDULE_PREPONED


def _completed_before_planned_start(planned_date, start_time):
    if planned_date is None:
        return False
    task_timezone = ZoneInfo(config('NOTIFICATION_TIMEZONE', default='UTC'))
    completed_at = timezone.now().astimezone(task_timezone)
    if start_time is None:
        return completed_at.date() < planned_date
    if not isinstance(start_time, time):
        start_time = parse_time(start_time)
    planned_start = datetime.combine(planned_date, start_time, tzinfo=task_timezone)
    return completed_at < planned_start


class TaskUpdater:
    task_data = None
    task_id = None

    def __init__(self, task_data, task_id):
        self.task_data = task_data
        self.task_id = task_id

    def update(self):
        try:
            task = Task.objects.filter(id=self.task_id)
            current = task.first()
            if current is None or current.record_type == Task.RECORD_TYPE_HIDDEN_REPEAT:
                return ServiceResponse('Task not found.', 404)
            before = copy(current)
            if current.record_type in Task.POINT_RECORD_TYPES:
                from Points.service import validate_task_plan

                try:
                    validate_task_plan(current, self.task_data)
                except ValueError as error:
                    return ServiceResponse(str(error), 400)

            repeat = self.task_data.get('repeat')
            update_all_occurrences = self.task_data.get('update_all_occurrences', False)
            if not isinstance(update_all_occurrences, bool):
                return ServiceResponse('Choose whether to update all repeat occurrences.', 400)
            if update_all_occurrences and not current.repeat_series_id:
                return ServiceResponse('This task is not part of a repeat series.', 400)
            previous_repeat = repeat_settings(current)
            if 'repeat' in self.task_data:
                if current.record_type != Task.RECORD_TYPE_TASK:
                    return ServiceResponse('Repeat is available for regular tasks.', 400)
                if repeat is not None:
                    due_date = current.due_date.isoformat() if current.due_date else None
                    try:
                        repeat = validate_task_repeat(repeat, self.task_data.get('due_date', due_date))
                    except ValueError as error:
                        return ServiceResponse(str(error), 400)

            self.task_update_formatter = TaskUpdateFormatter(self.task_data)
            db_task_data = self.task_update_formatter.format()
            if db_task_data.is_failed():
                return db_task_data

            updates = db_task_data.data()
            requested_schedule_status = self.task_data.get('schedule_change_status')
            if requested_schedule_status is not None and requested_schedule_status not in dict(Task.SCHEDULE_CHANGE_CHOICES):
                return ServiceResponse('Choose a valid schedule change status.', 400)

            if 'due_date' in updates:
                new_due_date = _as_date(updates['due_date'])
                if requested_schedule_status is None and new_due_date != current.due_date:
                    updates['schedule_change_status'] = _schedule_status_for_move(current.due_date, new_due_date)

            if requested_schedule_status is not None:
                updates['schedule_change_status'] = requested_schedule_status

            if 'due_date' in updates and current.initial_due_date is None:
                updates['initial_due_date'] = _as_date(updates['due_date'])

            task.update(**updates)
            current.refresh_from_db()
            # Reconcile after saving as a guard for date values coerced by Djongo
            # and legacy documents that may not have the status field persisted.
            if before.due_date != current.due_date and requested_schedule_status is None:
                expected_status = _schedule_status_for_move(before.due_date, current.due_date)
                if current.schedule_change_status != expected_status:
                    Task.objects.filter(id=current.id).update(schedule_change_status=expected_status)
                    current.refresh_from_db()
            marking_done = (
                'status' in updates
                and str(updates['status']) == Status.Done.value
                and str(before.status) != Status.Done.value
            )
            if marking_done and _completed_before_planned_start(current.due_date, current.from_time):
                if current.schedule_change_status != Task.SCHEDULE_PREPONED:
                    Task.objects.filter(id=current.id).update(schedule_change_status=Task.SCHEDULE_PREPONED)
                    current.refresh_from_db()
            changes = task_changes(before, current, TASK_AUDITED_FIELDS)
            if changes:
                event_type = 'updated'
                if str(before.status) != str(current.status):
                    event_type = {
                        Status.Done: 'completed',
                        Status.Deleted: 'deleted',
                        Status.Cancelled: 'cancelled',
                        Status.ToDo: 'reopened' if str(before.status) == Status.Done else 'status_changed',
                    }.get(str(current.status), 'status_changed')
                record_task_event(current, event_type, changes)
            if 'repeat' in self.task_data and (repeat is not None or current.repeat_series_id):
                update_series(current, repeat)
                current_repeat = repeat_settings(current)
                if previous_repeat != current_repeat:
                    record_task_event(current, 'repeat_changed', [
                        {'field': 'repeat', 'from': previous_repeat, 'to': current_repeat}
                    ])
            if update_all_occurrences:
                update_repeat_occurrences_from_task(current, updates)
            self._check_timer_status()
            return ServiceResponse('Task updated').data({'task_id': current.id})
        except Exception as e:
            return ServiceResponse('Error in updating Task', HTTP_ERROR).ex(e)

    def _check_timer_status(self):
        if self.task_update_formatter.isTaskDone():
            status = TaskTimingCalculator(self.task_id).getStatus()
            if status != TASK_TIMING_STATUS_STOPPED:
                TaskTimerStatusUpdater(self.task_id, TASK_TIMING_STATUS_STOPPED).update()
