"""Regression tests for the catalog and repository files."""

import hashlib
import io
import re
import unittest
from contextlib import redirect_stdout
from itertools import product
from unittest.mock import patch

import run_all

ROOT = run_all.ROOT
CASES = list(run_all.load_cases())
LICENSE_HASH = "cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30"


class CaseTests(unittest.TestCase):
    def replay(self, number):
        case = CASES[number - 1]
        self.assertEqual(case.CASE_ID, f"APF-{number:02d}")
        self.assertIs(case.naive(case.BROKEN), True)
        self.assertEqual(case.reference(case.BROKEN), case.EXPECTED)
        self.assertTrue(case.EXPECTED.strip())
        self.assertIs(case.naive(case.CLEAN), True)
        self.assertIsNone(case.reference(case.CLEAN))
        return case

    def test_01_snapshot_before_expiry(self):
        c = self.replay(1)
        self.assertIn("before 100", c.reference(dict(c.CLEAN, observed_at=99)))
        self.assertIsNotNone(c.reference(dict(c.CLEAN, unused=False)))

    def test_02_distinct_orders(self):
        c = self.replay(2)
        split = {"due": {"x": 40, "y": 40}, "settled": (("x", "a", 40), ("y", "b", 40))}
        self.assertIsNone(c.reference(split))
        self.assertIn("80 against 40", c.EXPECTED)

    def test_03_use_without_transfer(self):
        c = self.replay(3)
        self.assertIn("Cancellation", c.EXPECTED)
        self.assertIsNotNone(c.reference(dict(c.CLEAN, transfer=False)))

    def test_04_exclusive_endpoints(self):
        c = self.replay(4)
        for t in (19, 20, 21, 39, 40, 41):
            self.assertEqual(c.reference(dict(c.BROKEN, block_time=t)) is None, 20 < t < 40)

    def test_05_remaining_credit(self):
        c = self.replay(5)
        for n in (1, 29, 30, 31, 100):
            self.assertEqual(c.reference(dict(c.CLEAN, new_credit=n)) is None, n <= 30)

    def test_06_sequence_is_channel_local(self):
        c = self.replay(6)
        self.assertIn("first", c.reference(dict(c.BROKEN, sequence=99)))
        self.assertIsNotNone(c.reference(dict(c.CLEAN, sequence=0)))

    def test_07_job_state(self):
        c = self.replay(7)
        self.assertIn("Submitted", c.EXPECTED)
        self.assertIn("Funded", c.reference(dict(c.BROKEN, state="Funded")))

    def test_08_validation_binding(self):
        c = self.replay(8)
        self.assertIn("h1", c.reference(dict(c.BROKEN, score=100)))
        self.assertIsNone(c.reference(dict(c.CLEAN, score=90)))
        self.assertIsNotNone(c.reference(dict(c.CLEAN, agent=9)))

    def test_09_one_unit_excess(self):
        c = self.replay(9)
        self.assertIn("Excess 1.", c.reference(dict(c.BROKEN, funds={"P": 119})))
        self.assertIsNone(c.reference(dict(c.BROKEN, funds={"P": 120})))

    def test_10_independent_allocation_search(self):
        c = self.replay(10)
        # Each payment covers two whole claims in this equal-size example.
        # Enumerate assignments, including leaving claims unpaid.
        choices = [("P",), ("Q",), ("P", "Q")]
        for links in product(choices, repeat=4):
            row = dict(c.BROKEN, links=dict(zip("ABCD", links)))
            plans = product(*(options + (None,) for options in links))
            missed = min(p.count(None) for p in plans
                         if p.count("P") <= 2 and p.count("Q") <= 2)
            self.assertEqual(c.gap(row, tuple("ABCD"))[0], missed * 50)
            self.assertEqual(c.reference(row) is None, missed == 0)


class RunnerTests(unittest.TestCase):
    def test_success_and_stable_output(self):
        outputs = []
        for _ in range(2):
            with redirect_stdout(io.StringIO()) as out:
                self.assertEqual(run_all.main(), 0)
            outputs.append(out.getvalue())
        self.assertEqual(outputs[0], outputs[1])
        self.assertTrue(outputs[0].isascii())
        self.assertEqual(outputs[0].count("DETECTED"), 10)

    def test_reject_incomplete_replay(self):
        with patch.object(run_all, "load_cases", return_value=CASES[:-1]), redirect_stdout(io.StringIO()):
            self.assertEqual(run_all.main(), 1)

    def test_reject_wrong_verdict_or_control(self):
        c = CASES[0]
        for field, value in [("EXPECTED", "wrong reason"), ("CLEAN", c.BROKEN),
                             ("naive", lambda row: False), ("reference", lambda row: None)]:
            with patch.object(c, field, value), patch.object(run_all, "load_cases", return_value=CASES):
                with redirect_stdout(io.StringIO()):
                    self.assertEqual(run_all.main(), 1)


class FileTests(unittest.TestCase):
    def test_license(self):
        raw = (ROOT / "LICENSE").read_bytes()
        self.assertEqual(raw.count(b"\n"), 202)
        self.assertEqual(hashlib.sha256(raw).hexdigest(), LICENSE_HASH)

    def test_catalog_structure(self):
        files = sorted((ROOT / "cases").glob("*.py"))
        self.assertEqual(len(files), 10)
        for path in files:
            self.assertLess(len(path.read_bytes().splitlines()), 80)
        self.assertEqual(len((ROOT / "CONTRIBUTING.md").read_bytes().splitlines()), 25)
        readme = (ROOT / "README.md").read_text(encoding="ascii")
        rows = re.findall(r"^\| (APF-\d{2}) \|", readme, re.M)
        self.assertEqual(rows, [c.CASE_ID for c in CASES])

    def test_json_output_and_ci_files(self):
        import json
        import subprocess
        import sys
        outputs = []
        for _ in range(2):
            proc = subprocess.run([sys.executable, "-B", "run_all.py", "--json"],
                                  cwd=ROOT, text=True, capture_output=True, timeout=5)
            self.assertEqual(proc.returncode, 0)
            self.assertTrue(proc.stdout.isascii())
            outputs.append(proc.stdout)
        self.assertEqual(outputs[0], outputs[1])
        payload = json.loads(outputs[0])
        self.assertEqual(payload["schema"], "agent-payment-failures.v1")
        self.assertEqual(payload["count"], 10)
        self.assertEqual(payload["passed"], 10)
        self.assertEqual(len(payload["cases"]), 10)
        with patch.object(run_all, "load_cases", return_value=CASES[:-1]), redirect_stdout(io.StringIO()) as err_out:
            self.assertEqual(run_all.main(as_json=True), 1)
        err_payload = json.loads(err_out.getvalue())
        self.assertEqual(err_payload["passed"], 9)
        wf = (ROOT / ".github" / "workflows" / "test.yml").read_text(encoding="ascii")
        self.assertIn("persist-credentials: false", wf)
        uses_lines = re.findall(r"^\s*-?\s*uses:\s*([^\s#]+)", wf, re.M)
        self.assertGreaterEqual(len(uses_lines), 2)
        for ref in uses_lines:
            self.assertRegex(ref, r"^[\w.-]+/[\w.-]+@[0-9a-f]{40}$")
        self.assertTrue((ROOT / ".gitignore").is_file())


if __name__ == "__main__":
    unittest.main()
