"""Binary sensor for NWS Alerts API connectivity status."""

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_NAME, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import slugify

from .entity import NWSAlertEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Binary sensor platform setup."""
    async_add_entities([NWSAlertStatusBinarySensor(hass, entry)], True)


class NWSAlertStatusBinarySensor(NWSAlertEntity, BinarySensorEntity):
    """Diagnostic binary sensor indicating whether the last NWS API poll succeeded."""

    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Initialize the binary sensor."""
        super().__init__(hass, entry)
        self._attr_name = f"{entry.data[CONF_NAME]} API Status"
        self._attr_unique_id = f"{slugify(self._attr_name)}_{entry.entry_id}"

    @property
    def is_on(self) -> bool:
        """Return True if the last API poll succeeded."""
        return self.coordinator.last_update_success
