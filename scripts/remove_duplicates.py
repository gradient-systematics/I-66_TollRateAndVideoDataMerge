"""
Remove Duplicate Rows from Excel File

This script reads an Excel file into a pandas DataFrame, removes duplicate rows,
and saves the cleaned data back to the same file.
"""

import pandas as pd
from pathlib import Path


def remove_duplicates_from_excel(file_path):
    """
    Read an Excel file, remove duplicate rows, and save it back.
    
    Parameters:
    -----------
    file_path : str
        Path to the Excel file
    
    Returns:
    --------
    dict
        Summary of the operation including row counts
    """
    print(f"\n=== Removing Duplicates from Excel File ===")
    print(f"File: {file_path}")
    
    # Convert to Path object
    file_path = Path(file_path)
    
    # Check if file exists
    if not file_path.exists():
        print(f"Error: File not found: {file_path}")
        return {"status": "error", "message": "File not found"}
    
    # Read the Excel file
    try:
        print(f"\nReading Excel file...")
        df = pd.read_excel(file_path)
        print(f"  Successfully read file")
        print(f"  Original row count: {len(df)}")
        print(f"  Column count: {len(df.columns)}")
    except Exception as e:
        print(f"Error reading Excel file: {e}")
        return {"status": "error", "message": f"Error reading file: {e}"}
    
    # Remove duplicate rows
    print(f"\nRemoving duplicate rows...")
    rows_before = len(df)
    df_cleaned = df.drop_duplicates()
    rows_after = len(df_cleaned)
    duplicates_removed = rows_before - rows_after
    
    print(f"  Rows before: {rows_before}")
    print(f"  Rows after: {rows_after}")
    print(f"  Duplicates removed: {duplicates_removed}")
    
    # Save the cleaned DataFrame back to the file
    if duplicates_removed > 0:
        try:
            print(f"\nSaving cleaned data back to file...")
            df_cleaned.to_excel(file_path, index=False, engine='openpyxl')
            print(f"  ✓ Successfully saved cleaned data")
        except PermissionError:
            print(f"  ✗ Error: Permission denied when writing to file")
            print(f"     Make sure the file is not open in another program")
            return {"status": "error", "message": "Permission denied writing to file"}
        except Exception as e:
            print(f"  ✗ Error saving file: {e}")
            return {"status": "error", "message": f"Error saving file: {e}"}
    else:
        print(f"\nNo duplicates found - file not modified")
    
    print(f"\n=== Operation Complete ===\n")
    
    return {
        "status": "success",
        "file_path": str(file_path),
        "rows_before": rows_before,
        "rows_after": rows_after,
        "duplicates_removed": duplicates_removed
    }


if __name__ == "__main__":
    # File path to process
    file_path = r"C:\Users\aligr\Gradient Systematics, LL\AMA-I24SL3 - Documents\02-DataCollection\TollDiversion\I-66-AMA video sample\filtered_toll_rates_with_videos.xlsx"
    
    # Remove duplicates
    result = remove_duplicates_from_excel(file_path)
    
    # Print summary
    print("\n=== Summary ===")
    for key, value in result.items():
        print(f"{key}: {value}")
