"""nws_alert sensors."""

import logging
from typing import Any, Final

from homeassistant.components.sensor import SensorDeviceClass, SensorEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import ATTR_ATTRIBUTION, CONF_NAME
from homeassistant.core import HomeAssistant
from homeassistant.helpers.restore_state import RestoreEntity
from homeassistant.util import slugify

from .const import ATTRIBUTION, CONF_GPS_LOC, CONF_TRACKER, CONF_ZONE_ID, DEFAULT_ICON
from .entity import NWSAlertEntity

SENSOR_TYPES: Final[dict[str, SensorEntityDescription]] = {
    "state": SensorEntityDescription(key="state", name="Alerts", icon=DEFAULT_ICON),
    "last_updated": SensorEntityDescription(
        name="Last Updated",
        key="last_updated",
        icon="mdi:update",
        device_class=SensorDeviceClass.TIMESTAMP,
    ),
}

# ---------------------------------------------------------
# API Documentation
# ---------------------------------------------------------
# https://www.weather.gov/documentation/services-web-api
# https://forecast-v3.weather.gov/documentation
# ---------------------------------------------------------

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass, entry, async_add_entities):
    """Sensor platform setup."""
    sensors = [NWSAlertSensor(hass, entry, sensor) for sensor in SENSOR_TYPES.values()]
    async_add_entities(sensors, True)


class NWSAlertSensor(NWSAlertEntity, RestoreEntity):
    """Representation of a Sensor."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        sensor_description: SensorEntityDescription,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(hass, entry)
        self._key = sensor_description.key
        self._restored_state: str | int | None = None
        self._restored_alerts: list[dict[str, Any]] | None = None

        self._attr_icon = sensor_description.icon
        self._attr_name = f"{entry.data[CONF_NAME]} {sensor_description.name}"
        self._attr_device_class = sensor_description.device_class
        self._attr_unique_id = f"{slugify(self._attr_name)}_{entry.entry_id}"

    async def async_added_to_hass(self) -> None:
        """Restore previous state on startup."""
        await super().async_added_to_hass()
        last_state = await self.async_get_last_state()
        if last_state is not None and last_state.state not in ("unknown", "unavailable"):
            self._restored_state = last_state.state
            if self._key == "state" and "Alerts" in last_state.attributes:
                self._restored_alerts = last_state.attributes["Alerts"]

    @property
    def state(self) -> Any:
        """Return the state of the sensor."""
        if self.coordinator.data is not None and self._key in self.coordinator.data:
            return self.coordinator.data[self._key]
        return self._restored_state

    @property
    def extra_state_attributes(self):
        """Return the state message."""
        attrs: dict[str, Any] = {}
        if self.coordinator.data is None:
            if self._key == "state" and self._restored_alerts is not None:
                attrs["Alerts"] = self._restored_alerts
            return attrs
        if "alerts" in self.coordinator.data and self._key == "state":
            attrs["Alerts"] = self.coordinator.data["alerts"]

        # Add configuration information for diagnostics
        config_data = self._config.data

        if CONF_ZONE_ID in config_data:
            attrs["configuration_type"] = "Zone ID"
            attrs["zone_id"] = config_data[CONF_ZONE_ID]
        elif CONF_GPS_LOC in config_data:
            attrs["configuration_type"] = "GPS Location"
            attrs["gps_location"] = config_data[CONF_GPS_LOC]
        elif CONF_TRACKER in config_data:
            attrs["configuration_type"] = "Device Tracker"
            attrs["tracker_entity"] = config_data[CONF_TRACKER]

        attrs[ATTR_ATTRIBUTION] = ATTRIBUTION
        return attrs
