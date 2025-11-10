"""Merge video inventory and toll rate availability, then stage matching videos.

This script reads the quarter-hour video inventory sheet alongside the
aggregated toll rate workbook. It outputs a new workbook that retains the
per-camera video durations and adds flag columns showing when toll data are
available for each timestamp. Flags are generated only when the video duration
exceeds a configurable threshold (default: 10 minutes). When a match occurs,
the underlying video file (referenced via the ``<camera>_path`` column) is
copied into the configured staging directory, skipping files that already
exist. If a path is missing, the script falls back to searching the configured
video roots.
"""

from __future__ import annotations

import argparse
import logging
import os
import shutil
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd

try:  # Allow execution both as a package module and as a standalone script.
    from . import video_inventory  # type: ignore[attr-defined]
except ImportError:  # pragma: no cover - fallback for direct script execution
    import video_inventory  # type: ignore[no-redef]


LOGGER = logging.getLogger(__name__)
FILENAME_TIMESTAMP_FORMAT = "%Y%m%d_%H%M"
SEARCH_WINDOW = timedelta(minutes=30)
_MISSING_ROOTS_REPORTED: set[Path] = set()


@dataclass
class Config:
    video_path: Path
    toll_path: Path
    output_path: Path
    video_sheet: str
    threshold_minutes: float
    matched_config: Path
    matched_root: Path
    video_roots_config: Path
    video_roots: List[Path]


def _normalize_config_line(raw_line: str) -> str:
    line = raw_line.strip()
    if not line or line.startswith("#"):
        return ""
    line = line.lstrip("-*• ").strip()
    if " - " in line:
        prefix, remainder = line.split(" - ", 1)
        if ":" not in prefix and not any(sep in prefix for sep in ("/", "\\")):
            line = remainder.strip()
    return line


def _load_single_path(config_path: Path) -> Optional[Path]:
    if not config_path.exists():
        return None
    with config_path.open("r", encoding="utf-8") as handle:
        for raw_line in handle:
            candidate_line = _normalize_config_line(raw_line)
            if not candidate_line:
                continue
            return Path(os.path.expandvars(candidate_line)).expanduser()
    return None


def _load_video_roots(config_path: Path) -> List[Path]:
    roots: List[Path] = []
    if not config_path.exists():
        return roots
    with config_path.open("r", encoding="utf-8") as handle:
        for raw_line in handle:
            candidate_line = _normalize_config_line(raw_line)
            if not candidate_line:
                continue
            roots.append(Path(os.path.expandvars(candidate_line)).expanduser())
    return roots


def _resolve_destination_root(explicit: Optional[Path], config_path: Path) -> Path:
    root = explicit or _load_single_path(config_path)
    if root is None:
        raise SystemExit(
            "Unable to determine destination root for matched videos. Provide --matched-root or populate "
            f"{config_path}."
        )
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    return root.resolve()


def parse_args(argv: Optional[Sequence[str]] = None) -> Config:
    parser = argparse.ArgumentParser(
        description="Match video inventory records with available toll rates by timestamp."
    )
    parser.add_argument(
        "--video",
        type=Path,
        default=Path("data") / "output" / "video_inventory.xlsx",
        help="Path to the video inventory workbook (default: data/output/video_inventory.xlsx).",
    )
    parser.add_argument(
        "--tolls",
        type=Path,
        default=Path("data") / "output" / "aggregated_toll_rates.xlsx",
        help="Path to the aggregated toll rates workbook (default: data/output/aggregated_toll_rates.xlsx).",
    )
    parser.add_argument(
        "--sheet",
        default="by_quarter_hour",
        help="Worksheet from the video inventory workbook to read (default: by_quarter_hour).",
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=10.0,
        help="Minimum video duration (minutes) that triggers a toll availability check (default: 10).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("data") / "output" / "video_toll_alignment.xlsx",
        help="Destination Excel path for the combined output (default: data/output/video_toll_alignment.xlsx).",
    )
    parser.add_argument(
        "--matched-config",
        type=Path,
        default=Path("config") / "matched_video_output.txt",
        help="Config file providing the destination root for matched videos.",
    )
    parser.add_argument(
        "--matched-root",
        type=Path,
        help="Override the destination root for matched videos (skips config lookup).",
    )
    parser.add_argument(
        "--video-roots-config",
        type=Path,
        default=Path("config") / "video_paths.txt",
        help="Config file listing video archive roots (default: config/video_paths.txt).",
    )
    parser.add_argument(
        "--video-roots",
        nargs="+",
        type=Path,
        help="Explicit video archive roots (overrides --video-roots-config).",
    )
    args = parser.parse_args(argv)
    matched_root = _resolve_destination_root(args.matched_root, args.matched_config)
    if args.video_roots:
        video_roots = [Path(os.path.expandvars(str(path))).expanduser() for path in args.video_roots]
    else:
        video_roots = _load_video_roots(args.video_roots_config)
    return Config(
        video_path=args.video,
        toll_path=args.tolls,
        output_path=args.output,
        video_sheet=args.sheet,
        threshold_minutes=args.threshold,
        matched_config=args.matched_config,
        matched_root=matched_root,
        video_roots_config=args.video_roots_config,
        video_roots=video_roots,
    )


def ensure_columns(df: pd.DataFrame, required: Iterable[str], context: str) -> None:
    missing = [col for col in required if col not in df.columns]
    if missing:
        raise ValueError(f"Missing columns {missing} in {context} data.")


def build_timestamp(df: pd.DataFrame, date_col: str, hour_col: str, minute_col: str, second_col: Optional[str] = None) -> pd.Series:
    date_series = pd.to_datetime(df[date_col], errors="coerce")
    hours = pd.to_numeric(df[hour_col], errors="coerce")
    minutes = pd.to_numeric(df[minute_col], errors="coerce")
    if second_col is not None:
        seconds = pd.to_numeric(df[second_col], errors="coerce")
    else:
        seconds = pd.Series(0, index=df.index, dtype="float64")

    if date_series.isna().any() or hours.isna().any() or minutes.isna().any() or seconds.isna().any():
        raise ValueError("Timestamp columns contain invalid values; unable to construct datetimes.")

    base = date_series.dt.normalize()
    timestamp = base + pd.to_timedelta(hours, unit="h") + pd.to_timedelta(minutes, unit="m") + pd.to_timedelta(seconds, unit="s")
    return timestamp


def round_to_quarter_hour(timestamp: pd.Timestamp) -> pd.Timestamp:
    if pd.isna(timestamp):
        return pd.NaT
    quarter = pd.Timedelta(minutes=15)
    day_start = timestamp.normalize()
    offset = timestamp - day_start
    quarter_seconds = quarter.total_seconds()
    index = int(offset.total_seconds() // quarter_seconds)
    lower = day_start + pd.to_timedelta(index * quarter_seconds, unit="s")
    upper = lower + quarter
    diff_lower = (timestamp - lower).total_seconds()
    diff_upper = (upper - timestamp).total_seconds()
    if diff_upper < diff_lower:
        return upper
    return lower


def load_video_data(config: Config) -> pd.DataFrame:
    video_df = pd.read_excel(config.video_path, sheet_name=config.video_sheet)
    ensure_columns(video_df, ("date", "hour", "minute"), "video inventory")
    video_df = video_df.copy()
    video_df["timestamp"] = build_timestamp(video_df, "date", "hour", "minute")
    return video_df


def load_toll_flags(config: Config) -> pd.DataFrame:
    toll_df = pd.read_excel(config.toll_path)
    ensure_columns(toll_df, ("Date", "Hour", "Minute", "Second"), "toll rate")
    toll_df = toll_df.copy()
    toll_df["timestamp"] = build_timestamp(toll_df, "Date", "Hour", "Minute", "Second")
    toll_df["timestamp"] = toll_df["timestamp"].map(round_to_quarter_hour)

    segment_columns = [col for col in toll_df.columns if col.lower().startswith("segment ")]
    if not segment_columns:
        raise ValueError("No segment columns found in toll rate data.")

    eb_segments = [col for col in segment_columns if int(col.split()[1]) <= 96]
    wb_segments = [col for col in segment_columns if int(col.split()[1]) >= 97]

    toll_df["has_eb"] = toll_df[eb_segments].notna().any(axis=1) if eb_segments else False
    toll_df["has_wb"] = toll_df[wb_segments].notna().any(axis=1) if wb_segments else False

    aggregated = (
        toll_df.groupby("timestamp", dropna=False)[["has_eb", "has_wb"]]
        .any()
        .reset_index()
    )
    return aggregated


def build_output(video_df: pd.DataFrame, toll_flags: pd.DataFrame, threshold: float) -> pd.DataFrame:
    merged = video_df.merge(toll_flags, how="left", on="timestamp")
    merged["has_eb"] = merged["has_eb"].astype("boolean").fillna(False)
    merged["has_wb"] = merged["has_wb"].astype("boolean").fillna(False)

    base_columns = ["date", "hour", "minute"]
    camera_columns = [
        col
        for col in merged.columns
        if col not in base_columns + ["timestamp", "has_eb", "has_wb"] and not col.endswith("_path")
    ]
    path_columns = [f"{camera}_path" for camera in camera_columns if f"{camera}_path" in merged.columns]
    flag_columns: List[str] = []

    for camera in camera_columns:
        if "_EB" in camera:
            lookup_col = "has_eb"
        elif "_WB" in camera:
            lookup_col = "has_wb"
        else:
            raise ValueError(f"Camera column '{camera}' does not indicate direction with _EB or _WB.")
        values = pd.to_numeric(merged[camera], errors="coerce")
        matches = values.gt(threshold) & merged[lookup_col]
        flag_column = f"{camera}_toll_flag"
        merged[flag_column] = np.where(matches, "Y", "")
        flag_columns.append(flag_column)

    ordered_columns = ["timestamp", *base_columns, *camera_columns, *path_columns, *flag_columns]
    return merged[ordered_columns]


def _parse_filename_timestamp(path: Path) -> Optional[datetime]:
    parsed = video_inventory.parse_filename(path)
    if not parsed:
        return None
    _, capture_dt = parsed
    return capture_dt


def _coerce_path(value: object) -> Optional[Path]:
    if isinstance(value, Path):
        return value
    if isinstance(value, str):
        candidate = value.strip()
        if candidate:
            return Path(candidate)
    return None


def _find_video_source(
    camera: str,
    timestamp: pd.Timestamp,
    video_roots: Sequence[Path],
    cache: Dict[Tuple[str, pd.Timestamp], Optional[Path]],
) -> Optional[Path]:
    key = (camera, timestamp)
    if key in cache:
        return cache[key]

    normalized_ts = pd.Timestamp(timestamp).to_pydatetime()
    patterns = [
        f"{camera}_{normalized_ts.strftime(FILENAME_TIMESTAMP_FORMAT)}*.mp4",
        f"{camera}_{normalized_ts.strftime(FILENAME_TIMESTAMP_FORMAT)}*.MP4",
    ]
    candidates: List[Path] = []
    missing_roots: List[Path] = []

    for root in video_roots:
        if not root.exists():
            missing_roots.append(root)
            continue
        for pattern in patterns:
            candidates.extend(root.rglob(pattern))

    if not candidates:
        day_patterns = [
            f"{camera}_{normalized_ts.strftime('%Y%m%d')}_*.mp4",
            f"{camera}_{normalized_ts.strftime('%Y%m%d')}_*.MP4",
        ]
        for root in video_roots:
            if not root.exists():
                continue
            for pattern in day_patterns:
                candidates.extend(root.rglob(pattern))

    valid: List[Tuple[Path, float]] = []
    for path in candidates:
        capture_dt = _parse_filename_timestamp(path)
        if capture_dt is None:
            continue
        if capture_dt.date() != normalized_ts.date():
            continue
        if capture_dt < normalized_ts - SEARCH_WINDOW or capture_dt > normalized_ts + SEARCH_WINDOW:
            continue
        delta_seconds = abs((capture_dt - normalized_ts).total_seconds())
        valid.append((path, delta_seconds))

    if not valid:
        for root in missing_roots:
            if root not in _MISSING_ROOTS_REPORTED:
                LOGGER.warning("Video root not found during search: %s", root)
                _MISSING_ROOTS_REPORTED.add(root)
        cache[key] = None
        return None

    best_path = min(valid, key=lambda entry: entry[1])[0]
    cache[key] = best_path
    return best_path


def copy_flagged_videos(df: pd.DataFrame, config: Config) -> None:
    flag_suffix = "_toll_flag"
    flag_columns = [col for col in df.columns if col.endswith(flag_suffix)]
    if not flag_columns:
        LOGGER.info("No toll flag columns detected; skipping video copy stage.")
        return

    cache: Dict[Tuple[str, pd.Timestamp], Optional[Path]] = {}
    processed: set[Tuple[str, pd.Timestamp]] = set()
    copied = skipped = missing = failed = 0

    for flag_col in flag_columns:
        camera_col = flag_col[: -len(flag_suffix)]
        if camera_col not in df.columns:
            LOGGER.warning("Camera column missing for flag %s", flag_col)
            continue

        path_col = f"{camera_col}_path"
        if path_col not in df.columns:
            LOGGER.debug("Path column %s not present; will rely on archive search.", path_col)

        flagged_rows = df[df[flag_col] == "Y"]
        for _, row in flagged_rows.iterrows():
            timestamp = row.get("timestamp")
            if pd.isna(timestamp):
                continue
            normalized_ts = pd.Timestamp(timestamp)
            key = (camera_col, normalized_ts)
            if key in processed:
                continue
            processed.add(key)

            source_path = None
            source_candidate = _coerce_path(row.get(path_col))
            if source_candidate and source_candidate.exists():
                source_path = source_candidate
            elif source_candidate and not source_candidate.exists():
                LOGGER.warning(
                    "Listed video path missing on disk for camera %s @ %s: %s",
                    camera_col,
                    normalized_ts,
                    source_candidate,
                )

            if source_path is None:
                source_path = _find_video_source(camera_col, normalized_ts, config.video_roots, cache)
            if not source_path or not source_path.exists():
                missing += 1
                LOGGER.warning("Source video not found for camera %s @ %s", camera_col, normalized_ts)
                continue

            dest_dir = config.matched_root / camera_col
            dest_dir.mkdir(parents=True, exist_ok=True)
            dest_path = dest_dir / source_path.name
            if dest_path.exists():
                skipped += 1
                LOGGER.info("Skipping copy; destination exists: %s", dest_path)
                continue

            try:
                shutil.copy2(source_path, dest_path)
                copied += 1
                LOGGER.info("Copied %s -> %s", source_path, dest_path)
            except OSError as exc:
                failed += 1
                LOGGER.error("Failed to copy %s -> %s: %s", source_path, dest_path, exc)

    LOGGER.info(
        "Video copy summary: copied=%s skipped=%s missing=%s failed=%s",
        copied,
        skipped,
        missing,
        failed,
    )


def write_output(df: pd.DataFrame, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_excel(output_path, index=False)


def main(argv: Optional[Sequence[str]] = None) -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    config = parse_args(argv)
    video_df = load_video_data(config)
    toll_flags = load_toll_flags(config)
    combined_df = build_output(video_df, toll_flags, config.threshold_minutes)
    write_output(combined_df, config.output_path)
    copy_flagged_videos(combined_df, config)


if __name__ == "__main__":
    main()