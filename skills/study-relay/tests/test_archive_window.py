"""Regression tests for first-run recovery and per-course archive cursors."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from archive_window import commit, group, windows


class ArchiveRecovery(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.state_path = Path(self.temp.name) / "state.json"
        self.first = "2030-02-01T00:00:00+08:00"
        self.failed = "2030-02-01T23:45:00+08:00"
        self.next_night = "2030-02-02T23:45:00+08:00"
        self.state = {"courses": {key: {"first_scan": self.first, "last_success": None}
                                  for key in ("design", "statistics")}}
        self.state_path.write_text(json.dumps(self.state), encoding="utf-8")
        self.payload = {"timezone": "Etc/GMT-8", "courses": ["design", "statistics"],
                        "cutoff": self.failed, "turns": [], "unverified_courses": ["design"]}

    def test_first_partial_read_replays_prior_day_and_preserves_other_cursor(self):
        initial = group(self.payload, self.state)
        self.assertEqual(initial["retained_cutoffs"], {"design": None})
        self.assertEqual(commit(self.state_path, self.payload, ["statistics"])["committed"],
                         {"statistics": self.failed})
        saved = json.loads(self.state_path.read_text())
        self.assertEqual(saved["courses"]["design"], self.state["courses"]["design"])

        self.payload.update(cutoff=self.next_night, unverified_courses=[], turns=[
            {"course": "design", "id": "day-one", "timestamp": "2030-02-01T21:00:00+08:00", "kind": "study"},
            {"course": "statistics", "id": "late", "timestamp": "2030-02-01T23:55:00+08:00", "kind": "study"},
        ])
        start = windows(self.payload, saved)[1]
        self.assertEqual(start["design"]["start"], self.first)
        self.assertEqual(start["statistics"]["start"], self.failed)
        recovered = group(self.payload, saved)
        self.assertEqual(set(recovered["study"]["design"]), {"2030-02-01"})
        self.assertEqual(set(recovered["study"]["statistics"]), {"2030-02-01"})

        # Simulate a failed design log write by committing only the other course.
        commit(self.state_path, self.payload, ["statistics"])
        saved = json.loads(self.state_path.read_text())
        self.assertIsNone(saved["courses"]["design"]["last_success"])
        self.assertEqual(saved["courses"]["design"]["first_scan"], self.first)
        self.assertEqual(saved["courses"]["statistics"]["last_success"], self.next_night)
        self.assertEqual(set(group(self.payload, saved)["study"]["design"]), {"2030-02-01"})

    def test_reject_commit_after_incomplete_read(self):
        before = self.state_path.read_bytes()
        with self.assertRaises(ValueError):
            commit(self.state_path, self.payload, ["design", "statistics"])
        self.assertEqual(self.state_path.read_bytes(), before)

    def test_scaffold_preserves_saved_boundary_on_roster_change(self):
        work = Path(self.temp.name) / "workspace"
        spec = Path(self.temp.name) / "spec.json"
        args = [sys.executable, str(SCRIPTS / "scaffold.py"), "--workspace", str(work),
                "--spec", str(spec), "--update-roster"]
        roster = {"term": "Trial", "timezone": "Etc/UTC", "courses": [{"key": "design"}]}
        spec.write_text(json.dumps(roster))
        subprocess.run(args, check=True, capture_output=True)
        cursors = work / ".study-system/archive-state.json"
        existing = json.loads(cursors.read_text())
        self.assertIsNone(existing["courses"]["design"]["last_success"])
        existing["courses"]["design"]["first_scan"] = self.first
        cursors.write_text(json.dumps(existing))
        roster["courses"].append({"key": "statistics"})
        spec.write_text(json.dumps(roster))
        subprocess.run(args, check=True, capture_output=True)
        saved = json.loads(cursors.read_text())
        self.assertEqual(saved["courses"]["design"], existing["courses"]["design"])
        self.assertTrue(saved["courses"]["statistics"]["first_scan"])


if __name__ == "__main__":
    unittest.main()
