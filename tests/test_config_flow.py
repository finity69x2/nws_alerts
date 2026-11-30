"""Test for config flow."""

from unittest.mock import patch

import pytest

from custom_components.nws_alerts.const import DOMAIN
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
    ],
)
async def test_config_flow(hass, menu_steps, user_input):
    """Test config flow for zone and GPS location paths."""
    await setup.async_setup_component(hass, "persistent_notification", {})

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
