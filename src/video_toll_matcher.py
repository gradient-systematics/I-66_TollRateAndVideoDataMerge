"""Merge video inventory and toll rate availability into a quarter-hour matrix.

This script reads the quarter-hour video inventory sheet alongside the
aggregated toll rate workbook. It outputs a new workbook that retains the
per-camera video durations and adds flag columns showing when toll data are
available for each timestamp. Flags are generated only when the video duration
exceeds a configurable threshold (default: 10 minutes).
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Optional, Sequence

import numpy as np
import pandas as pd


@dataclass
class Config:
    video_path: Path
    toll_path: Path
    output_path: Path
    video_sheet: str
    threshold_minutes: float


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
    args = parser.parse_args(argv)
    return Config(
        video_path=args.video,
        toll_path=args.tolls,
        output_path=args.output,
        video_sheet=args.sheet,
        threshold_minutes=args.threshold,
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
    camera_columns = [col for col in merged.columns if col not in base_columns + ["timestamp", "has_eb", "has_wb"]]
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

    ordered_columns = ["timestamp", *base_columns, *camera_columns, *flag_columns]
    return merged[ordered_columns]


def write_output(df: pd.DataFrame, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_excel(output_path, index=False)


def main(argv: Optional[Sequence[str]] = None) -> None:
    config = parse_args(argv)
    video_df = load_video_data(config)
    toll_flags = load_toll_flags(config)
    combined_df = build_output(video_df, toll_flags, config.threshold_minutes)
    write_output(combined_df, config.output_path)


if __name__ == "__main__":
    main()
