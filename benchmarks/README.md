# When does search pay off?

We compared HiveTabs with an independent Python implementation that checks every
labeling on **360 distinct synthetic graphs**. Both methods returned the same
exact optimum in every case. The suite spans 624,280 complete assignments across
one pass. HiveTabs found a minimum in fewer milliseconds on 185 graphs.

**First takeaway.** A tiny search space can make a simple loop cheaper.
Once there are thousands of assignments, skipping whole branches often pays off.
The largest graphs in this experiment are still small.

| Possible assignments per graph | Graphs | HiveTabs median | Exhaustive median | HiveTabs faster | Median paired E/H |
|---|---:|---:|---:|---:|---:|
| 8–64 | 120 | 0.1845 ms | 0.0842 ms | 0 | 0.40× |
| 243–256 | 120 | 0.4691 ms | 0.4934 ms | 66 | 1.07× |
| 4,096–6,561 | 120 | 1.1690 ms | 11.5322 ms | 119 | 10.27× |
| All sizes | 360 | 0.4073 ms | 0.4934 ms | 185 | 1.04× |

E/H divides exhaustive time by HiveTabs time **within each graph**, then takes
the median of those ratios. Above one favors HiveTabs. Time columns separately
summarize the medians for each method. Values are rounded. The nearest-rank
95th percentiles across all per-graph medians were 4.3133 ms for HiveTabs and
26.6953 ms for exhaustive search.

## Compare with a specialized solver

With two terminals, the cost is the distance between the terminals multiplied
by the weight crossing a cut. Thus an s–t minimum cut solves these cases.
We used [NetworkX minimum_cut](https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.flow.minimum_cut.html)
with preflow-push, integer capacities and graph construction inside the timer.
All 120 optimum costs agreed. We did not apply this reduction to three or four terminals.

| Two-terminal cases | HiveTabs median | NetworkX median | NetworkX faster |
|---|---:|---:|---:|
| 8 assignments | 0.1006 ms | 0.1472 ms | 0/40 |
| 256 assignments | 0.3805 ms | 0.2906 ms | 23/40 |
| 4,096 assignments | 0.9698 ms | 0.4183 ms | 31/40 |

For larger two-terminal jobs, try a dedicated minimum-cut solver first.
HiveTabs can serve as an independent check on a smaller example.

## What makes a case difficult?

| Family | Construction | HiveTabs faster than exhaustive | Median paired E/H |
|---|---|---:|---:|
| Path | Free chain with terminals attached at spaced positions, line metric | 35/72 | 0.93× |
| Sparse | Chain plus occasional edges, line metric | 36/72 | 0.98× |
| Dense | Many additional edges, cycle metric on labels | 33/72 | 0.79× |
| Anchored | Heavy terminal links, unit distance between distinct labels | 48/72 | 2.11× |
| Precision | Weights just above one, unit distance between distinct labels | 33/72 | 0.67× |

A strong terminal preference makes some partial assignments costly immediately.
Exact fractions and repeated lower-bound calculations also cost time. For
example, seed 813754 visited just 545 of 5,461 full-tree nodes, yet took
8.3564 ms versus 4.8193 ms for enumeration. Counting nodes alone would miss this.
The overall median fraction of nodes skipped was 93.93%. This compares with the
complete k-ary tree, including its internal nodes. The exhaustive implementation
iterates over leaves directly.

**Separate limit test.** Six pairs have opposite terminal preferences of weight
one and an internal edge of weight three each. Each pair pays at least one,
attained by giving both vertices the same label. The optimum is six.
With a deliberately low 100-node cap the result is inconclusive. The default
search finished in 139 nodes. This control is outside the 360 timed cases.

## Reproduce the measurements

From the repository root with Python 3.11 or later, run any of the following.

```sh
python benchmarks/verify.py
python benchmarks/run.py --quick
python benchmarks/run.py --output my-run.csv
```

The verifier reconstructs all inputs, checks their hashes and trial medians,
recomputes the exact answers using HiveTabs and enumeration, and checks
both assignments. It does not remeasure historical times or run NetworkX.
The quick command runs 30 small and medium cases with one timed repetition.
The full command writes five trials per graph. Pick a fresh output filename.

For the optional two-terminal comparison, use a separate environment with
Python 3.14 and the same NetworkX version as the recorded run.

```sh
python -m pip install networkx==3.7
python benchmarks/run.py --networkx --output with-cut.csv
```

[Raw trial data](results.csv) · [Generator and timing code](run.py) · [Replay](verify.py)

## Protocol and limits

- CPython 3.14.3, Windows 11, AMD64, NetworkX 3.7. One machine, one process.
  No CPU isolation. Short timings vary with system load and hardware.
- Five families × three sizes × three terminal counts × eight seeds.
  For k = 2, 3, 4 the free vertex counts are (3,3,3), (8,5,4) and (12,8,6)
  respectively by size. The generator and case order use seed 813507.
  Every row records the case seed and a SHA-256 digest of the input.
- One untimed warm-up per method and graph. Then five timed trials in shuffled
  order using perf_counter_ns. Each pipe-separated trial field contains raw
  nanoseconds. We compare per-case medians. No slow cases were dropped.
- Start from the same in-memory input. Include construction, solving and label
  recovery. Exclude imports, data generation, file I/O and rescoring.
  HiveTabs validates input and uses its default 100,000-node limit. References
  assume valid inputs and scale rational weights and distances separately to
  integers by common denominators. Dividing by the product of those denominators
  restores the exact objective. All returned labelings are rescored with HiveTabs.
- The cases mix graph structure, metric, weight and size changes. Results
  describe this suite only. They do not isolate a causal effect, establish
  performance on real production data or predict a speedup over general optimizers.
  The worst-case search remains exponential. The benchmark stops on mismatches
  or unexpected limits rather than reporting a partial sample.
