# Roadmap

The goal is to make a solver disagreement small enough to reproduce, explain
and keep as a regression test. The next steps below are proposals. There are
no promised delivery dates.

## Available now

- Exact scoring, bounded search and candidate checks for small 0-extension graphs.
- A [browser walkthrough](https://micho123az.github.io/hivetabs-graphcheck/) with a cut puzzle, decimal experiment and timing comparison.
- A reproducible [benchmark](benchmarks/README.md) with exhaustive enumeration and an optional NetworkX cross-check.
- Python 3.11 and 3.14 CI jobs that replay the reference suite.

## Next priorities

| Question | What would count as progress? |
| --- | --- |
| Can users test their existing solver more easily? | A worked import example that preserves rational inputs, validates an assignment and handles multiple optima. |
| Can we diagnose expensive searches? | Report why branches were skipped and keep the result inconclusive after a limit. Compare with the recorded cases. |
| Can we reduce a failing graph automatically? | A reducer that removes unnecessary edges while preserving a supplied disagreement, with a reproducible before-and-after example. |
| Do these checks help beyond synthetic inputs? | Add a redistributable, independently sourced case with provenance, input format and a reference answer. |

## Longer term

Explore how the same exact checks might help allocation and fairness tools.
Those models need their own objectives, assumptions and validation before
they can be supported. Today the solver is specific to graph 0-extension.

[Propose a case or integration](https://github.com/MICHO123AZ/hivetabs-graphcheck/issues/new/choose).
Include the smallest input you can share and what you want to test.
