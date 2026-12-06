"""Madness inventory: deterministic validation; random rewards supplied by server."""
from copy import deepcopy
from .engine import COLORS, START, SAFE, can_move, apply_move, geometry
POWER_NAMES = ('shield','super','freeze','swap','reroll','bomb','mystery','ghost')

def fresh():
    return {'inventory': {c: [] for c in COLORS}, 'guards': {}, 'freeze': [], 'super': {}, 'used': False, 'star_pending': {}, 'star_active': {}}

def award(state, color, choose):
    bag = state['inventory'][color]
    if len(bag) >= 5:
        return None
    power = choose(POWER_NAMES)
    bag.append(power)
    return power

def square(color, p, starts=START, length=52):
    return (starts[color] + p) % length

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

def queue_star(state, color, bonus):
    state.setdefault('star_pending', {})[color] = bonus

def begin_star_roll(state, color):
    bonus = state.setdefault('star_pending', {}).pop(color, 0)
    state.setdefault('star_active', {})[color] = bonus
    return bonus

def end_star_roll(state, color):
    state.setdefault('star_active', {}).pop(color, None)

def steps_for(state, color, index, dice):
    return dice * (2 if state['super'].get(color) == index else 1) + state.get('star_active', {}).get(color, 0)

def can_power_move(state, color, index, progress, dice, direction, length=52):
    if type(dice) is not int or not 1 <= dice <= 6:
        return False
    if progress == -1:
        return direction == 'forward' and dice == 6 and state['super'].get(color) != index
    if not 0 <= progress < length+5:
        return False
    steps = steps_for(state, color, index, dice)
    return (direction == 'forward' and progress + steps <= length+5 or
            direction == 'backward' and progress < length and progress - steps >= 0)

def move(state, pieces, color, index, dice, direction):
    if type(index) is not int or index not in range(4):
        raise ValueError('Invalid token')
    length, starts, safe, _ = geometry(pieces)
    boosted = state['super'].get(color) == index
    steps = steps_for(state, color, index, dice)
    p = pieces[color][index]
    if not can_power_move(state, color, index, p, dice, direction, length):
        raise ValueError('Illegal move')
    next_p = 0 if p == -1 else p + (steps if direction == 'forward' else -steps)
    updated = deepcopy(pieces)
    updated[color][index] = next_p
    captured = False
    if next_p < length and square(color, next_p, starts, length) not in safe:
        for other in pieces:
            if other != color:
                for j, pos in enumerate(updated[other]):
                    if 0 <= pos < length and square(other, pos, starts, length) == square(color, next_p, starts, length):
                        captured = hit(state, updated, other, j) or captured
    if boosted:
        state['super'].pop(color, None)
    return updated, captured, all(p == length+5 for p in updated[color])

def legal(state, pieces, color, dice, direction):
    return [i for i,p in enumerate(pieces[color]) if can_power_move(state,color,i,p,dice,direction,geometry(pieces)[0])]

def activate(state, pieces, color, power, index, target, target_index, dice, active, choose):
    length, starts, safe, _ = geometry(pieces)
    if state['used']:
        raise ValueError('One power per roll cycle')
    if power not in state['inventory'][color]:
        raise ValueError('Power not owned')
    if type(index) is not int or index not in range(4) or pieces[color][index] == length+5:
        raise ValueError('Choose an unfinished token')
    p = pieces[color][index]
    if power in ('shield','ghost'):
        key = f'{color}:{index}'
        if protected(state,color,index):
            raise ValueError('Token already protected')
        state['guards'][key] = 1 if power == 'shield' else 2
    elif power == 'super':
        if dice is not None or not 0 <= p < length+5 or color in state['super']:
            raise ValueError('Use Super Move on a running token before rolling')
        state['super'][color] = index
    elif power == 'reroll':
        if dice is None:
            raise ValueError('Roll first')
        # A reroll replaces the face, not the earned one-use star bonus.
        bonus = state.get('star_active', {}).get(color, 0)
        if bonus:
            queue_star(state, color, bonus)
        end_star_roll(state, color)
        dice = None
    elif power == 'freeze':
        if target not in active or target == color or target in state['freeze']:
            raise ValueError('Select an unfrozen opponent')
        state['freeze'].append(target)
    elif power in ('swap','bomb'):
        if target not in active or target == color or type(target_index) is not int or target_index not in range(4):
            raise ValueError('Select an opponent token')
        q = pieces[target][target_index]
        if not (0 <= p < length and 0 <= q < length):
            raise ValueError('Both tokens must be on the outer track')
        s, t = square(color,p,starts,length), square(target,q,starts,length)
        if t in safe or protected(state,target,target_index):
            raise ValueError('Opponent is protected')
        if power == 'swap':
            if s in safe:
                raise ValueError('Cannot swap from a safe square')
            pieces[color][index], pieces[target][target_index] = (t-starts[color])%length, (s-starts[target])%length
        else:
            if min((s-t)%length,(t-s)%length) > 6:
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
    end_star_roll(state, players[turn])
    state['super'].pop(players[turn], None)
    for _ in players:
        turn = (turn + 1) % len(players)
        if players[turn] not in state['freeze']:
            return turn
        state['freeze'].remove(players[turn])
    return turn
