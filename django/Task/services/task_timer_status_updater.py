from Task.constants import HTTP_ERROR
from Task.models.task_timing import TaskTiming
from Task.models import Task
from Task.services.service_response import ServiceResponse
from Task.services.task_timing_calculator import TaskTimingCalculator
from Task.services.task_history_writer import record_task_event


class TaskTimerStatusUpdater:
    def __init__(self, task_id, status):
        self.task_id = task_id
        self.status = status

    def update(self):
        try:
            task = Task.objects.filter(id=self.task_id).first()
            previous_total_seconds = task.total_seconds if task is not None else None
            previous_timing = TaskTiming.objects.filter(task_id=self.task_id).order_by('-created_at').first()
            task_timing = TaskTiming(task_id=self.task_id, status=self.status)
            task_timing.save()
            TaskTimingCalculator(self.task_id).update()
            if task is not None:
                event_type = 'timer_started' if str(self.status).lower() == 'started' else 'timer_stopped'
                task.refresh_from_db()
                changes = [{
                    'field': 'timer_status',
                    'from': previous_timing.status if previous_timing else None,
                    'to': self.status,
                }]
                if previous_total_seconds != task.total_seconds:
                    changes.append({
                        'field': 'total_seconds',
                        'from': previous_total_seconds,
                        'to': task.total_seconds,
                    })
                record_task_event(task, event_type, changes)
            return ServiceResponse('Task timing updated')
        except Exception as e:
            return ServiceResponse('Error in updating Task', HTTP_ERROR).ex(e)
