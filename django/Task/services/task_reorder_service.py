from Task.models import Task
from Points.schedule import today
from Task.services.service_response import ServiceResponse


class TaskReorderService:
    def __init__(self, view_key, task_ids):
        self.view_key = view_key
        self.task_ids = task_ids

    def reorder(self):
        view_key = f'my_day:{today().isoformat()}' if self.view_key == 'my_day' else self.view_key
        for index, task_id in enumerate(self.task_ids):
            task = Task.objects.filter(id=task_id).first()
            if task:
                view_order = task.view_order or {}
                view_order[view_key] = index
                task.view_order = view_order
                task.save()
        return ServiceResponse('Tasks reordered')
