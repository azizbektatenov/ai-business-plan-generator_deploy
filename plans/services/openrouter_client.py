import requests
from django.conf import settings


class OpenRouterError(Exception):
    pass


class OpenRouterConfigError(OpenRouterError):
    pass


def generate_business_plan_text(prompt: str) -> tuple[str, str]:
    api_key = settings.OPENROUTER_API_KEY
    model = settings.OPENROUTER_MODEL
    timeout = settings.OPENROUTER_TIMEOUT_SECONDS

    if not api_key:
        raise OpenRouterConfigError("OpenRouter API key is missing.")

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are a professional business plan writer for startup and SME founders. "
                    "Produce complete, practical, and realistic business plans."
                ),
            },
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.4,
    }

    try:
        response = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            json=payload,
            headers=headers,
            timeout=timeout,
        )
    except requests.Timeout as exc:
        raise OpenRouterError("OpenRouter request timed out.") from exc
    except requests.RequestException as exc:
        raise OpenRouterError("OpenRouter network error.") from exc

    if response.status_code == 401:
        raise OpenRouterConfigError("OpenRouter API key is invalid.")
    if response.status_code >= 500:
        raise OpenRouterError("OpenRouter service is temporarily unavailable.")
    if not response.ok:
        raise OpenRouterError(f"OpenRouter returned status {response.status_code}.")

    try:
        data = response.json()
        text = data["choices"][0]["message"]["content"].strip()
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        raise OpenRouterError("OpenRouter returned malformed response.") from exc

    if not text:
        raise OpenRouterError("OpenRouter returned empty text.")

    return text, model
