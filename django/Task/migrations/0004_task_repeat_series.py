from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('Task', '0003_task_view_order')]

    operations = [
        migrations.CreateModel(
            name='TaskRepeatSeries',
            fields=[
                ('id', models.CharField(max_length=24, primary_key=True, serialize=False)),
                ('revisions', models.JSONField(default=list)),
                ('task_defaults', models.JSONField(default=dict)),
                ('materialized_through', models.CharField(blank=True, max_length=10, null=True)),
            ],
        ),
        # Djongo treats absent optional fields as null, so legacy tasks need no backfill.
        migrations.SeparateDatabaseAndState(
            state_operations=[
                migrations.AddField(
                    model_name='task', name='repeat_series_id',
                    field=models.CharField(blank=True, max_length=24, null=True),
                ),
                migrations.AddField(
                    model_name='task', name='repeat_date',
                    field=models.CharField(blank=True, max_length=10, null=True),
                ),
            ],
        ),
    ]
