from django.db import migrations, models
class Migration(migrations.Migration):
    dependencies = [('game','0003_gameroom_powers')]
    operations = [migrations.AddField(model_name='gameroom',name='afk',field=models.JSONField(default=dict))]
