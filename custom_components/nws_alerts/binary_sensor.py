"""Binary sensor for NWS Alerts API connectivity status."""

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_NAME, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import slugify

from .const import COORDINATOR, DOMAIN
from .sensor import build_device_info


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Binary sensor platform setup."""
    async_add_entities([NWSAlertStatusBinarySensor(hass, entry)], True)


class NWSAlertStatusBinarySensor(CoordinatorEntity, BinarySensorEntity):
    """Diagnostic binary sensor indicating whether the last NWS API poll succeeded."""

    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Initialize the binary sensor."""
        super().__init__(hass.data[DOMAIN][entry.entry_id][COORDINATOR])
        self._config = entry
        self._attr_name = f"{entry.data[CONF_NAME]} API Status"
        self._attr_unique_id = f"{slugify(self._attr_name)}_{entry.entry_id}"

    @property
    def available(self) -> bool:
        """Keep connectivity sensor available so it can report off on poll failures."""
        return True

    @property
    def is_on(self) -> bool:
        """Return True if the last API poll succeeded."""
        return self.coordinator.last_update_success

    @property
    def device_info(self):
        """Return device registry information."""
        return build_device_info(self._config)
