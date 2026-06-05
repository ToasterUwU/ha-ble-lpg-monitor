"""Config flow for BLE LPG Gauge integration."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.components.bluetooth import (
    BluetoothServiceInfoBleak,
    async_discovered_service_info,
)
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult

from .const import CONF_FULL_LEVEL, DEFAULT_FULL_LEVEL, DOMAIN
from .parser import parse_advertisement

_LOGGER = logging.getLogger(__name__)


class BleLpgGaugeConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for BLE LPG Gauge."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialize the config flow."""
        self._discovery_info: BluetoothServiceInfoBleak | None = None
        self._discovered_devices: dict[str, BluetoothServiceInfoBleak] = {}

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> BleLpgGaugeOptionsFlowHandler:
        """Get the options flow for this handler."""
        return BleLpgGaugeOptionsFlowHandler(config_entry)

    async def async_step_bluetooth(
        self, discovery_info: BluetoothServiceInfoBleak
    ) -> FlowResult:
        """Handle the bluetooth discovery step."""
        await self.async_set_unique_id(discovery_info.address)
        self._abort_if_unique_id_configured()

        # Check if we can parse the data
        parsed = None
        for manufacturer_id, data in discovery_info.manufacturer_data.items():
            parsed = parse_advertisement(manufacturer_id, data)
            if parsed:
                break

        if not parsed:
            return self.async_abort(reason="not_supported")

        self._discovery_info = discovery_info
        return await self.async_step_bluetooth_confirm()

    async def async_step_bluetooth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Confirm discovery."""
        if self._discovery_info is None:
            return self.async_abort(reason="not_supported")

        if user_input is not None:
            return self.async_create_entry(
                title=self._discovery_info.name or self._discovery_info.address,
                data={
                    "address": self._discovery_info.address,
                },
            )

        self._set_confirm_only()
        return self.async_show_form(
            step_id="bluetooth_confirm",
            description_placeholders={
                "name": self._discovery_info.name or self._discovery_info.address
            },
        )

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle the initial step."""
        if user_input is not None:
            address = user_input["address"]
            await self.async_set_unique_id(address, raise_on_progress=False)
            self._abort_if_unique_id_configured()

            discovery_info = self._discovered_devices[address]
            return self.async_create_entry(
                title=discovery_info.name or address,
                data={"address": address},
            )

        # Find all supported devices
        for discovery_info in async_discovered_service_info(self.hass):
            if discovery_info.address in self._discovered_devices:
                continue

            for manufacturer_id, data in discovery_info.manufacturer_data.items():
                if parse_advertisement(manufacturer_id, data):
                    self._discovered_devices[discovery_info.address] = discovery_info
                    break

        if not self._discovered_devices:
            return self.async_abort(reason="no_devices_found")

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required("address"): vol.In(
                        {
                            addr: f"{info.name} ({addr})"
                            for addr, info in self._discovered_devices.items()
                        }
                    )
                }
            ),
        )


class BleLpgGaugeOptionsFlowHandler(config_entries.OptionsFlow):
    """Handle options flow for BLE LPG Gauge."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        """Initialize options flow."""
        self.config_entry = config_entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Manage the options."""
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Optional(
                        CONF_FULL_LEVEL,
                        default=self.config_entry.options.get(
                            CONF_FULL_LEVEL, DEFAULT_FULL_LEVEL
                        ),
                    ): vol.All(vol.Coerce(float), vol.Range(min=1.0, max=100.0)),
                }
            ),
        )
