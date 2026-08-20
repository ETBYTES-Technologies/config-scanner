import argparse
import sys
from pathlib import Path

from .discovery import discover_services
from .report import analyze, render
from .schema import build_schema


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="config-scanner",
        description="Scan a directory of microservice repositories for config drift "
                     "across .env files, docker-compose.yml, and Helm charts.",
    )
    parser.add_argument("root", type=Path, help="Directory containing service repositories")
    parser.add_argument(
        "--required-threshold",
        type=int,
        default=2,
        help="Minimum number of services a var must appear in before its absence "
             "elsewhere counts as CRITICAL rather than an orphaned one-off (default: 2)",
    )
    args = parser.parse_args(argv)

    if not args.root.is_dir():
        print(f"error: {args.root} is not a directory", file=sys.stderr)
        return 1

    service_files = discover_services(args.root)
    if not service_files:
        print(f"no .env/.yaml/.json config files found under {args.root}", file=sys.stderr)
        return 1

    result = build_schema(service_files)
    findings = analyze(result, required_threshold=args.required_threshold)

    print(f"Scanned {len(result.services)} service(s): {', '.join(result.services)}\n")
    print(render(findings))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
