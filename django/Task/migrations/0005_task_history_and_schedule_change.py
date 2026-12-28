from django.db import migrations, models

import Task.models.task_history


def set_initial_schedule_date(apps, schema_editor):
    Task = apps.get_model('Task', 'Task')
    for task in Task.objects.all():
        updates = {'schedule_change_status': 'on_time'}
        if task.initial_due_date is None and task.due_date is not None:
            updates['initial_due_date'] = task.due_date
        Task.objects.filter(pk=task.pk).update(**updates)


class Migration(migrations.Migration):
    dependencies = [('Task', '0004_task_repeat_series')]

    operations = [
        migrations.SeparateDatabaseAndState(
            # MongoDB stores task fields dynamically; avoid Djongo's unsupported
            # SQL-style ALTER TABLE operations for adding those document fields.
            database_operations=[],
            state_operations=[
                migrations.AddField(
                    model_name='task',
                    name='initial_due_date',
                    field=models.DateField(blank=True, null=True),
                ),
                migrations.AddField(
                    model_name='task',
                    name='schedule_change_status',
                    field=models.CharField(
                        choices=[('on_time', 'On Time'), ('postponed', 'Postponed'), ('preponed', 'Preponed')],
                        default='on_time',
                        max_length=20,
                    ),
                ),
                migrations.CreateModel(
                    name='TaskHistory',
                    fields=[
                        ('id', models.CharField(default=Task.models.task_history.generate_history_id, editable=False, max_length=24, primary_key=True, serialize=False)),
                        ('task_id', models.CharField(db_index=True, max_length=24)),
                        ('task_title', models.CharField(blank=True, default='', max_length=255)),
                        ('event_type', models.CharField(db_index=True, max_length=40)),
                        ('source', models.CharField(default='user', max_length=30)),
                        ('changes', models.JSONField(default=list)),
                        ('occurred_at', models.DateTimeField(auto_now_add=True, db_index=True)),
                    ],
                    options={'ordering': ('occurred_at', 'id')},
                ),
            ],
        ),
        migrations.RunPython(set_initial_schedule_date, migrations.RunPython.noop),
    ]
