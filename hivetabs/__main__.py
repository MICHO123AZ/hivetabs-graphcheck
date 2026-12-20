"""Command-line entry point for HiveTabs."""

import argparse
import json
from pathlib import Path
import sys

from . import Instance, SearchLimit


def _unique(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def _load(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"), object_pairs_hook=_unique)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Exact graph 0-extension checks")
    parser.add_argument("graph")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--score", metavar="LABELS")
    group.add_argument("--check", metavar="LABELS")
    parser.add_argument("--max-nodes", type=int, default=100_000)
    args = parser.parse_args(argv)
    try:
        graph = Instance(_load(args.graph))
        if args.score is not None:
            print(json.dumps({"cost": str(graph.score(_load(args.score)))}))
            return 0
        candidate = None if args.check is None else graph.score(_load(args.check))
        result = graph.solve(max_nodes=args.max_nodes)
        output = {"optimum": str(result.cost), "labels": dict(result.labels),
                  "nodes": result.nodes}
        if candidate is not None:
            output.update(candidate=str(candidate), gap=str(candidate - result.cost),
                          optimal=candidate == result.cost)
        print(json.dumps(output, sort_keys=True))
        return int(candidate is not None and candidate != result.cost)
    except SearchLimit as exc:
        print(f"inconclusive: {exc}", file=sys.stderr)
        return 3
    except (OSError, ValueError, RecursionError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    sys.exit(main())
