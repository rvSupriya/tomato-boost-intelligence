import time
import random

import requests

from app.config import (
    GEMINI_API_KEY,
    GEMINI_MODEL,
    GEMINI_API_BASE_URL,
    GEMINI_TIMEOUT_SECONDS
)


# Retry configuration

MAX_ATTEMPTS = 3

RETRYABLE_STATUS_CODES = {
    429,
    500,
    502,
    503,
    504
}

RETRY_BASE_DELAY = 1.0

TOTAL_REQUEST_BUDGET = 65.0


class GeminiError(RuntimeError):

    pass


def post_with_retry(url, headers, payload):

    deadline = time.monotonic() + TOTAL_REQUEST_BUDGET

    for attempt in range(MAX_ATTEMPTS):

        remaining = deadline - time.monotonic()

        if remaining <= 0:

            raise GeminiError(
                "Gemini request time budget exceeded."
            )

        timeout = min(
            GEMINI_TIMEOUT_SECONDS,
            remaining
        )

        try:

            response = requests.post(
                url,
                headers=headers,
                json=payload,
                timeout=timeout
            )

        except requests.exceptions.Timeout:

            if attempt == MAX_ATTEMPTS - 1:

                raise GeminiError(
                    "Gemini request timed out."
                ) from None

        except requests.exceptions.ConnectionError:

            if attempt == MAX_ATTEMPTS - 1:

                raise GeminiError(
                    "Unable to connect to Gemini API."
                ) from None

        except requests.exceptions.RequestException:

            raise GeminiError(
                "Gemini request failed."
            ) from None

        else:

            if response.status_code not in RETRYABLE_STATUS_CODES:

                return response

            if attempt == MAX_ATTEMPTS - 1:

                return response

        delay = (
            RETRY_BASE_DELAY * (2 ** attempt)
            + random.uniform(0, 0.25)
        )

        if time.monotonic() + delay >= deadline:

            raise GeminiError(
                "Gemini request time budget exceeded."
            )

        time.sleep(delay)

    raise GeminiError(
        "Gemini request failed after retries."
    )


def generate_text(
    prompt,
    system_instruction=None,
    json_mode=False
):

    # Validate API configuration.

    if not GEMINI_API_KEY:

        raise GeminiError(
            "Gemini API key is not configured."
        )

    if not isinstance(prompt, str) or not prompt.strip():

        raise GeminiError(
            "Prompt cannot be empty."
        )

    # Construct Gemini API endpoint.

    url = (
        f"{GEMINI_API_BASE_URL}/models/"
        f"{GEMINI_MODEL}:generateContent"
    )

    headers = {
        "x-goog-api-key": GEMINI_API_KEY,
        "Content-Type": "application/json"
    }

    # Generation settings.

    generation_config = {
        "temperature": 0.1,
        "maxOutputTokens": 2048
    }

    if json_mode:

        generation_config["responseMimeType"] = (
            "application/json"
        )

    # Build request payload.

    payload = {
        "contents": [
            {
                "role": "user",
                "parts": [
                    {
                        "text": prompt
                    }
                ]
            }
        ],
        "generationConfig": generation_config
    }

    if system_instruction:

        payload["systemInstruction"] = {
            "parts": [
                {
                    "text": system_instruction
                }
            ]
        }

    # Send request with bounded retries.

    response = post_with_retry(
        url,
        headers,
        payload
    )

    # Handle unsuccessful HTTP responses.

    if response.status_code == 429:

        raise GeminiError(
            "Gemini API quota or rate limit exceeded."
        )

    if response.status_code == 401:

        raise GeminiError(
            "Gemini API authentication failed."
        )

    if response.status_code == 403:

        raise GeminiError(
            "Gemini API permission denied."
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

    # Parse Gemini response.

    try:

        data = response.json()

        candidates = data.get("candidates", [])

        if not candidates:

            raise GeminiError(
                "Gemini returned no response candidates."
            )

        candidate = candidates[0]

        finish_reason = candidate.get(
            "finishReason"
        )

        if finish_reason != "STOP":

            raise GeminiError(
                "Gemini response was incomplete or blocked."
            )

        content = candidate.get("content", {})

        parts = content.get("parts", [])

        text_parts = [
            part["text"]
            for part in parts
            if isinstance(part, dict)
            and isinstance(part.get("text"), str)
            and not part.get("thought", False)
        ]

        result = "\n".join(text_parts).strip()

        if not result:

            raise GeminiError(
                "Gemini returned an empty response."
            )

        return result

    except (
        ValueError,
        TypeError,
        KeyError,
        AttributeError,
        IndexError
    ):

        raise GeminiError(
            "Unable to parse Gemini response."
        ) from None
