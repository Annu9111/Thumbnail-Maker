
from imagekitio import ImageKit
from config import IMAGEKIT_PRIVATE_KEY, IMAGEKIT_URL_ENDPOINT


imagekit = ImageKit(
    private_key=IMAGEKIT_PRIVATE_KEY
)


def upload_file(
    file_bytes: bytes,
    file_name: str,
    folder: str,
    content_type: str = "image/png"
) -> str:
    """
    Upload a file to ImageKit and return its CDN URL.
    """

    result = imagekit.files.upload(
        file=(file_name, file_bytes, content_type),
        file_name=file_name,
        folder=folder,
        is_private_file=False,
        use_unique_file_name=True,
    )

    return result.url


def get_variants(base_url: str) -> dict:
    """
    Return three size variants using ImageKit URL transformations.
    """

    variants = {
        "small": f"{base_url}?tr=w-100,h-100,c-maintain_ratio,fo-auto",
        "medium": f"{base_url}?tr=w-500,h-500,c-maintain_ratio,fo-auto",
        "large": f"{base_url}?tr=w-1000,h-1000,c-maintain_ratio,fo-auto",
    }

    return variants
