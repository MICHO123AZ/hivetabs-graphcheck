import contextlib
from fractions import Fraction as Q
import io
from itertools import product
import json
from pathlib import Path
import random
import unittest

from hivetabs import Instance, SearchLimit
from hivetabs.__main__ import main


ROOT = Path(__file__).resolve().parents[1] / "examples"


def example():
    return json.loads((ROOT / "path.json").read_text(encoding="utf-8"))


class GraphTests(unittest.TestCase):
    def test_near_tie(self):
        graph = Instance(json.loads((ROOT / "near-tie.json").read_text(encoding="utf-8")))
        guess = json.loads((ROOT / "near-tie-candidate.json").read_text(encoding="utf-8"))
        score = graph.score(guess)
        best = graph.solve()
        self.assertEqual(best.labels, {"x": "west"})
        self.assertEqual(best.cost, 1)
        self.assertEqual(score - best.cost, Q(1, 10**18))

    def test_demo_cases(self):
        graph = Instance(example())
        for (x, y), cost in zip(product(["west", "east"], repeat=2), [2, Q(1, 2), Q(11, 2), 3]):
            self.assertEqual(graph.score({"x": x, "y": y}), cost)

    def test_exact(self):
        g = Instance(example())
        self.assertEqual(g.score({"x": "east", "y": "east"}), 3)
        r = g.solve()
        self.assertEqual(r.cost, Q(1, 2))
        self.assertEqual(g.score(r.labels), r.cost)

    def test_parallel_loop_fixed_and_decimal(self):
        data = example()
        data["vertices"] = data["terminals"]
        data["edges"] = [["west", "east", "0.1"], ["east", "west", "1/3"],
                         ["west", "west", 11]]
        g = Instance(data)
        self.assertEqual(g.score({}), Q(13, 30))
        self.assertEqual(g.solve(max_nodes=1).cost, Q(13, 30))

    def test_limits(self):
        with self.assertRaises(SearchLimit):
            Instance(example()).solve(max_nodes=1)
        with self.assertRaises(ValueError):
            Instance(example()).solve(max_nodes=0)

    def test_invalid_assignments(self):
        for labels in ({}, {"x": "a", "y": "east"}, {"x": "west", "y": "east", "east": "west"}):
            with self.assertRaises(ValueError):
                Instance(example()).score(labels)

    def test_invalid_weights(self):
        for w in (True, -3, "1/0", "nan", 0.1, [], "-1/4"):
            with self.subTest(w=w), self.assertRaises(ValueError):
                Instance(dict(example(), edges=[["x", "y", w]]))

    def test_invalid_graphs(self):
        for patch in (dict(edges=[["x", "z", 1]]), dict(terminals=[]),
                      dict(vertices=["east", "east"]), dict(distances=[[0]]),
                      dict(distances=[[0, 1], [2, 0]]), dict(distances=[[0, 0], [0, 0]]),
                      dict(terminals=["x", "west", "east"],
                           distances=[[0, 1, 3], [1, 0, 1], [3, 1, 0]])):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                Instance(dict(example(), **patch))

    def test_against_direct_enumeration(self):
        rng = random.Random(57411)
        for case in range(120):
            k = rng.randint(1, 4)
            terminals = list("ABCD"[:k])
            free = list("pqrst"[:rng.randrange(6)])
            vertices = terminals + free
            coords = dict(zip(terminals, rng.sample(range(20), k)))
            distances = [[str(Q(abs(coords[a] - coords[b]), 7)) for b in terminals]
                         for a in terminals]
            edges = [[rng.choice(vertices), rng.choice(vertices), str(Q(rng.randrange(6), 3))]
                     for _ in range(rng.randrange(14))]
            g = Instance(dict(vertices=vertices, terminals=terminals,
                              distances=distances, edges=edges))

            def direct(values):
                positions = dict(coords)
                positions.update({v: coords[t] for v, t in zip(free, values)})
                return sum(Q(w) * abs(positions[u] - positions[v]) / 7 for u, v, w in edges)

            with self.subTest(case=case):
                best = min(direct(values) for values in product(terminals, repeat=len(free)))
                result = g.solve()
                self.assertEqual(result.cost, best)
                self.assertEqual(direct([result.labels[v] for v in free]), best)

    def test_cli(self):
        for args, code, field, value in [
                ([], 0, "optimum", "1/2"),
                (["--check", str(ROOT / "candidate.json")], 1, "gap", "5/2"),
                (["--check", str(ROOT / "optimal.json")], 0, "optimal", True),
                (["--score", str(ROOT / "optimal.json")], 0, "cost", "1/2"),
                (["--max-nodes", "1"], 3, None, None)]:
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                self.assertEqual(main([str(ROOT / "path.json"), *args]), code)
            if field:
                self.assertEqual(json.loads(out.getvalue())[field], value)
            else:
                self.assertEqual(out.getvalue(), "")
                self.assertIn("inconclusive", err.getvalue())
