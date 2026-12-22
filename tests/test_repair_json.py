"""Tests for skills/json-repair/repair_json.py. Run: python3 -m unittest discover -s tests -v"""
import importlib.util
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "json-repair" / "repair_json.py"
spec = importlib.util.spec_from_file_location("repair_json", SCRIPT)
repair_json = importlib.util.module_from_spec(spec)
spec.loader.exec_module(repair_json)


def repair(text):
    return repair_json.repair_one(text)["value"]


class StringContentsStayAsTyped(unittest.TestCase):
    def test_string_value_with_none_and_curly_quotes(self):
        # Reviewer case: "None" is text, not the Python value None.
        self.assertEqual(repair('{"name":"None",}'), {"name": "None"})
        # A string value that holds None and curly quotes must come back unchanged.
        src = '{"name": "None", "quote": "she said \u201chi\u201d and \u2018bye\u2019",}'
        self.assertEqual(
            repair(src),
            {"name": "None", "quote": "she said \u201chi\u201d and \u2018bye\u2019"},
        )

    def test_python_words_inside_strings(self):
        self.assertEqual(
            repair('{"a": "True", "b": "False", "c": "None", "d": "None of True",}'),
            {"a": "True", "b": "False", "c": "None", "d": "None of True"},
        )

    def test_escaped_quotes_do_not_end_the_string(self):
        self.assertEqual(repair(r'{"a": "say \"None\"", "b": None,}'), {"a": 'say "None"', "b": None})
        self.assertEqual(repair(r'{"a": "x\\", "b": None,}'), {"a": "x\\", "b": None})

    def test_single_quoted_strings_keep_contents(self):
        self.assertEqual(repair("{'a': 'None', 'b': True}"), {"a": "None", "b": True})

    def test_curly_quoted_strings_keep_contents(self):
        self.assertEqual(
            repair("{\u201ca\u201d: \u201cTrue\u201d, \u201cb\u201d: [None, \u2018x\u2019,],}"),
            {"a": "True", "b": [None, "x"]},
        )


class RealFixesStillWork(unittest.TestCase):
    def test_python_literals_outside_strings(self):
        self.assertEqual(repair('{"a": True, "b": False, "c": None}'), {"a": True, "b": False, "c": None})
        self.assertEqual(repair("[True, False, None,]"), [True, False, None])

    def test_similar_words_are_not_swapped(self):
        with self.assertRaises(ValueError):
            repair('{"a": True, "b": NoneX, "c": myNone}')

    def test_smart_quote_marks_become_straight(self):
        self.assertEqual(repair("{\u201cname\u201d: \u201cAda\u201d, \u201cok\u201d: True,}"), {"name": "Ada", "ok": True})

    def test_sample_file(self):
        text = (ROOT / "samples" / "broken.json").read_text(encoding="utf-8")
        self.assertEqual(
            repair(text),
            {"name": "Ada Lovelace", "active": True, "email": "ada@example.com", "tags": ["math", "programming"]},
        )

    def test_command_line(self):
        p = subprocess.run(
            [sys.executable, str(SCRIPT), "-"],
            input='{"name":"None",}',
            capture_output=True,
            text=True,
        )
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(json.loads(p.stdout), {"name": "None"})


if __name__ == "__main__":
    unittest.main()
