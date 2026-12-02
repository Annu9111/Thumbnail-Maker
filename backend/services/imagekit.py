
from imagekitio import ImageKit
from config import IMAGEKIT_PRIVATE_KEY, IMAGEKIT_URL_ENDPOINT


# Check that the required ImageKit private key exists.
if not IMAGEKIT_PRIVATE_KEY:
    raise ValueError("IMAGEKIT_PRIVATE_KEY is missing from the .env file")


# Create the ImageKit client.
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
        file=(file_bytes, file_name, content_type),
        file_name=file_name,
        folder=folder,
        is_private_file=False,
        use_unique_file_name=True,
    )

    if not result or not result.url:
        raise RuntimeError("ImageKit upload failed: No URL returned")

    return result.url


def get_variants(base_url: str) -> dict:
    """
    Return three image-size variants using ImageKit URL transformations.
    """

    separator = "&" if "?" in base_url else "?"

    variants = {
        "small": f"{base_url}{separator}tr=w-100,h-100,c-maintain_ratio,fo-auto",
        "medium": f"{base_url}{separator}tr=w-500,h-500,c-maintain_ratio,fo-auto",
        "large": f"{base_url}{separator}tr=w-1000,h-1000,c-maintain_ratio,fo-auto",
    }

    return variants
