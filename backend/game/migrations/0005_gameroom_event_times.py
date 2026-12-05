from django.db import migrations, models
class Migration(migrations.Migration):
    dependencies = [('game','0004_gameroom_afk')]
    operations = [migrations.AddField(model_name='gameroom',name='event_times',field=models.JSONField(default=list))]
