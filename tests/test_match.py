import unittest
from server import Match

class MatchTests(unittest.TestCase):
    def setUp(self): self.m=Match()
    def test_boundaries(self):
        self.m.ball('4'); self.m.ball('6'); s=self.m.snapshot(); self.assertEqual((s['runs'],s['balls'],s['striker']['fours'],s['striker']['sixes']),(10,2,1,1))
    def test_extras(self):
        self.m.ball('WD'); self.m.ball('NB'); s=self.m.snapshot(); self.assertEqual((s['runs'],s['balls'],s['extras']),(2,0,2))
    def test_strike(self):
        self.m.ball('1'); self.assertEqual(self.m.snapshot()['striker']['name'],'Batter 2')
        for _ in range(5): self.m.ball('0')
        self.assertEqual(self.m.snapshot()['striker']['name'],'Batter 1'); self.assertEqual(self.m.snapshot()['overs'],'1.0')
    def test_dismissal(self):
        self.m.ball('W',dismissal='run_out'); self.assertEqual(self.m.snapshot()['bowler']['wickets'],0); self.assertEqual(self.m.snapshot()['wickets'],1)
        self.m.ball('W',dismissal='caught'); self.assertEqual(self.m.snapshot()['bowler']['wickets'],1); self.assertEqual(self.m.snapshot()['striker']['name'],'Batter 4')
    def test_all_out(self):
        for _ in range(10): self.m.ball('W')
        self.assertEqual(self.m.snapshot()['status'],'break'); self.assertEqual(self.m.target,1)
    def test_chase(self):
        self.m.reset({'overs':1}); self.m.ball('4')
        for _ in range(5): self.m.ball('0')
        self.assertEqual(self.m.snapshot()['status'],'break'); self.m.next_innings(); self.m.ball('6'); self.assertEqual(self.m.snapshot()['status'],'complete'); self.assertIn('10 wickets',self.m.result)
    def test_tie(self):
        self.m.reset({'overs':1});
        for _ in range(6): self.m.ball('0')
        self.m.next_innings()
        for _ in range(6): self.m.ball('0')
        self.assertEqual(self.m.result,'Match tied')
    def test_external(self):
        self.m.mode_set('external'); self.m.ball('4','unique'); self.assertTrue(self.m.ball('4','unique')['duplicate']); self.assertEqual(self.m.runs,4)
        with self.assertRaises(ValueError): self.m.ball('4')
    def test_validation(self):
        with self.assertRaises(ValueError): self.m.configure({'overs':0})
        with self.assertRaises(ValueError): self.m.ball('10')
    def test_reset_epoch(self):
        old=self.m.epoch; self.m.ball('6'); self.m.reset(); self.assertNotEqual(self.m.epoch,old); self.assertEqual(self.m.seq,0)
if __name__=='__main__': unittest.main()
