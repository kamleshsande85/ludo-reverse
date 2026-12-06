from django.db import migrations, models
class Migration(migrations.Migration):
    dependencies = [('game','0006_gameroom_series')]
    operations = [migrations.AddField(model_name='gameroom',name='capacity',field=models.PositiveSmallIntegerField(default=4))]
