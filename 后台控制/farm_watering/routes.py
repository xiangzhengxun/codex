from __future__ import annotations

import re
from pathlib import Path


INVALID_NAME = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
RESERVED = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}


def normalize_name(name: str) -> str:
    cleaned = INVALID_NAME.sub("_", name).strip().rstrip(".")
    if not cleaned:
        raise ValueError("路线名称不能为空")
    if cleaned.upper() in RESERVED:
        raise ValueError("该名称是 Windows 保留名称")
    return cleaned[:80]


class RouteLibrary:
    def __init__(self, directory: Path):
        self.directory = directory
        self.directory.mkdir(parents=True, exist_ok=True)

    def names(self) -> list[str]:
        return sorted((p.stem for p in self.directory.glob("*.json") if p.is_file()), key=str.casefold)

    def path(self, name: str) -> Path:
        return self.directory / f"{normalize_name(name)}.json"

    def create_from(self, source: Path, name: str) -> Path:
        target = self.path(name)
        if target.exists():
            raise FileExistsError(f"路线“{target.stem}”已经存在")
        source.replace(target)
        return target

    def rename(self, old_name: str, new_name: str) -> Path:
        source, target = self.path(old_name), self.path(new_name)
        if not source.exists():
            raise FileNotFoundError(f"路线“{old_name}”不存在")
        if target.exists() and source != target:
            raise FileExistsError(f"路线“{target.stem}”已经存在")
        source.replace(target)
        return target

    def delete(self, name: str) -> None:
        path = self.path(name)
        if not path.exists():
            raise FileNotFoundError(f"路线“{name}”不存在")
        path.unlink()
