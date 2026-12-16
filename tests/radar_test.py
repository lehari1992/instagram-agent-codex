from datetime import datetime, timezone, timedelta
from pathlib import Path
import json, tempfile, unittest, sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'plugins/instagram-agent-codex/skills/lehari-instagram-growth/scripts'))
import radar

class TestRadar(unittest.TestCase):
    def setUp(self):
        self.now=datetime.now(timezone.utc)
        self.rows=[dict(author='a',url=f'https://www.instagram.com/reel/x{k}/',published=(self.now-timedelta(days=8-k)).isoformat(),source='grid',views=10 if k<7 else 100,interactions=5,caption='factory') for k in range(8)]
        self.cache=dict(profiles={'a':dict(status='ok',at=self.now.isoformat(),rows=self.rows)})
    def test_split(self):
        hits=radar.scan(self.rows,self.now,radar.TAGS)
        self.assertEqual([(x['metric'],x['multiple'],x['source']) for x in hits],[('views',10,'grid')])
    def test_skip(self):
        for status in ['paid','pinned']:
            self.rows[0]['status']=status
            self.assertFalse(radar.scan(self.rows+[self.rows[1]],self.now,{}))
    def test_expiry(self):
        self.cache['profiles']['a']['at']=(self.now-timedelta(days=3)).isoformat()
        self.assertFalse(radar.study({'handles':['a']},self.cache,self.now)[2])
    def test_account(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            (p/'insights.json').write_text('{"username":"other"}')
            with self.assertRaises(ValueError):
                radar.build(p,{},'creator',self.now,print)
    def test_escaping(self):
        self.assertNotIn('</script><iframe',radar.render({'s':'</script><iframe src=x>'}))
    def test_learning(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            (p/'insights.json').write_text(json.dumps(dict(username='me',captured=self.now.isoformat(),reels=[dict(id='1',views=100,reach=100,shares=2)])))
            for i in range(2):
                data=radar.build(p,dict(labels={'1':'Topic'},ideas=[dict(title='Topic',terms=['repair'])]),'me',self.now,lambda *a: None)
            self.assertEqual((data['ideas'][0]['n'],data['ideas'][0]['rate']),(1,20))
    def test_no_oversized_list(self):
        with self.assertRaises(ValueError):
            radar.study({'handles':list(map(str,range(51)))},{},self.now)
    def test_handle(self):
        with self.assertRaises(ValueError):
            radar.discovery.handle('creator){extra}')
