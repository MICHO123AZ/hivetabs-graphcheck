"""Assign vertices to terminals while preserving terminal labels."""

from collections.abc import Mapping
from dataclasses import dataclass
from fractions import Fraction
from itertools import product
import re
from types import MappingProxyType


class SearchLimit(ValueError):
    """The search did not finish. No optimality claim is available."""


def _number(value):
    if type(value) is int and value >= 0:
        return Fraction(value)
    if isinstance(value, str) and re.fullmatch(r"[0-9]+(?:/[1-9][0-9]*|\.[0-9]+)?", value):
        return Fraction(value)
    raise ValueError("use nonnegative integers or exact strings like '1/3' or '0.2'")


@dataclass(frozen=True)
class Result:
    cost: Fraction
    labels: Mapping[str, str]
    nodes: int


class Instance:
    """A finite undirected graph. Terminals label themselves automatically."""

    def __init__(self, data):
        if not isinstance(data, dict) or set(data) != {"vertices", "terminals", "distances", "edges"}:
            raise ValueError("expected vertices, terminals, distances and edges")
        for key in ("vertices", "terminals"):
            names = data[key]
            if (not isinstance(names, list) or not names
                    or any(not isinstance(x, str) or not x.strip() for x in names)
                    or len(set(names)) != len(names)):
                raise ValueError(f"{key} must list distinct nonempty names")
        self.terminals = tuple(data["terminals"])
        vertices = set(data["vertices"])
        if not vertices.issuperset(self.terminals):
            raise ValueError("terminals must be vertices")
        k = len(self.terminals)
        rows = data["distances"]
        if (not isinstance(rows, list) or len(rows) != k
                or any(not isinstance(row, list) or len(row) != k for row in rows)):
            raise ValueError("expected a square terminal distance matrix")
        d = tuple(tuple(map(_number, row)) for row in rows)
        for i, j in product(range(k), repeat=2):
            if (d[i][j] == 0) != (i == j) or d[i][j] != d[j][i]:
                raise ValueError("distances must be a symmetric metric")
            if any(d[i][j] > d[i][h] + d[h][j] for h in range(k)):
                raise ValueError("triangle inequality failed")
        self._d = d
        self._fixed = {v: i for i, v in enumerate(self.terminals)}
        adj = {v: [] for v in vertices}
        edges = []
        if not isinstance(data["edges"], list):
            raise ValueError("edges must be a list")
        for edge in data["edges"]:
            if not isinstance(edge, list) or len(edge) != 3:
                raise ValueError("expected [vertex, vertex, weight]")
            a, b, weight = edge
            if any(not isinstance(v, str) or v not in vertices for v in (a, b)):
                raise ValueError("unknown edge endpoint")
            w = _number(weight)
            if a != b and w:
                edges.append((a, b, w))
                adj[a].append((b, w))
                adj[b].append((a, w))
        self._edges = tuple(edges)
        self._adj = adj
        self.free = tuple(sorted(vertices.difference(self.terminals),
                                 key=lambda v: (-len(adj[v]), v)))

    def score(self, labels):
        """Return the exact cost of a complete assignment of free vertices."""
        if not isinstance(labels, Mapping) or set(labels) != set(self.free):
            raise ValueError("label exactly the nonterminal vertices")
        if any(not isinstance(t, str) or t not in self._fixed for t in labels.values()):
            raise ValueError("each label must be a terminal")
        fixed = {**self._fixed, **{v: self._fixed[t] for v, t in labels.items()}}
        return sum((w * self._d[fixed[u]][fixed[v]] for u, v, w in self._edges),
                   Fraction(0))

    def solve(self, *, max_nodes=100_000):
        """Return an exact optimum or raise SearchLimit, never a partial verdict."""
        if type(max_nodes) is not int or max_nodes < 1:
            raise ValueError("max_nodes must be a positive integer")
        if len(self.free) > 200:
            raise SearchLimit("at most 200 nonterminals in solve mode")
        fixed = dict(self._fixed)
        initial = sum((w * self._d[fixed[u]][fixed[v]] for u, v, w in self._edges
                       if u in fixed and v in fixed), Fraction(0))
        nodes = 0
        best = None

        def choices(v):
            boundary = [(fixed[u], w) for u, w in self._adj[v] if u in fixed]
            return [(sum((w * row[j] for j, w in boundary), Fraction(0)), i)
                    for i, row in enumerate(self._d)]

        def visit(depth, cost):
            nonlocal nodes, best
            nodes += 1
            if nodes > max_nodes:
                raise SearchLimit(f"search exceeded {max_nodes} nodes")
            if best is not None and cost >= best[0]:
                return
            if depth == len(self.free):
                best = cost, {v: self.terminals[fixed[v]] for v in self.free}
                return
            v = self.free[depth]
            options = sorted(choices(v))
            if best is not None:
                # Each crossing edge has exactly one unfixed endpoint.
                bound = cost + options[0][0]
                for other in self.free[depth + 1:]:
                    bound += min(choices(other))[0]
                if bound >= best[0]:
                    return
            for increment, i in options:
                fixed[v] = i
                visit(depth + 1, cost + increment)
                del fixed[v]

        visit(0, initial)
        return Result(best[0], MappingProxyType(best[1]), nodes)
