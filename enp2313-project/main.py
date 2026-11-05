from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
import sqlite3
from contextlib import closing
from asset_sorter import (DATABASE_PATH, CLASSIFIED_DIR, save_classified_asset)

app = FastAPI()

#define the actual directory
BASE_DIR = Path(__file__).resolve().parent
VIEWS = BASE_DIR / "views"

#mounts the static path for js, css and images
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")

#test routing for the local development API path
@app.get("/")
async def root():
    return await home()


#this returns index.html 
@app.get("/home")
async def home():
    return FileResponse(VIEWS / "index.html")

@app.get("/our-team")
async def our_team():
    return FileResponse(VIEWS / "our_team.html")

@app.get("/image-classifier")
async def image_classification():
    return FileResponse(VIEWS / "image_classification.html")


@app.get("/example-endpoint")
async def example_endpoint():
    b = 4
    c = 5
    a = b + c
    return {"returned_data" : a}

#this is the Sqlite database path for the local development API path
with closing(sqlite3.connect(DATABASE_PATH, timeout=10)) as conn:
    cursor = conn.cursor()
    cursor.execute("BEGIN IMMEDIATE")
    cursor.execute("CREATE TABLE IF NOT EXISTS classifiedSubstationAssets (id INTEGER PRIMARY KEY, classification TEXT, confidence REAL, latitude REAL, longitude REAL, timestamp DATETIME DEFAULT CURRENT_TIMESTAMP, file_path TEXT)")
    cursor.execute("INSERT INTO classifiedSubstationAssets (classification, confidence, file_path) VALUES (?, ?, ?)", ("transformer", 0.95, "/path/to/transformer.jpg"))
    
    conn.commit()


def store_classified_asset(image_bytes, filename, classification, confidence, latitude=None, longitude=None):
    classification = classification.strip().lower()
    confidence = float(confidence)
    if not 0 <= confidence <= 1:
        raise ValueError("Confidence must be between 0 and 1")

    # Save the image before recording its location in the database.
    saved_path = save_classified_asset(image_bytes, filename, classification)
    try:
        file_path = saved_path.relative_to(CLASSIFIED_DIR).as_posix()
        with closing(sqlite3.connect(DATABASE_PATH, timeout=10)) as conn:
            cursor = conn.cursor()
            cursor.execute("""INSERT INTO classifiedSubstationAssets (classification, confidence, latitude, longitude, file_path) VALUES (?, ?, ?, ?, ?)""", (classification, confidence, latitude, longitude, file_path),)
            asset_id = cursor.lastrowid
            conn.commit()
    except Exception:
        # Remove this new image if its database record could not be saved.
        saved_path.unlink(missing_ok=True)
        raise
    return {"id": asset_id, "classification": classification, "confidence": confidence, "file_path": file_path}
