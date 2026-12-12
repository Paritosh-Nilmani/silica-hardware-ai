"""UI state. Client events are requests, never authoritative configuration."""

from .analysis import snapshot_values, summarize
from .chat import BAT, BOARD, DISKS, GPU, OVERVIEW, UPGRADE, Conversation, Limiter
from .diagnostics import Diagnostic
from .providers import LIVE, SAMPLES, Demo, Linux
from .report import report

PAGES = (
    "Hardware Assistant",
    "System Overview",
    "Memory & Upgrades",
    "Storage & Devices",
    "Security Audit",
    "Settings & Privacy",
)
PANELS = {PAGES[1]: OVERVIEW, PAGES[2]: UPGRADE, PAGES[3]: (DISKS, GPU, BAT, BOARD)}
PROCESS_LIMIT = Limiter(120)
PROBE_LIMIT = Limiter(3)


class Workspace:
    def __init__(self, engines, native):
        self.engines = engines
        self.engine = "Gemini" if "Gemini" in engines else "Deterministic"
        self.profiles = [*SAMPLES, *([LIVE] if native else [])]
        self.page = PAGES[0]
        self.notice = ""
        self.revision = 0
        self.limit = Limiter(24)
        self.probe_limit = Limiter(1)
        self.connection = (
            Diagnostic.READY if "Gemini" in engines else Diagnostic.UNCONFIGURED
        )
        self.reset(LIVE if native else SAMPLES[0])

    def reset(self, profile):
        self.chat = Conversation(Linux() if profile == LIVE else Demo(profile))
        self.page = PAGES[0]

    def act(self, action):
        # Streamlit can skip rendering identical payloads. Acknowledge even a
        # repeated navigation or rate-limit response to release pending controls.
        self.revision += 1
        self.notice = ""
        if not isinstance(action, dict) or not isinstance(action.get("value"), str):
            self.notice = "Invalid action."
            return
        kind, value = action.get("kind"), action["value"]
        if not self.limit.allow() or not PROCESS_LIMIT.allow():
            self.notice = "Request limit reached. Please try again in a minute."
            return
        if kind == "page" and value in PAGES:
            self.page = value
            if value in PANELS:
                self.chat.scan(PANELS[value])
            elif value == PAGES[0] and not self.chat.turns:
                self.chat.scan(OVERVIEW)
        elif kind == "profile" and value in self.profiles:
            self.reset(value)
        elif kind == "engine" and value in self.engines:
            self.engine = value
        elif (
            kind == "probe"
            and value == ""
            and self.page == PAGES[5]
            and self.engine == "Gemini"
            and "Gemini" in self.engines
        ):
            if self.probe_limit.allow() and PROBE_LIMIT.allow():
                self.connection = self.engines["Gemini"].check_connection()
            else:
                self.connection = Diagnostic.LOCAL_LIMIT
        elif kind == "ask":
            self.page = PAGES[0]
            self.chat.ask(value, self.engines[self.engine])
        elif kind == "refresh":
            self.chat.scan(PANELS.get(self.page, OVERVIEW), refresh=True)
            self.notice = (
                "Snapshot refreshed. Previous answers retain their original evidence."
            )
        elif kind == "clear":
            self.reset(self.chat.inspector.provider.profile)
        else:
            request = self.chat.inspector.start()
            request.deny("Action outside workspace policy")
            self.chat.last = request.events
            self.notice = "Action not allowed in this environment."

    def view(self):
        snapshot = self.chat.inspector.snapshot()
        virtual = self.chat.virtual
        available = self.chat.inspector.provider.available()
        return {
            "revision": self.revision,
            "pages": PAGES,
            "page": self.page,
            "profiles": self.profiles,
            "engines": list(self.engines),
            "engine": self.engine,
            "gemini": {
                "model": self.engines["Gemini"].display_model
                if "Gemini" in self.engines
                else None,
                "state": self.connection.name,
                "message": self.connection.value,
            },
            "notice": self.notice,
            "report": report(self.chat),
            "summary": snapshot_values(snapshot, virtual),
            "panel": [
                {"tool": name, "text": summarize(snapshot[name], virtual)}
                for name in PANELS.get(self.page, ())
            ],
            "available": available,
            "suggestions": self.chat.suggestions(),
            "turns": list(self.chat.turns),
            "events": self.chat.turns[-1]["events"]
            if self.page == PAGES[0] and self.chat.turns
            else [event.model_dump(mode="json") for event in self.chat.last],
            "audit": [
                event.model_dump(mode="json")
                for event in reversed(self.chat.inspector.audit)
            ],
        }
