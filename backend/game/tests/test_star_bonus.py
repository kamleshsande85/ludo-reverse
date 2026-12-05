from django.test import SimpleTestCase
from game import powers as p
from game.models import initial_pieces

class StarTests(SimpleTestCase):
    def test_next_roll(self):
        s=p.fresh(); pieces=initial_pieces(); pieces['red'][0]=5
        landed,_,_=p.move(s,pieces,'red',0,3,'forward')
        self.assertEqual(landed['red'][0],8)
        p.queue_star(s,'red',2)
        self.assertEqual(p.begin_star_roll(s,'red'),2)
        moved,_,_=p.move(s,landed,'red',0,4,'forward')
        self.assertEqual(moved['red'][0],14)
        p.end_star_roll(s,'red')
        self.assertEqual(p.begin_star_roll(s,'red'),0)
    def test_raw_six_and_exact_finish(self):
        s=p.fresh(); pieces=initial_pieces(); pieces['red'][0]=50
        p.queue_star(s,'red',3);p.begin_star_roll(s,'red')
        self.assertEqual(p.legal(s,pieces,'red',3,'forward'),[0])
        self.assertEqual(p.legal(s,pieces,'red',5,'forward'),[])
        self.assertEqual(p.legal(s,pieces,'red',6,'forward'),[1,2,3])
