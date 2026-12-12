"""shell.run_command: execution, timeouts and the podman socket rewrite (mocked)."""

import subprocess
import sys
from pathlib import Path

BOT = Path(__file__).resolve().parents[1] / "bot"
if not BOT.exists():
    BOT = Path("/app")
sys.path.insert(0, str(BOT))

import shell  # noqa: E402
from shell import run_command  # noqa: E402


def test_runs_a_command():
    assert run_command("echo hello", force_local=True).strip() == "hello"


def test_failure_returns_stderr():
    out = run_command("echo bad >&2; exit 3", force_local=True)
    assert "bad" in out


def test_timeout_is_reported(monkeypatch):
    def boom(*args, **kwargs):
        raise subprocess.TimeoutExpired(cmd="x", timeout=1)

    monkeypatch.setattr(subprocess, "run", boom)
    assert run_command("sleep 100", force_local=True) == "Command timed out"


def test_podman_commands_use_the_socket_in_container(monkeypatch):
    captured = {}

    class Result:
        returncode = 0
        stdout = "ok"
        stderr = ""

    def fake_run(cmd, **kwargs):
        captured["cmd"] = cmd
        return Result()

    monkeypatch.setattr(subprocess, "run", fake_run)
    monkeypatch.setattr(shell, "IS_CONTAINER", True)
    monkeypatch.setattr(shell, "PODMAN_SOCK", "/run/podman.sock")

    assert run_command("podman ps") == "ok"
    assert captured["cmd"].startswith("podman --remote --url unix:///run/podman.sock")
