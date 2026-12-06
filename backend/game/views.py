import secrets
import string
from django.contrib.auth import authenticate, get_user_model
from django.db import IntegrityError, transaction
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework import status
from .models import GameRoom, RoomPlayer
from .engine import COLORS


def get_name(request):
    name = str(request.data.get('name', '')).strip()
    if not 1 <= len(name) <= 24:
        raise ValueError('Player name must be 1-24 characters')
    return name


def new_code():
    return ''.join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(6))


def authenticated_user(request):
    # Registered accounts are optional; guests never need a token.
    return request.user if request.user.is_authenticated else None


@api_view(['POST'])
@permission_classes([AllowAny])
def register(request):
    username = str(request.data.get('username', '')).strip()
    password = str(request.data.get('password', ''))
    if not 3 <= len(username) <= 24 or len(password) < 8:
        return Response({'detail': 'Username must be 3-24 characters and password at least 8'}, status=400)
    if get_user_model().objects.filter(username=username).exists():
        return Response({'detail': 'Username already exists'}, status=400)
    from django.contrib.auth.password_validation import validate_password
    from django.core.exceptions import ValidationError
    try:
        validate_password(password)
        user = get_user_model().objects.create_user(username=username, password=password)
    except (ValidationError, IntegrityError) as exc:
        return Response({'detail': 'Password not accepted or username already in use'}, status=400)
    token, _ = Token.objects.get_or_create(user=user)
    return Response({'token': token.key, 'username': user.username}, status=201)


@api_view(['POST'])
@permission_classes([AllowAny])
def login(request):
    user = authenticate(username=request.data.get('username', ''), password=request.data.get('password', ''))
    if not user:
        return Response({'detail': 'Invalid username or password'}, status=401)
    token, _ = Token.objects.get_or_create(user=user)
    return Response({'token': token.key, 'username': user.username})


@api_view(['POST'])
@permission_classes([AllowAny])
def create_room(request):
    try:
        name = get_name(request)
    except ValueError as exc:
        return Response({'detail': str(exc)}, status=400)
    mode = request.data.get('mode', 'reverse')
    if mode not in ('classic', 'reverse', 'madness'):
        return Response({'detail': 'Unsupported game mode'}, status=400)
    capacity = request.data.get('capacity', 4)
    if type(capacity) is not int or not 2 <= capacity <= len(COLORS):
        return Response({'detail': 'Choose 2–12 players'}, status=400)
    key = secrets.token_urlsafe(32)
    for _ in range(10):
        try:
            with transaction.atomic():
                room = GameRoom.objects.create(code=new_code(), mode=mode, capacity=capacity, creator_key=key, events=[f'{name} created room'])
                RoomPlayer.objects.create(room=room, name=name, color=COLORS[0], key=key, user=authenticated_user(request))
            return Response({'code': room.code, 'player_key': key}, status=201)
        except IntegrityError:
            continue
    return Response({'detail': 'Unable to allocate room'}, status=503)


@api_view(['POST'])
@permission_classes([AllowAny])
def join_room(request, code):
    try:
        name = get_name(request)
    except ValueError as exc:
        return Response({'detail': str(exc)}, status=400)
    with transaction.atomic():
        room = GameRoom.objects.select_for_update().filter(code=code.upper()).first()
        if room is None:
            return Response({'detail': 'Room does not exist'}, status=404)
        user = authenticated_user(request)
        if user:
            seats = list(room.players.filter(user=user)[:2])
            if len(seats) == 1:
                return Response({'code': room.code, 'player_key': seats[0].key, 'rejoined': True})
            if len(seats) > 1:
                return Response({'detail': 'Multiple seats linked to this account; use your original saved browser seat.'}, status=409)
        if room.started:
            return Response({'detail': 'Match has already started. Rejoin using your saved seat or sign in with the account used to join.'}, status=409)
        used = set(room.players.values_list('color', flat=True))
        available = next((c for c in COLORS[:room.capacity] if c not in used), None)
        if available is None:
            return Response({'detail': 'Room is full'}, status=409)
        key = secrets.token_urlsafe(32)
        RoomPlayer.objects.create(room=room, name=name, color=available, key=key, user=authenticated_user(request))
        room.events.append(f'{name} joined room')
        room.save(update_fields=['events'])
    return Response({'code': room.code, 'player_key': key}, status=201)
