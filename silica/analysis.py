"""All quantities and recommendations are derived here, including in LLM mode."""

import re

from . import schema as s


def gib(value):
    if value is None:
        return "Unknown"
    return f"{value / 2**30:.2f}".rstrip("0").rstrip(".") + " GiB"


def gb(value):
    return f"{value / 10**9:.2f}".rstrip("0").rstrip(".") + " GB"


def installed(t: s.Topology | None):
    if (
        not t
        or not t.devices
        or t.reported_devices != len(t.devices)
        or any(d.state == "Unknown" for d in t.devices)
    ):
        return None
    total = sum(d.size_bytes or 0 for d in t.devices)
    return (
        total if total and (not t.maximum_bytes or total <= t.maximum_bytes) else None
    )


def requested_module(question: str) -> int | None:
    """Parse one additive RAM module, never a target total or a replacement."""
    q = question.lower()
    if re.search(
        r"\b(?:replace\w*|swap\w*|total|instead|ssd|disk|storage|vram|gpu)\b", q
    ):
        return None
    if len(re.findall(r"\d+\s*gi?b\b", q)) != 1 or re.search(
        r"\b(?:modules|sticks|dimms)\b|[×x*]\s*\d", q
    ):
        return None
    match = re.search(
        r"\b(?:add(?:ing)?|install(?:ing)?|another|extra|additional)\s+"
        r"(?:(?:a|an|one|another|extra|additional|single)\s+){0,2}"
        r"([1-9]\d{0,3})\s*gi?b\b",
        q,
    )
    return int(match[1]) * 2**30 if match else None


def upgrade(t: s.Topology | None, virtual=False, module_bytes=None):
    if virtual:
        return "Guest hardware cannot confirm physical sockets or upgrade capacity. Inspect the laptop directly."
    if not t:
        return "I can’t confirm installed RAM, free sockets or the upgrade limit. Check the service manual for the exact board revision."
    total = installed(t)
    parts = []
    if total:
        count = sum(d.state == "Occupied" for d in t.devices)
        parts.append(
            f"{gib(total)} installed across {count} memory {'device' if count == 1 else 'devices'}."
        )
    else:
        parts.append(
            "Device records are incomplete or inconsistent. Installed RAM is unconfirmed."
        )
    sockets = [d for d in t.devices if d.mounting == "Socket"]
    free = sum(d.state == "Empty" for d in sockets)
    if total and all(d.mounting != "Unknown" for d in t.devices):
        parts.append(
            f"{free} of {len(sockets)} reported sockets free."
            if sockets
            else "No memory sockets reported."
        )
        if not sockets:
            parts.append(
                "Firmware describes onboard memory. A module upgrade appears unlikely."
            )
        elif not free:
            parts.append("An upgrade may require replacing a module.")
        elif module_bytes:
            proposed = total + module_bytes
            parts.insert(
                0,
                f"Using binary RAM sizes, the proposed configuration is {gib(total)} + {gib(module_bytes)} = {gib(proposed)}.",
            )
            if t.maximum_bytes and proposed > t.maximum_bytes:
                parts.append(
                    "That configuration exceeds the reported firmware maximum."
                )
            else:
                parts.append(
                    "One additional module could fit if the socket and board support it."
                )
        else:
            parts.append("A module may fit the empty socket.")
    else:
        parts.append("Free socket count is unconfirmed.")
    if t.maximum_bytes:
        parts.append(f"Firmware maximum is {gib(t.maximum_bytes)}.")
        if total and sockets:
            parts.append(
                f"The current installation leaves {gib(t.maximum_bytes - total)} of theoretical capacity."
            )
    else:
        parts.append("Firmware maximum is unknown.")
    parts.append(
        "Compatibility is unverified. Check the service manual for supported module type, density and per-socket limits."
    )
    return " ".join(parts)


def disk_line(d):
    media = d.medium if d.medium != "Unknown" else "unknown media"
    transport = d.interface if d.interface != "Unknown" else "unconfirmed interface"
    return f"{gb(d.size_bytes)} {transport} {media}"


def summarize(e: s.Evidence, virtual=False, module_bytes=None):
    data = e.data
    if not data:
        if e.tool == "get_memory_topology":
            return f"{e.status.value}. " + upgrade(None, virtual)
        return f"{e.status.value}. " + (
            e.note or "This source did not provide a reliable reading."
        )
    match data:
        case s.CPU():
            if virtual:
                return (
                    f"{data.model or 'Model unknown'} · {data.architecture or 'architecture unknown'}. "
                    f"Guest reports {data.logical_cpus or 'unknown'} logical CPUs. Host physical core count is unverified."
                )
            return (
                f"{data.model or 'Model unknown'} · {data.architecture or 'architecture unknown'}. "
                f"{data.physical_cores or 'Unknown'} physical cores and {data.logical_cpus or 'unknown'} logical CPUs reported."
            )
        case s.Memory():
            return f"Linux reports {gib(data.usable_bytes)} usable RAM. Currently available for apps: {gib(data.available_bytes)}. These counters don’t measure installed modules."
        case s.Topology():
            return upgrade(data, virtual, module_bytes)
        case s.Storage():
            lines = [
                disk_line(d) + (f" ({d.model})" if d.model else "") for d in data.disks
            ]
            if not lines:
                return "No disks were reported. I can’t confirm a drive type."
            detail = "Transport identifies the interface."
            if any(d.interface == "Unknown" for d in data.disks):
                detail = "Missing transport data prevents confirming NVMe or SATA for unclassified disks."
            return (
                ". ".join(lines)
                + ". "
                + detail
                + " Check the service manual for spare bays and compatible drives."
            )
        case s.GPU():
            return (
                " · ".join(data.controllers)
                or "No graphics controllers visible. Physical GPU presence is unconfirmed."
            )
        case s.Board():
            return (
                " ".join(v for v in (data.vendor, data.model) if v)
                or "Board identity unknown."
            )
        case s.OSInfo():
            return f"{data.distribution or 'Distribution unknown'}. Hardware environment: {data.environment}."
        case s.Battery():
            health = (
                f"{data.health_percent:g}%"
                if data.health_percent is not None
                else "Unknown"
            )
            charge = (
                f"{data.charge_percent:g}%"
                if data.charge_percent is not None
                else "Unknown"
            )
            return f"Battery health: {health} (full capacity relative to design). Current charge: {charge}. State: {data.state}."
        case s.Capabilities():
            return f"{sum(data.tools.values())} of {len(data.tools)} sources detected. Read permissions may vary."
    raise ValueError("Unknown data")


def snapshot_values(items, virtual):
    def get(name):
        return items[name].data if name in items else None

    cpu, ram, slots, disks, os = map(
        get,
        (
            "get_cpu_info",
            "get_memory_summary",
            "get_memory_topology",
            "get_storage_devices",
            "get_os_info",
        ),
    )
    amount = installed(slots) if not virtual else None
    return {
        "Processor": cpu.model if cpu and cpu.model else "Unknown",
        "Memory": gib(amount) + " installed"
        if amount
        else gib(ram.usable_bytes) + " usable"
        if ram
        else "Unknown",
        "Storage": disk_line(disks.disks[0])
        + (f" + {len(disks.disks) - 1} more" if len(disks.disks) > 1 else "")
        if disks and disks.disks
        else "Unknown",
        "System": os.distribution if os and os.distribution else "Unknown",
    }
