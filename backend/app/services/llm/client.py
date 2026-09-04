"""Google Gemini LLM client.

Provides a singleton async Gemini client using the google-genai SDK.
Falls back gracefully to mock mode when GEMINI_API_KEY is not set,
so CI and tests always pass without requiring a live API key.
"""

from google import genai
from google.genai import types

from app.config import settings

# Singleton: created once on import
_client: genai.Client | None = None

def get_gemini_client() -> genai.Client | None:
    """Return the singleton Gemini client, or None if no key is configured."""
    global _client
    if _client is None and settings.gemini_api_key:
        _client = genai.Client(api_key=settings.gemini_api_key)
    return _client


async def generate_text(system_prompt: str, user_prompt: str) -> str:
    """Send a generation request to Gemini Flash.

    Falls back to a clearly-labelled mock response when no API key is set,
    ensuring the pipeline always returns a structurally valid string.

    Args:
        system_prompt: The instruction context grounding the response.
        user_prompt: The case-specific data payload.

    Returns:
        The generated text from Gemini, or a mock placeholder.
    """
    client = get_gemini_client()

    if client is None:
        # Mock mode — no API key configured
        return (
            "[MOCK RESPONSE — set GEMINI_API_KEY in .env to enable live LLM]\n\n"
            "Based on the provided case data, the system has flagged several "
            "anomalies. The rule engine detected violations that are consistent "
            "with income under-reporting. All figures above are sourced directly "
            "from the normalized financial records."
        )

    try:
        response = await client.aio.models.generate_content(
            model=settings.gemini_model,
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
                temperature=0.2,   # Low temp for factual, deterministic output
                max_output_tokens=1024,
            ),
        )
        return response.text
    except Exception:
        return (
            "[MOCK RESPONSE — Gemini unavailable, using deterministic fallback]\n\n"
            "The configured LLM provider could not be reached. BankLens will use "
            "the deterministic statement metrics, risk flags, and source-linked "
            "evidence so the review workflow remains available offline."
        )
