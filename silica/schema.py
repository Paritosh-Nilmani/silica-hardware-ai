"""Shared closed-world vocabulary. No tool accepts a path, command or other input."""

from enum import StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Record(BaseModel):
    model_config = ConfigDict(
        extra="forbid", strict=True, frozen=True, allow_inf_nan=False
    )


class NoArgs(Record):
    pass


class Call(Record):
    name: str = Field(pattern=r"^get_[a-z_]{1,40}$")
    arguments: NoArgs


class Status(StrEnum):
    OK = "Available"
    UNKNOWN = "Unknown"
    UNSUPPORTED = "Unsupported"
    DENIED = "Permission denied"
    MISSING = "Tool unavailable"
    TIMEOUT = "Timeout"
    PARTIAL = "Incomplete evidence"


Size = Annotated[int, Field(gt=0, le=2**63 - 1)]
Count = Annotated[int, Field(gt=0, le=1048576)]
Label = Annotated[str, Field(min_length=1, max_length=160)]
Percent = Annotated[float, Field(ge=0, le=100)]


class CPU(Record):
    model: Label | None = None
    physical_cores: Count | None = None
    logical_cpus: Count | None = None
    architecture: Label | None = None


class Memory(Record):
    usable_bytes: Size
    available_bytes: int | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def within_total(self):
        if (
            self.available_bytes is not None
            and self.available_bytes > self.usable_bytes
        ):
            raise ValueError("Invalid memory counters")
        return self


class Slot(Record):
    state: Literal["Occupied", "Empty", "Unknown"]
    size_bytes: Size | None = None
    mounting: Literal["Socket", "Onboard", "Unknown"] = "Unknown"
    memory_type: Label | None = None

    @model_validator(mode="after")
    def check_size(self):
        if (self.state == "Occupied") != (self.size_bytes is not None):
            raise ValueError("Inconsistent device state")
        return self


class Topology(Record):
    maximum_bytes: Size | None = None
    reported_devices: Count | None = None
    devices: list[Slot] = Field(max_length=128)


class Disk(Record):
    model: Label | None = None
    size_bytes: Size
    medium: Literal["SSD", "Rotational", "Unknown", "Non-rotational"]
    interface: Literal["NVMe", "SATA", "USB", "SAS", "MMC", "VirtIO", "Unknown"]


class Storage(Record):
    disks: list[Disk] = Field(max_length=64)


class GPU(Record):
    controllers: list[Label] = Field(max_length=32)


class Board(Record):
    vendor: Label | None = None
    model: Label | None = None


class OSInfo(Record):
    distribution: Label | None = None
    environment: Literal["WSL", "Virtual machine", "Container", "Unconfirmed"]


class Battery(Record):
    charge_percent: Percent | None = None
    health_percent: float | None = Field(default=None, ge=0, le=150)
    state: Literal["Charging", "Discharging", "Full", "Not charging", "Unknown"] = (
        "Unknown"
    )


class Capabilities(Record):
    tools: dict[str, bool]


class Evidence(Record):
    tool: str
    source: str
    status: Status
    data: (
        CPU
        | Memory
        | Topology
        | Storage
        | GPU
        | Board
        | OSInfo
        | Battery
        | Capabilities
        | None
    ) = None
    note: str = ""


class Event(Record):
    sequence: int
    selected_by: str
    at: str
    decision: Literal["Allowed", "Denied"]
    duration_ms: float = Field(ge=0)
    cached: bool = False
    evidence: Evidence | None = None
    reason: str = ""
