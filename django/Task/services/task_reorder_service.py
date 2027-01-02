from Task.models import Task
from Points.schedule import today
from Task.services.service_response import ServiceResponse
from Task.services.task_history_writer import record_task_event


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
                old_order = view_order.get(view_key)
                view_order[view_key] = index
                task.view_order = view_order
                task.save()
                if old_order != index:
                    record_task_event(task, 'reordered', [
                        {'field': f'view_order.{view_key}', 'from': old_order, 'to': index}
                    ])
        return ServiceResponse('Tasks reordered')
