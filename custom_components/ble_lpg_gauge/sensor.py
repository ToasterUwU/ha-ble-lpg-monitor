"""Sensor platform for BLE LPG Gauge."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.bluetooth import (
    BluetoothScanningMode,
    BluetoothServiceInfoBleak,
    async_register_callback,
)
from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import CONF_FULL_LEVEL, DEFAULT_FULL_LEVEL, DOMAIN
from .parser import BLELPGData, parse_advertisement

_LOGGER = logging.getLogger(__name__)

SENSOR_TYPES: tuple[SensorEntityDescription, ...] = (
    SensorEntityDescription(
        key="level",
        name="Tank Level",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    SensorEntityDescription(
        key="raw_level",
        name="Raw Tank Level",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        entity_registry_enabled_default=True,
    ),
    SensorEntityDescription(
        key="battery",
        name="Battery",
        native_unit_of_measurement=PERCENTAGE,
        device_class=SensorDeviceClass.BATTERY,
        state_class=SensorStateClass.MEASUREMENT,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up BLE LPG Gauge sensors."""
    address = entry.data["address"]

    # Create sensors
    sensors = [LPGGaugeSensor(entry, description) for description in SENSOR_TYPES]
    async_add_entities(sensors)

    @callback
    def _async_bluetooth_callback(
        service_info: BluetoothServiceInfoBleak,
        change: Any,
    ) -> None:
        """Update the sensor from a bluetooth callback."""
        parsed = None
        for manufacturer_id, data in service_info.manufacturer_data.items():
            parsed = parse_advertisement(manufacturer_id, data)
            if parsed:
                break

        if not parsed:
            return

        for sensor in sensors:
            sensor.async_update_data(parsed)

    # Register callback
    entry.async_on_unload(
        async_register_callback(
            hass,
            _async_bluetooth_callback,
            {"address": address},
            BluetoothScanningMode.PASSIVE,
        )
    )


class LPGGaugeSensor(SensorEntity):
    """Representation of a BLE LPG Gauge sensor."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(
        self,
        entry: ConfigEntry,
        description: SensorEntityDescription,
    ) -> None:
        """Initialize the sensor."""
        self.entity_description = description
        self._entry = entry
        self._address = entry.data["address"]
        self._attr_unique_id = f"{self._address}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, self._address)},
            name=entry.title,
            manufacturer="BLE LPG Gauge",
        )
        self._attr_native_value: float | int | None = None

    @callback
    def async_update_data(self, data: BLELPGData) -> None:
        """Update the sensor data."""
        if self.entity_description.key == "level":
            full_level = self._entry.options.get(CONF_FULL_LEVEL, DEFAULT_FULL_LEVEL)
            if data.level is not None:
                # Remap: (raw / full_level) * 100
                mapped_level = (data.level / full_level) * 100.0
                self._attr_native_value = round(min(max(mapped_level, 0.0), 100.0), 1)
        elif self.entity_description.key == "raw_level":
            if data.level is not None:
                self._attr_native_value = data.level
        elif self.entity_description.key == "battery":
            if data.battery is not None:
                self._attr_native_value = data.battery

        if self.hass:
            self.async_write_ha_state()

    @property
    def available(self) -> bool:
        """Return True if entity is available."""
        # For passive BLE, we might want to check if the last update was recent.
        # But for now, we'll just return True if we have a value.
        return self._attr_native_value is not None
