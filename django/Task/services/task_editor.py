from Goal.formatters.yearly_goal_mini_list_formatter import YearlyGoalMiniListFormatter
from Goal.models.goal import Goal
from Goal.services.task_goal_displayer import TaskGoalDisplayer
from Task.constants import HTTP_SUCCESS
from Task.enums.status import Status
from Task.formatters.tag_list_formatter import TagListFormatter
from Task.models import Task
from Task.services.service_response import ServiceResponse
from Task.services.task_repeat import repeat_settings


class TaskEditor:
    def __init__(self, task_id):
        self.task_id = task_id

    def edit(self):
        task = Task.objects.filter(id=self.task_id).first()
        if task is None or task.record_type == Task.RECORD_TYPE_HIDDEN_REPEAT:
            return ServiceResponse('Task not found.', 404)
        goal = Goal.objects.filter(id=task.goal)
        goal = YearlyGoalMiniListFormatter(goal).format()
        if any(goal):
            goal = goal[0]

        task_data = {
            'id': task.id,
            'record_type': task.record_type,
            'title': task.title,
            'is_important_flag': task.important_flag,
            'is_my_day': task.is_my_day,
            'planned_date': task.due_date,
            'schedule_change_status': task.schedule_change_status,
            'repeat': repeat_settings(task),
            'from_time': task.from_time,
            'to_time': task.to_time,
            'reminder_date_time': task.reminder_date_time,
            'estimate': task.estimate,
            'notes': task.description,
            'status_bool': False,
            'status': task.status,
            'cancellation_reason': task.cancellation_reason,
            'tags': TagListFormatter(task.tags).format(),
            'goal': goal,
        }
        return ServiceResponse('Tasks fetched for edit').data({
            'statuses': [{'value': choice[0], 'label': choice[1]} for choice in Status.choices],
            'schedule_change_statuses': [
                {'value': choice[0], 'label': choice[1]}
                for choice in Task.SCHEDULE_CHANGE_CHOICES
            ],
            'goals': TaskGoalDisplayer().fetch().data(),
            'task': task_data
        })
