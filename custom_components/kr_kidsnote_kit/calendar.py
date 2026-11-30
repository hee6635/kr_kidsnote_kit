"""Calendar entity for KR Kidsnote Kit daycare events."""
from __future__ import annotations

from datetime import date, datetime, timedelta

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, INTEGRATION_NAME
from .coordinator import KidsnoteCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: KidsnoteCoordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    async_add_entities([KidsnoteCalendarEntity(coordinator, entry)])


class KidsnoteCalendarEntity(CoordinatorEntity[KidsnoteCoordinator], CalendarEntity):
    """Exposes extracted Kidsnote upcoming daycare events as a native HA calendar."""

    _attr_has_entity_name = True
    _attr_translation_key = "daycare_calendar"
    _attr_icon = "mdi:calendar-month"

    def __init__(self, coordinator: KidsnoteCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_calendar"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=INTEGRATION_NAME,
            manufacturer="redchupa",
            model="KR Kidsnote Kit",
            entry_type=DeviceEntryType.SERVICE,
        )

    def _to_events(self) -> list[CalendarEvent]:
        raw = (self.coordinator.data or {}).get("upcoming_events") or []
        events: list[CalendarEvent] = []
        for entry in raw:
            try:
                start_d = date.fromisoformat(str(entry["start"]))
                end_d = date.fromisoformat(str(entry.get("end") or entry["start"]))
            except (KeyError, ValueError):
                continue
            # All-day CalendarEvent end date is exclusive in Home Assistant
            events.append(
                CalendarEvent(
                    start=start_d,
                    end=end_d + timedelta(days=1),
                    summary=str(entry.get("text") or "어린이집 일정")[:120],
                    description=f"[{entry.get('source', '')}] 등록일: {entry.get('posted', '')}",
                )
            )
        events.sort(key=lambda ev: ev.start)
        return events

    @property
    def event(self) -> CalendarEvent | None:
        events = self._to_events()
        return events[0] if events else None

    async def async_get_events(
        self,
        hass: HomeAssistant,
        start_date: datetime,
        end_date: datetime,
    ) -> list[CalendarEvent]:
        start_d = start_date.date()
        end_d = end_date.date()
        return [
            ev
            for ev in self._to_events()
            if isinstance(ev.start, date)
            and isinstance(ev.end, date)
            and ev.start <= end_d
            and ev.end > start_d
        ]
