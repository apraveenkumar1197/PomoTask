from Task.formatters.task_update_formatter import TaskUpdateFormatter
from Task.models import Task
from Task.services.service_response import ServiceResponse
from Task.services.task_history_writer import TASK_AUDITED_FIELDS, record_task_event
from Task.services.task_repeat import update_series, validate_task_repeat


class TaskCreator:
    task_data = None

    def __init__(self, task_data):
        self.task_data = task_data

    def create(self):
        task_data = self.task_data['task']
        repeat = task_data.get('repeat')
        if repeat is not None:
            try:
                repeat = validate_task_repeat(repeat, task_data.get('due_date'))
            except ValueError as error:
                return ServiceResponse(str(error), 400)
        db_task_data = TaskUpdateFormatter(task_data).format()
        task_values = db_task_data.data()
        task_values['initial_due_date'] = task_values.get('due_date')
        task_values.setdefault('schedule_change_status', Task.SCHEDULE_ON_TIME)
        task = Task.objects.create(**task_values)
        record_task_event(task, 'created', [
            {'field': field, 'from': None, 'to': getattr(task, field, None)}
            for field in TASK_AUDITED_FIELDS
            if getattr(task, field, None) is not None
        ])
        if repeat is not None:
            task.refresh_from_db()
            update_series(task, repeat)
            task.refresh_from_db()
            record_task_event(task, 'repeat_added', [
                {'field': 'repeat', 'from': None, 'to': repeat},
            ])
        return ServiceResponse('Task created').data({'task': {'id': task.id}})
