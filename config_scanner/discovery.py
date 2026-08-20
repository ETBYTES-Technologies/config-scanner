"""Walks a directory of repositories and finds config files per service."""
from pathlib import Path

IGNORE_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build"}


def _is_config_file(path: Path) -> bool:
    name = path.name.lower()
    if name.startswith(".env") or name == "env":
        return True
    if name.endswith((".yml", ".yaml")):
        return any(tag in name or tag in str(path).lower() for tag in ("compose", "values", "helm"))
    if name.endswith(".json"):
        return "config" in name or "env" in name
    return False


def find_config_files(service_dir: Path) -> list[Path]:
    found = []
    for path in service_dir.rglob("*"):
        if not path.is_file():
            continue
        if any(part in IGNORE_DIRS for part in path.relative_to(service_dir).parts[:-1]):
            continue
        if _is_config_file(path):
            found.append(path)
    return sorted(found)


def discover_services(root: Path) -> dict[str, list[Path]]:
    services: dict[str, list[Path]] = {}
    for entry in sorted(root.iterdir()):
        if not entry.is_dir() or entry.name in IGNORE_DIRS or entry.name.startswith("."):
            continue
        files = find_config_files(entry)
        if files:
            services[entry.name] = files
    if not services:
        files = find_config_files(root)
        if files:
            services[root.name] = files
    return services
