
import asyncio
import json
import logging

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
    UploadFile,
    File,
)
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlmodel import Session, select

from database import engine, get_session
from models import Job, Thumbnail
from services.generator import process_job, STYLE_ORDER
from services.imagekit import upload_file, get_variants


logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api")


# ==========================================
# 1. REQUEST AND RESPONSE SCHEMAS
# ==========================================

class CreateJobRequest(BaseModel):
    prompt: str
    headshot_url: str
    num_thumbnails: int


class CreateJobResponse(BaseModel):
    job_id: str


class ThumbnailResponse(BaseModel):
    id: str
    style_name: str
    status: str
    imagekit_url: str | None = None
    error_message: str | None = None
    variants: dict | None = None


class JobResponse(BaseModel):
    id: str
    prompt: str
    num_thumbnails: int
    headshot_url: str
    status: str
    thumbnails: list[ThumbnailResponse]


# ==========================================
# 2. UPLOAD HEADSHOT
# ==========================================

@router.post("/upload_headshot")
async def upload_headshot(file: UploadFile = File(...)):

    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please upload a valid image file.",
        )

    content = await file.read()

    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )

    try:
        url = upload_file(
            file_bytes=content,
            file_name=file.filename or "headshot.png",
            folder="headshots/",
            content_type=file.content_type,
        )

        return {"url": url}

    except Exception as e:
        logger.exception("Headshot upload failed")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to upload headshot.",
        ) from e

    finally:
        await file.close()


# ==========================================
# 3. CREATE THUMBNAIL GENERATION JOB
# ==========================================

@router.post(
    "/jobs",
    response_model=CreateJobResponse,
)
async def create_job(
    request: CreateJobRequest,
    session: Session = Depends(get_session),
):

    # Validate thumbnail quantity
    if request.num_thumbnails < 1 or request.num_thumbnails > 3:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="num_thumbnails must be between 1 and 3.",
        )

    # Create a new job
    job = Job(
        prompt=request.prompt,
        headshot_url=request.headshot_url,
        num_thumbnails=request.num_thumbnails,
        status="pending",
    )

    session.add(job)

    # Select thumbnail styles
    style_names = STYLE_ORDER[:request.num_thumbnails]

    # Create thumbnail records
    for style in style_names:

        thumb = Thumbnail(
            job_id=job.id,
            style_name=style,
            status="pending",
        )

        session.add(thumb)

    # Save everything in database
    session.commit()

    session.refresh(job)

    logger.info(f"Created thumbnail job: {job.id}")

    # Start background processing
    asyncio.create_task(process_job(job.id))

    return CreateJobResponse(
        job_id=job.id
    )


# ==========================================
# 4. GET JOB DETAILS
# ==========================================

@router.get(
    "/jobs/{job_id}",
    response_model=JobResponse,
)
def get_job(
    job_id: str,
    session: Session = Depends(get_session),
):

    # Find job
    job = session.get(Job, job_id)

    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job with id {job_id} not found.",
        )

    # Find all thumbnails belonging to this job
    thumbnails = session.exec(
        select(Thumbnail).where(
            Thumbnail.job_id == job_id
        )
    ).all()

    thumb_responses = []

    for t in thumbnails:

        variants = (
            get_variants(t.imagekit_url)
            if t.imagekit_url
            else None
        )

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
        thumbnails=thumb_responses,
    )


# ==========================================
# 5. STREAM JOB STATUS USING SSE
# ==========================================

@router.get("/jobs/{job_id}/stream")
async def stream_job_status(job_id: str):

    async def event_generator():

        sent_thumbnails = set()

        while True:

            with Session(engine) as session:

                # Check whether job exists
                job = session.get(Job, job_id)

                if not job:

                    data = json.dumps({
                        "error": "Job not found",
                    })

                    yield f"event: error\ndata: {data}\n\n"
                    return

                # Get all thumbnails for this job
                thumbnails = session.exec(
                    select(Thumbnail).where(
                        Thumbnail.job_id == job_id
                    )
                ).all()

                # Check each thumbnail
                for t in thumbnails:

                    if t.id in sent_thumbnails:
                        continue

                    # Thumbnail successfully generated
                    if t.status == "completed":

                        variants = get_variants(
                            t.imagekit_url
                        ) if t.imagekit_url else None

                        data = json.dumps({
                            "thumbnail_id": t.id,
                            "style_name": t.style_name,
                            "imagekit_url": t.imagekit_url,
                            "variants": variants,
                        })

                        yield (
                            f"event: thumbnail_ready\n"
                            f"data: {data}\n\n"
                        )

                        sent_thumbnails.add(t.id)

                    # Thumbnail generation failed
                    elif t.status == "failed":

                        data = json.dumps({
                            "thumbnail_id": t.id,
                            "style_name": t.style_name,
                            "error_message": t.error_message,
                        })

                        yield (
                            f"event: thumbnail_failed\n"
                            f"data: {data}\n\n"
                        )

                        sent_thumbnails.add(t.id)

                # Check whether all thumbnails are finished
                all_done = all(
                    t.status in ["completed", "failed"]
                    for t in thumbnails
                )

                # Finish job when every thumbnail is processed
                if (
                    all_done
                    and len(sent_thumbnails) == len(thumbnails)
                ):

                    data = json.dumps({
                        "job_id": job_id,
                    })

                    yield (
                        f"event: job_completed\n"
                        f"data: {data}\n\n"
                    )

                    logger.info(
                        f"Job {job_id} completed."
                    )

                    return

            # Wait one second before checking again
            await asyncio.sleep(1)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
