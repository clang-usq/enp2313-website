# How-to's + reference links:
## Directories, pathing and file handling
## Links: https://docs.python.org/3/library/pathlib.html
## https://docs.python.org/3/library/datetime.html
## https://docs.python.org/3/library/sqlite3.html

## Mapping for the classified assets from the uploaded image to a specified folder
## Link: https://docs.python.org/3/tutorial/datastructures.html#dictionaries

# Folder-sorting workflow reference:
## https://github.com/georgescutelnicu/Image-Sorting-with-Classification/blob/main/sorter.py

# Additional references:
## 1.    Chawdhari, M. (2025, February 10). Implementation of Folder and Image Upload System with Database Integration. DEV Community.
## Link: https://dev.to/mayankchawdhari/implementation-of-folder-and-image-upload-system-with-database-integration-542n

from pathlib import Path
from contextlib import closing
import sqlite3

#define the actual directory
BASE_DIR = Path(__file__).resolve().parent
# Storage folder for the classified assets
CLASSIFIED_DIR = BASE_DIR / "classified-asset-storage"
# Database save file produced by SQLite3
DATABASE_PATH = BASE_DIR / "classifiedSubstationAssets.db"

# Map each model classification to its destination folder.
# The left side is what the model classifies the assert as, and the right side is the folder name where the asset will be stored.
# Note: the model classification names must match the keys in this dictionary for the asset to be sorted correctly.
CLASS_FOLDERS = {"transformer": "transformer","switchgear": "switchgear","regulator": "regulator","circuit breaker": "circuit_breaker","capacitor bank": "capacitor_bank",}

def get_asset_folder(classification):
    # lowercase and remove spacing from the asset classification to so it matches the names in the CLASS_FOLDERS.
    classification = classification.strip().lower()

    # If the classification output is not within the databases classification list
    # this will raise an error to prevent the asset from being stored.
    if classification not in CLASS_FOLDERS:
        raise ValueError(f"Unknown asset classification: {classification}")

    folder = CLASSIFIED_DIR / CLASS_FOLDERS[classification]
    folder.mkdir(parents=True, exist_ok=True)

    return folder

def get_next_asset_number(asset_class):
    with closing(sqlite3.connect(DATABASE_PATH, timeout=10)) as conn:
        # Allocate one number at a time, including simultaneous uploads.
        conn.execute("BEGIN IMMEDIATE")
        conn.execute("CREATE TABLE IF NOT EXISTS asset_counters", "(asset_class TEXT PRIMARY KEY, last_number INTEGER NOT NULL)")
        # Create a counter only if this class does not already have one.

        conn.execute("INSERT OR IGNORE INTO asset_counters VALUES (?, 0)", (asset_class))
        conn.execute("UPDATE asset_counters SET last_number = last_number + 1 ", "WHERE asset_class = ?", (asset_class))
        number = conn.execute("SELECT last_number FROM asset_counters WHERE asset_class = ?", (asset_class)).fetchone()[0]
        conn.commit()
        return number
    
def save_classified_asset(image_bytes, filename, classification):
    if not image_bytes or not filename: raise ValueError("An image and filename are required")
    extension = Path(filename).suffix.lower()

    if extension not in {".jpg", ".jpeg", ".png", ".webp"}: raise ValueError("Unsupported image extension")

    folder = get_asset_folder(classification)
    asset_name = folder.name.replace("_", "")

    # Date on the computer running the website.
    upload_date = datetime.now().strftime("%Y-%m-%d")

    while True:
        number = get_next_asset_number(folder.name)
        saved_path = folder / (f"{asset_name}asset{number}({upload_date}){extension}")
        try: image_file = saved_path.open("xb")
        except FileExistsError: continue
        try:
            with image_file: image_file.write(image_bytes)
        except Exception:
            saved_path.unlink(missing_ok=True)
            raise
    return saved_path