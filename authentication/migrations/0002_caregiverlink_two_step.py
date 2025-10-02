from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('authentication', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='caregiverlink',
            name='caregiver_approved_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='caregiverlink',
            name='patient_confirmed_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]


