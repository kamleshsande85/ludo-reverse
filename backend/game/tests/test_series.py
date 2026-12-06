from django.test import SimpleTestCase
from game import series
from game.models import initial_pieces

class SeriesTests(SimpleTestCase):
    def test_finish_once_and_reset_preserve_results(self):
        colors=['red','green']
        s=series.fresh(colors)
        pieces=initial_pieces();pieces['red']=[57]*4
        series.add(s,'red','rolls',12)
        series.finish(s,'red',pieces,colors)
        series.finish(s,'red',pieces,colors)
        self.assertEqual(len(s['results']),1)
        self.assertEqual(s['results'][0]['rows'][0]['rolls'],12)
        series.reset(s,colors)
        self.assertEqual(s['round'],2)
        self.assertEqual(s['stats']['red'],{})
        self.assertEqual(s['results'][0]['winner'],'red')
