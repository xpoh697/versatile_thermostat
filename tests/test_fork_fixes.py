"""Regression unit tests for fork fixes (Tasks 1, 2, 3)."""

from datetime import datetime, timedelta, timezone
import sys
import types
from unittest.mock import AsyncMock, MagicMock, patch
import pytest


def _make_pkg(name):
    mod = types.ModuleType(name)
    mod.__path__ = []
    return mod


def _ensure_ha_stubs():
    """Provide minimal homeassistant stubs when running outside a full HA test env."""
    if "homeassistant" in sys.modules:
        return

    ha = _make_pkg("homeassistant")
    ha_const = types.ModuleType("homeassistant.const")
    ha_const.STATE_ON = "on"
    ha_const.STATE_OFF = "off"
    ha_const.STATE_HOME = "home"
    ha_const.STATE_NOT_HOME = "not_home"
    ha_const.STATE_IDLE = "idle"
    ha_const.STATE_PAUSED = "paused"
    ha_const.STATE_UNAVAILABLE = "unavailable"
    ha_const.STATE_UNKNOWN = "unknown"
    ha_const.ATTR_ENTITY_ID = "entity_id"
    ha_const.ATTR_SUPPORTED_FEATURES = "supported_features"
    ha_const.ATTR_TEMPERATURE = "temperature"
    ha_const.PRECISION_HALVES = 0.5
    ha_const.PRECISION_TENTHS = 0.1
    ha_const.PRECISION_WHOLE = 1.0
    ha_const.CONF_NAME = "name"
    ha_const.CONF_UNIQUE_ID = "unique_id"
    ha_const.ATTR_UNIT_OF_MEASUREMENT = "unit_of_measurement"
    ha_const.UnitOfPower = types.SimpleNamespace(WATT="W", KILO_WATT="kW")
    ha_const.UnitOfEnergy = types.SimpleNamespace(WATT_HOUR="Wh", KILO_WATT_HOUR="kWh")
    ha_const.UnitOfTime = types.SimpleNamespace(SECONDS="s", MINUTES="min", HOURS="h")
    ha_const.EntityCategory = types.SimpleNamespace(CONFIG="config", DIAGNOSTIC="diagnostic")
    ha_const.EVENT_HOMEASSISTANT_START = "homeassistant_start"
    ha_const.EVENT_HOMEASSISTANT_STARTED = "homeassistant_started"
    ha_const.SERVICE_RELOAD = "reload"
    ha_const.SERVICE_TURN_ON = "turn_on"
    ha_const.SERVICE_TURN_OFF = "turn_off"
    ha_const.Platform = types.SimpleNamespace(
        CLIMATE="climate", SENSOR="sensor", BINARY_SENSOR="binary_sensor",
        NUMBER="number", SELECT="select", SWITCH="switch",
    )

    class _UnitOfTemperature:
        CELSIUS = "°C"
        FAHRENHEIT = "°F"

    ha_const.UnitOfTemperature = _UnitOfTemperature

    ha_core = types.ModuleType("homeassistant.core")

    class _State:
        def __init__(self, entity_id, state, last_changed=None, attributes=None):
            self.entity_id = entity_id
            self.state = state
            self.last_changed = last_changed or datetime.now(timezone.utc)
            self.last_updated = self.last_changed
            self.attributes = attributes or {}

    class _CoreState:
        running = "running"

    ha_core.State = _State
    ha_core.CoreState = _CoreState
    ha_core.HomeAssistant = MagicMock
    ha_core.HomeAssistantError = Exception
    ha_core.CALLBACK_TYPE = MagicMock
    ha_core.Event = MagicMock
    ha_core.Context = MagicMock
    ha_core.ServiceResponse = dict
    ha_core.SupportsResponse = types.SimpleNamespace(NONE="none", OPTIONAL="optional", ONLY="only")
    ha_core.ServiceCall = MagicMock
    ha_core.callback = lambda fn: fn

    ha_config_entries = types.ModuleType("homeassistant.config_entries")
    ha_config_entries.ConfigEntry = MagicMock
    ha_config_entries.ConfigEntryState = types.SimpleNamespace(LOADED="loaded", NOT_LOADED="not_loaded")
    ha_config_entries.ConfigType = dict
    ha_config_entries.ConfigFlow = object
    ha_config_entries.OptionsFlow = object

    ha_def = types.ModuleType("homeassistant.data_entry_flow")
    ha_def.FlowResult = dict

    ha_util = _make_pkg("homeassistant.util")
    ha_util_dt = types.ModuleType("homeassistant.util.dt")
    ha_util_dt.utcnow = lambda: datetime.now(timezone.utc)
    ha_util_dt.now = lambda: datetime.now(timezone.utc)
    ha_util_dt.as_local = lambda d: d
    ha_util_dt.get_time_zone = lambda tz: timezone.utc
    ha_util_dt.utc_from_timestamp = lambda ts: datetime.fromtimestamp(ts, tz=timezone.utc)
    ha_util.dt = ha_util_dt
    ha_util_uc = types.ModuleType("homeassistant.util.unit_conversion")
    ha_util_uc.TemperatureConverter = MagicMock()

    ha_helpers = _make_pkg("homeassistant.helpers")
    ha_helpers_event = types.ModuleType("homeassistant.helpers.event")
    ha_helpers_event.async_call_later = MagicMock(return_value=MagicMock())
    ha_helpers_event.async_track_state_change_event = MagicMock(return_value=MagicMock())
    ha_helpers_event.async_track_time_interval = MagicMock(return_value=MagicMock())
    ha_helpers_event.async_track_point_in_time = MagicMock(return_value=MagicMock())
    ha_helpers_event.EventStateChangedData = dict
    ha_helpers_entity = types.ModuleType("homeassistant.helpers.entity")
    ha_helpers_entity.Entity = object
    ha_helpers_entity.DeviceInfo = dict
    ha_helpers_dr = types.ModuleType("homeassistant.helpers.device_registry")
    ha_helpers_dr.DeviceInfo = dict
    ha_helpers_dr.DeviceEntryType = types.SimpleNamespace(SERVICE="service")
    ha_helpers_dr.async_get = MagicMock()
    ha_helpers_er = types.ModuleType("homeassistant.helpers.entity_registry")
    ha_helpers_er.async_get = MagicMock()
    ha_helpers_er.async_entries_for_config_entry = MagicMock(return_value=[])
    ha_helpers_er.DeletedRegistryEntry = MagicMock
    ha_helpers_er.RegistryEntry = MagicMock
    ha_helpers_template = types.ModuleType("homeassistant.helpers.template")
    ha_helpers_template.Template = MagicMock
    ha_helpers_template.is_template_string = MagicMock(return_value=False)
    ha_helpers_cv = types.ModuleType("homeassistant.helpers.config_validation")
    ha_helpers_cv.boolean = bool
    ha_helpers_cv.positive_int = int
    ha_helpers_cv.string = str
    ha_helpers_selector = MagicMock()
    ha_helpers_selector.SelectOptionDict = dict
    ha_helpers_restore = types.ModuleType("homeassistant.helpers.restore_state")
    ha_helpers_restore.async_get = MagicMock()
    class _RestoreEntity:
        pass

    ha_helpers_restore.RestoreEntity = _RestoreEntity
    ha_helpers_ec = types.ModuleType("homeassistant.helpers.entity_component")
    ha_helpers_ec.EntityComponent = MagicMock()
    ha_helpers_ep = types.ModuleType("homeassistant.helpers.entity_platform")
    ha_helpers_ep.AddEntitiesCallback = MagicMock
    ha_helpers_ir = types.ModuleType("homeassistant.helpers.issue_registry")
    ha_helpers_ir.IssueSeverity = types.SimpleNamespace(WARNING="warning", ERROR="error")
    ha_helpers_ir.async_create_issue = MagicMock()
    ha_helpers_ir.async_delete_issue = MagicMock()
    ha_helpers_storage = types.ModuleType("homeassistant.helpers.storage")
    ha_helpers_storage.Store = lambda *a, **kw: MagicMock()
    ha_helpers_tr = types.ModuleType("homeassistant.helpers.translation")
    ha_helpers_tr.async_get_translations = AsyncMock(return_value={})
    ha_helpers_net = types.ModuleType("homeassistant.helpers.network")
    ha_helpers_net.get_url = MagicMock(return_value="http://localhost:8123")
    ha_helpers_service = types.ModuleType("homeassistant.helpers.service")
    ha_helpers_service.async_register_admin_service = MagicMock()
    ha_helpers_typing = types.ModuleType("homeassistant.helpers.typing")
    ha_helpers_typing.ConfigType = dict
    ha_helpers_typing.UNDEFINED = object()
    ha_helpers.condition = MagicMock()

    ha_exc = types.ModuleType("homeassistant.exceptions")
    ha_exc.HomeAssistantError = Exception
    ha_exc.ServiceValidationError = Exception
    ha_exc.ConfigEntryNotReady = Exception
    ha_exc.ServiceNotFound = Exception
    ha_exc.TemplateError = Exception
    ha_exc.ConditionError = Exception

    ha_comp = _make_pkg("homeassistant.components")
    ha_climate = _make_pkg("homeassistant.components.climate")
    ha_climate.DOMAIN = "climate"
    class _ClimateEntity:
        _entity_component_unrecorded_attributes = frozenset()

        def async_write_ha_state(self):
            pass

    ha_climate.ClimateEntity = _ClimateEntity
    from enum import StrEnum

    class _HVACMode(StrEnum):
        OFF = "off"
        HEAT = "heat"
        COOL = "cool"
        AUTO = "auto"
        FAN_ONLY = "fan_only"
        DRY = "dry"
        HEAT_COOL = "heat_cool"

    class _HVACAction(StrEnum):
        OFF = "off"
        HEATING = "heating"
        IDLE = "idle"
        COOLING = "cooling"
        DRYING = "drying"
        FAN = "fan"

    ha_climate.HVACMode = _HVACMode
    ha_climate.HVACAction = _HVACAction
    ha_climate.ClimateEntityFeature = types.SimpleNamespace(TARGET_TEMPERATURE=1, PRESET_MODE=16, TURN_OFF=128, TURN_ON=256)
    ha_climate.SERVICE_SET_FAN_MODE = "set_fan_mode"
    ha_climate.SERVICE_SET_HUMIDITY = "set_humidity"
    ha_climate.SERVICE_SET_SWING_HORIZONTAL_MODE = "set_swing_horizontal_mode"
    ha_climate.SERVICE_SET_SWING_MODE = "set_swing_mode"
    ha_climate.SERVICE_SET_HVAC_MODE = "set_hvac_mode"
    ha_climate.SERVICE_SET_TEMPERATURE = "set_temperature"
    ha_climate.PRESET_NONE = "none"
    ha_climate.PRESET_ECO = "eco"
    ha_climate.PRESET_COMFORT = "comfort"
    ha_climate.PRESET_BOOST = "boost"
    ha_climate.PRESET_AWAY = "away"
    ha_climate.PRESET_ACTIVITY = "activity"
    ha_climate.ATTR_PRESET_MODE = "preset_mode"
    ha_climate.ATTR_HVAC_MODE = "hvac_mode"
    ha_climate.ATTR_HVAC_ACTION = "hvac_action"
    ha_climate.ATTR_CURRENT_HUMIDITY = "current_humidity"
    ha_climate.ATTR_CURRENT_TEMPERATURE = "current_temperature"
    ha_climate.ATTR_FAN_MODES = "fan_modes"
    ha_climate.ATTR_HVAC_MODES = "hvac_modes"
    ha_climate.ATTR_MAX_TEMP = "max_temp"
    ha_climate.ATTR_MIN_TEMP = "min_temp"
    ha_climate.ATTR_SWING_HORIZONTAL_MODES = "swing_horizontal_modes"
    ha_climate.ATTR_SWING_MODES = "swing_modes"
    ha_climate.ATTR_TARGET_TEMP_STEP = "target_temp_step"
    ha_climate.SERVICE_TURN_ON = "turn_on"
    ha_climate.SERVICE_TURN_OFF = "turn_off"
    ha_climate.ATTR_TARGET_TEMP_HIGH = "target_temp_high"
    ha_climate.ATTR_TARGET_TEMP_LOW = "target_temp_low"
    ha_climate.ATTR_FAN_MODE = "fan_mode"
    ha_climate.ATTR_HUMIDITY = "humidity"
    ha_climate.ATTR_SWING_MODE = "swing_mode"
    ha_climate.ATTR_SWING_HORIZONTAL_MODE = "swing_horizontal_mode"
    sys.modules["homeassistant.components.climate.const"] = ha_climate

    for sub, dom in [
        ("sensor", "sensor"), ("binary_sensor", "binary_sensor"), ("switch", "switch"),
        ("number", "number"), ("select", "select"), ("input_boolean", "input_boolean"),
        ("input_number", "input_number"), ("input_datetime", "input_datetime"), ("input_select", "input_select"),
        ("fan", "fan"), ("humidifier", "humidifier"), ("person", "person"),
        ("recorder", "recorder"), ("lovelace", "lovelace"), ("frontend", "frontend"),
    ]:
        m = types.ModuleType(f"homeassistant.components.{sub}")
        m.DOMAIN = dom
        m.NumberEntity = object
        m.NumberMode = types.SimpleNamespace(BOX="box", SLIDER="slider")
        m.SensorEntity = object
        m.SensorDeviceClass = types.SimpleNamespace(HUMIDITY="humidity", TEMPERATURE="temperature", POWER="power", ENERGY="energy")
        m.BinarySensorEntity = object
        m.BinarySensorDeviceClass = types.SimpleNamespace(WINDOW="window", MOTION="motion", DOOR="door")
        m.SwitchEntity = object
        class _SelectEntity:
            @property
            def current_option(self):
                return getattr(self, "_attr_current_option", None)

            def async_write_ha_state(self):
                pass
        m.SelectEntity = _SelectEntity
        m.SERVICE_SET_VALUE = "set_value"
        m.ATTR_VALUE = "value"
        m.ATTR_MIN = "min"
        m.ATTR_MAX = "max"
        sys.modules[f"homeassistant.components.{sub}"] = m

    ha_http = _make_pkg("homeassistant.components.http")
    ha_http.HomeAssistantView = object
    ha_http_auth = types.ModuleType("homeassistant.components.http.auth")
    ha_http_auth.async_sign_path = MagicMock(return_value="/signed")
    sys.modules["homeassistant.components.http"] = ha_http
    sys.modules["homeassistant.components.http.auth"] = ha_http_auth

    ha_util_hass_dict = types.ModuleType("homeassistant.util.hass_dict")

    class _HassKey(str):
        def __class_getitem__(cls, item):
            return cls

    ha_util_hass_dict.HassKey = _HassKey

    sys.modules.update({
        "homeassistant.util.hass_dict": ha_util_hass_dict,
        "homeassistant": ha,
        "homeassistant.const": ha_const,
        "homeassistant.core": ha_core,
        "homeassistant.config_entries": ha_config_entries,
        "homeassistant.data_entry_flow": ha_def,
        "homeassistant.util": ha_util,
        "homeassistant.util.dt": ha_util_dt,
        "homeassistant.util.unit_conversion": ha_util_uc,
        "homeassistant.helpers": ha_helpers,
        "homeassistant.helpers.event": ha_helpers_event,
        "homeassistant.helpers.entity": ha_helpers_entity,
        "homeassistant.helpers.device_registry": ha_helpers_dr,
        "homeassistant.helpers.entity_registry": ha_helpers_er,
        "homeassistant.helpers.template": ha_helpers_template,
        "homeassistant.helpers.config_validation": ha_helpers_cv,
        "homeassistant.helpers.selector": ha_helpers_selector,
        "homeassistant.helpers.restore_state": ha_helpers_restore,
        "homeassistant.helpers.entity_component": ha_helpers_ec,
        "homeassistant.helpers.entity_platform": ha_helpers_ep,
        "homeassistant.helpers.issue_registry": ha_helpers_ir,
        "homeassistant.helpers.storage": ha_helpers_storage,
        "homeassistant.helpers.translation": ha_helpers_tr,
        "homeassistant.helpers.network": ha_helpers_net,
        "homeassistant.helpers.service": ha_helpers_service,
        "homeassistant.helpers.typing": ha_helpers_typing,
        "homeassistant.helpers.condition": ha_helpers.condition,
        "homeassistant.exceptions": ha_exc,
        "homeassistant.components": ha_comp,
        "homeassistant.components.climate": ha_climate,
    })


_ensure_ha_stubs()

from homeassistant.const import STATE_ON, STATE_OFF, STATE_UNAVAILABLE  # noqa: E402
from homeassistant.core import State  # noqa: E402
from custom_components.versatile_thermostat.cycle_tick_logic import (  # noqa: E402
    UnderlyingCycleState,
    evaluate_need_off,
)
from custom_components.versatile_thermostat.cycle_scheduler import CycleScheduler  # noqa: E402
from custom_components.versatile_thermostat.underlyings import UnderlyingEntity, UnderlyingEntityType  # noqa: E402
from custom_components.versatile_thermostat.auto_tpi_manager import AutoTpiManager  # noqa: E402
from custom_components.versatile_thermostat.feature_central_boiler_manager import FeatureCentralBoilerManager  # noqa: E402
from custom_components.versatile_thermostat.select import CentralCycleMinSelect  # noqa: E402
from custom_components.versatile_thermostat.vtherm_central_api import VersatileThermostatAPI  # noqa: E402
from custom_components.versatile_thermostat.cycle_tick_logic import compute_target_state  # noqa: E402
from custom_components.versatile_thermostat.const import DOMAIN, CONF_NAME, CONF_CYCLE_MIN, CONF_THERMOSTAT_CENTRAL_CONFIG, CONF_THERMOSTAT_TYPE  # noqa: E402
from custom_components.versatile_thermostat.vtherm_hvac_mode import VThermHvacMode_HEAT, VThermHvacMode_OFF  # noqa: E402


# ─────────────────────────────────────────────────────────────────────────────
# Task 1: UnderlyingEntity.last_change preservation across unavailable recovery
# ─────────────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_underlying_last_change_preserved_across_unavailable_recovery():
    """Recovering from unavailable to the same 'on' state must keep original last_change."""
    t_on = datetime(2026, 12, 14, 4, 0, 0, tzinfo=timezone.utc)
    t_unavail = datetime(2026, 12, 14, 4, 16, 28, tzinfo=timezone.utc)
    t_recover = datetime(2026, 12, 14, 4, 16, 38, tzinfo=timezone.utc)

    hass = MagicMock()
    hass.states.get.return_value = State("switch.test_relay", STATE_ON, last_changed=t_on)
    thermostat = MagicMock()
    thermostat.is_initialized = True
    thermostat.hvac_action = "heating"
    thermostat.calculate_hvac_action.return_value = "heating"
    thermostat.is_used_by_central_boiler = False

    with patch("custom_components.versatile_thermostat.underlyings.VersatileThermostatAPI.get_vtherm_api", return_value=MagicMock()):
        under = UnderlyingEntity(hass, thermostat, UnderlyingEntityType.SWITCH, "switch.test_relay")
        under._is_initialized = True
        under._last_valid_change = t_on

        st_on = State("switch.test_relay", STATE_ON, last_changed=t_on)
        st_unavail = State("switch.test_relay", STATE_UNAVAILABLE, last_changed=t_unavail)
        await under._underlying_changed("switch.test_relay", st_unavail, st_on)
        assert under.last_change == t_on

        st_recover = State("switch.test_relay", STATE_ON, last_changed=t_recover)
        await under._underlying_changed("switch.test_relay", st_recover, st_unavail)
        assert under.last_change == t_on

        t_off_check = datetime(2026, 12, 14, 4, 20, 0, tzinfo=timezone.utc)
        under_dt = (t_off_check - under.last_change).total_seconds()
        action, _, _ = evaluate_need_off(
            under_dt=under_dt,
            state_duration=2400.0,
            min_activation=500.0,
            min_deactivation=0.0,
            off_t=1200.0,
            current_t=1200.0,
        )
        assert action == "turn_off"


@pytest.mark.asyncio
async def test_underlying_last_change_updates_if_state_changed_while_unavailable():
    """Recovering from unavailable to a DIFFERENT state (off -> unavailable -> on) must update last_change."""
    t_off = datetime(2026, 12, 14, 4, 0, 0, tzinfo=timezone.utc)
    t_unavail = datetime(2026, 12, 14, 4, 10, 0, tzinfo=timezone.utc)
    t_recover_on = datetime(2026, 12, 14, 4, 11, 0, tzinfo=timezone.utc)

    hass = MagicMock()
    thermostat = MagicMock()
    thermostat.is_initialized = True
    thermostat.hvac_action = "idle"
    thermostat.calculate_hvac_action.return_value = "idle"
    thermostat.is_used_by_central_boiler = False

    with patch("custom_components.versatile_thermostat.underlyings.VersatileThermostatAPI.get_vtherm_api", return_value=MagicMock()):
        under = UnderlyingEntity(hass, thermostat, UnderlyingEntityType.SWITCH, "switch.test_relay")
        under._is_initialized = True
        under._last_valid_change = t_off

        st_off = State("switch.test_relay", STATE_OFF, last_changed=t_off)
        st_unavail = State("switch.test_relay", STATE_UNAVAILABLE, last_changed=t_unavail)
        st_recover_on = State("switch.test_relay", STATE_ON, last_changed=t_recover_on)

        await under._underlying_changed("switch.test_relay", st_unavail, st_off)
        await under._underlying_changed("switch.test_relay", st_recover_on, st_unavail)
        assert under.last_change == t_recover_on


# ─────────────────────────────────────────────────────────────────────────────
# Task 2: CycleScheduler DHW pause, _off_time_sec sync, and HH:00:00 batching
# ─────────────────────────────────────────────────────────────────────────────

def _make_scheduler(cycle_duration_sec=3600):
    hass = MagicMock()
    thermostat = MagicMock()
    thermostat.name = "TestThermo"
    thermostat._cycle_min = cycle_duration_sec // 60
    thermostat._on_time_sec = 1200
    thermostat._off_time_sec = 2400
    thermostat.external_manager.async_on_underlying_power = AsyncMock()
    thermostat.inhibition_manager.is_inhibited = False
    under = MagicMock()
    under.entity_type = UnderlyingEntityType.SWITCH
    under._on_time_sec = 1200
    under._off_time_sec = 2400
    scheduler = CycleScheduler(
        hass=hass,
        thermostat=thermostat,
        underlyings=[under],
        cycle_duration_sec=cycle_duration_sec,
        min_activation_delay=500,
        min_deactivation_delay=0,
    )
    return scheduler, thermostat, under


def test_init_cycle_preserves_dhw_pause_start_when_active():
    """_init_cycle must preserve _dhw_pause_start if DHW is active at cycle start."""
    scheduler, _, _ = _make_scheduler(3600)
    with patch.object(scheduler, "_is_dhw_active", return_value=True), \
         patch.object(scheduler, "_get_time_to_next_boundary", return_value=3600.0):
        scheduler._init_cycle(0.33)
        assert scheduler._dhw_pause_start is not None


def test_flush_dhw_pause_shifts_off_t_and_syncs_off_time_sec():
    """_flush_dhw_pause must shift state.off_t and sync underlying._off_time_sec and thermostat._off_time_sec."""
    scheduler, thermostat, under = _make_scheduler(3600)
    scheduler._cycle_start_time = 1000.0
    state = UnderlyingCycleState(under, 0.0)
    state.on_t = 0.0
    state.on_time = 1200.0
    state.off_t = 1200.0
    scheduler._states = [state]
    scheduler._dhw_pause_start = 1000.0

    scheduler._flush_dhw_pause(now=1600.0, still_active=False)

    assert state.off_t == 1800.0
    assert under._off_time_sec == 1800
    assert thermostat._off_time_sec == 1800
    assert scheduler._dhw_pause_start is None
    thermostat.update_custom_attributes.assert_called_once()


@pytest.mark.asyncio
async def test_on_master_cycle_end_batches_state_writes():
    """_on_master_cycle_end must wrap energy increment and start_cycle in state write batch."""
    scheduler, thermostat, _ = _make_scheduler(3600)
    scheduler._tick_unsub = MagicMock()
    scheduler._current_hvac_mode = "heat"
    scheduler._current_on_percent = 0.3

    call_order = []
    thermostat.begin_state_write_batch.side_effect = lambda: call_order.append("begin")
    thermostat.incremente_energy.side_effect = lambda: call_order.append("energy")
    thermostat.end_state_write_batch.side_effect = lambda: call_order.append("end")

    async def fake_start_cycle(*args, **kwargs):
        call_order.append("start_cycle")

    with patch.object(scheduler, "start_cycle", side_effect=fake_start_cycle):
        await scheduler._on_master_cycle_end(None)

    assert call_order == ["begin", "energy", "start_cycle", "end"]


@pytest.mark.asyncio
async def test_central_boiler_dhw_listener_notifies_schedulers():
    """FeatureCentralBoilerManager._on_dhw_state_changed must call scheduler.on_dhw_state_changed."""
    hass = MagicMock()
    mock_scheduler = MagicMock()
    mock_scheduler.on_dhw_state_changed = AsyncMock()
    mock_entity = MagicMock()
    mock_entity.cycle_scheduler = mock_scheduler
    mock_component = MagicMock()
    mock_component.entities = [mock_entity]
    hass.data = {"climate": mock_component}

    mgr = FeatureCentralBoilerManager(hass, MagicMock())
    event = MagicMock()
    event.data = {"new_state": State("binary_sensor.dhw", STATE_ON)}
    await mgr._on_dhw_state_changed(event)

    mock_scheduler.on_dhw_state_changed.assert_awaited_once_with(True)


# ─────────────────────────────────────────────────────────────────────────────
# Task 3: Auto-TPI consecutive_short_cycles & 20/30/60 min wall-clock alignment
# ─────────────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_auto_tpi_tracks_consecutive_short_cycles_and_resets():
    """3+ consecutive cycle_too_short completions must set cycle_too_short_warning and reset on valid cycle."""
    hass = MagicMock()
    mgr = AutoTpiManager(
        hass=hass,
        config_entry=MagicMock(entry_id="test_entry"),
        unique_id="test_uid",
        name="3rd_thermo",
        cycle_min=60,
    )
    mgr._store.async_save = AsyncMock()
    mgr.state.autolearn_enabled = True
    mgr.state.current_cycle_params = {"on_time_sec": 300, "off_time_sec": 3300, "on_percent": 0.08, "hvac_mode": "heat"}

    now = datetime(2026, 12, 14, 17, 10, 0, tzinfo=timezone.utc)
    for expected_count in (1, 2, 3):
        mgr.state.cycle_active = True
        mgr.state.cycle_start_date = now - timedelta(minutes=10)
        with patch("homeassistant.util.dt.now", return_value=now):
            await mgr.on_cycle_completed(e_eff=0.08)
        assert mgr.state.last_learning_status == "cycle_too_short"
        assert mgr._consecutive_short_cycles == expected_count

    filtered = mgr.get_filtered_state()
    assert filtered["consecutive_short_cycles"] == 3
    assert filtered["cycle_too_short_warning"] is True

    # Valid 60-min cycle resets counter
    mgr.state.cycle_active = True
    mgr.state.cycle_start_date = now - timedelta(minutes=60)
    with patch("homeassistant.util.dt.now", return_value=now), \
         patch.object(mgr, "_should_learn", return_value=False):
        await mgr.on_cycle_completed(e_eff=0.5)
    assert mgr._consecutive_short_cycles == 0
    assert "cycle_too_short_warning" not in mgr.get_filtered_state()


def test_wall_clock_boundary_alignment_20_30_60():
    """20, 30, and 60 min cycles all align at HH:00:00."""
    for cycle_min in (20, 30, 60):
        scheduler, _, _ = _make_scheduler(cycle_min * 60)
        dt_top = datetime(2026, 12, 14, 17, 0, 0, tzinfo=timezone.utc)
        with patch("homeassistant.util.dt.now", return_value=dt_top):
            rem = scheduler._get_time_to_next_boundary()
            assert rem == float(cycle_min * 60)

        dt_mid = datetime(2026, 12, 14, 17, 15, 0, tzinfo=timezone.utc)
        with patch("homeassistant.util.dt.now", return_value=dt_mid):
            rem_mid = scheduler._get_time_to_next_boundary()
            expected = {20: 300.0, 30: 900.0, 60: 2700.0}[cycle_min]
            assert rem_mid == expected


# ─────────────────────────────────────────────────────────────────────────────
# Dynamic Central cycle_min switching tests
# ─────────────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_dynamic_cycle_min_60_to_120_even_and_odd_hours():
    """60 -> 120 keeps running cycle, computes old e_eff at 60m, and aligns to even hours."""
    scheduler, thermostat, under = _make_scheduler(3600)
    scheduler._tick_unsub = MagicMock()
    scheduler._cycle_end_unsub = MagicMock()
    scheduler._current_hvac_mode = VThermHvacMode_HEAT
    scheduler._current_on_percent = 0.25
    scheduler._set_active_cycle(VThermHvacMode_HEAT, 900, 2700, 0.25)
    scheduler._cycle_start_time = 1000.0
    scheduler._penalty = 0.0
    thermostat._cycle_min = 60
    thermostat.auto_tpi_manager = MagicMock(_cycle_min=60)
    under.turn_on = AsyncMock(return_value=True)
    under.turn_off = AsyncMock(return_value=True)
    under.is_device_active = False
    under.is_on_part_running = False
    under.last_change = None

    # Start real 60m cycle at 13:00:00
    dt_start = datetime(2026, 12, 15, 13, 0, 0, tzinfo=timezone.utc)
    with patch("homeassistant.util.dt.now", return_value=dt_start), \
         patch("time.time", return_value=1000.0):
        await scheduler.start_cycle(VThermHvacMode_HEAT, 0.25, force=True)

    # Queue 120 min while cycle is running: must NOT interrupt current 60m cycle
    scheduler.set_pending_cycle_duration(120)
    assert scheduler._cycle_duration_sec == 3600.0
    assert scheduler.pending_cycle_min == 120
    assert thermostat._cycle_min == 60

    recorded_e_eff = []

    async def on_end(e_eff, elapsed_ratio, **kwargs):
        # Verify old cycle_duration_sec (3600) was used for e_eff!
        recorded_e_eff.append((e_eff, scheduler._cycle_duration_sec))

    scheduler.register_cycle_end_callback(on_end)

    # Case A: Boundary at even hour (14:00:00)
    dt_even = datetime(2026, 12, 15, 14, 0, 0, tzinfo=timezone.utc)
    with patch("homeassistant.util.dt.now", return_value=dt_even), \
         patch("time.time", return_value=4600.0):
        await scheduler.start_cycle(VThermHvacMode_HEAT, 0.25, force=True, _from_cycle_end=True)

    assert recorded_e_eff[0][1] == 3600.0
    assert abs(recorded_e_eff[0][0] - 0.25) < 1e-6
    assert scheduler._cycle_duration_sec == 7200.0
    assert scheduler.pending_cycle_min is None
    assert thermostat._cycle_min == 120
    assert thermostat.auto_tpi_manager._cycle_min == 120
    assert thermostat._on_time_sec == 1800  # 25% of 120m = 30m
    assert thermostat._off_time_sec == 5400

    # Case B: Boundary at odd hour (13:00:00) -> waits until 14:00 without turning on when on_time <= 3600s
    scheduler2, thermo2, _ = _make_scheduler(3600)
    scheduler2._tick_unsub = MagicMock()
    scheduler2._cycle_end_unsub = MagicMock()
    scheduler2._current_hvac_mode = VThermHvacMode_HEAT
    scheduler2._current_on_percent = 0.25
    scheduler2.set_pending_cycle_duration(120)

    dt_odd = datetime(2026, 12, 15, 13, 0, 0, tzinfo=timezone.utc)
    with patch("homeassistant.util.dt.now", return_value=dt_odd):
        rem = scheduler2._get_time_to_next_boundary()
        # Simulate applying pending at 13:00
        scheduler2._apply_cycle_duration(7200.0, recalculate_idle=False)
        rem_after = scheduler2._get_time_to_next_boundary()
        assert rem == 3600.0
        assert rem_after == 3600.0
        elapsed = (7200.0 - rem_after) % 7200.0
        assert elapsed == 3600.0
        target_is_on, _, _ = compute_target_state(0.0, 1800.0, elapsed, 7200.0)
        assert target_is_on is False


@pytest.mark.asyncio
async def test_dynamic_cycle_min_120_to_60_recalculates_with_min_activation():
    """120 -> 60 recalculates on_time_sec/off_time_sec and applies minimal_activation_delay."""
    scheduler, thermostat, under = _make_scheduler(7200)
    scheduler._tick_unsub = MagicMock()
    scheduler._cycle_end_unsub = MagicMock()
    scheduler._current_hvac_mode = VThermHvacMode_HEAT
    scheduler._current_on_percent = 0.10  # 720s (>500s) at 120m, 360s (<500s -> 0s) at 60m
    under.is_device_active = False
    under.turn_off = AsyncMock(return_value=True)

    scheduler.set_pending_cycle_duration(60)
    assert scheduler.pending_cycle_min == 60

    dt_even = datetime(2026, 12, 15, 14, 0, 0, tzinfo=timezone.utc)
    with patch("homeassistant.util.dt.now", return_value=dt_even):
        await scheduler.start_cycle(VThermHvacMode_HEAT, 0.10, force=True, _from_cycle_end=True)

    assert scheduler._cycle_duration_sec == 3600.0
    assert thermostat._cycle_min == 60
    assert thermostat._on_time_sec == 0
    assert thermostat._off_time_sec == 3600


def test_dynamic_cycle_min_off_vs_zero_on_percent():
    """When HVAC is OFF, cycle_min applies immediately; when HEAT with on_percent=0 running, it queues."""
    # 1. Thermostat OFF -> applies immediately
    sched_off, thermo_off, _ = _make_scheduler(3600)
    sched_off._current_hvac_mode = VThermHvacMode_OFF
    sched_off.set_pending_cycle_duration(120)
    assert sched_off._cycle_duration_sec == 7200.0
    assert thermo_off._cycle_min == 120
    assert sched_off.pending_cycle_min is None

    # 2. Thermostat HEAT with on_percent=0 (cycle_end_unsub active) -> queues for boundary
    sched_zero, thermo_zero, _ = _make_scheduler(3600)
    sched_zero._current_hvac_mode = VThermHvacMode_HEAT
    sched_zero._current_on_percent = 0.0
    sched_zero._cycle_end_unsub = MagicMock()  # cycle running in 0% branch
    sched_zero.set_pending_cycle_duration(120)
    assert sched_zero._cycle_duration_sec == 3600.0
    assert thermo_zero._cycle_min == 60
    assert sched_zero.pending_cycle_min == 120


@pytest.mark.asyncio
async def test_central_cycle_min_select_restore_and_isolation():
    """CentralCycleMinSelect restores persisted option and only updates VTherms with use_main_central_config=True."""
    hass = MagicMock()
    hass.data = {DOMAIN: {}}
    api = VersatileThermostatAPI.get_vtherm_api(hass)

    vtherm_central = MagicMock()
    vtherm_central.device_info = {"model": DOMAIN}
    vtherm_central.use_main_central_config = True

    vtherm_custom = MagicMock()
    vtherm_custom.device_info = {"model": DOMAIN}
    vtherm_custom.use_main_central_config = False

    comp = MagicMock()
    comp.entities = [vtherm_central, vtherm_custom]
    hass.data["climate"] = comp

    sel = CentralCycleMinSelect(
        hass,
        "central_id",
        "Central configuration",
        {CONF_NAME: "Central configuration", CONF_CYCLE_MIN: 60, CONF_THERMOSTAT_TYPE: CONF_THERMOSTAT_CENTRAL_CONFIG},
    )
    assert sel._attr_unique_id == "central_configuration_cycle_min"
    assert sel._attr_options == ["30", "60", "90", "120"]
    assert sel._attr_current_option == "60"

    # Simulate RestoreEntity returning "120" on restart
    sel.async_get_last_state = AsyncMock(return_value=State("select.central_configuration_cycle_min", "120"))
    with patch("custom_components.versatile_thermostat.select.SelectEntity.async_added_to_hass", new=AsyncMock(), create=True):
        await sel.async_added_to_hass()

    assert sel._attr_current_option == "120"
    assert api.central_cycle_min == 120
    vtherm_central.set_pending_cycle_duration.assert_called_once_with(120)
    vtherm_custom.set_pending_cycle_duration.assert_not_called()

    # Change option to "30"
    await sel.async_select_option("30")
    assert sel._attr_current_option == "30"
    assert api.central_cycle_min == 30
    vtherm_central.set_pending_cycle_duration.assert_called_with(30)
    vtherm_custom.set_pending_cycle_duration.assert_not_called()
