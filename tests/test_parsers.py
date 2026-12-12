import json

import pytest

from silica import parsers as p
from silica.analysis import gib, installed, upgrade
from silica.providers import Linux
from silica.schema import Status

FIRMWARE = """Handle 0x0010, DMI type 16, 23 bytes
Physical Memory Array
    Use: System Memory
    Maximum Capacity: 32 GB
    Number Of Devices: 2

Handle 0x0012, DMI type 17, 92 bytes
Memory Device
    Array Handle: 0x0010
    Size: 8192 MB
    Form Factor: SODIMM
    Type: DDR4
    Serial Number: private

Handle 0x0013, DMI type 17, 92 bytes
Memory Device
    Array Handle: 0x0010
    Size: No Module Installed
    Form Factor: SODIMM

Handle 0x0014, DMI type 17, 92 bytes
Memory Device
    Array Handle: 0x0001
    Size: 64 GB

Handle 0x0015, DMI type 7, 27 bytes
Cache Information
    Size: 8192 kB
"""


@pytest.mark.parametrize(
    ("unit", "expected"),
    [
        ("bytes", 1),
        ("B", 1),
        ("MB", 10**6),
        ("GB", 10**9),
        ("MiB", 2**20),
        ("GiB", 2**30),
        ("TB", 10**12),
    ],
)
def test_size(unit, expected):
    assert p.size(f"2 {unit}") == expected * 2


def test_slots_scoped():
    t = p.topology(FIRMWARE)
    assert t.reported_devices == len(t.devices) == 2
    assert gib(installed(t)) == "8 GiB"
    answer = upgrade(t)
    assert "24 GiB" in answer and "1 of 2" in answer and "unverified" in answer
    assert "private" not in t.model_dump_json()
    assert "24 GiB" not in upgrade(t, True)


@pytest.mark.parametrize(
    ("before", "after"),
    [
        ("Size: 8192 MB", "Size: Unknown"),
        ("32 GB", "4 GB"),
        ("Devices: 2", "Devices: 4"),
    ],
)
def test_incomplete_slots(before, after):
    t = p.topology(FIRMWARE.replace(before, after))
    assert installed(t) is None
    assert "unconfirmed" in upgrade(t)
    assert "onboard" not in upgrade(t)


def test_missing_form():
    t = p.topology(FIRMWARE.replace("SODIMM", "Unknown"))
    assert "unconfirmed" in upgrade(t)
    assert "onboard" not in upgrade(t)


def test_ambiguous_array():
    with pytest.raises(ValueError):
        p.topology(FIRMWARE.replace("System Memory", "Video Memory"))


@pytest.mark.parametrize(
    ("tran", "rota", "transport", "medium"),
    [
        ("nvme", False, "NVMe", "SSD"),
        ("sata", "1", "SATA", "Rotational"),
        ("sata", "0", "SATA", "SSD"),
        (None, 0, "Unknown", "Non-rotational"),
        ("usb", None, "USB", "Unknown"),
    ],
)
def test_storage(tran, rota, transport, medium):
    raw = {
        "blockdevices": [
            {
                "name": "nvme0n1",
                "type": "disk",
                "size": "1000000000",
                "tran": tran,
                "rota": rota,
                "serial": "private",
            },
            {"type": "part"},
            {"type": "loop"},
        ]
    }
    data = p.storage(json.dumps(raw))
    assert len(data.disks) == 1 and data.disks[0].interface == transport
    assert data.disks[0].medium == medium and "private" not in data.model_dump_json()


def test_memory():
    m = p.memory("MemTotal:  1024 kB\nMemAvailable:  0 kB\nMemFree: 89 kB")
    assert m.usable_bytes == 2**20 and m.available_bytes == 0
    assert p.memory("MemTotal: 200 kB").available_bytes is None
    with pytest.raises(ValueError):
        p.memory("MemTotal: 20 kB\nMemAvailable: 33 kB")


def test_lscpu():
    fields = {
        "Model name": "Example",
        "CPU(s)": "16",
        "Socket(s)": "2",
        "Core(s) per socket": "4",
        "CPU serial number": "secret",
    }
    c = p.cpu(
        json.dumps(
            {"lscpu": [{"field": k + ":", "data": v} for k, v in fields.items()]}
        )
    )
    assert c.model == "Example" and c.physical_cores == 8 and c.logical_cpus == 16
    assert "secret" not in c.model_dump_json()


def test_gpu():
    cards = p.gpu(
        '00:01.0 "3D controller" "A" "Product" -ra "ID"\n00:02.1 "Network controller" "B" "Other"'
    )
    assert cards.controllers == ["A Product"]


def test_battery():
    assert (
        p.battery(
            {"capacity": "36", "charge_full": "55", "charge_full_design": "100"}
        ).health_percent
        == 55
    )
    assert (
        p.battery({"charge_full": "123", "energy_full_design": "250"}).health_percent
        is None
    )
    assert (
        p.battery({"energy_full": "123", "energy_full_design": "0"}).health_percent
        is None
    )


@pytest.mark.parametrize(
    ("v", "environment"),
    [
        ({"release": "5-Microsoft"}, "WSL"),
        ({"docker": ""}, "Container"),
        ({"cgroup": "docker"}, "Container"),
        ({"virt": "kvm"}, "Virtual machine"),
        ({"cpuinfo": "flags: hypervisor"}, "Virtual machine"),
        ({}, "Unconfirmed"),
    ],
)
def test_guest(v, environment):
    assert p.os_info(v).environment == environment


@pytest.mark.parametrize(
    "secret",
    [
        "S/N: a12b",
        "username: jsmith",
        "/home/alice/key",
        "ef:01:23:45:67:89",
        "hostname=pc",
        "12345678-0000-abcd-abcd-0123456789ab",
        "name@example.org",
        "192.168.0.1",
    ],
)
def test_private(secret):
    assert p.label(secret) is None
    assert secret not in p.redact(secret)


def test_invalid_output(monkeypatch):
    monkeypatch.setattr("silica.execution.native_allowed", lambda: True)
    monkeypatch.setattr("silica.execution.read", lambda k: "not valid")
    assert Linux().collect("get_memory_summary").status == Status.PARTIAL


def test_cpu_fallback(monkeypatch):
    monkeypatch.setattr("silica.execution.native_allowed", lambda: True)
    monkeypatch.setattr(
        "silica.execution.read", lambda k: "processor : 0\nmodel name : Example"
    )
    e = Linux().collect("get_cpu_info")
    assert e.source == "/proc/cpuinfo" and e.data.logical_cpus == 1
    assert e.status == Status.PARTIAL and e.data.physical_cores is None


def test_debian_pretty_name():
    assert (
        p.os_info({"os": 'PRETTY_NAME="Debian GNU/Linux 13 (trixie)"'}).distribution
        == "Debian GNU/Linux 13 (trixie)"
    )
    assert p.label("GNU/Linux /home/private") is None
