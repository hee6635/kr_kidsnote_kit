"""Sensor entities for KR Kidsnote Kit."""
from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, INTEGRATION_NAME
from .coordinator import KidsnoteCoordinator


def _device_info(entry: ConfigEntry) -> DeviceInfo:
    return DeviceInfo(
        identifiers={(DOMAIN, entry.entry_id)},
        name=INTEGRATION_NAME,
        manufacturer="redchupa",
        model="KR Kidsnote Kit",
        entry_type=DeviceEntryType.SERVICE,
    )


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: KidsnoteCoordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    async_add_entities(
        [
            KidsnoteBackupStatusSensor(coordinator, entry),
            KidsnoteTotalRecordsSensor(coordinator, entry),
            KidsnoteUpcomingSuppliesSensor(coordinator, entry),
            KidsnoteArchiveStorageSensor(coordinator, entry),
        ]
    )


class _KidsnoteBaseSensor(CoordinatorEntity[KidsnoteCoordinator], SensorEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator: KidsnoteCoordinator, entry: ConfigEntry, key: str) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_translation_key = key
        self._attr_device_info = _device_info(entry)


class KidsnoteBackupStatusSensor(_KidsnoteBaseSensor):
    _attr_icon = "mdi:cloud-sync"

    def __init__(self, coordinator: KidsnoteCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry, "last_backup_status")

    @property
    def native_value(self) -> str:
        snap = self.coordinator.controller.snapshot()
        if snap.get("running"):
            return "running"
        status = (self.coordinator.data or {}).get("status") or {}
        return str(status.get("state") or "idle")

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        status = (self.coordinator.data or {}).get("status") or {}
        snap = self.coordinator.controller.snapshot()
        return {
            "last_success_at": status.get("last_success_at"),
            "finished_at": status.get("finished_at"),
            "records_last_run": status.get("records", 0),
            "unchanged_records": status.get("unchanged_records", 0),
            "new_attachments": status.get("new_attachments", 0),
            "errors": status.get("errors", 0),
            "running": snap.get("running", False),
            "next_run": snap.get("next_run", 0.0),
        }


class KidsnoteTotalRecordsSensor(_KidsnoteBaseSensor):
    _attr_icon = "mdi:notebook-multiple"
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: KidsnoteCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry, "total_records")

    @property
    def native_value(self) -> int:
        return int((self.coordinator.data or {}).get("total_records", 0))

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return dict((self.coordinator.data or {}).get("counts_by_kind") or {})


class KidsnoteUpcomingSuppliesSensor(_KidsnoteBaseSensor):
    _attr_icon = "mdi:bag-personal"
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: KidsnoteCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry, "upcoming_supplies")

    @property
    def native_value(self) -> int:
        return len((self.coordinator.data or {}).get("unchecked_supplies") or [])

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        items = (self.coordinator.data or {}).get("unchecked_supplies") or []
        return {
            "total_supplies": int((self.coordinator.data or {}).get("total_supplies", 0)),
            "items": [
                {
                    "posted": r.get("posted"),
                    "source": r.get("source"),
                    "text": r.get("text"),
                }
                for r in items[:20]
            ],
        }


class KidsnoteArchiveStorageSensor(_KidsnoteBaseSensor):
    _attr_icon = "mdi:harddisk"
    _attr_native_unit_of_measurement = "MB"
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: KidsnoteCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry, "archive_storage")

    @property
    def native_value(self) -> float:
        storage = (self.coordinator.data or {}).get("storage") or {}
        return round(int(storage.get("bytes", 0)) / (1024 * 1024), 1)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        storage = (self.coordinator.data or {}).get("storage") or {}
        free_bytes = storage.get("free")
        return {
            "photos": int(storage.get("photos", 0)),
            "videos": int(storage.get("videos", 0)),
            "files": int(storage.get("files", 0)),
            "free_mb": round(free_bytes / (1024 * 1024), 1) if isinstance(free_bytes, int) else None,
        }
