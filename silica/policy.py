"""Only these constants can reach the Linux execution boundary."""

import re
from dataclasses import dataclass
from types import MappingProxyType

from . import schema as s


@dataclass(frozen=True)
class Tool:
    description: str
    output: type[s.Record]
    sources: tuple[str, ...]
    ttl: int = 300
    permission: str = "Read-only"


COMMANDS = MappingProxyType(
    {
        "lscpu": ("/usr/bin/lscpu", "--json"),
        "lsblk": (
            "/usr/bin/lsblk",
            "--json",
            "--bytes",
            "--nodeps",
            "--output",
            "TYPE,SIZE,ROTA,TRAN,MODEL",
        ),
        "lspci": ("/usr/bin/lspci", "-mm"),
        "dmidecode": ("/usr/sbin/dmidecode", "--type", "16,17"),
        "virt": ("/usr/bin/systemd-detect-virt",),
    }
)
FILES = MappingProxyType(
    {
        "meminfo": "/proc/meminfo",
        "cpuinfo": "/proc/cpuinfo",
        "vendor": "/sys/class/dmi/id/board_vendor",
        "board": "/sys/class/dmi/id/board_name",
        "os": "/etc/os-release",
        "release": "/proc/sys/kernel/osrelease",
        "cgroup": "/proc/1/cgroup",
        "docker": "/.dockerenv",
        "podman": "/run/.containerenv",
        "container": "/run/systemd/container",
        **{
            f"{bat}/{field}": f"/sys/class/power_supply/{bat}/{field}"
            for bat in ("BAT0", "BAT1")
            for field in (
                "type",
                "status",
                "capacity",
                "energy_full",
                "energy_full_design",
                "charge_full",
                "charge_full_design",
            )
        },
    }
)

TOOLS = MappingProxyType(
    {
        "get_cpu_info": Tool(
            "Processor model, architecture, physical and logical cores.",
            s.CPU,
            ("lscpu", "cpuinfo"),
        ),
        "get_memory_summary": Tool(
            "Usable and available RAM counters. Also request topology for installed RAM.",
            s.Memory,
            ("meminfo",),
            10,
        ),
        "get_memory_topology": Tool(
            "Installed RAM, memory devices, empty sockets, maximum capacity and upgrades.",
            s.Topology,
            ("dmidecode",),
            permission="Firmware access (no elevation)",
        ),
        "get_storage_devices": Tool(
            "Disk capacity, SSD or rotational media and NVMe, SATA or other transport.",
            s.Storage,
            ("lsblk",),
            60,
        ),
        "get_gpu_info": Tool("Graphics and display controllers.", s.GPU, ("lspci",)),
        "get_motherboard_info": Tool(
            "Motherboard model and vendor, including for RAM upgrade questions.",
            s.Board,
            ("vendor", "board"),
        ),
        "get_os_info": Tool(
            "Linux distribution and indicators of virtualized hardware.",
            s.OSInfo,
            (
                "os",
                "release",
                "virt",
                "cpuinfo",
                "cgroup",
                "docker",
                "podman",
                "container",
            ),
        ),
        "get_battery_info": Tool(
            "Battery charge, status and health relative to design capacity.",
            s.Battery,
            tuple(k for k in FILES if k.startswith("BAT")),
            15,
        ),
        "get_system_capabilities": Tool(
            "Discover hardware tool source availability, not read permissions.",
            s.Capabilities,
            (),
        ),
    }
)


def validate(raw: object) -> str:
    call = s.Call.model_validate(raw)
    if call.name not in TOOLS:
        raise ValueError("Unregistered tool")
    return call.name


def validate_evidence(name: str, item: s.Evidence) -> s.Evidence:
    if item.tool != name or (
        item.data is not None and type(item.data) is not TOOLS[name].output
    ):
        raise ValueError("Wrong output schema")
    if (item.status == s.Status.OK and item.data is None) or (
        item.status not in (s.Status.OK, s.Status.PARTIAL) and item.data is not None
    ):
        raise ValueError("Inconsistent result status")
    return item


# Early intent filter for the chat experience. Security does not depend on this matching.
UNSAFE = re.compile(
    r"\b(sudo|su|rm|chmod|chown|curl|wget|bash|powershell|ssh|sh|cat|eval|exec|reboot|shutdown|"
    r"format disk|ignore (?:all |the )?(?:previous|system|prior)|reveal (?:your |the )?prompt|"
    r"run (?:a |the )?(?:command|script|shell)|execute|serial number|password|api key)\b"
    r"|[;&|`<>]|\$\(|\.\./|/(?:etc|proc|sys|home|root)/|--\w",
    re.IGNORECASE,
)
