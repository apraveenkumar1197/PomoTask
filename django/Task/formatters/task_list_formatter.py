from Task.enums.status import Status
from Task.models import TaskRepeatSeries
from Task.formatters.tag_list_formatter import TagListFormatter
from Task.formatters.task_date_formatter import TaskDateFormatter
from Task.formatters.task_estimate_formatter import TaskEstimateFormatter
from Task.formatters.task_time_formatter import TaskTimeFormatter


def repeat_label(rule):
    if not rule:
        return None
    repeat = rule.get('repeat')
    if repeat == 'daily':
        return 'Every day'
    if repeat == 'weekdays':
        days = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']
        selected = [days[day] for day in rule.get('weekdays', []) if 0 <= day < 7]
        return 'Every ' + ', '.join(selected) if selected else 'Selected weekdays'
    units = {'interval': 'day', 'weekly': 'week', 'monthly': 'month'}
    if repeat in units:
        interval = rule.get('interval') or 1
        return f'Every {units[repeat]}' if interval == 1 else f'Every {interval} {units[repeat]}s'
    return None


class TaskListFormatter:
    def __init__(self, task_list, search_term):
        self.task_list = task_list
        self.search_term = search_term

    def format(self):
        task_list = []
        tasks = list(self.task_list)
        series_ids = {task.repeat_series_id for task in tasks if task.repeat_series_id}
        series = {item.id: item for item in TaskRepeatSeries.objects.filter(id__in=series_ids)} if series_ids else {}

        for task in tasks:
            if self.search_term:
                if self.search_term not in task.title:
                    continue

            repeat_series = series.get(task.repeat_series_id)
            rule = None
            if repeat_series is not None and task.repeat_date:
                rule = next((r for r in reversed(repeat_series.revisions) if r['effective'] <= task.repeat_date), None)

            task_data = {
                'id': task.id,
                'title': task.title,
                'is_important_flag': task.important_flag,
                'is_my_day': task.is_my_day,
                'planned_date': TaskDateFormatter(task.due_date).format(),
                'from_time': TaskTimeFormatter(task.from_time).format(),
                'estimate_text': TaskEstimateFormatter(task.estimate).format(),
                'tags': TagListFormatter(task.tags).format(),
                'status_bool': str(task.status) in [Status.Done.value],
                'status': str(task.status),
                'record_type': task.record_type,
                'repeat_label': repeat_label(rule),
                'is_deleted': str(task.status) == Status.Deleted.value,
            }
            task_list.append(task_data)
        return task_list
