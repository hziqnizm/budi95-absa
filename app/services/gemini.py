"""Client for the Gemini API, used for the written reports."""

from flask import current_app
from google import genai

TIMEOUT_MS = 120_000


class GeminiUnavailable(RuntimeError):
    """No report could be written. The message is shown to the officer."""


def write_report(prompt):
    api_key = current_app.config["GEMINI_API_KEY"]
    if not api_key:
        raise GeminiUnavailable("AI reports are switched off. Set GEMINI_API_KEY in the .env file.")
    try:
        client = genai.Client(api_key=api_key, http_options={"timeout": TIMEOUT_MS})
        response = client.models.generate_content(
            model=current_app.config["GEMINI_MODEL"], contents=prompt
        )
        if not response.text:
            raise ValueError("Gemini returned an empty report")
        return remove_markdown(response.text)
    except Exception as error:
        current_app.logger.exception("Gemini request failed")
        raise GeminiUnavailable("Gemini is currently unavailable. Please try again later.") from error


def remove_markdown(text):
    for mark, replacement in (("**", ""), ("* ", " "), ("*", ""), ("## ", ""), ("# ", ""), ("> ", "")):
        text = text.replace(mark, replacement)
    return text.strip()
