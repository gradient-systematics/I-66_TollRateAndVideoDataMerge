# I-66 Video Inventory Toolkit

Collect roadway camera video durations and build Excel readiness reports.

## Prerequisites

- Python 3.9+
- FFmpeg installed with `ffprobe` available on your `PATH`
- Install Python dependencies:

```cmd
python -m pip install -r requirements.txt
```

## Usage

Roots can be listed in `config\roots.txt` (one path per line). The script will
use that file by default if no `--roots` argument is supplied.

The starter `config\roots.txt` includes:

- `C:\Users\aligr\Gradient Systematics, LL\AMA-I24SL3 - Documents\02-DataCollection\TollDiversion\I-66-sample video collection`
- `C:\Git_projects\Traffic_Monitor\outputs\recording`

Run the inventory script by providing one or more root directories that contain
camera subfolders and video files named in the format
`<camera>_YYYYMMDD_HHMMSS.mp4` (or `.partial`). For example:

```cmd
python src\video_inventory.py --roots "C:\Users\aligr\Gradient Systematics, LL\AMA-I24SL3 - Documents\02-DataCollection\TollDiversion\I-66-sample video collection" "C:\Users\aligr\Gradient Systematics, LL\Gradient-GoogleAPI - Documents\AMA-Projects\I-66-VideoCollection"
```

Outputs are written to `data\output` by default:

- `video_inventory.xlsx` with two sheets:
  - `by_minute`: durations (floored minutes) by exact minute.
  - `by_quarter_hour`: durations mapped to the nearest quarter-hour (ties round down).
- `video_inventory_log.csv`: audit log detailing skipped files, duplicates, and
  parse issues.

Override the destination as needed:

```cmd
python src\video_inventory.py --roots "D:\Videos" --output-dir "D:\Reports\I66"
```

## Duplicate Handling

When multiple files represent the same camera and minute, the script keeps the
entry with the longest duration and records the others in the log.

## Logging

Unparsable filenames, missing roots, failed duration probes, and duplicate
removals are captured in `video_inventory_log.csv` for review. The script also
logs each directory and file as it processes them so progress is visible in the
console.
