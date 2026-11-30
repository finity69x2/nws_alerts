"""Adds config flow for NWS Alerts."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.components.device_tracker import DOMAIN as TRACKER_DOMAIN
from homeassistant.config_entries import ConfigFlowResult
from homeassistant.const import CONF_NAME
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.instance_id import async_get as async_get_instance_id

from .const import (
    API_ENDPOINT,
    CONF_GPS_LOC,
    CONF_INTERVAL,
    CONF_TIMEOUT,
    CONF_TRACKER,
    CONF_ZONE_ID,
    CONFIG_VERSION,
    DEFAULT_INTERVAL,
    DEFAULT_NAME,
    DEFAULT_TIMEOUT,
    DOMAIN,
    ID_URL,
    LOOKUP_URL,
    USER_AGENT,
)

JSON_FEATURES = "features"
JSON_PROPERTIES = "properties"
JSON_ID = "id"

_LOGGER = logging.getLogger(__name__)
MENU_OPTIONS = ["zone", "gps"]
MENU_GPS = ["gps_loc", "gps_tracker"]
BASE_DEFAULTS: dict[str, Any] = {
    CONF_NAME: DEFAULT_NAME,
    CONF_INTERVAL: DEFAULT_INTERVAL,
    CONF_TIMEOUT: DEFAULT_TIMEOUT,
}


def _build_schema(
    user_input: dict[str, Any] | None,
    default_dict: dict[str, Any],
    primary_key: str,
    primary_validator: Any,
    primary_fallback: Any = None,
) -> vol.Schema:
    """Build a config/options schema with a mode-specific primary field and shared options."""
    user_input = user_input or {}

    def _get_default(key: str, fallback: Any = None) -> Any:
        return user_input.get(key, default_dict.get(key, fallback))

    return vol.Schema(
        {
            vol.Required(
                primary_key, default=_get_default(primary_key, primary_fallback)
            ): primary_validator,
            vol.Optional(CONF_NAME, default=_get_default(CONF_NAME)): str,
            vol.Optional(CONF_INTERVAL, default=_get_default(CONF_INTERVAL)): int,
            vol.Optional(CONF_TIMEOUT, default=_get_default(CONF_TIMEOUT)): int,
        }
    )


def _get_schema_zone(hass: Any, user_input: dict | None, default_dict: dict) -> vol.Schema:
    """Get a zone schema using default_dict as a backup."""
    return _build_schema(user_input, default_dict, CONF_ZONE_ID, str)


def _get_schema_gps(hass: Any, user_input: dict | None, default_dict: dict) -> vol.Schema:
    """Get a GPS schema using default_dict as a backup."""
    return _build_schema(user_input, default_dict, CONF_GPS_LOC, str)


def _get_schema_tracker(hass: Any, user_input: dict | None, default_dict: dict) -> vol.Schema:
    """Get a tracker schema using default_dict as a backup."""
    return _build_schema(
        user_input,
        default_dict,
        CONF_TRACKER,
        vol.In(_get_entities(hass, TRACKER_DOMAIN)),
        primary_fallback="(none)",
    )


def _get_entities(
    hass: HomeAssistant,
    domain: str,
    search: list[str] | None = None,
    extra_entities: list[str] | None = None,
) -> list[str]:
    data = ["(none)"]

    entities = hass.states.async_entity_ids(domain)

    for entity_id in entities:
        if search and not any(map(entity_id.__contains__, search)):
            continue
        data.append(entity_id)

    if extra_entities:
        data.extend(extra_entities)

    return data


async def _get_zone_list(self) -> str | None:
    """Return list of zone by lat/lon."""

    data = None
    lat = self.hass.config.latitude
    lon = self.hass.config.longitude

    instance_id = await async_get_instance_id(self.hass)
    user_agent = USER_AGENT.format(instance_id)
    headers = {"User-Agent": user_agent, "Accept": "application/geo+json"}

    url = f"{API_ENDPOINT}/zones?point={lat},{lon}"

    session = async_get_clientsession(self.hass)
    async with session.get(url, headers=headers) as r:
        _LOGGER.debug("getting zone list for %s,%s from %s", lat, lon, url)
        if r.status == 200:
            data = await r.json()

    if data is not None and JSON_FEATURES in data:
        zone_list = [feature[JSON_PROPERTIES][JSON_ID] for feature in data[JSON_FEATURES]]
        _LOGGER.debug("Zones list: %s", zone_list)
        return ",".join(str(zone) for zone in zone_list)
    return None


@config_entries.HANDLERS.register(DOMAIN)
class NWSAlertsFlowHandler(config_entries.ConfigFlow, domain=DOMAIN):
    """Config flow for NWS Alerts."""

    VERSION = CONFIG_VERSION

    def __init__(self):
        """Initialize."""
        self._data = {}
        self._errors = {}

    # async def async_step_import(self, user_input: dict[str, Any]) -> FlowResult:
    #     """Import a config entry."""

    #     user_input = user_input[DOMAIN]
    #     result: FlowResult = await self.async_step_user(user_input=user_input)
    #     if errors := result.get("errors"):
    #         return self.async_abort(reason=next(iter(errors.values())))
    #     return result

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Handle the flow initialized by the user."""
        return self.async_show_menu(
            step_id="user",
            menu_options=MENU_OPTIONS,
            description_placeholders={"lookup_url": LOOKUP_URL},
        )

    async def async_step_gps(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Handle the flow initialized by the user."""
        return self.async_show_menu(step_id="gps", menu_options=MENU_GPS)

    async def _async_handle_step(
        self,
        step_id: str,
        schema_fn: Any,
        user_input: dict[str, Any] | None,
        extra_defaults: dict[str, Any] | None = None,
        description_placeholders: dict[str, str] | None = None,
    ) -> ConfigFlowResult:
        """Handle a configuration step or render its form."""
        self._errors = {}
        if user_input is not None:
            self._data.update(user_input)
            return self.async_create_entry(title=self._data[CONF_NAME], data=self._data)

        defaults = {**BASE_DEFAULTS, **(extra_defaults or {})}
        return self.async_show_form(
            step_id=step_id,
            data_schema=schema_fn(self.hass, user_input, defaults),
            errors=self._errors,
            description_placeholders=description_placeholders,
        )

    async def async_step_gps_tracker(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle a flow for device trackers."""
        return await self._async_handle_step("gps_tracker", _get_schema_tracker, user_input)

    async def async_step_gps_loc(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle a flow initialized by the user."""
        gps_loc = f"{self.hass.config.latitude},{self.hass.config.longitude}"
        return await self._async_handle_step(
            "gps_loc", _get_schema_gps, user_input, {CONF_GPS_LOC: gps_loc}
        )

    async def async_step_zone(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Handle a flow initialized by the user."""
        zone_list = await _get_zone_list(self)
        return await self._async_handle_step(
            "zone",
            _get_schema_zone,
            user_input,
            {CONF_ZONE_ID: zone_list},
            description_placeholders={"id_url": ID_URL},
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        """Display options flow."""
        return NWSAlertsOptionsFlow(config_entry)


_OPTIONS_FORM_MAP: tuple[tuple[str, str, Any, dict[str, str] | None], ...] = (
    (CONF_GPS_LOC, "gps_loc", _get_schema_gps, None),
    (CONF_ZONE_ID, "zone", _get_schema_zone, {"id_url": ID_URL}),
    (CONF_TRACKER, "gps_tracker", _get_schema_tracker, None),
)


class NWSAlertsOptionsFlow(config_entries.OptionsFlow):
    """Options flow for NWS Alerts."""

    def __init__(self, config_entry):
        """Initialize."""
        self.config = config_entry
        self._data = dict(config_entry.data)
        self._errors = {}

    async def _async_handle_options_step(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Save submitted options or show the appropriate options form."""
        self._errors = {}
        if user_input is not None:
            self._data.update(user_input)
            return self.async_create_entry(title="", data=self._data)
        return await self._show_options_form(user_input)

    async def async_step_init(self, user_input=None):
        """Manage NWS Alerts options."""
        return await self._async_handle_options_step(user_input)

    async def async_step_gps_loc(self, user_input=None):
        """Handle GPS location options."""
        return await self._async_handle_options_step(user_input)

    async def async_step_gps_tracker(self, user_input=None):
        """Handle device tracker options."""
        return await self._async_handle_options_step(user_input)

    async def async_step_zone(self, user_input=None):
        """Handle zone options."""
        return await self._async_handle_options_step(user_input)

    async def _show_options_form(self, user_input):
        """Show the configuration form to edit location data."""
        for config_key, step_id, schema_fn, placeholders in _OPTIONS_FORM_MAP:
            if config_key in self.config.data:
                return self.async_show_form(
                    step_id=step_id,
                    data_schema=schema_fn(self.hass, user_input, self._data),
                    errors=self._errors,
                    description_placeholders=placeholders,
                )
        return None
