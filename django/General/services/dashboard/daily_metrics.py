from Points.schedule import today
from Points.service import points_for_today
from Task.models import Task
from Task.services.service_response import ServiceResponse
from Task.services.task_repeat import materialize_repeating_tasks


class DailyMetrics:
    def fetch(self):
        day = today()
        materialize_repeating_tasks(day, day, catch_up=True)
        point_tasks = points_for_today(day)
        todo = Task.objects.not_done().my_day(day, point_tasks).count()
        done = (Task.objects.done().exclude(record_type=Task.RECORD_TYPE_ACTIVITY)
                .my_day(day, point_tasks).count())
        return ServiceResponse().data({'todo': todo, 'done': done})
