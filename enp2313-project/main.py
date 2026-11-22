from pathlib import Path

from base64 import b64encode
from fastapi import FastAPI, UploadFile, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from contextlib import closing
from datetime import UTC, datetime
from zoneinfo import ZoneInfo
import sqlite3
import os
import struct

#model image uploads & run imports:
from aim import classify_image
from io import BytesIO
from PIL import ExifTags, Image, ImageOps, UnidentifiedImageError
from pillow_heif import register_heif_opener
from fastapi.concurrency import run_in_threadpool

register_heif_opener()
app = FastAPI()

#define the actual directory
#image classification directories are defined in aim.py
BASE_DIR = Path(__file__).resolve().parent
VIEWS = BASE_DIR / "views"
DATABASE_PATH = BASE_DIR / "classifiedSubstationAssets.db"

#define the timezone
AIM_TIMEZONE = ZoneInfo(os.getenv("AIM_TIMEZONE", "Australia/Brisbane"))

def set_local_time(sqlite_timestamp):
    utc_time = datetime.fromisoformat(sqlite_timestamp).replace(tzinfo=UTC)
    return utc_time.astimezone(AIM_TIMEZONE)

#image classification confidence minimum acceptance threshold for saving to the database
MIN_SAVE_CONFIDENCE = 0.80

######defining all image directories
#define the base image directory
IMAGE_DIR = BASE_DIR / "classification_images"

#define the transformer image directory
TRANSFORMER_IMAGE_DIR = BASE_DIR / "classification_images" / "transformers"

#define the capacitor bank image directory
CAPACITOR_IMAGE_DIR = BASE_DIR / "classification_images" / "capacitor_banks"

#define the switchgear image directory
SWITCHGEAR_IMAGE_DIR = BASE_DIR / "classification_images" / "switchgear"

#define the circuit breaker image directory
CIRCUIT_BREAKER_IMAGE_DIR = BASE_DIR / "classification_images" / "circuit_breaker"

#define the regulator image directory
REGULATOR_IMAGE_DIR = BASE_DIR / "classification_images" / "regulator"

#define each classification to existing directories and map them to the model's class names
CLASS_FOLDERS = {"capacitor banks": CAPACITOR_IMAGE_DIR, "circuit breakers": CIRCUIT_BREAKER_IMAGE_DIR, "regulator": REGULATOR_IMAGE_DIR, "switchgear": SWITCHGEAR_IMAGE_DIR, "transformer": TRANSFORMER_IMAGE_DIR}

#define the function to get the asset folder based on classification
def get_asset_folder(classification):
    classification = classification.strip().lower()
    if classification not in CLASS_FOLDERS:
        raise ValueError(f"Unknown asset classification: {classification}")
    return CLASS_FOLDERS[classification]

def save_classified_asset(image_bytes, filename, classification, confidence, latitude=None, longitude=None):
    if not image_bytes or not filename:
        raise ValueError("An image and filename are required")
    
    extension = Path(filename).suffix.lower()

    if extension not in {".jpg", ".jpeg", ".png", ".webp"}:
        raise ValueError("Unsupported image extension")

    classification = classification.strip().lower()

    #confidence set to float and check if it is between 0 and 1
    confidence = float(confidence)
    if not 0 <= confidence <= 1:
        raise ValueError("Confidence must be between 0 and 1")

    #keeps the models best prediction and records unclassified images to an unclassified folder
    prediction = classification
    folder = get_asset_folder(prediction)

    #this will record the image as unclassified and use the review folder if it falls below 80% confidence threshold
    if confidence < MIN_SAVE_CONFIDENCE:
        classification = "unclassified"
        folder = IMAGE_DIR / "unclassified"
        folder.mkdir(parents=True, exist_ok=True)

    asset_name = classification.replace(" ", "")
    created_path = None
    try:
        with closing(sqlite3.connect(DATABASE_PATH, timeout=10)) as conn:
            cursor = conn.cursor()
            cursor.execute("BEGIN IMMEDIATE")

            #insert the image details and obtain its database ID
            cursor.execute("INSERT INTO classifiedSubstationAssets (classification, confidence, prediction, latitude, longitude) VALUES (?, ?, ?, ?, ?) RETURNING id, timestamp", (classification, confidence, prediction, latitude, longitude))
            asset_id, saved_utc = cursor.fetchone()
            upload_date = set_local_time(saved_utc).date().isoformat()

            #use the database ID in the image filename
            saved_filename = (f"{asset_name}asset{asset_id}({upload_date}){extension}")
            saved_path = folder / saved_filename

            #save without overwriting an existing file
            with saved_path.open("xb") as image_file:
                created_path = saved_path
                image_file.write(image_bytes)

            #add the saved path to the same database record
            file_path = saved_path.relative_to(IMAGE_DIR).as_posix()

            cursor.execute("UPDATE classifiedSubstationAssets SET file_path = ? WHERE id = ?", (file_path, asset_id))
            conn.commit()

    except Exception:
        #remove only a file created during this attempt
        if created_path is not None: created_path.unlink(missing_ok=True)
        raise
    return {"saved": True, "id": asset_id, "classification": classification, "prediction": prediction, "confidence": confidence, "file_path": file_path}

#mounts the static path for js, css and images
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")

###define directories with OS
#check if the directory exists, if not create it
if not os.path.exists(IMAGE_DIR):
    IMAGE_DIR.mkdir(parents=True, exist_ok=True)

if not os.path.exists(TRANSFORMER_IMAGE_DIR):
    TRANSFORMER_IMAGE_DIR.mkdir(parents=True, exist_ok=True)

if not os.path.exists(CAPACITOR_IMAGE_DIR):
    CAPACITOR_IMAGE_DIR.mkdir(parents=True, exist_ok=True)

if not os.path.exists(SWITCHGEAR_IMAGE_DIR):
    SWITCHGEAR_IMAGE_DIR.mkdir(parents=True, exist_ok=True)

if not os.path.exists(CIRCUIT_BREAKER_IMAGE_DIR):
    CIRCUIT_BREAKER_IMAGE_DIR.mkdir(parents=True, exist_ok=True)

if not os.path.exists(REGULATOR_IMAGE_DIR):
    REGULATOR_IMAGE_DIR.mkdir(parents=True, exist_ok=True)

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

@app.get("/system-overview")
async def system_overview():
    return FileResponse( VIEWS / "system_overview.html")

def gps_degrees(parts, ref, positive, negative, limit):
    #camera GPS coordinates are stored as degrees, minutes and seconds.
    if isinstance(ref, bytes):
        ref = ref.decode("ascii")

    degrees, minutes, seconds = map(float, parts)

    if ref not in (positive, negative):
        raise ValueError("Unknown GPS direction")
    if not (degrees >= 0 and 0 <= minutes < 60 and 0 <= seconds < 60):
        raise ValueError("Invalid GPS coordinate")

    value = degrees + minutes / 60 + seconds / 3600
    if not 0 <= value <= limit:
        raise ValueError("GPS coordinate out of range")

    return -value if ref == negative else value

def read_gps(source):
    #read the GPS tags embedded in the original photo
    tags = ExifTags.GPS
    try:
        gps = source.getexif().get_ifd(ExifTags.IFD.GPSInfo)

        latitude = gps_degrees(gps[tags.GPSLatitude], gps[tags.GPSLatitudeRef], "N", "S", 90)
        longitude = gps_degrees(gps[tags.GPSLongitude], gps[tags.GPSLongitudeRef], "E", "W", 180)
        return latitude, longitude

    except (KeyError, IndexError, TypeError, ValueError, ArithmeticError, OSError, SyntaxError, struct.error):
        #Note: a photo can still be classified if its GPS data is missing or unreadable
        return None, None
    
#this function prepares the uploaded image for storage, converting HEIF and AVIF images to JPEG
def prepare_upload(contents):
    #uses the detected image format to choose the storage extension
    storage_names = {"JPEG": "upload.jpg", "PNG": "upload.png", "WEBP": "upload.webp"}
    with Image.open(BytesIO(contents)) as source:
        image_format = source.format
        if image_format not in storage_names and image_format not in {"HEIF", "AVIF"}:
            raise HTTPException(status_code=415, detail="Use a JPEG, PNG, WebP, HEIC/HEIF or AVIF photo.")

        #read the pixels now so decoding errors happen before classification
        source.load()
        latitude, longitude = read_gps(source)

        if image_format in storage_names:
            return contents, storage_names[image_format], latitude, longitude

        #this converts upload HEIF and AVIF photos into an orientation corrected RGB jpg
        rgb = ImageOps.exif_transpose(source).convert("RGB")
        with BytesIO() as output:
            rgb.save(output, format="JPEG")
            return output.getvalue(), "upload.jpg", latitude, longitude

#this is the API endpoint for uploading, classifying and saving the images database records
@app.post("/upload")
async def upload_image(image: UploadFile, heif_preview: bool = False):
    print('Running upload_image fn()')
    try:
        contents = await image.read()
        if not contents:
            raise HTTPException(status_code=400, detail="The uploaded file is empty")

        #check the upload and convert HEIC or AVIF to JPEG
        try:
            prepared_bytes, storage_name, latitude, longitude = await run_in_threadpool(prepare_upload, contents)
        except (OSError, ValueError, SyntaxError, EOFError, Image.DecompressionBombError) as error:
            raise HTTPException(status_code=400, detail="This image could not be opened. It may be damaged or unreadable.") from error
        
        #send the prepared image to the model
        result = await run_in_threadpool(classify_image, prepared_bytes)

        #save the same image the model used, with the correct file extension
        saved_asset = await run_in_threadpool(save_classified_asset, prepared_bytes, storage_name, result["classification"], result["confidence"], latitude, longitude)

        if heif_preview and storage_name == "upload.jpg":
            encoded = b64encode(prepared_bytes).decode("ascii")
            saved_asset["preview_url"] = f"data:image/jpeg;base64,{encoded}"

        #receive the details in the webpage after saving to SQlite database has completed
        return {"file": image.filename, "image_size": len(contents), **saved_asset}

    except UnidentifiedImageError:
        raise HTTPException(status_code=400, detail="The uploaded file could not be recognised as an image")
    finally:
        await image.close()

#this is for the asset database summary page pulls from sqlite database and returns the html page
@app.get("/asset-database")
async def asset_database():
    return FileResponse(VIEWS / "asset_database.html")



#this is the Sqlite database path for the local development API path
with closing(sqlite3.connect(DATABASE_PATH, timeout=10)) as conn:
    cursor = conn.cursor()
    cursor.execute("CREATE TABLE IF NOT EXISTS classifiedSubstationAssets (id INTEGER PRIMARY KEY AUTOINCREMENT, classification TEXT, prediction TEXT, confidence REAL, latitude REAL, longitude REAL, timestamp DATETIME DEFAULT CURRENT_TIMESTAMP, file_path TEXT)")
    conn.commit()

#this is an example API endpoint for testing the database table connection
@app.get("/api/example-endpoint")
async def example_endpoint():
    equipment_classification = "transformer"
    confidence = 0.95
    return {"classification" : equipment_classification, "confidence" : confidence}

#return saved asset records for the websites database page
@app.get("/api/assets")
def get_assets(page: int = Query(1, ge=1), page_size: int = Query(25, ge=1, le=100)):
    offset = (page - 1) * page_size

    with closing(sqlite3.connect(DATABASE_PATH, timeout=10)) as conn:
        #allow database columns to be accessed by their names
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        #count all saved records to calculate the number of pages
        cursor.execute("SELECT COUNT(*) AS total FROM classifiedSubstationAssets")
        total = cursor.fetchone()["total"]

        #Read all saved assets, with the newest records first
        cursor.execute("SELECT id, classification, prediction,confidence, latitude, longitude, timestamp, file_path FROM classifiedSubstationAssets ORDER BY id DESC LIMIT ? OFFSET ?", (page_size, offset))
        assets = cursor.fetchall()
    #this will return the records and pagination information and sets time stamp to location.
        items = []
    for asset in assets:
        item = dict(asset)
        item["saved_local"] = None
        if item["timestamp"]:
            item["saved_local"] = set_local_time(item["timestamp"]).strftime("%d/%m/%Y %H:%M:%S %Z")
        items.append(item)
    return {"items": items, "total": total, "page": page, "page_size": page_size, "total_pages": (total + page_size - 1) // page_size}

