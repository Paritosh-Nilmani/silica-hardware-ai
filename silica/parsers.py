"""Extract only the fields used for answers. Raw output never leaves the provider."""

import json
import re
import shlex
from decimal import Decimal

from . import schema as s

_PRIVATE = re.compile(
    r"(?i)\b(?:serial(?: number)?|s/n|uuid|hostname|username|machine[-_ ]?id|mac(?: address)?|"
    r"password|token|api[_ -]?key)\s*[:=]?\s*\S+|(?:[\da-f]{2}[:-]){5}[\da-f]{2}|"
    r"[\da-f]{8}-(?:[\da-f]{4}-){3}[\da-f]{12}|(?:/|[A-Za-z]:\\)\S+|"
    r"[\w.+-]+@[\w.-]+|\b(?:\d{1,3}\.){3}\d{1,3}\b|\b[\w-]{25,}\b"
)


def redact(text: str) -> str:
    return _PRIVATE.sub("[redacted]", text)


def label(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    text = " ".join(value.split())
    if text.lower() in (
        "",
        "unknown",
        "not specified",
        "none",
        "default string",
        "to be filled by o.e.m.",
        "n/a",
    ):
        return None
    if (
        len(text) > 160
        or _PRIVATE.search(text.replace("GNU/Linux", "GNU Linux"))
        or re.search(r"[<>\x00-\x1f\x7f\u202a-\u202e\u2066-\u2069]", text)
    ):
        return None
    return text[:160]


def size(value: str, *, firmware=False) -> int:
    """SI by default. SMBIOS decoders conventionally print binary MB/GB."""
    match = re.fullmatch(
        r"(\d+(?:\.\d+)?)\s*([KMGTPE]i?B|B|bytes?)", value.strip(), re.IGNORECASE
    )
    if not match:
        raise ValueError("Invalid size")
    number, unit = match.groups()
    power = "BKMGTPE".index(unit[0].upper())
    base = 1024 if firmware or "i" in unit.lower() else 1000
    n = Decimal(number) * base**power
    if int(n) != n or not 0 < n < 2**63:
        raise ValueError("Invalid size")
    return int(n)


def cpu(raw: str) -> s.CPU:
    rows = json.loads(raw)["lscpu"]
    fields = {
        row["field"].rstrip(":"): str(row["data"]).strip()
        for row in rows
        if row.get("data") is not None
    }
    logical = int(fields["CPU(s)"]) if fields.get("CPU(s)", "").isdigit() else None
    sockets, cores = fields.get("Socket(s)", ""), fields.get("Core(s) per socket", "")
    physical = (
        int(sockets) * int(cores) if sockets.isdigit() and cores.isdigit() else None
    )
    if physical and logical and physical > logical:
        physical = None
    return s.CPU(
        model=label(fields.get("Model name")),
        architecture=label(fields.get("Architecture")),
        physical_cores=physical or None,
        logical_cpus=logical,
    )


def cpu_fallback(raw: str) -> s.CPU:
    model = re.search(
        r"^(?:model name|Hardware|Processor)\s*:\s*(.*)$", raw, re.MULTILINE
    )
    ids = set(re.findall(r"^processor\s*:\s*(\d+)$", raw, re.MULTILINE))
    return s.CPU(
        model=label(model[1]) if model else None, logical_cpus=len(ids) or None
    )


def memory(raw: str) -> s.Memory:
    # Linux documents these kB counters as multiples of 1024 bytes.
    fields = {
        k: int(v) * 1024
        for k, v in re.findall(
            r"^(MemTotal|MemAvailable):[ \t]+(\d+)[ \t]+kB$", raw, re.MULTILINE
        )
    }
    return s.Memory(
        usable_bytes=fields["MemTotal"], available_bytes=fields.get("MemAvailable")
    )


def topology(raw: str) -> s.Topology:
    arrays, devices = {}, []
    for block in re.split(r"(?m)^Handle ", raw)[1:]:
        lines = block.splitlines()
        header = re.match(r"(0x[\da-fA-F]+), DMI type (16|17),", lines[0])
        if not header or len(lines) < 2:
            continue
        fields = {
            k.strip(): v.strip()
            for line in lines[2:]
            if ":" in line
            for k, v in [line.split(":", 1)]
        }
        if (
            header[2] == "16"
            and lines[1].strip() == "Physical Memory Array"
            and fields.get("Use") == "System Memory"
        ):
            arrays[header[1]] = fields
        elif header[2] == "17" and lines[1].strip() == "Memory Device":
            devices.append(fields)
    if len(arrays) != 1:
        raise ValueError("Missing or ambiguous system memory array")
    handle, array = next(iter(arrays.items()))
    count = array.get("Number Of Devices", "")
    limit = array.get("Maximum Capacity", "")
    slots = []
    for device in devices:
        if device.get("Array Handle") != handle:
            continue
        capacity = device.get("Size", "")
        n = (
            size(capacity, firmware=True)
            if re.fullmatch(r"\d+ [KMGT]B", capacity)
            else None
        )
        state = (
            "Occupied"
            if n
            else "Empty"
            if capacity == "No Module Installed"
            else "Unknown"
        )
        form = device.get("Form Factor", "").upper()
        mounting = (
            "Socket"
            if form in {"SODIMM", "DIMM", "SO-DIMM"}
            else "Onboard"
            if form == "ROW OF CHIPS"
            else "Unknown"
        )
        slots.append(
            s.Slot(
                state=state,
                size_bytes=n,
                mounting=mounting,
                memory_type=label(device.get("Type")),
            )
        )
    return s.Topology(
        maximum_bytes=size(limit, firmware=True)
        if re.fullmatch(r"\d+ [KMGT]B", limit)
        else None,
        reported_devices=int(count) if count.isdigit() and int(count) else None,
        devices=slots,
    )


def storage(raw: str) -> s.Storage:
    disks = []
    for item in json.loads(raw)["blockdevices"]:
        if item.get("type") != "disk":
            continue
        interface = {
            "nvme": "NVMe",
            "sata": "SATA",
            "usb": "USB",
            "sas": "SAS",
            "mmc": "MMC",
            "virtio": "VirtIO",
        }.get(str(item.get("tran")).strip().lower(), "Unknown")
        rota = str(item.get("rota")).lower()
        medium = "Unknown"
        if rota in ("true", "1"):
            medium = "Rotational"
        elif rota in ("false", "0"):
            medium = "SSD" if interface in ("NVMe", "SATA", "SAS") else "Non-rotational"
        disks.append(
            s.Disk(
                model=label(item.get("model")),
                size_bytes=int(str(item["size"])),
                medium=medium,
                interface=interface,
            )
        )
    return s.Storage(disks=disks)


def gpu(raw: str) -> s.GPU:
    cards = []
    for line in raw.splitlines():
        cols = shlex.split(line)
        if len(cols) >= 4 and cols[1].lower().startswith(
            ("vga compatible controller", "3d controller", "display controller")
        ):
            name = label(" ".join(cols[2:4]))
            if name:
                cards.append(name)
    return s.GPU(controllers=cards)


def os_info(values: dict[str, str]) -> s.OSInfo:
    distro = re.search(r"^PRETTY_NAME=(.+)$", values.get("os", ""), re.MULTILINE)
    virt = values.get("virt", "").lower()
    if "microsoft" in values.get("release", "").lower() or virt == "wsl":
        env = "WSL"
    elif (
        any(k in values for k in ("docker", "podman", "container"))
        or re.search("docker|lxc|kubepods|containerd", values.get("cgroup", ""))
        or virt
        in {
            "docker",
            "podman",
            "lxc",
            "lxc-libvirt",
            "systemd-nspawn",
            "openvz",
            "other-container",
        }
    ):
        env = "Container"
    elif virt not in ("", "none") or "hypervisor" in values.get("cpuinfo", ""):
        env = "Virtual machine"
    else:
        env = "Unconfirmed"
    return s.OSInfo(
        distribution=label(distro[1].strip("\"'")) if distro else None, environment=env
    )


def battery(values: dict[str, str]) -> s.Battery:
    health = None
    for family in ("energy", "charge"):
        full, design = (
            values.get(f"{family}_full{suffix}", "") for suffix in ("", "_design")
        )
        if full.isdigit() and design.isdigit() and int(design) > 0:
            health = round(100 * int(full) / int(design), 1)
            break
    charge = values.get("capacity", "")
    return s.Battery(
        health_percent=health,
        charge_percent=float(charge) if charge.isdigit() else None,
        state=values.get("status") or "Unknown",
    )
