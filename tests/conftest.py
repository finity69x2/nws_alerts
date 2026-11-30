"""Fixtures for tests."""

import pathlib
from typing import Any
from unittest.mock import patch

from aioresponses import aioresponses
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.nws_alerts.const import API_ENDPOINT, DOMAIN
from tests.const import CONFIG_DATA, CONFIG_DATA_3

pytest_plugins = "pytest_homeassistant_custom_component"

COUNT_URL = f"{API_ENDPOINT}/alerts/active/count"
ZONE_URL = f"{API_ENDPOINT}/alerts/active?zone={CONFIG_DATA['zone_id']}"
POINT_URL = f"{API_ENDPOINT}/alerts/active?point={CONFIG_DATA_3['gps_loc']}"


# This fixture enables loading custom integrations in all tests.
# Remove to enable selective use of this fixture
@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Enable custom integration tests."""
    return


# This fixture is used to prevent HomeAssistant from attempting to create and dismiss persistent
# notifications. These calls would fail without this fixture since the persistent_notification
# integration is never loaded during a test.
@pytest.fixture(name="skip_notifications", autouse=True)
def skip_notifications_fixture():
    """Skip notification calls."""
    with (
        patch("homeassistant.components.persistent_notification.async_create"),
        patch("homeassistant.components.persistent_notification.async_dismiss"),
    ):
        yield


@pytest.fixture
def mock_aioclient():
    """Fixture to mock aioclient calls."""
    with aioresponses() as m:
        yield m


def get_fixture_path(filename: str, integration: str | None = None) -> pathlib.Path:
    """Get path of fixture."""
    if integration is None and "/" in filename and not filename.startswith("helpers/"):
        integration, filename = filename.split("/", 1)

    if integration is None:
        return pathlib.Path(__file__).parent.joinpath("fixtures", filename)

    return pathlib.Path(__file__).parent.joinpath("components", integration, "fixtures", filename)


def load_fixture(filename: str, integration: str | None = None) -> str:
    """Load a fixture."""
    return get_fixture_path(filename, integration).read_text(encoding="utf8")


@pytest.fixture(name="mock_api")
def mock_api(mock_aioclient):
    """Mock NWS Alerts API responses."""
    endpoints = (
        (ZONE_URL, "api.json"),
        (POINT_URL, "api.json"),
        (COUNT_URL, "count_reply.json"),
    )
    for url, fixture in endpoints:
        mock_aioclient.get(
            url,
            status=200,
            body=load_fixture(fixture),
            repeat=True,
        )
    return mock_aioclient


async def setup_integration(
    hass,
    data: dict[str, Any] = CONFIG_DATA,
    title: str = "NWS Alerts",
    version: int = 1,
) -> MockConfigEntry:
    """Create and set up a MockConfigEntry for nws_alerts."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title=title,
        data=data,
        version=version,
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry
