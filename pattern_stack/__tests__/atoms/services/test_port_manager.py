"""Tests for PortManager."""

from __future__ import annotations

from typing import TYPE_CHECKING, Self

import pytest

if TYPE_CHECKING:
    from collections.abc import Iterator

from pattern_stack.atoms.services.port_manager import PortManager


def test_is_port_available_uses_socket(monkeypatch: pytest.MonkeyPatch) -> None:
    """Ensure socket errors translate to boolean availability."""
    responses = iter([1, 0])  # non-zero means available

    class DummySocket:
        def __init__(self, response_iter: Iterator[int]) -> None:
            self._response = next(response_iter)

        def __enter__(self) -> Self:
            return self

        def __exit__(self, *exc: object) -> None:
            return None

        def settimeout(self, value: float) -> None:  # pragma: no cover - trivial
            return None

        def connect_ex(self, addr: tuple[str, int]) -> int:
            return self._response

    def fake_socket(*args: object, **kwargs: object) -> DummySocket:
        return DummySocket(responses)

    monkeypatch.setattr(
        "pattern_stack.atoms.services.port_manager.socket.socket", fake_socket
    )

    assert PortManager.is_port_available(50000) is True
    assert PortManager.is_port_available(50000) is False


def test_find_available_ports_increments_until_free(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Ports should increment by configured step until a free port is found."""
    availability = {
        50000: False,
        50010: True,
        50100: True,
        50200: False,
        50210: False,
        50220: True,
    }

    def fake_available(port: int, host: str = "localhost") -> bool:
        return availability.get(port, True)

    monkeypatch.setattr(PortManager, "is_port_available", fake_available)

    ports = PortManager.find_available_ports(
        {
            "postgres": 50000,
            "redis": 50100,
            "minio": 50200,
        }
    )

    assert ports["postgres"] == 50010
    assert ports["redis"] == 50100
    assert ports["minio"] == 50220


def test_find_available_ports_exhaustion(monkeypatch: pytest.MonkeyPatch) -> None:
    """Exhausting retries should raise with helpful message."""

    monkeypatch.setattr(PortManager, "is_port_available", lambda *args, **kwargs: False)

    with pytest.raises(
        RuntimeError, match="Could not find available port for postgres"
    ):
        PortManager.find_available_ports({"postgres": 50000})


def test_hash_project_name_and_calculate_port() -> None:
    """Hashing and port calculation should follow documented scheme."""
    project_id = PortManager.hash_project_name("demo-app")
    assert 0 <= project_id <= 9

    port = PortManager.calculate_port("postgres", project_id)
    expected = PortManager.BASE_PORT + project_id * PortManager.PROJECT_INCREMENT
    assert port == expected

    with pytest.raises(ValueError):
        PortManager.calculate_port("unknown", 0)

    with pytest.raises(ValueError):
        PortManager.calculate_port("postgres", 11)


def test_get_ports_for_project_accepts_multiple_inputs() -> None:
    """get_ports_for_project should accept names, ids, and None."""
    ports_default = PortManager.get_ports_for_project()
    assert ports_default["postgres"] == PortManager.DEFAULT_PORTS["postgres"]

    ports_from_id = PortManager.get_ports_for_project(3)
    assert ports_from_id["redis"] == PortManager.calculate_port("redis", 3)

    ports_from_name = PortManager.get_ports_for_project("demo")
    assert ports_from_name["minio_console"] == PortManager.calculate_port(
        "minio_console", PortManager.hash_project_name("demo")
    )

    with pytest.raises(ValueError):
        PortManager.get_ports_for_project(42)

    with pytest.raises(ValueError):
        PortManager.get_ports_for_project(3.14)  # type: ignore[arg-type]


def test_check_and_suggest_ports_handles_conflicts(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Conflicting ports should trigger suggestions via find_available_ports."""
    current = {"postgres": 50000, "redis": 50001}

    def fake_available(port: int, host: str = "localhost") -> bool:
        return port != 50000

    monkeypatch.setattr(PortManager, "is_port_available", fake_available)
    monkeypatch.setattr(
        PortManager,
        "find_available_ports",
        lambda ports: {**ports, "postgres": 50010},
    )

    all_available, suggested = PortManager.check_and_suggest_ports(current)

    assert all_available is False
    assert suggested["postgres"] == 50010
    assert "Port conflicts detected" in capsys.readouterr().out


def test_check_and_suggest_ports_all_clear(monkeypatch: pytest.MonkeyPatch) -> None:
    """When all ports are free the original mapping should be returned."""
    monkeypatch.setattr(PortManager, "is_port_available", lambda *args, **kwargs: True)

    ports = {"postgres": 50000, "redis": 50001}
    all_available, suggested = PortManager.check_and_suggest_ports(ports)

    assert all_available is True
    assert suggested == ports
