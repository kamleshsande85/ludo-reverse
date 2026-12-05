from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from game.models import GameRoom


class RoomAPITests(APITestCase):
    def test_create_and_join_room(self):
        created = self.client.post('/api/rooms/', {'name': 'Alice', 'mode': 'reverse'}, format='json')
        self.assertEqual(created.status_code, 201)
        self.assertEqual(len(created.data['code']), 6)
        joined = self.client.post(f"/api/rooms/{created.data['code']}/join/", {'name': 'Bob'}, format='json')
        self.assertEqual(joined.status_code, 201)
        self.assertEqual(GameRoom.objects.get(code=created.data['code']).players.count(), 2)
        self.assertNotEqual(created.data['player_key'], joined.data['player_key'])

    def test_invalid_name_and_room(self):
        self.assertEqual(self.client.post('/api/rooms/', {'name': ''}, format='json').status_code, 400)
        self.assertEqual(self.client.post('/api/rooms/XXXXXX/join/', {'name': 'Bob'}, format='json').status_code, 404)

    def test_guest_room_capacity(self):
        response = self.client.post('/api/rooms/', {'name': 'One'}, format='json')
        code = response.data['code']
        for name in ('Two', 'Three', 'Four'):
            self.assertEqual(self.client.post(f'/api/rooms/{code}/join/', {'name': name}, format='json').status_code, 201)
        self.assertEqual(self.client.post(f'/api/rooms/{code}/join/', {'name': 'Five'}, format='json').status_code, 409)


class AccountAPITests(APITestCase):
    def test_register_login(self):
        name, password = 'LudoPlayer42', 'Safe-Passphrase-4512'
        response = self.client.post('/api/auth/register/', {'username': name, 'password': password}, format='json')
        self.assertEqual(response.status_code, 201)
        self.assertTrue(get_user_model().objects.filter(username=name).exists())
        login = self.client.post('/api/auth/login/', {'username': name, 'password': password}, format='json')
        self.assertEqual(login.status_code, 200)
        self.assertEqual(response.data['token'], login.data['token'])
