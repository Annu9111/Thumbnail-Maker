from fastapi import APIRouter, Depends, HTTPException, status,uploadedFile, File
import logging
import asyncio
import os
import json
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
    
class JobResponse(BaseModel):
    id: int
    prompt: str
    num_thumbnails: int
    headshot_url: str
    status: str
    thumbnails: list[ThumbnailResponse] 
    
    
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

@router.get("/jobs/{job_id}", response_model=JobResponse)
def get_job(job_id: str, session: Session = Depends(get_session)):
    job = session.get(Job, job_id)
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job with id {job_id} not found",
        )
    thumbnails = session.exec(select(Thumbnail).where(Thumbnail.job_id == job_id)).all()
    
    thumb_responses = []
    for t in thumbnails:
        variants = get_variants(t.imagekit_url) if t.imagekit_url else None
        thumb_responses.append(
            ThumbnailResponse(
                id=t.id,
                style_name=t.style_name,
                status=t.status,
                imagekit_url=t.imagekit_url,
                error_message=t.error_message,
                variants=variants,
            )
        )
    return JobResponse(
        id=job.id,
        prompt=job.prompt,
        num_thumbnails=job.num_thumbnails,
        headshot_url=job.headshot_url,
        status=job.status,
        thumbnails=thumb_responses
    )

@router.get("/jobs/{job_id}/stream")
async def stream_job_status(job_id: str):
    async def event_generator():
        from database import engine
        sent_thumbnails = set()
        
        while True:
            with Session(engine) as session:
                job = session.get(Job, job_id)
                if not job:
                    yield f"event: error\ndata:{json.dumps("error: Job not found")}"
                    return
                thumbnails = session.exec(select(Thumbnail).where(Thumbnail.job_id == job_id).all())
                
                for t in thumbnails:
                    if t.id  in sent_thumbnails:
                        continue
                    if t.status == "uploading":
                        variants = get_variants(t.imagekit_url) 
                        data = json.dumps({
                            "thumbnail_id": t.id,
                            "style_name": t.style_name,
                            "imagekit_url": t.imagekit_url,
                            "variants": variants
                        })
                        yield f"event: thumbnail_ready\ndata:{data}\n\n"
                        sent_thumbnails.add(t.id)
                    
                    elif t.status == "failed":
                        data = json.dumps({
                            "thumbnail_id": t.id,
                            "style_name": t.style_name,
                            "error_message": t.error_message
                        })
                        yield f"event: thumbnail_failed\ndata:{data}\n\n"
                        sent_thumbnails.add(t.id)
                
                all_done = all(t.status in ["completed", "failed"] for t in thumbnails)
                if all_done and len(sent_thumbnails) == len(thumbnails):
                    yield f"event: job_completed\ndata:{json.dumps({'job_id': job_id})}\n\n"
                    return
            await asyncio.sleep(1) 
                        

    
    return StreamingResponse(event_generator(), media_type="text/event-stream",header={"Cache-Control": "no-cache", "Connection": "keep-alive", "X-Accel-Buffering": "no"})


    