import json

from django.db import migrations


def convert_history_changes_to_bson(apps, schema_editor):
    History = apps.get_model('Task', 'TaskHistory')
    connection = schema_editor.connection
    connection.ensure_connection()
    collection = connection.connection[History._meta.db_table]

    for event in collection.find({'changes': {'$type': 'string'}}):
        try:
            changes = json.loads(event['changes'])
        except (TypeError, ValueError):
            continue
        if isinstance(changes, dict):
            changes = [changes]
        if isinstance(changes, list):
            collection.update_one({'_id': event['_id']}, {'$set': {'changes': changes}})

    collection.create_index([('task_id', 1), ('occurred_at', -1)], name='task_history_task_time')


class Migration(migrations.Migration):
    dependencies = [('Task', '0005_task_history_and_schedule_change')]

    operations = [
        migrations.RunPython(convert_history_changes_to_bson, migrations.RunPython.noop),
    ]
