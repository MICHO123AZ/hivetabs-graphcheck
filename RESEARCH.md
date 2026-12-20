# Why we built HiveTabs

During a 32-stage, AI-assisted investigation into resource allocation,
graph optimization and mathematical verification, we kept coming back
to a practical question. If two algorithms disagree, how can someone
else reproduce the disagreement without running the whole research project?

HiveTabs focuses on one manageable piece of that question. A developer
can share a small graph, a set of proposed labels and a command. A second
person can calculate the cost with fractions, find a minimum or identify
a search that ended before it could decide. The public examples are synthetic.
The solver implements standard branch and bound. The project makes no claim
of a new theorem or independent peer review.

## A reproducible disagreement

Suppose a solver produces `{"x":"east"}` on [this graph](examples/near-tie.json).
There are just two choices. Assigning x east cuts the west edge, which costs
1.000000000000000001. Assigning x west cuts the east edge, which costs 1.
Both round to 1 in binary64. A test comparing only rounded costs can therefore
pass while accepting the wrong minimizer.

To check another solver, save its original labels in a JSON file and run
`python -m hivetabs examples/near-tie.json --check your-labels.json`.
Keep exact inputs throughout. A checker cannot recover precision already lost
during serialization. Use a cost comparison instead of demanding a particular
assignment when multiple optima exist.

### A regression test you can adapt

Run this in the repository root. Replace the sample assignment with the
labels returned by the solver under test. A nonzero gap raises an error
that includes a better labeling. If the search limit is reached, let
`SearchLimit` surface so the test cannot silently pass.

```python
import json
from pathlib import Path
from hivetabs import Instance

def check_solution(graph_file, candidate):
    data = json.loads(Path(graph_file).read_text(encoding="utf-8"))
    graph = Instance(data)
    cost = graph.score(candidate)
    best = graph.solve()
    if cost != best.cost:
        raise AssertionError(f"gap {cost - best.cost}, try {dict(best.labels)}")

check_solution("examples/path.json", {"x": "west", "y": "east"})
```

## Connecting two open-source tools

For two terminals with distance d, any labeling divides the vertices
into two sets. Only edges crossing the divide cost anything. Their total
cost equals d times the sum of their weights. A minimum cut therefore
solves this special case. In [our benchmark](benchmarks/run.py) we map it
to NetworkX, convert rational costs to scaled integer capacities and
rescore the partition using HiveTabs. For three or more terminals that
single-cut argument no longer applies.

This comparison gives users two independent ways to compute the optimum
and a concrete way to find an input conversion error. See the [timings,
data and limitations](benchmarks/README.md).

## What could improve the project?

We would particularly value small, shareable examples from other solvers,
including ties, irregular terminal distances and hard cases where the
search limit is reached. A useful contribution explains the expected
answer and gives others enough information to check it. See the
[roadmap](ROADMAP.md) and [contribution guide](CONTRIBUTING.md).
