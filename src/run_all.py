"""Run the full data processing pipeline for I-66 toll/video alignment.

This helper orchestrates the existing scripts in the repository so that a
single command will:

1. Build the video inventory workbook.
2. Aggregate the toll rate snapshots.
3. Match video observations against toll availability.
4. Produce per-day availability heatmaps.

Example:

    C:/Git_projects/I-66_TollRateAndVideoDataMerge/.venv/Scripts/python.exe src/run_all.py

All scripts are executed with their default arguments. Override paths by
running the individual scripts if your workflow needs custom inputs.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path
from typing import List, Sequence, Tuple


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Execute the full toll/video data pipeline in sequence.")
    parser.add_argument(
        "--python",
        type=Path,
        default=Path(sys.executable),
        help="Python interpreter to use when launching each step (defaults to the current interpreter).",
    )
    parser.add_argument(
        "--stop-on-error",
        action="store_true",
        help="Stop immediately if any step fails. Without this flag the script continues running remaining steps.",
    )
    parser.add_argument(
        "--assume-duration-minutes",
        type=int,
        default=None,
        help="Pass through to video_inventory.py so it skips ffprobe and assumes a fixed duration for every video.",
    )
    return parser.parse_args(argv)


def run_pipeline(python_exe: Path, stop_on_error: bool, assume_duration: int | None) -> None:
    steps: List[Tuple[str, Path]] = [
        ("Video inventory", Path("src") / "video_inventory.py"),
        ("Toll rate aggregation", Path("src") / "toll_rate_aggregator.py"),
        ("Video/toll matcher", Path("src") / "video_toll_matcher.py"),
        ("Video/toll plotter", Path("src") / "video_toll_plotter.py"),
    ]

    for label, script_path in steps:
        command = [str(python_exe), str(script_path)]
        if label == "Video inventory" and assume_duration is not None:
            command.extend(["--assume-duration-minutes", str(assume_duration)])
        print(f"\n=== Running {label}: {' '.join(command)} ===")
        result = subprocess.run(command, check=False)
        if result.returncode == 0:
            print(f"=== {label} completed successfully ===")
        else:
            print(f"*** {label} failed with exit code {result.returncode} ***")
            if stop_on_error:
                raise SystemExit(result.returncode)


def main(argv: Sequence[str] | None = None) -> None:
    args = parse_args(argv)
    run_pipeline(args.python, args.stop_on_error, args.assume_duration_minutes)


if __name__ == "__main__":
    main()
