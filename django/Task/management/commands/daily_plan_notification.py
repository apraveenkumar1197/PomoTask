from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from decouple import config
from django.core.management import BaseCommand, CommandError
from django.db import connections
from django.utils import timezone

from Task.clients.telegram_client import TelegramClient
from Task.models import Task
from Task.services.task_repeat import materialize_repeating_tasks

DEFAULT_SEND_TIME = time(8, 0)
LEAD_TIME = timedelta(minutes=30)
MAX_TITLE_WIDTH = 30


class Command(BaseCommand):
    help = ("Sends today's unfinished tasks to Telegram as a table, at 08:00 or "
            "30 minutes before the earliest planned start, whichever is earlier")

    def add_arguments(self, parser):
        mode = parser.add_mutually_exclusive_group()
        mode.add_argument('--send-now', action='store_true',
                          help="Send today's plan immediately, regardless of the scheduled time.")
        mode.add_argument('--dry-run', action='store_true',
                          help='Show the task count and scheduled send time without contacting Telegram.')

    def handle(self, *args, **options):
        try:
            self._send_daily_plan(send_now=options['send_now'], dry_run=options['dry_run'])
        finally:
            # See remainder_notification_sender: djongo's close() crashes under pymongo 4.
            connections['default'].connection = None

    def _send_daily_plan(self, send_now=False, dry_run=False):
        telegram = TelegramClient()
        if not telegram.is_configured():
            message = 'TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID is missing.'
            if send_now:
                raise CommandError(message)
            self.stdout.write(message)
            if not dry_run:
                return

        # due_date / from_time are wall-clock values entered by the user, so "today"
        # and "08:00" must be evaluated in their timezone, not the server's (UTC).
        tz = ZoneInfo(config('NOTIFICATION_TIMEZONE', default='UTC'))
        now = timezone.now().astimezone(tz).replace(second=0, microsecond=0)

        materialize_repeating_tasks(now.date(), now.date(), catch_up=True)
        tasks = list(Task.objects.not_done()
                     .filter(due_date=now.date())
                     .order_by('from_time'))
        print(f"Tasks count :: #{len(tasks)}")
        if not tasks:
            if send_now or dry_run:
                self.stdout.write(f'No unfinished tasks due on {now.date()} ({tz.key}).')
            return

        tasks.sort(key=lambda task: task.from_time is None)
        send_at = self._send_at(now.date(), tasks[0].from_time, tz)
        if dry_run:
            self.stdout.write(f'{len(tasks)} task(s) due on {now.date()} ({tz.key}).')
            self.stdout.write(f'Current time: {now:%H:%M}. Scheduled send: {send_at:%H:%M}.')
            return

        # Run every minute from cron; only act in the minute the digest is due.
        if not send_now and now != send_at:
            return

        if not telegram.send(f"Plan for {now.strftime('%a, %d %b')}", self._table(tasks), monospace=True):
            raise CommandError('Telegram rejected the daily plan or the request failed.')
        self.stdout.write(f'Sent daily plan with {len(tasks)} task(s)')

    @staticmethod
    def _send_at(day, first_start, tz):
        default = datetime.combine(day, DEFAULT_SEND_TIME, tzinfo=tz)
        if first_start is None:
            return default
        before_first = datetime.combine(day, first_start, tzinfo=tz) - LEAD_TIME
        midnight = datetime.combine(day, time(0, 0), tzinfo=tz)
        return max(min(default, before_first), midnight).replace(second=0, microsecond=0)

    @staticmethod
    def _table(tasks):
        def title(task):
            t = ' '.join(task.title.strip().splitlines())
            return t if len(t) <= MAX_TITLE_WIDTH else t[:MAX_TITLE_WIDTH - 1] + '…'

        width = max(len('Task'), *(len(title(t)) for t in tasks))
        lines = [f"{'Task'.ljust(width)}  Start"]
        lines += [f"{title(t).ljust(width)}  {t.from_time.strftime('%H:%M') if t.from_time else ''}" for t in tasks]
        return '\n'.join(lines)
