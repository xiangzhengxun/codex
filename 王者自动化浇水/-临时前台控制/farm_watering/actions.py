from __future__ import annotations

import json
import os
import tempfile
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable, Protocol


@dataclass(frozen=True)
class Action:
    at: float
    kind: str
    key: str | None = None
    x: float | None = None
    y: float | None = None
    button: str | None = None


def save_actions(path: Path, actions: list[Action]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps([asdict(a) for a in actions], ensure_ascii=False, indent=2)
    fd, tmp = tempfile.mkstemp(prefix=path.name, dir=path.parent, text=True)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as file:
            file.write(payload)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def load_actions(path: Path) -> list[Action]:
    data = json.loads(path.read_text(encoding="utf-8"))
    return [Action(**item) for item in data]


class ActionSink(Protocol):
    def perform(self, action: Action) -> None: ...
    def release_all(self) -> None: ...


def replay(
    actions: list[Action], sink: ActionSink, stop_requested: Callable[[], bool],
    sleep: Callable[[float], None] = time.sleep,
) -> bool:
    previous = 0.0
    try:
        for action in sorted(actions, key=lambda item: item.at):
            if stop_requested():
                return False
            delay = max(0.0, action.at - previous)
            if delay:
                sleep(delay)
            if stop_requested():
                return False
            sink.perform(action)
            previous = action.at
        return True
    finally:
        sink.release_all()
