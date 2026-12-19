# SynPre — MaxClique problem education 01

## Architecture and scientific scope

Unchanged SynPre 2.0 kernel (`synpre/core.py`, `synpre/os.py`, `synpre/__init__.py`; same SHA-256 as Education 0.2). This package uses the same native bipolar completion of (control address, evidence bit) to (operation, operands, destination, next address). `relations.py` is a generic finite-data ABI extension with set/tuple/list operations, integer addition/comparison, indexing, address resolution, repeated invocation and an optional cache of exact native control completions. No clique-specific search or coloring opcode is provided. `cyclic.py` is the earlier Education 0 ABI retained for compatibility; it is not called by the new graph controller. The search module is a new educational instantiation of generic branch and bound, not an automatic reuse of the old edu.search breadth-first program. The set values live in host registers as integer bitsets; graph adjacency and degree ordering are provided by the input adapter. This is taught finite control, not autonomous discovery of a solver or fully endogenous alternation. Search budget counts control transitions, not CPU instructions, native ticks, or historical evaluator steps. Native/cache timing is not directly comparable to old interpreter timings.

## Install on Ubuntu

```sh
unzip SynPre_Clique_Education_01.zip
cd SynPre_Clique_Education_01
python3 -m venv .venv
.venv/bin/pip install numpy
.venv/bin/python clique.py examples/triangle.clq --adult-state educated_adult_clique.json --mode color --native
```

`educated_adult_clique.json` is a reproducible snapshot reconstructed from Developmental 01's 43 mathematical/linguistic objects, 7 Education 0.2 control objects, and the color and multi curricula. It is not your personal machine. To deliver problem education to your own adult instead, stop its console before saving and use a new file:

```sh
.venv/bin/python install_education.py /path/to/adult.json adult_with_clique.json
.venv/bin/python clique.py examples/historical150.clq --adult-state adult_with_clique.json --mode multi --budget 2000000 --certificate proof.json
.venv/bin/python verify_certificate.py examples/historical150.clq proof.json
```

The installer preserves existing instruction definitions (including their names) and supports plain BipolarOS state and the Developmental 01 wrapper (`os` key), retaining the rest of the envelope. If a target name already exists it is left unchanged; check name collisions in custom states. The installation is separate from the existing browser/console; it does not add a menu item to those interfaces. `--save FILE` saves education plus native execution counters after a run, not the live search frontier. Certificates are separate files. The default CLI without an adult checkpoint starts with an empty OS and explicitly loads the selected subject curriculum. `clique_instructions.json` contains complete native instruction dumps including required ABI metadata. The readable source is in `curricula/` and is compiled by `load_education` into native witnesses. Edit the curriculum, use a fresh name/state or remove the old object before reinstalling, and independently verify any new solver.

## Education layers

- `search.cyc`: general maximization control: pop a state, evaluate size, retain best feasible object, invoke bound, prune or branch.
- `domain.cyc`: clique partition: exclude v, or include v and intersect remaining extensions with the adjacency row of v.
- `seed_empty.cyc`, `seed_greedy.cyc`, `seed_multistart.cyc`: independently replaceable initialization education.
- `bound_cardinality.cyc`, `bound_coloring.cyc`: elementary upper bound, or an explicit cycle constructing independent sets as a greedy coloring. The last selected vertex of the highest constructed color class is the branching vertex. This differs from historical color-fast branching.

Modes: plain = empty seed + cardinality with benchmark input order; greedy = greedy seed + cardinality with degree order; color = greedy seed + coloring with degree order; multi = all singleton starts + coloring. CLI defaults to degree order even in plain mode; use `--order input` for the plain benchmark. The graph representation is an adjacency dictionary, and sets are bitsets. The `lookup`, `intersection`, `difference` and `union` calls are generic data primitives, not learned set semantics. All decisions about which primitive to execute are in the educational relation. A `--native` invocation runs exact kernel execution at every step. Default cached execution calls the original kernel the first time a given address/evidence pair is observed, then reuses that deterministic completion within the invocation. This is an optimization of frozen control, not a second solver; 256 small-graph checks (64 labelled graphs x 4 curricula) ran uncached. A further native/cached test on ER30 matched exactly the certificate and returned clique. Existing curriculum instruction definitions are preserved across the benchmark and restore.

## Correctness and proof

Each visited node records an exhaustive split or a valid bound witness. The independent replay checker verifies a feasible clique, root coverage, every split, and that each coloring is a partition of the remaining vertices into independent classes. It replays against original DIMACS edges using `verify_certificate.py`. A finished search provides a certificate of maximum cardinality. A budget-limited search provides only a checked feasible lower bound; no optimum or gap is claimed. Incomplete proof events are not replayed for budget outcomes. The included historical150 certificate is for the original LCG instance. The small test suite also rejects an invalid coloring certificate. All returned vertex IDs in JSON are zero-based, whereas DIMACS input uses one-based IDs.

## Experiments

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python benchmark.py --adult-state educated_adult_clique.json --budget 2000000 --out reproduced.json
OPENBLAS_NUM_THREADS=1 .venv/bin/python matched.py --adult-state educated_adult_clique.json
.venv/bin/python multistart.py
.venv/bin/python make_graph.py 1000 .9 7 dense.clq
.venv/bin/python clique.py dense.clq --adult-state educated_adult_clique.json --mode multi --budget 2000000
```

`results.json`: 81 runs on 27 fresh synthetic/structural graphs with three curricula. 192 small native exhaustive checks. `matched_results.json`: 19 exactly regenerated historical ER graphs (edge count and certified optimum match recorded 0.10 results). `historical_benchmark.csv`: archived original records; the generator is LCG state=(48271*state+1)%2147483647, edge iff state%1000<density. `extended_results.json`: fresh 200-vertex ER, planted 150 with size 15, and synthetic 1000 p=.9, plus newborn/adult same-curriculum control. `multistart_results.json`: 64 additional exhaustive native checks and two paired comparisons. The reconstructed adult originally had 43 objects; the snapshot provided here already contains the new modules. The original adult-before-module control in extended results was run against a freshly reconstructed adult. Reconstruct it with `benchmark.py --adult-root /path/to/SynPre_Developmental_01` or `extended.py --adult-root ...`; this requires the previous full distribution including its assimilation add-on. `benchmark.py --adult-state` accepts plain OS snapshots. The adult and a newborn with the same new problem education produced identical traces on the tested historical 50-vertex case. Thus this experiment demonstrates modular delivery and executable competence, not a measured advantage from unrelated prior adult knowledge. Generalization means solving unseen graph instances under a taught algorithm, not induction of that algorithm.

Historical 19 ER instances: all certified with same clique sizes; old 12,105 nodes vs new 6,097 (not equal hardware work). The historic 150 instance: size 11; 5,401 old vs 2,647 new color nodes, 2,551 new multi nodes. Dense synthetic 1000 p=.9: 47 vs 52 feasible vertices within 2M transitions; this graph is NOT the DIMACS C1000.9 instance. No claim of optimality or state-of-the-art performance.
