"""Long-horizon counting and Python-only interactive replay."""

import base64
import gzip
import json
import tempfile
import unittest
from pathlib import Path

from rally.endurance import MARKS, describe, play, reached
from rally.player import Player
from rally.replay import MARK, record_pair, write
from rally.run import simulate
from rally.scene import Case


class EnduranceTests(unittest.TestCase):
    def test_checkpoint_deadline(self):
        self.assertFalse(reached({"reason": "drop", "completed": 7, "return_s": []}, 8))
        row = {"reason": "drop", "completed": 8, "return_s": [0.41 * n for n in range(1, 8)] + [6.0]}
        self.assertTrue(reached(row, 8))
        row["return_s"][-1] += 0.002
        self.assertFalse(reached(row, 8))

    def test_full_run_matches_short_prefix(self):
        short_events = []
        short = simulate(Case(14, "stress"), Player, log=short_events)
        long = play(Case(14, "stress", False, MARKS[-1]))
        observed = [a["time"] for a in short_events if a["kind"] == "hit"][1:]
        self.assertEqual(observed, long["return_s"][:8])
        self.assertEqual(short["passed"], reached(long, 8))
        self.assertEqual(long["passed"], reached(long, 64))
        twins = [
            long,
            {**long, "flip": True, "passed": False, "reason": "window", "completed": 0, "return_s": []},
        ]
        data = describe(twins)
        self.assertEqual(data["full"]["both"], 0)
        self.assertTrue(all(x["both"] == 0 for x in data["checkpoints"]))
        self.assertEqual(data["checkpoints"][0]["passed"], 1)

    def test_new_replay_uses_its_own_cases(self):
        clips = record_pair(14, "stress", 2, "rally.player:Player", True)
        self.assertEqual(len(clips), 4)
        for i in (0, 1):
            side = clips[i]
            self.assertEqual(side["score"], simulate(Case(14, "stress", bool(i), 2), Player))
            self.assertEqual(side["score"]["flip"], clips[i + 2]["score"]["flip"])
            self.assertEqual(side["series"][1]["rgb"], clips[i + 2]["series"][1]["rgb"])
        with tempfile.TemporaryDirectory() as temp:
            filename = Path(temp) / "replay.html"
            write(clips, filename)
            src = filename.read_text(encoding="utf-8")
            block = src.split(MARK, 1)[1].split("</script>", 1)[0]
            archive = json.loads(gzip.decompress(base64.b64decode(block)))
            self.assertEqual(len(archive["clips"]), 4)
            self.assertEqual(archive["clips"][0]["score"]["seed"], 14)
            self.assertIn("meshes", archive)
            with self.assertRaises(FileExistsError):
                write(clips, filename)


if __name__ == "__main__":
    unittest.main()
