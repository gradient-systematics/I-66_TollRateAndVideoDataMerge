"""Aggregate I-66 toll rate snapshots into a unified time series workbook.

Usage example:

    python src/toll_rate_aggregator.py --output-dir data/output

By default the script reads root folders from ``config/toll_rate_paths.txt``.
You can override that list with ``--roots`` on the command line if needed.

The script scans the provided roots recursively for files whose names start
with ``I-66_OD_Pairs_with_Tolls`` and have extensions ``.xlsx`` or ``.csv``.
Files containing ``Copy`` or ``Gradient`` (case-insensitive) in their names are
ignored. Every qualifying file must contain exactly one worksheet; otherwise
an exception is raised.

Row data are keyed by the ``Time`` column and must include segment columns
named ``Segment 1`` through ``Segment 179`` (columns may be missing in
individual files; the output will fill them with blank values). All toll
Values are cleaned by removing ``$`` and ``*`` characters and converted to
numbers. If conflicting toll values are detected for the same timestamp and
segment, the newer numeric observation overwrites the earlier one so the
pipeline can continue.

The final workbook contains four time columns (``Date``, ``Hour``,
``Minute``, ``Second``) followed by all 179 segment columns.
"""

from __future__ import annotations

import argparse
import sys
import zipfile
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

import pandas as pd

SEGMENT_COUNT = 179
SEGMENT_COLUMNS = [f"Segment {idx}" for idx in range(1, SEGMENT_COUNT + 1)]
FILENAME_PREFIX = "I-66_OD_Pairs_with_Tolls"
SKIP_KEYWORDS = ("copy", "gradient")
PLACEHOLDER_PREFIXES = ("calculating",)


class TollAggregationError(RuntimeError):
    """Domain-specific error for aggregation problems."""


@dataclass
class CleanRow:
    timestamp: datetime
    segment_values: Mapping[str, Decimal]


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Aggregate I-66 toll rate files into a single workbook.")
    parser.add_argument(
        "--roots",
        nargs="+",
        help="Root directories to scan recursively for toll files (overrides config).",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("config") / "toll_rate_paths.txt",
        help="Config file listing default toll data roots (one path per line).",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("data") / "output",
        help="Directory where the aggregated Excel workbook will be written.",
    )
    parser.add_argument(
        "--output-name",
        type=str,
        default="aggregated_toll_rates.xlsx",
        help="Filename of the aggregated workbook (default: aggregated_toll_rates.xlsx).",
    )
    return parser.parse_args(argv)


def load_roots_from_file(config_path: Path) -> List[str]:
    if not config_path.exists():
        return []
    roots: List[str] = []
    with config_path.open("r", encoding="utf-8") as handle:
        for raw_line in handle:
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            roots.append(line)
    return roots


def discover_input_files(roots: Iterable[str]) -> List[Path]:
    discovered: List[Path] = []
    for raw_root in roots:
        root = Path(raw_root)
        if not root.exists():
            print(f"Skipping missing root: {root}")
            continue
        for candidate in root.rglob("*"):
            if not candidate.is_file():
                continue
            name_lower = candidate.name.lower()
            if not name_lower.startswith(FILENAME_PREFIX.lower()):
                continue
            if any(keyword in name_lower for keyword in SKIP_KEYWORDS):
                continue
            if candidate.suffix.lower() not in {".xlsx", ".csv"}:
                continue
            discovered.append(candidate)
    discovered.sort()
    if not discovered:
        raise TollAggregationError("No matching toll files found under the provided roots.")
    return discovered


def load_dataframe(file_path: Path) -> pd.DataFrame:
    if file_path.suffix.lower() == ".xlsx":
        try:
            with pd.ExcelFile(file_path) as workbook:
                if len(workbook.sheet_names) != 1:
                    raise TollAggregationError(
                        f"File {file_path} contains {len(workbook.sheet_names)} sheets; expected exactly one."
                    )
                df = pd.read_excel(workbook, sheet_name=workbook.sheet_names[0])
        except (ValueError, zipfile.BadZipFile) as exc:
            raise TollAggregationError(f"Unable to open Excel file {file_path}: {exc}") from exc
    else:
        df = pd.read_csv(file_path)

    df = df.dropna(how="all")
    df = df.dropna(axis=1, how="all")
    renamed_columns: Dict[str, str] = {}
    columns_seen: Dict[str, int] = {}
    for column in df.columns:
        if isinstance(column, str):
            normalized = column.strip().lstrip("\ufeff")
        else:
            normalized = str(column)
        if not normalized:
            normalized = "Unnamed"
        lowered = normalized.lower()
        if lowered == "time":
            target = "Time"
        elif lowered.startswith("segment"):
            parts = lowered.split()
            if len(parts) != 2 or not parts[1].isdigit():
                raise TollAggregationError(f"Column '{column}' in {file_path} is not a valid segment header.")
            segment_number = int(parts[1])
            if not 1 <= segment_number <= SEGMENT_COUNT:
                raise TollAggregationError(
                    f"Segment number {segment_number} in column '{column}' of {file_path} is outside 1-{SEGMENT_COUNT}."
                )
            target = f"Segment {segment_number}"
        else:
            raise TollAggregationError(
                f"Unrecognized column '{column}' in {file_path}. Columns must be 'Time' or 'Segment <n>'."
            )
        columns_seen[target] = columns_seen.get(target, 0) + 1
        if columns_seen[target] > 1:
            raise TollAggregationError(f"Duplicate column '{target}' found in {file_path}.")
        renamed_columns[column] = target
    df = df.rename(columns=renamed_columns)
    if "Time" not in df.columns:
        raise TollAggregationError(f"File {file_path} is missing the required 'Time' column.")
    return df


def parse_timestamp(raw_value, file_path: Path, row_index: int) -> datetime:
    if pd.isna(raw_value):
        raise TollAggregationError(f"Row {row_index} in {file_path} has a blank Time value.")
    text = str(raw_value).strip()
    if not text:
        raise TollAggregationError(f"Row {row_index} in {file_path} has an empty Time value.")
    text = text.replace(",", " ")
    try:
        timestamp = pd.to_datetime(text, errors="raise")
    except (ValueError, TypeError) as exc:
        raise TollAggregationError(f"Unable to parse Time value '{raw_value}' in {file_path} (row {row_index}).") from exc
    if not isinstance(timestamp, pd.Timestamp):
        timestamp = pd.Timestamp(timestamp)
    return timestamp.to_pydatetime()


def clean_segment_value(raw_value, file_path: Path, column: str, row_index: int) -> Optional[Decimal]:
    if pd.isna(raw_value):
        raise TollAggregationError(
            f"Value in column '{column}' at row {row_index} of {file_path} is blank; segments must be populated or omitted."
        )
    text = str(raw_value).strip()
    if not text:
        raise TollAggregationError(
            f"Value in column '{column}' at row {row_index} of {file_path} is empty; segments must be populated or omitted."
        )
    normalized = text.lower()
    if any(normalized.startswith(prefix) for prefix in PLACEHOLDER_PREFIXES):
        return None
    text = text.replace("$", "").replace("*", "")
    text = text.replace(",", "")
    try:
        value = Decimal(text)
    except InvalidOperation as exc:
        raise TollAggregationError(
            f"Value '{raw_value}' in column '{column}' at row {row_index} of {file_path} is not numeric after cleaning."
        ) from exc
    return value


def iter_clean_rows(df: pd.DataFrame, file_path: Path) -> Iterable[CleanRow]:
    segment_columns = [col for col in df.columns if col != "Time"]
    for position, (_, row) in enumerate(df.iterrows(), start=1):
        raw_time = row.get("Time")
        if pd.isna(raw_time) or (isinstance(raw_time, str) and not raw_time.strip()):
            continue
        timestamp = parse_timestamp(raw_time, file_path, position)
        segment_values: Dict[str, Decimal] = {}
        for segment in segment_columns:
            raw_value = row[segment]
            if pd.isna(raw_value) or (isinstance(raw_value, str) and not raw_value.strip()):
                continue
            value = clean_segment_value(raw_value, file_path, segment, position)
            if value is None:
                continue
            segment_values[segment] = value
        if not segment_values:
            continue
        yield CleanRow(timestamp=timestamp, segment_values=segment_values)


def merge_rows(rows: Iterable[CleanRow]) -> Tuple[Dict[datetime, Dict[str, Decimal]], int]:
    aggregated: Dict[datetime, Dict[str, Decimal]] = defaultdict(dict)
    overwrites = 0
    for clean_row in rows:
        time_bucket = clean_row.timestamp
        current_segments = aggregated[time_bucket]
        for segment, value in clean_row.segment_values.items():
            if segment not in current_segments:
                current_segments[segment] = value
                continue
            existing = current_segments[segment]
            if existing != value:
                current_segments[segment] = value
                overwrites += 1
    return aggregated, overwrites


def aggregate_files(files: Iterable[Path]) -> Tuple[
    Dict[datetime, Dict[str, Decimal]],
    List[Path],
    List[Tuple[Path, str]],
    int,
]:
    aggregated: Dict[datetime, Dict[str, Decimal]] = {}
    skipped_no_data: List[Path] = []
    failed_files: List[Tuple[Path, str]] = []
    overwrite_conflicts = 0
    for file_path in files:
        print(f"Processing: {file_path}")
        try:
            df = load_dataframe(file_path)
            if df.empty:
                skipped_no_data.append(file_path)
                print(f"No usable rows found in {file_path}; skipping.")
                continue
            rows = list(iter_clean_rows(df, file_path))
            if not rows:
                skipped_no_data.append(file_path)
                print(f"No usable rows found in {file_path}; skipping.")
                continue
            merged, merge_overwrites = merge_rows(rows)
            overwrite_conflicts += merge_overwrites
            for timestamp, segment_map in merged.items():
                existing = aggregated.get(timestamp)
                if existing is None:
                    aggregated[timestamp] = dict(segment_map)
                    continue
                for segment, value in segment_map.items():
                    if segment not in existing:
                        existing[segment] = value
                        continue
                    if existing[segment] != value:
                        overwrite_conflicts += 1
                        existing[segment] = value
        except TollAggregationError as exc:
            message = str(exc)
            failed_files.append((file_path, message))
            print(f"Skipping {file_path}: {message}")
            continue
    return aggregated, skipped_no_data, failed_files, overwrite_conflicts


def build_output_dataframe(aggregated: Mapping[datetime, Mapping[str, Decimal]]) -> pd.DataFrame:
    sorted_timestamps = sorted(aggregated.keys())
    rows: List[Dict[str, object]] = []
    for timestamp in sorted_timestamps:
        segment_map = aggregated[timestamp]
        row: Dict[str, object] = {
            "Date": timestamp.date().isoformat(),
            "Hour": timestamp.hour,
            "Minute": timestamp.minute,
            "Second": timestamp.second,
        }
        for segment in SEGMENT_COLUMNS:
            value = segment_map.get(segment)
            if value is None:
                row[segment] = pd.NA
            else:
                row[segment] = float(value)
        rows.append(row)
    if not rows:
        columns = ["Date", "Hour", "Minute", "Second", *SEGMENT_COLUMNS]
        return pd.DataFrame(columns=columns)
    df = pd.DataFrame(rows)
    return df["Date Hour Minute Second".split() + SEGMENT_COLUMNS]


def write_output(df: pd.DataFrame, output_dir: Path, filename: str) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / filename
    df.to_excel(output_path, index=False)
    return output_path


def main(argv: Optional[Sequence[str]] = None) -> None:
    args = parse_args(argv)
    try:
        if args.roots:
            roots = list(args.roots)
        else:
            roots = load_roots_from_file(args.config)
            if not roots:
                raise TollAggregationError(
                    f"No roots provided. Supply --roots or populate the config file at {args.config}."
                )
        files = discover_input_files(roots)
        aggregated, skipped, failed, conflict_count = aggregate_files(files)
        if not aggregated:
            print("Warning: No toll data rows were aggregated.")
        df = build_output_dataframe(aggregated)
        output_path = write_output(df, args.output_dir, args.output_name)
        print(f"Wrote aggregated workbook to {output_path}")
        if skipped:
            print("Skipped files with no usable rows:")
            for skipped_path in skipped:
                print(f"  {skipped_path}")
        if failed:
            print("Files skipped due to format issues:")
            for failed_path, reason in failed:
                print(f"  {failed_path}: {reason}")
        if conflict_count:
            print(
                f"Resolved {conflict_count} conflicting segment values by keeping the most recent numeric entry."
            )
    except TollAggregationError as exc:
        print(f"Error: {exc}")
        sys.exit(1)


if __name__ == "__main__":
    main()