# I-66 Video Toll Alignment – User Manual

Follow this guide to stand up the toolchain, process new camera video batches, and deliver toll availability outputs without digging into the source code.

## Prerequisites
- Windows workstation with Python 3.9 or newer on `PATH`.
- Git access to `I-66_TollRateAndVideoDataMerge` and storage locations listed in `config/*.txt`.
- FFmpeg installed so that `ffprobe` runs from any command prompt (`ffprobe -version`).
- Raw data folders containing roadway video named `<camera>_YYYYMMDD_HHMMSS.mp4` (or `.partial`) and toll spreadsheets beginning `I-66_OD_Pairs_with_Tolls`.

## Environment Setup
1. Clone or pull the repository to your working directory.
2. Open a `cmd` prompt in the repo root and create the virtual environment:
	```cmd
	python -m venv .venv
	.\.venv\Scripts\activate
	```
3. Install Python dependencies:
	```cmd
	python -m pip install -r requirements.txt
	```
4. Verify FFmpeg access by running `ffprobe -version`; reinstall or update `PATH` if the command fails.

## Working with Input Data
1. Confirm the camera video roots in `config/video_paths.txt` (one directory per line). Update the list when new storage locations are added.
2. Confirm toll spreadsheet roots in `config/toll_rate_paths.txt`. Only files whose names start with `I-66_OD_Pairs_with_Tolls` are ingested; ensure copies or drafts include that prefix.
3. Place any ad-hoc input overrides in temporary folders and add their full paths to the respective config files before running the pipeline.
4. When adding fresh video, keep the `<camera>_YYYYMMDD_HHMMSS.mp4` naming convention; mismatches are logged and skipped.

## Running the Workflow
1. Activate the virtual environment if it is not already active: `.\.venv\Scripts\activate`.
2. Run the end-to-end pipeline (video inventory → toll aggregation → alignment → daily plots):
	```cmd
	python src\run_all.py --stop-on-error
	```
3. Monitor the console; each phase prints a completion banner or an error with an exit code.
4. Review outputs under `data/output`:
	- `video_inventory.xlsx` (`by_minute`, `by_quarter_hour` sheets) and `video_inventory_log.csv`
	- `aggregated_toll_rates.xlsx`
	- `video_toll_alignment.xlsx`
	- `plots\video_toll_availability_YYYY-MM-DD.png` (one per processed day)

## Customization
- Run individual scripts when only part of the workflow needs updating:
  - `python src\video_inventory.py --roots "D:\Videos" --output-dir "D:\Reports"`
	- `python src\video_inventory.py --assume-duration-minutes 15` (treats every existing file as a 15-minute clip so OneDrive placeholders stay cloud-only)
  - `python src\toll_rate_aggregator.py --roots ... --output-dir ...`
  - `python src\video_toll_matcher.py --threshold 12`
  - `python src\video_toll_plotter.py --dpi 200`
- Use `--config` flags to point at alternative path lists (for example, staging directories).
- Adjust the matcher threshold (`--threshold`) when the minimum acceptable video duration changes, and rerun the matcher plus plotter.

## Troubleshooting
- `ffprobe is required but not found`: Install FFmpeg and confirm its `bin` folder is on `PATH` before rerunning the inventory step.
- `No roots provided`: Update `config/video_paths.txt` or `config/toll_rate_paths.txt`, or supply `--roots` arguments directly.
- `Conflicting values for Segment ...`: Two toll files disagree for the same timestamp; locate the file names printed in the console, resolve the discrepancy, and rerun the aggregator.
- Empty sheets or blank plots: Confirm the input directories actually contain files for the target dates and respect the naming conventions; check `video_inventory_log.csv` for skipped files.
- Excel locked by another process: Close the workbook before rerunning scripts; outputs are overwritten in place.

## Next Steps
- Deliver `video_toll_alignment.xlsx` and daily PNG plots to analysts; archive the `video_inventory_log.csv` alongside raw inputs for traceability.
- Tag the processed date range in your deployment tracker or change log.
- If new cameras or toll segments are added, update config files, rerun the full pipeline, and notify the development team so tests can be extended.
