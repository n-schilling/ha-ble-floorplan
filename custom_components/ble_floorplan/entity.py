"""What the entities of a tracker share: the device, and following the trackers of the plan."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from typing import TYPE_CHECKING

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers.device_registry import CONNECTION_BLUETOOTH, DeviceInfo
from homeassistant.helpers.entity import Entity
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import FloorplanCoordinator, TrackerPosition
from .model import Floorplan, Tracker

if TYPE_CHECKING:
    from . import FloorplanConfigEntry

# The integration's own device, with the entities about the scanners
HUB = "hub"
# The entities of a tracker, by the end of their unique id (<tracker key>_<kind>)
TRACKER_KINDS = ("room", "presence", "position_x", "position_y")


def tracker_device(tracker: Tracker) -> DeviceInfo:
    """Return the device of a tracker, which its entities share."""
    return DeviceInfo(
        identifiers={(DOMAIN, tracker.key)}, connections=_connections(tracker), name=tracker.name
    )


class TrackerEntity(CoordinatorEntity[FloorplanCoordinator]):
    """An entity of one tracker, on the tracker's device."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: FloorplanCoordinator, tracker: Tracker, kind: str) -> None:
        """Initialize the entity."""
        super().__init__(coordinator)
        self._key = tracker.key
        self._attr_unique_id = f"{tracker.key}_{kind}"
        self._attr_translation_key = kind
        self._attr_device_info = tracker_device(tracker)

    @property
    def available(self) -> bool:
        """Return False while the tracker is paused: it is not measured, not away."""
        tracker = self.coordinator.plan.tracker(self._key)
        return super().available and not (tracker is not None and tracker.paused)

    @property
    def position(self) -> TrackerPosition | None:
        """Return the computed position of the tracker."""
        return self.coordinator.data.get(self._key)


@callback
def async_follow_trackers(
    entry: FloorplanConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
    create: Callable[[Tracker], Iterable[Entity]],
) -> None:
    """Add the entities of every tracker, now and whenever one is added to the plan.

    A tracker taken off the plan loses its device, and with it its entities,
    through async_sync_devices.
    """
    store = entry.runtime_data.store
    added: set[str] = set()

    @callback
    def _add() -> None:
        # A tracker taken off the plan and put back gets its entities again
        added.intersection_update(t.key for t in store.plan.trackers)
        new = [t for t in store.plan.trackers if t.key not in added]
        added.update(t.key for t in new)
        entities = [entity for tracker in new for entity in create(tracker)]
        if entities:
            async_add_entities(entities)

    _add()
    entry.async_on_unload(store.async_add_listener(_add))


@callback
def async_sync_devices(hass: HomeAssistant, entry_id: str, plan: Floorplan) -> None:
    """Make the devices match the trackers of the plan, and remove what no tracker owns.

    Every tracker has one device with its identifier, its own address and its name;
    a name the user gave the device stays on top of it. Home Assistant finds a device
    by any identifier or connection, so a device must not keep what it no longer is:
    the address a tracker had before it got a new one would pull the next tracker
    with that address onto it. Entities sitting on the device of another tracker
    move to their own; those of trackers no longer on the plan go, and so do
    devices no tracker owns.
    """
    devices = dr.async_get(hass)
    entities = er.async_get(hass)
    trackers = {t.key: t for t in plan.trackers}
    for device in dr.async_entries_for_config_entry(devices, entry_id):
        ours = {i for i in device.identifiers if i[0] == DOMAIN}
        if (DOMAIN, HUB) in ours:
            continue
        keys = sorted(key for _, key in ours if key in trackers)
        if not keys:
            devices.async_remove_device(device.id)
            continue
        # Of several trackers on one device it stays with the one it is named after
        owner = next((trackers[k] for k in keys if trackers[k].name == device.name), None)
        owner = owner or trackers[keys[0]]
        identifiers = (device.identifiers - ours) | {(DOMAIN, owner.key)}
        connections = _connections(owner)
        if (device.identifiers, device.connections, device.name) != (
            identifiers,
            connections,
            owner.name,
        ):
            devices.async_update_device(
                device.id,
                new_identifiers=identifiers,
                new_connections=connections,
                name=owner.name,
            )
    owned = {f"{key}_{kind}": key for key in trackers for kind in TRACKER_KINDS}
    for entity in er.async_entries_for_config_entry(entities, entry_id):
        holder = devices.async_get(entity.device_id) if entity.device_id else None
        if holder is None or (DOMAIN, HUB) in holder.identifiers:
            continue
        if (key := owned.get(entity.unique_id)) is None:
            entities.async_remove(entity.entity_id)
        elif (DOMAIN, key) not in holder.identifiers:
            tracker = trackers[key]
            own = devices.async_get_or_create(
                config_entry_id=entry_id,
                identifiers={(DOMAIN, key)},
                connections=_connections(tracker),
                name=tracker.name,
            )
            entities.async_update_entity(entity.entity_id, device_id=own.id)


def _connections(tracker: Tracker) -> set[tuple[str, str]]:
    """Return the connections of a tracker's device: its fixed address, if it has one."""
    return {(CONNECTION_BLUETOOTH, tracker.address)} if tracker.address else set()
