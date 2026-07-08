from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta
from typing import Iterable


SCHEDULES: dict[int, tuple[int, ...]] = {
    1: (0, 20, 40, 44),
    8: (0, 160, 320, 352),
    16: (0, 320, 640, 704),
    32: (0, 640, 1280, 1408),
}


@dataclass
class WateringTask:
    crop_hours: int
    started_at: datetime
    completed: list[int] = field(default_factory=list)
    paused: bool = False
    route_file: str | None = None

    def __post_init__(self) -> None:
        if self.crop_hours not in SCHEDULES:
            raise ValueError(f"不支持的作物周期: {self.crop_hours}")

    def due_at(self, node: int) -> datetime:
        return self.started_at + timedelta(minutes=SCHEDULES[self.crop_hours][node])

    def pending_nodes(self) -> Iterable[int]:
        return (i for i in range(4) if i not in self.completed)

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
        return cls(
            crop_hours=int(data["crop_hours"]),
            started_at=datetime.fromisoformat(data["started_at"]),
            completed=list(data.get("completed", [])),
            paused=bool(data.get("paused", False)),
            route_file=data.get("route_file"),
        )
