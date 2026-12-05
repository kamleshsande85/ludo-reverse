# Generated from the initial Ludo Reverse schema.
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models
import game.models


class Migration(migrations.Migration):
    initial = True
    dependencies = [migrations.swappable_dependency(settings.AUTH_USER_MODEL)]

    operations = [
        migrations.CreateModel(
            name='GameRoom',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('code', models.CharField(db_index=True, max_length=6, unique=True)),
                ('mode', models.CharField(default='reverse', max_length=16)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('started', models.BooleanField(default=False)),
                ('turn', models.PositiveSmallIntegerField(default=0)),
                ('dice', models.PositiveSmallIntegerField(blank=True, null=True)),
                ('direction', models.CharField(default='forward', max_length=8)),
                ('pieces', models.JSONField(default=game.models.initial_pieces)),
                ('winner', models.CharField(blank=True, max_length=8)),
                ('events', models.JSONField(default=list)),
                ('creator_key', models.CharField(max_length=64)),
            ],
        ),
        migrations.CreateModel(
            name='RoomPlayer',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=24)),
                ('color', models.CharField(max_length=8)),
                ('key', models.CharField(max_length=64, unique=True)),
                ('ready', models.BooleanField(default=False)),
                ('room', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='players', to='game.gameroom')),
                ('user', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to=settings.AUTH_USER_MODEL)),
            ],
        ),
        migrations.AddConstraint(
            model_name='roomplayer',
            constraint=models.UniqueConstraint(fields=('room', 'color'), name='unique_room_color'),
        ),
    ]
