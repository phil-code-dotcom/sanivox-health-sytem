"""Validation and descriptive analysis for user-uploaded aggregate CSV files."""

import csv
import io
import math
import re
from collections import defaultdict


MAX_UPLOAD_BYTES = 5 * 1024 * 1024
MAX_UPLOAD_ROWS = 10_000
MAX_UPLOAD_SYSTEMS = 500
REQUIRED_COLUMNS = (
    "system_id",
    "system_name",
    "country",
    "period",
    "icu_occupancy_pct",
    "ed_4hr_pct",
    "elective_wait_weeks",
)
METRIC_RANGES = {
    "icu_occupancy_pct": (0.0, 100.0),
    "ed_4hr_pct": (0.0, 100.0),
    "elective_wait_weeks": (0.0, 1000.0),
}
PERIOD_PATTERN = re.compile(r"(\d{4})-Q([1-4])")
CSV_TEMPLATE = (
    ",".join(REQUIRED_COLUMNS)
    + "\n"
    + "SYS-001,Example Health System,Example Country,2020-Q1,72.5,83.0,12.4\n"
    + "SYS-001,Example Health System,Example Country,2020-Q2,75.0,81.5,14.2\n"
)


class UploadValidationError(ValueError):
    """Raised when an uploaded CSV does not match the supported template."""


def parse_upload(raw: bytes) -> list[dict]:
    if not raw:
        raise UploadValidationError("The uploaded file is empty.")
    if len(raw) > MAX_UPLOAD_BYTES:
        raise UploadValidationError("The file exceeds the 5 MB upload limit.")

    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise UploadValidationError("The CSV must use UTF-8 encoding.") from exc

    try:
        reader = csv.DictReader(io.StringIO(text, newline=""), strict=True)
        if not reader.fieldnames:
            raise UploadValidationError("The CSV must include a header row.")

        headers = [header.strip() for header in reader.fieldnames]
        if len(headers) != len(set(headers)):
            raise UploadValidationError("The CSV contains duplicate column names.")

        missing = [column for column in REQUIRED_COLUMNS if column not in headers]
        extra = [column for column in headers if column not in REQUIRED_COLUMNS]
        if missing or extra:
            details = []
            if missing:
                details.append(f"Missing columns: {', '.join(missing)}.")
            if extra:
                details.append(f"Unsupported columns: {', '.join(extra)}.")
            raise UploadValidationError(" ".join(details))

        reader.fieldnames = headers
        rows = []
        seen_periods = set()
        system_labels = {}
        periods_by_system = defaultdict(set)

        for line_number, row in enumerate(reader, start=2):
            if None in row:
                raise UploadValidationError(
                    f"Row {line_number} has more values than the header."
                )
            if all(value is None or not value.strip() for value in row.values()):
                continue

            values = {column: (row.get(column) or "").strip() for column in REQUIRED_COLUMNS}
            for column in ("system_id", "system_name", "country", "period"):
                if not values[column]:
                    raise UploadValidationError(
                        f"Row {line_number} is missing a value for {column}."
                    )

            period_match = PERIOD_PATTERN.fullmatch(values["period"])
            if not period_match:
                raise UploadValidationError(
                    f"Row {line_number} has an invalid period; use YYYY-Q1 through YYYY-Q4."
                )
            year, quarter = map(int, period_match.groups())
            if year < 1900 or year > 2200:
                raise UploadValidationError(
                    f"Row {line_number} has a period outside the supported year range."
                )

            key = (values["system_id"], values["period"])
            if key in seen_periods:
                raise UploadValidationError(
                    f"Row {line_number} duplicates system_id and period."
                )
            seen_periods.add(key)

            labels = (values["system_name"], values["country"])
            previous_labels = system_labels.setdefault(values["system_id"], labels)
            if len(system_labels) > MAX_UPLOAD_SYSTEMS:
                raise UploadValidationError(
                    f"The CSV exceeds the {MAX_UPLOAD_SYSTEMS:,}-system limit."
                )
            if labels != previous_labels:
                raise UploadValidationError(
                    f"System {values['system_id']} has inconsistent name or country values."
                )
            periods_by_system[values["system_id"]].add((year, quarter))

            parsed_row = {
                "system_id": values["system_id"],
                "system_name": values["system_name"],
                "country": values["country"],
                "period": values["period"],
            }
            for metric, (minimum, maximum) in METRIC_RANGES.items():
                raw_value = values[metric]
                if not raw_value:
                    raise UploadValidationError(
                        f"Row {line_number} is missing a value for {metric}."
                    )
                try:
                    number = float(raw_value)
                except ValueError as exc:
                    raise UploadValidationError(
                        f"Row {line_number} has a non-numeric value for {metric}."
                    ) from exc
                if not math.isfinite(number) or not minimum <= number <= maximum:
                    raise UploadValidationError(
                        f"Row {line_number} has an out-of-range value for {metric}."
                    )
                parsed_row[metric] = number

            rows.append(parsed_row)
            if len(rows) > MAX_UPLOAD_ROWS:
                raise UploadValidationError(
                    f"The CSV exceeds the {MAX_UPLOAD_ROWS:,}-row limit."
                )
    except csv.Error as exc:
        raise UploadValidationError("The file is not a valid CSV.") from exc

    if not rows:
        raise UploadValidationError("The CSV has no data rows.")

    systems_with_insufficient_periods = [
        system_id
        for system_id, periods in periods_by_system.items()
        if len(periods) < 2
    ]
    if systems_with_insufficient_periods:
        names = ", ".join(sorted(systems_with_insufficient_periods)[:5])
        raise UploadValidationError(
            "Each system needs at least two different periods to analyze trends. "
            f"Check: {names}."
        )

    return rows


def preview_upload(raw: bytes) -> dict:
    rows = parse_upload(raw)
    return {
        "row_count": len(rows),
        "system_count": len({row["system_id"] for row in rows}),
        "preview": rows[:5],
    }


def analyze_upload(raw: bytes) -> dict:
    rows = parse_upload(raw)
    grouped = defaultdict(list)
    for row in rows:
        year, quarter = map(int, PERIOD_PATTERN.fullmatch(row["period"]).groups())
        grouped[row["system_id"]].append(((year, quarter), row))

    summaries = []
    series = []
    for system_id in sorted(grouped):
        observations = [
            row for _, row in sorted(grouped[system_id], key=lambda item: item[0])
        ]
        first = observations[0]
        latest = observations[-1]
        summary = {
            "system_id": system_id,
            "system_name": first["system_name"],
            "country": first["country"],
            "period_count": len(observations),
            "first_period": first["period"],
            "last_period": latest["period"],
        }
        for metric in METRIC_RANGES:
            values = [row[metric] for row in observations]
            summary[f"mean_{metric}"] = round(sum(values) / len(values), 2)
            summary[f"first_{metric}"] = first[metric]
            summary[f"latest_{metric}"] = latest[metric]
            summary[f"change_{metric}"] = round(latest[metric] - first[metric], 2)

        summaries.append(summary)
        series.append({
            "system_id": system_id,
            "system_name": first["system_name"],
            "country": first["country"],
            "observations": observations,
        })

    return {
        "row_count": len(rows),
        "system_count": len(summaries),
        "summaries": summaries,
        "series": series,
    }
