# main.py
import os
import uuid
import boto3
from dotenv import load_dotenv
from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, Column, Integer, String, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker
from datetime import datetime

# Load environment variables from .env file
load_dotenv()

# --- 1. Database Setup (SQLite) ---
engine = create_engine("sqlite:///./metadata.db", connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class ImageMetadata(Base):
    __tablename__ = "images"
    id = Column(Integer, primary_key=True, index=True)
    object_key = Column(String, unique=True, index=True)
    original_name = Column(String)
    title = Column(String, index=True)
    tags = Column(String, index=True)
    description = Column(String)
    uploaded_at = Column(DateTime, default=datetime.now(datetime.astimezone.utc))

Base.metadata.create_all(bind=engine)

# --- 2. Garage (S3) Setup ---
# Read credentials from environment variables
GARAGE_ACCESS_KEY = os.getenv("GARAGE_DEFAULT_ACCESS_KEY")
GARAGE_SECRET_KEY = os.getenv("GARAGE_DEFAULT_SECRET_KEY")
BUCKET_NAME = os.getenv("GARAGE_DEFAULT_BUCKET", "images")

if not GARAGE_ACCESS_KEY or not GARAGE_SECRET_KEY:
    raise RuntimeError("Missing Garage credentials in .env file")

s3_client = boto3.client(
    "s3",
    endpoint_url="http://localhost:3900",
    aws_access_key_id=GARAGE_ACCESS_KEY,
    aws_secret_access_key=GARAGE_SECRET_KEY,
    region_name="garage"
)

# --- 3. FastAPI App ---
app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

@app.post("/upload")
async def upload_image(
    file: UploadFile = File(...),
    title: str = Form(...),
    tags: str = Form(""),
    description: str = Form("")
):
    db = SessionLocal()
    try:
        ext = file.filename.split('.')[-1]
        object_key = f"{uuid.uuid4()}.{ext}"
        
        s3_client.upload_fileobj(file.file, BUCKET_NAME, object_key, ExtraArgs={"ContentType": file.content_type})
        
        db_image = ImageMetadata(
            object_key=object_key,
            original_name=file.filename,
            title=title,
            tags=tags,
            description=description
        )
        db.add(db_image)
        db.commit()
        return {"message": "Uploaded successfully", "id": db_image.id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()

@app.get("/search")
def search_images(query: str = ""):
    db = SessionLocal()
    try:
        search_term = f"%{query}%"
        results = db.query(ImageMetadata).filter(
            (ImageMetadata.title.ilike(search_term)) | 
            (ImageMetadata.tags.ilike(search_term)) |
            (ImageMetadata.description.ilike(search_term))
        ).all()
        
        images = []
        for img in results:
            url = s3_client.generate_presigned_url(
                'get_object',
                Params={'Bucket': BUCKET_NAME, 'Key': img.object_key},
                ExpiresIn=3600
            )
            images.append({
                "id": img.id,
                "title": img.title,
                "tags": img.tags,
                "description": img.description,
                "image_url": url
            })
        return images
    finally:
        db.close()

@app.get("/", response_class=HTMLResponse)
async def serve_frontend():
    with open("index.html", "r", encoding="utf-8") as f:
        return f.read()