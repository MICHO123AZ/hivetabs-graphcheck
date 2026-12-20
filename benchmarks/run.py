"""Reproducible small-graph reference comparisons. Run from a source checkout."""
import argparse
import csv
from fractions import Fraction as Q
import hashlib
from itertools import combinations, product
import json
from math import lcm
from pathlib import Path
import platform
import random
from statistics import median
import sys
from time import perf_counter_ns

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from hivetabs import Instance, SearchLimit

FAMILIES = ("path", "sparse", "dense", "anchored", "precision")
SIZES = {"small": {2: 3, 3: 3, 4: 3}, "medium": {2: 8, 3: 5, 4: 4},
         "large": {2: 12, 3: 8, 4: 6}}
SEED = 813507


def make_graph(family, k, f, seed):
    rng = random.Random(seed)
    ts = [f"t{i}" for i in range(k)]
    xs = [f"x{i}" for i in range(f)]
    coords = sorted(rng.sample(range(21), k))
    def distance(i, j):
        if family in ("anchored", "precision"):
            return int(i != j)
        if family == "dense":
            return min(abs(i-j), k-abs(i-j))
        return str(Q(abs(coords[i]-coords[j]), 7))
    d = [[distance(i, j) for j in range(k)] for i in range(k)]
    edges = []

    def add(a, b, heavy=False):
        if heavy:
            w = rng.randrange(100, 120)
        elif family == "precision":
            w = "1." + str(rng.randrange(1, 100)).zfill(18)
        else:
            w = str(Q(rng.randrange(1, 10), rng.choice([1, 2, 3, 5])))
        edges.append([a, b, w])

    for a, b in zip(xs, xs[1:]):
        add(a, b)
    if family == "anchored":
        for x in xs:
            add(x, rng.choice(ts), True)
    elif family == "path":
        for i, t in enumerate(ts):
            add(t, xs[i*(f-1)//(k-1)])
    else:
        prob = {"dense": .85, "sparse": .14, "precision": .38}[family]
        for i, j in combinations(range(f), 2):
            if j > i + 1 and rng.random() < prob:
                add(xs[i], xs[j])
        for t in ts:
            mandatory = rng.randrange(f)
            for i, x in enumerate(xs):
                if i == mandatory or rng.random() < prob:
                    add(t, x)
    return dict(vertices=ts+xs, terminals=ts, distances=d, edges=edges)


def integer_data(data):
    # Independent reference representation. Scale distances and weights separately.
    terms = data["terminals"]
    names = terms + [x for x in data["vertices"] if x not in terms]
    ids = {x: i for i, x in enumerate(names)}
    d = [[Q(v) for v in row] for row in data["distances"]]
    e = [(ids[a], ids[b], Q(w)) for a, b, w in data["edges"]]
    a = lcm(*(v.denominator for row in d for v in row))
    b = lcm(*(w.denominator for _, _, w in e))
    return (names, [[int(v*a) for v in row] for row in d],
            [(i, j, int(w*b)) for i, j, w in e], a*b)


def exhaustive(data):
    names, d, edges, scale = integer_data(data)
    k = len(d)
    terms = tuple(range(k))
    best = None
    for chosen in product(terms, repeat=len(names)-k):
        labels = terms + chosen
        cost = sum(w*d[labels[i]][labels[j]] for i, j, w in edges)
        if best is None or cost < best:
            best, winner = cost, labels
    return Q(best, scale), {names[i]: names[winner[i]] for i in range(k, len(names))}, None


def cut(data, nx):
    names, d, edges, scale = integer_data(data)
    if len(d) != 2:
        raise ValueError("two terminals required")
    g = nx.Graph()
    g.add_nodes_from(range(len(names)))
    for i, j, w in edges:
        prev = g.get_edge_data(i, j, {}).get("capacity", 0)
        g.add_edge(i, j, capacity=prev + w*d[0][1])
    cost, (left, right) = nx.minimum_cut(g, 0, 1, flow_func=nx.algorithms.flow.preflow_push)
    return Q(cost, scale), {names[i]: names[int(i in right)] for i in range(2, len(names))}, None


def solve(data):
    result = Instance(data).solve()
    return result.cost, result.labels, result.nodes


def validate(data, output):
    cost, labels, _ = output
    if Instance(data).score(labels) != cost:
        raise ArithmeticError("witness mismatch")


def measure(data, repeats, rng, nx):
    methods = {"hive": solve, "enum": exhaustive}
    if nx and len(data["terminals"]) == 2:
        methods["cut"] = lambda data: cut(data, nx)
    times = {key: [] for key in methods}
    costs = set()
    nodes = set()
    for rep in range(repeats+1):
        order = list(methods)
        rng.shuffle(order)
        for key in order:
            start = perf_counter_ns()
            output = methods[key](data)
            duration = perf_counter_ns()-start
            validate(data, output)
            costs.add(output[0])
            if key == "hive":
                nodes.add(output[2])
            if rep:
                times[key].append(duration)
    if len(costs) != 1 or len(nodes) != 1:
        raise ArithmeticError(f"inconsistent optima or node counts {costs}, {nodes}")
    return str(costs.pop()), nodes.pop(), times


def stress():
    # A deliberately constrained run. Each pair prefers opposite terminals.
    ts = ["a", "b"]
    xs = [f"x{i:02}" for i in range(12)]
    edges = [[x, ts[i//6], 1] for i, x in enumerate(xs)]
    edges += [[xs[i], xs[i+6], 3] for i in range(6)]
    data = dict(vertices=ts+xs, terminals=ts, distances=[[0, 1], [1, 0]], edges=edges)
    graph = Instance(data)
    try:
        graph.solve(max_nodes=100)
    except SearchLimit:
        pass
    else:
        raise ArithmeticError("expected inconclusive stress control")
    full = graph.solve()
    if full.cost != exhaustive(data)[0] or full.cost != 6:
        raise ArithmeticError("stress mismatch")
    print(f"Separate stress control: 100 nodes inconclusive, default {full.nodes} nodes, cost 6")


def summary(rows):
    for field, groups in [("all", ["all"]), ("size", SIZES), ("family", FAMILIES),
                          ("k", [2, 3, 4])]:
        for group in groups:
            part = [r for r in rows if field == "all" or r[field] == group]
            if not part:
                continue
            h = [r["hive_ns"] for r in part]
            e = [r["enum_ns"] for r in part]
            ratios = [b/a for a, b in zip(h, e)]
            saved = [1-r["nodes"]/r["full_nodes"] for r in part]
            print(group, len(part), f"H {median(h)/1e6:.4f} ms, E {median(e)/1e6:.4f} ms, "
                  f"paired E/H {median(ratios):.2f}, H wins {sum(x>1 for x in ratios)}, "
                  f"nodes avoided {median(saved):.2%}")
    cuts = [r for r in rows if r.get("cut_ns")]
    if cuts:
        print("Min-cut", len(cuts), "median ms", median(r["cut_ns"] for r in cuts)/1e6,
              "median H/C", median(r["hive_ns"]/r["cut_ns"] for r in cuts),
              "cut wins", sum(r["cut_ns"]<r["hive_ns"] for r in cuts))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--networkx", action="store_true")
    parser.add_argument("--quick", action="store_true", help="one seed, small and medium only")
    parser.add_argument("--output", type=Path, help="write raw trials to a fresh CSV")
    args = parser.parse_args()
    nx = None
    if args.networkx:
        import networkx as nx
    print(platform.python_implementation(), platform.python_version(), platform.system(),
          platform.release(), platform.machine(), "NetworkX", nx.__version__ if nx else "off")
    stress()
    rng = random.Random(SEED)
    suite = [(family, size, k, SEED+1000*i+100*j+10*k+s)
             for i, family in enumerate(FAMILIES) for j, size in enumerate(SIZES)
             if not args.quick or size != "large"
             for k in (2, 3, 4) for s in range(1 if args.quick else 8)]
    rng.shuffle(suite)
    rows = []
    for family, size, k, seed in suite:
        f = SIZES[size][k]
        data = make_graph(family, k, f, seed)
        digest = hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()
        cost, nodes, times = measure(data, 1 if args.quick else 5, rng, nx)
        row = dict(family=family, size=size, k=k, free=f, seed=seed, edges=len(data["edges"]),
                   assignments=k**f, full_nodes=sum(k**j for j in range(f+1)),
                   nodes=nodes, optimum=cost, sha256=digest)
        for method in ("hive", "enum", "cut"):
            samples = times.get(method, [])
            row[method+"_ns"] = median(samples) if samples else ""
            row[method+"_trials_ns"] = "|".join(map(str, samples))
        rows.append(row)
    summary(rows)
    if args.output:
        with args.output.open("x", encoding="utf-8", newline="") as out:
            writer = csv.DictWriter(out, fieldnames=rows[0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)


if __name__ == "__main__":
    main()
