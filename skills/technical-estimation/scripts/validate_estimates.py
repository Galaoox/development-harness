#!/usr/bin/env python3
"""Read-only structural and arithmetic validation of paired estimate CSVs.

Only Python's standard library is used. No files or external state are changed.
A PASS does not establish business correctness or adequacy of estimated hours.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

HEADERS = ("Titulo", "Descripcion", "Estimacion")
DEFAULT_RESERVE_TITLE = "Uncertainty reserve"
NUMBER = re.compile(r"[0-9]+(?:[.,][0-9]+)?\Z")
TOTAL_TITLES = {
    "total", "subtotal", "grand total", "total estimate", "total estimado",
    "subtotal base", "total estimated effort",
}


def decimal_hours(value: str | Decimal) -> Decimal:
    """Accept nonnegative plain decimal hours, using a comma or a dot."""
    text = str(value)
    if not NUMBER.fullmatch(text):
        raise ValueError("expected nonnegative decimal hours without grouping")
    result = Decimal(text.replace(",", "."))
    if not result.is_finite():
        raise ValueError("hours must be finite")
    return result


def read_estimate(path: Path, errors: list[str]) -> list[dict]:
    label = str(path)
    try:
        raw = path.read_bytes()
        if not raw.startswith(b"\xef\xbb\xbf"):
            errors.append(f"{label}: UTF-8 BOM is required")
        text = raw.decode("utf-8-sig")
    except (OSError, UnicodeError) as exc:
        errors.append(f"{label}: cannot read UTF-8 CSV: {exc}")
        return []

    try:
        records = list(csv.reader(io.StringIO(text, newline=""),
                                  delimiter=";", strict=True))
    except csv.Error as exc:
        errors.append(f"{label}: invalid CSV: {exc}")
        return []
    if not records:
        errors.append(f"{label}: file is empty")
        return []
    if tuple(records[0]) != HEADERS:
        errors.append(f"{label}: headers must be {';'.join(HEADERS)}")
    if len(text.splitlines()) != len(records):
        errors.append(f"{label}: each CSV record must occupy one physical line")

    physical_lines = text.splitlines()
    if len(physical_lines) == len(records):
        for number, record in enumerate(records, 1):
            canonical = io.StringIO(newline="")
            csv.writer(canonical, delimiter=";", quoting=csv.QUOTE_ALL,
                       lineterminator="\n").writerow(record)
            if physical_lines[number - 1] != canonical.getvalue()[:-1]:
                errors.append(f"{label}:{number}: all fields must be quoted")

    rows = []
    seen = set()
    for number, record in enumerate(records[1:], 2):
        if len(record) != len(HEADERS):
            errors.append(f"{label}:{number}: expected exactly three fields")
            continue
        row = dict(zip(HEADERS, record))
        for field, value in row.items():
            if not value.strip():
                errors.append(f"{label}:{number}: {field} must not be empty")
            if "\r" in value or "\n" in value:
                errors.append(f"{label}:{number}: embedded newlines are not allowed")
        title = row["Titulo"]
        if title in seen:
            errors.append(f"{label}:{number}: duplicate task title: {title}")
        seen.add(title)
        if title.strip().casefold() in TOTAL_TITLES:
            errors.append(f"{label}:{number}: summary totals cannot be task rows")
        try:
            amount = decimal_hours(row["Estimacion"])
        except ValueError as exc:
            errors.append(f"{label}:{number}: invalid estimate: {exc}")
            amount = None
        rows.append({**row, "hours": amount})
    if not rows:
        errors.append(f"{label}: at least one task row is required")
    return rows


def validate_pair(detailed: Path | str, summary: Path | str, *,
                  reserve_title: str | None = DEFAULT_RESERVE_TITLE,
                  fixed_reserve: str | Decimal | None = None,
                  reserve_percent: str | Decimal | None = None,
                  expected_total: str | Decimal | None = None,
                  max_summary_words: int = 90) -> dict:
    """Return an English JSON-ready report; never write to either input."""
    detailed, summary = Path(detailed), Path(summary)
    errors: list[str] = []
    if detailed.resolve() == summary.resolve():
        errors.append("Detailed and short CSVs must be separate files")
    if max_summary_words <= 0:
        errors.append("Maximum summary words must be positive")
    if fixed_reserve is not None and reserve_percent is not None:
        errors.append("Choose a fixed reserve or a percentage, not both")
    if reserve_title is None and (fixed_reserve is not None or reserve_percent is not None):
        errors.append("A reserve rule cannot be combined with no-reserve mode")

    source = read_estimate(detailed, errors)
    brief = read_estimate(summary, errors)
    if len(source) != len(brief):
        errors.append("Detailed and short CSVs must have the same task count")
    for position, (left, right) in enumerate(zip(source, brief), 1):
        if left["Titulo"] != right["Titulo"]:
            errors.append(f"Task {position}: titles/order differ between CSVs")
        if left["hours"] != right["hours"]:
            errors.append(f"Task {position}: estimated hours differ between CSVs")
    for position, row in enumerate(brief, 1):
        if len(row["Descripcion"].split()) > max_summary_words:
            errors.append(f"Short task {position}: description exceeds {max_summary_words} words")
        if detailed.name not in row["Descripcion"]:
            errors.append(f"Short task {position}: missing detailed CSV filename reference")

    base_rows = source
    reserve_amount = Decimal("0")
    if reserve_title is None:
        conventional_title = DEFAULT_RESERVE_TITLE.casefold()
        for path, rows in ((detailed, source), (summary, brief)):
            if any(row["Titulo"].strip().casefold() == conventional_title for row in rows):
                errors.append(f"{path}: {DEFAULT_RESERVE_TITLE} is not allowed in no-reserve mode")
    else:
        reserve_rows = [row for row in source if row["Titulo"] == reserve_title]
        if len(reserve_rows) != 1:
            errors.append("Exactly one task must match the literal reserve title")
        else:
            reserve_row = reserve_rows[0]
            base_rows = [row for row in source if row is not reserve_row]
            if source[-1] is not reserve_row:
                errors.append("The reserve must be the final task row")
            if reserve_row["hours"] is not None:
                reserve_amount = reserve_row["hours"]
    if not base_rows:
        errors.append("At least one base task is required")

    numbers_valid = all(row["hours"] is not None for row in source)
    base = sum((row["hours"] for row in base_rows if row["hours"] is not None), Decimal("0"))
    total = sum((row["hours"] for row in source if row["hours"] is not None), Decimal("0"))
    rule = "none" if reserve_title is None else "explicit amount; rate not asserted"
    try:
        if fixed_reserve is not None:
            fixed = decimal_hours(fixed_reserve)
            rule = "fixed"
            if reserve_amount != fixed:
                errors.append(f"Fixed reserve must equal {fixed} hours")
        if reserve_percent is not None:
            percent = decimal_hours(reserve_percent)
            rule = "percentage of base effort, excluding reserve"
            expected = (base * percent / Decimal("100")).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP)
            if reserve_amount != expected:
                errors.append(f"Percentage reserve must equal {expected} hours")
        if expected_total is not None and total != decimal_hours(expected_total):
            errors.append("Calculated total does not match the expected total")
    except ValueError as exc:
        errors.append(f"Invalid validation option: {exc}")

    return {
        "status": "FAIL" if errors else "PASS",
        "detailed_csv": str(detailed),
        "short_csv": str(summary),
        "base_tasks": len(base_rows),
        "reserve_rule": rule,
        "base_hours": format(base, "f") if numbers_valid else None,
        "reserve_hours": format(reserve_amount, "f") if numbers_valid else None,
        "total_hours": format(total, "f") if numbers_valid else None,
        "errors": errors,
        "scope": "Structure and arithmetic only; business correctness and effort adequacy require review.",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("detailed_csv", type=Path)
    parser.add_argument("short_csv", type=Path)
    reserve = parser.add_mutually_exclusive_group()
    reserve.add_argument("--reserve-title", default=DEFAULT_RESERVE_TITLE)
    reserve.add_argument("--no-reserve", action="store_true")
    rule = parser.add_mutually_exclusive_group()
    rule.add_argument("--fixed-reserve")
    rule.add_argument("--reserve-percent")
    parser.add_argument("--expected-total")
    parser.add_argument("--summary-max-words", type=int, default=90)
    args = parser.parse_args(argv)
    csv.field_size_limit(1024 * 1024)
    report = validate_pair(
        args.detailed_csv, args.short_csv,
        reserve_title=None if args.no_reserve else args.reserve_title,
        fixed_reserve=args.fixed_reserve, reserve_percent=args.reserve_percent,
        expected_total=args.expected_total,
        max_summary_words=args.summary_max_words,
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
