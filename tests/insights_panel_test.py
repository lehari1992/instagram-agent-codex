import json
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'plugins/instagram-agent-codex/skills/lehari-instagram-growth/scripts'))
import insights_panel as panel

class Fake:
    def catalog(self,account):
        return [{'id':'234'}]
    def insights(self,key):
        return dict(views=722,reach=500,shares=0,ig_reels_avg_watch_time=8900)

class TestPanel(unittest.TestCase):
    def setUp(self):
        self.profile={'id':'1','username':'test'}
    def read(self,extras,api=None):
        return panel.snapshot(api or Fake(),self.profile,'test',extras,lambda *args:None)
    def test_unknowns(self):
        r=self.read({})['reels'][0]
        self.assertEqual(r['watch_s'],8.9)
        self.assertEqual(r['shares'],0)
        self.assertIsNone(r['saved'])
        self.assertNotIn('sales',r)
    def test_account(self):
        self.profile['username']='other'
        with self.assertRaises(panel.ig.GrowthError):
            self.read({})
    def test_empty(self):
        api=Fake()
        api.insights=lambda key: {'views':None}
        with self.assertRaises(panel.ig.GrowthError):
            self.read({},api)
    def test_external(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'observations.json'
            item=dict(id='234',source='Owner',sales=2,retention=[dict(second=3,percent=72)])
            for percent in (72,105):
                item['retention'][0]['percent']=percent
                p.write_text(json.dumps(dict(username='test',reels=[item])))
                if percent>100:
                    with self.assertRaises(panel.ig.GrowthError):
                        panel.observed(p,'test')
                else:
                    r=self.read(panel.observed(p,'test'))['reels'][0]
                    self.assertEqual((r['sales'],r['retention'][0]['percent']),(2,72))
