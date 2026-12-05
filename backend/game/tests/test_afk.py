from django.test import SimpleTestCase
from game import afk, powers
from game.models import initial_pieces

class AfkTests(SimpleTestCase):
    def test_penalty_and_pause(self):
        s=afk.fresh(100); p=powers.fresh(); pieces=initial_pieces()
        self.assertEqual(s['deadline'],115)
        pieces['red']=[56,20,57,-1]
        for n, seconds in enumerate([12,9,6,3,0]):
            turn,events=afk.expire(s,p,pieces,['red','green'],0,115+n*15,4)
            self.assertEqual(turn,1)
            self.assertEqual(afk.duration(s,'red'),seconds)
        self.assertEqual(pieces['red'],[36,20,57,-1])
        self.assertIn('red',s['inactive'])
        self.assertEqual(s['wait']['red'],3)
        for n in [2,1,0]:
            self.assertEqual(afk.next_turn(s,p,['red','green'],1),1)
            self.assertEqual(s['wait']['red'],n)
    def test_all_inactive_pauses(self):
        s=afk.fresh(100);s['inactive']=['green'];s['misses']['red']=4
        afk.expire(s,powers.fresh(),initial_pieces(),['red','green'],0,115,6)
        self.assertEqual(s['deadline'],0)
        for now,n in [(130,2),(145,1),(160,0)]:
            self.assertTrue(afk.cooldown_tick(s,['red','green'],now,[]))
            self.assertEqual(s['wait']['red'],n)
        self.assertEqual(s['cooldown_at'],0)
    def test_next_player_uses_own_limit(self):
        s=afk.fresh(100);s['misses']['green']=2
        afk.schedule(s,['red','green'],1,110)
        self.assertEqual(s['deadline'],119)
