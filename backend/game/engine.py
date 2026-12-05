"""Canonical server-side Ludo rules; each piece is -1 (yard), 0..51
(outer path), 52..56 (home lane), or 57 (finished)."""
COLORS = ('red', 'green', 'yellow', 'blue')
START = {'red': 0, 'green': 13, 'yellow': 26, 'blue': 39}
SAFE = frozenset((0, 8, 13, 21, 26, 34, 39, 47))


def can_move(progress, dice, direction):
    if type(progress) is not int or type(dice) is not int or dice not in range(1, 7):
        return False
    if direction == 'forward':
        return dice == 6 if progress == -1 else 0 <= progress < 57 and progress + dice <= 57
    if direction == 'backward':
        return 0 <= progress < 52 and progress - dice >= 0
    return False


def legal_moves(pieces, color, dice, direction):
    return [i for i, position in enumerate(pieces[color]) if can_move(position, dice, direction)]


def apply_move(pieces, color, token, dice, direction):
    if color not in COLORS or type(token) is not int or token not in range(4):
        raise ValueError('Invalid token')
    previous = pieces[color][token]
    if not can_move(previous, dice, direction):
        raise ValueError('Illegal move')
    # Copy all colors to avoid mutating a persisted state before validation.
    updated = {c: list(pieces[c]) for c in COLORS}
    position = 0 if previous == -1 else previous + (dice if direction == 'forward' else -dice)
    updated[color][token] = position
    captured = False
    if position < 52:
        square = (START[color] + position) % 52
        if square not in SAFE:
            for opponent in COLORS:
                if opponent == color:
                    continue
                for i, other in enumerate(updated[opponent]):
                    if 0 <= other < 52 and (START[opponent] + other) % 52 == square:
                        updated[opponent][i] = -1
                        captured = True
    return updated, captured, all(position == 57 for position in updated[color])

STAR_POWER = {8: 2, 21: 3, 34: 2, 47: 3}

def star_bonus(color, position, mode):
    return STAR_POWER.get((START[color] + position) % 52, 0) if mode == 'madness' and 0 <= position < 52 else 0
