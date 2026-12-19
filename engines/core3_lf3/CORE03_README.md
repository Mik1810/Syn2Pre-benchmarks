# Syn²Pre Coupled Dyad Core 03 — input-driven actuality

Experimental branch of Core 02. The original Core 02 archive is unchanged.

## State contract

The new core entry points are `Core.observe(I, minus, plus, ...)` and
`Core.maintain_actuality(observed, commit=True)`. A live event is processed as
`maintain_actuality(observe(actual_present))`. A frozen examination or explicit
masked window is a counterfactual observation (`commit=False`). No background
clock or external scale selector has been added. `:freeze` freezes acquisition,
not the present on live input. `:context` resets the live actuality, not acquired
relations. Actual inputs are distinct events even if their values repeat.

The inherited numerical Core 02 reflection geometry is unchanged. The new
`synpre/actuality.py` implements the state interface, and stores sparse temporal
B2 witnesses (ordered pairs of B1 witness addresses) in `dyad_state.actuality3`.
Their masses are acquired during ordinary sequence education. For a live
sequence, the preceding B1 actuality and current B1 evidence jointly constrain
those B2 witnesses, whose destination marginal realizes the new B1 actuality.
For unseen transitions the live path falls back to the independent observation
and records `temporal_used=false`. Independent CSV rows are never connected by
artificial temporal edges. The temporal B2 family is an exact relational
instantiation, not yet a unified graded plasticity implementation with the
existing B2 boundary-experience family. Numerical state schema 2 is retained;
`actuality3.version=3` marks the extension. Core 02 checkpoints have no acquired
temporal edges; newborn education is recommended. Bilateral reversal retains
numerical maps but drops temporal edges (reversal of boundaries is not reversal
of time). The OS and external command grammar remain intact; observations.py
is the input adapter updated to distinguish live events from probes.

## Launch

`bash launch_dyad.sh` then open http://127.0.0.1:8785 .
`bash launch_dyad.sh --terminal` starts the terminal instead.
The lecture observer: `bash lecture/run.sh --port 8793`.

For a live demonstration, enter these lines in Human Control:

```
:new
:sequence parity 1 s
:learn
0 1 1 0 1 1 0 1 1 0 1 1 0 1 1
:freeze
:context
0 1
?
1
?
:observation
```

A bare `?` observes the next position without committing it. An explicit
`1 ?` is an independent window, intentionally not a live forecast. Input the
actual next token to advance the state. `:observation` reports the temporal
object count, current B1 and temporal B2 actualities, and event count.

`python3 verify_actuality.py` or `bash launch.sh --actuality-verify` runs the
short three-seed causal suite. `python3 verify_dyad_core.py` runs the inherited
compatibility and graded verification suite. `python -m school.script_batch
school/experiments/script_batch.json --output-dir /tmp/core03-school` runs the
nine original batch scripts. Existing `:test` is intentionally independent,
including for sequence windows: it does not measure live temporal competence.

## What "two instructions" means here

Two state-transition entry points, not yet two irreducible arithmetic primitives.
The inherited graded kernel uses the Core 02 two-cycle numerical approximation,
reference dispersion, competitive distinction radius, learning rates, B2 cap
and birth rule. Hard, grid, composition, quotient, assimilation and other
legacy API operations remain compatibility implementations. Structural
quotients do not transport adaptive temporal state. There is no new fixed
physical clock, autonomous temporal scale discovery, or demonstrated autonomous
symbolic growth. The sequence adapter still uses the educator's declared window
order; the temporal extension gains one context step without increasing it.
The finite temporal example is mathematically an empirical order-two predictor;
its point is persistent relational actuality, not beating that baseline.

See `core03_evidence/` for the actual results, including the two completed long
runs (five requested, stopped by execution limit) and three shorter completed
release runs. Numerical results are repeat evaluations of Core 02's existing
splits, not fresh independent model selection.
