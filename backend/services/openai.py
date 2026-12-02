
import base64
from openai import AsyncOpenAI
from config import OPENAI_API_KEY


# Initialize the asynchronous OpenAI client
if not OPENAI_API_KEY:
    raise ValueError(
        "OPENAI_API_KEY is missing. Check your backend .env file."
    )

client = AsyncOpenAI(api_key=OPENAI_API_KEY)


async def generate_thumbnail(
    prompt: str,
    style_prompt: str,
    headshot_url: str
) -> bytes:
    """
    Generate a YouTube thumbnail using the OpenAI Responses API.
    Uses the uploaded headshot as a reference image.
    Returns the generated image as PNG bytes.
    """

    full_prompt = (
        f"{style_prompt}\n\n"
        f"User Request: {prompt}\n\n"
        "IMPORTANT: Use the person in the provided reference headshot. "
        "Preserve their recognizable facial appearance and likeness. "
        "Make their face prominent in the thumbnail. "
        "Create a professional, eye-catching YouTube thumbnail."
    )

    response = await client.responses.create(
        model="gpt-5.5",
        input=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "input_image",
                        "image_url": headshot_url
                    },
                    {
                        "type": "input_text",
                        "text": full_prompt
                    }
                ]
            }
        ],
        tools=[
            {
                "type": "image_generation",
                "model": "gpt-image-2",
                "size": "1536x864",
                "quality": "high",
                "output_format": "png",
                "action": "edit"
            }
        ],
        tool_choice={
            "type": "image_generation"
        }
    )

    # Find the generated image in the response
    for item in response.output:
        if item.type == "image_generation_call" and item.result:
            return base64.b64decode(item.result)

    raise RuntimeError(
        "OpenAI did not return a generated image."
    )
