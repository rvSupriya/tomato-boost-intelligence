import requests

from app.config import (
    GEMINI_API_KEY,
    GEMINI_MODEL,
    GEMINI_TIMEOUT_SECONDS,
    GEMINI_API_BASE_URL
)


class GeminiError(RuntimeError):
    pass


def generate_text(
    prompt,
    system_instruction=None,
    json_mode=False
):

    if not GEMINI_API_KEY:

        raise GeminiError(
            "Gemini API key is not configured."
        )

    if not isinstance(prompt, str) or not prompt.strip():

        raise GeminiError(
            "Prompt cannot be empty."
        )

    url = (
        f"{GEMINI_API_BASE_URL}/models/"
        f"{GEMINI_MODEL}:generateContent"
    )

    headers = {
        "x-goog-api-key": GEMINI_API_KEY,
        "Content-Type": "application/json"
    }

    payload = {
        "contents": [
            {
                "role": "user",
                "parts": [
                    {"text": prompt}
                ]
            }
        ],
        "generationConfig": {
            "temperature": 0.1,
            "maxOutputTokens": 2048
        }
    }

    # Enable structured JSON responses when requested.
    if json_mode:

        payload["generationConfig"][
            "responseMimeType"
        ] = "application/json"

    if system_instruction:

        payload["systemInstruction"] = {
            "parts": [
                {"text": system_instruction}
            ]
        }

    try:

        response = requests.post(
            url,
            headers=headers,
            json=payload,
            timeout=GEMINI_TIMEOUT_SECONDS
        )

    except requests.Timeout:

        raise GeminiError(
            "Gemini request timed out."
        ) from None

    except requests.RequestException:

        raise GeminiError(
            "Unable to connect to Gemini API."
        ) from None

    if response.status_code == 429:

        raise GeminiError(
            "Gemini API quota or rate limit exceeded."
        )

    if response.status_code in (401, 403):

        raise GeminiError(
            "Gemini authentication or permission error."
        )

    if response.status_code == 404:

        raise GeminiError(
            "Configured Gemini model is unavailable."
        )

    if not response.ok:

        raise GeminiError(
            f"Gemini API returned HTTP "
            f"{response.status_code}."
        )

    try:

        result = response.json()

        candidates = result.get("candidates", [])

        if not candidates:

            raise GeminiError(
                "Gemini returned no response candidates."
            )

        candidate = candidates[0]

        if candidate.get("finishReason") != "STOP":

            raise GeminiError(
                "Gemini response was incomplete or blocked."
            )

        parts = candidate.get(
            "content", {}
        ).get("parts", [])

        text = "\n".join(
            part["text"]
            for part in parts
            if isinstance(part.get("text"), str)
            and not part.get("thought", False)
        ).strip()

        if not text:

            raise GeminiError(
                "Gemini returned an empty response."
            )

        return text

    except (ValueError, TypeError, KeyError):

        raise GeminiError(
            "Unable to parse Gemini response."
        ) from None
