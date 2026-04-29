from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("plans", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="businessplan",
            name="full_text",
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name="planversion",
            name="ai_model",
            field=models.CharField(blank=True, max_length=128),
        ),
        migrations.AddField(
            model_name="planversion",
            name="prompt_text",
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name="planversion",
            name="response_text",
            field=models.TextField(blank=True),
        ),
    ]
