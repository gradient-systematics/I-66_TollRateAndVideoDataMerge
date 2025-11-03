"""Inventory roadway camera videos and produce duration matrix reports.

This script scans one or more root directories whose immediate subfolders are
camera identifiers (for example, ``I-66_MM_44.3_WB``). It expects video files
named in the form ``<camera>_YYYYMMDD_HHMMSS.<ext>`` and will:

* Extract capture date/time values from filenames.
* Read media durations via ``ffprobe``.
* Deduplicate entries per camera and minute using the longest duration.
* Produce an Excel workbook with two sheets:
  - Sheet ``by_minute`` keyed by exact minute.
  - Sheet ``by_quarter_hour`` keyed by the nearest quarter-hour (ties round down).
* Emit a CSV log describing any files that could not be parsed or were skipped.

Paths can be supplied via ``config/video_paths.txt`` (one per line) or overridden
with ``--roots`` on the command line:

    python src/video_inventory.py --roots "C:\\path\\to\\folder1" "C:\\path\\to\\folder2"

The workbook and log are written to ``data/output`` relative to the current
working directory by default.
"""

from __future__ import annotations

import argparse
import csv
import logging
import math
import subprocess
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

try:
    import pandas as pd
except ImportError as exc:  # pragma: no cover - import guard
    raise SystemExit(
        "pandas is required. Install dependencies via `pip install -r requirements.txt`."
    ) from exc

SUPPORTED_EXTENSIONS = {".mp4", ".partial"}
FFPROBE_CMD = "ffprobe"
LOGGER = logging.getLogger(__name__)


@dataclass
class VideoRecord:
    camera: str
    capture_dt: datetime
    duration_seconds: float
    duration_minutes: int
    minute_bucket: datetime
    source_path: Path


@dataclass
class LogEntry:
    file_path: Path
    issue: str
    detail: str


def parse_filename(file_path: Path) -> Optional[Tuple[str, datetime]]:
    """Parse camera name and timestamp from a file path."""
    stem = file_path.stem
    for ext in (".partial",):
        if stem.endswith(ext):  # handle .partial double-extension
            stem = stem[: -len(ext)]
            break

    suffix = "_".join(stem.split("_")[-2:])
    if len(suffix) != 15 or suffix[8] != "_":
        return None

    date_part, time_part = suffix.split("_")
    if not (date_part.isdigit() and time_part.isdigit()):
        return None

    try:
        capture_dt = datetime.strptime(f"{date_part}{time_part}", "%Y%m%d%H%M%S")
    except ValueError:
        return None

    camera = stem[: -(len(suffix) + 1)]
    camera = camera.strip("_")
    if not camera:
        return None
    return camera, capture_dt


def probe_duration_seconds(file_path: Path) -> Optional[float]:
    """Return media duration in seconds using ffprobe; None if unavailable."""
    cmd = [
        FFPROBE_CMD,
        "-v",
        "error",
        "-select_streams",
        "v:0",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(file_path),
    ]
    try:
        result = subprocess.run(cmd, check=True, capture_output=True, text=True)
    except FileNotFoundError:
        raise SystemExit(
            "ffprobe is required but not found. Install FFmpeg and ensure ffprobe is on PATH."
        )
    except subprocess.CalledProcessError:
        return None

    try:
        return float(result.stdout.strip())
    except ValueError:
        return None


def round_to_nearest_quarter(dt: datetime) -> datetime:
    """Round datetime to nearest quarter-hour; ties resolve downward."""
    quarter = timedelta(minutes=15)
    day_start = dt.replace(hour=0, minute=0, second=0, microsecond=0)
    seconds_since_start = (dt - day_start).total_seconds()
    index = seconds_since_start / quarter.total_seconds()
    lower_idx = math.floor(index)
    lower_time = day_start + lower_idx * quarter
    upper_time = lower_time + quarter
    diff_lower = (dt - lower_time).total_seconds()
    diff_upper = (upper_time - dt).total_seconds()

    if diff_upper < diff_lower:
        return upper_time
    if math.isclose(diff_upper, diff_lower, abs_tol=1e-9):
        return lower_time
    return lower_time


def collect_video_records(
    roots: Sequence[Path], assume_duration_minutes: Optional[int] = None
) -> Tuple[List[VideoRecord], List[LogEntry]]:
    records: List[VideoRecord] = []
    logs: List[LogEntry] = []

    for root in roots:
        if not root.exists():
            LOGGER.info("Missing root directory: %s", root)
            logs.append(LogEntry(root, "missing_root", "Root directory does not exist"))
            continue
        LOGGER.info("Scanning root directory: %s", root)
        for camera_dir in root.rglob("*"):
            if not camera_dir.is_dir():
                continue
            LOGGER.info("Scanning folder: %s", camera_dir)
            for file_path in camera_dir.iterdir():
                if not file_path.is_file():
                    continue
                if file_path.suffix.lower() not in SUPPORTED_EXTENSIONS and not file_path.name.lower().endswith(
                    ".partial"
                ):
                    continue

                LOGGER.info("Processing file: %s", file_path)

                parsed = parse_filename(file_path)
                if not parsed:
                    logs.append(LogEntry(file_path, "unparsable_name", "Filename does not match expected pattern"))
                    continue

                camera, capture_dt = parsed
                if assume_duration_minutes is None:
                    duration_seconds = probe_duration_seconds(file_path)
                    if duration_seconds is None:
                        logs.append(
                            LogEntry(file_path, "missing_duration", "Unable to read media duration via ffprobe")
                        )
                        continue
                    duration_minutes = int(duration_seconds // 60)
                else:
                    duration_minutes = assume_duration_minutes
                    duration_seconds = float(duration_minutes * 60)
                minute_bucket = capture_dt.replace(second=0, microsecond=0)
                records.append(
                    VideoRecord(
                        camera=camera,
                        capture_dt=capture_dt,
                        duration_seconds=duration_seconds,
                        duration_minutes=duration_minutes,
                        minute_bucket=minute_bucket,
                        source_path=file_path,
                    )
                )
    return records, logs


def deduplicate_records(records: Iterable[VideoRecord]) -> Tuple[List[VideoRecord], List[LogEntry]]:
    best: Dict[Tuple[str, datetime], VideoRecord] = {}
    logs: List[LogEntry] = []

    for record in records:
        key = (record.camera, record.minute_bucket)
        existing = best.get(key)
        if existing is None or record.duration_seconds > existing.duration_seconds:
            if existing is not None:
                logs.append(
                    LogEntry(
                        record.source_path,
                        "duplicate_replaced",
                        f"Replaced {existing.source_path} (shorter duration) for {record.camera} @ {record.minute_bucket}",
                    )
                )
            best[key] = record
        else:
            logs.append(
                LogEntry(
                    record.source_path,
                    "duplicate_skipped",
                    f"Skipped shorter duplicate for {record.camera} @ {record.minute_bucket}",
                )
            )
    return list(best.values()), logs


def build_dataframe(records: Sequence[VideoRecord], rounder) -> pd.DataFrame:
    cameras = sorted({record.camera for record in records})
    grid: Dict[datetime, Dict[str, int]] = defaultdict(dict)

    for record in records:
        bucket = rounder(record.capture_dt)
        bucket_key = bucket.replace(second=0, microsecond=0)
        current = grid[bucket_key].get(record.camera)
        if current is None or record.duration_minutes > current:
            grid[bucket_key][record.camera] = record.duration_minutes

    rows = []
    for bucket in sorted(grid):
        row = {
            "date": bucket.date().isoformat(),
            "hour": bucket.hour,
            "minute": bucket.minute,
        }
        for camera in cameras:
            row[camera] = grid[bucket].get(camera, "")
        rows.append(row)

    if not rows:
        return pd.DataFrame(columns=["date", "hour", "minute", *cameras])

    df = pd.DataFrame(rows)
    df = df["date hour minute".split() + cameras]
    df = df.sort_values(["date", "hour", "minute"]).reset_index(drop=True)
    return df


def write_outputs(df_minute: pd.DataFrame, df_quarter: pd.DataFrame, logs: Sequence[LogEntry], output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    workbook_path = output_dir / "video_inventory.xlsx"
    log_path = output_dir / "video_inventory_log.csv"

    with pd.ExcelWriter(workbook_path, engine="openpyxl") as writer:
        df_minute.to_excel(writer, sheet_name="by_minute", index=False)
        df_quarter.to_excel(writer, sheet_name="by_quarter_hour", index=False)

    with log_path.open("w", newline="", encoding="utf-8") as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(["file_path", "issue", "detail"])
        for entry in logs:
            writer.writerow([str(entry.file_path), entry.issue, entry.detail])


def load_roots_from_config(config_path: Path) -> List[Path]:
    if not config_path.exists():
        return []
    roots: List[Path] = []
    with config_path.open("r", encoding="utf-8") as handle:
        for raw_line in handle:
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            roots.append(Path(line))
    return roots


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Aggregate roadway video durations by camera and time.")
    parser.add_argument(
        "--roots",
        nargs="+",
        help="One or more root directories containing camera subfolders (overrides config).",
    )
    parser.add_argument(
    "--config",
    default=Path("config") / "video_paths.txt",
        type=Path,
        help="Config file listing default root directories (one per line).",
    )
    parser.add_argument(
        "--output-dir",
        default=Path("data") / "output",
        type=Path,
        help="Output directory for Excel and log files (default: data/output).",
    )
    parser.add_argument(
        "--assume-duration-minutes",
        type=int,
        default=None,
        help="Skip ffprobe and assume every video has this many minutes of footage (default: probe each file).",
    )
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> None:
    args = parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    if args.assume_duration_minutes is not None and args.assume_duration_minutes <= 0:
        raise SystemExit("--assume-duration-minutes must be a positive integer")
    if args.assume_duration_minutes is not None:
        logging.info(
            "Skipping ffprobe; assuming %s minute duration for each detected video.",
            args.assume_duration_minutes,
        )
    if args.roots:
        roots = [Path(path) for path in args.roots]
    else:
        roots = load_roots_from_config(args.config)
        if not roots:
            raise SystemExit(
                "No roots provided. Supply --roots or populate the config file at "
                f"{args.config} with one path per line."
            )

    records, logs = collect_video_records(roots, args.assume_duration_minutes)
    deduped_records, dedupe_logs = deduplicate_records(records)
    logs.extend(dedupe_logs)

    df_minute = build_dataframe(deduped_records, lambda dt: dt.replace(second=0, microsecond=0))
    df_quarter = build_dataframe(deduped_records, round_to_nearest_quarter)

    write_outputs(df_minute, df_quarter, logs, Path(args.output_dir))


if __name__ == "__main__":  # pragma: no cover - CLI entry point
    main()
