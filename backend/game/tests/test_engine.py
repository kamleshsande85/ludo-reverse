from django.test import SimpleTestCase
from game.engine import can_move, apply_move
from game.models import initial_pieces


class EngineTests(SimpleTestCase):
    def test_yard_requires_six(self):
        self.assertFalse(can_move(-1, 4, 'forward'))
        self.assertTrue(can_move(-1, 6, 'forward'))

    def test_reverse_stays_on_track(self):
        self.assertTrue(can_move(8, 3, 'backward'))
        self.assertFalse(can_move(0, 2, 'backward'))
        self.assertFalse(can_move(52, 1, 'backward'))

    def test_exact_finish(self):
        self.assertFalse(can_move(56, 2, 'forward'))
        self.assertTrue(can_move(56, 1, 'forward'))

    def test_capture(self):
        pieces = initial_pieces()
        pieces['red'][0] = 10
        pieces['green'][0] = 1
        updated, captured, finished = apply_move(pieces, 'red', 0, 4, 'forward')
        self.assertEqual(updated['green'][0], -1)
        self.assertTrue(captured)
        self.assertFalse(finished)
