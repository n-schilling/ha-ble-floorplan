"""The devices follow the trackers: one device per tracker, with only its own address."""

from __future__ import annotations

from collections.abc import Callable
import copy
from typing import Any

import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.typing import WebSocketGenerator

from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers.device_registry import CONNECTION_BLUETOOTH
from homeassistant.setup import async_setup_component

from custom_components.ble_floorplan.const import (
    DOMAIN,
    WS_ADD_TRACKER,
    WS_GET_FLOORPLAN,
    WS_REMOVE_TRACKER,
    WS_SET_FLOORPLAN,
)
from custom_components.ble_floorplan.entity import HUB
from custom_components.ble_floorplan.model import Floorplan

from . import FLOORPLAN, TAG
from .conftest import ScannerDevices

NEW_TAG = "AA:BB:CC:DD:EE:11"


def _device(registry: dr.DeviceRegistry, entry: MockConfigEntry, key: str) -> dr.DeviceEntry:
    device = registry.async_get_device_by_identifier((DOMAIN, key), entry.entry_id)
    assert device is not None
    return device


async def test_new_address_then_old_address_again(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    device_registry: dr.DeviceRegistry,
    entity_registry: er.EntityRegistry,
) -> None:
    """A tracker that gets a new address leaves the old one behind; a tracker with the old one gets a device of its own.

    Home Assistant finds a device by any of its connections. Had the device kept
    the old address, the second tracker would have landed on the first one's device.
    """
    client = await hass_ws_client(hass)
    tag_device = _device(device_registry, entry, "tag")
    await client.send_json_auto_id({"type": WS_GET_FLOORPLAN})
    plan = (await client.receive_json())["result"]["floorplan"]
    tag = next(t for t in plan["trackers"] if t["key"] == "tag")
    tag["address"] = NEW_TAG
    await client.send_json_auto_id({"type": WS_SET_FLOORPLAN, "floorplan": plan})
    assert (await client.receive_json())["success"]
    await hass.async_block_till_done()

    device = _device(device_registry, entry, "tag")
    assert device.id == tag_device.id
    assert device.connections == {(CONNECTION_BLUETOOTH, NEW_TAG)}
    assert device.identifiers == {(DOMAIN, "tag")}

    await client.send_json_auto_id({"type": WS_ADD_TRACKER, "address": TAG, "name": "Tag"})
    msg = await client.receive_json()
    assert msg["success"], msg
    lost = msg["result"]["key"]
    assert lost != "tag"
    await hass.async_block_till_done()
    lost_device = _device(device_registry, entry, lost)
    assert lost_device.id != tag_device.id
    assert lost_device.connections == {(CONNECTION_BLUETOOTH, TAG)}
    assert _device(device_registry, entry, "tag").identifiers == {(DOMAIN, "tag")}
    room = entity_registry.async_get_entity_id("sensor", DOMAIN, f"{lost}_room")
    assert room is not None
    assert entity_registry.async_get(room).device_id == lost_device.id  # type: ignore[union-attr]

    await client.send_json_auto_id({"type": WS_REMOVE_TRACKER, "key": lost})
    assert (await client.receive_json())["success"]
    await hass.async_block_till_done()
    assert device_registry.async_get(lost_device.id) is None
    assert entity_registry.async_get_entity_id("sensor", DOMAIN, f"{lost}_room") is None
    device = _device(device_registry, entry, "tag")
    assert device.identifiers == {(DOMAIN, "tag")}
    assert entity_registry.async_get_entity_id("sensor", DOMAIN, "tag_room") == "sensor.tag_room"


async def test_leftovers_cleaned_at_setup(
    hass: HomeAssistant,
    bluetooth: None,
    storage: dict[str, Any],
    clock: Callable[[float], None],
    scanner_devices: ScannerDevices,
    config_entry: MockConfigEntry,
    device_registry: dr.DeviceRegistry,
    entity_registry: er.EntityRegistry,
) -> None:
    """A device from before keeps only its own tracker and address; entities of a gone tracker on it go too."""
    config_entry.add_to_hass(hass)
    device = device_registry.async_get_or_create(
        config_entry_id=config_entry.entry_id,
        identifiers={(DOMAIN, "tag"), (DOMAIN, "gone")},
        connections={(CONNECTION_BLUETOOTH, TAG), (CONNECTION_BLUETOOTH, NEW_TAG)},
        name="Gone",
    )
    entity_registry.async_get_or_create(
        "sensor", DOMAIN, "gone_room", config_entry=config_entry, device_id=device.id
    )
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    device = _device(device_registry, config_entry, "tag")
    assert device.identifiers == {(DOMAIN, "tag")}
    assert device.connections == {(CONNECTION_BLUETOOTH, TAG)}
    assert device.name == "Tag"
    assert entity_registry.async_get_entity_id("sensor", DOMAIN, "gone_room") is None
    room = entity_registry.async_get_entity_id("sensor", DOMAIN, "tag_room")
    assert room is not None
    assert entity_registry.async_get(room).device_id == device.id  # type: ignore[union-attr]


async def test_two_trackers_on_one_device_split(
    hass: HomeAssistant,
    bluetooth: None,
    storage: dict[str, Any],
    clock: Callable[[float], None],
    scanner_devices: ScannerDevices,
    config_entry: MockConfigEntry,
    device_registry: dr.DeviceRegistry,
    entity_registry: er.EntityRegistry,
) -> None:
    """Two trackers merged onto one device: it stays with the one it is named after, the other gets its own."""
    config_entry.add_to_hass(hass)
    device = device_registry.async_get_or_create(
        config_entry_id=config_entry.entry_id,
        identifiers={(DOMAIN, "tag"), (DOMAIN, "phone")},
        connections={(CONNECTION_BLUETOOTH, TAG)},
        name="Phone",
    )
    entity_registry.async_get_or_create(
        "sensor", DOMAIN, "tag_room", config_entry=config_entry, device_id=device.id
    )
    entity_registry.async_get_or_create(
        "sensor", DOMAIN, "phone_room", config_entry=config_entry, device_id=device.id
    )
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    phone = _device(device_registry, config_entry, "phone")
    tag = _device(device_registry, config_entry, "tag")
    assert phone.id == device.id
    assert phone.identifiers == {(DOMAIN, "phone")}
    assert phone.connections == set()
    assert tag.id != device.id
    assert tag.connections == {(CONNECTION_BLUETOOTH, TAG)}
    for key, holder in (("tag", tag), ("phone", phone)):
        room = entity_registry.async_get_entity_id("sensor", DOMAIN, f"{key}_room")
        assert room is not None
        assert entity_registry.async_get(room).device_id == holder.id  # type: ignore[union-attr]


async def test_remove_device_in_home_assistant(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    device_registry: dr.DeviceRegistry,
    entity_registry: er.EntityRegistry,
) -> None:
    """Deleting a tracker's device on its page takes the tracker off the plan; the integration's own device stays."""
    assert await async_setup_component(hass, "config", {})
    client = await hass_ws_client(hass)
    tag = _device(device_registry, entry, "tag")
    await client.send_json_auto_id(
        {
            "type": "config/device_registry/remove_config_entry",
            "config_entry_id": entry.entry_id,
            "device_id": tag.id,
        }
    )
    assert (await client.receive_json())["success"]
    await hass.async_block_till_done()
    assert device_registry.async_get(tag.id) is None
    assert entry.runtime_data.store.plan.tracker("tag") is None
    assert entity_registry.async_get_entity_id("sensor", DOMAIN, "tag_room") is None
    assert entry.runtime_data.store.plan.tracker("phone") is not None

    hub = _device(device_registry, entry, HUB)
    await client.send_json_auto_id(
        {
            "type": "config/device_registry/remove_config_entry",
            "config_entry_id": entry.entry_id,
            "device_id": hub.id,
        }
    )
    assert not (await client.receive_json())["success"]
    assert device_registry.async_get(hub.id) is not None


async def test_remove_leftover_device(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    device_registry: dr.DeviceRegistry,
) -> None:
    """A device no tracker owns can be deleted, and the plan stays as it is."""
    assert await async_setup_component(hass, "config", {})
    leftover = device_registry.async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={(DOMAIN, "gone")}, name="Gone"
    )
    plan = entry.runtime_data.store.plan
    client = await hass_ws_client(hass)
    await client.send_json_auto_id(
        {
            "type": "config/device_registry/remove_config_entry",
            "config_entry_id": entry.entry_id,
            "device_id": leftover.id,
        }
    )
    assert (await client.receive_json())["success"]
    await hass.async_block_till_done()
    assert device_registry.async_get(leftover.id) is None
    assert entry.runtime_data.store.plan is plan


@pytest.mark.parametrize("field", ["address", "device_id"])
def test_one_tracker_per_device(field: str) -> None:
    """Two trackers of one address or one Private BLE Device are refused."""
    plan = copy.deepcopy(FLOORPLAN)
    first = next(t for t in plan["trackers"] if field in t)
    plan["trackers"].append({**first, "key": "again", "name": "Again"})
    with pytest.raises(Exception, match=f"same {field}"):
        Floorplan.from_dict(plan)
