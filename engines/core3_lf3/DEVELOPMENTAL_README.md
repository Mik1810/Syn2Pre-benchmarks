# SynPre Developmental 01 — persistent constructive alternation

This research release extends SynPre Student Release 04 + Linguistic Assimilation 01. The existing SynPre 2.0 core, OS, educational files and sensory dashboard are unchanged. `developmental.py` is a new bounded host controller. It stores generated observers and their dependencies in the native OS namespace `dev.*`; an active bank of up to 12 episode winners participates in later observations. Each cycle has a chronological training/validation split, native regulation, predictive-equivalence reification, and native composition/quotient. The class observer is a native finite relation; lookup caches are constructed by executing its native table. Frozen predictions are executed through the native composed relation (with marginal backoff if a context is unknown). The candidate scoring/partitioning and scheduler are Python, not autonomous native machine rules.

## Installation and use

The full release includes the original dashboard (`bash launch.sh`) and the new persistent console (`bash launch_developmental.sh`). The add-on can be extracted into an existing Student Release 04 installation **with Linguistic Assimilation 01 already installed**. Stop other processes before editing a shared installation; the new console uses its own checkpoint and does not change `lab_state.json`. It requires NumPy and the existing dependencies of Release 04. On Linux the launcher prefers `.venv/bin/python`, otherwise `python3`.

```sh
bash launch_developmental.sh --state newborn.json
bash launch_developmental.sh --adult --state adult.json
```

A pre-existing checkpoint takes precedence over `--adult`; use a distinct name or explicitly `--new` to discard that checkpoint. `:new` and `:adult` also replace the console's active state. Save a separate checkpoint before resetting. The old browser console is not wired to the developmental controller; it continues to support the original modalities and curricula.

```text
:help
:status
:begin framed
:run examples_dev/xor_source.txt
:end
:save checkpoints/experienced.json
:begin framed
:run examples_dev/xor_target16.txt
:status
012
:predict
:quit
```

In framed mode each record contains three input symbols and a target; the first input in the XOR example is a distractor. `012` supplies the three inputs for a new frame (without its target); `:predict` returns the next-symbol distribution without acquiring an answer. Supply the actual fourth symbol only when feedback is available. The target uses a fixed but undisclosed permutation of XOR outputs. The example files contain digit symbols 0–7, separated by whitespace. In `:begin stream` all symbols are observations and possible completion targets, with lags 1–8. Type digits or `:run FILE`. Framed mode uses lags 1–3. Automatic cycles run at 16,32,64,128,... targets, and every 128 thereafter. `:cycle` explicitly requests an extra cycle. `:end` commits the final observer if validation beats the training marginal by 0.05 BPS and its training partition has more than one class. The episode boundary is supplied by the user. Old objects remain inspectable even when not in the active bank. `:objects`, `:inspect NAME`, `:execute NAME minus=...`, `:save FILE`, `:restore FILE`, `:status` and `:quit` are supported. The console autosaves after feeding and state changes.

## Experimental protocol

```sh
OPENBLAS_NUM_THREADS=1 python3 benchmark.py . --reps 8 --streams --out results_dev.json
OPENBLAS_NUM_THREADS=1 python3 lifecycle.py . --reps 3 --out lifecycle_dev.json
```

Use the release virtualenv Python if appropriate. Independent deterministic seeds 0–7. Source education: three chronological 256-frame episodes (XOR, AND, OR), or shuffled outcome controls. Eight target tasks independently generated and relabelled; target branches start from identical source checkpoints for each seed and machine. Target checkpoints 16,32,64,128; 256 independent test frames; test not used by the selector. Fixed control uses lag 2 with matched count smoothing, not literal Lab.step. Active readout uses native Core execution. The fresh controls have within-episode feedback but no previous source bank. Adult generates ten nontrivial binary truth functions by native execution of taught AND, OR, NOT and an explicitly supplied three-bit lifting interface. Bounded generic compositions include binary and nested ternary functions. There is no task-specific formula in candidate generation. Adult searches more candidates; sample efficiency is not compute efficiency. Candidate scoring count and native learning ticks are included; ticks exclude frozen examination queries and initial curriculum/logic-library construction. A repeated examination does not update the learning policy (only native audit counters).

Stream benchmark: 15 families from the preceding study, 256 training symbols; frozen test of 128 later symbols with eight warmup context symbols. Five modes: fixed, raw newborn, alternating newborn, raw adult, alternating adult. The raw controls have access to the same raw lag/pair/triple candidates (and, for the adult, logic candidates), but no class feedback. Across all conditions, the chronological training prefix is 75% of observed target positions and validation the final 25%. A selected observer is refitted on observed evidence. Within-episode feedback can inherit representations previously trained on data that are now in the validation suffix; validation is therefore a developmental heuristic, not an independent statistical estimate. Independent frozen examinations are the comparison endpoint.

Lifecycle test: three seeds, newborn and adult, nine serial target episodes, with explicit frozen recall of every previously learned readout after each subsequent episode and after checkpoint restore. Original adult instruction definitions fingerprinted. This demonstrates preservation and addressable recall, not automatic detection of which old task is requested.

## Boundaries

- Eight-symbol fixed interface; task framing and episode boundaries supplied, raw streams supported separately. No live language model.
- Native core unchanged; host computes equivalence classes of normalized empirical counts, bounded candidate expressions and cycle timing. No self-modifying scheduler or general theorem of developmental fertility.
- Exact extensional composition and full witness scans, not sparse computation. Local cache and retained relation tables are finite. The active bank is bounded; archived relations/dependency graph grow with experience. No automatic garbage collection or memory-budget optimization.
- Predictive equivalence is empirical and task-relative. Learned class IDs are arbitrary addresses, not numerical semantics; bitwise operations apply to typed raw/Boolean expressions, not class IDs. Selection can overfit and negative transfer is possible.
- Previous educational objects are preserved; their mathematical and linguistic capabilities have not all been re-examined here. Only the Boolean calculus is explicitly recruited by the new typed interface. The old sensory browser does not automatically invoke developmental observers.
- This is a persistent research architecture and reproducible benchmark, not a fully autonomous general intelligence. It establishes a new operational developmental mechanism that can be used as a frozen research baseline.
