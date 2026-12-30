import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / 'plugins/instagram-agent-codex/skills/ig-transcript/scripts/reel_script.py'
spec = importlib.util.spec_from_file_location('reel_script', SCRIPT)
r = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r)


class ReelTranscriptTests(unittest.TestCase):
    def test_normalizes_link_without_tracking(self):
        self.assertEqual(r.canonicalize('https://www.instagram.com/user/reel/DhVpysDNilf/?x=y'), 'https://www.instagram.com/reel/DhVpysDNilf/')
        for url in ('https://instagram.com.evil.example/reel/id/', 'https://user:pass@instagram.com/reel/id/', 'http://instagram.com/reel/id/', 'https://instagram.com/user/'):
            with self.subTest(url=url), self.assertRaises(ValueError):
                r.canonicalize(url)

    def test_srt_and_vtt_return_only_caption_evidence(self):
        with tempfile.TemporaryDirectory() as d:
            for ext, text in [('srt', '1\n00:00:00,250 --> 00:00:02,100\nPrvo provjeri uzorak.\n\n'), ('vtt', 'WEBVTT\n\n00:00.250 --> 00:02.100 align:start\nPrvo provjeri uzorak.\n\n')]:
                p = Path(d) / f'test.{ext}'
                p.write_text(text, encoding='utf-8')
                result = r.load_captions(p, 'sr')
                self.assertEqual(result['status'], 'captions_only')
                self.assertFalse(result['speech_verified'])
                self.assertEqual(result['segments'], [{'start': .25, 'end': 2.1, 'text': 'Prvo provjeri uzorak.'}])

    def test_invalid_times_rejected(self):
        for start, end in [(3, 2), (-1, 2), (0, float('inf'))]:
            with self.assertRaises(ValueError):
                r.normalize_segments([{'start': start, 'end': end, 'text': 'Some text'}])

    @patch.object(r, 'ytdlp')
    def test_metadata_never_confused_with_speech(self, download):
        download.return_value = '{"description":"post caption","duration":24,"automatic_captions":{"en":[]}}'
        result = r.probe('https://www.instagram.com/reel/example/')
        self.assertEqual(result['status'], 'metadata_only')
        self.assertFalse(result['speech_verified'])
        self.assertNotIn('segments', result)
        self.assertEqual(result['automatic_caption_languages'], ['en'])
        self.assertIn('--skip-download', download.call_args.args[1])

    @patch.object(r, 'ytdlp')
    def test_link_download_requires_authorization(self, download):
        with self.assertRaises(ValueError):
            r.transcribe_link('https://www.instagram.com/reel/example/', None, None, False)
        download.assert_not_called()

    @patch.object(r, 'probe')
    @patch.object(r, 'ytdlp')
    def test_caption_link_fetches_only_timed_subtitles(self, download, probe):
        probe.return_value = {'subtitle_languages': ['en'], 'automatic_caption_languages': ['en']}
        def capture(url, args):
            self.assertIn('--skip-download', args)
            self.assertIn('--write-subs', args)
            self.assertNotIn('--write-auto-subs', args)
            output = Path(args[args.index('-o') + 1]).parent / 'captions.en.vtt'
            output.write_text('WEBVTT\n\n00:00.250 --> 00:02.100\nTest caption.\n\n')
            return ''
        download.side_effect = capture
        result = r.captions_link('https://www.instagram.com/reel/example/', 'en')
        self.assertEqual(result['caption_kind'], 'platform_manual')
        self.assertFalse(result['speech_verified'])
        self.assertEqual(result['segments'][0]['text'], 'Test caption.')


if __name__ == '__main__':
    unittest.main()
