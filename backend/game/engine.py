"""Canonical server-side Ludo rules; each piece is -1 (yard), 0..51
(outer path), 52..56 (home lane), or 57 (finished)."""
COLORS = ('red', 'green', 'yellow', 'blue', 'purple', 'orange', 'cyan', 'pink', 'lime', 'indigo', 'teal', 'rose')
START = {'red': 0, 'green': 13, 'yellow': 26, 'blue': 39}
SAFE = frozenset((0, 8, 13, 21, 26, 34, 39, 47))


def geometry(colors):
    colors = list(colors)
    if len(colors) <= 4:
        return 52, START, SAFE, STAR_POWER
    length = 13 * len(colors)
    starts = {c: 13*i for i,c in enumerate(colors)}
    stars = {13*i+8: 2+i%2 for i in range(len(colors))}
    return length, starts, frozenset(starts.values()) | frozenset(stars), stars


def can_move(progress, dice, direction, length=52):
    if type(progress) is not int or type(dice) is not int or dice not in range(1, 7):
        return False
    if direction == 'forward':
        return dice == 6 if progress == -1 else 0 <= progress < length+5 and progress + dice <= length+5
    if direction == 'backward':
        return 0 <= progress < length and progress - dice >= 0
    return False


def legal_moves(pieces, color, dice, direction):
    length, _, _, _ = geometry(pieces)
    return [i for i, position in enumerate(pieces[color]) if can_move(position, dice, direction, length)]


def apply_move(pieces, color, token, dice, direction):
    if color not in COLORS or type(token) is not int or token not in range(4):
        raise ValueError('Invalid token')
    length, starts, safe, _ = geometry(pieces)
    previous = pieces[color][token]
    if not can_move(previous, dice, direction, length):
        raise ValueError('Illegal move')
    # Copy all colors to avoid mutating a persisted state before validation.
    updated = {c: list(pieces[c]) for c in pieces}
    position = 0 if previous == -1 else previous + (dice if direction == 'forward' else -dice)
    updated[color][token] = position
    captured = False
    if position < length:
        square = (starts[color] + position) % length
        if square not in safe:
            for opponent in pieces:
                if opponent == color:
                    continue
                for i, other in enumerate(updated[opponent]):
                    if 0 <= other < length and (starts[opponent] + other) % length == square:
                        updated[opponent][i] = -1
                        captured = True
    return updated, captured, all(position == length+5 for position in updated[color])

STAR_POWER = {8: 2, 21: 3, 34: 2, 47: 3}

def star_bonus(color, position, mode, colors=None):
    length, starts, _, stars = geometry(colors or START)
    return stars.get((starts[color] + position) % length, 0) if mode == 'madness' and 0 <= position < length else 0
