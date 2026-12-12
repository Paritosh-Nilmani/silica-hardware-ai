"""Conversation state lives in one Streamlit session. No module-level hardware cache."""

import re
import time
from collections import deque
from threading import Lock

from . import llm
from .analysis import requested_module, summarize
from .audit import Inspector
from .parsers import redact
from .policy import UNSAFE
from .providers import LIVE

CPU, RAM, SLOTS, DISKS = (
    "get_cpu_info",
    "get_memory_summary",
    "get_memory_topology",
    "get_storage_devices",
)
BOARD, GPU, OS, BAT, CAPS = (
    "get_motherboard_info",
    "get_gpu_info",
    "get_os_info",
    "get_battery_info",
    "get_system_capabilities",
)
OVERVIEW = (CPU, RAM, DISKS, OS, SLOTS)
UPGRADE = (RAM, SLOTS, BOARD)
RULES = {
    CPU: r"cpu|cores?|processors?|threads?|architecture|chip|sockets?",
    RAM: r"ram|memory|dimm|sodimm|ddr[345]?|soldered|slots?",
    DISKS: r"ssd|hdd|disks?|drives?|storage|nvme|sata|hard drive|rotational",
    GPU: r"gpu|graphics|video card|display adapter",
    BAT: r"battery|charge|charging|power",
    BOARD: r"motherboard|mainboard|board",
    OS: r"os|operating system|linux|distro|distribution|wsl|vm|container",
    CAPS: r"tools?|capabilities|sources?",
}


class Limiter:
    def __init__(self, limit):
        self.limit = limit
        self.timestamps = deque()
        self.lock = Lock()

    def allow(self):
        with self.lock:
            now = time.monotonic()
            while self.timestamps and self.timestamps[0] <= now - 60:
                self.timestamps.popleft()
            if len(self.timestamps) >= self.limit:
                return False
            self.timestamps.append(now)
            return True


def route(question, previous):
    q = question.lower()
    selected = [
        name
        for name, pattern in RULES.items()
        if re.search(r"\b(?:" + pattern + r")\b", q)
    ]
    upgrade = re.search(
        r"\b(?:add|another|extra|additional|more|expand|upgrade\w*|upgrad\w*|replace|maximum|max|capacity|install|slots?|soldered)\b",
        q,
    )
    if not selected:
        if re.search(
            r"\b(?:overview|summary|specs|hardware|machine|computer|laptop)\b", q
        ):
            return list(OVERVIEW)
        if upgrade and (not previous or RAM in previous or SLOTS in previous):
            return list(UPGRADE)
        if upgrade or re.search(
            r"\b(?:it|that|those|them|how many|how much|what about|free|available|and|why|more|its)\b",
            q,
        ):
            return list(previous)
    if RAM in selected:
        selected += [SLOTS, BOARD] if upgrade else [SLOTS]
    return list(dict.fromkeys(selected))


class Conversation:
    def __init__(self, provider):
        self.inspector = Inspector(provider)
        self.turns = deque(maxlen=12)
        self.history = deque(maxlen=3)
        self.last = []
        self.scan(OVERVIEW)

    def scan(self, names, *, refresh=False):
        request = self.inspector.start()
        request.collect(names, refresh=refresh)
        self.last = request.events

    @property
    def environment(self):
        os = self.inspector.snapshot().get(OS)
        return os.data.environment if os and os.data else "Unconfirmed"

    @property
    def virtual(self):
        return self.environment != "Unconfirmed"

    @property
    def visibility(self):
        if self.inspector.provider.profile != LIVE:
            return ""
        if self.virtual:
            return f"{self.environment} detected. Readings may describe guest resources, not the physical laptop."
        return "Physical host unconfirmed. Guests and containers can hide or substitute hardware."

    def ask(self, question: str, planner=None):
        question = question.strip()
        request = self.inspector.start()
        engine, notice = "Deterministic", ""
        module_bytes = None
        if not question or len(question) > 500 or UNSAFE.search(question):
            request.origin = "Policy"
            request.deny()
            question = "Request withheld"
            notice = "Request blocked. I can only inspect approved hardware sources. Shell commands and sensitive identifiers are outside this policy."
            engine = "Policy"
        else:
            previous = self.history[-1] if self.history else []
            required = route(question, previous)
            if SLOTS in required:
                module_bytes = requested_module(question)
            if planner:
                request.origin = planner.name
                notice = llm.select(
                    planner, question, list(self.history), request, required=required
                )
                if request.results:
                    engine = planner.name + " tools · Local answer"
            # Supplement known questions deterministically, including missing tools,
            # so capability filtering never disguises unavailable evidence.
            request.origin = "Local rules"
            request.collect(required)
            if any(name not in request.results for name in required):
                notice = (
                    notice
                    + " The tool limit was reached. Ask about one component at a time."
                ).strip()
            if not request.results:
                notice = (
                    notice
                    + " Ask about the processor, RAM, storage, graphics, battery or operating system."
                ).strip()
            else:
                self.history.append(list(request.results))
        self.last = request.events
        answers = [
            {"tool": name, "text": summarize(e, self.virtual, module_bytes)}
            for name, e in request.results.items()
        ]
        turn = {
            "question": redact(question),
            "engine": engine,
            "notice": notice,
            "answers": answers,
            "events": [event.model_dump(mode="json") for event in self.last],
        }
        self.turns.append(turn)
        return turn

    def suggestions(self):
        if self.history:
            previous = self.history[-1]
            if RAM in previous or SLOTS in previous:
                return ["What about the GPU?", "Is my SSD NVMe?"]
            if DISKS in previous:
                return ["Can I add more RAM?", "What is my battery health?"]
            return ["How much RAM is available?", "Is my SSD NVMe?"]
        return [
            "Can I upgrade my RAM?",
            "Is my SSD NVMe?",
            "How many CPU cores do I have?",
            "What is my battery health?",
        ]
