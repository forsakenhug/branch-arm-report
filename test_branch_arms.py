from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from branch_arms import inspect

HERE = Path(__file__).resolve().parent
TARGET = r"C:\proof\src\fixture.js"


def arm(start, end, line=4):
    return {"start": {"line": line, "column": start},
            "end": {"line": line, "column": end}}


def fixture():
    return {TARGET: {
        "path": TARGET,
        "branchMap": {
            "0": {"type": "binary-expr", "locations": [arm(8, 17), arm(21, 25)]},
            "1": {"type": "binary-expr", "locations": [arm(28, 33), arm(37, 41)]},
            "2": {"type": "cond-expr", "locations": [arm(46, 47), arm(50, 51)]},
        },
        "b": {"0": [3, 0], "1": [2, 0], "2": [1, 0]},
    }}


class ReportTest(unittest.TestCase):
    def test_three_ranges_on_same_line(self):
        self.assertEqual(
            [(x[1], x[2], x[3], x[4], x[5]) for x in inspect(fixture())],
            [("4:22-4:26", "0", "binary-expr", 2, [3, 0]),
             ("4:38-4:42", "1", "binary-expr", 2, [2, 0]),
             ("4:51-4:52", "2", "cond-expr", 2, [1, 0])])

    def test_fully_covered_and_no_files(self):
        report = fixture()
        report[TARGET]["b"] = {str(i): [1, 1] for i in range(3)}
        self.assertEqual(inspect(report), [])
        self.assertEqual(inspect({}), [])

    def test_first_and_third_arms(self):
        report = fixture()
        report[TARGET]["branchMap"]["1"]["locations"] = [arm(1, 2), arm(3, 4), arm(5, 6)]
        report[TARGET]["b"]["1"] = [0, 2, 0]
        self.assertEqual([x[4] for x in inspect(report) if x[2] == "1"], [1, 3])

    def test_unknown_location_not_assigned_branch_range(self):
        report = fixture()
        b = report[TARGET]["branchMap"]["0"]
        b["loc"] = arm(99, 101)
        b["locations"][1] = {}
        self.assertEqual(inspect(report)[0][1], "unknown location")

    def test_invalid_alignment_and_bad_counts(self):
        for counts in ([0], [False, 1], [-1, 1], [0.0, 1]):
            report = fixture()
            report[TARGET]["b"]["0"] = counts
            with self.subTest(counts=counts), self.assertRaises(ValueError):
                inspect(report)
        report = fixture()
        report[TARGET]["b"]["orphan"] = [0]
        with self.assertRaises(ValueError):
            inspect(report)

    def test_report_never_mutated(self):
        report = fixture()
        snapshot = deepcopy(report)
        inspect(report)
        self.assertEqual(report, snapshot)

    def test_cli_on_exact_file_then_json_error(self):
        with TemporaryDirectory() as folder:
            target = Path(folder, "coverage-final.json")
            raw = json.dumps(fixture()).encode()
            target.write_bytes(raw)
            command = [sys.executable, "-B", str(HERE / "branch_arms.py"), str(target)]
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("Uncovered branch arms: 3", result.stdout)
            self.assertIn(json.dumps(TARGET), result.stdout)
            self.assertEqual(target.read_bytes(), raw)
            target.write_bytes(b"{")
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn("branch-arm-report:", result.stderr)
            self.assertEqual(result.stdout, "")


if __name__ == "__main__":
    unittest.main()
