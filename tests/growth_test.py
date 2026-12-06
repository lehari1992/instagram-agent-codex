"""Offline regression checks for publishing, account binding, and Insights."""

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "plugins/instagram-agent-codex/skills/lehari-instagram-growth/scripts/instagram_growth.py"
SPEC = importlib.util.spec_from_file_location("instagram_growth", CLI)
growth = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(growth)
STAMP = 1_800_000_000


def draft(key="proof-a", due=STAMP):
    return {
        "key": key, "title": "Supplier proof", "experiment": "supplier-hook",
        "variable": "opening", "variant": "proof-first", "hypothesis": "Fewer early skips",
        "pillar": "sourcing", "mode": "trial", "caption": "Save this before you pay.",
        "video_url": "https://example.com/sample.mp4?signature=private",
        "scheduled_at": growth.iso(due), "duration_seconds": 25,
    }


class QueueTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        session = growth.private_db(self.folder / "data.sqlite")
        self.db = session.__enter__()
        self.addCleanup(session.__exit__, None, None, None)
        growth.initialize(self.db)
        self.api = Mock()
        self.api.quota.return_value = (2, 100)
        self.api.container.return_value = "FINISHED"
        self.api.create.side_effect = ["501", "502", "503"]
        self.api.publish.side_effect = ["601", "602", "603"]

    def add(self, key="proof-a", approved=True, due=STAMP):
        growth.queue(self.db, growth.read_plan(draft(key, due)))
        if approved:
            growth.change_state(self.db, key, "draft", "approved")

    def run_cycle(self, timestamp=STAMP):
        with patch.object(growth, "now", return_value=timestamp):
            return growth.live_run(self.db, self.api, "70", timestamp)

    def test_approved_due_items_only_and_two_stage_publish(self):
        self.add()
        self.add("proof-b", approved=False)
        self.add("proof-c", due=STAMP + 3_600)
        self.run_cycle()
        self.api.create.assert_called_once()
        self.api.publish.assert_not_called()
        self.run_cycle()
        self.api.publish.assert_called_once_with("70", "501")
        self.assertEqual(growth.reel_row(self.db, "proof-a")["media"], "601")
        self.assertEqual(self.run_cycle(), [])
        self.assertNotIn("private", json.dumps(growth.report(self.db)))
        with self.assertRaises(growth.GrowthError):
            growth.queue(self.db, draft())

    def test_rolling_cap_and_meta_quota(self):
        for key in ("proof-a", "proof-b", "proof-c"):
            self.add(key)
        self.api.quota.return_value = (12, 12)
        self.assertEqual(self.run_cycle(), [])
        self.api.quota.return_value = (1, 12)
        self.run_cycle()
        self.run_cycle()
        self.assertEqual(self.api.create.call_count, 2)
        self.assertEqual(self.api.publish.call_count, 2)
        self.run_cycle(STAMP + growth.DAY + 1)
        self.assertEqual(self.api.create.call_count, 3)

    def test_uncertain_publish_is_fenced(self):
        self.add()
        self.run_cycle()
        self.api.publish.side_effect = growth.MetaError()
        self.run_cycle()
        self.assertEqual(growth.reel_row(self.db, "proof-a")["state"], "publishing")
        self.run_cycle(STAMP + 60)
        self.api.publish.assert_called_once()
        self.api.container.return_value = "PUBLISHED"
        self.run_cycle(STAMP + 120)
        self.assertEqual(growth.reel_row(self.db, "proof-a")["state"], "needs-media-id")
        self.api.request.return_value = {
            "id": "601", "owner": {"id": "70"}, "media_product_type": "REELS",
            "timestamp": growth.iso(STAMP),
        }
        growth.link(self.db, self.api, {"id": "70"}, "proof-a", "601")
        self.assertEqual(growth.reel_row(self.db, "proof-a")["media"], "601")

    def test_report_tracks_baseline_and_distinguishes_missing_data(self):
        with patch.object(growth, "now", return_value=STAMP):
            growth.save_profile(self.db, {"username": "example", "followers_count": 0})
            growth.save_profile(self.db, {"username": "example", "followers_count": 21})
        self.add()
        self.run_cycle()
        self.run_cycle()
        metric = dict.fromkeys(growth.METRICS)
        metric.update({"views": 100_000, "reach": 1_000, "shares": 7,
                       "reels_skip_rate": 0, "ig_reels_avg_watch_time": 15_000})
        self.api.insights.return_value = metric
        capture_time = STAMP + 31 * 3600
        with patch.object(growth, "now", return_value=capture_time):
            growth.capture(self.db, self.api, capture_time)
            growth.record_retention(self.db, "proof-a", {
                "captured_at": growth.iso(capture_time),
                "points": [{"second": 1, "percent": 85}, {"second": 4, "percent": 78}],
            })
        result = growth.report(self.db)
        self.assertEqual(result["net_new_followers"], 21)
        reel = result["reels"][0]
        snapshot = reel["snapshots"][0]
        self.assertEqual(snapshot["shares_per_1000_reached"], 7)
        self.assertIsNone(snapshot["saves_per_1000_reached"])
        self.assertEqual(snapshot["average_watch_percent"], 60)
        self.assertEqual(snapshot["metrics"]["reels_skip_rate"], 0)
        self.assertFalse(snapshot["within_window"])
        self.assertTrue(snapshot["boost_review_threshold_reached"])
        self.assertEqual(len(reel["observed_retention"]), 1)


    def test_repurpose_needs_a_comparable_account_baseline(self):
        def entry(index, views, *, mode="trial", experiment=None):
            return {
                "published": index, "mode": mode, "duration_seconds": 25,
                "experiment": experiment or f"series-{index}",
                "snapshots": [{
                    "within_window": True, "window_hours": 24, "metrics": {"views": views, "reach": 700},
                    "shares_per_1000_reached": 5, "saves_per_1000_reached": None,
                }],
            }

        peers = [entry(index, 500) for index in range(1, 6)]
        public = entry(6, 10_000, mode="public")
        same_test = entry(7, 10_000, experiment="new-format")
        candidate = entry(8, 1_000, experiment="new-format")
        growth.add_repurpose_signals([*peers, public, same_test, candidate])
        snapshot = candidate["snapshots"][0]
        self.assertEqual(snapshot["prior_comparable_reels"], 5)
        self.assertEqual(snapshot["views_vs_recent_median"], 2)
        self.assertTrue(snapshot["repurpose_candidate"])
        self.assertFalse(public["snapshots"][0]["repurpose_candidate"])

    def test_connect_verifies_handle_and_locks_workspace_to_account(self):
        with patch.dict(os.environ, {"IG_ACCESS_TOKEN": "secret", "IG_GROWTH_CREDENTIALS_DIR": str(self.folder)}):
            with patch.object(growth, "Meta") as client:
                client.return_value.profile.return_value = {"username": "other", "id": "71"}
                with self.assertRaises(growth.GrowthError):
                    growth.connect(self.db, "example", True)
                self.assertIsNone(growth.setting(self.db, "account"))
                growth.connect(self.db, "other", True)
                client.return_value.profile.return_value = {"username": "example", "id": "70"}
                with self.assertRaises(growth.GrowthError):
                    growth.connect(self.db, "example", True)
                with self.assertRaises(growth.GrowthError):
                    growth.read_client(self.db)
        self.assertFalse((self.folder / "71.token").exists())

    def test_command_line_drafts_without_meta(self):
        file = self.folder / "reel.json"
        file.write_text(json.dumps(draft()), encoding="utf-8")
        args = [sys.executable, str(CLI), "--workspace", str(self.folder / "cli")]
        command = subprocess.run([*args, "queue", str(file)], text=True, capture_output=True, check=True)
        self.assertEqual(json.loads(command.stdout)["state"], "draft")
        command = subprocess.run([*args, "approve", "proof-a"], text=True, capture_output=True)
        self.assertEqual(command.returncode, 1)
        self.assertIn("Connect the target account", command.stderr)


class MetaRequestTests(unittest.TestCase):
    def test_trial_and_public_payloads_are_explicit(self):
        api = growth.Meta("test-token")
        with patch.object(api, "request", return_value={"id": "501"}) as request:
            data = draft()
            self.assertEqual(api.create("70", data), "501")
            self.assertEqual(request.call_args.kwargs["body"]["trial_params"],
                             {"graduation_strategy": "MANUAL"})
            data["mode"] = "public"
            api.create("70", data)
            body = request.call_args.kwargs["body"]
            self.assertTrue(body["share_to_feed"])
            self.assertNotIn("trial_params", body)

    def test_unsupported_insight_keeps_supported_values(self):
        api = growth.Meta("test-token")

        def request(path, params):
            metric = params["metric"]
            if metric == "views":
                return {"data": [{"name": "views", "values": [{"value": 13}]}]}
            raise growth.MetaError(400, 100)

        with patch.object(api, "request", side_effect=request):
            values = api.insights("601")
        self.assertEqual(values["views"], 13)
        self.assertIsNone(values["reels_skip_rate"])


if __name__ == "__main__":
    unittest.main()
