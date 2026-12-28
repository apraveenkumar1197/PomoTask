import json

from django.db import migrations


NULLABLE_TEXT_FIELDS = {
    'description', 'cancellation_reason', 'goal', 'due_date', 'from_time',
    'to_time', 'reminder_date_time', 'my_day_date',
}


def normalise(field, value):
    if field == 'tags':
        if value is None or value == '':
            return []
        if isinstance(value, list):
            return sorted(value, key=str)
    if value == '' and field in NULLABLE_TEXT_FIELDS:
        return None
    return value


def clean_history_changes(apps, schema_editor):
    History = apps.get_model('Task', 'TaskHistory')
    connection = schema_editor.connection
    connection.ensure_connection()
    collection = connection.connection[History._meta.db_table]

    for event in collection.find({}):
        changes = event.get('changes', [])
        if isinstance(changes, str):
            try:
                changes = json.loads(changes)
            except (TypeError, ValueError):
                continue
        if isinstance(changes, dict):
            changes = [changes]
        if not isinstance(changes, list):
            continue

        cleaned = []
        for change in changes:
            if not isinstance(change, dict):
                continue
            field = change.get('field')
            if not field or field == 'initial_due_date':
                continue
            previous = normalise(field, change.get('from'))
            current = normalise(field, change.get('to'))
            if previous != current:
                cleaned.append({'field': field, 'from': previous, 'to': current})

        if event.get('changes') != cleaned:
            collection.update_one({'_id': event['_id']}, {'$set': {'changes': cleaned}})


class Migration(migrations.Migration):
    dependencies = [('Task', '0006_normalise_task_history_changes')]

    operations = [
        migrations.RunPython(clean_history_changes, migrations.RunPython.noop),
    ]
