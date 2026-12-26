"""trader/stop_gate.py tests, with week 4's real plans."""

import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout

from _load import load

gate = load("trader", "stop_gate")


class Check(unittest.TestCase):
    def test_ul_too_tight(self):
        code, line = gate.check({"symbol": "UL", "entry": 65.51, "stop": 65.40})
        self.assertEqual(code, 1)
        self.assertIn("SKIP", line)
        self.assertIn("0.17%", line)

    def test_jnj_too_tight(self):
        code, _ = gate.check({"symbol": "JNJ", "entry": 257.61, "stop": 256.92})
        self.assertEqual(code, 1)

    def test_tln_passes(self):
        code, line = gate.check({"symbol": "TLN", "entry": 429.32, "stop": 422.51})
        self.assertEqual(code, 0)
        self.assertIn("PASS", line)

    def test_exactly_at_minimum_passes(self):
        code, _ = gate.check({"symbol": "X", "entry": 100.0, "stop": 99.70})
        self.assertEqual(code, 0)

    def test_custom_minimum(self):
        code, _ = gate.check({"symbol": "XOM", "entry": 159.03, "stop": 158.09}, min_pct=0.7)
        self.assertEqual(code, 1)

    def test_bad_plans(self):
        self.assertEqual(gate.check({"symbol": "A"})[0], 2)
        self.assertEqual(gate.check({"symbol": "A", "entry": 10, "stop": 11})[0], 2)


class Cli(unittest.TestCase):
    def test_reads_plan_file(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "plan.json")
            with open(p, "w") as f:
                json.dump({"symbol": "FSK", "entry": 11.03, "stop": 10.93}, f)
            out = io.StringIO()
            with redirect_stdout(out):
                code = gate.main(["--plan", p])
            self.assertEqual(code, 0)
            self.assertIn("FSK: PASS", out.getvalue())

    def test_missing_file(self):
        out = io.StringIO()
        with redirect_stdout(out):
            code = gate.main(["--plan", "/nonexistent/plan.json"])
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
