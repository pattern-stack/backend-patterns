"""Tests for DockerComposeWrapper."""

from __future__ import annotations

import subprocess
from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from pathlib import Path

from pattern_stack.atoms.services.config import ServiceConfig
from pattern_stack.atoms.services.docker_compose import DockerComposeWrapper


@pytest.fixture(autouse=True)
def clear_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Ensure service related environment variables do not leak between tests."""
    for key in [
        "PROJECT_NAME",
        "PROJECT_PREFIX",
        "COMPOSE_PROJECT_NAME",
        "DB_PORT",
        "ADMINER_PORT",
        "REDIS_PORT",
        "REDIS_INSIGHT_PORT",
        "MINIO_PORT",
        "MINIO_CONSOLE_PORT",
    ]:
        monkeypatch.delenv(key, raising=False)


def create_wrapper(
    tmp_path: Path, project_prefix: str | None = "demo"
) -> DockerComposeWrapper:
    compose_file = tmp_path / "docker-compose.yml"
    compose_file.write_text("version: '3'\nservices: {}\n")
    env_file = tmp_path / ".env.test"
    env_file.write_text("PROJECT_NAME=ignored\n")
    config = ServiceConfig(project_prefix=project_prefix, env_file=str(env_file))
    return DockerComposeWrapper(config, working_dir=tmp_path)


def test_run_command_includes_compose_files(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capfd: pytest.CaptureFixture[str]
) -> None:
    """Verify docker-compose command construction and environment handling."""

    wrapper = create_wrapper(tmp_path)

    calls: dict[str, object] = {}

    def fake_run(
        cmd: list[str],
        cwd: Path,
        check: bool,
        capture_output: bool,
        text: bool,
        env: dict[str, str],
    ) -> subprocess.CompletedProcess[str]:
        calls["cmd"] = cmd
        calls["cwd"] = cwd
        calls["check"] = check
        calls["capture_output"] = capture_output
        calls["env"] = env
        return subprocess.CompletedProcess(cmd, 0, stdout="status", stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)

    wrapper._run_command(["ps"])

    expected_prefix = [
        "docker-compose",
        "-f",
        str(tmp_path / "docker-compose.yml"),
        "--env-file",
        str(tmp_path / ".env.test"),
        "ps",
    ]

    assert calls["cmd"] == expected_prefix
    assert calls["cwd"] == tmp_path
    assert calls["check"] is False
    assert calls["capture_output"] is True
    env = calls["env"]
    assert env["PROJECT_NAME"] == "demo"
    assert env["PROJECT_PREFIX"] == "demo"
    assert env["COMPOSE_PROJECT_NAME"] == "demo-pattern-stack"

    captured = capfd.readouterr()
    assert "status" in captured.out


def test_run_command_without_compose_file_raises(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """_run_command should fail when compose files are missing."""
    config = ServiceConfig(project_prefix=None)
    wrapper = DockerComposeWrapper(config, working_dir=tmp_path)
    monkeypatch.setattr(wrapper, "_get_packaged_compose", lambda: None)

    with pytest.raises(FileNotFoundError, match="No docker-compose.yml found"):
        wrapper._run_command(["ps"], capture_output=True)


def test_up_rewrites_container_conflict(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """`up` should wrap docker errors containing 'already in use'."""
    wrapper = create_wrapper(tmp_path)

    error = subprocess.CalledProcessError(
        1,
        ["docker-compose"],
        output="",
        stderr='container name "pattern-stack" is already in use',
    )

    def fake_run(*args: object, **kwargs: object) -> object:
        raise error

    monkeypatch.setattr(wrapper, "_run_command", fake_run)

    with pytest.raises(subprocess.CalledProcessError) as exc_info:
        wrapper.up()

    assert "Container name conflict detected" in exc_info.value.stderr


def test_ps_returns_stdout(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """`ps` should return captured stdout when command succeeds."""
    wrapper = create_wrapper(tmp_path)

    def fake_run(
        self: DockerComposeWrapper,
        args: list[str],
        profiles: list[str] | None = None,
        check: bool = True,
        capture_output: bool = False,
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(args, 0, stdout="SERVICE STATUS", stderr="")

    monkeypatch.setattr(DockerComposeWrapper, "_run_command", fake_run)

    assert wrapper.ps() == "SERVICE STATUS"


def test_is_running_checks_quiet_output(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """`is_running` should return True when docker reports container ids."""
    wrapper = create_wrapper(tmp_path)

    def fake_run(
        self: DockerComposeWrapper,
        args: list[str],
        profiles: list[str] | None = None,
        check: bool = True,
        capture_output: bool = False,
    ) -> subprocess.CompletedProcess[str]:
        if "nonexistent" in args:
            return subprocess.CompletedProcess(args, 0, stdout="", stderr="")
        return subprocess.CompletedProcess(args, 0, stdout="abc123\n", stderr="")

    monkeypatch.setattr(DockerComposeWrapper, "_run_command", fake_run)

    assert wrapper.is_running() is True
    assert wrapper.is_running("nonexistent") is False


def test_wait_for_healthy_short_circuit(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """wait_for_healthy should exit early once services report healthy."""
    wrapper = create_wrapper(tmp_path)

    def fake_run(
        self: DockerComposeWrapper,
        args: list[str],
        profiles: list[str] | None = None,
        check: bool = True,
        capture_output: bool = False,
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(
            args, 0, stdout='[{"State": "running"}]', stderr=""
        )

    monkeypatch.setattr(DockerComposeWrapper, "_run_command", fake_run)
    monkeypatch.setattr(
        "pattern_stack.atoms.services.docker_compose.time.sleep", lambda _: None
    )
    monkeypatch.setattr(
        "pattern_stack.atoms.services.docker_compose.time.time", lambda: 0.0
    )

    assert wrapper.wait_for_healthy(timeout=1) is True


def test_find_compose_files_prefers_local_over_packaged(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Local compose and override files should be picked up in order."""
    local = tmp_path / "docker-compose.yml"
    override = tmp_path / "docker-compose.override.yml"
    packaged_root = tmp_path / "pkg"
    packaged_file = packaged_root / "__docker__" / "docker-compose.yml"
    packaged_file.parent.mkdir(parents=True)
    packaged_file.write_text("version: '3'")

    local.write_text("version: '3'")
    override.write_text("version: '3'")

    wrapper = DockerComposeWrapper(ServiceConfig(), working_dir=tmp_path)

    monkeypatch.setattr(
        "pattern_stack.atoms.services.docker_compose.resources.files",
        lambda _: packaged_root,
    )

    files = wrapper._find_compose_files()

    assert files[0] == local
    assert files[1] == override


def test_get_packaged_compose_uses_resources(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """_get_packaged_compose should return package compose when available."""
    packaged_root = tmp_path / "pattern_stack"
    compose_path = packaged_root / "__docker__" / "docker-compose.yml"
    compose_path.parent.mkdir(parents=True)
    compose_path.write_text("version: '3'")

    monkeypatch.setattr(
        "pattern_stack.atoms.services.docker_compose.resources.files",
        lambda _: packaged_root,
    )

    wrapper = DockerComposeWrapper(ServiceConfig(), working_dir=tmp_path)
    assert wrapper._get_packaged_compose() == compose_path


def test_get_packaged_compose_returns_none_when_missing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Return None when no packaged or development compose files are present."""

    def raise_error(_: str) -> Path:
        raise FileNotFoundError("missing package")

    monkeypatch.setattr(
        "pattern_stack.atoms.services.docker_compose.resources.files",
        raise_error,
    )
    monkeypatch.setattr(
        "pattern_stack.atoms.services.docker_compose.Path.exists",
        lambda self: False,
    )
    monkeypatch.setattr(
        "pattern_stack.atoms.services.docker_compose.Path.is_file",
        lambda self: False,
    )

    wrapper = DockerComposeWrapper(ServiceConfig(), working_dir=tmp_path)
    assert wrapper._get_packaged_compose() is None
