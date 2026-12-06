from django.db import migrations, models
class Migration(migrations.Migration):
    dependencies = [('game','0005_gameroom_event_times')]
    operations = [migrations.AddField(model_name='gameroom',name='series',field=models.JSONField(default=dict))]
