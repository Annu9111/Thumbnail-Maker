
import asyncio
import logging

from sqlmodel import Session, select

from database import engine
from models import Job, Thumbnail
from services.openai import generate_thumbnail
from services.imagekit import upload_file


logger = logging.getLogger(__name__)


# ==========================================
# 1. THUMBNAIL STYLES
# ==========================================

STYLES = {
    "bold_dramatic": (
        "Create a bold, dramatic YouTube thumbnail with high contrast, "
        "cinematic lighting, dark moody background, and powerful composition. "
        "The person's face should be prominent with a dramatic expression."
    ),

    "clean_minimal": (
        "Create a clean, minimal YouTube thumbnail with bright lighting, "
        "white/light background, modern professional aesthetic, plenty of "
        "whitespace, and sharp clean composition. The person should look "
        "approachable and professional."
    ),

    "vibrant_energetic": (
        "Create a vibrant, energetic YouTube thumbnail with colorful "
        "gradients, dynamic angles, eye-catching pop-art style colors, "
        "and energetic composition. The person should have an excited "
        "or engaging expression."
    ),
}


STYLE_ORDER = [
    "bold_dramatic",
    "clean_minimal",
    "vibrant_energetic",
]


# ==========================================
# 2. GENERATE A SINGLE THUMBNAIL
# ==========================================

async def generate_single_thumbnail(
    thumbnail_id: str,
    prompt: str,
    headshot_url: str,
):

    # Get thumbnail information
    with Session(engine) as session:

        thumb = session.get(Thumbnail, thumbnail_id)

        if thumb is None:
            logger.error(
                f"Thumbnail {thumbnail_id} not found."
            )
            return

        thumb.status = "generating"
        style_name = thumb.style_name
        job_id = thumb.job_id

        session.add(thumb)
        session.commit()

    try:

        # Get the style prompt
        style_prompt = STYLES[style_name]

        # Generate image using OpenAI
        image_bytes = await generate_thumbnail(
            prompt,
            style_prompt,
            headshot_url,
        )

        # Upload generated image to ImageKit
        url = await asyncio.to_thread(
            upload_file,
            file_bytes=image_bytes,
            file_name=f"{thumbnail_id}.png",
            folder=f"thumbnails/{job_id}/",
        )

        # Update thumbnail in database
        with Session(engine) as session:

            thumb = session.get(Thumbnail, thumbnail_id)

            if thumb is None:
                raise RuntimeError(
                    f"Thumbnail {thumbnail_id} disappeared from database."
                )

            thumb.imagekit_url = url
            thumb.status = "completed"
            thumb.error_message = None

            session.add(thumb)
            session.commit()

        logger.info(
            f"Thumbnail {thumbnail_id} generated and uploaded successfully."
        )

    except Exception as e:

        logger.exception(
            f"Error generating thumbnail {thumbnail_id}"
        )

        # Mark thumbnail as failed
        with Session(engine) as session:

            thumb = session.get(Thumbnail, thumbnail_id)

            if thumb is not None:

                thumb.status = "failed"
                thumb.error_message = str(e)[:500]

                session.add(thumb)
                session.commit()


# ==========================================
# 3. PROCESS COMPLETE JOB
# ==========================================

async def process_job(job_id: str):

    try:

        # Retrieve job information
        with Session(engine) as session:

            job = session.get(Job, job_id)

            if job is None:
                logger.error(
                    f"Job {job_id} not found."
                )
                return

            job.status = "processing"

            prompt = job.prompt
            headshot_url = job.headshot_url

            session.add(job)
            session.commit()

            # Retrieve all thumbnails belonging to this job
            thumbnails = session.exec(
                select(Thumbnail).where(
                    Thumbnail.job_id == job_id
                )
            ).all()

            thumbnail_ids = [
                thumbnail.id for thumbnail in thumbnails
            ]

        # Handle jobs without thumbnails
        if not thumbnail_ids:

            with Session(engine) as session:

                job = session.get(Job, job_id)

                if job is not None:
                    job.status = "failed"
                    session.add(job)
                    session.commit()

            logger.error(
                f"Job {job_id} has no thumbnails."
            )
            return

        # Generate all thumbnails concurrently
        tasks = [
            generate_single_thumbnail(
                thumbnail_id,
                prompt,
                headshot_url,
            )
            for thumbnail_id in thumbnail_ids
        ]

        await asyncio.gather(*tasks)

        # Check final thumbnail statuses
        with Session(engine) as session:

            thumbnails = session.exec(
                select(Thumbnail).where(
                    Thumbnail.job_id == job_id
                )
            ).all()

            all_failed = all(
                thumbnail.status == "failed"
                for thumbnail in thumbnails
            )

            job = session.get(Job, job_id)

            if job is not None:

                job.status = (
                    "failed" if all_failed else "completed"
                )

                session.add(job)
                session.commit()

        logger.info(
            f"Job {job_id} processing finished."
        )

    except Exception as e:

        logger.exception(
            f"Error processing job {job_id}"
        )

        # Mark job as failed if processing crashes
        with Session(engine) as session:

            job = session.get(Job, job_id)

            if job is not None:
                job.status = "failed"
                session.add(job)
                session.commit()
