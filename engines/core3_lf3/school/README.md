> **School 03 note (4 December 2026):** this is the retained School 02 documentation. Commands and benchmark protocols remain valid; descriptions of the original unchanged core and original test reports refer to School 01/02. Read `SCHOOL_MANUAL.md` for CoreISA 0.1, custom experiments and batch runs.

# Syn²Pre School — experiment tree

Graduate laboratory in machine learning and artificial intelligence. All four branches use the same SynPre 2.0 core and Syn²Pre Boolean scheduler. This is a laboratory in *representing tasks as observations and completions*, not a claim of superiority over specialized algorithms.

## Start

From the release root: `bash launch.sh`, then open `http://127.0.0.1:8782`. The Student guide link opens the local visual guide; the Experimentation tree in Human Control inserts editable commands. No model or dataset download is needed. Use a separate state if preserving another machine: `bash launch.sh --state checkpoints/school.json`. The console keeps the two permanent windows, Input Stream and Human Control. Advanced laboratory and previous educations remain available.

The benchmark command uses fresh isolated machines, so it never modifies your acquired instructions. Demo education creates named `school.*` instructions; repeated demos are idempotent and unequal collisions are rejected. Live manual probes are transient. Save/restore persists the native tables.

```text
:school-help
:school-demo classifier
:dyad-last
:cycle 1
:converge
:inspect dyad.school.classifier.B1
:inspect dyad.school.classifier.B2
```

Run all experiments from a terminal: `bash launch.sh --benchmark all --seeds 3 --output school/results/my_run.json`. Use `--benchmark classifier`, `sequence`, `graph`, or `planner` for an individual branch. The bundled report `school/results/benchmark.json` contains the reference runs, per-seed metrics, and every graph and planning query with horizon traces. The terminal prints a compact summary. `bash launch.sh --school-verify` tests the integration. A Jupyter notebook at the release root is optional (install Jupyter separately; it is not required by the console).

## The common calculus

An instruction is a finite collection of witnesses `w` with left and right realizations. A partially disclosed boundary selects compatible witnesses. In graded native SynPre, weight is proportional to mass times exp(−energy/(2T)); summing witness weights by class gives a class distribution. Use the distribution, not the numerical mean of class identifiers. The exact Boolean dyad adds B2, a relation between successive B1 witness addresses. During a probe, intersect B1 supports with projections of compatible B2 edges repeatedly until stable. No new information enters during these internal cycles. Empty support is an explicit contradiction relative to acquired memory. Multiple alternatives mean unresolved ambiguity.

A temporal episode presents successive state frames; a paired episode presents simultaneous feature/target pairs. B2 witnesses are learned only *within* an episode. `?` is an unknown coordinate in a control query; `*` is an undisclosed vector. These symbols are not reserved in ordinary sensory text. `:school-episode` is an offline human-control educator using the same acquisition primitive as the live dyad; it does not perform online prequential scoring. School protocols use exact numeric frames and explicitly selected schemas; no silent normalization. School episode education is uncapped in the native append function (up to 1000 frames per command); use small examples. Other sensory modes retain the ordinary witness cap.

## Branch 1 — classifiers (45–60 minutes)

### 1A. XOR: composition of observations

Present four independent two-frame paired episodes. Each feature observation is `(position, value)`; each plus realization is the class. The pair of observations is necessary. To enter the education literally:

```text
:script school/scripts/01_xor_from_examples.syn
```

Or use `:school-demo classifier`, then `:cycle 1`, `:converge`. In the first demo, query `(0,1)` and `(1,0)`, both classes unknown. Before B2 activity, each feature admits both classes; after synchronization, only label 1 remains. Inspect B1 and B2. Try `(0,1)` and `(1,1)` instead with `:dyad-pair school.classifier 0,1->* 1,1->*`. All four truth-table cases were taught; this is a demonstration of composition, not generalization. Exercise: design a three-feature parity task. Find out why a pairwise chain may admit false combinations. Try changing the representation (e.g. cumulative parity) and explain what the teacher has supplied.

### 1B. Iris: real-valued similarity versus exact Boolean constraints

```text
:school-iris
:school-classify 5.1,3.5,1.4,0.2
:school-bench classifier 3
```

Four measurements, three classes (0 setosa, 1 versicolor, 2 virginica). The real-valued model is ordinary native single-field SynPre: 90 training witnesses, standardization fitted only on training, graded completion and mass-weighted class readout. The dyad is educated on four paired observations per flower: `(feature index, training-quartile bin) -> class`. B2 acquires adjacencies between these labeled observations. Validation chooses the soft temperature; the held-out test is never used for acquisition or tuning. Per seed: 90 train / 30 validation / 30 test; stratified. Compare with 1-NN and an independent-feature support intersection. Report accuracy including abstentions, conditional accuracy among unique decisions, and truth retained. Exact constraints may exclude the correct answer when new bins or combinations appear. The demo measurement is illustrative, not certified held out; use the benchmark for evaluation. Exercise: change the number of bins and feature order; assess sensitivity using training/validation, then test once.

### 1C. Digits: masked images

```text
:school-digits
:school-digit 0 full
:school-digit 0 checkerboard
```

The console draws the observed 8×8 pixel array. The checkerboard mask withholds half the pixels rather than replacing them by zero. The native kernel compares only observed coordinates. 600 train / 200 validation / 300 test per seed; stratified; temperatures chosen independently on validation for each mask. Compare 1-NN with the same observations. This branch uses native graded single-field SynPre, not the Boolean dyad. Exercise: hide an entire contiguous half-image and compare with scattered pixels. Report class confidence and confusion, not just accuracy. Class weights are model probabilities, not independently calibrated confidence.

## Branch 2 — prediction and reconstruction (45–60 minutes)

```text
:school-demo sequence
:cycle 1
:cycle 3
:converge
:school-path
:school-bench sequence 3
```

Education: all 25 initial pairs of the recurrence `(a+b) mod 5`, with length-10 episodes. Students can inspect 25 B1 witnesses and 25 B2 witnesses. Test: observe the first two symbols of length-12 episodes and withhold the remaining ten. The recurrence formula is used only by the external data generator/reference. This is longer-horizon completion of an acquired finite rule, not discovering arithmetic or generalizing to new initial pairs. Compare random independent sequences, where B2 retains all 125 possible triples. The benchmark reports unique correct resolution and truth retention; uncertainty is not a wrong forced guess. Compare the exact flat second-order reachability baseline, which achieves the same result.

Change the query: `:dyad-query school.sequence 1 2 ? ? ? ? ? ? ? ? ? ?`; then `:cycle 1`, `:converge`. For inverse reconstruction clamp a later position as well, or supply an inconsistent observation; examine the empty support. Use `:school-episode myseq temporal 0 1 1 2 3 0` to teach a custom finite episode. Do not mix sensory schemas under one name.

### Natural language extension

The sequence benchmark also takes a bounded slice (lines 18,000–23,999) of the bundled English–Italian ManyThings/Tatoeba corpus. It normalizes English text to lowercase letters and spaces, deduplicates sentences, splits by sentence, and uses 500 train / 150 test sentences. A seeded subset of 300 next-character queries is drawn per run. It observes one character for B1 and two characters for the dyad. Native witness masses give empirical conditional frequencies; a fixed 5% smoothed unigram mixture is an external readout for finite log loss. Unseen contexts fall back to the same prior. The flat trigram control uses exactly the same examples and smoothing; its probabilities agree exactly with B2. This tests real text and shows a precise statistical interpretation of the current dyad, not a language model of LLM competence. Exercise: increase corpus size, change normalization, measure unseen-context fraction, and compare equal horizons.

## Branch 3 — graph search (45 minutes)

```text
:school-demo graph
:cycle 1
:converge
:school-path
:school-search school.graph 0 6 8
```

B1 witnesses are directed edges; B2 witnesses are observed consecutive edges. Educate every edge and every legal length-2 walk, each as a separate episode. For a fixed number of transitions, clamp the first and last vertex, leave intermediate states unknown. Run the existing dyad until convergence; an empty support rules out that horizon within acquired knowledge. On a chain, arc consistency guarantees a compatible successor at each step. `:school-path` reads one such chain directly from the active B2 supports, without backtracking or running BFS. The external `:school-search` schedule tests horizons 1,2,... up to the bound and returns the first compatible path. This yields a shortest *unweighted* path in the acquired graph when education is complete and the horizon is sufficient. It is not a general weighted optimizer.

Try a direct graph education: `:script school/scripts/04_graph_from_examples.syn`. These commands explicitly show every episode. Then query a different start and goal. The three benchmark graphs contain 18 vertices with directed edges and two disconnected components. Queries include reachable and unreachable pairs. The BFS implementation receives the same world independently; it is a reference, never a component of dyad inference. Compare total dyad witness/edge work and BFS edge scans as separate proxy metrics, not directly interchangeable CPU operations. Measure runtime and memory too. Exercise: withhold 20% of education walks. Explain the difference between absence of evidence and impossibility in the true world. Scale graph size and plot cost.

## Branch 4 — planning (45–60 minutes)

```text
:school-demo planner
:converge
:school-path
:school-search school.planner 0,0,0 4,4,? 24
:school-search school.planner 0,0,0 4,0,0 24
:school-bench planner 3
```

A 5×5 grid, a vertical wall at x=2, one locked door at (2,2), and a key at (0,4). The observable state is `(x,y,has_key)`. Moving to the key sets the third coordinate; crossing the door requires the key. Teacher episodes enumerate all legal one- and two-step transitions (106 distinct edges, 293 B2 adjacency witnesses). The initial state and goal are given, but no complete plan is provided during education. The target key coordinate may be unobserved, which means either value is acceptable. The first example needs 12 moves, including a detour to acquire the key. The second goal requires arriving beyond the door without the key, impossible in this world. The returned state transitions can be translated to cardinal moves by differencing x,y; the teacher supplies the state/action semantics. The benchmark compares shortest legal plans and unreachable cases with BFS and independently checks every returned transition.

The key ablation is especially important: remove the inventory coordinate from *both* education and testing. The dyad then finds an apparent 8-move route that is physically illegal. The second field observes a lossy realization; it cannot generally recover the missing inventory with its present adjacent-pair coupling. This is a representation problem. Exercise: teach a world with switches, doors or consumable resources; compare explicit state augmentation with histories of symbolic observations. Do not assume that a missing path within a bound is impossible in a larger or incompletely acquired world.

## Branch 5 — open research project

Choose one branch; formulate a hypothesis about representation, not a list of APIs. Compare B1 alone, dyad, equal-horizon flat relation, and a conventional specialized reference. Keep training/test data and seeds matched. Account for memory, work, latency and abstentions. Consider extending the machine by composition/quotient of native objects, e.g. construct a graph motif, reuse it in a different graph, or construct a planning operator. Autonomous structural evolution, weighted graph optimization, abstract action discovery, general theorem proving, and max-clique via the dyad remain research tasks. Earlier legacy curricula are available in the advanced lab but should not be confused with demonstrations of new dyadic competence.

Suggested deliverable: (1) task and boundary encoding, (2) education episodes and acquired objects, (3) trace of one successful and one failed completion, (4) benchmark with a fair control, (5) ablation of a representation or coupling choice, (6) discussion of failure modes. A high score depends on the quality of the scientific investigation, not whether Syn²Pre wins.

## Reproducibility / scientific limits

- Three seeded splits are a small pilot, not independent samples for significance testing; test sets can overlap across seeds. Iris and digits are educational benchmarks, not state-of-the-art claims. We do not use writer-disjoint digit splits (writer IDs unavailable in this bundled version).
- School benchmarks assert the acquired instruction fingerprint is unchanged during testing. The same Core and Probe implementations are used in live demos and benchmarks. Teacher data generation, binning, query construction, repeated horizons, probability readout and metrics are explicit Python protocols. B2 propagation uses the existing external Boolean scheduler. No new kernel primitives, hidden graph solver in inference, or autonomous object hierarchy are introduced.
- Graph and planner education is deliberately exhaustive for local legal transitions. This evaluates composition of acquired local knowledge on new queries, not discovering unseen edges, rules or latent state. The flat controls and BFS reveal where the dyad adds no computational power and is less efficient.
- The GUI's guide and live paths are intended for local use. Core/OS hashes and test logs are in `evidence/`. Reference report: `school/results/benchmark.json`.

## Branch 5 — MaxClique: complementary construction (School 02)

See `CLIQUE_DUAL.md` in the release root for the full protocol, actual benchmark, definitions, examples and exercises. The two graph observers are inspectable native instructions; construction and split scheduling are externally supplied. This is a separate experimental adapter, not a change to the original temporal dyad scheduler. The original educated search is preserved in `school/clique_education/`.

```text
:school-clique C5 20
:inspect school.clique.C5.positive
:inspect school.clique.C5.negative
:school-clique-educate color
:inspect clique.color
:school-clique-solve C5 color
```

Run `bash launch.sh --clique-benchmark --seeds 3 --rounds 20 --historical --output school/results/my_clique.json` to reproduce the complete proof-bearing reference report. `:school-bench clique 3` and `--benchmark clique` return aggregate metrics; `--benchmark all` now includes MaxClique. Use `:school-clique historical150 20` for the larger example (more work than C5). See `school/results/clique_dual.json` and `clique_dual_summary.json`.
