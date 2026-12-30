"""Test NWS Alerts Sensors."""

from datetime import UTC, datetime
from unittest.mock import AsyncMock, patch

import pytest

from custom_components.nws_alerts.binary_sensor import NWSAlertStatusBinarySensor
from custom_components.nws_alerts.const import COORDINATOR, DOMAIN
from custom_components.nws_alerts.sensor import SENSOR_TYPES, NWSAlertSensor
from homeassistant.components.sensor import DOMAIN as SENSOR_DOMAIN
from homeassistant.core import State
from homeassistant.helpers import entity_registry as er
from tests.conftest import setup_integration
from tests.const import CONFIG_DATA_BAD

pytestmark = pytest.mark.asyncio


async def test_sensor(hass, mock_api):
    """Test sensors."""
    with patch(
        "custom_components.nws_alerts.sensor.dt_util.utcnow",
        return_value=datetime(2024, 7, 18, 20, 0, tzinfo=UTC),
    ):
        await setup_integration(hass)

    assert "nws_alerts" in hass.config.components

    # Entity id is derived from the configured name, so look it up dynamically
    # rather than hard-coding a fragile sensor.nws_alerts_alerts literal.
    entity_ids = hass.states.async_entity_ids(SENSOR_DOMAIN)
    alerts_entity_id = next(eid for eid in entity_ids if eid.endswith("_alerts"))
    state = hass.states.get(alerts_entity_id)
    assert state
    assert state.state == "2"
    assert state.attributes["Alerts"] == [
        {
            "AreasAffected": "Northwest Valley; Buckeye/Avondale; Deer Valley; Central Phoenix; North Phoenix/Glendale; Scottsdale/Paradise Valley; East Valley; South Mountain/Ahwatukee; Southeast Valley/Queen Creek",
            "Sent": "2024-07-18T12:47:00-07:00",
            "Ends": "2024-07-20T20:00:00-07:00",
            "Event": "Excessive Heat Warning",
            "ID": "7681487b-41c6-0308-1a00-3cade72982c1",
            "URL": "https://api.weather.gov/alerts/urn:oid:2.49.0.1.840.0.505a7220d91b00eb1d75a3fb4f339f825496a522.004.1",
            "Headline": "EXCESSIVE HEAT WARNING REMAINS IN EFFECT FROM 10 AM FRIDAY TO 8 PM MST SATURDAY",
            "Type": "Update",
            "NWSCode": "EHW",
            "VTEC": ["/O.CON.KPSR.EH.W.0006.240719T1700Z-240721T0300Z/"],
            "Status": "Actual",
            "Category": "Met",
            "Severity": "Severe",
            "Certainty": "Likely",
            "Urgency": "Expected",
            "Response": "Execute",
            "SenderName": "NWS Phoenix AZ",
            "Effective": "2024-07-18T12:47:00-07:00",
            "Onset": "2024-07-19T10:00:00-07:00",
            "Expires": "2024-07-19T03:00:00-07:00",
            "Geocode": {
                "SAME": ["004013"],
                "UGC": [
                    "AZZ537",
                    "AZZ540",
                    "AZZ542",
                    "AZZ543",
                    "AZZ544",
                    "AZZ546",
                    "AZZ548",
                    "AZZ550",
                    "AZZ551",
                ],
            },
            "Geometry": None,
            "Description": "* WHAT...Dangerously hot conditions. Afternoon temperatures 112 to\n116 expected. Major Heat Risk. Overexposure can cause heat cramps\nand heat exhaustion to develop and, without intervention, can lead\nto heat stroke.\n\n* WHERE...The Northwest Valley of the Phoenix Metro Area, The East\nValley of the Phoenix Metro Area, Buckeye/Avondale, Deer Valley,\nCentral Phoenix, North Phoenix/Glendale, Scottsdale/Paradise\nValley, South Mountain/Ahwatukee, and Southeast Valley/Queen Creek.\n\n* WHEN...From 10 AM Friday to 8 PM MST Saturday.\n\n* IMPACTS...Heat related illnesses increase significantly during\nextreme heat events.\n\n* ADDITIONAL DETAILS...In Maricopa County, call 2-1-1 to find a free\ncooling center, transportation, water, and more.\nhttps://www.maricopa.gov/heat",
            "Instruction": "An Excessive Heat Warning means that a period of very hot\ntemperatures, even by local standards, will occur. Actions should be\ntaken to lessen the impact of the extreme heat.\n\nTake extra precautions if you work or spend time outside. When\npossible, reschedule strenuous activities to early morning or\nevening. Know the signs and symptoms of heat exhaustion and heat\nstroke. Wear lightweight and loose-fitting clothing when possible\nand drink plenty of water.\n\nTo reduce risk during outdoor work, the Occupational Safety and\nHealth Administration recommends scheduling frequent rest breaks in\nshaded or air conditioned environments. Anyone overcome by heat\nshould be moved to a cool and shaded location. Heat stroke is an\nemergency! Call 9 1 1.\n\nPublic cooling shelters are available in some areas. Consult county\nofficials for more details.",
        },
        {
            "AreasAffected": "Maricopa, AZ",
            "Ends": None,
            "Sent": "2024-07-18T08:13:00-07:00",
            "Event": "Air Quality Alert",
            "ID": "cbc5f830-921d-10c7-b447-e9bc1b744965",
            "URL": "https://api.weather.gov/alerts/urn:oid:2.49.0.1.840.0.32b8fe5b1e8094248fdbb7a32619581ec4e1df14.001.1",
            "Headline": "OZONE HIGH POLLUTION ADVISORY FOR MARICOPA COUNTY INCLUDING THE PHOENIX METRO AREA THROUGH FRIDAY",
            "Type": "Alert",
            "NWSCode": "AQA",
            "VTEC": [],
            "Status": "Actual",
            "Category": "Met",
            "Severity": "Unknown",
            "Certainty": "Unknown",
            "Urgency": "Unknown",
            "Response": "Monitor",
            "SenderName": "NWS Phoenix AZ",
            "Effective": "2024-07-18T08:13:00-07:00",
            "Onset": "2024-07-18T08:13:00-07:00",
            "Expires": "2024-07-19T21:00:00-07:00",
            "Geocode": {
                "SAME": ["004013"],
                "UGC": ["AZC013"],
            },
            "Geometry": None,
            "Description": "AQAPSR\n\nThe Arizona Department of Environmental Quality (ADEQ) has issued an\nOzone High Pollution Advisory for the Phoenix Metro Area through\nFriday.\n\nThis means that forecast weather conditions combined with existing\nozone levels are expected to result in local maximum 8-hour ozone\nconcentrations that pose a health risk. Adverse health effects\nincrease as air quality deteriorates.\n\nOzone is an air contaminant which can cause breathing difficulties\nfor children, older adults, as well as persons with respiratory\nproblems. A decrease in physical activity is recommended.\n\nYou are urged to car pool, telecommute or use mass transit.\nThe use of gasoline-powered equipment should be reduced or done late\nin the day.\n\nFor details on this High Pollution Advisory, visit the ADEQ internet\nsite at www.azdeq.gov/forecast/phoenix or call 602-771-2300.",
            "Instruction": None,
        },
    ]
    assert state.attributes["Alerts"][0]["ID"] == "7681487b-41c6-0308-1a00-3cade72982c1"
    entity_registry = er.async_get(hass)
    assert entity_registry.async_get(alerts_entity_id)


async def test_sensor_edge_cases(hass, mock_api):
    """Test sensor None/missing coordinator data and device_info fallbacks."""
    entry = await setup_integration(hass, data=CONFIG_DATA_BAD)
    coordinator = hass.data[DOMAIN][entry.entry_id][COORDINATOR]
    sensor = NWSAlertSensor(hass, entry, SENSOR_TYPES["state"])

    # Fallback device name when no zone/gps/tracker key is present
    assert sensor.device_info.name == "NWS Alerts"

    # coordinator.data is None
    coordinator.data = None
    assert sensor.state is None
    assert sensor.extra_state_attributes == {}

    # coordinator.data missing the sensor's key
    coordinator.data = {}
    assert sensor.state is None

    # Unparseable GPS string falls back cleanly in device_info
    bad_gps_entry = await setup_integration(
        hass,
        data={"name": "Bad GPS", "gps_loc": "not_a_coordinate", "interval": 1, "timeout": 120},
        version=2,
    )
    bad_gps_sensor = NWSAlertSensor(hass, bad_gps_entry, SENSOR_TYPES["state"])
    assert bad_gps_sensor.device_info.name == "NWS Alerts (GPS: not_a_coordinate)"


async def test_sensor_restore_state(hass, mock_api):
    """Test RestoreEntity restores previous state and Alerts when coordinator has no data."""
    entry = await setup_integration(hass, data=CONFIG_DATA_BAD)
    coordinator = hass.data[DOMAIN][entry.entry_id][COORDINATOR]
    coordinator.data = None

    sensor = NWSAlertSensor(hass, entry, SENSOR_TYPES["state"])
    sensor.hass = hass
    restored_alerts = [{"Event": "Tornado Warning", "ID": "abc"}]
    fake_last_state = State("sensor.nws_alerts_alerts", "1", {"Alerts": restored_alerts})

    with patch.object(
        sensor, "async_get_last_state", new_callable=AsyncMock, return_value=fake_last_state
    ):
        await sensor.async_added_to_hass()

    assert sensor.available is True
    assert sensor.state == 1
    assert sensor.extra_state_attributes["Alerts"] == restored_alerts


async def test_tracker_sensor_unavailable_on_failure(hass, mock_api):
    """Test tracker-mode sensors stay fail-closed while API Status stays available."""
    hass.states.async_set(
        "device_tracker.test_tracker",
        "home",
        {"source_type": "gps", "latitude": 33.4484, "longitude": -112.074},
    )
    tracker_entry = await setup_integration(
        hass,
        data={
            "name": "NWS Tracker",
            "tracker": "device_tracker.test_tracker",
            "interval": 1,
            "timeout": 120,
        },
        version=2,
    )
    tracker_coordinator = hass.data[DOMAIN][tracker_entry.entry_id][COORDINATOR]

    tracker_sensor = NWSAlertSensor(hass, tracker_entry, SENSOR_TYPES["state"])
    tracker_status = NWSAlertStatusBinarySensor(hass, tracker_entry)

    tracker_coordinator.last_update_success = True
    assert tracker_sensor.available is True
    assert tracker_status.available is True
    assert tracker_status.is_on is True

    tracker_coordinator.last_update_success = False
    assert tracker_sensor.available is False
    assert tracker_status.available is True
    assert tracker_status.is_on is False

    # Fixed-location sensor remains available on poll failure
    fixed_entry = await setup_integration(hass)
    fixed_coordinator = hass.data[DOMAIN][fixed_entry.entry_id][COORDINATOR]
    fixed_sensor = NWSAlertSensor(hass, fixed_entry, SENSOR_TYPES["state"])
    fixed_coordinator.last_update_success = False
    assert fixed_sensor.available is True


async def test_expired_alerts_filtered_from_coordinator_data(hass, mock_api):
    """Test expired alerts are dropped from held coordinator data."""
    entry = await setup_integration(hass, data=CONFIG_DATA_BAD)
    coordinator = hass.data[DOMAIN][entry.entry_id][COORDINATOR]
    sensor = NWSAlertSensor(hass, entry, SENSOR_TYPES["state"])

    now = datetime(2026, 7, 19, 12, 0, tzinfo=UTC)
    expired_alert = {
        "Event": "Expired",
        "ID": "1",
        "Expires": "2026-07-19T11:59:59+00:00",
        "Ends": None,
    }
    ends_passed_alert = {
        "Event": "Ends Passed",
        "ID": "2",
        "Expires": "2026-07-19T10:00:00+00:00",
        "Ends": "2026-07-19T11:30:00+00:00",
    }
    expires_passed_ends_ahead = {
        "Event": "Gale Warning",
        "ID": "3",
        "Expires": "2026-07-19T11:00:00+00:00",
        "Ends": "2026-07-19T18:00:00+00:00",
    }
    active_alert = {
        "Event": "Active",
        "ID": "4",
        "Expires": "2026-07-19T13:00:00+00:00",
        "Ends": None,
    }
    missing_expires = {"Event": "No Expires", "ID": "5", "Expires": None, "Ends": None}
    bad_expires = {"Event": "Bad Expires", "ID": "6", "Expires": "not-a-timestamp"}

    coordinator.data = {
        "state": 6,
        "alerts": [
            expired_alert,
            ends_passed_alert,
            expires_passed_ends_ahead,
            active_alert,
            missing_expires,
            bad_expires,
        ],
    }

    with patch("custom_components.nws_alerts.sensor.dt_util.utcnow", return_value=now):
        assert sensor.state == 4
        assert sensor.extra_state_attributes["Alerts"] == [
            expires_passed_ends_ahead,
            active_alert,
            missing_expires,
            bad_expires,
        ]


async def test_expired_alerts_filtered_from_restored_state(hass, mock_api):
    """Test expired alerts are dropped from restored state on boot."""
    entry = await setup_integration(hass, data=CONFIG_DATA_BAD)
    coordinator = hass.data[DOMAIN][entry.entry_id][COORDINATOR]
    coordinator.data = None

    sensor = NWSAlertSensor(hass, entry, SENSOR_TYPES["state"])
    sensor.hass = hass
    now = datetime(2026, 7, 19, 12, 0, tzinfo=UTC)
    restored_alerts = [
        {"Event": "Expired Warning", "ID": "1", "Expires": "2026-07-19T10:00:00+00:00"},
        {"Event": "Active Watch", "ID": "2", "Expires": "2026-07-19T14:00:00+00:00"},
    ]
    fake_last_state = State("sensor.nws_alerts_alerts", "2", {"Alerts": restored_alerts})

    with patch.object(
        sensor, "async_get_last_state", new_callable=AsyncMock, return_value=fake_last_state
    ):
        await sensor.async_added_to_hass()

    with patch("custom_components.nws_alerts.sensor.dt_util.utcnow", return_value=now):
        assert sensor.state == 1
        assert sensor.extra_state_attributes["Alerts"] == [restored_alerts[1]]
