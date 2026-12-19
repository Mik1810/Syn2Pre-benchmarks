# Syn²Pre Coupled Dyad Core 02 — split identification/differentiation fields

Experimental branch; do not overwrite the frozen Bodyless newborn or Core 01. The OS-facing `Core` and `Instruction` signatures, OS command language, scripts and exact compatibility paths are unchanged from Core 01. Educate a newborn: adaptive Core 01 checkpoints are not interchangeable with Core 02. Legacy uneducated/structural checkpoints retain the original compatibility path.

## Launch

```sh
bash launch_dyad.sh
```

Open http://127.0.0.1:8784. `bash launch_dyad.sh --terminal` starts the terminal with a separate Core 02 checkpoint. `bash lecture/run.sh --port 8792` starts the existing lecture observer. Try `:script lecture/scripts/wine_raw_dyad.syn` or any `school/experiments/records/*.syn`. `:inspect` exposes the new acquired maps. The original Core 01 source is `synpre/coupled01.py` for comparison (not a selectable checkpoint runtime); `launch_reference.sh` runs the original School semantics.

## Organization

`(R_phi B1 R1_psi) (R2_phi B2 R2_psi) (B1 <-> B2)`.

The OS minus/plus endpoints remain independent of the operator distinction: either endpoint can be observed or realized. R_phi retains original real realizations; R_psi measures distinct residuals, not those realizations themselves. At B1, `Instruction.Y` holds phi witness realizations, `P1` the separate reflection anchors, presently copied from the extensional acquisition to preserve the original OS's witnesses. `h1`, `lp1` are learned reflection offsets and log precision. At B2, `Y2` holds paired B1 identifications and `P2` holds experienced signed distinctions from the undisclosed mass-normalized activity. Both consolidate with the same selected prototype during acquisition; `h2`, `lp2` evolve via the same contrast plasticity rule as B1. B2 remains an actual independently reflected and realized field. Signed realized distinction is returned to B1 in both education and examination.

The `psi` log response for b is `sum(h_bj - exp(lp_bj)*r_bj^2/(2*rho)) - cost/2`. The relative residual r is measured only on observed coordinates. First-boundary reference dispersion is still acquired via running second moments. At B2 the activity representation is dimensionless. For the default competitive variant let E_b be the sum of squared relative residuals for b, w the nearest witness, Q the second-nearest query distance (closest positive distance on exact ties), D_w the squared separation from w to its nearest distinct projected witness. Then `rho = min(Q,D_w)/d_active`, floored by the inherited numerical guard. d_active is the count of nonconstant observed encoded coordinates, at least one. If all projections coincide, the inherited fallback separation is 1. This is a local-in-the-current-competition scale derived from the witness state, not an independently tuned global temperature or stored relevance variable. It is not strictly per-synapse computation: finite semantic implementation evaluates competing witnesses and derives pairwise distances. The dimension correction is not a proof of redundancy invariance. B2 uses the same competitive radius formula. Signed return `sign(d)*log1p(n*abs(d))` uses d = mean of the two realized B2 distinction vectors on B1 addresses. The older positive-only return remains an ablation.

`dyad` results expose `r1_phi`, `r1_psi_actual`, `r1_psi_radius`, `r1_observed_mask` and each cycle's `r2_psi`, `r2_distinction`, `r2_minus`, `r2_plus`, `feedback`. `r1_psi_actual` is summed normalized residual energy by witness. The existing lecture field visualizer still displays B1/B2/B1; it has not been redesigned to display the new four real fields. The core query is frozen unless explicitly educating or committing an internal step.

## Reproduction

```sh
bash launch.sh --dyad-verify
bash launch.sh --script-batch school/experiments/script_batch.json --output-dir school/results/split02
python3 compare_split.py
python3 compare_competition.py
SYNPRE_PSI2_RADIUS=competitive python3 compare_symmetric.py
python3 compare_dim.py
```

Use `.venv/bin/python` if NumPy installed only there. Core 02 defaults: `SYNPRE_PSI_RADIUS=competitive`, `SYNPRE_PSI2_RADIUS=competitive`, `SYNPRE_PSI_DIM=1`, `SYNPRE_PSI2_DIM=1`, `SYNPRE_DYAD_RETURN=contrast`. Each newly acquired state retains these constitutive experiment choices in its checkpoint; set env before newborn education to reproduce ablations. `SYNPRE_DYAD_FEEDBACK=0` is an explicit coupling ablation, not an ordinary regulative parameter. First-level radius policies: global, neighbor, compact (quarter radius), competitive, query, winner. Second-level policies: global or competitive. The compact factor and all alternative policies are exploratory, not prescribed by the architecture. `compare_split.py` and `compare_competition.py` reproduce dimension-uncorrected probes; `compare_dim.py` tests the dimension correction at one or both levels. `diagnose_split.py` is a simpler uncoupled frozen data diagnostic. Existing lecture scripts issue temperature commands, but they do not influence the new graded computation. The fixed default is selected after exploratory reuse of the existing test splits; these measurements are not a fresh independent generalization assessment.

## Limits

The default symmetric dimension-corrected branch restores the reference Wine and Iris accuracy and most Digits and numerical sequence competence. Sine interpolation is better than Core 01 but still worse than the original externally tuned reference; extrapolation remains poor. All nine scripts complete; the exact paths are historical compatibility paths, not a proof of emergent quotienting/composition. B1 extensional anchors and B2 prototype birth/capacity, initial precision, learning rate, signed return formula, and finite cycle budget remain inherited implementation choices. Unclamped activity still settles. The dimension correction does not solve independent scaling of irrelevant or duplicated coordinates. Reference dispersion and nearest-competitor radius are not yet fully emergent from phi/psi plasticity. Nearest-distance computations may cost O(n^2) per new mask and acquisition; this is a NumPy semantic prototype, not the native boot kernel or a physical local realization. The frozen reference is unchanged.
