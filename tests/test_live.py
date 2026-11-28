import unittest
from live_feed import LiveFeed,normalize

def sample(r=79,w=4,o=7.5,ended=False):
    return {'id':'match','name':'UP vs Haryana','teams':['UP Kings','Haryana Phoenix'],'score':[{'r':103,'w':7,'o':9,'inning':'UP Kings Inning 1'},{'r':r,'w':w,'o':o,'inning':'Haryana Phoenix Inning 1'}],'status':'Provider status','matchStarted':True,'matchEnded':ended}
class LiveTests(unittest.TestCase):
    def test_snapshot(self):
        s=normalize(sample());self.assertEqual(s['scores'][1]['overs'],'7.5');self.assertEqual(s['scores'][0]['overs'],'9.0')
    def test_no_fake_deliveries(self):
        f=LiveFeed();f.update({'data':sample()});self.assertEqual(f.change,'');f.update({'data':sample(85,4,8)});self.assertEqual(f.change,'SCORE UPDATED');self.assertNotIn('events',f.snapshot())
    def test_duplicate_and_correction(self):
        f=LiveFeed();f.update({'data':sample()});f.update({'data':sample()});self.assertEqual(f.revision,1);f.update({'data':sample(78,3,7.2)});self.assertEqual(f.data['scores'][1]['runs'],78);self.assertEqual(f.revision,2)
    def test_invalid_overs(self):
        with self.assertRaises(ValueError): normalize(sample(o=7.6))
    def test_ended(self):
        f=LiveFeed();f.update({'data':sample()});f.update({'data':sample(85,4,8,True)});self.assertEqual(f.change,'MATCH COMPLETE')
    def test_stale(self):
        f=LiveFeed();f.update({'data':sample(),'interval':60});f.updated-=151;self.assertTrue(f.snapshot()['stale'])
