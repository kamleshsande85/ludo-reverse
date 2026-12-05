from django.test import SimpleTestCase
from game import afk, powers
from game.models import initial_pieces

class AfkTests(SimpleTestCase):
    def test_penalty_and_pause(self):
        s=afk.fresh(100); p=powers.fresh(); pieces=initial_pieces()
        pieces['red']=[56,20,57,-1]
        for n in range(3):
            turn,events=afk.expire(s,p,pieces,['red','green'],0,130+n*30,4)
            self.assertEqual(turn,1)
        self.assertEqual(pieces['red'],[44,20,57,-1])
        self.assertIn('red',s['inactive'])
        self.assertEqual(afk.next_turn(s,p,['red','green'],1),1)
    def test_all_inactive_pauses(self):
        s=afk.fresh(100);s['inactive']=['green'];s['misses']['red']=2
        afk.expire(s,powers.fresh(),initial_pieces(),['red','green'],0,130,6)
        self.assertEqual(s['deadline'],0)
