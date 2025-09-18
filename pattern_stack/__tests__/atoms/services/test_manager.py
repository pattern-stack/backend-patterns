"""Tests for ServiceManager."""

from __future__ import annotations

import os
import subprocess
from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from pathlib import Path

from pattern_stack.atoms.services.config import RedisUI, ServiceProfile
from pattern_stack.atoms.services.manager import ServiceManager


class DummyDocker:
    """Test double that emulates DockerComposeWrapper interactions."""

    def __init__(self, config, working_dir: Path) -> None:
        self.config = config
        self.working_dir = working_dir
        self.up_calls: list[list[str] | None] = []
        self.down_calls: list[bool] = []
        self.wait_calls: list[int] = []
        self.logs_calls: list[tuple[str | None, bool]] = []
        self.exec_calls: list[tuple[str, list[str]]] = []
        self.ps_output: str = ""
        self.wait_result: bool = True
        self.running_status: dict[str, bool] = {}
        self.exec_result = subprocess.CompletedProcess(
            ["docker"], 0, stdout="exec-out", stderr="exec-err"
        )
        self.error_on_up: BaseException | None = None

    def up(self, profiles: list[str] | None = None) -> None:
        self.up_calls.append(profiles)
        if self.error_on_up:
            raise self.error_on_up

    def down(self, volumes: bool = False) -> None:
        self.down_calls.append(volumes)

    def wait_for_healthy(self, timeout: int = 30) -> bool:
        self.wait_calls.append(timeout)
        return self.wait_result

    def ps(self, profiles: list[str] | None = None) -> str:
        return self.ps_output

    def logs(self, service: str | None = None, follow: bool = False) -> None:
        self.logs_calls.append((service, follow))

    def exec(
        self, service: str, command: list[str]
    ) -> subprocess.CompletedProcess[str]:
        self.exec_calls.append((service, command))
        return self.exec_result

    def is_running(self, service: str | None = None) -> bool:
        return self.running_status.get(service or "__aggregate__", False)


class DummyUIInfo:
    """Test double for UIInfoProvider."""

    def __init__(self, config) -> None:
        self.config = config
        self.display_calls: list[RedisUI] = []

    def display_ui_urls(self, redis_ui: RedisUI) -> None:
        self.display_calls.append(redis_ui)


@pytest.fixture(autouse=True)
def reset_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """Ensure environment variables do not leak between tests."""
    keys = [
        "PROJECT_NAME",
        "PROJECT_PREFIX",
        "DB_PORT",
        "ADMINER_PORT",
        "REDIS_PORT",
        "REDIS_INSIGHT_PORT",
        "MINIO_PORT",
        "MINIO_CONSOLE_PORT",
    ]

    original = {key: os.environ[key] for key in keys if key in os.environ}
    for key in keys:
        monkeypatch.delenv(key, raising=False)

    yield

    for key in keys:
        if key in original:
            os.environ[key] = original[key]
        else:
            os.environ.pop(key, None)


@pytest.fixture
def patched_manager(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> ServiceManager:
    """Provide ServiceManager with patched dependencies and deterministic ports."""

    monkeypatch.setattr(
        "pattern_stack.atoms.services.manager.DockerComposeWrapper",
        DummyDocker,
    )
    monkeypatch.setattr(
        "pattern_stack.atoms.services.manager.UIInfoProvider",
        DummyUIInfo,
    )

    dummy_ports = {
        "postgres": 51000,
        "adminer": 51001,
        "redis": 51100,
        "redis_insight": 51101,
        "minio": 51200,
        "minio_console": 51201,
    }

    monkeypatch.setattr(
        "pattern_stack.atoms.services.manager.PortManager.get_ports_for_project",
        lambda project: dummy_ports,
    )
    monkeypatch.setattr(
        "pattern_stack.atoms.services.manager.PortManager.hash_project_name",
        lambda name: 7,
    )

    manager = ServiceManager(project_prefix="demo", working_dir=tmp_path)
    assert isinstance(manager.docker, DummyDocker)
    assert isinstance(manager.ui_info, DummyUIInfo)
    return manager


def test_initialization_applies_project_ports(patched_manager: ServiceManager) -> None:
    """Initialization should apply systematic ports and populate environment."""
    manager = patched_manager

    assert manager.config.ports.postgres == 51000
    assert manager.config.ports.redis == 51100
    assert manager.config.ports.minio_console == 51201
    assert manager.config.project_prefix == "demo"
    assert manager.config.env_file is None  # no .env file present

    assert manager.docker.config.ports.redis == 51100
    assert manager.ui_info.config.ports.postgres == 51000
    assert os.environ["DB_PORT"] == "51000"
    assert os.environ["MINIO_CONSOLE_PORT"] == "51201"


def test_start_core_profile_waits_for_health(
    patched_manager: ServiceManager, capsys: pytest.CaptureFixture[str]
) -> None:
    """Starting core profile should call docker with empty profiles and wait."""
    manager = patched_manager
    manager.docker.wait_result = True

    manager.start(ServiceProfile.CORE)

    assert manager.docker.up_calls == [[]]
    assert manager.docker.wait_calls == [30]
    assert not manager.ui_info.display_calls

    captured = capsys.readouterr()
    assert "All services are healthy" in captured.out


def test_start_ui_profile_displays_urls(patched_manager: ServiceManager) -> None:
    """UI profile should request UI URLs with default RedisInsight."""
    manager = patched_manager
    manager.docker.wait_result = False

    manager.start(ServiceProfile.UI)

    assert manager.docker.up_calls[-1] == ["ui"]
    assert manager.ui_info.display_calls == [RedisUI.INSIGHT]


def test_start_custom_redis_ui(patched_manager: ServiceManager) -> None:
    """Explicit redis_ui should be forwarded to URL display."""
    manager = patched_manager

    manager.start(ServiceProfile.UI, redis_ui=RedisUI.NONE)

    assert manager.ui_info.display_calls[-1] == RedisUI.NONE


def test_start_reports_port_conflicts(
    patched_manager: ServiceManager,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Port binding errors should surface with helpful diagnostics."""
    manager = patched_manager
    error = subprocess.CalledProcessError(
        1,
        ["docker"],
        output="",
        stderr="Bind for 5432 failed",
    )
    manager.docker.error_on_up = error

    def fake_run(
        cmd: list[str], capture_output: bool, text: bool, timeout: int
    ) -> subprocess.CompletedProcess[str]:
        assert cmd[:2] == ["lsof", "-i"]
        return subprocess.CompletedProcess(cmd, 0, stdout="COMMAND PID", stderr="")

    monkeypatch.setattr("pattern_stack.atoms.services.manager.subprocess.run", fake_run)

    with pytest.raises(subprocess.CalledProcessError):
        manager.start(ServiceProfile.CORE)

    captured = capsys.readouterr()
    assert "Port conflict detected" in captured.out
    assert "Tried" not in captured.out  # ensure alternate branch not hit


def test_start_reports_container_name_conflicts(
    patched_manager: ServiceManager,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Container name conflicts should provide remediation hints."""
    manager = patched_manager
    error = subprocess.CalledProcessError(
        1,
        ["docker"],
        output="",
        stderr='container name "demo-pattern-stack-postgres" is already in use',
    )
    manager.docker.error_on_up = error

    with pytest.raises(subprocess.CalledProcessError) as exc_info:
        manager.start(ServiceProfile.CORE)

    captured = capsys.readouterr()
    assert "Container name conflict" in captured.out
    assert "demo-pattern-stack-postgres" in exc_info.value.stderr


def test_stop_with_volumes(
    monkeypatch: pytest.MonkeyPatch,
    patched_manager: ServiceManager,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Stopping with volumes should warn and call docker down with volumes flag."""
    manager = patched_manager

    monkeypatch.setattr(
        "pattern_stack.atoms.services.manager.time.sleep", lambda _: None
    )

    manager.stop(remove_volumes=True)

    assert manager.docker.down_calls == [True]
    captured = capsys.readouterr()
    assert "delete all service data" in captured.out


def test_restart_invokes_stop_and_start(
    monkeypatch: pytest.MonkeyPatch, patched_manager: ServiceManager
) -> None:
    """restart should sequence stop then start with provided profile."""
    manager = patched_manager
    calls: list[tuple[str, ServiceProfile]] = []

    def fake_stop(remove_volumes: bool = False) -> None:
        calls.append(("stop", ServiceProfile.CORE))

    def fake_start(
        profile: ServiceProfile, redis_ui: RedisUI | None = None, wait: bool = True
    ) -> None:
        calls.append(("start", profile))

    monkeypatch.setattr(manager, "stop", fake_stop)
    monkeypatch.setattr(manager, "start", fake_start)

    manager.restart(ServiceProfile.FULL)

    assert calls == [("stop", ServiceProfile.CORE), ("start", ServiceProfile.FULL)]


def test_status_handles_no_services(
    patched_manager: ServiceManager, capsys: pytest.CaptureFixture[str]
) -> None:
    """status should mention absence of running services when ps output empty."""
    manager = patched_manager
    manager.docker.ps_output = ""

    manager.status()

    captured = capsys.readouterr()
    assert "No services running" in captured.out


def test_logs_delegates_to_docker(patched_manager: ServiceManager) -> None:
    """logs should delegate to docker wrapper with same arguments."""
    manager = patched_manager
    manager.logs("redis", follow=True)

    assert manager.docker.logs_calls == [("redis", True)]


def test_show_urls_delegates_to_ui_provider(patched_manager: ServiceManager) -> None:
    """show_urls should delegate to UI provider."""
    manager = patched_manager
    manager.show_urls(RedisUI.NONE)

    assert manager.ui_info.display_calls[-1] == RedisUI.NONE


def test_check_health_reports_services(
    patched_manager: ServiceManager, capsys: pytest.CaptureFixture[str]
) -> None:
    """check_health should report individual service status and aggregate result."""
    manager = patched_manager
    manager.docker.running_status = {
        "postgres": True,
        "redis": False,
        "minio": True,
    }

    assert manager.check_health() is False
    captured = capsys.readouterr()
    assert "postgres" in captured.out
    assert "Not running" in captured.out


def test_init_services_runs_script(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    patched_manager: ServiceManager,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """init_services should execute script when present."""
    manager = patched_manager
    script = tmp_path / "scripts" / "init-services.sh"
    script.parent.mkdir(parents=True, exist_ok=True)
    script.write_text("#!/bin/sh\nexit 0\n")

    calls: list[list[str]] = []

    def fake_run(
        cmd: list[str], check: bool = True
    ) -> subprocess.CompletedProcess[str]:
        calls.append(cmd)
        return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

    monkeypatch.setattr("pattern_stack.atoms.services.manager.subprocess.run", fake_run)

    manager.working_dir = tmp_path
    manager.init_services()

    assert calls == [[str(script)]]
    assert "Services initialized" in capsys.readouterr().out


def test_init_services_warns_when_missing(
    tmp_path: Path, patched_manager: ServiceManager, capsys: pytest.CaptureFixture[str]
) -> None:
    """Missing init script should result in warning."""
    manager = patched_manager
    manager.working_dir = tmp_path

    manager.init_services()

    assert "No init script found" in capsys.readouterr().out


def test_exec_prints_command_output(
    patched_manager: ServiceManager, capsys: pytest.CaptureFixture[str]
) -> None:
    """exec should print stdout and stderr from docker wrapper."""
    manager = patched_manager
    manager.exec("postgres", ["psql", "-l"])

    captured = capsys.readouterr()
    assert "exec-out" in captured.out
    assert "exec-err" in captured.err


def test_get_profiles_and_defaults(patched_manager: ServiceManager) -> None:
    """Validate profile helpers for expected mappings and errors."""
    manager = patched_manager

    assert manager._get_profiles(ServiceProfile.CORE) == []
    assert manager._get_profiles(ServiceProfile.UI) == ["ui"]
    assert manager._get_profiles(ServiceProfile.FULL) == ["full"]

    with pytest.raises(ValueError):
        manager._get_profiles(object())  # type: ignore[arg-type]

    assert manager._default_redis_ui(ServiceProfile.CORE) == RedisUI.NONE
    assert manager._default_redis_ui(ServiceProfile.UI) == RedisUI.INSIGHT
