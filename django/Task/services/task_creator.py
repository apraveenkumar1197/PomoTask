from Task.formatters.task_update_formatter import TaskUpdateFormatter
from Task.models import Task
from Task.services.service_response import ServiceResponse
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
        task = Task.objects.create(**db_task_data.data())
        if repeat is not None:
            task.refresh_from_db()
            update_series(task, repeat)
        return ServiceResponse('Task created').data({'task': {'id': task.id}})
