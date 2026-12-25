"""Offline regression tests for the read-only paired-estimate validator."""

from __future__ import annotations

import copy
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from validate_estimates import HEADERS, decimal_hours, validate_pair


class EstimateValidationTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR"))
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.detailed = self.root / "detailed.csv"
        self.summary = self.root / "short.csv"
        self.rows = [
            ["Integrate the service", "Verified scope and acceptance.", "1,5"],
            ["Verify the flow", "Prepared data and observed results.", "0,5"],
            ["Uncertainty reserve", "Approved reserve over base tasks.", "0,4"],
        ]
        self.brief = [[r[0], "Brief outcome. Details: detailed.csv.", r[2]] for r in self.rows]
        self.write_pair()

    def write(self, path, rows, *, headers=HEADERS, bom=True, quoting=csv.QUOTE_ALL):
        stream = io.StringIO(newline="")
        writer = csv.writer(stream, delimiter=";", quoting=quoting, lineterminator="\n")
        writer.writerow(headers)
        writer.writerows(rows)
        path.write_bytes(("\ufeff" if bom else "").encode("utf-8") + stream.getvalue().encode("utf-8"))

    def write_pair(self):
        self.write(self.detailed, self.rows)
        self.write(self.summary, self.brief)

    def assert_fails(self, phrase, **options):
        result = validate_pair(self.detailed, self.summary, **options)
        self.assertEqual("FAIL", result["status"])
        self.assertTrue(any(phrase in error for error in result["errors"]), result)

    def test_percentage_excludes_its_own_row(self):
        result = validate_pair(self.detailed, self.summary, reserve_percent="20", expected_total="2,4")
        self.assertEqual("PASS", result["status"])
        self.assertEqual("2.0", result["base_hours"])
        self.assertEqual("0.4", result["reserve_hours"])
        self.assertEqual(2, result["base_tasks"])

    def test_fixed_reserve_overrides_percentage_convention(self):
        self.rows[-1][2] = self.brief[-1][2] = "3"
        self.write_pair()
        result = validate_pair(self.detailed, self.summary, fixed_reserve="3", expected_total="5")
        self.assertEqual("PASS", result["status"])
        self.assertEqual("fixed", result["reserve_rule"])

    def test_wrong_percentage_is_rejected(self):
        self.assert_fails("Percentage reserve", reserve_percent="25")

    def test_wrong_fixed_reserve_is_rejected(self):
        self.assert_fails("Fixed reserve", fixed_reserve="3")

    def test_wrong_total_is_rejected(self):
        self.assert_fails("expected total", expected_total="99")

    def test_fixed_and_percentage_cannot_be_combined(self):
        self.assert_fails("not both", fixed_reserve="0.4", reserve_percent="20")

    def test_no_reserve_when_explicitly_agreed(self):
        self.rows.pop()
        self.brief.pop()
        self.write_pair()
        result = validate_pair(self.detailed, self.summary, reserve_title=None)
        self.assertEqual("PASS", result["status"])
        self.assertEqual("2.0", result["base_hours"])
        self.assertEqual("2.0", result["total_hours"])
        self.assertEqual("0", result["reserve_hours"])

    def test_no_reserve_rejects_supplied_sample_api(self):
        templates = Path(__file__).resolve().parents[1] / "templates"
        result = validate_pair(templates / "estimate-technical.example.csv",
                               templates / "estimate-summary.example.csv", reserve_title=None)
        self.assertEqual("FAIL", result["status"], result)
        self.assertTrue(any("no-reserve mode" in error for error in result["errors"]), result)

    def test_no_reserve_rejects_supplied_sample_cli(self):
        script = Path(__file__).resolve().with_name("validate_estimates.py")
        templates = script.parents[1] / "templates"
        run = subprocess.run([sys.executable, str(script),
                              str(templates / "estimate-technical.example.csv"),
                              str(templates / "estimate-summary.example.csv"), "--no-reserve"],
                             capture_output=True, text=True, encoding="utf-8", check=False)
        self.assertEqual(1, run.returncode, run.stdout or run.stderr)
        result = json.loads(run.stdout)
        self.assertEqual("FAIL", result["status"], result)
        self.assertTrue(any("no-reserve mode" in error for error in result["errors"]), result)

    def test_no_reserve_rejects_conventional_title_before_final_row(self):
        reserve = self.rows.pop()
        short_reserve = self.brief.pop()
        for position, title in ((0, "Uncertainty reserve"), (1, "  uNCERTAINTY rESERVE  ")):
            with self.subTest(position=position, title=title):
                reserve[0] = short_reserve[0] = title
                self.write(self.detailed, self.rows[:position] + [reserve] + self.rows[position:])
                self.write(self.summary, self.brief[:position] + [short_reserve] + self.brief[position:])
                self.assert_fails("no-reserve mode", reserve_title=None)

    def test_no_reserve_identifies_reserve_in_either_csv_even_if_unpaired(self):
        for path, rows, other, other_rows in (
            (self.detailed, self.rows, self.summary, self.brief),
            (self.summary, self.brief, self.detailed, self.rows),
        ):
            with self.subTest(path=path.name):
                self.write(path, rows)
                self.write(other, other_rows[:-1])
                result = validate_pair(self.detailed, self.summary, reserve_title=None)
                self.assertEqual("FAIL", result["status"], result)
                self.assertTrue(any(error.startswith(f"{path}:") and "no-reserve mode" in error
                                    for error in result["errors"]), result)

    def test_no_reserve_does_not_infer_reserve_from_similar_or_custom_titles(self):
        for detail, short, title in zip(self.rows, self.brief, (
            "Review uncertainty reserve usage", "Uncertainty  reserve", "Contingency buffer",
        )):
            detail[0] = short[0] = title
        self.write_pair()
        result = validate_pair(self.detailed, self.summary, reserve_title=None)
        self.assertEqual("PASS", result["status"], result)
        self.assertEqual("2.4", result["base_hours"])
        self.assertEqual("0", result["reserve_hours"])

    def test_custom_reserve_title_remains_literal(self):
        title = "  Contingency Buffer  "
        self.rows[0][0] = self.brief[0][0] = "Uncertainty reserve"
        self.rows[-1][0] = self.brief[-1][0] = title
        self.write_pair()
        result = validate_pair(self.detailed, self.summary, reserve_title=title)
        self.assertEqual("PASS", result["status"], result)
        self.assertEqual("2.0", result["base_hours"])
        self.assertEqual("0.4", result["reserve_hours"])
        for other in (title.strip(), title.casefold()):
            with self.subTest(title=other):
                self.assert_fails("literal reserve title", reserve_title=other)

    def test_no_reserve_cannot_accept_a_reserve_rule(self):
        self.assert_fails("A reserve rule cannot be combined", reserve_title=None, fixed_reserve="3")

    def test_reserve_must_exist(self):
        self.assert_fails("literal reserve title", reserve_title="Different literal title")

    def test_reserve_must_be_last(self):
        self.rows.reverse()
        self.brief.reverse()
        self.write_pair()
        self.assert_fails("final task row")

    def test_reserve_without_base_tasks_is_rejected(self):
        self.rows = self.rows[-1:]
        self.brief = self.brief[-1:]
        self.write_pair()
        self.assert_fails("base task")

    def test_task_count_must_match(self):
        self.write(self.summary, self.brief[:-1])
        self.assert_fails("same task count")

    def test_order_and_titles_must_match(self):
        self.brief[0], self.brief[1] = self.brief[1], self.brief[0]
        self.write_pair()
        self.assert_fails("titles/order differ")

    def test_hours_must_match(self):
        self.brief[0][2] = "9"
        self.write_pair()
        self.assert_fails("hours differ")

    def test_duplicate_titles_are_rejected(self):
        self.rows[1][0] = self.rows[0][0]
        self.brief[1][0] = self.brief[0][0]
        self.write_pair()
        self.assert_fails("duplicate task title")

    def test_blank_descriptions_are_rejected(self):
        self.brief[0][1] = " "
        self.write_pair()
        self.assert_fails("must not be empty")

    def test_summary_must_reference_the_detailed_filename(self):
        self.brief[0][1] = "No technical reference."
        self.write_pair()
        self.assert_fails("filename reference")

    def test_summary_length_is_bounded(self):
        self.brief[0][1] = "word " * 91 + "detailed.csv"
        self.write_pair()
        self.assert_fails("exceeds 90 words")

    def test_summary_limit_must_be_positive(self):
        self.assert_fails("must be positive", max_summary_words=0)

    def test_embedded_newlines_are_rejected(self):
        self.rows[0][1] = "First line\nSecond line"
        self.write_pair()
        self.assert_fails("one physical line")

    def test_bom_is_required(self):
        self.write(self.detailed, self.rows, bom=False)
        self.assert_fails("BOM")

    def test_exact_headers_are_required(self):
        self.write(self.detailed, self.rows, headers=("Title", "Description", "Hours"))
        self.assert_fails("headers must be")

    def test_exact_field_count_is_required(self):
        self.rows[0].append("Unexpected field")
        self.write_pair()
        self.assert_fails("exactly three fields")

    def test_quoted_fields_are_required(self):
        self.write(self.detailed, self.rows, quoting=csv.QUOTE_MINIMAL)
        self.assert_fails("all fields must be quoted")

    def test_summary_totals_cannot_be_task_rows(self):
        self.rows[0][0] = self.brief[0][0] = "Subtotal"
        self.write_pair()
        self.assert_fails("cannot be task rows")

    def test_nonfinite_negative_grouped_and_scientific_hours_are_rejected(self):
        for invalid in ("NaN", "Infinity", "-1", "1e3", "1,000.5", " 1", ""):
            with self.subTest(value=invalid):
                with self.assertRaises(ValueError):
                    decimal_hours(invalid)

    def test_missing_files_return_a_report_not_a_traceback(self):
        self.detailed.unlink()
        self.assert_fails("cannot read")

    def test_separate_files_are_required(self):
        result = validate_pair(self.detailed, self.detailed)
        self.assertEqual("FAIL", result["status"])
        self.assertTrue(any("separate files" in e for e in result["errors"]))

    def test_literal_titles_and_leading_zeros_are_preserved(self):
        title = "Verify SKU 03650 / location 0913"
        self.rows[0][0] = self.brief[0][0] = title
        self.write_pair()
        original = self.detailed.read_bytes()
        self.assertEqual("PASS", validate_pair(self.detailed, self.summary)["status"])
        self.assertEqual(original, self.detailed.read_bytes())
        self.assertIn(title, original.decode("utf-8-sig"))

    def test_invalid_option_is_reported(self):
        self.assert_fails("Invalid validation option", fixed_reserve="NaN")

    def test_percentage_uses_half_up_two_decimal_rounding(self):
        self.rows[0][2] = self.brief[0][2] = "0,025"
        self.rows[1][2] = self.brief[1][2] = "0"
        self.rows[-1][2] = self.brief[-1][2] = "0,01"
        self.write_pair()
        self.assertEqual("PASS", validate_pair(self.detailed, self.summary, reserve_percent="20")["status"])

    def test_cli_is_read_only_and_returns_json(self):
        before = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in (self.detailed, self.summary)}
        run = subprocess.run([sys.executable, str(Path(__file__).with_name("validate_estimates.py")),
                              str(self.detailed), str(self.summary), "--reserve-percent", "20"],
                             capture_output=True, text=True, encoding="utf-8", check=False)
        self.assertEqual(0, run.returncode, run.stderr)
        self.assertEqual("PASS", json.loads(run.stdout)["status"])
        self.assertEqual(before, {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in before})

    def test_cli_failure_uses_a_nonzero_exit_code(self):
        run = subprocess.run([sys.executable, str(Path(__file__).with_name("validate_estimates.py")),
                              str(self.detailed), str(self.summary), "--fixed-reserve", "3"],
                             capture_output=True, text=True, encoding="utf-8", check=False)
        self.assertEqual(1, run.returncode)
        self.assertEqual("FAIL", json.loads(run.stdout)["status"])


if __name__ == "__main__":
    unittest.main()
