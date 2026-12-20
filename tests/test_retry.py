"""Bounded model, independent ledger, CLI and saved demo regressions."""

import json
import subprocess
import sys
import unittest
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from policies import BUILTINS, atomic, fresh, hold, separate
from race import WORLDS, example, explore, first_double, replay
from report import TEMPLATE, build
from retry import record
from sqlite_check import matrix
from verify_trace import check

ROOT = TEMPLATE.parent


class Interleavings(unittest.TestCase):
    def test_expired_same_input_different_interleaving(self):
        for path in ("11122", "22211"):
            self.assertEqual(len(replay(separate, "expired", path).charges), 1)
        race = replay(separate, "expired", "121122")
        self.assertEqual(race.charges, ("B", "C"))
        self.assertEqual([s.result for s in race.steps[:2]], [None, None])
        self.assertEqual(first_double(race), 6)
        runs = list(explore(separate, "expired"))
        self.assertEqual(Counter(len(s.charges) for s in runs), {1: 6, 2: 12})
        self.assertEqual(example(runs), race)

    def test_independent_sql_schedules(self):
        for guarded, policy, count in [(False, separate, 18), (True, atomic, 6)]:
            simulated = {s.path: len(s.charges)*100 for s in explore(policy, "expired")}
            self.assertEqual(len(simulated), count)
            self.assertEqual(simulated, matrix(guarded))

    def test_ledger_enforces_tokens_only(self):
        lost = replay(fresh, "lost", "12")
        late = replay(fresh, "late", "12L")
        self.assertEqual(lost.steps, late.steps[:2])
        self.assertEqual(late.charges, ("B", "C", "A"))
        self.assertEqual(first_double(late), 2)
        self.assertEqual(replay(atomic, "late", "12L").charges, ("A",))

    def test_progress_and_worker_stop(self):
        self.assertEqual(replay(hold, "lost", "").charges, ())
        self.assertEqual(replay(hold, "late", "L").charges, ("A",))
        self.assertEqual(replay(atomic, "expired", "X22").charges, ("B",))
        for w in WORLDS:
            for run in explore(atomic, w, crashes=True):
                self.assertEqual(len(run.charges), 1)

    def test_complete_replays(self):
        count = 0
        for policy in BUILTINS.values():
            for world in WORLDS:
                seen = set()
                for run in explore(policy, world, crashes=True):
                    self.assertNotIn(run.path, seen)
                    seen.add(run.path)
                    self.assertEqual(replay(policy, world, run.path), run)
                    self.assertEqual(check(record(run)), len(run.charges))
                    count += 1
        self.assertEqual(count, 73)

    def test_reject_invalid_schedule(self):
        for bad in ["12", "X12", "111", "12L", "XY", "111222"]:
            with self.assertRaises(ValueError):
                replay(atomic, "expired", bad)

    def test_reject_modified_trace(self):
        run = replay(separate, "expired", "121122")
        for field, altered in (("charges", ["B"]), ("path", "121212"),
                               ("world", "late"), ("extra", True)):
            with self.assertRaises(ValueError):
                check(dict(record(run), **{field: altered}))
        for index, col, value in [(0, 3, "C"), (2, 2, "C"), (5, 3, "duplicate")]:
            doc = record(run)
            doc["steps"][index][col] = value
            with self.assertRaises(ValueError):
                check(doc)

    def test_invalid_policy(self):
        def excessive(io):
            for _ in range(5):
                io.read()

        for policy in (excessive, lambda io: io.send("unknown"), lambda io: "skip"):
            with self.assertRaises(ValueError):
                list(explore(policy, "expired"))

    def test_view_matches_all_traces(self):
        view = build()
        self.assertEqual(TEMPLATE.read_text(encoding="ascii"), view)
        self.assertIn("connect-src 'none'", view)
        self.assertIn("if (!cursor && r.steps.length)", view)
        self.assertIn("if (cursor < r.steps.length && 'XY'.includes(r.path[cursor-1]))", view)

    def test_retry_cli_skips_bytecode_without_flag(self):
        import shutil
        with TemporaryDirectory() as temp:
            copy_dir = Path(temp) / "repo"
            shutil.copytree(ROOT, copy_dir, ignore=shutil.ignore_patterns("__pycache__"))
            proc = subprocess.run([sys.executable, "retry.py", "--policy", "atomic"],
                                  cwd=copy_dir, text=True, capture_output=True, timeout=5)
            self.assertEqual(proc.returncode, 0)
            self.assertFalse((copy_dir / "__pycache__").exists())


class Commands(unittest.TestCase):
    @staticmethod
    def invoke(*args, script="retry.py", stdin=None):
        return subprocess.run([sys.executable, "-B", script, *args], cwd=ROOT, input=stdin,
                              text=True, capture_output=True, timeout=5)

    def test_exit_codes_and_trace(self):
        self.assertEqual(self.invoke("--demo", script="run_all.py").returncode, 0)
        self.assertEqual(self.invoke("--policy", "atomic", "--crashes").returncode, 0)
        self.assertEqual(self.invoke("--policy", "hold").returncode, 1)
        self.assertEqual(self.invoke("--replay", "21").returncode, 2)
        result = self.invoke("--world", "expired", "--json")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout)["path"], "121122")
        verified = self.invoke(script="verify_trace.py", stdin=result.stdout)
        self.assertEqual(verified.returncode, 0)
        self.assertIn("total=200", verified.stdout)
        self.assertEqual(self.invoke(script="verify_trace.py", stdin="{}").returncode, 2)

    def test_custom_handler_and_report(self):
        with TemporaryDirectory() as temp:
            policy = Path(temp) / "policy.py"
            page = Path(temp) / "result.html"
            policy.write_text("def recover(io):\n    io.send(io.fresh)\n", encoding="ascii")
            args = ["--adapter", str(policy), "--world", "late", "--report", str(page)]
            result = self.invoke(*args)
            self.assertEqual(result.returncode, 1)
            self.assertIn("Total $300", result.stdout)
            self.assertNotIn(temp, page.read_text(encoding="ascii"))
            self.assertEqual(self.invoke(*args).returncode, 2)
            policy.write_text("def recover(io):\n    io.send(io.claim(io.fresh)"
                              " if io.expired_unused else 'A')\n", encoding="ascii")
            self.assertEqual(self.invoke("--adapter", str(policy), "--crashes").returncode, 0)
