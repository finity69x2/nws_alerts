"""Coordinator for nws_alerts."""

from asyncio import timeout
from datetime import datetime, timedelta
import hashlib
import logging
from typing import Any
import uuid

import aiohttp

from homeassistant.const import CONF_NAME
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    API_ENDPOINT,
    CONF_GPS_LOC,
    CONF_INTERVAL,
    CONF_TIMEOUT,
    CONF_TRACKER,
    CONF_ZONE_ID,
)

_LOGGER = logging.getLogger(__name__)


def _empty_alerts_data() -> dict[str, Any]:
    """Return an empty alerts data structure."""
    return {"state": 0, "alerts": [], "last_updated": datetime.now().isoformat()}


class AlertsDataUpdateCoordinator(DataUpdateCoordinator):
    """Class to manage fetching NWS Alert data."""

    def __init__(
        self,
        hass,
        config,
        *,
        session: aiohttp.ClientSession,
        user_agent: str,
    ):
        """Initialize."""
        self.interval = timedelta(minutes=config.data.get(CONF_INTERVAL))
        self.name = config.data.get(CONF_NAME)
        self.timeout = config.data.get(CONF_TIMEOUT)
        self._config = config
        self._session = session
        self._user_agent = user_agent
        self.hass = hass

        _LOGGER.debug("Data will be update every %s", self.interval)

        super().__init__(
            hass,
            _LOGGER,
            config_entry=config,
            name=self.name,
            update_interval=self.interval,
        )

    async def _async_update_data(self):
        """Fetch data."""
        coords = None
        if CONF_TRACKER in self._config.data:
            coords = await self._get_tracker_gps()
        async with timeout(self.timeout):
            try:
                data = await self.update_alerts(coords)
            except Exception as error:
                _LOGGER.warning("Error fetching NWS Alerts data: %s", error)
                raise UpdateFailed(error) from error
            _LOGGER.debug("Data: %s", data)
            return data

    async def _get_tracker_gps(self):
        """Return device tracker GPS data."""
        tracker = self._config.data.get(CONF_TRACKER)
        entity = self.hass.states.get(tracker)
        if entity and "source_type" in entity.attributes:
            # Check that latitude and longitude actually exist
            if "latitude" in entity.attributes and "longitude" in entity.attributes:
                return f"{entity.attributes['latitude']},{entity.attributes['longitude']}"
            _LOGGER.warning("Tracker %s found but missing latitude/longitude attributes", tracker)
        return None

    async def update_alerts(self, coords) -> dict:
        """Fetch new state data for the sensor.

        This is the only method that should fetch new data for Home Assistant.
        """

        return await self.async_get_state(coords)

    async def async_get_state(self, coords) -> dict:
        """Query API for status."""
        values = _empty_alerts_data()

        if CONF_ZONE_ID in self._config.data:
            zone_id = self._config.data[CONF_ZONE_ID]
            _LOGGER.debug("Fetching alerts for zone: %s", zone_id)
            # Directly fetch alerts for zone_id, don't rely on count endpoint
            values = await self.async_get_alerts(zone_id=zone_id)
        elif CONF_GPS_LOC in self._config.data or CONF_TRACKER in self._config.data:
            if coords is not None:
                gps_loc = coords
            elif CONF_GPS_LOC in self._config.data:
                gps_loc = self._config.data[CONF_GPS_LOC].replace(" ", "")
            else:
                raise UpdateFailed("Tracker configured but no GPS coordinates available")

            _LOGGER.debug("Fetching alerts for GPS location: %s", gps_loc)
            values = await self.async_get_alerts(gps_loc=gps_loc)

        return values

    async def async_get_alerts(self, zone_id: str = "", gps_loc: str = "") -> dict:
        """Query API for Alerts."""
        url = ""
        alerts = _empty_alerts_data()
        headers = {"User-Agent": self._user_agent, "Accept": "application/geo+json"}
        data = None

        if zone_id != "":
            url = f"{API_ENDPOINT}/alerts/active?zone={zone_id}"
            _LOGGER.debug("getting alert for %s from %s", zone_id, url)
        elif gps_loc != "":
            url = f"{API_ENDPOINT}/alerts/active?point={gps_loc}"
            _LOGGER.debug("getting alert for %s from %s", gps_loc, url)

        async with self._session.get(url, headers=headers) as r:
            if r.status == 200:
                data = await r.json()
            else:
                msg = f"Problem updating NWS data: ({r.status}) - {getattr(r, 'reason', '')}"
                _LOGGER.warning(msg)
                raise UpdateFailed(msg)

        # NWS answers some failures with a problem+json body and a 200, which has no
        # features and would otherwise read as "no alerts".
        if not isinstance(data, dict) or data.get("type") != "FeatureCollection":
            detail = (
                data.get("title", data.get("type"))
                if isinstance(data, dict)
                else type(data).__name__
            )
            raise UpdateFailed(f"Unexpected NWS response, not a FeatureCollection: {detail}")
        features = data.get("features")
        if not isinstance(features, list):
            raise UpdateFailed("Unexpected NWS response, FeatureCollection has no features list")

        alert_list: list[Any] = []
        for alert in features:
            try:
                props = alert["properties"]
                event = props["event"]
                headline = (
                    props["parameters"]["NWSheadline"][0]
                    if "NWSheadline" in props["parameters"]
                    else event
                )

                alert_list.append(
                    {
                        "Event": event,
                        "ID": await self.generate_id(alert["id"]),
                        "URL": alert["id"],
                        "Headline": headline,
                        "Type": props["messageType"],
                        "NWSCode": props["eventCode"]["NationalWeatherService"][0],
                        "VTEC": props["parameters"].get("VTEC", []),
                        "Status": props["status"],
                        "Category": props.get("category"),
                        "Severity": props["severity"],
                        "Certainty": props["certainty"],
                        "Urgency": props.get("urgency"),
                        "Response": props.get("response"),
                        "SenderName": props.get("senderName"),
                        "Sent": props["sent"],
                        "Effective": props.get("effective"),
                        "Onset": props["onset"],
                        "Expires": props["expires"],
                        "Ends": props["ends"],
                        "AreasAffected": props["areaDesc"],
                        "Geocode": props.get("geocode", {}),
                        "Geometry": alert.get("geometry"),
                        "Description": props["description"],
                        "Instruction": props["instruction"],
                    }
                )
            except (KeyError, TypeError) as error:
                _LOGGER.warning("Error parsing alert data: %s. Skipping this alert.", error)
                continue

        alerts["state"] = len(alert_list)
        alerts["alerts"] = sorted(alert_list, key=lambda x: x["ID"])
        alerts["last_updated"] = datetime.now().isoformat()

        return alerts

    async def generate_id(self, val: str) -> str:
        """Generate a unique ID for alerts."""
        hex_string = hashlib.md5(val.encode("UTF-8")).hexdigest()
        return str(uuid.UUID(hex=hex_string))
