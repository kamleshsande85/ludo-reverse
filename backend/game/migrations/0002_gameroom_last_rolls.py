from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [('game', '0001_initial')]
    operations = [
        migrations.AddField(model_name='gameroom', name='last_rolls', field=models.JSONField(default=dict)),
    ]
