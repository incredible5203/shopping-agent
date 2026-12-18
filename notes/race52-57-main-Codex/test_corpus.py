"""Offline checks for source boundaries, deterministic sampling and input isolation."""

from collections import Counter
import json
import lzma
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import corpus


def export(*args):
    data = subprocess.check_output(
        [sys.executable, "-I", "-B", str(ROOT / "corpus.py"), "export", *args])
    return [json.loads(line) for line in data.splitlines()]


class CorpusTests(unittest.TestCase):
    def test_all_inputs_are_real_first_exchanges(self):
        rows = export()
        self.assertEqual(len(rows), 540)
        by_id = {r["task_id"]: r for r in rows}
        self.assertEqual(len(by_id), 540)
        self.assertEqual(len({tuple(sorted(r["input"].items())) for r in rows}), 540)
        index = (ROOT / "tasks.jsonl").read_bytes()
        for line in index.splitlines():
            task = json.loads(line)
            self.assertIsNone(task["initial_request"])
            sample = by_id.pop(task["task_id"])
            episode = next(e for e in task["episodes"] if e["dialogue"])
            turn = episode["dialogue"][0]
            self.assertEqual(sample["episode_result_id"], episode["episode_result_id"])
            self.assertEqual(sample["step"], turn["step"])
            self.assertEqual(sample["input"], dict(agent_question=turn["agent"], shopper_reply=turn["shopper"]))
        self.assertFalse(by_id)

    def test_balanced_reproducible_subset(self):
        args = ("--race", "56", "--race", "57", "--per-family", "2")
        rows = export(*args, "--seed", "42")
        self.assertEqual(rows, export(*args, "--seed", "42"))
        self.assertNotEqual(rows, export(*args, "--seed", "43"))
        self.assertEqual(Counter(r["race_number"] for r in rows), {56: 6, 57: 6})
        self.assertEqual(sorted(Counter(r["family"] for r in rows).values()), [2] * 6)

    def test_wrong_phase_unreleased_or_duplicate_item_rejected(self):
        raw = lzma.decompress((ROOT / "source/rosters.json.xz").read_bytes())
        for fault in ("phase", "release", "duplicate"):
            with self.subTest(fault=fault):
                entry = json.loads(raw)["races"][0]
                source = entry["rosters"][0]
                group = source["body"]["generated_results"][0]
                if fault == "phase":
                    source["body"]["problems"][0]["phase"] = "QUALIFYING"
                elif fault == "release":
                    group["items"]["detail_released"] = False
                else:
                    items = group["items"]["items"]
                    items[1]["item_id"] = items[0]["item_id"]
                with self.assertRaises(ValueError):
                    corpus.check_roster(source, entry["race"])

    def test_mismatched_feedback_rejected(self):
        with lzma.open(ROOT / "source/race52.jsonl.xz") as f:
            envelope = json.loads(next(f))
        with lzma.open(ROOT / "source/rosters.json.xz") as f:
            entry = json.load(f)["races"][0]
        _, items = corpus.check_roster(entry["rosters"][0], entry["race"])
        envelope["body"]["task_id"] = "unrelated"
        with self.assertRaises(ValueError):
            corpus.episode_row(envelope, 1, items)


if __name__ == "__main__":
    unittest.main()
