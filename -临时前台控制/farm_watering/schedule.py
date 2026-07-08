from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta
from typing import Iterable


SCHEDULES: dict[int, tuple[int, ...]] = {
    5: (0, 100, 200, 220),
    20: (0, 400, 800, 880),
    60: (0, 1200, 2400, 2640),
    480: (0, 9600, 19200, 21120),
    960: (0, 19200, 38400, 42240),
    1920: (0, 38400, 76800, 84480),
}


def crop_label(minutes: int) -> str:
    return f"{minutes}分钟" if minutes < 60 else f"{minutes // 60}小时"


@dataclass
class WateringTask:
    crop_minutes: int
    started_at: datetime
    completed: list[int] = field(default_factory=list)
    paused: bool = False
    route_file: str | None = None
    loop_hours: int = 0

    def __post_init__(self) -> None:
        if self.crop_minutes not in SCHEDULES:
            raise ValueError(f"不支持的作物周期: {self.crop_minutes}分钟")

    def due_at(self, node: int) -> datetime:
        return self.started_at + timedelta(seconds=self.event_offsets()[node])

    def event_offsets(self) -> tuple[int, ...]:
        base = SCHEDULES[self.crop_minutes]
        if not self.loop_hours:
            return base
        limit = min(max(self.loop_hours, 1), 24) * 3600
        cycle = base[-1]
        offsets: set[int] = set()
        cycle_start = 0
        while cycle_start <= limit:
            offsets.update(cycle_start + offset for offset in base if cycle_start + offset <= limit)
            cycle_start += cycle
        return tuple(sorted(offsets))

    def pending_nodes(self) -> Iterable[int]:
        return (i for i in range(len(self.event_offsets())) if i not in self.completed)

    def next_node(self) -> int | None:
        return next(iter(self.pending_nodes()), None)

    def due_nodes(self, now: datetime, grace_minutes: int = 10) -> list[int]:
        if self.paused:
            return []
        grace = timedelta(minutes=grace_minutes)
        return [
            node for node in self.pending_nodes()
            if self.due_at(node) <= now <= self.due_at(node) + grace
        ]

    def expired_nodes(self, now: datetime, grace_minutes: int = 10) -> list[int]:
        grace = timedelta(minutes=grace_minutes)
        return [node for node in self.pending_nodes() if now > self.due_at(node) + grace]

    def to_dict(self) -> dict:
        data = asdict(self)
        data["started_at"] = self.started_at.isoformat()
        return data

    @classmethod
    def from_dict(cls, data: dict) -> "WateringTask":
        crop_minutes = int(data.get("crop_minutes", int(data.get("crop_hours", 0)) * 60))
        return cls(
            crop_minutes=crop_minutes,
            started_at=datetime.fromisoformat(data["started_at"]),
            completed=list(data.get("completed", [])),
            paused=bool(data.get("paused", False)),
            route_file=data.get("route_file"),
            loop_hours=min(max(int(data.get("loop_hours", 0)), 0), 24),
        )
