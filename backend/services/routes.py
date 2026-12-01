from fastapi import APIRouter, Depends, HTTPException, status,uploadedFile, File
import logging
import asyncio
import os
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlmodel import Session, select

from database import get_session
from models import Job, Thumbnail
from services.generator import process_job,STYLE_ORDER
from services.imagekit import upload_file,get_variants


logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api")

#Request response sechema

class createJobRequest(BaseModel):
    prompt: str
    headshot_url: str
    num_thumbnails: int

class createJobResponse(BaseModel):
    job_id: str

class ThumbnailResponse(BaseModel):
    id: int
    style_name: str
    status: str
    imagekit_url: str | None = None
    error_message: str | None = None
    variants: dict | None = None

@router.post("/upload_headshot")
async def upload_headshot(file: uploadedFile = File(...)):
    content = await file.read()
    url=upload_file(
        file_bytes=content,
        file_name=file.filename or "headshot.png",
        folder="headshots/",
        content_type=file.content_type or "image/png",
    )
    
    return {"url": url}

@router.post("/jobs", response_model=createJobResponse)
async def create_job(request: createJobRequest, session: Session = Depends(get_session)):
    if request.num_thumbnails < 1 or request.num_thumbnails > 3:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="num_thumbnails must be between 1 and 3",
        )

    job = Job(
        prompt=request.prompt,
        headshot_url=request.headshot_url,
        num_thumbnails=request.num_thumbnails,
        
    )
    session.add(job)
    style_names = STYLE_ORDER[:request.num_thumbnails]
    for style in style:
        thumb = Thumbnail(job_id=job.id, style_name=style)
        session.add(thumb)
    session.commit()
    
    #fire and forget the job processing
    
    asyncio.create_task(process_job(job.id))
    return createJobResponse(job_id=job.id) 