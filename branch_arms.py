"""List zero-hit branches from an Istanbul-compatible coverage-final.json."""
import argparse
import json
from pathlib import Path
import sys

MAX_BYTES = 64 * 1024 * 1024


def point(value):
    if not isinstance(value, dict):
        return None
    line, col = value.get("line"), value.get("column")
    if type(line) is int and line >= 1 and type(col) is int and col >= 0:
        return line, col
    return None


def span(value):
    if not isinstance(value, dict):
        return "unknown location"
    start, end = point(value.get("start")), point(value.get("end"))
    if start is None:
        return "unknown location"
    loc = f"{start[0]}:{start[1]+1}"
    if end is not None and end >= start:
        loc += f"-{end[0]}:{end[1]+1}"
    return loc


def inspect(report):
    if not isinstance(report, dict):
        raise ValueError("expected coverage files keyed by path")
    records = []
    for name, file in sorted(report.items()):
        if not isinstance(file, dict):
            raise ValueError(f"invalid coverage for {name!r}")
        counts, branches = file.get("b"), file.get("branchMap")
        if not isinstance(counts, dict) or not isinstance(branches, dict) or counts.keys() != branches.keys():
            raise ValueError(f"mismatched b and branchMap in {name!r}")
        for bid, branch in branches.items():
            hits = counts[bid]
            if not isinstance(branch, dict) or not isinstance(hits, list) or not all(
                type(n) is int and n >= 0 for n in hits
            ):
                raise ValueError(f"invalid branch {bid!r} in {name!r}")
            arms, kind = branch.get("locations"), branch.get("type")
            if not isinstance(arms, list) or not isinstance(kind, str) or len(arms) != len(hits):
                raise ValueError(f"mismatched arms for branch {bid!r} in {name!r}")
            for i, (loc, count) in enumerate(zip(arms, hits)):
                if count == 0:
                    records.append((name, span(loc), bid, kind, i+1, hits))
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    args = parser.parse_args()
    try:
        with args.report.open("rb") as stream:
            raw = stream.read(MAX_BYTES+1)
        if len(raw) > MAX_BYTES:
            raise ValueError("coverage report exceeds 64 MiB")
        rows = inspect(json.loads(raw))
    except (OSError, ValueError, RecursionError) as exc:
        print(f"branch-arm-report: {exc}", file=sys.stderr)
        return 2
    print(f"Uncovered branch arms: {len(rows)}")
    quoted = lambda value: json.dumps(value, ensure_ascii=True)
    for filename, region, bid, kind, arm, hits in rows:
        print(f"{quoted(filename)} {region}: {quoted(kind)} branch {quoted(bid)} "
              f"arm {arm}/{len(hits)} not taken (hits: {', '.join(map(str, hits))})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
