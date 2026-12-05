"""Madness inventory: deterministic validation; random rewards supplied by server."""
from copy import deepcopy
from .engine import COLORS, START, SAFE, can_move, apply_move
POWER_NAMES = ('shield','super','freeze','swap','reroll','bomb','mystery','ghost')

def fresh():
    return {'inventory': {c: [] for c in COLORS}, 'guards': {}, 'freeze': [], 'super': {}, 'used': False}

def award(state, color, choose):
    bag = state['inventory'][color]
    if len(bag) >= 5:
        return None
    power = choose(POWER_NAMES)
    bag.append(power)
    return power

def square(color, p):
    return (START[color] + p) % 52

def protected(state, color, index):
    return state['guards'].get(f'{color}:{index}', 0) > 0

def hit(state, pieces, color, index):
    key = f'{color}:{index}'
    if protected(state, color, index):
        state['guards'][key] -= 1
        if not state['guards'][key]:
            del state['guards'][key]
        return False
    pieces[color][index] = -1
    return True

def move(state, pieces, color, index, dice, direction):
    if type(index) is not int or index not in range(4):
        raise ValueError('Invalid token')
    boosted = state['super'].get(color) == index
    steps = dice * 2 if boosted else dice
    p = pieces[color][index]
    if boosted:
        if not (0 <= p < 57 and (direction == 'forward' and p + steps <= 57 or direction == 'backward' and p < 52 and p - steps >= 0)):
            raise ValueError('Invalid boosted move')
    elif not can_move(p, dice, direction):
        raise ValueError('Illegal move')
    next_p = 0 if p == -1 else p + (steps if direction == 'forward' else -steps)
    updated = deepcopy(pieces)
    updated[color][index] = next_p
    captured = False
    if next_p < 52 and square(color, next_p) not in SAFE:
        for other in COLORS:
            if other != color:
                for j, pos in enumerate(updated[other]):
                    if 0 <= pos < 52 and square(other, pos) == square(color, next_p):
                        captured = hit(state, updated, other, j) or captured
    if boosted:
        state['super'].pop(color, None)
    return updated, captured, all(p == 57 for p in updated[color])

def legal(state, pieces, color, dice, direction):
    result = []
    for i, p in enumerate(pieces[color]):
        if state['super'].get(color) == i:
            steps = dice * 2
            ok = 0 <= p < 57 and (direction == 'forward' and p + steps <= 57 or direction == 'backward' and p < 52 and p - steps >= 0)
        else:
            ok = can_move(p, dice, direction)
        if ok: result.append(i)
    return result

def activate(state, pieces, color, power, index, target, target_index, dice, active, choose):
    if state['used']:
        raise ValueError('One power per roll cycle')
    if power not in state['inventory'][color]:
        raise ValueError('Power not owned')
    if type(index) is not int or index not in range(4) or pieces[color][index] == 57:
        raise ValueError('Choose an unfinished token')
    p = pieces[color][index]
    if power in ('shield','ghost'):
        key = f'{color}:{index}'
        if protected(state,color,index):
            raise ValueError('Token already protected')
        state['guards'][key] = 1 if power == 'shield' else 2
    elif power == 'super':
        if dice is not None or not 0 <= p < 57 or color in state['super']:
            raise ValueError('Use Super Move on a running token before rolling')
        state['super'][color] = index
    elif power == 'reroll':
        if dice is None:
            raise ValueError('Roll first')
        dice = None
    elif power == 'freeze':
        if target not in active or target == color or target in state['freeze']:
            raise ValueError('Select an unfrozen opponent')
        state['freeze'].append(target)
    elif power in ('swap','bomb'):
        if target not in active or target == color or type(target_index) is not int or target_index not in range(4):
            raise ValueError('Select an opponent token')
        q = pieces[target][target_index]
        if not (0 <= p < 52 and 0 <= q < 52):
            raise ValueError('Both tokens must be on the outer track')
        s, t = square(color,p), square(target,q)
        if t in SAFE or protected(state,target,target_index):
            raise ValueError('Opponent is protected')
        if power == 'swap':
            if s in SAFE:
                raise ValueError('Cannot swap from a safe square')
            pieces[color][index], pieces[target][target_index] = (t-START[color])%52, (s-START[target])%52
        else:
            if min((s-t)%52,(t-s)%52) > 6:
                raise ValueError('Bomb range is six squares')
            hit(state,pieces,target,target_index)
    elif power == 'mystery':
        state['inventory'][color].append(choose(tuple(x for x in POWER_NAMES if x != 'mystery')))
    else:
        raise ValueError('Unknown power')
    state['inventory'][color].remove(power)
    state['used'] = True
    return dice

def advance(state, players, turn):
    state['used'] = False
    state['super'].pop(players[turn], None)
    for _ in players:
        turn = (turn + 1) % len(players)
        if players[turn] not in state['freeze']:
            return turn
        state['freeze'].remove(players[turn])
    return turn
