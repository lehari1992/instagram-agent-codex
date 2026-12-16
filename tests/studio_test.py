import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

BASE = Path(__file__).resolve().parents[1] / 'plugins/instagram-agent-codex/skills/lehari-instagram-growth'
S = BASE / 'scripts'
sys.path.insert(0, str(S))
import cycle
import live


class Studio(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((BASE / 'assets/cycle.example.json').read_text())
        self.sample = self.data['samples'][0]

    def test_baseline(self):
        row = cycle.shortlist(self.data)['ranked'][0]
        self.assertEqual((row['median'], row['multiple'], row['n']), (100, 4.2, 7))
        for bad in ('paid', 'pinned', 'unknown'):
            self.sample['baseline'][0]['status'] = bad
            self.assertEqual(cycle.shortlist(self.data)['gaps'][0]['n'], 6)

    def test_duplicate_and_adjacent(self):
        dup = copy.deepcopy(self.sample)
        dup['url'] += '?utm_source=duplicate'
        other = copy.deepcopy(self.sample)
        other.update(account='@other', niche='adjacent', url='https://example.org/other')
        for row in other['baseline']:
            row.update(account='@other', url=row['url']+'other')
        self.data['samples'].extend([dup, other])
        report = cycle.shortlist(self.data)
        self.assertEqual(len(report['gaps']), 1)
        self.assertEqual(report['ranked'][0]['authors_3x'], 2)

    def test_separation(self):
        self.assertEqual(cycle.review(self.data)['decisions'][0]['action'], 'repeat B')
        self.data['results'][0]['window'] = '24h'
        self.assertEqual(cycle.review(self.data)['decisions'][0]['action'], 'retest')
        self.data['min_reach'] = 1001
        self.assertFalse(cycle.review(self.data)['decisions'])

    def test_calendar(self):
        self.data['ideas'] *= 10
        slots = cycle.plan(self.data)['slots']
        self.assertEqual(slots[-1]['week'], 4)
        self.assertEqual(slots[0]['action'], 'repeat B')
        self.assertEqual(slots[1]['action'], 'collect baseline')
        self.assertEqual(slots[5]['day'], '2026-02-02')

    def test_batch(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = subprocess.run([sys.executable, str(S/'studio.py'), str(BASE/'assets/cycle.example.json'),
                                '--quiet'], cwd=tmp, check=True, capture_output=True, text=True)
            folder = Path(r.stdout.strip())
            self.assertEqual(len(json.loads((folder/'events.json').read_text())), 11)
            for name in ('rank.json', 'plan.json', 'review.json', 'feed.js', 'index.html'):
                self.assertTrue((folder/name).is_file())

    def test_failure_and_escaping(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = live.start(Path(tmp), '</script>', False)
            self.assertNotIn('</script>', (folder/'feed.js').read_text())
            r = subprocess.run([sys.executable, str(S/'live.py'), 'run', str(folder), 'task',
                                '--', sys.executable, '-c', 'raise SystemExit(7)'])
            self.assertEqual(r.returncode, 7)
            self.assertEqual(json.loads((folder/'events.json').read_text())[-1]['state'], 'failed')
