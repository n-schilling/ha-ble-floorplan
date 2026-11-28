"""BLE Floorplan: Bluetooth trackers placed on a floor plan by trilateration over the scanners."""

from __future__ import annotations

from dataclasses import dataclass

import probatio

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EVENT_HOMEASSISTANT_STOP, Platform
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .calibration import CalibrationStore
from .catalog import remove_tracker
from .const import (
    CALIBRATION_STORAGE_KEY,
    CALIBRATION_STORAGE_VERSION,
    COVERAGE_STORAGE_KEY,
    DOMAIN,
    HISTORY_STORAGE_KEY,
    QUALITY_STORAGE_KEY,
    STORAGE_KEY,
    STORAGE_VERSION,
)
from .coordinator import FloorplanCoordinator
from .coverage import CoverageStore
from .entity import HUB, async_sync_devices
from .frontend import (
    async_about,
    async_register_frontend,
    async_register_panel,
    async_remove_resource,
    async_unload_card,
    async_unregister_panel,
)
from .history import HistoryStore
from .issues import DATA_ISSUES, async_check_trackers
from .quality import QualityTracker
from .store import FloorplanStore
from .websocket import async_rebind_subscriptions, async_register_websocket

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.DEVICE_TRACKER,
    Platform.SENSOR,
]


@dataclass(slots=True)
class RuntimeData:
    """What the entities and the WebSocket commands share."""

    store: FloorplanStore
    calibration: CalibrationStore
    history: HistoryStore
    coverage: CoverageStore
    coordinator: FloorplanCoordinator
    # Shown at the bottom of the page: the version, and the commit of a test deployment
    about: dict[str, str | None]


type FloorplanConfigEntry = ConfigEntry[RuntimeData]


async def async_setup_entry(hass: HomeAssistant, entry: FloorplanConfigEntry) -> bool:
    """Set up the floor plan: load it, start the engine, serve the card and the panel."""
    store = FloorplanStore(hass)
    calibration = CalibrationStore(hass)
    history = HistoryStore(hass)
    coverage = CoverageStore(hass)
    quality = QualityTracker(hass)
    key = STORAGE_KEY
    try:
        await store.async_load()
        key = CALIBRATION_STORAGE_KEY
        await calibration.async_load()
        key = HISTORY_STORAGE_KEY
        await history.async_load(dt_util.utcnow().timestamp(), store.plan.settings.history_days)
        key = COVERAGE_STORAGE_KEY
        await coverage.async_load(dt_util.utcnow().timestamp(), store.plan.settings.history_days)
        key = QUALITY_STORAGE_KEY
        await quality.async_load(dt_util.utcnow().timestamp(), store.plan.settings.quality_hours)
    except probatio.Invalid as err:
        # Nothing is replaced: the file stays as it is for a look or a repair by hand
        raise ConfigEntryError(
            translation_domain=DOMAIN,
            translation_key="invalid_storage",
            translation_placeholders={"file": f".storage/{key}", "error": str(err)},
        ) from err
    coordinator = FloorplanCoordinator(hass, entry, store, calibration, history, coverage, quality)
    entry.runtime_data = RuntimeData(
        store, calibration, history, coverage, coordinator, await async_about(hass)
    )
    kept_days = store.plan.settings.history_days

    @callback
    def _prune() -> None:
        """Drop the days a shorter timeline no longer keeps, from it and the coverage; only when the days change."""
        nonlocal kept_days
        if (days := store.plan.settings.history_days) == kept_days:
            return
        kept_days = days
        now = dt_util.utcnow().timestamp()
        entry.async_create_task(hass, history.async_prune(now, days))
        entry.async_create_task(hass, coverage.async_prune(now, days))

    @callback
    def _stop(event: Event) -> None:
        history.close(dt_util.utcnow().timestamp())
        coverage.close()

    @callback
    def _plan_changed() -> None:
        """The devices follow the trackers (gone, renamed, new address); a missing device is a repair issue."""
        async_sync_devices(hass, entry.entry_id, store.plan)
        async_check_trackers(hass, entry.entry_id, store.plan)

    @callback
    def _device_changed(event: Event[dr.EventDeviceRegistryUpdatedData]) -> None:
        async_check_trackers(hass, entry.entry_id, store.plan)

    entry.async_on_unload(store.async_add_listener(_prune))
    entry.async_on_unload(store.async_add_listener(_plan_changed))
    entry.async_on_unload(hass.bus.async_listen(dr.EVENT_DEVICE_REGISTRY_UPDATED, _device_changed))
    entry.async_on_unload(hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, _stop))
    # Before the platforms: their entities find their devices by identifier and address
    async_sync_devices(hass, entry.entry_id, store.plan)
    await coordinator.async_config_entry_first_refresh()
    await async_register_frontend(hass)
    await async_register_panel(hass)
    async_register_websocket(hass)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    async_check_trackers(hass, entry.entry_id, store.plan)
    # Cards and pages subscribed before a reload follow to this coordinator
    async_rebind_subscriptions(hass, entry.runtime_data)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: FloorplanConfigEntry) -> bool:
    """Unload the entry, ending a calibration run and the tracks; the card and the page stay served until the next restart.

    A run that a reload ends saves the tracker's values, as a stop on the page does.
    """
    if entry.runtime_data.calibration.active is not None:
        await entry.runtime_data.coordinator.async_stop_calibration()
    await entry.runtime_data.history.async_close(dt_util.utcnow().timestamp())
    await entry.runtime_data.coverage.async_close()
    await entry.runtime_data.coordinator.quality.async_save()
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_config_entry_device(
    hass: HomeAssistant, entry: FloorplanConfigEntry, device: dr.DeviceEntry
) -> bool:
    """Delete a tracker's device in Home Assistant: the tracker leaves the plan, as on the page.

    The calibration runs of the tracker stay, as when it is taken off on the page.
    The integration's own device stays.
    """
    if (DOMAIN, HUB) in device.identifiers:
        return False
    store = entry.runtime_data.store
    plan = store.plan
    for domain, key in device.identifiers:
        if domain == DOMAIN and plan.tracker(key) is not None:
            plan = remove_tracker(plan, key)
    if plan is not store.plan:
        # Saved after Home Assistant took the device off, which the plan's listeners would do too
        entry.async_create_task(hass, store.async_save(plan))
    return True


async def async_remove_entry(hass: HomeAssistant, entry: FloorplanConfigEntry) -> None:
    """Remove the panel, the dashboard resource, the stored floor plan, the calibration runs, the timeline, the coverage, the scanner quality and the repair issues with the entry."""
    async_unregister_panel(hass)
    async_unload_card(hass)
    # Home Assistant removes the entry's repair issues itself
    hass.data.pop(DATA_ISSUES, None)
    await async_remove_resource(hass)
    store: Store[dict[str, object]] = Store(hass, STORAGE_VERSION, STORAGE_KEY)
    await store.async_remove()
    calibration: Store[dict[str, object]] = Store(
        hass, CALIBRATION_STORAGE_VERSION, CALIBRATION_STORAGE_KEY
    )
    await calibration.async_remove()
    await HistoryStore(hass).async_remove()
    await CoverageStore(hass).async_remove()
    await QualityTracker(hass).async_remove()
