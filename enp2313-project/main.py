from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
import sqlite3
from pathlib import Path
import os

app = FastAPI()

#define the actual directory
BASE_DIR = Path(__file__).resolve().parent
VIEWS = BASE_DIR / "views"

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

#mount directory using fastapi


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

#this is the Sqlite database path for the local development API path
with sqlite3.connect("classifiedSubstationAssets.db") as conn:
    cursor = conn.cursor()
    cursor.execute("CREATE TABLE IF NOT EXISTS classifiedSubstationAssets (id INTEGER PRIMARY KEY, classification TEXT, confidence REAL, latitude REAL, longitude REAL, timestamp DATETIME DEFAULT CURRENT_TIMESTAMP)")
    cursor.execute("INSERT INTO classifiedSubstationAssets (classification, confidence) VALUES (?, ?)", ("transformer", 0.95))
    conn.commit()

@app.get("/api/example-endpoint")
async def example_endpoint():
    equipment_classification = "transformer"
    confidence = 0.95
    return {"classification" : equipment_classification, "confidence" : confidence}