from datetime import date

from PomoTask.contants import TASK_TIMING_STATUS_STOPPED
from Task.constants import HTTP_ERROR
from Task.formatters.task_update_formatter import TaskUpdateFormatter
from Task.models import Task
from Task.services.service_response import ServiceResponse
from Task.services.task_repeat import update_series, validate_task_repeat
from Task.services.task_timer_status_updater import TaskTimerStatusUpdater
from Task.services.task_timing_calculator import TaskTimingCalculator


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
            if current.record_type in Task.POINT_RECORD_TYPES:
                from Points.service import validate_task_plan

                try:
                    validate_task_plan(current, self.task_data)
                except ValueError as error:
                    return ServiceResponse(str(error), 400)

            repeat = self.task_data.get('repeat')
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

            task.update(**db_task_data.data())
            if 'repeat' in self.task_data and (repeat is not None or current.repeat_series_id):
                current.refresh_from_db()
                update_series(current, repeat)
            self._check_timer_status()
            return ServiceResponse('Task updated').data({'task_id': current.id})
        except Exception as e:
            return ServiceResponse('Error in updating Task', HTTP_ERROR).ex(e)

    def _check_timer_status(self):
        if self.task_update_formatter.isTaskDone():
            status = TaskTimingCalculator(self.task_id).getStatus()
            if status != TASK_TIMING_STATUS_STOPPED:
                TaskTimerStatusUpdater(self.task_id, TASK_TIMING_STATUS_STOPPED).update()
