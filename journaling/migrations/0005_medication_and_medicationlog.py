# Generated manually for medication management

import data_security.models
import django.core.validators
import django.db.models.deletion
import django.utils.timezone
import uuid
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('journaling', '0004_journalentry_include_symptoms_and_more'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='Medication',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('name', data_security.models.EncryptedCharField(help_text='Medication name', max_length=200)),
                ('dosage', models.CharField(help_text='Dosage amount (e.g., 30mg, 0.5ml)', max_length=100)),
                ('form', models.CharField(choices=[('tablet', 'Tablet'), ('capsule', 'Capsule'), ('injection', 'Injection'), ('liquid', 'Liquid'), ('cream', 'Cream'), ('patch', 'Patch'), ('inhaler', 'Inhaler'), ('drops', 'Drops'), ('other', 'Other')], default='tablet', max_length=20)),
                ('frequency', models.CharField(choices=[('daily', 'Daily'), ('twice_daily', 'Twice Daily'), ('three_times_daily', 'Three Times Daily'), ('four_times_daily', 'Four Times Daily'), ('weekly', 'Weekly'), ('twice_weekly', 'Twice Weekly'), ('monthly', 'Monthly'), ('as_needed', 'As Needed')], default='daily', max_length=30)),
                ('times', models.JSONField(default=list, help_text="Times to take medication (e.g., ['08:00', '20:00'])")),
                ('days_of_week', models.JSONField(blank=True, help_text='Days of week (0=Monday, 6=Sunday) for weekly medications', null=True)),
                ('instructions', data_security.models.EncryptedTextField(blank=True, help_text="Special instructions (e.g., 'Take with food')")),
                ('prescriber_name', data_security.models.EncryptedCharField(blank=True, help_text='Doctor or prescriber name', max_length=200)),
                ('prescription_date', models.DateField(blank=True, help_text='Date medication was prescribed', null=True)),
                ('start_date', models.DateField(help_text='When to start taking this medication')),
                ('end_date', models.DateField(blank=True, help_text='When to stop taking this medication (if applicable)', null=True)),
                ('is_active', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='medications', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'verbose_name': 'Medication',
                'verbose_name_plural': 'Medications',
                'db_table': 'medication',
                'ordering': ['-created_at'],
            },
        ),
        migrations.CreateModel(
            name='MedicationLog',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('log_type', models.CharField(choices=[('dose_taken', 'Dose Taken'), ('dose_missed', 'Dose Missed'), ('side_effect', 'Side Effect'), ('effectiveness', 'Effectiveness Rating')], max_length=20)),
                ('scheduled_time', models.DateTimeField(blank=True, help_text='When the dose was supposed to be taken', null=True)),
                ('actual_time', models.DateTimeField(default=django.utils.timezone.now, help_text='When the dose was actually taken or logged')),
                ('notes', data_security.models.EncryptedTextField(blank=True, help_text='Additional notes about this log entry')),
                ('side_effect_description', data_security.models.EncryptedTextField(blank=True, help_text='Description of the side effect')),
                ('side_effect_severity', models.PositiveIntegerField(blank=True, help_text='Severity of side effect (1-10)', null=True, validators=[django.core.validators.MinValueValidator(1), django.core.validators.MaxValueValidator(10)])),
                ('side_effect_duration', models.CharField(blank=True, help_text="Duration of side effect (e.g., '2 hours', '1 day')", max_length=100)),
                ('effectiveness_rating', models.PositiveIntegerField(blank=True, help_text='How effective the medication is (1-10)', null=True, validators=[django.core.validators.MinValueValidator(1), django.core.validators.MaxValueValidator(10)])),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('medication', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='logs', to='journaling.medication')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='medication_logs', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'verbose_name': 'Medication Log',
                'verbose_name_plural': 'Medication Logs',
                'db_table': 'medication_log',
                'ordering': ['-actual_time'],
            },
        ),
        migrations.AddIndex(
            model_name='medication',
            index=models.Index(fields=['user', 'is_active'], name='medication_user_id_2a8b4a_idx'),
        ),
        migrations.AddIndex(
            model_name='medication',
            index=models.Index(fields=['start_date', 'end_date'], name='medication_start_d_8c4f2a_idx'),
        ),
        migrations.AddIndex(
            model_name='medicationlog',
            index=models.Index(fields=['medication', 'log_type'], name='medication_log_medicat_5a8b4a_idx'),
        ),
        migrations.AddIndex(
            model_name='medicationlog',
            index=models.Index(fields=['user', 'actual_time'], name='medication_log_user_id_7c4f2a_idx'),
        ),
        migrations.AddIndex(
            model_name='medicationlog',
            index=models.Index(fields=['log_type', 'actual_time'], name='medication_log_log_typ_9c4f2a_idx'),
        ),
    ]
