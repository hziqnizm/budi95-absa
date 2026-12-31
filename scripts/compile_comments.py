"""
Compiles all TikTok comments Excel files in data/scraped into a single Excel file.
Output: tiktok_comments_compiled.xlsx
"""

import glob
import os
import pandas as pd

FOLDER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "scraped")
OUTPUT_FILE = os.path.join(FOLDER, "tiktok_comments_compiled.xlsx")


def main():
    pattern = os.path.join(FOLDER, "tiktok_comments_*.xlsx")
    files = sorted(glob.glob(pattern))

    # Exclude the output file itself in case it already exists
    files = [f for f in files if os.path.basename(f) != "tiktok_comments_compiled.xlsx"]

    if not files:
        print("No matching files found.")
        return

    print(f"Found {len(files)} file(s):")
    for f in files:
        print(f"  {os.path.basename(f)}")

    dfs = []
    for f in files:
        df = pd.read_excel(f)
        df.insert(0, "source_file", os.path.basename(f))
        dfs.append(df)
        print(f"  Loaded {os.path.basename(f)}: {len(df)} rows")

    combined = pd.concat(dfs, ignore_index=True)
    print(f"\nTotal rows (excluding headers): {len(combined)}")

    combined.to_excel(OUTPUT_FILE, index=False)
    print(f"Saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
