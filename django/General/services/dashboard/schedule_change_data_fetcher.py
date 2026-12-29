from Task.enums.status import Status
from Task.models import Task
from Task.services.service_response import ServiceResponse


class ScheduleChangeDataFetcher:
    def fetch(self):
        tasks = (Task.objects
                 .exclude(status__in=[Status.Deleted, Status.Cancelled])
                 .exclude(record_type__in=[Task.RECORD_TYPE_ACTIVITY, *Task.HIDDEN_RECORD_TYPES])
                 .exclude(due_date=None))
        return ServiceResponse().data({
            'on_time_count': tasks.filter(schedule_change_status=Task.SCHEDULE_ON_TIME).count(),
            'postponed_count': tasks.filter(schedule_change_status=Task.SCHEDULE_POSTPONED).count(),
            'preponed_count': tasks.filter(schedule_change_status=Task.SCHEDULE_PREPONED).count(),
        })
