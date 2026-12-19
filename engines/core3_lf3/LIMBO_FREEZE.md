# Syn²Pre Core 3 LF1 — limbo-frozen experimental reference

2026-12-14. This is not a final release and does not replace Bodyless 1.0 or any
previous archive. Develop further experiments on branches, not by modifying LF1.
The constitutive architecture is the reciprocally coupled B1/B2 dyad, using
identification (phi) and differentiation (psi), with two state-transition instructions:
`maintain_actuality(observe(actual_present))`. Input advances actuality; independent
counterfactual probes do not. No additional clock or global temperature has been
introduced in the adaptive graded path.

## Final simplification

For each admitted witness b, let m_b be its acquired mass and l_b its local log
response. Excluded witnesses have l_b = -infinity. All completion paths use the
same witness response and normalized contraction:

    a_b = m_b exp(l_b) / sum_c m_c exp(l_c)
    phi(a) = sum_b a_b phi(b)

Exact support is the special case of zero response for incompatible witnesses;
graded response is finite. Admitted finite responses retain the Core 02 numerical
exponent floor. Sparse addresses are equivalent to dense one-hot realization
maps. A temporal B2 edge (u,v) reflects the previous B1 actuality and current
B1 evidence, using its acquired outgoing conditional mass m_uv / sum_w m_uw.
It realizes the destination by the same contraction. This preserves Core 3's
causal semantics, including no-transition fallback, and does not introduce an
external temperature. See synpre/field.py and verify_unified_field.py.

The unification is at the response/contraction law: temporal edge storage and
spatial graded witness storage, and their acquisition/plasticity mechanisms,
remain different representations. Structural operations and binary-grid search
still have compatibility paths; the legacy explicit-temperature interface is
retained for uneducated/compatibility operations. This is not a proof of two
irreducible physical arithmetic primitives or autonomous scale discovery.

## Run and verify

    bash launch_dyad.sh
    # http://127.0.0.1:8785
    bash launch.sh --field-verify
    bash launch.sh --actuality-verify
    bash launch.sh --dyad-verify
    bash launch.sh --script-batch school/experiments/script_batch.json --output-dir /tmp/core3-lf1
    sha256sum -c CORE3_SHA256SUMS

`CORE03_README.md` documents the original Core 3 user interface. LF1 supersedes
its description of separate realization laws; the remaining limitations apply.
The acquired state format is unchanged from Core 03. Existing Core 03 checkpoints
can be loaded; use newborn education for comparative experiments. A different
build or experimental parameter policy should be labeled as a branch.

## Executed evidence

500 randomized dense/sparse and exact/graded comparisons passed, max error
6.661338147750939e-16. Three causal tests: mean accuracy 92.8412%, independent
47.7629%; 9/9 School scripts and all four lecture experiments ran. Lecture results
are numerically identical to previous Core 03 results (Wine 97.0588%, sequence
RMSE 0.05773355538, sine interpolation RMSE 0.01274251758). See limbo_evidence/.
These are regression tests on reused datasets, not independent generalization
claims. No claim that all existing tests or OS/hardware behaviours were retested.
