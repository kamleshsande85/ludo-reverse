from .engine import geometry
"""Room-scoped scorekeeping. Call while holding the room row lock."""
def fresh(colors):
    return {'round': 1, 'results': [], 'stats': {c: {} for c in colors}, 'ready': []}

def ensure(room, colors):
    if not room.series:
        room.series = fresh(colors)
        if room.winner:
            finish(room.series, room.winner, room.pieces, colors)
    return room.series

def add(s, color, key, count=1):
    stats = s.setdefault('stats', {}).setdefault(color, {})
    stats[key] = stats.get(key, 0) + count

def finish(s, winner, pieces, colors):
    if any(r['round'] == s['round'] for r in s['results']):
        return
    s['results'].append({'round': s['round'], 'winner': winner,
        'rows': [{'color': c, 'home': pieces[c].count(geometry(pieces)[0]+5), **s['stats'].get(c,{})} for c in colors]})
    s['ready'] = []

def reset(s, colors):
    s['round'] += 1
    s['stats'] = {c: {} for c in colors}
    s['ready'] = []
