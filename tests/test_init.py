"""Tests for init."""

import logging
from unittest.mock import AsyncMock, patch

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.nws_alerts import update_listener
from custom_components.nws_alerts.const import DOMAIN
from homeassistant.components.sensor import DOMAIN as SENSOR_DOMAIN
from homeassistant.helpers import entity_registry as er
from tests.conftest import setup_integration
from tests.const import CONFIG_DATA, CONFIG_DATA_3

pytestmark = pytest.mark.asyncio


async def test_setup_entry(hass, mock_api, caplog):
    """Test setting up entities."""
    with caplog.at_level(logging.DEBUG):
        await setup_integration(hass, data=CONFIG_DATA, version=1)

        assert len(hass.states.async_entity_ids(SENSOR_DOMAIN)) == 2
        entries = hass.config_entries.async_entries(DOMAIN)
        assert len(entries) == 1
        assert "Migration to version 2 complete" in caplog.text


async def test_unload_entry(hass, mock_api):
    """Test unloading entities."""
    await setup_integration(hass, data=CONFIG_DATA_3)

    assert len(hass.states.async_entity_ids(SENSOR_DOMAIN)) == 2
    entries = hass.config_entries.async_entries(DOMAIN)
    assert len(entries) == 1

    assert await hass.config_entries.async_unload(entries[0].entry_id)
    await hass.async_block_till_done()
    assert len(hass.states.async_entity_ids(SENSOR_DOMAIN)) == 2
    assert len(hass.states.async_entity_ids(DOMAIN)) == 0

    assert await hass.config_entries.async_remove(entries[0].entry_id)
    await hass.async_block_till_done()
    assert len(hass.states.async_entity_ids(SENSOR_DOMAIN)) == 0


async def test_setup_migrates_unique_id_and_strips_gps_spaces(hass, mock_api):
    """Test legacy unique_id migration and stripping whitespace from gps_loc."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="NWS Alerts",
        data={"name": "NWS Alerts", "gps_loc": "123, -456", "interval": 1, "timeout": 120},
        unique_id="legacy_unique_id",
        version=2,
    )
    entry.add_to_hass(hass)

    ent_reg = er.async_get(hass)
    legacy_entity = ent_reg.async_get_or_create(
        SENSOR_DOMAIN, DOMAIN, "old_entity_uid", config_entry=entry
    )

    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert entry.unique_id is None
    assert entry.data["gps_loc"] == "123,-456"
    assert ent_reg.async_get(legacy_entity.entity_id).unique_id == entry.entry_id


async def test_setup_tracker_wait_timeout(hass, mock_api, caplog):
    """Test setup proceeds with warning when configured tracker never appears."""
    with (
        caplog.at_level(logging.WARNING),
        patch("custom_components.nws_alerts.asyncio.sleep", new_callable=AsyncMock),
    ):
        await setup_integration(
            hass,
            data={
                "name": "NWS Alerts",
                "tracker": "device_tracker.missing",
                "interval": 1,
                "timeout": 120,
            },
            version=2,
        )

    assert "not available after 30 seconds" in caplog.text


async def test_update_listener(hass, mock_api):
    """Test update_listener skips unchanged options and reloads on changed options."""
    entry = await setup_integration(hass, data=CONFIG_DATA, version=1)

    with patch.object(hass.config_entries, "async_reload", new_callable=AsyncMock) as mock_reload:
        hass.config_entries.async_update_entry(entry, options=dict(entry.data))
        await update_listener(hass, entry)
        mock_reload.assert_not_called()

        updated_options = {**entry.data, "interval": 5}
        hass.config_entries.async_update_entry(entry, options=updated_options)
        await update_listener(hass, entry)
        assert entry.data["interval"] == 5
        mock_reload.assert_awaited_once_with(entry.entry_id)
