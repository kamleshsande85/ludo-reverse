from django.db import migrations, models
class Migration(migrations.Migration):
    dependencies = [('game','0002_gameroom_last_rolls')]
    operations = [migrations.AddField(model_name='gameroom',name='powers',field=models.JSONField(default=dict))]
