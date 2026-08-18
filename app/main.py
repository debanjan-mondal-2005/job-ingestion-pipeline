from fastapi import FastAPI, Depends, BackgroundTasks
from sqlalchemy.orm import Session

from app.config import settings
from app.database.connection import engine, Base, get_db, SessionLocal
from app.database.models import JobListing
from app.services.ingestion import ingest_jobs
from pydantic import BaseModel
from datetime import datetime

# Initialize DB tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
)

class JobResponse(BaseModel):
    id: int
    title: str
    company: str
    location: str | None
    url: str
    source: str
    published_at: datetime | None

    class Config:
        from_attributes = True

def run_ingestion_background():
    db = SessionLocal()
    try:
        ingest_jobs(db)
    finally:
        db.close()

@app.get("/")
def read_root():
    return {"message": f"Welcome to the {settings.app_name} API"}

@app.post("/api/ingest")
def trigger_ingestion(background_tasks: BackgroundTasks):
    """
    Triggers the ingestion pipeline asynchronously in background.
    """
    background_tasks.add_task(run_ingestion_background)
    return {"message": "Ingestion job has been triggered in the background."}

@app.get("/api/jobs", response_model=list[JobResponse])
def get_jobs(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """
    Retrieve ingested jobs from the database.
    """
    jobs = db.query(JobListing).order_by(JobListing.id.desc()).offset(skip).limit(limit).all()
    return jobs
