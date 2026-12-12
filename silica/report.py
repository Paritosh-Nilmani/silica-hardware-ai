"""Last observation per tool, including observation times and unknown fields."""

from .policy import TOOLS
from .providers import LIVE


def report(chat):
    profile = chat.inspector.provider.profile
    return {
        "profile": profile,
        "sample": profile != LIVE,
        "visibility": chat.visibility,
        "observations": {
            name: {
                **item.model_dump(mode="json"),
                "permission": TOOLS[name].permission,
                "observed_at": chat.inspector.observed_at[name],
            }
            for name, item in chat.inspector.snapshot().items()
        },
        "not_inspected": [name for name in TOOLS if name not in chat.inspector.cache],
    }
