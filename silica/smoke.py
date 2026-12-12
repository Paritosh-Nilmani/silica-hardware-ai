"""Status-only Linux integration diagnostic. Does not print hardware values."""

from .audit import Inspector
from .policy import TOOLS
from .providers import Linux
from .schema import Status


def main():
    inspector = Inspector(Linux())
    for name in TOOLS:
        request = inspector.start()
        request.collect([name])
        result = request.results[name]
        print(name, result.status.value, f"{request.events[-1].duration_ms:.3f} ms")
    if inspector.snapshot()["get_memory_summary"].status != Status.OK:
        raise SystemExit("Could not obtain Linux memory counters")


if __name__ == "__main__":
    main()
