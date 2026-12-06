from django.conf import settings
from django.db import models
from django.utils import timezone


def initial_pieces(colors=None):
    return {color: [-1] * 4 for color in (colors or ('red', 'green', 'yellow', 'blue'))}


class GameRoom(models.Model):
    code = models.CharField(max_length=6, unique=True, db_index=True)
    capacity = models.PositiveSmallIntegerField(default=4)
    mode = models.CharField(max_length=16, default='reverse')
    created_at = models.DateTimeField(auto_now_add=True)
    started = models.BooleanField(default=False)
    turn = models.PositiveSmallIntegerField(default=0)
    dice = models.PositiveSmallIntegerField(null=True, blank=True)
    direction = models.CharField(max_length=8, default='forward')
    pieces = models.JSONField(default=initial_pieces)
    winner = models.CharField(max_length=8, blank=True)
    events = models.JSONField(default=list)
    event_times = models.JSONField(default=list)
    last_rolls = models.JSONField(default=dict)
    powers = models.JSONField(default=dict)
    afk = models.JSONField(default=dict)
    series = models.JSONField(default=dict)
    creator_key = models.CharField(max_length=64)

    def save(self, *args, **kwargs):
        fields = kwargs.get('update_fields')
        if fields is None or 'events' in fields:
            times = list(self.event_times or [])
            # Legacy history has no reliable timestamp; do not fabricate it.
            if self.pk and len(times) < len(self.events):
                old = type(self).objects.filter(pk=self.pk).values_list('events', flat=True).first() or []
                times.extend([None] * max(0, min(len(old),len(self.events)) - len(times)))
            times.extend([timezone.now().isoformat()] * max(0, len(self.events)-len(times)))
            self.event_times = times[:len(self.events)]
            if fields is not None:
                kwargs['update_fields'] = set(fields) | {'event_times'}
        super().save(*args, **kwargs)


class RoomPlayer(models.Model):
    room = models.ForeignKey(GameRoom, on_delete=models.CASCADE, related_name='players')
    name = models.CharField(max_length=24)
    color = models.CharField(max_length=8)
    key = models.CharField(max_length=64, unique=True)
    ready = models.BooleanField(default=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['room', 'color'], name='unique_room_color')]
