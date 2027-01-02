# pylint: disable=unused-argument

"""Implements the VersatileThermostat select component"""

import logging
from vtherm_api.log_collector import get_vtherm_logger

from homeassistant.core import HomeAssistant, callback
from homeassistant.const import EntityCategory

from homeassistant.components.select import SelectEntity
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.restore_state import RestoreEntity
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from custom_components.versatile_thermostat.base_thermostat import (
    ConfigData,
)

from custom_components.versatile_thermostat.vtherm_central_api import VersatileThermostatAPI

from .const import (
    DOMAIN,
    DEVICE_MANUFACTURER,
    CONF_NAME,
    CONF_THERMOSTAT_TYPE,
    CONF_THERMOSTAT_CENTRAL_CONFIG,
    CONF_THERMOSTAT_CENTRAL_CONFIG,
    CONF_CYCLE_MIN,
    CENTRAL_MODE_AUTO,
    CENTRAL_MODES,
    CENTRAL_CYCLE_MIN_OPTIONS,
    overrides,
)
from .commons import write_event_log

_LOGGER = get_vtherm_logger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the VersatileThermostat selects with config flow."""
    unique_id = entry.entry_id
    name = entry.data.get(CONF_NAME)
    _LOGGER.debug("%s - Calling async_setup_entry entry=%s, data=%s", name, entry.entry_id, entry.data)
    vt_type = entry.data.get(CONF_THERMOSTAT_TYPE)

    entities = []

    if vt_type == CONF_THERMOSTAT_CENTRAL_CONFIG:
        entities.append(CentralModeSelect(hass, unique_id, name, entry.data))
        entities.append(CentralCycleMinSelect(hass, unique_id, name, entry.data))

    if entities:
        async_add_entities(entities, True)


class CentralModeSelect(SelectEntity, RestoreEntity):
    """Representation of the central mode choice"""

    def __init__(self, hass: HomeAssistant, unique_id: str, name: str, entry_infos: ConfigData):
        """Initialize the energy sensor"""
        self._config_id = unique_id
        self._device_name = entry_infos.get(CONF_NAME)
        self._attr_name = "Central Mode"
        self._attr_unique_id = "central_mode"
        self._attr_options = CENTRAL_MODES
        self._attr_current_option = CENTRAL_MODE_AUTO

    @property
    def icon(self) -> str:
        return "mdi:form-select"

    @property
    def device_info(self) -> DeviceInfo:
        """Return the device info."""
        return DeviceInfo(
            entry_type=None,
            identifiers={(DOMAIN, self._config_id)},
            name=self._device_name,
            manufacturer=DEVICE_MANUFACTURER,
            model=DOMAIN,
        )

    @callback
    def async_entity_id_changed(self, old_entity_id: str) -> None:
        """Let Home Assistant change the entity_id in place: nothing here is keyed on it."""
        super().async_entity_id_changed(old_entity_id)

    @overrides
    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()

        old_state = await self.async_get_last_state()
        _LOGGER.debug("%s - Calling async_added_to_hass old_state is %s", self, old_state)
        if old_state is not None:
            self._attr_current_option = old_state.state

        api: VersatileThermostatAPI = VersatileThermostatAPI.get_vtherm_api(self.hass)
        api.register_central_mode_select(self)

    @overrides
    async def async_select_option(self, option: str) -> None:
        """Change the selected option."""
        old_option = self._attr_current_option

        if option == old_option:
            return

        if option in CENTRAL_MODES:
            write_event_log(_LOGGER, self, f"Central mode is being changed from {old_option} to {option}")
            self._attr_current_option = option
            self.async_write_ha_state()
            self.hass.async_create_task(
                self.notify_central_mode_change(old_central_mode=old_option),
                f"central mode propagation to {option}",
            )

    @overrides
    def select_option(self, option: str) -> None:
        """Change the selected option"""
        # Update the VTherms which have temperature in central config
        self.hass.create_task(self.async_select_option(option))

    async def notify_central_mode_change(self, old_central_mode: str | None = None):
        """Notify all VTherm that the central_mode have change"""
        api: VersatileThermostatAPI = VersatileThermostatAPI.get_vtherm_api(self.hass)
        # Update all VTherm states
        await api.notify_central_mode_change(old_central_mode)

    def __str__(self) -> str:
        return f"VersatileThermostat-{self.name}"


class CentralCycleMinSelect(SelectEntity, RestoreEntity):
    """Representation of the central cycle duration (cycle_min) selector."""

    _attr_has_entity_name = True

    def __init__(self, hass: HomeAssistant, unique_id: str, name: str, entry_infos: ConfigData):
        """Initialize the central cycle_min select entity."""
        self.hass = hass
        self._config_id = unique_id
        self._device_name = entry_infos.get(CONF_NAME)
        self._attr_name = "Cycle Min"
        self._attr_unique_id = "central_configuration_cycle_min"
        self._attr_translation_key = "central_configuration_cycle_min"
        self._attr_entity_category = EntityCategory.CONFIG
        self._attr_options = CENTRAL_CYCLE_MIN_OPTIONS

        raw_cycle = entry_infos.get(CONF_CYCLE_MIN, 60)
        try:
            target = int(float(raw_cycle))
            default_opt = min(CENTRAL_CYCLE_MIN_OPTIONS, key=lambda o: abs(int(o) - target))
        except (ValueError, TypeError):
            default_opt = "60"
        self._attr_current_option = default_opt

    @property
    def icon(self) -> str:
        return "mdi:timer-cog-outline"

    @property
    def device_info(self) -> DeviceInfo:
        """Return the device info."""
        return DeviceInfo(
            entry_type=None,
            identifiers={(DOMAIN, self._config_id)},
            name=self._device_name,
            manufacturer=DEVICE_MANUFACTURER,
            model=DOMAIN,
        )

    @overrides
    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()

        old_state = await self.async_get_last_state()
        _LOGGER.debug("%s - Calling async_added_to_hass old_state is %s", self, old_state)
        if old_state is not None and old_state.state in CENTRAL_CYCLE_MIN_OPTIONS:
            self._attr_current_option = old_state.state

        api: VersatileThermostatAPI = VersatileThermostatAPI.get_vtherm_api(self.hass)
        api.register_central_cycle_min_select(self)
        await api.notify_central_cycle_min_change()

    @overrides
    async def async_select_option(self, option: str) -> None:
        """Change the selected cycle_min option."""
        old_option = self._attr_current_option
        if option == old_option or option not in CENTRAL_CYCLE_MIN_OPTIONS:
            return

        write_event_log(_LOGGER, self, f"Central cycle_min is being changed from {old_option} to {option}")
        self._attr_current_option = option
        if self.hass is not None:
            self.async_write_ha_state()
            api: VersatileThermostatAPI = VersatileThermostatAPI.get_vtherm_api(self.hass)
            await api.notify_central_cycle_min_change()

    @overrides
    def select_option(self, option: str) -> None:
        """Change the selected option synchronously."""
        if self.hass is not None:
            self.hass.create_task(self.async_select_option(option))

    def __str__(self) -> str:
        return f"VersatileThermostat-{self.name}"
