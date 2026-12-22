from calendar import monthrange
from dataclasses import dataclass
from datetime import date, time, timedelta
from hashlib import sha256
from zoneinfo import ZoneInfo

from decouple import config
from django.utils import timezone

DAY = timedelta(days=1)
REPEATS = ('daily', 'weekdays', 'interval', 'weekly', 'monthly')
LAST_SCHEDULE_DATE = date(9997, 12, 31)


def today():
    return timezone.now().astimezone(ZoneInfo(config('NOTIFICATION_TIMEZONE', default='UTC'))).date()


def parse_date(value):
    try:
        day = date.fromisoformat(value)
        if day.isoformat() == value and 1900 <= day.year <= LAST_SCHEDULE_DATE.year:
            return day
    except (TypeError, ValueError):
        pass
    raise ValueError('Enter a date in YYYY-MM-DD format.')


def parse_time(value):
    try:
        result = time.fromisoformat(value)
        if result.tzinfo is None and result.microsecond == 0:
            return result
    except (TypeError, ValueError):
        pass
    raise ValueError('Enter a valid planned time.')


def validate_repeat(data):
    repeat = data.get('repeat')
    if repeat not in REPEATS:
        raise ValueError('Choose a repeat schedule.')

    fields = {'repeat': repeat, 'weekdays': [], 'weekday': None, 'month_day': None, 'interval': None}
    if repeat == 'weekdays':
        weekdays = data.get('weekdays')
        if not isinstance(weekdays, list) or not weekdays or any(type(d) is not int or not 0 <= d <= 6 for d in weekdays):
            raise ValueError('Choose at least one weekday.')
        fields['weekdays'] = sorted(set(weekdays))

    for kind, field, minimum, maximum in (
        ('weekly', 'weekday', 0, 6), ('monthly', 'month_day', 1, 31),
    ):
        value = data.get(field)
        if repeat == kind and value is not None:
            if type(value) is not int or not minimum <= value <= maximum:
                raise ValueError(f'Choose a value from {minimum} to {maximum} for {field.replace("_", " ")}.')
            fields[field] = value

    if repeat in ('interval', 'weekly', 'monthly'):
        interval = data.get('interval')
        if interval is None and repeat != 'interval':
            interval = 1
        if type(interval) is not int or not 1 <= interval <= 365:
            raise ValueError('Enter a repeat interval from 1 to 365.')
        fields['interval'] = interval
    return fields


def dates(start, end):
    while start <= end:
        yield start
        start += DAY


def archived_on(item):
    return item.revisions[-1].get('archived_on') if item.revisions else None


def rule_at(item, day):
    cutoff = archived_on(item)
    if cutoff and day.isoformat() >= cutoff:
        return None
    return next((rule for rule in reversed(item.revisions) if rule['effective'] <= day.isoformat()), None)


def week_start(day):
    return day - timedelta(days=(day.weekday() + 1) % 7)


def month_index(day):
    return day.year * 12 + day.month - 1


def next_scheduled_day(rule, day):
    repeat = rule['repeat']
    if repeat == 'daily':
        return day
    if repeat == 'weekdays':
        weekday = (day.weekday() + 1) % 7
        return day + timedelta(days=min((selected - weekday) % 7 for selected in rule['weekdays']))

    start = parse_date(rule['start_date'])
    interval = rule.get('interval') or 1
    if repeat == 'interval':
        return day + timedelta(days=(start - day).days % interval)
    if repeat == 'weekly':
        week = week_start(day)
        elapsed = (week - week_start(start)).days // 7
        weeks_until_due = -elapsed % interval
        if not weeks_until_due:
            return day
        offset = timedelta(weeks=weeks_until_due)
        return week + offset if offset <= LAST_SCHEDULE_DATE - week else None

    months_until_due = (month_index(start) - month_index(day)) % interval
    if not months_until_due:
        return day
    year, month = divmod(month_index(day) + months_until_due, 12)
    return date(year, month + 1, 1) if year <= LAST_SCHEDULE_DATE.year else None


def next_occurrence(item, day):
    cutoff = archived_on(item)
    if cutoff and day.isoformat() >= cutoff:
        return None
    for index, rule in enumerate(item.revisions):
        start = max(day, parse_date(rule['start_date']), parse_date(rule['effective']))
        end = LAST_SCHEDULE_DATE
        if index + 1 < len(item.revisions):
            end = parse_date(item.revisions[index + 1]['effective']) - DAY
        if cutoff:
            end = min(end, parse_date(cutoff) - DAY)
        if start <= end:
            candidate = next_scheduled_day(rule, start)
            if candidate is not None and candidate <= end:
                return candidate
    return None


@dataclass(frozen=True)
class Occurrence:
    item_id: str
    start: date
    end: date
    rule: dict

    @property
    def id(self):
        repeat = self.rule['repeat']
        unit = repeat if repeat in ('weekly', 'monthly') else 'day'
        key = f'points:{self.item_id}:{unit}:{self.start.isoformat()}'
        return sha256(key.encode()).hexdigest()[:24]

    @property
    def planned_date(self):
        repeat = self.rule['repeat']
        if repeat == 'weekly':
            weekday = self.rule['weekday']
            day = self.start + timedelta(days=weekday) if weekday is not None else None
        elif repeat == 'monthly':
            month_day = self.rule['month_day']
            day = self.start.replace(day=min(month_day, self.end.day)) if month_day is not None else None
        else:
            day = self.start
        if day is not None and day.isoformat() < self.rule['start_date']:
            return None
        return day


def occurrence_on(item, day, rule=None):
    rule = rule if rule is not None else rule_at(item, day)
    if rule is None or day.isoformat() < rule['start_date']:
        return None
    if next_scheduled_day(rule, day) != day:
        return None
    repeat = rule['repeat']
    if repeat == 'weekly':
        start = week_start(day)
        end = start + timedelta(days=6)
    elif repeat == 'monthly':
        start = day.replace(day=1)
        end = day.replace(day=monthrange(day.year, day.month)[1])
    else:
        start = end = day
    return Occurrence(item.id, start, end, rule)


def occurrences_between(item, start, end):
    result = {}
    for day in dates(start, end):
        occurrence = occurrence_on(item, day)
        if occurrence is not None:
            result[occurrence.id] = occurrence
    return result.values()


def current_occurrence(item, occurrence, day):
    """Use the latest settings for a period even when viewing an earlier day in it."""
    latest = occurrence_on(item, min(occurrence.end, max(occurrence.start, day)))
    return latest if latest is not None and latest.id == occurrence.id else occurrence
