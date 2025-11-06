"""mp4_rename_helper
Purpose: Standardize I-66 MP4 filenames from the legacy pattern to the current convention.
CLI usage:
- Run `python scripts\mp4_rename_helper.py <base_dir>` for dry-run diagnostics (default behavior).
- Add `--apply` to write renames and create any needed location-specific subdirectories.
- Add `--mapping-csv path\to\map.csv` to remap mile markers before generating target names.
Inputs: Base directory path, optional mile-marker mapping CSV, dry-run toggle via CLI flags.
Outputs: Renamed files (or a dry-run report) plus console diagnostics for skipped items.
Dependencies: Standard library modules only (pathlib, re, argparse, csv, logging).
"""

from __future__ import annotations

import argparse
import csv
import logging
from dataclasses import dataclass
from pathlib import Path
import re
from typing import Dict, Iterable, List, Optional, Tuple


FILENAME_PATTERN = re.compile(
	r"^(?P<mile>\d+(?:\.\d+)?)(?:_(?P<direction>EB|WB|NB|SB))(?P<location>(?:_[^-]+)*)-(?P<date>\d{8})-(?P<time>\d{6})\.mp4$",
	re.IGNORECASE,
)


@dataclass
class RenameResult:
	processed: int
	renamed: int
	skipped: int
	collisions: int
	errors: List[str]


def load_mile_mapping(mapping_path: Optional[Path]) -> Dict[str, str]:
	"""Load an optional CSV that maps source mile markers to target values."""

	if mapping_path is None:
		return {}

	if not mapping_path.exists():
		raise FileNotFoundError(f"Mapping file not found: {mapping_path}")

	mapping: Dict[str, str] = {}
	with mapping_path.open(mode="r", encoding="utf-8", newline="") as handle:
		reader = csv.DictReader(handle)
		expected_columns = {"source_mile", "target_mile"}
		if reader.fieldnames is None or not expected_columns.issubset({name.strip() for name in reader.fieldnames}):
			raise ValueError(
				"Mapping CSV must contain columns named 'source_mile' and 'target_mile'."
			)
		for row in reader:
			source = row.get("source_mile", "").strip()
			target = row.get("target_mile", "").strip()
			if not source or not target:
				logging.debug("Skipping mapping row with missing values: %s", row)
				continue
			mapping[source] = target
	return mapping


def build_new_name(match: re.Match[str], mapping: Dict[str, str]) -> Tuple[str, Optional[str]]:
	"""Construct the new filename and optional target subdirectory."""

	mile = match.group("mile")
	direction = match.group("direction").upper()
	date_part = match.group("date")
	time_part = match.group("time")
	updated_mile = mapping.get(mile, mile)
	location = match.group("location") or ""
	prefix = f"I-66_MM_{updated_mile}_{direction}{location}"
	filename = f"{prefix}_{date_part}_{time_part}.mp4"
	subdir = prefix if location else None
	return filename, subdir


def rename_mp4_files(
	base_dir: Path,
	mapping: Optional[Dict[str, str]] = None,
	dry_run: bool = True,
	logger: Optional[logging.Logger] = None,
) -> RenameResult:
	"""Rename legacy MP4 files to the standardized I-66 naming scheme."""

	if logger is None:
		logger = logging.getLogger(__name__)

	if mapping is None:
		mapping = {}

	if not base_dir.exists() or not base_dir.is_dir():
		raise NotADirectoryError(f"Base directory not found or not a directory: {base_dir}")

	processed = renamed = skipped = collisions = 0
	errors: List[str] = []
	planned_moves: List[Tuple[Path, Path]] = []

	for file_path in base_dir.rglob("*.mp4"):
		processed += 1
		match = FILENAME_PATTERN.match(file_path.name)
		if not match:
			skipped += 1
			logger.debug("Skipping unmatched file: %s", file_path)
			continue

		target_name, target_dir_name = build_new_name(match, mapping)
		resolved_dir = file_path.parent if target_dir_name is None else file_path.parent / target_dir_name
		target_path = resolved_dir / target_name

		if target_path.exists() and target_path != file_path:
			collisions += 1
			errors.append(f"Collision: {target_path} already exists; source {file_path}")
			logger.warning("Collision detected for %s -> %s", file_path, target_path)
			continue

		planned_moves.append((file_path, target_path))

	for source, target in planned_moves:
		if source == target:
			logger.debug("No rename needed for %s", source)
			continue
		logger.info("Renaming %s -> %s", source, target.name)
		if not dry_run:
			target.parent.mkdir(parents=True, exist_ok=True)
			try:
				source.rename(target)
				renamed += 1
			except OSError as exc:  # pragma: no cover - best effort logging
				errors.append(f"Failed to rename {source} -> {target}: {exc}")
				logger.error("Rename failed for %s -> %s: %s", source, target, exc)
		else:
			renamed += 1

	return RenameResult(
		processed=processed,
		renamed=renamed,
		skipped=skipped,
		collisions=collisions,
		errors=errors,
	)


def configure_logging(verbose: bool) -> logging.Logger:
	"""Set up a module-level logger for CLI usage."""

	level = logging.DEBUG if verbose else logging.INFO
	logging.basicConfig(level=level, format="%(levelname)s: %(message)s")
	return logging.getLogger(__name__)


def parse_arguments(argv: Optional[Iterable[str]] = None) -> argparse.Namespace:
	"""CLI argument definitions."""

	parser = argparse.ArgumentParser(
		description=(
			"Rename MP4 files from '<mile>_<dir>-YYYYMMDD-HHMMSS.mp4' to "
			"'I-66_MM_<mile>_<dir>_YYYYMMDD_HHMMSS.mp4'."
		)
	)
	parser.add_argument("base_dir", type=Path, help="Root directory to scan recursively")
	parser.add_argument(
		"--mapping-csv",
		type=Path,
		default=None,
		help="Optional CSV with columns source_mile,target_mile to remap mile markers",
	)
	parser.add_argument(
		"--apply",
		action="store_true",
		help="Apply renames; otherwise perform a dry run",
	)
	parser.add_argument(
		"--verbose",
		action="store_true",
		help="Enable debug logging",
	)
	return parser.parse_args(argv)


def main(argv: Optional[Iterable[str]] = None) -> int:
	"""Entry point when executed as a script."""

	args = parse_arguments(argv)
	logger = configure_logging(args.verbose)

	mapping = load_mile_mapping(args.mapping_csv)
	result = rename_mp4_files(args.base_dir, mapping=mapping, dry_run=not args.apply, logger=logger)

	logger.info(
		"Scanned %s files: %s planned/renamed, %s skipped, %s collisions.",
		result.processed,
		result.renamed,
		result.skipped,
		result.collisions,
	)
	if result.errors:
		for entry in result.errors:
			logger.error(entry)
		return 1
	return 0


if __name__ == "__main__":  # pragma: no cover - CLI guard
	raise SystemExit(main())
