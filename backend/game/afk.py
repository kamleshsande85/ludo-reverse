"""Server-authoritative Madness deadlines, progressive penalties and resume lock."""
from . import powers as pw
from .engine import geometry
TURN_SECONDS = 18
MISS_LIMIT = 6
RESUME_SKIPS = 3

def fresh(now=0):
    return {'deadline': now + TURN_SECONDS if now else 0, 'misses': {}, 'inactive': [], 'wait': {}, 'cooldown_at': 0}

def duration(state, color):
    n = state['misses'].get(color, 0)
    return max(0, TURN_SECONDS - 3 * n)

def schedule(state, colors, turn, now):
    if all(c in state['inactive'] for c in colors):
        state['deadline'] = 0
        waiting = any(state.setdefault('wait', {}).get(c, 0) for c in colors)
        state['cooldown_at'] = now + TURN_SECONDS if waiting else 0
    else:
        state['cooldown_at'] = 0
        state['deadline'] = now + duration(state, colors[turn])

def skip_inactive(state, color, events):
    wait = state.setdefault('wait', {})
    if wait.get(color, 0) > 0:
        wait[color] -= 1
        events.append(f'{color} skipped inactive turn; {wait[color]} remaining before resume')
        if not wait[color]:
            events.append(f'{color} can now resume')

def cooldown_tick(state, colors, now, events):
    if state.get('cooldown_at', 0) and now >= state['cooldown_at']:
        for color in colors:
            skip_inactive(state, color, events)
        state['cooldown_at'] = now + TURN_SECONDS if any(state['wait'].values()) else 0
        return True
    return False

def next_turn(state, powers, colors, turn, events=None):
    if events is None:
        events = []
    if all(c in state['inactive'] for c in colors):
        state['deadline'] = 0
        return turn
    powers['used'] = False
    pw.end_star_roll(powers, colors[turn])
    powers['super'].pop(colors[turn], None)
    for _ in range(len(colors)*2):
        turn = (turn + 1) % len(colors)
        color = colors[turn]
        if color in state['inactive']:
            skip_inactive(state, color, events)
            continue
        if color in powers['freeze']:
            powers['freeze'].remove(color)
            events.append(f'{color} skipped frozen turn')
            continue
        return turn
    return turn

def expire(state, powers, pieces, colors, turn, now, roll):
    color = colors[turn]
    pw.end_star_roll(powers, color)
    n = state['misses'].get(color, 0) + 1
    state['misses'][color] = n
    running = [(pos, -i) for i,pos in enumerate(pieces[color]) if 0 <= pos < geometry(pieces)[0]+5]
    events = [f'{color} timed out ({n}/{MISS_LIMIT})']
    if running:
        pos, neg = max(running)
        i = -neg
        pieces[color][i] = max(0,pos-roll)
        events.append(f'{color} token {i+1} penalty roll {roll}: {pos} → {pieces[color][i]}')
    else:
        events.append(f'{color}: no running token to penalize')
    if n >= MISS_LIMIT and color not in state['inactive']:
        state['inactive'].append(color)
        state.setdefault('wait', {})[color] = RESUME_SKIPS
        events.append(f'{color} inactive; must skip 3 turns before resume')
    else:
        events.append(f'{color} next turn limit: {duration(state,color)} seconds')
    turn = next_turn(state,powers,colors,turn,events)
    schedule(state,colors,turn,now)
    return turn,events
