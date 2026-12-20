"""Replay all benchmark cases. Timing claims are never CI pass criteria."""
import csv
from fractions import Fraction
import hashlib
import json
from pathlib import Path
from statistics import median

from run import SEED, FAMILIES, SIZES, Instance, exhaustive, make_graph, stress, summary


def require(value, message):
    if not value:
        raise ValueError(message)


def main():
    with Path(__file__).with_name("results.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    expected = {(family, size, k, SEED+1000*i+100*j+10*k+s)
                for i, family in enumerate(FAMILIES) for j, size in enumerate(SIZES)
                for k in (2, 3, 4) for s in range(8)}
    seen = set()
    for r in rows:
        for key in ("seed", "k", "free", "edges", "full_nodes", "nodes", "assignments"):
            r[key] = int(r[key])
        k, f, seed = r["k"], r["free"], r["seed"]
        expected.remove((r["family"], r["size"], k, seed))
        require(SIZES[r["size"]][k] == f, seed)
        data = make_graph(r["family"], k, f, seed)
        digest = hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()
        require(r["sha256"] == digest and digest not in seen, seed)
        seen.add(digest)
        require(len(data["edges"]) == r["edges"] and k**f == r["assignments"], seed)
        require(sum(k**i for i in range(f+1)) == r["full_nodes"], seed)
        graph = Instance(data)
        solution = graph.solve()
        cost, labels, _ = exhaustive(data)
        require(solution.cost == graph.score(solution.labels) == graph.score(labels)
                == Fraction(r["optimum"]) == cost, seed)
        require(solution.nodes == r["nodes"], seed)
        for key in ("hive", "enum", "cut"):
            samples = r[key+"_trials_ns"]
            if key == "cut" and k != 2:
                require(not samples and not r[key+"_ns"], seed)
                continue
            values = list(map(int, samples.split("|")))
            r[key+"_ns"] = int(r[key+"_ns"])
            require(len(values) == 5 and min(values) > 0 and
                    median(values) == r[key+"_ns"], seed)
    require(not expected, "missing cases")
    stress()
    summary(rows)
    print("Replayed", len(rows), "exact optima. Stored trial medians verified.")


if __name__ == "__main__":
    main()
