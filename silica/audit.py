"""Per-session, per-profile history and per-request execution budget."""

import time
from collections import deque
from datetime import UTC, datetime

from .policy import TOOLS, validate, validate_evidence
from .providers import Provider
from .schema import Event, Evidence, Status

MAX_CALLS = 5


class Inspector:
    def __init__(self, provider: Provider):
        self.provider = provider
        self.cache: dict[str, tuple[float, Evidence]] = {}
        self.audit: deque[Event] = deque(maxlen=100)
        self.sequence = 0
        self.observed_at: dict[str, str] = {}

    def start(self):
        return Request(self)

    def snapshot(self):
        return {key: item for key, (_, item) in self.cache.items()}


class Request:
    def __init__(self, inspector: Inspector):
        self.inspector = inspector
        self.events: list[Event] = []
        self.results: dict[str, Evidence] = {}
        self.attempts = 0
        self.origin = "Workspace"

    def _event(self, start, **fields):
        self.inspector.sequence += 1
        event = Event(
            sequence=self.inspector.sequence,
            selected_by=self.origin,
            at=datetime.now(UTC).isoformat(timespec="seconds"),
            duration_ms=(time.perf_counter() - start) * 1000,
            **fields,
        )
        self.events.append(event)
        self.inspector.audit.append(event)

    def deny(self, reason="Outside the read-only hardware policy"):
        self._event(time.perf_counter(), decision="Denied", reason=reason)

    def invoke(self, raw, *, offered=None, refresh=False):
        start = time.perf_counter()
        self.attempts += 1
        if self.attempts > MAX_CALLS:
            self.deny("Request budget exceeded")
            return None
        try:
            name = validate(raw)
        except (ValueError, TypeError):
            self.deny("Invalid tool name or arguments")
            return None
        if offered is not None and name not in offered:
            self.deny("Tool was not offered")
            return None
        if name in self.results:
            self.deny("Duplicate call suppressed")
            return None
        previous = self.inspector.cache.get(name)
        cached = bool(
            previous
            and not refresh
            and time.monotonic() - previous[0] < TOOLS[name].ttl
        )
        if cached:
            item = previous[1]
        else:
            try:
                item = validate_evidence(name, self.inspector.provider.collect(name))
            except (ValueError, TypeError, OSError, AttributeError):
                item = Evidence(
                    tool=name,
                    source="Validation",
                    status=Status.PARTIAL,
                    note="Invalid provider result.",
                )
            self.inspector.cache[name] = (time.monotonic(), item)
            self.inspector.observed_at[name] = datetime.now(UTC).isoformat(
                timespec="seconds"
            )
        self.results[name] = item
        self._event(start, decision="Allowed", evidence=item, cached=cached)
        return item

    def collect(self, names, **kwargs):
        for name in names:
            if self.attempts >= MAX_CALLS:
                break
            if name not in self.results:
                self.invoke({"name": name, "arguments": {}}, **kwargs)
