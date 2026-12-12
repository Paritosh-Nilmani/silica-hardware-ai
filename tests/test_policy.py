import sys
import time
from unittest.mock import patch

import pytest

from silica import execution as ex
from silica.audit import MAX_CALLS, Inspector
from silica.chat import CPU, RAM
from silica.policy import COMMANDS, FILES, TOOLS, validate, validate_evidence
from silica.providers import SAMPLES, Demo, Linux
from silica.schema import Status


@pytest.mark.parametrize(
    "key",
    [
        "ls",
        "lsblk --fs",
        "lsblk; id",
        "../meminfo",
        "$(whoami)",
        "/proc/meminfo",
        "sudo dmidecode",
        "curl",
        "get_cpu_info",
        "rm",
        None,
        [],
    ],
)
def test_source_allowlist(key):
    with patch("subprocess.Popen") as popen, pytest.raises(ValueError):
        ex.read(key)
    popen.assert_not_called()


@pytest.mark.parametrize(
    "raw",
    [
        {"name": "get_shell", "arguments": {}},
        {"name": CPU, "arguments": {"argv": ["--all"]}},
        {"name": CPU, "arguments": {"path": "../../etc/passwd"}},
        {"name": RAM, "arguments": "{}"},
        {"name": RAM, "arguments": None},
        {"name": RAM, "arguments": {}, "command": "id"},
        {"name": RAM},
        {"name": "get_cpu_info;whoami", "arguments": {}},
    ],
)
def test_reject_invalid(raw):
    request = Inspector(Demo(SAMPLES[0])).start()
    assert request.invoke(raw) is None
    assert request.events[0].decision == "Denied"
    assert not request.results


def test_policy_immutable():
    with pytest.raises(TypeError):
        COMMANDS["shell"] = ("bash",)
    assert all(
        cmd[0].startswith("/usr/") and "sudo" not in cmd for cmd in COMMANDS.values()
    )
    assert all(path.startswith("/") for path in FILES.values())
    with pytest.raises(ValueError):
        validate_evidence(CPU, Demo(SAMPLES[0]).collect(RAM))


@pytest.mark.parametrize("name", TOOLS)
def test_registry(name):
    assert validate({"name": name, "arguments": {}}) == name
    for p in SAMPLES:
        e = validate_evidence(name, Demo(p).collect(name))
        assert e.source.endswith(p)
        assert e.data is None or type(e.data) is TOOLS[name].output


def test_budget_and_duplicates():
    inspector = Inspector(Demo(SAMPLES[0]))
    req = inspector.start()
    for name in (CPU, CPU, *list(TOOLS)[1:5]):
        req.invoke({"name": name, "arguments": {}})
    assert len(req.results) == MAX_CALLS - 1
    assert req.events[-1].decision == "Denied"
    assert "Duplicate" in req.events[1].reason


def test_guard(monkeypatch):
    monkeypatch.setattr(ex, "native_allowed", lambda: False)
    with pytest.raises(PermissionError):
        Linux()
    with pytest.raises(ex.ReadFailure):
        ex.read("lscpu")


def test_fixed_args(monkeypatch):
    monkeypatch.setattr(ex, "native_allowed", lambda: True)
    monkeypatch.setattr(ex, "_executable", lambda k: COMMANDS[k])
    with (
        patch("subprocess.Popen") as spawn,
        patch.object(ex, "_bounded_pipe", return_value=b"test"),
    ):
        spawn.return_value.__enter__.return_value.returncode = 0
        assert ex.read("lsblk") == "test"
        assert spawn.call_args.args == (COMMANDS["lsblk"],)
        assert spawn.call_args.kwargs["shell"] is False
        assert set(spawn.call_args.kwargs["env"]) == {"PATH", "LC_ALL"}


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="Linux pipes")
@pytest.mark.parametrize(
    ("scenario", "expected"),
    [
        ("wait", Status.TIMEOUT),
        ("overflow", Status.PARTIAL),
        ("permission", Status.DENIED),
    ],
)
def test_process_limits(monkeypatch, scenario, expected):
    # Replace the trusted executable with this controlled test helper.
    snippet = {
        "wait": "import time;time.sleep(3)",
        "overflow": "print('x'*2048)",
        "permission": "import sys;sys.exit('Permission denied')",
    }[scenario]
    monkeypatch.setattr(ex, "_executable", lambda k: (sys.executable, "-c", snippet))
    monkeypatch.setattr(ex, "MAX_BYTES", 512)
    monkeypatch.setattr(ex, "TIMEOUT", 0.5)
    start = time.monotonic()
    with pytest.raises(ex.ReadFailure) as error:
        ex._command("lscpu")
    assert error.value.status == expected
    assert time.monotonic() - start < 2.5


@pytest.mark.parametrize(
    "error,status",
    [
        (PermissionError, Status.DENIED),
        (FileNotFoundError, Status.MISSING),
        (OSError, Status.UNKNOWN),
    ],
)
def test_file_error(monkeypatch, error, status):
    monkeypatch.setattr(ex, "native_allowed", lambda: True)
    with (
        patch("builtins.open", side_effect=error),
        pytest.raises(ex.ReadFailure) as failure,
    ):
        ex.read("meminfo")
    assert failure.value.status == status


def test_root_blocked(monkeypatch):
    import os

    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setattr(os, "geteuid", lambda: 0, raising=False)
    assert not ex.native_allowed()


def test_bounded_file(monkeypatch):
    import io

    monkeypatch.setattr(ex, "native_allowed", lambda: True)
    monkeypatch.setattr(ex, "MAX_BYTES", 16)
    with (
        patch("builtins.open", return_value=io.BytesIO(b"x" * 32)),
        pytest.raises(ex.ReadFailure) as error,
    ):
        ex.read("meminfo")
    assert error.value.status == Status.PARTIAL


def test_denied_firmware_never_falls_back_to_root(monkeypatch):
    monkeypatch.setattr(ex, "native_allowed", lambda: True)
    with patch.object(
        ex, "_command", side_effect=ex.ReadFailure(Status.DENIED)
    ) as command:
        evidence = Linux().collect("get_memory_topology")
        assert evidence.status == Status.DENIED and evidence.data is None
        command.assert_called_once_with("dmidecode")


def test_bad_provider_result_rejected(monkeypatch):
    provider = Demo(SAMPLES[0])
    wrong = provider.collect(CPU)
    monkeypatch.setattr(provider, "collect", lambda name: wrong)
    r = Inspector(provider).start()
    r.collect([RAM])
    assert r.results[RAM].status == Status.PARTIAL and r.results[RAM].data is None
