from django.test import SimpleTestCase
from game.engine import COLORS, geometry, star_bonus
from game.models import initial_pieces
from game import powers
class ExpandedTests(SimpleTestCase):
    def test_extended_geometry_and_finish(self):
        for n in (5,6,8,10,12):
            pieces=initial_pieces(COLORS[:n]);length,starts,safe,stars=geometry(pieces)
            self.assertEqual(length,n*13)
            self.assertEqual(len(starts),n)
            state=powers.fresh();c=COLORS[n-1]
            pieces[c]=[length+4,length+5,length+5,length+5]
            out,_,won=powers.move(state,pieces,c,0,1,'forward')
            self.assertTrue(won)
            self.assertEqual(out[c][0],length+5)
            self.assertEqual(star_bonus(c,8,'madness',pieces),2+(n-1)%2)
