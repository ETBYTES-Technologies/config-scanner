"""Builds the unified cross-service variable schema."""
from dataclasses import dataclass, field
from pathlib import Path

from .inference import infer_type
from .parsers import is_compose_file, parse_docker_compose, parse_file


@dataclass
class VarEntry:
    service: str
    value: str
    type_: str
    source: Path


@dataclass
class ScanResult:
    services: list[str]
    entries: dict[str, list[VarEntry]] = field(default_factory=dict)

    def variable_names(self) -> list[str]:
        return sorted(self.entries)


def build_schema(service_files: dict[str, list[Path]]) -> ScanResult:
    # bucket name -> {var: (value, source_file)}. Usually one bucket per repo;
    # a compose file with more than one container splits into "repo:container"
    # buckets instead of merging, so drift between containers in the same
    # file isn't silently collapsed away.
    buckets: dict[str, dict[str, tuple[str, Path]]] = {}

    for service, files in service_files.items():
        compose_files = [f for f in files if is_compose_file(f)]
        other_files = [f for f in files if f not in compose_files]

        for f in other_files:
            bucket = buckets.setdefault(service, {})
            for k, v in parse_file(f).items():
                bucket[k] = (v, f)

        for f in compose_files:
            containers = parse_docker_compose(f)
            if len(containers) <= 1:
                bucket = buckets.setdefault(service, {})
                for flat in containers.values():
                    for k, v in flat.items():
                        bucket[k] = (v, f)
            else:
                for container, flat in containers.items():
                    bucket = buckets.setdefault(f"{service}:{container}", {})
                    for k, v in flat.items():
                        bucket[k] = (v, f)

    services = sorted(buckets)
    entries: dict[str, list[VarEntry]] = {}
    for service, merged in buckets.items():
        for k, (v, f) in merged.items():
            entries.setdefault(k, []).append(VarEntry(service, v, infer_type(v), f))
    return ScanResult(services=services, entries=entries)
