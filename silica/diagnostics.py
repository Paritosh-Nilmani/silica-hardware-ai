"""Safe provider outcomes. Only fixed messages can reach chat or Settings."""

from enum import StrEnum

import httpx
from pydantic import ValidationError


class Diagnostic(StrEnum):
    UNCONFIGURED = "Gemini is off. Configure GEMINI_API_KEY on the server to enable it."
    READY = "Configured. Connection has not been tested in this session."
    CONNECTED = "Connection verified. Gemini returned the expected tool call. No hardware was read."
    AUTHENTICATION = "Authentication failed. Check the configured API key."
    PERMISSION = "Permission denied. Check project, region and API access restrictions."
    MODEL = "Model unavailable. Check the model ID and its support for generateContent."
    QUOTA = "Quota or rate limit reached. Check the project limits and retry later."
    INVALID_REQUEST = (
        "Invalid request. Check the model and its support for the tool declarations."
    )
    TIMEOUT = "Provider timeout. Please try again later."
    NETWORK = "Connection failed. Check the provider endpoint and network access."
    SERVICE = "Provider service unavailable. Please try again later."
    SDK = "SDK error. Check the installed client version and configuration."
    POLICY = "Tool policy rejected the model call."
    NO_CALL = "The model returned no tool call."
    MALFORMED = "The model returned an incomplete or malformed tool call."
    BLOCKED = "The provider blocked this request."
    LOCAL_LIMIT = "Connection check temporarily limited. Please try again in a minute."


def _api_failure(code, status, details):
    # Google may return INVALID_ARGUMENT (400) for an invalid key. Read only
    # structured ErrorInfo reasons. Never reflect the message, URL or metadata.
    error = details.get("error", details) if isinstance(details, dict) else {}
    items = error.get("details") if isinstance(error, dict) else None
    reasons = [
        entry.get("reason")
        for entry in (items if isinstance(items, list) else [])
        if isinstance(entry, dict)
    ]
    if (
        code == 401
        or status == "UNAUTHENTICATED"
        or any(
            reason
            in (
                "API_KEY_INVALID",
                "API_KEY_EXPIRED",
                "API_KEY_NOT_FOUND",
                "API_KEY_REVOKED",
            )
            for reason in reasons
        )
    ):
        return Diagnostic.AUTHENTICATION
    if code == 403 or status == "PERMISSION_DENIED":
        return Diagnostic.PERMISSION
    if code in (404, 410) or status == "NOT_FOUND":
        return Diagnostic.MODEL
    if code == 429 or status == "RESOURCE_EXHAUSTED":
        return Diagnostic.QUOTA
    if code in (408, 504) or status == "DEADLINE_EXCEEDED":
        return Diagnostic.TIMEOUT
    if status in ("INVALID_ARGUMENT", "FAILED_PRECONDITION") or (
        type(code) is int and 400 <= code < 500
    ):
        return Diagnostic.INVALID_REQUEST
    if status in ("UNAVAILABLE", "INTERNAL") or (
        type(code) is int and 500 <= code < 600
    ):
        return Diagnostic.SERVICE
    return Diagnostic.SDK


def provider_failure(exc: Exception) -> Diagnostic:
    if isinstance(exc, ValidationError) and exc.title == "GenerateContentResponse":
        # The SDK rejected the response before a tool call reached local policy.
        return Diagnostic.MALFORMED
    if isinstance(exc, (TimeoutError, httpx.TimeoutException)):
        return Diagnostic.TIMEOUT
    if isinstance(exc, httpx.HTTPStatusError):
        return _api_failure(exc.response.status_code, None, None)
    if isinstance(exc, (ConnectionError, httpx.TransportError)):
        return Diagnostic.NETWORK
    try:
        from google.genai.errors import APIError
    except ImportError:
        return Diagnostic.SDK
    if isinstance(exc, APIError):
        return _api_failure(exc.code, exc.status, exc.details)
    return Diagnostic.SDK
