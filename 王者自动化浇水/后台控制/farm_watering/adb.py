from __future__ import annotations

import math
import re
import subprocess
import threading
import time
from dataclasses import dataclass
from pathlib import Path

from .actions import Action


@dataclass(frozen=True)
class AdbCommand:
    at: float
    args: tuple[str, ...]


def compile_commands(actions: list[Action], width: int, height: int,
                     joystick_x: int, joystick_y: int, radius: int) -> list[AdbCommand]:
    commands: list[AdbCommand] = []
    directions = {"w": (0, -1), "s": (0, 1), "a": (-1, 0), "d": (1, 0)}
    ordered = sorted(actions, key=lambda a: a.at)
    for index, action in enumerate(ordered):
        if action.kind == "click" and action.x is not None and action.y is not None:
            commands.append(AdbCommand(action.at, ("shell", "input", "tap", str(round(action.x * width)), str(round(action.y * height)))))
        elif action.kind == "key_down" and action.key in directions:
            release = next((a for a in ordered[index + 1:] if a.kind == "key_up" and a.key == action.key), None)
            if not release:
                continue
            dx, dy = directions[action.key]
            duration = max(1, round((release.at - action.at) * 1000))
            commands.append(AdbCommand(action.at, (
                "shell", "input", "swipe", str(joystick_x), str(joystick_y),
                str(joystick_x + dx * radius), str(joystick_y + dy * radius), str(duration),
            )))
    return sorted(commands, key=lambda c: c.at)


class AdbClient:
    def __init__(self, adb_path: Path, serial: str):
        self.adb_path, self.serial = adb_path, serial.strip()

    def _base(self) -> list[str]:
        return [str(self.adb_path), "-s", self.serial]

    def run(self, *args: str, timeout: float = 15) -> str:
        result = subprocess.run(self._base() + list(args), capture_output=True, text=True,
                                encoding="utf-8", errors="replace", timeout=timeout,
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if result.returncode:
            raise RuntimeError((result.stderr or result.stdout).strip() or "ADB 命令失败")
        return result.stdout.strip()

    def connect(self) -> str:
        if ":" in self.serial:
            result = subprocess.run([str(self.adb_path), "connect", self.serial], capture_output=True,
                                    text=True, timeout=15, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            if result.returncode:
                raise RuntimeError((result.stderr or result.stdout).strip())
        state = self.run("get-state")
        if state != "device":
            raise RuntimeError(f"ADB 设备状态为 {state}；请在移动引擎中开启ADB调试并接受调试授权")
        return state

    def screen_size(self) -> tuple[int, int]:
        output = self.run("shell", "wm", "size")
        matches = re.findall(r"(\d+)x(\d+)", output)
        if not matches:
            raise RuntimeError(f"无法读取 Android 分辨率：{output}")
        width, height = matches[-1]
        return int(width), int(height)


def play_adb_route(client: AdbClient, actions: list[Action], joystick: tuple[int, int],
                   radius: int, stop_event: threading.Event) -> bool:
    client.connect()
    width, height = client.screen_size()
    commands = compile_commands(actions, width, height, joystick[0], joystick[1], radius)
    started = time.monotonic()
    for command in commands:
        if stop_event.is_set():
            return False
        delay = command.at - (time.monotonic() - started)
        if delay > 0 and stop_event.wait(delay):
            return False
        client.run(*command.args, timeout=max(15, int(command.args[-1]) / 1000 + 5) if "swipe" in command.args else 15)
    return True
