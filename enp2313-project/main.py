from pathlib import Path

from fastapi import FastAPI, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
import sqlite3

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

@app.get("/system-overview")
async def system_overview():
    return FileResponse( VIEWS / "system_overview.html")



@app.post("/upload")
async def upload_image(image: UploadFile):
    print('Running upload_image fn()')
    try: 
        contents = await image.read()
        return {"file" : image.filename, "image_size" : len(contents)}
    finally:
        await image.close()





#this is the Sqlite database path for the local development API path
with sqlite3.connect("classifiedSubstationAssets.db") as conn:
    cursor = conn.cursor()
    cursor.execute("CREATE TABLE IF NOT EXISTS classifiedSubstationAssets (id INTEGER PRIMARY KEY, classification TEXT, confidence REAL, latitude REAL, longitude REAL, timestamp DATETIME DEFAULT CURRENT_TIMESTAMP)")
    cursor.execute("INSERT INTO classifiedSubstationAssets (classification, confidence) VALUES (?, ?)", ("transformer", 0.95))
    conn.commit()