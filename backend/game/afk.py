"""Server-authoritative Madness turn deadlines and inactive seats."""
from . import powers as pw
TURN_SECONDS = 30

def fresh(now=0):
    return {'deadline': now + TURN_SECONDS if now else 0, 'misses': {}, 'inactive': []}

def next_turn(state, powers, colors, turn):
    if all(c in state['inactive'] for c in colors):
        state['deadline'] = 0
        return turn
    for _ in range(len(colors)*2):
        turn = pw.advance(powers, colors, turn)
        if colors[turn] not in state['inactive']:
            return turn
    return turn

def expire(state, powers, pieces, colors, turn, now, roll):
    color = colors[turn]
    pw.end_star_roll(powers, color)
    n = state['misses'].get(color, 0) + 1
    state['misses'][color] = n
    running = [(pos, -i) for i,pos in enumerate(pieces[color]) if 0 <= pos < 57]
    events = [f'{color} timed out ({n}/3)']
    if running:
        pos, neg = max(running)
        i = -neg
        pieces[color][i] = max(0,pos-roll)
        events.append(f'{color} token {i+1} penalty roll {roll}: {pos} → {pieces[color][i]}')
    else:
        events.append(f'{color}: no running token to penalize')
    if n >= 3 and color not in state['inactive']:
        state['inactive'].append(color)
        events.append(f'{color} inactive; resume required')
    turn = next_turn(state,powers,colors,turn)
    state['deadline'] = 0 if all(c in state['inactive'] for c in colors) else now+TURN_SECONDS
    return turn,events
