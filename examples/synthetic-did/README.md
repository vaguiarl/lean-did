# Fast synthetic difference in differences

[Read the mathematics](https://github.com/matheconlib/matheconlib/blob/e03234da4c187589c52b99c9300ee6c55d1f9449/docs/SyntheticDiDClosedForm.md) ·
[Open the Lean result](https://github.com/matheconlib/matheconlib/blob/e03234da4c187589c52b99c9300ee6c55d1f9449/MathEconLibExamples/Econometrics/SyntheticDiD/Cancellation.lean) ·
[Inspect the county design](https://bcallaway11.github.io/did/reference/mpdta.html)

With three pre-treatment dates, the donor calculation needs a three-by-three
system on a proposed support. A valid sign check makes the solution global.
When both fits are interior and only the donor penalty is positive,
the time regression yields the same treatment effect by itself.
The [two-donor test](https://github.com/matheconlib/matheconlib/blob/e03234da4c187589c52b99c9300ee6c55d1f9449/MathEconLibTest/Econometrics/SyntheticDiDClosedForm.lean)
shows why dropping a date can break that shortcut.

## Reproduce the results

From this directory, run `bash run-closed.sh`. To use a local copy, run
`bash run-closed.sh /path/to/mpdta.rda`. The script works in a temporary
directory and leaves the archived outputs unchanged. It needs Bash, curl,
shasum, rustc, Julia and R. R decodes the source file. Rust fits the models
and Julia checks the three original fits using exact arithmetic.
For just the synthetic scaling exercise, use

~~~sh
rustc --edition 2021 -O accelerated.rs -o /tmp/sdid-accelerated
/tmp/sdid-accelerated --scale
~~~

The script checks hashes for both the [public data](https://github.com/bcallaway11/did/blob/9ead26b9d37c7f2bc202bebc4f5e8220ab7e8c13/data/mpdta.rda)
and the extracted panel. The outcome is log teen employment. We compare
40 counties first treated in 2006 with 309 never-treated counties, 131
first treated in 2007, and the 440 together. We fit 2003–2005 and evaluate
2006 only. The [aggregate estimates](results.csv) are the reference for the
independent check. The [MathEconLib guide](https://github.com/matheconlib/matheconlib/blob/e03234da4c187589c52b99c9300ee6c55d1f9449/docs/SyntheticDiD.md)
explains which causal assumptions the calculation would need.

## Timings on an Apple M1

All comparisons use the same Rust compiler, data, objectives and post period.
The reference is our previous projected-gradient solver with a final
linear solve on the estimated support. The accelerated route tries the
analytical weights directly. The existing time fit is shared across methods.
Times are batch medians with rustc 1.90.0 and `-O`. Speedups are medians of paired ratios.
See the [complete timing output](measurements.txt).

| County donor pool | Reference, µs | Direct, µs | Full fit | 256 targets, ms before → after | Batch speedup |
|---|---:|---:|---:|---:|---:|
| Never treated | 421.75 | 39.70 | 10.54× | 51.64 → 1.094 | 47.55× |
| First treated in 2007 | 226.70 | 17.20 | 13.33× | 17.04 → 0.367 | 46.54× |
| Both groups | 558.34 | 55.20 | 10.13× | 72.05 → 1.296 | 55.48× |

**One fit.** Both methods start from in-memory groups, average the treated
outcomes, compute the donor penalty, center the data, fit donor and time
weights and return the effect. Reading the data, forming the groups,
process startup, compiling and independent cross-checks are outside the
timing. Each process warms up both routes and alternates their order over
15 batches of 80 fits.

**Repeated effects.** The 256 targets per pool comprise the original treated
mean and 255 fixed-seed resamples of 40 treated rows with replacement.
The comparison fixes the pool, penalty, pre and post dates and time solution.
Both timed routes include constructing the reusable slope matrix. Both exclude
shared preprocessing, computing the time solution and generating targets.
The baseline scans cached scores and uses the previous optimizer whenever
a negative score appears. The fast route first checks a coordinate bound,
scans if necessary and solves a small system on a revised support when needed.
The benchmark repeats a block 15 times per route. These are computational
workloads only. They do not provide bootstrap confidence intervals.

Of the 768 queries, 406 passed the coordinate check, 142 needed a scan
and 220 needed a new support. None fell back to projected optimization.
The largest absolute effect discrepancy was below 1.3e−14. These synthetic
resamples are conditional on the real three donor pools.

The controls in the log isolate the coordinate bound. Its contribution was
small. The main improvement came from recomputing the optimum after the set
of positive donors changed. A cap of 16 support updates and numerical
checks protect the batch client. It can still revert to the original solver.
No convergence guarantee for the update heuristic is claimed.

**Synthetic stress test.** The known treatment effect is 0.125 and the exact
time rule uses weights (0.2, 0.3, 0.5). We hold the number of pre dates at three,
simulate well-conditioned paths with positive donor weights and increase
the number of donors. Each timed fit starts afresh.

| Simulated donors | Reference, ms | Direct, ms | Full fit | Maximum absolute effect error |
|---|---:|---:|---:|---:|
| 1,000 | 1.418 | 0.127 | 11.15× | 8.94e−15 |
| 10,000 | 15.846 | 1.303 | 12.17× | 5.47e−15 |
| 100,000 | 201.669 | 13.180 | 15.35× | 1.85e−14 |

The stress test uses nine paired batches. Each batch has ten fits at 1,000
donors and one at each larger size.

These comparisons concern this implementation and these inputs. Long histories,
ill-conditioned regressions and sparse support can change the cost. The
three-date benchmark enumerates seven date supports. General-purpose solvers
for long histories would need another method for that step.

## Accuracy and verification

- The [exact Julia checks](closed-exact.txt) use the original
  stored outcomes and rational arithmetic extended by $\sqrt{10}$. The
  difference between SDID and the time regression estimate is exactly zero for the
  never-treated and combined groups. With the 2007 cohort it lies between
  0.000810012853 and 0.000810012854 log points. All three use the displayed
  zero time penalty from [Arkhangelsky et al.](https://www.nber.org/system/files/working_papers/w25532/w25532.pdf#page=6).
- The [Rust benchmark](accelerated.rs) checks weights, objectives,
  simplex feasibility, optimality gaps and effects. The [batch implementation](repeated.rs)
  compares all 768 effects against the projected solver. The comparison
  tolerances are floating-point checks. Lean proves exact identities and
  optimality conditions, without certifying the compiled Rust executable.

Victor H. Aguiar proposed pursuing an analytical, scalable synthetic DiD
estimator. Codex assisted with the derivations, proofs, implementation and
checks. No priority claim is made.
