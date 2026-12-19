> **School 03 note (4 December 2026):** this is the retained School 02 documentation. Commands and benchmark protocols remain valid; descriptions of the original unchanged core and original test reports refer to School 01/02. Read `SCHOOL_MANUAL.md` for CoreISA 0.1, custom experiments and batch runs.

# Syn²Pre School 02 — the two poles of MaxClique

## Install and run

Extract the full School 02 distribution into a fresh directory, or stop School 01 and extract the contents of the School 02 MaxClique patch over that installation after backing up its files and checkpoint. No additional dependencies. Launch as usual with `bash launch.sh`. Select **07 / MaxClique** in the Human Control experimentation tree. Run the prefilled script. The graph observer objects persist in the existing checkpoint format. The experiment's local solver states, bounds and proof traces are returned as results, not persistent evolving objects. A fresh benchmark does not alter live instructions.

```text
:school-clique C5 20
:inspect school.clique.C5.positive
:inspect school.clique.C5.negative
:school-clique multipartite 20
:school-clique historical150 20
:school-clique-educate color
:inspect clique.color
:school-clique-solve historical150 color
```

Run `:script school/scripts/07_maxclique.syn` for a short lesson. The old curriculum supports `plain`, `greedy`, `color`, and `multi`. Its source .cyc files are in `school/clique_education/curricula/`. The preserved README there is historical; the adapted module can also be run directly from the release root:

```bash
python -m school.clique_education.clique school/clique_education/examples/historical150.clq --mode color --certificate /tmp/clique_proof.json
```

Use the release virtual environment if necessary. To run both bipolar and educated search on your own graph: `bash launch.sh --clique-benchmark --graph your_graph.clq --seeds 1 --rounds 20 --output my_graph_results.json` (DIMACS, 2–200 vertices). The original source archive is preserved separately in the full distribution and patch. The adapted module changes imports only.

## The experiment

For a simple undirected graph G, use the same compatible-set constructor on G and its complement. Educate a fresh native observer in each pole with all ordered distinct vertex pairs, including explicit edge/nonedge observations. Native hard execution recovers each neighborhood; the recovered supports are cached as Python sets. The general constructor repeatedly selects a compatible vertex through Core.choose and intersects the residual with its neighborhood. The ranking is an externally specified degree preference and seeded random tie-breaking, not an acquired policy. Color classes are constructed as cliques of the complement. Covering the entire vertex set by disjoint classes provides a proper coloring of G.

A feasible clique C and proper coloring P certify |C| <= omega(G) <= |P|. Both are independently checked at every global round. A global bound is exact only when the two values coincide. In the first four-regime experiment, color-to-clique coupling uses a class-scarcity preference, not new feasibility information (the adjacency relation already excludes two members of a color class). Clique-to-coloring uses the incumbent clique as distinct class seeds. Four regimes share the same graph, 20 rounds and matched seeded random streams; they do not have equal operation counts. Candidate evaluations count scored candidates, not total work, memory, or elapsed time. Seeded color construction starts with several elements supplied and saves some selection work; this is part of the measured mechanism.

## When the poles cannot meet globally

For C5 the optimal clique has size 2, but the optimal coloring requires 3 colors. The global gap of 1 is structural. There is no reason to keep repeating the same global computation.

At a residual problem (C,P), where C is the already selected clique and P its possible extensions, a valid partition of P into k independent sets gives |C|+k as an upper bound. If that cannot exceed the incumbent, the residual branch is closed. Otherwise split on a vertex v: one branch includes it and replaces P with its compatible residual; the other excludes it. The negative pole can restrict the original coloring to P, or reconstruct a new coloring using the very same complement constructor. The split schedule and stopping criteria are explicitly supplied by the experiment. No claim is made that the machine discovered branching, coloring, or the objective itself.

C5 (zero-based vertices): include vertex 0; its only extensions 1 and 4 are mutually nonadjacent, so the upper bound is 1+1=2. Exclude vertex 0; the remaining path admits two color classes {1,3}, {2,4}. Both subproblems are closed by the known clique of size 2. Thus the local proof has three nodes. This certifies omega(C5)=2 without a global 2-coloring.

## Reproducible benchmark

```bash
bash launch.sh --clique-benchmark --seeds 3 --rounds 20 --historical --output school/results/my_clique.json
python verify_clique.py
```

25 graph instances: eight per seed (C5, complete multipartite, bipartite, ER24 at p=.3 and .7, ER50 and ER80 at p=.5, planted 8-clique on 50 vertices), plus historical150 once. C5 and the multipartite graph repeat identically across seeds, so these are 25 test instances, not 25 independent graph samples. Graph generation is deterministic and the historical graph is included. Each fresh graph has fully supplied local pair evidence. No separate learning or generalization phase is being claimed. The educated reference is newly executed with its existing teacher-authored curriculum, not a recovered numerical result. Every complete proof is checked with the recovered independent verifier; incomplete local trees are reported as budget-exhausted with feasible incumbents only. Local proof budget 10,000 nodes per instance per regime; educated control budget 1,200,000 steps. These are different computational units, not equal runtime budgets.

| Global regime | Mean L | Mean U | Mean gap | Certified | Scored candidates |
| --- | ---: | ---: | ---: | ---: | ---: |
| Independent | 5.76 | 8.08 | 2.32 | 8/25 | 286186 |
| Coloring → clique | 5.72 | 8.08 | 2.36 | 8/25 | 286199 |
| Clique → coloring | 5.76 | 7.88 | 2.12 | 9/25 | 170408 |
| Reciprocal | 5.76 | 7.88 | 2.12 | 9/25 | 170584 |

| Proof mechanism | Certified | Total visited proof nodes |
| --- | ---: | ---: |
| Local restriction only | 21/25 | 45247 (including four capped runs) |
| Local reconstruction | 25/25 | 4847 |
| Educated cyclic branch-and-bound | 25/25 | 3933 |

Historical150: global independent [11,25], global reciprocal [11,23], reconstructed local proof 2859 nodes and certified size 11; educated coloring 2647 nodes and certified size 11. The educated solver is faster in this implementation (uses packed bitsets and cached control completion). Total candidate evaluations, proof nodes, native ticks and elapsed seconds are different metrics. The local proof counts exclude the initial 20 global rounds, which are reported separately. Read `school/results/clique_dual.json` for raw traces and `clique_dual_summary.json` for aggregate metrics.

## Student exercises

1. Run C5 and multipartite. Why does one global gap remain open and the other close? Verify the clique and partition explicitly.
2. Inspect the positive and negative observers. Explain why isolated vertices and complete pair evidence must be handled correctly; absence of evidence must not be interpreted as a known nonedge in an incomplete graph.
3. Compare independent and coupled runs at one, five, and twenty rounds. Inspect cumulative candidate counts as well as bounds. Explain why seeded construction saves choices.
4. Disable the local reconstruction in the source. Relate the changed proof size to the complement-induced structure of each residual. Report budget exhaustion separately from optimality.
5. Edit the graph generator to produce odd cycles and chordal graphs; derive predicted bounds before measuring. Do not equate planted clique size with the true optimum without a certificate.
6. Read `bound_coloring.cyc` and `search.cyc`. Explain which control decisions are explicitly taught in the old solver and which are externally implemented in the new pilot. Design a genuinely endogenous experiment in which unresolved gaps become observable objects that can induce reusable splitting or decomposition transformations. Do not count the present fixed host split scheduler as learned competence.

## Scientific boundary

The new pilot is bipolar in objective and relation: a positive and negative graph observer, with shared generic constructive operation, constraints exchanged through class seeds, preferences and residual partitions. It is not yet a full implementation of autonomous structural coupling of two persistent symbolic fields. Native Core and OS, existing dyad, multichannel console, earlier curricula and checkpoints are unchanged. Graph adjacency support caching, selection policy, local decomposition, objective, and graph complement are host-supplied. The native kernel implements observation and regulated selection, while the old educated control executes its taught program with generic host primitives. The key result is the usefulness of local duality, not a demonstrated superiority in expressive power or execution cost.
