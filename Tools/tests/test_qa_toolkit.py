"""Unit and integration tests for PushBox QA Toolkit (runs with unittest or pytest)."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
DATA_DIR = ROOT.parent / "HtmlEditor" / "DT_GameDataTable"

from qa_toolkit.models import Level
from qa_toolkit.parser import parse_csv_text, parse_level_file
from qa_toolkit.report import analyze_paths
from qa_toolkit.rules import validate_level
from qa_toolkit.solver import solve

HEADER = "行命名,LevelNum,X,Y,ActorType\n"


def parse_rows(rows: list[tuple[int, int, str]], level_num: int = 1):
    text = HEADER + "".join(
        f"{i},{level_num},{x},{y},{actor}\n" for i, (x, y, actor) in enumerate(rows, start=1)
    )
    return parse_csv_text(text)


def ascii_level(lines: list[str]) -> Level:
    mapping = {"#": "Wall", "@": "Player", "$": "Box", ".": "Goal", " ": "Empty"}
    cells = [[mapping[ch] for ch in line] for line in lines]
    return Level(level_num=1, width=len(cells[0]), height=len(cells), cells=cells)


def rect_level(inner: list[str]) -> Level:
    """Pad an ASCII box with a wall border."""
    width = max(len(row) for row in inner)
    padded = [row.ljust(width) for row in inner]
    return ascii_level(["#" * (width + 2)] + ["#" + row + "#" for row in padded] + ["#" * (width + 2)])


class TestParser(unittest.TestCase):
    def test_parses_real_level_1(self):
        result = parse_level_file(DATA_DIR / "level_1.csv")
        self.assertIsNotNone(result.level)
        self.assertEqual(result.level.width, 20)
        self.assertEqual(result.level.height, 15)
        self.assertEqual(len(result.level.players), 1)
        self.assertEqual(len(result.level.boxes), 1)
        self.assertEqual(len(result.level.goals), 1)
        self.assertEqual([i for i in result.issues if i.severity == "error"], [])

    def test_missing_required_column(self):
        result = parse_csv_text("LevelNum,X,Y\n1,0,0\n")
        self.assertIsNone(result.level)
        self.assertEqual(result.issues[0].code, "CSV001")

    def test_duplicate_coordinate_reported(self):
        result = parse_rows([(0, 0, "Player"), (0, 0, "Box")])
        self.assertIn("GRID001", [i.code for i in result.issues])

    def test_unknown_actor_reported(self):
        result = parse_rows([(0, 0, "Player"), (1, 0, "Rock")])
        self.assertIn("CSV004", [i.code for i in result.issues])

    def test_incomplete_grid_reported(self):
        result = parse_rows([(0, 0, "Player"), (2, 0, "Box")])
        self.assertIn("GRID002", [i.code for i in result.issues])

    def test_inconsistent_level_num_reported(self):
        text = HEADER + "1,1,0,0,Player\n2,2,1,0,Box\n3,2,0,0,Goal\n"
        result = parse_csv_text(text)
        self.assertIn("RULE004", [i.code for i in result.issues])


class TestRules(unittest.TestCase):
    def test_valid_minimal_level(self):
        level = rect_level(["@$.", "   "])
        self.assertEqual(validate_level(level), [])

    def test_missing_player(self):
        level = rect_level([" $.", "   "])
        self.assertIn("RULE001", [i.code for i in validate_level(level)])

    def test_multiple_players(self):
        level = rect_level(["@$@.", "   "])
        self.assertIn("RULE001", [i.code for i in validate_level(level)])

    def test_box_goal_count_mismatch(self):
        level = rect_level(["@$..", "   "])
        self.assertIn("RULE002", [i.code for i in validate_level(level)])

    def test_no_box_or_goal(self):
        level = rect_level(["@", " "])
        self.assertIn("RULE003", [i.code for i in validate_level(level)])


class TestSolver(unittest.TestCase):
    def test_one_push(self):
        result = solve(rect_level(["@$.", "  "]))
        self.assertTrue(result.solvable)
        self.assertEqual(result.pushes, 1)

    def test_unsolvable_when_box_in_corner(self):
        level = rect_level([" $ ", "@ ."])
        result = solve(level)
        self.assertFalse(result.solvable)

    def test_real_levels_are_solvable(self):
        expected = {"demo1.csv": 1, "level_1.csv": 4, "level_2.csv": 5, "level_3.csv": 10, "level_4.csv": 11}
        for name, pushes in expected.items():
            with self.subTest(name=name):
                result = parse_level_file(DATA_DIR / name)
                solved = solve(result.level)
                self.assertTrue(solved.solvable)
                self.assertEqual(solved.pushes, pushes)


class TestReport(unittest.TestCase):
    def test_all_real_levels_pass(self):
        results = analyze_paths([DATA_DIR])
        self.assertEqual(len(results), 5)
        self.assertTrue(all(r["passed"] for r in results))
        self.assertTrue(all(r["solvable"] for r in results))
        self.assertEqual(sum(r["issues"].__len__() for r in results), 0)

    def test_invalid_file_fails_and_skips_solver(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "bad.csv"
            p.write_text(HEADER + "1,1,0,0,Player\n2,1,1,0,Rock\n", encoding="utf-8")
            result = analyze_paths([p])[0]
            self.assertFalse(result["passed"])
            self.assertIsNone(result["solvable"])
            self.assertIn("CSV004", [i["code"] for i in result["issues"]])


if __name__ == "__main__":
    unittest.main(verbosity=2)
