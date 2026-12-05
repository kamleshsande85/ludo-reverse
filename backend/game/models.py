from django.conf import settings
from django.db import models


def initial_pieces():
    return {color: [-1] * 4 for color in ('red', 'green', 'yellow', 'blue')}


class GameRoom(models.Model):
    code = models.CharField(max_length=6, unique=True, db_index=True)
    mode = models.CharField(max_length=16, default='reverse')
    created_at = models.DateTimeField(auto_now_add=True)
    started = models.BooleanField(default=False)
    turn = models.PositiveSmallIntegerField(default=0)
    dice = models.PositiveSmallIntegerField(null=True, blank=True)
    direction = models.CharField(max_length=8, default='forward')
    pieces = models.JSONField(default=initial_pieces)
    winner = models.CharField(max_length=8, blank=True)
    events = models.JSONField(default=list)
    last_rolls = models.JSONField(default=dict)
    powers = models.JSONField(default=dict)
    afk = models.JSONField(default=dict)
    creator_key = models.CharField(max_length=64)


class RoomPlayer(models.Model):
    room = models.ForeignKey(GameRoom, on_delete=models.CASCADE, related_name='players')
    name = models.CharField(max_length=24)
    color = models.CharField(max_length=8)
    key = models.CharField(max_length=64, unique=True)
    ready = models.BooleanField(default=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['room', 'color'], name='unique_room_color')]
