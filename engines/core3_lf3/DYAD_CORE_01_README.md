# Syn²Pre — Coupled Dyad Core 01

Experimental branch of School 04 / CoreISA 0.1. Not a replacement of the frozen newborn. The branch is intended to permit the same existing School 04 scripts to interrogate a new graded core directly.

## Start

Extract into a new directory, **not over your frozen distribution**. In the extracted `Syn2Pre_Coupled_Dyad_01` directory:

```bash
bash launch_dyad.sh
```

Open http://127.0.0.1:8783. The checkpoint is `dyad_checkpoint.json`. To run the original completion semantics within this branch (separate checkpoint/port), run `bash launch_reference.sh` and open http://127.0.0.1:8782. Use `bash launch_dyad.sh --terminal` for the text console. Use `bash lecture/run.sh --port 8791` and open http://127.0.0.1:8791 for the lecture experiments; Part II displays actual B1-before, B2, B1-after fields. Legacy lecture screenshot files in `lecture/captured/` are reference screenshots, not new-core captures.

From Human Control:

```
:script lecture/scripts/wine_raw_dyad.syn
```

Or use any existing script, for example `:script school/experiments/records/iris.syn`. To observe a mixed record:

```
:script lecture/scripts/mixed.syn
:observation
:inspect mixed
```

`:inspect` includes the serialized `dyad_state` and may be large. `:observation` summarizes B1 and B2 size. Complete graded queries report `temperature_source=acquired_psi` and include the actual coupled traces in structured results. The legacy `:inference temperature=T` remains accepted but has no effect on the new graded path. `:inference hard=true` explicitly retains the historical exact support semantics.

## Core organization

For a typed observation relation, its original B1 witness table remains the actual realization map phi1. Each B1 connection has an acquired response offset h and log precision l. For a known coordinate j the reflection log-response is h_bj - exp(l_bj)*((x_j-phi_bj)/s_j)^2/2. Missing coordinates do not contribute. The response plus log mass is normalized to activity. Phi realizes the weighted contraction. B1 stored observations remain in their original units.

R2^- and R2^+ are B1-address activity spaces. At acquisition, B2 experiences paired B1 reflections from the two boundaries. B2 retains and consolidates these actual pairs as its own symbolic objects. B2 uses the same psi/phi arithmetic and the same contrast plasticity law as B1. The conjunction of observations induces an activation difference against each partial reflection; this drives local offset/precision plasticity. B2 also updates phi by incremental consolidation of a selected prototype. This is a concrete implementation choice, not a proof of the canonical minimal constitutive laws.

During completion, B1 first reflects the observed boundaries. B2 reflects these B1 activities, realizes two B1 activity patterns, and feeds their combination back into B1 reflection. The two actual fields then reflect again. There are two numerical cycles per ordinary frozen query. B2 acts back during acquisition as well. Feedback is an additive log-response log(1+n*g), where n is the current B1 address count and g is the mean of the two realized R2 activity vectors. B2 is not a class-specific readout. Its state is serialized alongside B1.

The `Core.execute(I,minus,plus,*,temperature,mode,sweeps,hard,tolerance)` signature, ordinary result keys, `Instruction` constructor compatibility and `BipolarOS` API remain intact. `synpre/os.py`, `synpre/primitives.py` and original exact `dyad.py` are byte-identical to the reference. `observations.py` has a small acquisition hook because typed observations construct/replace instruction tables and expand symbolic vocabularies; that hook transfers acquired state by address/coordinate. Extra diagnostic keys are additive. `energy` keeps the historical raw residual scale for comparison, not the new log-response. `reflection_response` reports the latter. Work counts witness evaluations in the semantic implementation.

The branch defaults to the new graded path **only for newly acquired typed relations**; generic untyped objects, binary grids, direct/local and exact-hard execution retain legacy semantics. A legacy checkpoint loads, but does not silently reconstruct B2 chronology; start from a newborn to acquire the dyad. A new checkpoint is intended for this branch; it is not guaranteed loadable by the old core. `Core.reverse` transports both learned maps. Compose, quotient and assimilate retain the original structural algorithms and mark adaptive-state transport as unsupported in the resulting object's provenance; they do not silently claim to preserve adaptive semantics. The original source is preserved as `synpre/core_legacy.py` and `observations_legacy.py`; the original audit is untouched.

## Reproduction

```
bash launch.sh --dyad-verify
bash launch.sh --legacy-verify
bash launch.sh --script-batch school/experiments/script_batch.json --output-dir school/results/dyad01
SYNPRE_CORE=legacy bash launch.sh --script-batch school/experiments/script_batch.json --output-dir school/results/reference01
python3 dyad_compare.py
```

Use the distribution's `.venv/bin/python` instead of `python3` if NumPy is installed only there. `--legacy-verify` executes original School 04 behavioral assertions in legacy mode, checks archived core hash and unchanged OS/dyad/primitives hashes. Historical hash-pinned verifiers deliberately reject the modified experimental core. `dyad_evidence/results.json` and logs record the executed comparisons; `dyad_results.json` and `dyad_verification.json` are reproducible outputs.

Ablation in Python: `core.dyad_execute(I,minus,plus,coupling=False)` evaluates the passive B2 condition on an acquired object. `SYNPRE_DYAD_FEEDBACK=0` is an experimental ablation for both acquisition and execution. Do not mix checkpoint histories between conditions. `core.dyad_step(I,steps=8,commit=False)` exposes unclamped internal alternation from the last acquired actuality; `commit=True` writes only the new actualities. Standard frozen queries do not commit or update acquired maps.

## Limits and interpretation

- Numerical performance is not yet a replacement for the reference. Wine 33/34 from raw data; digit full/masked 95.7/92.0%; Iris 23/30 vs 29/30 reference; numerical series RMSE .2433 vs .05653; sine interpolation RMSE .3923 vs .00450. Same existing splits; no validation temperature search for the new path. Exact recurrence remains 100% via the legacy hard path.
- Both fields affect one another numerically. Disabling feedback changes the acquired psi1 and both fields change in the reciprocal cycles. Unclamped activity settles rapidly; this is not evidence of autonomous reorganization.
- Reference real-coordinate dispersion is still acquired via running mean/second moment, not emergent solely from contrast plasticity. The code uses globally normalized activation in the NumPy semantic implementation. No independent externally tuned temperature or feature relevance is used in graded dyad inference, but inherited rate, clipping bounds, B2 capacity 32, initial precision, birth threshold, two-cycle budget and the feedback response formula remain. Capacity safety fallback is reported in provenance. This is not a physically local implementation or a proof that two primitives suffice.
- B1 still grows extensional witnesses under the OS contract. B2 uses a numerical novelty rule and selected-prototype consolidation rather than genuinely autonomous birth/quotienting. No learned scheduling or adaptive temporal horizon. Structural adaptive composition and quotienting remain open. The new state representation is a research approximation to experienced identifications and distinctions, not a full implementation of symbolic quotient dynamics.
- The branch passes the new verification and compatibility suite, but the original graded numerical assertions are not guaranteed under the new semantics. Browser/server data paths and JS syntax were tested, not a fresh browser screenshot. Existing reference benchmark and manual contents describe the old core.
