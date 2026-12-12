"""Providers return the same typed evidence, never raw stdout or error strings."""

from typing import Protocol

from . import execution as system
from . import parsers as parse
from . import schema as s
from .policy import FILES, TOOLS

SAMPLES = ("Atlas 14", "Slate Air 13", "Fieldbook 15")
LIVE = "Local Linux"
OK = s.Status.OK
PARTIAL = s.Status.PARTIAL


class Provider(Protocol):
    profile: str

    def available(self) -> dict[str, bool]: ...
    def collect(self, name: str) -> s.Evidence: ...


def result(name, source, data=None, status=OK, note=""):
    return s.Evidence(tool=name, source=source, status=status, data=data, note=note)


def _optional(keys):
    values, failure = {}, None
    for key in keys:
        try:
            if key in ("docker", "podman", "container"):
                if system.present(key):
                    values[key] = ""
                continue
            values[key] = system.read(key)
        except system.ReadFailure as err:
            if failure is None or err.status == s.Status.DENIED:
                failure = err
    if not values and failure:
        raise failure
    return values


class Linux:
    profile = LIVE

    def __init__(self):
        if not system.native_allowed():
            raise PermissionError("Non-root Linux required")

    def available(self):
        return {
            name: not tool.sources or any(system.present(src) for src in tool.sources)
            for name, tool in TOOLS.items()
        }

    def collect(self, name):
        sources = TOOLS[name].sources
        source = ", ".join(FILES.get(k, k) for k in sources)
        try:
            if name == "get_system_capabilities":
                return result(
                    name, "Linux source checks", s.Capabilities(tools=self.available())
                )
            if name == "get_memory_summary":
                data = parse.memory(system.read("meminfo"))
                return result(
                    name,
                    source,
                    data,
                    OK if data.available_bytes is not None else PARTIAL,
                )
            if name == "get_cpu_info":
                try:
                    data = parse.cpu(system.read("lscpu"))
                    if data.model or data.logical_cpus:
                        return result(
                            name,
                            "lscpu",
                            data,
                            PARTIAL if None in data.model_dump().values() else OK,
                        )
                except (
                    system.ReadFailure,
                    ValueError,
                    KeyError,
                    TypeError,
                    AttributeError,
                ):
                    pass
                data = parse.cpu_fallback(system.read("cpuinfo"))
                return result(
                    name,
                    FILES["cpuinfo"],
                    data,
                    PARTIAL,
                    "Fallback counters cannot confirm physical cores.",
                )
            if name == "get_memory_topology":
                data = parse.topology(system.read("dmidecode"))
                full = (
                    data.reported_devices == len(data.devices)
                    and data.maximum_bytes
                    and sum(d.size_bytes or 0 for d in data.devices)
                    <= data.maximum_bytes
                    and all(
                        d.state != "Unknown" and d.mounting != "Unknown"
                        for d in data.devices
                    )
                )
                return result(name, source, data, OK if full else PARTIAL)
            if name == "get_storage_devices":
                data = parse.storage(system.read("lsblk"))
                complete = data.disks and all(
                    "Unknown" not in (d.medium, d.interface) for d in data.disks
                )
                return result(name, source, data, OK if complete else PARTIAL)
            if name == "get_gpu_info":
                data = parse.gpu(system.read("lspci"))
                return result(name, source, data, OK if data.controllers else PARTIAL)
            if name == "get_motherboard_info":
                v = _optional(sources)
                board = s.Board(
                    vendor=parse.label(v.get("vendor")),
                    model=parse.label(v.get("board")),
                )
                return result(
                    name, source, board, OK if board.model and board.vendor else PARTIAL
                )
            if name == "get_os_info":
                v = _optional(sources)
                data = parse.os_info(v)
                return result(
                    name,
                    ", ".join(FILES.get(k, k) for k in v),
                    data,
                    OK if data.distribution else PARTIAL,
                )
            if name == "get_battery_info":
                source = "/sys/class/power_supply"
                for bat in ("BAT0", "BAT1"):
                    if (
                        not system.present(bat + "/type")
                        or system.read(bat + "/type") != "Battery"
                    ):
                        continue
                    source += "/" + bat
                    v = _optional(
                        k
                        for k in sources
                        if k.startswith(bat + "/") and not k.endswith("/type")
                    )
                    data = parse.battery({k.split("/")[1]: val for k, val in v.items()})
                    return result(
                        name,
                        source,
                        data,
                        OK
                        if data.health_percent is not None
                        and data.charge_percent is not None
                        else PARTIAL,
                    )
                return result(
                    name,
                    source,
                    status=s.Status.UNSUPPORTED,
                    note="No BAT0 or BAT1 battery exposed.",
                )
        except system.ReadFailure as err:
            return result(name, source, status=err.status, note=err.note)
        except (
            ValueError,
            TypeError,
            AttributeError,
            KeyError,
            IndexError,
            OverflowError,
            RecursionError,
        ):
            return result(
                name,
                source,
                status=PARTIAL,
                note="Output was missing, invalid or ambiguous.",
            )
        raise ValueError("Unsupported tool")


class Demo:
    """Fictional laptops. Build new immutable records for each session."""

    def __init__(self, profile: str):
        if profile not in SAMPLES:
            raise ValueError("Unknown fixture")
        self.profile = profile
        air = profile == SAMPLES[1]
        limited = profile == SAMPLES[2]
        gib = 1024**3
        capacity = 8 if air or limited else 16
        ram = s.Slot(
            state="Occupied",
            size_bytes=capacity * gib,
            mounting="Onboard" if air else "Socket",
            memory_type="LPDDR4X" if air else "DDR4",
        )
        self.records = {
            "get_cpu_info": s.CPU(
                model="AMD Ryzen 5 7530U"
                if air
                else "Intel Core i5-8250U"
                if limited
                else "Intel Core i7-1260P",
                physical_cores=6 if air else 4 if limited else 12,
                logical_cpus=12 if air else 8 if limited else 16,
                architecture="x86_64",
            ),
            "get_memory_summary": s.Memory(
                usable_bytes=int((capacity - 0.45) * gib),
                available_bytes=(4 if capacity == 8 else 10) * gib,
            ),
            "get_memory_topology": s.Topology(
                maximum_bytes=(8 if air else 64) * gib,
                reported_devices=1 if air else 2,
                devices=[ram]
                if air
                else [ram, s.Slot(state="Empty", mounting="Socket")],
            ),
            "get_storage_devices": s.Storage(
                disks=[
                    s.Disk(
                        model="Sample drive",
                        size_bytes=(256 if limited else 512) * 10**9,
                        medium="SSD",
                        interface="SATA" if limited else "NVMe",
                    )
                ]
            ),
            "get_gpu_info": s.GPU(
                controllers=["AMD Radeon Graphics" if air else "Intel Iris Xe Graphics"]
            ),
            "get_motherboard_info": s.Board(
                vendor="Example", model=profile + " Mainboard"
            ),
            "get_os_info": s.OSInfo(
                distribution="Fedora Linux 42" if air else "Ubuntu 24.04 LTS",
                environment="Unconfirmed",
            ),
            "get_battery_info": s.Battery(
                charge_percent=76.0,
                health_percent=None if limited else 93.4,
                state="Discharging",
            ),
        }
        self.errors = {}
        if limited:
            self.errors = {
                "get_memory_topology": s.Status.DENIED,
                "get_gpu_info": s.Status.MISSING,
                "get_motherboard_info": s.Status.UNKNOWN,
            }

    def available(self):
        return {name: self.errors.get(name) != s.Status.MISSING for name in TOOLS}

    def collect(self, name):
        source = f"Sample · {self.profile}"
        if name in self.errors:
            return result(
                name,
                source,
                status=self.errors[name],
                note="Simulated source limitation.",
            )
        if name == "get_system_capabilities":
            return result(name, source, s.Capabilities(tools=self.available()))
        partial = name == "get_battery_info" and self.profile == SAMPLES[2]
        return result(name, source, self.records[name], PARTIAL if partial else OK)
