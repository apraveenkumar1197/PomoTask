from Task.formatters.task_update_formatter import TaskUpdateFormatter
from Task.models import Task
from Task.services.service_response import ServiceResponse
from Task.services.task_history_writer import record_task_event


class ActivityCreator:
    def __init__(self, activity_data):
        self.activity_data = activity_data

    def create(self):
        activity_data = self.activity_data['activity']
        db_data = TaskUpdateFormatter(activity_data).format()
        activity = Task(**db_data.data())
        activity.record_type = Task.RECORD_TYPE_ACTIVITY
        activity.save()
        record_task_event(activity, 'created', [
            {'field': 'title', 'from': None, 'to': activity.title},
            {'field': 'due_date', 'from': None, 'to': activity.due_date},
            {'field': 'from_time', 'from': None, 'to': activity.from_time},
            {'field': 'to_time', 'from': None, 'to': activity.to_time},
        ])
        return ServiceResponse('Activity created').data({'activity': {'id': activity.id}})
