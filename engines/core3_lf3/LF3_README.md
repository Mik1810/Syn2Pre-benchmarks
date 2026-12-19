# Syn²Pre Core 3 LF3 — experimental reference branch
15 December 2026

LF1 and LF2 remain immutable. LF3 implements the residual-gated plasticity candidate with two shared constitutive rules, one coefficient per contrast connection and no run-time research-mode selector. The typed kernel has one B1 and one B2 population for each relation. The machine instructions remain `observe` and `maintain_actuality`.

## Constitutive source

Read `synpre/plasticity.py` first. The same `phi(mass, identification)` accumulates identification mass at both fields. The same `psi(contrast, distinction, discrepancy, mass)` changes contrast at both fields. The numerical log precision is derived as `-contrast/2`; it is not separately stored. `synpre/coupled.py` and `synpre/unified.py` supply the local observation geometry and call the shared rule. B1 stores `contrast1` as a witness-by-coordinate array; B2 stores `plastic2` as sparse pairs of contrast coefficients, one per boundary. Missing sparse coefficients are zero. No field-dependent branch exists in the constitutive plasticity functions. The exact singleton, zero-contrast B2 shortcut skips zero updates; exact probes retain the candidate's exact support semantics, including bypass of graded contrast on singleton/indicator evidence. This branch is a compact refactor of the tested residual-gated candidate, not a new equivalence/quotienting mechanism.

## Run

    bash launch_dyad.sh

Open http://127.0.0.1:8787. Or `bash launch_dyad.sh --terminal`. Educate a newborn: the version-5 checkpoint stores the new compact state and deliberately rejects LF2/version-4 states because LF2 had independent contrast parameters. The launcher's default checkpoint has a new name. The existing OS observation interface remains unchanged; legacy raw and structural educators are compatibility paths, not implementations of the shared plasticity law.

    :new
    :sequence parity 1 s
    :learn
    0 1 1 0 1 1 0 1 1 0 1 1
    :freeze
    :context
    0 1
    ?
    :observation
    :inspect parity

## Verify and reproduce

    bash launch.sh --lf3-verify
    bash launch.sh --field-verify
    sha256sum -c CORE3_LF3_SHA256SUMS

With dependencies installed, from the distribution root:

    OPENBLAS_NUM_THREADS=1 PYTHONPATH=. python lf3_study/sequence.py lf2_study/samples.json LF3 lf3_replay all
    OPENBLAS_NUM_THREADS=1 PYTHONPATH=. python lf3_study/extended.py lf2_study/extended_samples.json LF3 lf3_extended
    OPENBLAS_NUM_THREADS=1 PYTHONPATH=. python lf3_study/equivalence_probe.py lf3_probe.json
    OPENBLAS_NUM_THREADS=1 PYTHONPATH=. python lf3_study/timing.py lf2_study/samples.json lf3_timing.json
    bash launch.sh --script-batch school/experiments/script_batch.json --output-dir lf3_school_replay

For the matched prototype, extract a fresh LF2 copy, apply the overlay from the previous LF2 Plasticity Investigation archive and run the same probe and timing scripts with its root on PYTHONPATH and SYN_PLASTICITY_STUDY=local. LF3 itself has no such switch. See `lf3_evidence/` for the new experiments, comparisons and actual logs. The inherited `lf2_study/` evidence refers to LF2, not this branch.

## Design boundaries

The shared update law is independent of field identity, but the local distinction geometries still differ: B1 uses the competitive real residual geometry and B2 the distribution affinity/exposure geometry. Identification still accumulates exact witnesses rather than discovering graded equivalence classes. Phi and psi are separate plasticity laws, not extra machine instructions. The experiment retains the existing teacher-supplied observation windows and OS compatibility paths. Native workstation and universal boot remain LF1 Port 1; this package is the Python reference branch.
