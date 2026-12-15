export const REPEAT_OPTIONS = [
    { value: 'never', label: 'Never' },
    { value: 'daily', label: 'Every day' },
    { value: 'weekdays', label: 'Selected weekdays' },
    { value: 'interval', label: 'Every N days' },
    { value: 'weekly', label: 'Every week' },
    { value: 'monthly', label: 'Every month' },
] as const;

export type Repeat = Exclude<(typeof REPEAT_OPTIONS)[number]['value'], 'never'>;
export const WEEKDAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];

export type RepeatSettings = {
    repeat: Repeat;
    interval: number | null;
    weekdays: number[];
    weekday: number | null;
    month_day: number | null;
};

export type RepeatDraft = Omit<RepeatSettings, 'repeat' | 'interval' | 'month_day'> & {
    repeat: Repeat | 'never';
    interval: string;
    month_day: string;
};

export const INTERVAL_LABEL = {
    interval: 'Days between occurrences',
    weekly: 'Weeks between occurrences',
    monthly: 'Months between occurrences',
};

export function repeatDraft(settings?: RepeatSettings | null): RepeatDraft {
    return {
        repeat: settings?.repeat ?? 'never',
        interval: String(settings?.interval ?? (settings?.repeat === 'interval' ? 3 : 1)),
        weekdays: settings?.weekdays ?? [],
        weekday: settings?.weekday ?? null,
        month_day: settings?.month_day?.toString() ?? '',
    };
}

export function repeatPayload(value: RepeatDraft): RepeatSettings | null {
    if (value.repeat === 'never') return null;
    const interval = value.repeat in INTERVAL_LABEL ? Number(value.interval) : null;
    if (interval !== null && (!/^\d+$/.test(value.interval.trim()) || interval < 1 || interval > 365)) {
        throw new Error('Enter a repeat interval from 1 to 365.');
    }
    const monthDay = value.repeat === 'monthly' ? value.month_day.trim() : '';
    const day = monthDay ? Number(monthDay) : null;
    if (day !== null && (!/^\d+$/.test(monthDay) || day < 1 || day > 31)) {
        throw new Error('Enter a day of the month from 1 to 31.');
    }
    if (value.repeat === 'weekdays' && !value.weekdays.length) {
        throw new Error('Choose at least one weekday.');
    }
    return {
        repeat: value.repeat, interval, weekdays: value.weekdays,
        weekday: value.weekday, month_day: day,
    };
}
