"""Base entity for NWS Alerts."""

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_GPS_LOC, CONF_TRACKER, CONF_ZONE_ID, COORDINATOR, DOMAIN


class NWSAlertEntity(CoordinatorEntity):
    """Base entity for NWS Alerts platforms."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Initialize the base entity."""
        super().__init__(hass.data[DOMAIN][entry.entry_id][COORDINATOR])
        self._config = entry

    @property
    def available(self) -> bool:
        """Keep entity available across transient API failures.

        Sensors retain their last known good state while the diagnostic
        connectivity binary sensor surfaces API poll failures.
        """
        return True

    @property
    def device_info(self) -> DeviceInfo:
        """Return device registry information."""
        config_data = self._config.data

        if CONF_ZONE_ID in config_data:
            zone_id = config_data[CONF_ZONE_ID]
            device_name = (
                f"NWS Alerts (Zone: {zone_id[:20]}...)"
                if len(zone_id) > 20
                else f"NWS Alerts (Zone: {zone_id})"
            )
        elif CONF_GPS_LOC in config_data:
            # Truncate GPS to 4 decimal places for readability (~11 meter precision)
            gps = config_data[CONF_GPS_LOC]
            try:
                parts = gps.replace(" ", "").split(",")
                lat = f"{float(parts[0]):.4f}"
                lon = f"{float(parts[1]):.4f}"
                device_name = f"NWS Alerts (GPS: {lat},{lon})"
            except (ValueError, IndexError):
                device_name = (
                    f"NWS Alerts (GPS: {gps[:25]}...)"
                    if len(gps) > 25
                    else f"NWS Alerts (GPS: {gps})"
                )
        elif CONF_TRACKER in config_data:
            tracker_name = config_data[CONF_TRACKER].split(".")[-1]
            device_name = f"NWS Alerts (Tracker: {tracker_name})"
        else:
            device_name = "NWS Alerts"

        return DeviceInfo(
            entry_type=DeviceEntryType.SERVICE,
            identifiers={(DOMAIN, self._config.entry_id)},
            manufacturer="NWS",
            name=device_name,
        )
