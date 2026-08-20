"""Parsers that flatten .env files, docker-compose.yml, Helm values.yaml, and
JSON configs into a single {var_name: raw_value} mapping per file."""
import json
import re
from pathlib import Path

import yaml

_ENV_LINE_RE = re.compile(r'^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)\s*$')

Scalar = (str, int, float, bool)


def parse_env_file(path: Path) -> dict[str, str]:
    result: dict[str, str] = {}
    for line in path.read_text(errors="ignore").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        m = _ENV_LINE_RE.match(line)
        if not m:
            continue
        key, value = m.group(1), m.group(2).strip()
        value = value.split(" #", 1)[0].strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        result[key] = value
    return result


def _flatten(obj, prefix: str = "") -> dict[str, str]:
    flat: dict[str, str] = {}
    if isinstance(obj, dict):
        for k, v in obj.items():
            key = f"{prefix}.{k}" if prefix else str(k)
            flat.update(_flatten(v, key))
    elif isinstance(obj, Scalar) and prefix:
        flat[prefix] = str(obj)
    return flat


def parse_docker_compose(path: Path) -> dict[str, dict[str, str]]:
    """Returns {container_name: {var: value}} — one bucket per container
    defined in the compose file. Kept ungrouped (not flattened into a single
    dict) so callers can tell containers apart: two containers in the same
    compose file can legitimately set the same var to different values, and
    collapsing them here would silently drop one with no warning."""
    data = yaml.safe_load(path.read_text(errors="ignore")) or {}
    result: dict[str, dict[str, str]] = {}
    for name, svc in (data.get("services") or {}).items():
        flat: dict[str, str] = {}
        env = (svc or {}).get("environment")
        if isinstance(env, dict):
            flat.update({k: str(v) for k, v in env.items()})
        elif isinstance(env, list):
            for item in env:
                if isinstance(item, str) and "=" in item:
                    k, v = item.split("=", 1)
                    flat[k.strip()] = v.strip()
        result[name] = flat
    return result


def parse_yaml_values(path: Path) -> dict[str, str]:
    data = yaml.safe_load(path.read_text(errors="ignore")) or {}
    return _flatten(data)


def parse_json_config(path: Path) -> dict[str, str]:
    data = json.loads(path.read_text(errors="ignore"))
    return _flatten(data)


def is_compose_file(path: Path) -> bool:
    return "compose" in path.name.lower()


def parse_file(path: Path) -> dict[str, str]:
    """Flat {var: value} for non-compose sources. Compose files are handled
    separately via parse_docker_compose since they can contain multiple
    containers that must not be silently merged (see there)."""
    name = path.name.lower()
    try:
        if name.startswith(".env") or name == "env":
            return parse_env_file(path)
        if name.endswith((".yml", ".yaml")):
            return parse_yaml_values(path)
        if name.endswith(".json"):
            return parse_json_config(path)
    except (OSError, yaml.YAMLError, json.JSONDecodeError):
        return {}
    return {}
