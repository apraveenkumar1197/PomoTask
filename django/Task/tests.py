from datetime import date, datetime, time, timezone
from io import StringIO
from types import SimpleNamespace
from unittest.mock import patch

from django.db.models import Q
from django.test import SimpleTestCase

from Task.management.commands import daily_plan_notification
from Task.formatters.task_list_formatter import repeat_label
from Task.services import task_list_fetcher
from Task.services.task_repeat import occurrence_id, scheduled_on, validate_task_repeat


def series(repeat, start, **options):
    rule = validate_task_repeat({'repeat': repeat, **options}, start)
    return SimpleNamespace(id='task-series', revisions=[{**rule, 'start_date': start, 'effective': start}])


class TaskRepeatTests(SimpleTestCase):
    def test_repeat_labels(self):
        cases = [
            ({'repeat': 'daily'}, 'Every day'),
            ({'repeat': 'interval', 'interval': 3}, 'Every 3 days'),
            ({'repeat': 'weekly', 'interval': 2}, 'Every 2 weeks'),
            ({'repeat': 'monthly', 'interval': 1}, 'Every month'),
            ({'repeat': 'weekdays', 'weekdays': [1, 4]}, 'Every Mon, Thu'),
            ({'repeat': None}, None),
            (None, None),
        ]
        for rule, expected in cases:
            with self.subTest(rule=rule):
                self.assertEqual(repeat_label(rule), expected)

    def test_every_two_weeks_starts_with_due_date_then_uses_selected_weekday(self):
        item = series('weekly', '2026-12-08', interval=2, weekday=4)
        self.assertTrue(scheduled_on(item, date(2026, 12, 8)))
        self.assertFalse(scheduled_on(item, date(2026, 12, 10)))
        self.assertFalse(scheduled_on(item, date(2026, 12, 17)))
        self.assertTrue(scheduled_on(item, date(2026, 12, 24)))

    def test_monthly_repeat_uses_due_day_and_clamps_short_months(self):
        item = series('monthly', '2027-01-31')
        self.assertTrue(scheduled_on(item, date(2027, 2, 28)))
        self.assertFalse(scheduled_on(item, date(2027, 3, 28)))
        self.assertTrue(scheduled_on(item, date(2027, 3, 31)))

    def test_selected_weekdays_and_day_intervals_are_date_based(self):
        weekdays = series('weekdays', '2026-12-08', weekdays=[1, 4])
        interval = series('interval', '2026-12-08', interval=3)
        self.assertTrue(scheduled_on(weekdays, date(2026, 12, 10)))
        self.assertTrue(scheduled_on(weekdays, date(2026, 12, 14)))
        self.assertFalse(scheduled_on(interval, date(2026, 12, 10)))
        self.assertTrue(scheduled_on(interval, date(2026, 12, 11)))

    def test_stopping_preserves_earlier_schedule_and_occurrence_ids(self):
        item = series('daily', '2026-12-08')
        first = date(2026, 12, 8)
        second = date(2026, 12, 9)
        previous_id = occurrence_id(item, second)
        item.revisions.append({'repeat': None, 'effective': '2026-12-10', 'start_date': first.isoformat()})
        self.assertTrue(scheduled_on(item, second))
        self.assertFalse(scheduled_on(item, date(2026, 12, 10)))
        self.assertEqual(occurrence_id(item, first), item.id)
        self.assertEqual(occurrence_id(item, second), previous_id)


class TaskListRepeatVisibilityTests(SimpleTestCase):
    def test_tasks_shows_new_future_repeat_and_avoids_duplicate_occurrences(self):
        tasks = [
            self.task('later', 'new-series', '2027-01-12'),
            self.task('first', 'new-series', '2026-12-29'),
            self.task('due-today', 'active-series', '2026-12-15'),
            self.task('next-after-today', 'active-series', '2026-12-16'),
            self.task('regular'),
        ]
        self.assertEqual(self.visible_ids(None, tasks), ['first', 'due-today', 'regular'])

    def test_planned_keeps_upcoming_occurrences(self):
        tasks = [
            self.task('first', 'new-series', '2026-12-29'),
            self.task('later', 'new-series', '2027-01-12'),
        ]
        self.assertEqual(self.visible_ids('planned', tasks), ['first', 'later'])

    def task(self, identifier, repeat_series_id=None, repeat_date=None):
        return SimpleNamespace(
            id=identifier, tags=[], view_order={}, repeat_series_id=repeat_series_id, repeat_date=repeat_date,
        )

    def visible_ids(self, task_filter, tasks):
        with (
            patch.object(task_list_fetcher, 'today', return_value=date(2026, 12, 15)),
            patch.object(task_list_fetcher, 'materialize_repeating_tasks'),
            patch.object(task_list_fetcher, 'points_for_today', return_value=Q(id__in=[])),
            patch.object(task_list_fetcher.Task, 'objects') as task_manager,
            patch.object(task_list_fetcher.Tags, 'objects') as tag_manager,
            patch.object(task_list_fetcher, 'TaskListFormatter') as formatter,
        ):
            queries = [task_manager.not_done.return_value, task_manager.planned.return_value]
            for query in queries:
                query.filter.return_value = tasks
            tag_manager.filter.return_value.values_list.return_value = []
            tag_manager.values_list.return_value = []
            formatter.side_effect = lambda visible, _: SimpleNamespace(format=lambda: [task.id for task in visible])
            result = task_list_fetcher.TaskListFetcher({'filter': task_filter, 'tag_names': []}, None).fetch()
            return result.data()['tasks']


class DailyPlanNotificationTests(SimpleTestCase):
    def test_untimed_tasks_are_included_after_timed_tasks(self):
        tasks = [
            SimpleNamespace(title='Untimed', from_time=None),
            SimpleNamespace(title='Early', from_time=time(7)),
            SimpleNamespace(title='Late', from_time=time(9)),
        ]
        message = self.send_plan(tasks, hour=6, minute=30)
        self.assertEqual(message.splitlines()[1:], [
            '07:00 · Early', '09:00 · Late', '', 'No time set', '• Untimed',
        ])

    def test_long_titles_are_not_truncated(self):
        title = 'Call electrician about wiring work in the kitchen'
        tasks = [SimpleNamespace(title=title, from_time=time(8, 30))]
        self.assertEqual(daily_plan_notification.Command._format_plan(tasks), f'08:30 · {title}')

    def test_plan_with_only_untimed_tasks_sends_at_eight(self):
        message = self.send_plan([SimpleNamespace(title='Untimed', from_time=None)], hour=8)
        self.assertIn('Untimed', message)

    def send_plan(self, tasks, hour, minute=0):
        now = datetime(2026, 12, 8, hour, minute, tzinfo=timezone.utc)
        with (
            patch.object(daily_plan_notification, 'TelegramClient') as telegram,
            patch.object(daily_plan_notification, 'materialize_repeating_tasks'),
            patch.object(daily_plan_notification, 'config', return_value='UTC'),
            patch.object(daily_plan_notification.timezone, 'now', return_value=now),
            patch.object(daily_plan_notification.Task.objects, 'not_done') as not_done,
        ):
            query = not_done.return_value.filter.return_value
            query.order_by.return_value = tasks
            daily_plan_notification.Command(stdout=StringIO())._send_daily_plan()
            not_done.return_value.filter.assert_called_once_with(due_date=now.date())
            query.exclude.assert_not_called()
            telegram.return_value.send.assert_called_once()
            return telegram.return_value.send.call_args.args[1]
