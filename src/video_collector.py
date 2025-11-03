"""
Video Collector Module

This module collects videos that have matching toll rates within a specified time window
and copies them to a destination folder. It also generates a filtered Excel file containing
only the toll rates that matched with videos.
"""

import os
import shutil
import time
from pathlib import Path
from datetime import datetime, timedelta
import pandas as pd


def load_config(config_file=None):
    """
    Load configuration from the video_collector_config.txt file.
    
    Parameters:
    -----------
    config_file : str, optional
        Path to the configuration file. If None, uses default location.
    
    Returns:
    --------
    dict
        Configuration parameters
    """
    if config_file is None:
        # Default config file location
        script_dir = Path(__file__).parent
        config_file = script_dir.parent / "config" / "video_collector_config.txt"
    
    config = {}
    
    with open(config_file, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            # Skip empty lines and comments
            if not line or line.startswith('#'):
                continue
            
            # Parse key=value pairs
            if '=' in line:
                key, value = line.split('=', 1)
                key = key.strip()
                value = value.strip()
                
                # Handle special cases
                if key == 'CAMERA_NAMES':
                    # Split comma-separated camera names
                    config[key] = [name.strip() for name in value.split(',')]
                elif key == 'TIME_WINDOW_MINUTES':
                    # Convert to float
                    config[key] = float(value)
                elif key == 'WEEKDAY_ONLY':
                    # Convert to boolean
                    config[key] = value.strip().lower() in ('true', '1', 'yes')
                elif key == 'MIN_FILE_SIZE_MB':
                    # Convert to float
                    config[key] = float(value)
                else:
                    config[key] = value
    
    return config


def read_toll_rates(toll_rates_file):
    """
    Read and parse toll rates from Excel file.
    
    Parameters:
    -----------
    toll_rates_file : str
        Path to the aggregated toll rates Excel file
    
    Returns:
    --------
    tuple
        (DataFrame with toll rates and datetime column, list of segment column names)
    """
    print(f"\nReading toll rates from: {toll_rates_file}")
    
    try:
        # Load Excel file
        df = pd.read_excel(toll_rates_file)
    except FileNotFoundError:
        print(f"Error: Toll rates file not found: {toll_rates_file}")
        raise
    except PermissionError:
        print(f"Error: Permission denied when reading toll rates file: {toll_rates_file}")
        raise
    except Exception as e:
        print(f"Error: Failed to read Excel file: {e}")
        raise
    
    print(f"Loaded {len(df)} toll rate records")
    
    # Validate required columns
    required_columns = ['Date', 'Hour', 'Minute', 'Second']
    missing_columns = [col for col in required_columns if col not in df.columns]
    if missing_columns:
        error_msg = f"Missing required columns in toll rates file: {', '.join(missing_columns)}"
        print(f"Error: {error_msg}")
        raise ValueError(error_msg)
    
    try:
        # Parse datetime from Date, Hour, Minute, Second columns
        df['Datetime'] = pd.to_datetime(
            df['Date'].astype(str) + ' ' + 
            df['Hour'].astype(str).str.zfill(2) + ':' + 
            df['Minute'].astype(str).str.zfill(2) + ':' + 
            df['Second'].astype(str).str.zfill(2)
        )
    except Exception as e:
        print(f"Error: Failed to parse datetime from toll rates data: {e}")
        raise
    
    # Find all segment columns
    segment_columns = [col for col in df.columns if col.startswith('Segment ')]
    
    # Determine the range of segments
    if segment_columns:
        # Extract segment numbers and find min/max
        segment_numbers = []
        for col in segment_columns:
            try:
                num = int(col.replace('Segment ', ''))
                segment_numbers.append(num)
            except ValueError:
                continue
        
        if segment_numbers:
            min_segment = min(segment_numbers)
            max_segment = max(segment_numbers)
            print(f"Found segments: {min_segment} to {max_segment} ({len(segment_columns)} total)")
        else:
            print(f"Found {len(segment_columns)} segment columns")
    else:
        print("Warning: No segment columns found in toll rates file")
    
    return df, segment_columns


def determine_relevant_segments(segment_columns, direction):
    """
    Determine which segment columns are relevant for a given camera direction.
    
    Parameters:
    -----------
    segment_columns : list
        List of all segment column names from the toll rates DataFrame
    direction : str
        Camera direction - 'EB' (Eastbound) or 'WB' (Westbound)
    
    Returns:
    --------
    list
        List of relevant segment column names for the given direction
    """
    relevant_segments = []
    
    for col in segment_columns:
        try:
            # Extract segment number from column name (e.g., "Segment 1" -> 1)
            segment_num = int(col.replace('Segment ', ''))
            
            if direction == 'EB':
                # Eastbound: Segment 1 to 96
                if 1 <= segment_num <= 96:
                    relevant_segments.append(col)
            elif direction == 'WB':
                # Westbound: Segment 97 to 179
                if 97 <= segment_num <= 179:
                    relevant_segments.append(col)
        except ValueError:
            # Skip if segment number cannot be parsed
            continue
    
    return relevant_segments


def get_segment_mapping(segment_columns):
    """
    Create a mapping of camera directions to their relevant segment columns.
    
    Parameters:
    -----------
    segment_columns : list
        List of all segment column names from the toll rates DataFrame
    
    Returns:
    --------
    dict
        Mapping of direction ('EB', 'WB') to list of relevant segment columns
    """
    mapping = {
        'EB': determine_relevant_segments(segment_columns, 'EB'),
        'WB': determine_relevant_segments(segment_columns, 'WB')
    }
    
    print(f"\nSegment mapping:")
    print(f"  EB (Eastbound): {len(mapping['EB'])} segments")
    print(f"  WB (Westbound): {len(mapping['WB'])} segments")
    
    return mapping


def build_video_source_paths(base_video_folder, camera_names):
    """
    Build source paths for video files for each camera.
    
    Parameters:
    -----------
    base_video_folder : str
        Base path where camera folders are located
    camera_names : list of str
        List of camera names to process
    
    Returns:
    --------
    dict
        Mapping of camera name to its source folder path
    """
    camera_paths = {}
    
    print(f"\nBuilding video source paths:")
    
    base_path = Path(base_video_folder)
    
    for camera_name in camera_names:
        # Construct path: base_folder\camera_name
        camera_path = base_path / camera_name
        camera_paths[camera_name] = camera_path
        
        # Check if path exists and is accessible
        if camera_path.exists():
            if camera_path.is_dir():
                try:
                    # Test if directory is accessible by listing it
                    list(camera_path.iterdir())
                    print(f"  ✓ {camera_name}: {camera_path}")
                except PermissionError:
                    print(f"  ✗ {camera_name}: {camera_path} (PERMISSION DENIED)")
                except Exception as e:
                    print(f"  ✗ {camera_name}: {camera_path} (ERROR: {e})")
            else:
                print(f"  ✗ {camera_name}: {camera_path} (NOT A DIRECTORY)")
        else:
            print(f"  ✗ {camera_name}: {camera_path} (NOT FOUND)")
    
    return camera_paths


def parse_video_filename(video_path, camera_name):
    """
    Parse video filename to extract timestamp information.
    
    Expected format: {camera_name}_{YYYYMMDD}_{HHMMSS}.mp4
    Example: I-66_MM_61.6_EB_20250929_120026.mp4
    
    Parameters:
    -----------
    video_path : Path
        Full path to the video file
    camera_name : str
        Expected camera name in the filename
    
    Returns:
    --------
    dict or None
        Dictionary with video info (full_path, camera_name, timestamp, filename) or None if parsing fails
    """
    filename = video_path.name
    
    try:
        # Remove .mp4 extension
        name_without_ext = filename.replace('.mp4', '')
        
        # Split by underscore
        parts = name_without_ext.split('_')
        
        # Expected format: camera parts + date + time
        # Example: I-66_MM_61.6_EB_20250929_120026
        # Need to find date (8 digits) and time (6 digits) from the end
        
        if len(parts) < 2:
            return None
        
        # Get the last two parts (should be date and time)
        time_part = parts[-1]  # HHMMSS
        date_part = parts[-2]  # YYYYMMDD
        
        # Validate format
        if len(date_part) != 8 or not date_part.isdigit():
            return None
        if len(time_part) != 6 or not time_part.isdigit():
            return None
        
        # Parse date and time
        year = int(date_part[0:4])
        month = int(date_part[4:6])
        day = int(date_part[6:8])
        
        hour = int(time_part[0:2])
        minute = int(time_part[2:4])
        second = int(time_part[4:6])
        
        # Create datetime object
        timestamp = datetime(year, month, day, hour, minute, second)
        
        return {
            'full_path': video_path,
            'camera_name': camera_name,
            'timestamp': timestamp,
            'filename': filename
        }
        
    except (ValueError, IndexError) as e:
        return None


def scan_video_files(camera_paths):
    """
    Scan camera folders for video files and parse their timestamps.
    
    Parameters:
    -----------
    camera_paths : dict
        Mapping of camera name to source folder path
    
    Returns:
    --------
    list
        List of dictionaries containing video information
    """
    all_videos = []
    
    print(f"\nScanning for video files:")
    
    for camera_name, camera_path in camera_paths.items():
        if not camera_path.exists():
            print(f"  Skipping {camera_name}: folder not found")
            continue
        
        if not camera_path.is_dir():
            print(f"  Skipping {camera_name}: not a directory")
            continue
        
        try:
            # List all .mp4 files in the folder
            video_files = list(camera_path.glob('*.mp4'))
        except PermissionError:
            print(f"  Skipping {camera_name}: permission denied")
            continue
        except Exception as e:
            print(f"  Skipping {camera_name}: error accessing folder ({e})")
            continue
        
        print(f"  {camera_name}: Found {len(video_files)} video files")
        
        parsed_count = 0
        for video_file in video_files:
            try:
                video_info = parse_video_filename(video_file, camera_name)
                
                if video_info:
                    all_videos.append(video_info)
                    parsed_count += 1
                else:
                    print(f"    Warning: Could not parse filename: {video_file.name}")
            except Exception as e:
                print(f"    Warning: Error processing {video_file.name}: {e}")
        
        print(f"    Successfully parsed: {parsed_count}/{len(video_files)}")
    
    print(f"\nTotal videos found and parsed: {len(all_videos)}")
    
    return all_videos


def is_weekday_video(video_timestamp, timezone_offset_hours=1):
    """
    Check if a video was recorded on a weekday (Monday-Friday).
    
    Videos are stamped in Central Time but recorded in Eastern Time.
    This function adjusts for the timezone difference.
    
    Parameters:
    -----------
    video_timestamp : datetime
        The timestamp from the video filename (in Central Time)
    timezone_offset_hours : int, optional
        Hours to add to convert from Central to Eastern (default: 1)
    
    Returns:
    --------
    bool
        True if the video was recorded on a weekday (Monday-Friday)
    """
    # Adjust timestamp to Eastern Time (actual recording time)
    eastern_timestamp = video_timestamp + timedelta(hours=timezone_offset_hours)
    
    # Get day of week (0=Monday, 6=Sunday)
    day_of_week = eastern_timestamp.weekday()
    
    # Weekdays are Monday (0) through Friday (4)
    return day_of_week < 5


def filter_weekday_videos(video_files, weekday_only=True):
    """
    Filter videos to only include those recorded on weekdays.
    
    Parameters:
    -----------
    video_files : list
        List of video info dictionaries
    weekday_only : bool
        If True, filter to weekdays only. If False, return all videos.
    
    Returns:
    --------
    list
        Filtered list of video info dictionaries
    """
    if not weekday_only:
        print(f"\nWeekday filter: DISABLED (processing all videos)")
        return video_files
    
    print(f"\nFiltering for weekday videos only...")
    print(f"Note: Videos are stamped in Central Time but recorded in Eastern Time (+1 hour)")
    
    weekday_videos = []
    weekend_videos = []
    
    for video in video_files:
        if is_weekday_video(video['timestamp']):
            weekday_videos.append(video)
        else:
            weekend_videos.append(video)
    
    print(f"  Weekday videos (Mon-Fri): {len(weekday_videos)}")
    print(f"  Weekend videos (Sat-Sun): {len(weekend_videos)}")
    print(f"  Total videos: {len(video_files)}")
    print(f"  Filtered out: {len(weekend_videos)}")
    
    return weekday_videos


def filter_videos_by_size(video_files, min_size_mb=15):
    """
    Filter videos to only include those meeting minimum file size requirement.
    
    Parameters:
    -----------
    video_files : list
        List of video info dictionaries
    min_size_mb : float
        Minimum file size in megabytes (default: 15 MB)
    
    Returns:
    --------
    list
        Filtered list of video info dictionaries
    """
    if min_size_mb <= 0:
        print(f"\nFile size filter: DISABLED (min_size_mb={min_size_mb})")
        return video_files
    
    print(f"\nFiltering videos by file size (minimum: {min_size_mb} MB)...")
    
    valid_videos = []
    too_small_videos = []
    min_size_bytes = min_size_mb * 1024 * 1024  # Convert MB to bytes
    
    for video in video_files:
        video_path = video['full_path']
        
        try:
            # Get file size in bytes
            file_size_bytes = video_path.stat().st_size
            file_size_mb = file_size_bytes / (1024 * 1024)
            
            # Add file size to video info
            video['file_size_mb'] = round(file_size_mb, 2)
            
            if file_size_bytes >= min_size_bytes:
                valid_videos.append(video)
            else:
                too_small_videos.append((video['filename'], file_size_mb))
        except Exception as e:
            print(f"  Warning: Could not get file size for {video['filename']}: {e}")
            # Include the video anyway if we can't check its size
            valid_videos.append(video)
    
    print(f"  Videos meeting size requirement: {len(valid_videos)}")
    print(f"  Videos too small (< {min_size_mb} MB): {len(too_small_videos)}")
    
    if too_small_videos and len(too_small_videos) <= 10:
        print(f"\n  Files filtered out (too small):")
        for filename, size in too_small_videos:
            print(f"    - {filename}: {size:.2f} MB")
    elif too_small_videos:
        print(f"\n  First 10 files filtered out (too small):")
        for filename, size in too_small_videos[:10]:
            print(f"    - {filename}: {size:.2f} MB")
        print(f"    ... and {len(too_small_videos) - 10} more")
    
    print(f"  Total videos: {len(video_files)}")
    print(f"  Filtered out: {len(too_small_videos)}")
    
    return valid_videos


def extract_direction_from_camera(camera_name):
    """
    Extract direction (EB or WB) from camera name.
    
    Parameters:
    -----------
    camera_name : str
        Camera name (e.g., "I-66_MM_61.6_EB")
    
    Returns:
    --------
    str or None
        'EB' for Eastbound, 'WB' for Westbound, or None if not found
    """
    if 'EB' in camera_name.upper():
        return 'EB'
    elif 'WB' in camera_name.upper():
        return 'WB'
    return None


def has_toll_rate_values(toll_row, segment_columns):
    """
    Check if a toll rate row has any non-empty values in specified segment columns.
    
    Parameters:
    -----------
    toll_row : pandas Series
        A row from the toll rates DataFrame
    segment_columns : list
        List of segment column names to check
    
    Returns:
    --------
    bool
        True if at least one segment has a non-empty value
    """
    for col in segment_columns:
        if col in toll_row.index:
            value = toll_row[col]
            # Check if value is not NaN and not empty
            if pd.notna(value) and value != '':
                return True
    return False


def match_videos_with_toll_rates(video_files, toll_rates_df, segment_mapping, time_window_minutes):
    """
    Match videos with toll rates within the specified time window.
    
    Parameters:
    -----------
    video_files : list
        List of video info dictionaries
    toll_rates_df : DataFrame
        DataFrame containing toll rates with Datetime column
    segment_mapping : dict
        Mapping of direction ('EB', 'WB') to relevant segment columns
    time_window_minutes : float
        Time window for matching (±minutes)
    
    Returns:
    --------
    list
        List of matched video-toll rate pairs
    """
    matches = []
    time_window = timedelta(minutes=time_window_minutes)
    
    print(f"\nMatching videos with toll rates:")
    print(f"Time window: ±{time_window_minutes} minutes")
    
    matched_count = 0
    unmatched_count = 0
    
    for video in video_files:
        video_timestamp = video['timestamp']
        camera_name = video['camera_name']
        
        # Extract direction from camera name
        direction = extract_direction_from_camera(camera_name)
        
        if direction not in segment_mapping:
            print(f"  Warning: Could not determine direction for {camera_name}")
            unmatched_count += 1
            continue
        
        # Get relevant segment columns for this direction
        relevant_segments = segment_mapping[direction]
        
        if not relevant_segments:
            print(f"  Warning: No relevant segments for {direction} direction")
            unmatched_count += 1
            continue
        
        # Filter toll rates within time window
        time_min = video_timestamp - time_window
        time_max = video_timestamp + time_window
        
        candidate_tolls = toll_rates_df[
            (toll_rates_df['Datetime'] >= time_min) & 
            (toll_rates_df['Datetime'] <= time_max)
        ]
        
        # Find valid matches (toll rates with values in relevant segments)
        valid_matches = []
        
        for idx, toll_row in candidate_tolls.iterrows():
            # Check if this toll rate has any values in relevant segments
            if has_toll_rate_values(toll_row, relevant_segments):
                # Calculate time difference
                time_diff = abs((toll_row['Datetime'] - video_timestamp).total_seconds() / 60.0)
                
                valid_matches.append({
                    'toll_index': idx,
                    'toll_row': toll_row,
                    'time_difference_minutes': time_diff
                })
        
        # If multiple matches found, keep the one with smallest time difference
        if valid_matches:
            # Sort by time difference and get the closest match
            best_match = min(valid_matches, key=lambda x: x['time_difference_minutes'])
            
            matches.append({
                'video_info': video,
                'toll_index': best_match['toll_index'],
                'toll_row': best_match['toll_row'],
                'time_difference_minutes': best_match['time_difference_minutes'],
                'direction': direction
            })
            matched_count += 1
        else:
            unmatched_count += 1
    
    print(f"\nMatching results:")
    print(f"  Matched videos: {matched_count}")
    print(f"  Unmatched videos: {unmatched_count}")
    print(f"  Total videos processed: {len(video_files)}")
    
    return matches


def copy_matched_videos(matches, destination_folder):
    """
    Copy matched videos to the destination folder.
    Each camera's videos will be copied to its own subfolder.
    
    Parameters:
    -----------
    matches : list
        List of matched video-toll rate pairs
    destination_folder : str
        Path where matched videos should be copied
    
    Returns:
    --------
    dict
        Copy results with success and failure counts
    """
    print(f"\nCopying matched videos to: {destination_folder}")
    print(f"Note: Videos will be organized in camera-specific subfolders")
    
    # Create main destination folder if it doesn't exist
    dest_path = Path(destination_folder)
    try:
        dest_path.mkdir(parents=True, exist_ok=True)
        print(f"Main destination folder ready: {dest_path}")
    except PermissionError:
        print(f"Error: Permission denied when creating destination folder: {dest_path}")
        return {'copied_count': 0, 'failed_count': len(matches), 'copied_files': []}
    except Exception as e:
        print(f"Error: Failed to create destination folder: {e}")
        return {'copied_count': 0, 'failed_count': len(matches), 'copied_files': []}
    
    copied_count = 0
    failed_count = 0
    copied_files = []
    error_details = []
    camera_folders_created = set()
    
    for match in matches:
        video_info = match['video_info']
        source_path = video_info['full_path']
        filename = video_info['filename']
        camera_name = video_info['camera_name']
        
        # Create camera-specific subfolder
        camera_dest_path = dest_path / camera_name
        
        # Create camera folder if not already created
        if camera_name not in camera_folders_created:
            try:
                camera_dest_path.mkdir(parents=True, exist_ok=True)
                print(f"\n  Created camera folder: {camera_name}")
                camera_folders_created.add(camera_name)
            except PermissionError:
                print(f"  Error: Permission denied creating folder for {camera_name}")
                failed_count += 1
                error_details.append((filename, f"Cannot create camera folder: {camera_name}"))
                continue
            except Exception as e:
                print(f"  Error: Failed to create folder for {camera_name}: {e}")
                failed_count += 1
                error_details.append((filename, f"Cannot create camera folder: {e}"))
                continue
        
        # Destination path includes camera subfolder
        destination_path = camera_dest_path / filename
        
        try:
            # Check if source file still exists
            if not source_path.exists():
                raise FileNotFoundError(f"Source file not found: {source_path}")
            
            # Check if destination already exists
            if destination_path.exists():
                print(f"  ⚠ {filename} already exists in destination, overwriting...")
            
            # Copy the video file with retry for cloud errors
            try:
                shutil.copy2(source_path, destination_path)
            except OSError as copy_error:
                # Check if it's a cloud timeout error (WinError 426)
                if hasattr(copy_error, 'winerror') and copy_error.winerror == 426:
                    print(f"    ⚠ Cloud timeout for {filename}, retrying in 5 seconds...")
                    time.sleep(5)  # Wait for cloud file to become available
                    try:
                        shutil.copy2(source_path, destination_path)
                        print(f"    ✓ Retry successful")
                    except OSError as retry_error:
                        # If second attempt fails, try one more time with longer wait
                        if hasattr(retry_error, 'winerror') and retry_error.winerror == 426:
                            print(f"    ⚠ Still timing out, retrying in 10 seconds...")
                            time.sleep(10)
                            shutil.copy2(source_path, destination_path)
                            print(f"    ✓ Retry successful after extended wait")
                        else:
                            raise retry_error
                else:
                    raise copy_error
            
            copied_count += 1
            copied_files.append({'camera': camera_name, 'filename': filename})
            print(f"    ✓ Copied: {filename}")
            
        except PermissionError as e:
            failed_count += 1
            error_msg = f"Permission denied"
            error_details.append((filename, error_msg))
            print(f"    ✗ Failed to copy {filename}: {error_msg}")
        except OSError as e:
            failed_count += 1
            # Check for specific error codes
            if e.errno == 28:  # No space left on device
                error_msg = "No space left on device"
            elif e.errno == 30:  # Read-only file system
                error_msg = "Destination is read-only"
            else:
                error_msg = f"OS error: {e}"
            error_details.append((filename, error_msg))
            print(f"    ✗ Failed to copy {filename}: {error_msg}")
        except Exception as e:
            failed_count += 1
            error_msg = str(e)
            error_details.append((filename, error_msg))
            print(f"    ✗ Failed to copy {filename}: {error_msg}")
    
    print(f"\nCopy summary:")
    print(f"  Camera folders created: {len(camera_folders_created)}")
    for camera in sorted(camera_folders_created):
        camera_files = [f for f in copied_files if f['camera'] == camera]
        print(f"    {camera}: {len(camera_files)} videos")
    print(f"  Successfully copied: {copied_count}")
    print(f"  Failed: {failed_count}")
    print(f"  Total: {len(matches)}")
    
    if error_details:
        print(f"\nError details:")
        for filename, error in error_details[:5]:  # Show first 5 errors
            print(f"  - {filename}: {error}")
        if len(error_details) > 5:
            print(f"  ... and {len(error_details) - 5} more errors")
    
    return {
        'copied_count': copied_count,
        'failed_count': failed_count,
        'copied_files': copied_files,
        'error_details': error_details
    }


def create_filtered_toll_rates(matches, toll_rates_df):
    """
    Create a filtered DataFrame containing only toll rates that matched with videos.
    
    Parameters:
    -----------
    matches : list
        List of matched video-toll rate pairs
    toll_rates_df : DataFrame
        Original toll rates DataFrame
    
    Returns:
    --------
    DataFrame
        Filtered toll rates with additional columns for matched video information
    """
    print(f"\nCreating filtered toll rates DataFrame...")
    
    # Group matches by toll rate index to handle multiple videos matching same toll rate
    toll_to_videos = {}
    for match in matches:
        toll_idx = match['toll_index']
        video_info = match['video_info']
        time_diff = match['time_difference_minutes']
        
        if toll_idx not in toll_to_videos:
            toll_to_videos[toll_idx] = []
        
        toll_to_videos[toll_idx].append({
            'filename': video_info['filename'],
            'camera': video_info['camera_name'],
            'video_timestamp': video_info['timestamp'],
            'time_difference': time_diff
        })
    
    # Create list of rows for the filtered DataFrame
    filtered_rows = []
    
    for toll_idx, video_matches in toll_to_videos.items():
        # Get the original toll rate row
        toll_row = toll_rates_df.loc[toll_idx].copy()
        
        # If multiple videos match this toll rate, create a row for each
        for video_match in video_matches:
            row_dict = toll_row.to_dict()
            
            # Add new columns with video information
            row_dict['Matched_Video_Filename'] = video_match['filename']
            row_dict['Camera'] = video_match['camera']
            row_dict['Video_Timestamp'] = video_match['video_timestamp']
            row_dict['Time_Difference_Minutes'] = round(video_match['time_difference'], 2)
            
            filtered_rows.append(row_dict)
    
    # Create DataFrame from the rows
    filtered_df = pd.DataFrame(filtered_rows)
    
    # Reorder columns to put new columns after the datetime columns
    original_cols = toll_rates_df.columns.tolist()
    new_cols = ['Matched_Video_Filename', 'Camera', 'Video_Timestamp', 'Time_Difference_Minutes']
    
    # Build the column order: original columns + new columns
    # Insert new columns after 'Datetime' if it exists, or after 'Second'
    if 'Datetime' in original_cols:
        insert_pos = original_cols.index('Datetime') + 1
    elif 'Second' in original_cols:
        insert_pos = original_cols.index('Second') + 1
    else:
        insert_pos = 4  # After Date, Hour, Minute, Second
    
    # Construct final column order
    final_cols = original_cols[:insert_pos] + new_cols + original_cols[insert_pos:]
    
    # Keep only columns that exist in the filtered_df
    final_cols = [col for col in final_cols if col in filtered_df.columns]
    filtered_df = filtered_df[final_cols]
    
    # Drop duplicate rows
    rows_before = len(filtered_df)
    filtered_df = filtered_df.drop_duplicates()
    rows_after = len(filtered_df)
    duplicates_removed = rows_before - rows_after
    
    print(f"Filtered DataFrame created:")
    print(f"  Unique toll rates matched: {len(toll_to_videos)}")
    print(f"  Total rows (including multiple videos per toll rate): {rows_before}")
    if duplicates_removed > 0:
        print(f"  Duplicate rows removed: {duplicates_removed}")
    print(f"  Final rows: {rows_after}")
    
    return filtered_df


def export_filtered_toll_rates(filtered_df, destination_folder):
    """
    Export filtered toll rates to Excel file.
    
    Parameters:
    -----------
    filtered_df : DataFrame
        Filtered toll rates DataFrame with matched video information
    destination_folder : str
        Path where the Excel file should be saved
    
    Returns:
    --------
    str
        Path to the exported Excel file
    """
    print(f"\nExporting filtered toll rates to Excel...")
    
    # Sort by Date, Hour, Minute
    sort_columns = []
    if 'Date' in filtered_df.columns:
        sort_columns.append('Date')
    if 'Hour' in filtered_df.columns:
        sort_columns.append('Hour')
    if 'Minute' in filtered_df.columns:
        sort_columns.append('Minute')
    
    if sort_columns:
        filtered_df = filtered_df.sort_values(by=sort_columns)
        print(f"  Sorted by: {', '.join(sort_columns)}")
    
    # Create output file path
    dest_path = Path(destination_folder)
    
    # Ensure destination folder exists
    try:
        dest_path.mkdir(parents=True, exist_ok=True)
    except PermissionError:
        error_msg = f"Permission denied when creating destination folder: {dest_path}"
        print(f"  ✗ {error_msg}")
        raise PermissionError(error_msg)
    except Exception as e:
        error_msg = f"Failed to create destination folder: {e}"
        print(f"  ✗ {error_msg}")
        raise
    
    output_file = dest_path / "filtered_toll_rates_with_videos.xlsx"
    
    # Export to Excel
    try:
        filtered_df.to_excel(output_file, index=False, engine='openpyxl')
        print(f"  ✓ Successfully exported to: {output_file}")
        print(f"  Total rows exported: {len(filtered_df)}")
        return str(output_file)
    except PermissionError:
        error_msg = f"Permission denied when writing to: {output_file}"
        print(f"  ✗ {error_msg}")
        raise PermissionError(error_msg)
    except ImportError:
        error_msg = "openpyxl library not installed. Install with: pip install openpyxl"
        print(f"  ✗ {error_msg}")
        raise ImportError(error_msg)
    except Exception as e:
        error_msg = f"Failed to export Excel file: {e}"
        print(f"  ✗ {error_msg}")
        raise


def generate_summary_report(start_time, camera_names, video_files, matches, copy_results, 
                            filtered_toll_rates_df, destination_folder, excel_file, weekday_only=True):
    """
    Generate and print a comprehensive summary report of the collection process.
    
    Parameters:
    -----------
    start_time : datetime
        When the process started
    camera_names : list
        List of camera names processed
    video_files : list
        List of all video files found
    matches : list
        List of matched video-toll rate pairs
    copy_results : dict
        Results from copying videos
    filtered_toll_rates_df : DataFrame
        Filtered toll rates DataFrame
    destination_folder : str
        Destination folder path
    excel_file : str
        Path to exported Excel file
    weekday_only : bool, optional
        Whether weekday filter was enabled
    """
    end_time = datetime.now()
    duration = (end_time - start_time).total_seconds()
    
    print("\n" + "="*70)
    print("=== VIDEO COLLECTION SUMMARY REPORT ===")
    print("="*70)
    
    # Timestamps
    print(f"\nProcessing started:  {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Processing completed: {end_time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Total duration: {duration:.1f} seconds")
    
    # Configuration used
    print(f"\n--- Configuration ---")
    print(f"Weekday filter: {'ENABLED (Mon-Fri only)' if weekday_only else 'DISABLED (all days)'}")
    if weekday_only:
        print(f"  Note: Videos stamped in Central Time, recorded in Eastern Time (+1 hour)")
    
    # Camera information
    print(f"\n--- Camera Information ---")
    print(f"Cameras processed: {len(camera_names)}")
    for camera in camera_names:
        print(f"  - {camera}")
    
    # Videos found per camera
    print(f"\n--- Videos Found Per Camera ---")
    camera_video_counts = {}
    for video in video_files:
        cam = video['camera_name']
        camera_video_counts[cam] = camera_video_counts.get(cam, 0) + 1
    
    for camera in camera_names:
        count = camera_video_counts.get(camera, 0)
        print(f"  {camera}: {count} videos")
    print(f"Total videos found: {len(video_files)}")
    
    # Matching results
    print(f"\n--- Matching Results ---")
    print(f"Videos matched with toll rates: {len(matches)}")
    print(f"Videos without matches: {len(video_files) - len(matches)}")
    
    # Matched videos per camera
    camera_match_counts = {}
    for match in matches:
        cam = match['video_info']['camera_name']
        camera_match_counts[cam] = camera_match_counts.get(cam, 0) + 1
    
    print(f"\nMatches per camera:")
    for camera in camera_names:
        count = camera_match_counts.get(camera, 0)
        print(f"  {camera}: {count} matched")
    
    # Cameras with no matches
    cameras_no_matches = [cam for cam in camera_names if camera_match_counts.get(cam, 0) == 0]
    if cameras_no_matches:
        print(f"\nCameras with NO matches:")
        for camera in cameras_no_matches:
            print(f"  - {camera}")
    
    # Copy results
    print(f"\n--- Copy Results ---")
    print(f"Videos successfully copied: {copy_results['copied_count']}")
    print(f"Videos failed to copy: {copy_results['failed_count']}")
    
    # Toll rates information
    print(f"\n--- Toll Rate Information ---")
    unique_toll_rates = len(set(match['toll_index'] for match in matches))
    print(f"Unique toll rates matched: {unique_toll_rates}")
    print(f"Total toll rate rows (with duplicates): {len(filtered_toll_rates_df)}")
    
    # Output locations
    print(f"\n--- Output Locations ---")
    print(f"Videos copied to: {destination_folder}")
    if excel_file:
        print(f"Filtered toll rates: {excel_file}")
    else:
        print(f"Filtered toll rates: Export failed")
    
    print("\n" + "="*70)
    print("=== PROCESSING COMPLETE ===")
    print("="*70 + "\n")


def collect_videos_with_toll_rates(
    camera_names=None,
    base_video_folder=None,
    destination_folder=None,
    toll_rates_file=None,
    time_window_minutes=None,
    weekday_only=None,
    min_file_size_mb=None,
    config_file=None
):
    """
    Collect and copy videos that have matching toll rates within a time window.
    
    Parameters:
    -----------
    camera_names : list of str, optional
        List of camera names to process (e.g., ["I-66_MM_61.6_EB", "I-66_MM_60.2_WB"])
        If None, will be read from config file.
    base_video_folder : str, optional
        Base path where camera folders are located. If None, will be read from config file.
    destination_folder : str, optional
        Path where matched videos should be copied. If None, will be read from config file.
    toll_rates_file : str, optional
        Path to the aggregated toll rates Excel file. If None, will be read from config file.
    time_window_minutes : float, optional
        Time window for matching (±minutes). If None, will be read from config file.
    weekday_only : bool, optional
        If True, only process videos recorded on weekdays (Mon-Fri). 
        Videos are stamped in Central Time but recorded in Eastern Time (+1 hour).
        If None, will be read from config file (default: True).
    min_file_size_mb : float, optional
        Minimum file size in megabytes for videos to be processed.
        If None, will be read from config file (default: 15 MB).
    config_file : str, optional
        Path to configuration file. If None, uses default location.
    
    Returns:
    --------
    dict
        Summary statistics of the collection process
    """
    # Load configuration
    config = load_config(config_file)
    
    # Use provided parameters or fall back to config file
    camera_names = camera_names if camera_names is not None else config.get('CAMERA_NAMES')
    base_video_folder = base_video_folder if base_video_folder is not None else config.get('BASE_VIDEO_FOLDER')
    destination_folder = destination_folder if destination_folder is not None else config.get('DESTINATION_FOLDER')
    toll_rates_file = toll_rates_file if toll_rates_file is not None else config.get('TOLL_RATES_FILE')
    time_window_minutes = time_window_minutes if time_window_minutes is not None else config.get('TIME_WINDOW_MINUTES', 7.5)
    weekday_only = weekday_only if weekday_only is not None else config.get('WEEKDAY_ONLY', True)
    min_file_size_mb = min_file_size_mb if min_file_size_mb is not None else config.get('MIN_FILE_SIZE_MB', 15)
    
    # Record start time
    start_time = datetime.now()
    
    print(f"\n=== Video Collection Started ===")
    print(f"Timestamp: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Camera names: {camera_names}")
    print(f"Base video folder: {base_video_folder}")
    print(f"Destination folder: {destination_folder}")
    print(f"Toll rates file: {toll_rates_file}")
    print(f"Time window: ±{time_window_minutes} minutes")
    print(f"Weekday only filter: {weekday_only}")
    print(f"Minimum file size: {min_file_size_mb} MB")
    
    # Validate inputs
    if not camera_names:
        print(f"\nError: No camera names provided")
        return {"status": "error", "message": "No camera names provided"}
    
    if not base_video_folder:
        print(f"\nError: Base video folder not specified")
        return {"status": "error", "message": "Base video folder not specified"}
    
    if not destination_folder:
        print(f"\nError: Destination folder not specified")
        return {"status": "error", "message": "Destination folder not specified"}
    
    if not toll_rates_file:
        print(f"\nError: Toll rates file not specified")
        return {"status": "error", "message": "Toll rates file not specified"}
    
    # Check if base video folder exists
    base_video_path = Path(base_video_folder)
    if not base_video_path.exists():
        print(f"\nError: Base video folder does not exist: {base_video_folder}")
        return {"status": "error", "message": f"Base video folder not found: {base_video_folder}"}
    
    if not base_video_path.is_dir():
        print(f"\nError: Base video folder path is not a directory: {base_video_folder}")
        return {"status": "error", "message": f"Base video folder is not a directory: {base_video_folder}"}
    
    # Check if toll rates file exists
    toll_rates_path = Path(toll_rates_file)
    if not toll_rates_path.exists():
        print(f"\nError: Toll rates file does not exist: {toll_rates_file}")
        return {"status": "error", "message": f"Toll rates file not found: {toll_rates_file}"}
    
    if not toll_rates_path.is_file():
        print(f"\nError: Toll rates path is not a file: {toll_rates_file}")
        return {"status": "error", "message": f"Toll rates path is not a file: {toll_rates_file}"}
    
    # Step 3: Read toll rates data
    try:
        toll_rates_df, segment_columns = read_toll_rates(toll_rates_file)
    except FileNotFoundError:
        print(f"Error: Toll rates file not found: {toll_rates_file}")
        return {"status": "error", "message": "Toll rates file not found"}
    except PermissionError:
        print(f"Error: Permission denied reading toll rates file")
        return {"status": "error", "message": "Permission denied reading toll rates file"}
    except ValueError as e:
        print(f"Error: Invalid toll rates file format: {e}")
        return {"status": "error", "message": f"Invalid toll rates file: {e}"}
    except Exception as e:
        print(f"Error reading toll rates file: {e}")
        return {"status": "error", "message": f"Error reading toll rates: {e}"}
    
    # Step 4: Determine relevant segments per camera direction
    segment_mapping = get_segment_mapping(segment_columns)
    
    # Step 5: Build video source paths for each camera
    camera_paths = build_video_source_paths(base_video_folder, camera_names)
    
    # Check if any camera folders exist
    existing_cameras = [cam for cam, path in camera_paths.items() if path.exists()]
    if not existing_cameras:
        print(f"\nError: No camera folders found in {base_video_folder}")
        return {"status": "error", "message": "No camera folders found"}
    
    # Step 6: Scan and parse video files
    video_files = scan_video_files(camera_paths)
    
    if not video_files:
        print(f"\nError: No valid video files found")
        return {"status": "error", "message": "No valid video files found"}
    
    # Step 6.5: Filter for weekday videos if enabled
    video_files = filter_weekday_videos(video_files, weekday_only)
    
    if not video_files:
        print(f"\nError: No videos remaining after weekday filter")
        return {"status": "error", "message": "No weekday videos found"}
    
    # Step 6.6: Filter videos by file size
    video_files = filter_videos_by_size(video_files, min_file_size_mb)
    
    if not video_files:
        print(f"\nError: No videos remaining after file size filter")
        return {"status": "error", "message": "No videos meet minimum size requirement"}
    
    # Step 7: Match videos with toll rates
    matches = match_videos_with_toll_rates(video_files, toll_rates_df, segment_mapping, time_window_minutes)
    
    if not matches:
        print(f"\nWarning: No videos matched with toll rates")
        return {"status": "completed", "message": "No matches found", "matched_videos": 0}
    
    # Step 8: Copy matched videos to destination folder
    copy_results = copy_matched_videos(matches, destination_folder)
    
    # Step 9: Create filtered toll rates DataFrame
    filtered_toll_rates_df = create_filtered_toll_rates(matches, toll_rates_df)
    
    # Step 10: Export filtered toll rates to Excel
    try:
        excel_file = export_filtered_toll_rates(filtered_toll_rates_df, destination_folder)
    except PermissionError as e:
        print(f"Error: Permission denied when exporting filtered toll rates: {e}")
        excel_file = None
    except ImportError as e:
        print(f"Error: Missing required library: {e}")
        excel_file = None
    except Exception as e:
        print(f"Error exporting filtered toll rates: {e}")
        excel_file = None
    
    # Step 11: Generate summary report
    generate_summary_report(
        start_time=start_time,
        camera_names=camera_names,
        video_files=video_files,
        matches=matches,
        copy_results=copy_results,
        filtered_toll_rates_df=filtered_toll_rates_df,
        destination_folder=destination_folder,
        excel_file=excel_file,
        weekday_only=weekday_only
    )
    
    # Calculate unique toll rates
    unique_toll_rates = len(set(match['toll_index'] for match in matches))
    
    # Return final summary
    return {
        "status": "completed",
        "cameras_processed": len(camera_names) if camera_names else 0,
        "videos_found": len(video_files),
        "videos_matched": len(matches),
        "videos_copied": copy_results['copied_count'],
        "videos_failed": copy_results['failed_count'],
        "unique_toll_rates_matched": unique_toll_rates,
        "total_toll_rate_rows": len(filtered_toll_rates_df),
        "destination_folder": destination_folder,
        "excel_file": excel_file,
        "start_time": start_time.strftime('%Y-%m-%d %H:%M:%S'),
        "end_time": datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    }


if __name__ == "__main__":
    # Example usage - will use values from config file
    result = collect_videos_with_toll_rates()
    
    print("\n=== Video Collection Summary ===")
    print(result)

