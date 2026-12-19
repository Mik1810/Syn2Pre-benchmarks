# Syn²Pre Core 3 LF2 — experimental limbo branch
15 December 2026

LF1 remains immutable. LF2 unifies B2 as a single population of pairs of whole B1 actualities. There is no adaptive/temporal object tag, capacity, novelty cutoff, or fixed internal relaxation budget in the typed kernel. The two instructions are `observe` and `maintain_actuality`. A typed relation must be educated from a newborn; LF1 acquired checkpoints cannot be restored as LF2.

## Run

    bash launch_dyad.sh

Open http://127.0.0.1:8786. Or run `bash launch_dyad.sh --terminal`. In Human Control:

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

The complete single B2 population is under `dyad_state.population` in the inspection. A key `u:v` means a pair of singleton actualities; a JSON pair of sparse vectors is the lossless encoding of a distributed pair. No object-type flag is stored. The context reset changes actuality, not acquired population.

## Reproduction

    bash launch.sh --lf2-verify
    sha256sum -c CORE3_LF2_SHA256SUMS
    OPENBLAS_NUM_THREADS=1 PYTHONPATH=. python lf2_study/run.py lf2_study/samples.json LF2 lf2_study/replay all
    OPENBLAS_NUM_THREADS=1 PYTHONPATH=. python lf2_study/extended.py lf2_study/extended_samples.json LF2 lf2_study/replay_extended
    OPENBLAS_NUM_THREADS=1 PYTHONPATH=. python lf2_study/mixed_exposure.py

Run from the release root with NumPy installed; the launcher creates a virtual environment. Use `.venv/bin/python` in the commands if dependencies are installed there. The run scripts retain per-newborn states and all growth checkpoints. The original sequence comparison uses 384 training frames and 95 subsequent predictions per run, with held-out observed context, no target leakage. Frozen independent and live exams are separate. The extended set includes the original categorical text reruns and five seeds each of typed DFS trees, branching graph visits, and direction-dependent graph visits, ordered and shuffled. The mixed-exposure experiment explicitly presents additional partial-to-full actualities in the same field.

`lf2_study/family_means.csv`, `extended_means.csv`, `mixed_exposure.csv`, `matched_lf1_lf2.csv`, `verification.json` and `audit_counts.json` summarize the evidence. Individual runs are JSON. `original_development_growth.csv` is the December 4 baseline; all 2200 B1/B2 growth counts match. `summary.csv` and `growth.csv` retain the preceding Core 1/LF1 comparison. `school_release` and `lecture1.json` through `lecture4.json` contain the regression runs. Native boot and workstation images are still LF1 Port 1; this package is the Python reference branch.

## Scope

Use typed `:relation` and `:sequence` for LF2. Historical raw-stream, explicit composition, quotient, assimilation, grid, search and other legacy educators are retained as compatibility paths, not evidence for the LF2 architecture. Their older documents and tests remain historical. See LF2_AUDIT.md for the architectural audit and next issue exposed by the experiments.
