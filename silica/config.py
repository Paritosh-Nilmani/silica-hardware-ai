import os

from .execution import native_allowed
from .llm import Gemini, Ollama


def read_config(secrets):
    def get(name, default=""):
        if name in os.environ:
            return os.environ[name]
        try:
            return secrets.get(name, default)
        except FileNotFoundError:
            return default

    local = os.environ.get("SILICA_LOCAL") == "1"
    key = get("GEMINI_API_KEY")
    engines = {"Deterministic": None}
    if key:
        engines["Gemini"] = Gemini(key, get("GEMINI_MODEL", "gemini-3.1-flash-lite"))
    if local:
        engines["Ollama"] = Ollama(get("OLLAMA_MODEL", "qwen3:4b"))
    return engines, local and native_allowed()
