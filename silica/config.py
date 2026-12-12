import os

from .execution import native_allowed
from .llm import Gemini, Ollama


def read_config(secrets):
    def get(name, default=""):
        if name in os.environ:
            return os.environ[name]
        try:
            value = secrets.get(name, default)
            return value if isinstance(value, str) else default
        except FileNotFoundError:
            return default

    local = os.environ.get("SILICA_LOCAL") == "1"
    key = get("GEMINI_API_KEY").strip()
    engines = {"Deterministic": None}
    if key:
        model = get("GEMINI_MODEL").strip() or "gemini-3.1-flash-lite"
        engines["Gemini"] = Gemini(key, model)
    if local:
        engines["Ollama"] = Ollama(get("OLLAMA_MODEL", "qwen3:4b"))
    return engines, local and native_allowed()
