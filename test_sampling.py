"""Checks for the fixed reference study and the paired experiment."""
import csv
from pathlib import Path
import tempfile
import unittest
from xml.etree import ElementTree

from sensitivity import LAST_COMMAND, study, write_study


class SampleStudyTests(unittest.TestCase):
    def test_clear_to_contact(self):
        rows = {r["sample_ms"]: r for r in study()}
        self.assertAlmostEqual(LAST_COMMAND, 1.62142857, places=7)
        self.assertFalse(rows[100]["contact"])
        self.assertTrue(rows[125]["contact"])
        self.assertAlmostEqual(rows[125]["relative_impact_mps"], 1.)
        self.assertLess(rows[110]["command_s"], rows[100]["command_s"])

    def test_artifacts(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            write_study(out)
            ElementTree.parse(out / "sampling.svg")
            with (out / "sampling.csv").open(encoding="utf-8") as f:
                self.assertEqual(len(list(csv.DictReader(f))), 6)

