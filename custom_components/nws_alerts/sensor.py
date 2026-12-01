"""nws_alert sensors."""

import logging
from typing import Any, Final

from homeassistant.components.sensor import SensorDeviceClass, SensorEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import ATTR_ATTRIBUTION, CONF_NAME
from homeassistant.core import HomeAssistant
from homeassistant.helpers.restore_state import RestoreEntity
from homeassistant.util import dt as dt_util, slugify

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


def _filter_active_alerts(alerts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return alerts whose effective end time has not passed.

    Prefer `Ends` when set and fall back to `Expires`, matching NWS
    `/alerts/active` behavior where alerts remain listed until `Ends`.
    Alerts without a valid timestamp are retained fail-safe.
    """
    now = dt_util.utcnow()
    active: list[dict[str, Any]] = []
    for alert in alerts:
        cutoff = alert.get("Ends") or alert.get("Expires")
        if isinstance(cutoff, str):
            cutoff_dt = dt_util.parse_datetime(cutoff)
            if cutoff_dt is not None and dt_util.as_utc(cutoff_dt) <= now:
                continue
        active.append(alert)
    return active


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
    def available(self) -> bool:
        """Return availability of the sensor.

        Tracker-mode sensors stay fail-closed because a moving location's prior
        alerts are not valid when GPS coordinates are unavailable or a poll fails.
        """
        if CONF_TRACKER in self._config.data:
            return self.coordinator.last_update_success
        return super().available

    def _active_alerts(self) -> list[dict[str, Any]] | None:
        """Return non-expired alerts from coordinator or restored state."""
        if self.coordinator.data is not None:
            if "alerts" in self.coordinator.data:
                return _filter_active_alerts(self.coordinator.data["alerts"])
            return None
        if self._restored_alerts is not None:
            return _filter_active_alerts(self._restored_alerts)
        return None

    @property
    def state(self) -> Any:
        """Return the state of the sensor."""
        if self._key == "state":
            active_alerts = self._active_alerts()
            if active_alerts is not None:
                return len(active_alerts)
        if self.coordinator.data is not None and self._key in self.coordinator.data:
            return self.coordinator.data[self._key]
        return self._restored_state

    @property
    def extra_state_attributes(self):
        """Return the state message."""
        attrs: dict[str, Any] = {}
        if self.coordinator.data is None:
            if self._key == "state":
                active_alerts = self._active_alerts()
                if active_alerts is not None:
                    attrs["Alerts"] = active_alerts
            return attrs
        if self._key == "state":
            active_alerts = self._active_alerts()
            if active_alerts is not None:
                attrs["Alerts"] = active_alerts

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
