from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from game.models import GameRoom,RoomPlayer

class RejoinTests(TestCase):
    def test_account_can_reclaim_started_room_but_guest_cannot(self):
        user=get_user_model().objects.create_user(username='rejoinuser',password='testpass123')
        room=GameRoom.objects.create(code='ABC123',creator_key='host',started=True)
        RoomPlayer.objects.create(room=room,user=user,name='Original',color='red',key='original-secret')
        c=APIClient()
        self.assertEqual(c.post('/api/rooms/ABC123/join/',{'name':'Original'},format='json').status_code,409)
        c.force_authenticate(user=user)
        r=c.post('/api/rooms/ABC123/join/',{'name':'Original'},format='json')
        self.assertEqual(r.status_code,200)
        self.assertEqual(r.data['player_key'],'original-secret')
        self.assertEqual(room.players.count(),1)
