
import os
from dotenv import load_dotenv

# Load environment variables from the backend .env file
load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
IMAGEKIT_PRIVATE_KEY = os.getenv("IMAGEKIT_PRIVATE_KEY")
IMAGEKIT_PUBLIC_KEY = os.getenv("IMAGEKIT_PUBLIC_KEY")
IMAGEKIT_URL_ENDPOINT = os.getenv("IMAGEKIT_URL_ENDPOINT")

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///./thumbnail_builder.db"
)

# Check that the OpenAI API key exists
if not OPENAI_API_KEY:
    raise ValueError(
        "OPENAI_API_KEY is missing. Please check your backend .env file."
    )
