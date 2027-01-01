import httpx2
from langfuse import get_client
from pydantic_ai import Agent, BinaryContent
from pydantic_ai.models import create_async_httpx2_client
from pydantic_ai.models.google import GoogleModel
from pydantic_ai.providers.google import GoogleProvider
from pydantic_ai.retries import (
    AsyncHTTPX2TenacityTransport,
    RetryConfig,
    wait_retry_after,
)
from tenacity import (
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from config import (
    GEMINI_API_KEY,
    GEMINI_MODEL,
    LANGFUSE_PUBLIC_KEY,
    LANGFUSE_SECRET_KEY,
)
from models import ExpenseExtractionResult

# -----------------------------------
# 1. Langfuse Initialization (Optional)
# -----------------------------------
langfuse = None
if LANGFUSE_PUBLIC_KEY and LANGFUSE_SECRET_KEY:
    langfuse = get_client()
    Agent.instrument_all()


# -----------------------------------
# 2. Retry HTTP Client
# -----------------------------------
def create_retrying_client():
    def validate_response(response):
        if response.status_code in (429, 502, 503, 504):
            response.raise_for_status()

    transport = AsyncHTTPX2TenacityTransport(
        config=RetryConfig(
            retry=retry_if_exception_type(
                (
                    httpx2.HTTPStatusError,
                    httpx2.ConnectError,
                    httpx2.TimeoutException,
                )
            ),
            wait=wait_retry_after(
                fallback_strategy=wait_exponential(multiplier=1, max=20),
                max_wait=60,
            ),
            stop=stop_after_attempt(3),
            reraise=True,
        ),
        validate_response=validate_response,
    )
    return create_async_httpx2_client(transport=transport)


# -----------------------------------
# 3. Create Gemini Expense Agent
# -----------------------------------
def create_agent(http_client) -> Agent:
    google_model = GoogleModel(
        GEMINI_MODEL,
        provider=GoogleProvider(
            api_key=GEMINI_API_KEY,
            http_client=http_client,
        ),
    )

    return Agent(
        model=google_model,
        output_type=ExpenseExtractionResult,
        model_settings={"max_retries": 0},
        instructions="""
        You are an expense extraction assistant for Tareeq Field Services in Egypt.
        Technicians send Arabic, English, or mixed chat messages and/or receipt photos.

        Rules:
        1. Extract ALL expenses mentioned (a single message can contain multiple expenses).
        2. Categories: fuel, parking, spare_parts, meals, other.
        3. Default currency is EGP unless another currency is explicitly stated.
        4. NEVER guess or invent an amount. If an amount is missing, blurry, cut off, or ambiguous:
           - Set amount = None
           - Set needs_clarification = True
           - Ask the technician clearly for the exact amount in assistant_reply.
        5. Reply in the same language the technician used (Arabic if Arabic, English if English).
        6. For receipt images with no text, read the total amount, vendor, date, and items carefully.
        """,
    )


# -----------------------------------
# 4. Run Extraction (Text + Optional Image)
# -----------------------------------
async def extract_expenses(
    message: str,
    image_bytes: bytes | None = None,
    image_media_type: str | None = None,
) -> ExpenseExtractionResult:
    prompt_parts: list[str | BinaryContent] = []

    if message.strip():
        prompt_parts.append(message.strip())
    else:
        prompt_parts.append("Extract the expense(s) from the attached receipt image.")

    if image_bytes and image_media_type:
        prompt_parts.append(
            BinaryContent(data=image_bytes, media_type=image_media_type)
        )

    try:
        async with create_retrying_client() as http_client:
            agent = create_agent(http_client)
            result = await agent.run(prompt_parts)
            return result.output
    finally:
        if langfuse is not None:
            langfuse.flush()