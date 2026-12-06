import asyncio
import time
import json
import secrets
from urllib.parse import parse_qs
from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer
from django.db import transaction
from .models import GameRoom, RoomPlayer
from .engine import COLORS, legal_moves, apply_move, star_bonus, geometry
from . import powers as pw
from . import afk, series
from .models import initial_pieces


class GameConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self):
        self.code = self.scope['url_route']['kwargs']['code']
        query = parse_qs(self.scope['query_string'].decode('utf-8'))
        self.player_key = (query.get('key') or [''])[0]
        if not self.player_key or not await self.is_player():
            await self.close(code=4403)
            return
        self.group = f'ludo_{self.code}'
        await self.channel_layer.group_add(self.group, self.channel_name)
        await self.accept()
        self.clock_task = asyncio.create_task(self.clock_loop())
        await self.channel_layer.group_send(self.group, {'type': 'broadcast_state'})

    async def disconnect(self, code):
        if hasattr(self, 'clock_task'):
            self.clock_task.cancel()
        if hasattr(self, 'group'):
            await self.channel_layer.group_discard(self.group, self.channel_name)

    async def clock_loop(self):
        while True:
            await asyncio.sleep(1)
            if await self.tick():
                await self.channel_layer.group_send(self.group, {'type': 'broadcast_state'})

    @database_sync_to_async
    def tick(self):
        with transaction.atomic():
            room = GameRoom.objects.select_for_update().get(code=self.code)
            return self.expire_room(room)

    def expire_room(self, room):
        if room.mode != 'madness' or not room.started or room.winner:
            return False
        now = time.time()
        if not room.afk:
            room.afk = afk.fresh(now)
            room.save(update_fields=['afk'])
            return True
        if not room.afk['deadline']:
            colors = list(room.players.order_by('id').values_list('color',flat=True))
            if afk.cooldown_tick(room.afk, colors, now, room.events):
                room.save(update_fields=['afk','events'])
                return True
            return False
        if now < room.afk['deadline']:
            return False
        colors = list(room.players.order_by('id').values_list('color',flat=True))
        ps = room.powers or pw.fresh()
        s = series.ensure(room, colors)
        series.add(s, colors[room.turn], 'timeouts')
        room.turn, events = afk.expire(room.afk, ps, room.pieces, colors, room.turn, now, secrets.randbelow(6)+1)
        room.powers = ps
        room.dice = None
        room.direction = 'forward'
        room.events.extend(events)
        room.save(update_fields=['afk','powers','pieces','turn','dice','direction','events','series'])
        return True

    @database_sync_to_async
    def is_player(self):
        return RoomPlayer.objects.filter(room__code=self.code, key=self.player_key).exists()

    @database_sync_to_async
    def snapshot(self):
        room = GameRoom.objects.get(code=self.code)
        power_state = room.powers or pw.fresh()
        s = series.ensure(room, list(room.players.order_by('id').values_list('color',flat=True)))
        return {'capacity': room.capacity, 'series': s, 'afk': room.afk or afk.fresh(), 'server_now': time.time(), 'powers': power_state, 'players': [{'name': p.name, 'color': p.color, 'ready': p.ready} for p in room.players.order_by('id')],
                'self_color': next((p.color for p in room.players.all() if secrets.compare_digest(p.key, self.player_key)), None), 'is_host': secrets.compare_digest(room.creator_key, self.player_key), 'mode': room.mode, 'started': room.started, 'turn': room.turn, 'dice': room.dice,
                'direction': room.direction, 'pieces': room.pieces, 'winner': room.winner or None,
                'legal_forward': pw.legal(power_state, room.pieces, room.players.order_by('id')[room.turn].color, room.dice, 'forward') if room.dice is not None else [],
                'legal_backward': pw.legal(power_state, room.pieces, room.players.order_by('id')[room.turn].color, room.dice, 'backward') if room.dice is not None and room.mode in ('reverse', 'madness') else [],
                'rolls': room.last_rolls,
                'roll_versions': {color: next((i+1 for i in range(len(room.events)-1,-1,-1) if room.events[i].startswith(f'@roll:{color}:')), 0) for color in COLORS},
                'events': [x for x in room.events if not x.startswith('@roll:')][::-1],
                'event_times': [(room.event_times[i] if i < len(room.event_times) else None) for i,x in enumerate(room.events) if not x.startswith('@roll:')][::-1]}

    async def broadcast_state(self, event):
        await self.send_json({'type': 'state', 'state': await self.snapshot()})

    async def receive_json(self, content, **kwargs):
        if not isinstance(content, dict):
            return
        if content.get('type') == 'voice':
            await self.relay_voice(content)
            return
        try:
            result = await self.mutate(content)
        except (ValueError, GameRoom.DoesNotExist) as exc:
            await self.send_json({'type': 'error', 'message': str(exc)})
            return
        if isinstance(result, dict):
            await self.channel_layer.group_send(self.group, {'type': 'chat_preview', **result})
        await self.send_json({'type': 'ack', 'action': content.get('type')})
        await self.channel_layer.group_send(self.group, {'type': 'broadcast_state'})

    async def chat_preview(self, event):
        await self.send_json({'type': 'chat_preview', 'color': event['color'], 'message': event['message'], 'id': event['id']})

    @database_sync_to_async
    def voice_identity(self):
        return RoomPlayer.objects.filter(room__code=self.code, key=self.player_key).values_list('color', flat=True).first()

    async def relay_voice(self, data):
        kind = data.get('kind')
        target = data.get('target')
        payload = data.get('payload')
        if kind not in ('join', 'leave', 'hello', 'offer', 'answer', 'ice'):
            return
        if kind in ('offer', 'answer', 'ice', 'hello') and target not in COLORS:
            return
        if kind in ('join', 'leave'):
            target, payload = None, None
        if kind in ('offer', 'answer'):
            if not isinstance(payload, dict) or payload.get('type') != kind or not isinstance(payload.get('sdp'), str) or len(payload['sdp']) > 65536:
                return
            # Allow audio and optional video, not arbitrary data channels.
            if any(line.startswith('m=') and not line.startswith(('m=audio ', 'm=video ')) for line in payload['sdp'].splitlines()):
                return
        if kind == 'ice' and (not isinstance(payload, dict) or len(json.dumps(payload)) > 3000):
            return
        if kind == 'hello':
            payload = None
        color = await self.voice_identity()
        if not color or target == color:
            return
        import time
        now = time.monotonic()
        self.voice_times = [t for t in getattr(self, 'voice_times', []) if now - t < 10]
        if len(self.voice_times) >= 120:
            return
        self.voice_times.append(now)
        await self.channel_layer.group_send(self.group, {'type': 'voice_signal', 'sender': color, 'target': target, 'kind': kind, 'payload': payload})
        if kind in ('join','leave'):
            await self.record_media('joined room call' if kind == 'join' else 'left room call')
            await self.channel_layer.group_send(self.group, {'type': 'broadcast_state'})

    @database_sync_to_async
    def record_media(self, label):
        with transaction.atomic():
            room = GameRoom.objects.select_for_update().get(code=self.code)
            player = RoomPlayer.objects.get(room=room,key=self.player_key)
            room.events.append(f'{player.name} {label}')
            room.save(update_fields=['events'])

    async def voice_signal(self, event):
        color = await self.voice_identity()
        if color and color != event['sender'] and (event['target'] is None or event['target'] == color):
            await self.send_json({'type': 'voice', 'kind': event['kind'], 'from': event['sender'], 'payload': event['payload']})

    @database_sync_to_async
    def mutate(self, data):
        kind = data.get('type')
        if kind not in ('ready', 'start', 'roll', 'move', 'chat', 'power', 'media_activity', 'resume', 'rematch_ready', 'rematch'):
            raise ValueError('Unsupported action')
        with transaction.atomic():
            room = GameRoom.objects.select_for_update().get(code=self.code)
            player = RoomPlayer.objects.select_for_update().get(room=room, key=self.player_key)
            players = list(room.players.order_by('id'))
            power_state = room.powers or pw.fresh()
            active = [p.color for p in players]
            s = series.ensure(room, active)
            if kind in ('rematch_ready','rematch'):
                if not room.started or not room.winner:
                    raise ValueError('Finish this match first')
                if data.get('round') != s['round']:
                    raise ValueError('Round changed; refresh your result')
                if kind == 'rematch_ready':
                    if player.color not in s['ready']:
                        s['ready'].append(player.color)
                        room.events.append(f'{player.name} is ready for next game')
                    room.save(update_fields=['series','events'])
                    return
                if room.creator_key != player.key or not all(c in s['ready'] for c in active):
                    raise ValueError('Host can start when everyone is ready')
                series.reset(s, active)
                room.pieces = initial_pieces(active if len(active)>4 else None)
                room.winner = ''
                room.turn = (s['round']-1) % len(players)
                room.dice = None
                room.direction = 'forward'
                room.last_rolls = {}
                room.powers = pw.fresh()
                room.afk = afk.fresh(time.time()) if room.mode == 'madness' else afk.fresh()
                room.events.append(f'Round {s["round"]} started')
                room.save(update_fields=['series','pieces','winner','turn','dice','direction','last_rolls','powers','afk','events'])
                return
            if kind == 'media_activity':
                label = {'camera_on':'enabled camera','camera_off':'disabled camera','mic_on':'unmuted microphone','mic_off':'muted microphone'}.get(data.get('action'))
                if not label:
                    raise ValueError('Invalid media activity')
                room.events.append(f'{player.name} {label}')
                room.save(update_fields=['events'])
                return
            if kind == 'chat':
                message = data.get('message')
                if not isinstance(message, str) or not 1 <= len(message.strip()) <= 160:
                    raise ValueError('Message must be 1-160 characters')
                room.events = (room.events + [f'{player.name}: {message.strip()}'])
                room.save(update_fields=['events'])
                return {'color': player.color, 'message': message.strip(), 'id': secrets.token_hex(8)}
            if kind == 'ready':
                if room.started:
                    raise ValueError('Match has already started')
                player.ready = bool(data.get('ready'))
                player.save(update_fields=['ready'])
                room.events.append(f'{player.name} is {"ready" if player.ready else "not ready"}')
                room.save(update_fields=['events'])
                return
            if kind == 'start':
                if room.started or room.creator_key != player.key:
                    raise ValueError('Only the room creator can start a match')
                if len(players) < 2 or not all(p.ready for p in players):
                    raise ValueError('At least two ready players required')
                room.series = series.fresh(active)
                room.pieces = initial_pieces(active if len(active)>4 else None)
                room.started = True
                room.turn = 0
                room.events.append('Match started')
                room.last_rolls = {}
                room.powers = pw.fresh()
                room.afk = afk.fresh(time.time()) if room.mode == 'madness' else afk.fresh()
                room.save(update_fields=['started', 'turn', 'events', 'last_rolls', 'powers', 'afk', 'series', 'pieces'])
                return
            if not room.started or room.winner:
                raise ValueError('Match is not active')
            if room.mode == 'madness':
                if self.expire_room(room):
                    return
                if kind == 'resume':
                    if player.color in room.afk['inactive']:
                        if room.afk.setdefault('wait', {}).get(player.color, 0) > 0:
                            raise ValueError('Wait for three skipped turns before resuming')
                        room.afk['inactive'].remove(player.color)
                        room.afk['wait'].pop(player.color, None)
                        room.afk['misses'][player.color] = 0
                        if not room.afk['deadline']:
                            room.turn = active.index(player.color)
                            afk.schedule(room.afk, active, room.turn, time.time())
                        room.events.append(f'{player.name} resumed gameplay')
                        room.save(update_fields=['afk','turn','events'])
                    return
                if player.color in room.afk['inactive']:
                    raise ValueError('Resume before playing')
            elif kind == 'resume':
                return
            turn_player = players[room.turn]
            if not secrets.compare_digest(turn_player.key, player.key):
                raise ValueError('Not your turn')
            if kind == 'power':
                if room.mode != 'madness':
                    raise ValueError('Powers are only available in Madness mode')
                before = {k:list(v) for k,v in room.pieces.items()}
                room.dice = pw.activate(power_state, room.pieces, player.color, data.get('power'), data.get('token'), data.get('target'), data.get('target_index'), room.dice, active, secrets.choice)
                series.add(s, player.color, 'powers')
                series.add(s, player.color, 'captures', sum(1 for other in active if other != player.color for i,pos in enumerate(before[other]) if pos >= 0 and room.pieces[other][i] == -1))
                room.powers = power_state
                room.events = (room.events + [f"{player.name} used {data.get('power')}"])
                room.save(update_fields=['dice','pieces','powers','events','series'])
                return
            if kind == 'roll':
                if room.dice is not None:
                    raise ValueError('Finish the current move first')
                # Dice is generated securely on the server, never by the client.
                series.add(s, player.color, 'rolls')
                room.dice = secrets.randbelow(6) + 1
                star = pw.begin_star_roll(power_state, player.color)
                room.direction = 'forward'
                room.events.append(f'{player.name} rolled {room.dice}')
                room.events.append(f'@roll:{player.color}:{room.dice}')
                room.last_rolls = {**room.last_rolls, player.color: room.dice}
                if star:
                    room.events.append(f'{player.name} applied ★{star}: {room.dice} + {star} = {room.dice+star} movement')
                # A player may choose a reverse move even if forward has no legal moves.
                directions = ('forward', 'backward') if room.mode in ('reverse', 'madness') else ('forward',)
                possible = any(pw.legal(power_state, room.pieces, player.color, room.dice, d) for d in directions)
                if not possible:
                    room.events.append(f'{player.name} has no legal move')
                    if room.dice != 6:
                        room.turn = afk.next_turn(room.afk, power_state, active, room.turn, room.events) if room.mode == 'madness' else pw.advance(power_state, active, room.turn)
                    room.dice = None
                    pw.end_star_roll(power_state, player.color)
                if room.mode == 'madness' and room.dice is None:
                    room.afk['misses'][player.color] = 0
                    afk.schedule(room.afk, active, room.turn, time.time())
                room.powers = power_state
                room.save(update_fields=['afk','dice', 'direction', 'events', 'turn', 'last_rolls', 'powers','series'])
                return
            if room.dice is None:
                raise ValueError('Roll the dice first')
            token = data.get('token')
            direction = data.get('direction')
            if direction not in (('forward', 'backward') if room.mode in ('reverse', 'madness') else ('forward',)):
                raise ValueError('Direction unavailable in this mode')
            previous = room.pieces
            finish_at = geometry(previous)[0]+5
            effective = pw.steps_for(power_state, player.color, token, room.dice) if type(token) is int else room.dice
            new_pieces, captured, finished = pw.move(power_state, room.pieces, player.color, token, room.dice, direction)
            if room.mode == 'madness' and (captured or new_pieces[player.color][token] == finish_at):
                reward = pw.award(power_state, player.color, secrets.choice)
                if reward:
                    room.events.append(f'{player.name} earned {reward}!')
            power_state['used'] = False
            pw.end_star_roll(power_state, player.color)
            bonus = star_bonus(player.color, new_pieces[player.color][token], room.mode, new_pieces)
            if bonus:
                pw.queue_star(power_state, player.color, bonus)
                room.events.append(f'{player.name} earned ★{bonus}: +{bonus} on next roll')
            rolled = room.dice
            room.pieces = new_pieces
            room.direction = direction
            room.dice = None
            room.events.append(f'{player.name} token {token+1} moved {direction}: {previous[player.color][token]} → {new_pieces[player.color][token]} (dice {rolled}, movement {effective})')
            for other in active:
                if other != player.color:
                    for i, pos in enumerate(previous[other]):
                        if pos >= 0 and new_pieces[other][i] == -1:
                            room.events.append(f'{player.name} captured {other} token {i+1}')
            if new_pieces[player.color][token] == 57:
                room.events.append(f'{player.name} token {token+1} reached goal')
            series.add(s, player.color, 'moves')
            series.add(s, player.color, 'captures', sum(1 for other in active if other != player.color for i,pos in enumerate(previous[other]) if pos >= 0 and new_pieces[other][i] == -1))
            if finished:
                room.winner = player.color
                series.finish(s, player.color, new_pieces, active)
                room.events.append(f'{player.name} wins!')
            elif rolled != 6 and not captured and not bonus:
                room.turn = afk.next_turn(room.afk, power_state, active, room.turn, room.events) if room.mode == 'madness' else pw.advance(power_state, active, room.turn)
            if room.mode == 'madness':
                room.afk['misses'][player.color] = 0
                if finished:
                    room.afk['deadline'] = 0
                else:
                    afk.schedule(room.afk, active, room.turn, time.time())
            room.powers = power_state
            room.save(update_fields=['afk','powers', 'pieces', 'direction', 'dice', 'events', 'winner', 'turn','series'])
