"""Tests for UIInfoProvider."""

from __future__ import annotations

import pytest

from pattern_stack.atoms.services.config import (
    RedisUI,
    ServiceConfig,
    ServiceCredentials,
    ServicePorts,
)
from pattern_stack.atoms.services.ui_info import ServiceUIInfo, UIInfoProvider


@pytest.fixture
def sample_config() -> ServiceConfig:
    return ServiceConfig(
        project_prefix="demo",
        ports=ServicePorts(
            postgres=61000,
            adminer=61001,
            redis=61100,
            redis_insight=61101,
            minio=61200,
            minio_console=61201,
        ),
        credentials=ServiceCredentials(
            postgres_user="demo",
            postgres_password="secret",
            postgres_db="demo_db",
            minio_user="minio",
            minio_password="minio-secret",
        ),
    )


def test_service_ui_info_format_includes_optional_fields() -> None:
    info = ServiceUIInfo(
        name="Admin",
        url="http://localhost",
        username="admin",
        password="pass",
        additional_info={"Note": "Use TLS"},
    )

    formatted = info.format()

    assert "Admin" in formatted
    assert "Username: admin" in formatted
    assert "Note: Use TLS" in formatted


def test_get_all_ui_info_without_redis(sample_config: ServiceConfig) -> None:
    provider = UIInfoProvider(sample_config)

    info_list = provider.get_all_ui_info(RedisUI.NONE)

    assert len(info_list) == 2
    names = [info.name for info in info_list]
    assert "Adminer (PostgreSQL):" in names
    assert "MinIO Console:" in names


def test_get_all_ui_info_with_redis(sample_config: ServiceConfig) -> None:
    provider = UIInfoProvider(sample_config)

    info_list = provider.get_all_ui_info(RedisUI.INSIGHT)

    assert len(info_list) == 3
    redis_entries = [info for info in info_list if "RedisInsight" in info.name]
    assert redis_entries
    assert redis_entries[0].url.endswith(str(sample_config.ports.redis_insight))


def test_display_ui_urls_outputs_formatted_lines(
    sample_config: ServiceConfig, capsys: pytest.CaptureFixture[str]
) -> None:
    provider = UIInfoProvider(sample_config)

    provider.display_ui_urls(RedisUI.INSIGHT)

    captured = capsys.readouterr().out
    assert "Web UI URLs" in captured
    assert str(sample_config.ports.adminer) in captured
    assert str(sample_config.ports.minio_console) in captured
    assert "RedisInsight" in captured


def test_get_service_urls(sample_config: ServiceConfig) -> None:
    provider = UIInfoProvider(sample_config)

    urls = provider.get_service_urls()

    assert urls["postgres"].startswith("postgresql://demo:secret@localhost:61000/")
    assert urls["redis"] == "redis://localhost:61100/0"
    assert urls["minio_console"] == "http://localhost:61201"
