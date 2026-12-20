![HiveTabs GraphCheck — two connected clusters of graph nodes](assets/hivetabs.png)

# HiveTabs GraphCheck

[![Graph checks](https://github.com/MICHO123AZ/hivetabs-graphcheck/actions/workflows/test.yml/badge.svg)](https://github.com/MICHO123AZ/hivetabs-graphcheck/actions/workflows/test.yml)
[![Release](https://img.shields.io/github/v/release/MICHO123AZ/hivetabs-graphcheck)](https://github.com/MICHO123AZ/hivetabs-graphcheck/releases/latest)

**[Try the live demo](https://micho123az.github.io/hivetabs-graphcheck/)** · [Download](https://github.com/MICHO123AZ/hivetabs-graphcheck/releases/latest) · [Benchmark data](benchmarks/README.md) · [Research](RESEARCH.md) · [Roadmap](ROADMAP.md)

**Your solver says it’s a tie. Is it?** Two graph assignments can both cost
`1.0` in floating point while one is cheaper by exactly 1/10¹⁸.
HiveTabs checks small graph labelings with exact fractions. When the search
finishes, you get a best assignment and the exact gap to your answer.

**Python 3.11+** · **No runtime dependencies** · **Offline** · [MIT](LICENSE)

[Try the example](#find-the-cheapest-cut) · [Check a near tie](#catch-a-rounding-error) · [Input format](#use-your-own-data) · [Python API](#python-api) · [Search limits](#why-the-search-works)

## Why this matters for open source

When two graph solvers disagree, a maintainer needs a case they can run.
With HiveTabs, a bug report can be as small as a graph, a set of labels
and one command. Once the bug is fixed, the same example can become a
[regression test](RESEARCH.md#a-regression-test-you-can-adapt).

- **Library maintainers** can [catch a rounding error](#catch-a-rounding-error)
  that a comparison of rounded costs would miss.
- **Algorithm developers** can measure how much a shortcut costs on small
  inputs and [compare results with NetworkX](benchmarks/README.md#compare-with-a-specialized-solver).
- **Teachers and students** can [solve a cut by hand](#find-the-cheapest-cut)
  and check the reasoning in Python.

## Where we’re headed

**Our next goal is to shrink a failing graph automatically.** Imagine two
solvers disagree on a graph with hundreds of edges. We want to remove edges
one at a time, keeping each change only if the disagreement survives. That
would give maintainers a smaller case to inspect, share and test.

Today, HiveTabs checks small examples you supply. The automatic reduction
tool is planned. Longer term, we want to explore similar checks for resource
allocation and fairness. [Read the roadmap](ROADMAP.md) or
[suggest a case](https://github.com/MICHO123AZ/hivetabs-graphcheck/issues/new/choose).

## How fast is it?

HiveTabs agreed with exhaustive enumeration on **360 of 360 synthetic graphs**.
It finished faster on **185**. The size of the search space made a big difference.

<p align="center">
  <img src="assets/benchmark.jpg" width="510" alt="Median solve times for three search sizes. Enumeration won the smallest group, the middle group was close, and HiveTabs won most of the largest group. Exact figures follow.">
</p>

<details>
<summary>Read all six median times as text</summary>

- **8–64 assignments** — HiveTabs 0.1845 ms, enumeration 0.0842 ms.
- **243–256 assignments** — HiveTabs 0.4691 ms, enumeration 0.4934 ms.
- **4,096–6,561 assignments** — HiveTabs 1.1690 ms, enumeration 11.5322 ms.

</details>

HiveTabs was faster on **0 of 120** small cases, **66 of 120** medium
cases and **119 of 120** large cases.

The largest group had a **10.27× median speedup** over enumeration, computed
as the median of per-graph time ratios. On the smallest cases enumeration
won every time. For two terminals, NetworkX minimum cut beat HiveTabs on
31 of the 40 largest cases. This is a small-graph reference tool.

These are five-trial measurements on one machine. [Explore the chart](https://micho123az.github.io/hivetabs-graphcheck/#speed),
[inspect raw timings](benchmarks/results.csv) or [reproduce the comparison](benchmarks/README.md).

```sh
python benchmarks/verify.py
```

## Find the cheapest cut

[Play online](https://micho123az.github.io/hivetabs-graphcheck/#cut) or extract the source ZIP
and open [demo.html](demo.html) locally. The examples work without Python.

This is a **0-extension** problem. West and East are fixed terminals.
Assign each of **x** and **y** to one of them. In this example you pay the
weight of each edge whose endpoints are on different sides. The dashed
red edge shows where you pay.

<p align="center">
  <img src="assets/graph-cut.jpg" width="620" alt="West, x, y and East form a path with weights 3, 1/2 and 2. Moving x west shifts the cut from the first edge to the middle edge.">
</p>

With **both vertices east**, the West–x edge costs **3**. Move **x west**
and keep **y east**. Now only the x–y edge crosses, so the cost falls to
**1/2**. Every path from West to East has to cross at least once. Cutting
only the cheapest edge achieves that lower bound and saves **5/2**.

### Run the same check in Python

From the repository root, no installation is needed.

```sh
python -m hivetabs examples/path.json --check examples/optimal.json
```

```json
{"candidate": "1/2", "gap": "0", "labels": {"x": "west", "y": "east"}, "nodes": 5, "optimal": true, "optimum": "1/2"}
```

Try a different mode with the same graph.

| Goal | Command |
| --- | --- |
| Find an optimum | `python -m hivetabs examples/path.json` |
| Score a candidate without searching | `python -m hivetabs examples/path.json --score examples/candidate.json` |
| Get a cheaper assignment | `python -m hivetabs examples/path.json --check examples/candidate.json` |

The last command intentionally exits with code **1**. The result includes
the winning assignment, so a failed check can become a regression test.

## Catch a rounding error

[This three-vertex example](examples/near-tie.json) has edge weights
`"1.000000000000000001"` and `1`. Standard binary64 represents both as
the same number. Pass the decimal as a string so the solver sees every digit.

```sh
python -m hivetabs examples/near-tie.json --check examples/near-tie-candidate.json
```

The proposed label is east. Moving x west reduces the cost to exactly 1.
The reported gap is `1/1000000000000000000` and the exit code is **1**.
If a previous step already rounded the weights, GraphCheck cannot recover
the missing digits.

## Use your own data

See [path.json](examples/path.json) for the complete input. Use a UTF-8 JSON object
with exactly these four keys.

| Key | Meaning |
| --- | --- |
| `vertices` | Distinct nonempty vertex names, including all terminals |
| `terminals` | A nonempty ordered subset of the vertices |
| `distances` | Square metric matrix in terminal order, symmetric, zero exactly on the diagonal, satisfying the triangle inequality |
| `edges` | Undirected triples `[u, v, weight]`. Parallel edges add. Loops and zero weights cost zero. |

Use nonnegative JSON integers or strings like `"2/3"` and `"0.125"`.
Unquoted decimal values are rejected to avoid rounding. A candidate is a
JSON object mapping **every nonterminal and only nonterminals** to terminal names.
Each terminal always labels itself.

For each edge multiply its weight by the distance between its endpoint labels.
The score is the sum. The gap is the candidate score minus the minimum.
The program returns one minimizer. Ties are allowed.

| Exit code | Meaning |
| --- | --- |
| 0 | Scored, solved or confirmed optimal, depending on mode |
| 1 | Candidate beaten by a cheaper labeling |
| 2 | Invalid input or command |
| 3 | Inconclusive because a search limit was reached |

## Python API

```python
import json
from pathlib import Path
from hivetabs import Instance, SearchLimit

graph = Instance(json.loads(Path("examples/path.json").read_text(encoding="utf-8")))
print(graph.score({"x": "east", "y": "east"}))
try:
    result = graph.solve(max_nodes=10000)
    print(result.cost, dict(result.labels))
except SearchLimit:
    print("No optimality verdict")
```

For installation in a virtual environment use `python -m pip install .`.
The installed command is `hivetabs`. Building requires setuptools 77 or newer.

## Why the search works

At each node the running cost contains exactly the edges whose endpoints are
both fixed. Fixing another vertex adds its edges to already fixed vertices
exactly once. For each free vertex, minimize the cost of its edges to the
fixed set independently. The sum of those minima plus the running cost is
a lower bound because free-to-free edges have nonnegative costs. A branch
with bound at least the best complete score cannot improve it. Otherwise
the search tries every possible next label. At a leaf the running cost is the
full score. Thus a completed search returns a minimum.

For k terminals and f free vertices the full tree has 1 + k + ... + k^f nodes.
For m edges, each node uses at most O(k(f + m + log(k + 1))) arithmetic and
comparison operations, plus O(1) overhead. Metric validation takes O(k³)
comparisons and additions. Fraction operations cost more for long numerators
and denominators. Search defaults to 100,000 nodes, adjustable with
`--max-nodes`, and accepts at most 200 free vertices. Scoring skips search.
Node limits do not bound parsing, memory or wall time. Use trusted, small inputs.

## Development

Run `python -m unittest discover -s tests -v`. The suite compares the
branch-and-bound solver with direct enumeration on 120 seeded graphs using
line metrics. It also checks all four demo assignments, the near tie, invalid
inputs and incomplete searches. [Read the tests](tests/test_graph.py).

Found a disagreement with your solver? Reduce it to a small synthetic graph
and include the labels, exact weights, expected score and Python version.
See [Contributing](CONTRIBUTING.md), [submit a case](https://github.com/MICHO123AZ/hivetabs-graphcheck/issues/new/choose)
or [report a security issue privately](SECURITY.md). Keep private inputs out of reports.
