"""Test for config flow."""

from types import SimpleNamespace
from unittest.mock import patch

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.nws_alerts.config_flow import (
    NWSAlertsOptionsFlow,
    _get_entities,
    _get_zone_list,
)
from custom_components.nws_alerts.const import API_ENDPOINT, DOMAIN
from homeassistant import config_entries, setup
from homeassistant.data_entry_flow import FlowResultType

pytestmark = pytest.mark.asyncio


@pytest.mark.parametrize(
    ("menu_steps", "user_input"),
    [
        (
            ["zone"],
            {
                "name": "Testing Alerts",
                "zone_id": "AZZ540,AZC013",
                "interval": 5,
                "timeout": 120,
            },
        ),
        (
            ["gps", "gps_loc"],
            {
                "name": "Testing Alerts",
                "gps_loc": "123,-456",
                "interval": 5,
                "timeout": 120,
            },
        ),
        (
            ["gps", "gps_tracker"],
            {
                "name": "Testing Alerts",
                "tracker": "device_tracker.phone",
                "interval": 5,
                "timeout": 120,
            },
        ),
    ],
)
async def test_config_flow(hass, menu_steps, user_input):
    """Test config flow for zone, GPS location, and device tracker paths."""
    await setup.async_setup_component(hass, "persistent_notification", {})
    hass.states.async_set("device_tracker.phone", "home")

    with (
        patch(
            "custom_components.nws_alerts.async_setup_entry",
            return_value=True,
        ) as mock_setup_entry,
        patch("custom_components.nws_alerts.config_flow._get_zone_list", return_value=None),
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        assert result["type"] == FlowResultType.MENU

        for step in menu_steps[:-1]:
            result = await hass.config_entries.flow.async_configure(
                result["flow_id"], {"next_step_id": step}
            )
            await hass.async_block_till_done()
            assert result["type"] == FlowResultType.MENU

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"next_step_id": menu_steps[-1]}
        )
        await hass.async_block_till_done()
        assert result["type"] == FlowResultType.FORM

        result2 = await hass.config_entries.flow.async_configure(result["flow_id"], user_input)

        assert result2["type"] == FlowResultType.CREATE_ENTRY
        assert result2["title"] == user_input["name"]
        assert result2["data"] == user_input

        await hass.async_block_till_done()
        assert len(mock_setup_entry.mock_calls) == 1


async def test_get_entities_filtering(hass):
    """Test _get_entities with search filter and extra entities."""
    hass.states.async_set("device_tracker.phone", "home")
    hass.states.async_set("device_tracker.car", "not_home")

    entities = _get_entities(
        hass,
        "device_tracker",
        search=["phone"],
        extra_entities=["device_tracker.extra"],
    )
    assert entities == ["(none)", "device_tracker.phone", "device_tracker.extra"]


async def test_get_zone_list(hass, aioclient_mock):
    """Test _get_zone_list returns comma-separated zone IDs or None on failure."""
    flow = SimpleNamespace(hass=hass)
    url = f"{API_ENDPOINT}/zones?point={hass.config.latitude},{hass.config.longitude}"

    aioclient_mock.get(
        url,
        status=200,
        json={
            "features": [
                {"properties": {"id": "AZZ540"}},
                {"properties": {"id": "AZC013"}},
            ]
        },
    )
    assert await _get_zone_list(flow) == "AZZ540,AZC013"

    aioclient_mock.clear_requests()
    aioclient_mock.get(url, status=500)
    assert await _get_zone_list(flow) is None


@pytest.mark.parametrize(
    ("initial_data", "expected_step_id", "updated_input"),
    [
        (
            {"name": "NWS Alerts", "zone_id": "AZZ540", "interval": 1, "timeout": 120},
            "zone",
            {"name": "NWS Alerts", "zone_id": "AZC013", "interval": 5, "timeout": 60},
        ),
        (
            {"name": "NWS Alerts", "gps_loc": "123,-456", "interval": 1, "timeout": 120},
            "gps_loc",
            {"name": "NWS Alerts", "gps_loc": "12,-34", "interval": 5, "timeout": 60},
        ),
        (
            {
                "name": "NWS Alerts",
                "tracker": "device_tracker.phone",
                "interval": 1,
                "timeout": 120,
            },
            "gps_tracker",
            {
                "name": "NWS Alerts",
                "tracker": "device_tracker.phone",
                "interval": 5,
                "timeout": 60,
            },
        ),
    ],
)
async def test_options_flow(hass, initial_data, expected_step_id, updated_input):
    """Test options flow for zone, GPS location, and device tracker entries."""
    hass.states.async_set("device_tracker.phone", "home")
    entry = MockConfigEntry(domain=DOMAIN, title="NWS Alerts", data=initial_data)
    entry.add_to_hass(hass)

    with patch("custom_components.nws_alerts.async_setup_entry", return_value=True):
        result = await hass.config_entries.options.async_init(entry.entry_id)
        assert result["type"] == FlowResultType.FORM
        assert result["step_id"] == expected_step_id

        result2 = await hass.config_entries.options.async_configure(
            result["flow_id"], updated_input
        )
        assert result2["type"] == FlowResultType.CREATE_ENTRY
        assert result2["data"] == updated_input


async def test_options_flow_direct_init_and_unknown_config(hass):
    """Test options flow direct submit on init and fallback when no mode key exists."""
    entry = MockConfigEntry(domain=DOMAIN, title="NWS Alerts", data={"name": "NWS Alerts"})
    entry.add_to_hass(hass)

    flow = NWSAlertsOptionsFlow(entry)
    flow.hass = hass
    assert await flow.async_step_init() is None

    result = await flow.async_step_init({"name": "Updated"})
    assert result["type"] == FlowResultType.CREATE_ENTRY
    assert result["data"]["name"] == "Updated"


# @pytest.mark.parametrize(
#     "user_input",
#     [
#         {
#             DOMAIN: {
#                 CONF_NAME: "NWS Alerts",
#                 CONF_ZONE_ID: "AZZ540,AZC013",
#             },
#         },
#     ],
# )
# async def test_import(hass, user_input):
#     """Test importing a gateway."""
#     await setup.async_setup_component(hass, "persistent_notification", {})

#     with patch(
#         "custom_components.nws_alerts.async_setup_entry",
#         return_value=True,
#     ):
#         result = await hass.config_entries.flow.async_init(
#             DOMAIN, data=user_input, context={"source": config_entries.SOURCE_IMPORT}
#         )
#         await hass.async_block_till_done()

#     assert result["type"] == "create_entry"
