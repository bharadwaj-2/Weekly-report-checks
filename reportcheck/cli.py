import argparse
import json
import sys
from pathlib import Path
from .core import InputError, validate


def load_rules(path):
    raw = path.read_text(encoding="utf-8-sig")
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        if path.suffix.lower() == ".json":
            raise InputError("Invalid JSON rules")
    try:
        import yaml
    except ImportError as exc:
        raise InputError("Install the package for YAML support, or use JSON rules") from exc
    try:
        return yaml.safe_load(raw)
    except yaml.YAMLError as exc:
        raise InputError(f"Invalid YAML: {exc}") from exc


def main(argv=None):
    parser = argparse.ArgumentParser(description="Check conditional rules in a CSV report")
    parser.add_argument("csv", type=Path)
    parser.add_argument("--rules", type=Path, required=True)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        config = load_rules(args.rules)
        with args.csv.open(encoding="utf-8-sig", newline="") as stream:
            result = validate(stream, config)
    except (ValueError, OSError) as exc:
        print(f"csv-check: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result))
    else:
        for e in result["errors"]:
            print(f"Line {e['line']} [{e['column'] or 'row'}] {e['message']}")
        print(f"{result['rows']} rows checked, {result['error_count']} errors (first 100 shown at most)")
    return int(not result["valid"])


if __name__ == "__main__":
    sys.exit(main())
