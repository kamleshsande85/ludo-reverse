from django.test import TestCase
from game.models import GameRoom
class ActivityTimeTests(TestCase):
    def test_append_preserves_original_timestamp(self):
        r=GameRoom.objects.create(code='TIM123',creator_key='test',events=['Created'])
        first=r.event_times[0]
        self.assertIsNotNone(first)
        r.events.append('Rolled')
        r.save(update_fields=['events'])
        r.refresh_from_db()
        self.assertEqual(len(r.event_times),2)
        self.assertEqual(r.event_times[0],first)
        self.assertIsNotNone(r.event_times[1])
