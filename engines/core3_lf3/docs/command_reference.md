
## Lifecycle, inspection and execution

These commands manage the machine or the local session. They do not depend on a particular competence.


**:new**

```text
:new
```

Replace the live native OS with an empty one, clear observation schemas/context, trace, episode and active probe. Architecture selection and dyad settings are retained. The live checkpoint is updated; separately saved files are untouched. Destructive to unsaved live memory. **Returns:** Newborn created.

Example: `:new`


**:status**

```text
:status
```

Inspect native OS objects, construction history, core ticks/audit, regulator state and background progress. No education. **Returns:** Structured machine summary.

Example: `:status`


**:objects**

```text
:objects
```

List names, witness counts, encoded endpoint dimensions and provenance. **Returns:** Object descriptions.

Example: `:objects`


**:inspect**

```text
:inspect NAME
```

Read the full native object NAME, including all witness endpoint arrays, masses, costs and provenance. No decoding of typed symbolic labels unless you use its vocabulary. **Returns:** Native Instruction dictionary as plain report.

Example: `:inspect classifier`


**:observation**

```text
:observation
```

Read active typed relation name, schema, policy, context, declared names and vocabulary. **Returns:** Full typed observation-session summary.

Example: `:observation`


**:save**

```text
:save PATH
```

Write an atomic named checkpoint, including current lab settings and resumable background state when present. Allowed during background execution. **Returns:** Saved PATH.

Example: `:save iris_educated.json`


**:restore**

```text
:restore PATH
```

Replace current machine from a trusted checkpoint. Restore its saved context and background configuration if present, with stopped or finished background phase; also checkpoint the live path. **Returns:** Restored PATH, or error.

Example: `:restore iris_educated.json`


**:merge**

```text
:merge PATH
```

Import native instruction objects from a trusted checkpoint without replacing unequal existing names. Equal collisions are retained; any unequal collision rejects the merge. Does not import session policy or global history. **Returns:** Imported and identical counts, names.

Example: `:merge education_library/educated_132.json`


**:help**

```text
:help
```

Show the complete live command-family syntax summaries. Does not change the machine. **Returns:** Plain-text help.

Example: `:help`


**:script**

```text
:script PATH
```

Read a trusted UTF-8 file (max 200,000 bytes), ignore blank/comment lines, execute up to 2,000 command or observation lines serially. Submit alone; nested scripts and background starts rejected. Earlier lines remain effective on failure. **Returns:** Completed/failed status, stopping line, per-line results.

Example: `:script school/experiments/records/classification.syn`


**:load**

```text
:load PATH
```

Run the original JSON curriculum format, dictionary with `lessons`; each lesson has `op` and arguments. Supported ops: educate, grid, study, compose, quotient, reverse, assimilate, execute. The OS may replace named objects. This is not a .syn script. **Returns:** List of lesson results.

Example: `:load curricula/fol/00_all.json`


**:start**

```text
:start
```

Start or resume a background stream already configured through the advanced dashboard; no arguments. Submit separately. If no configured stream, error. **Returns:** Background progress and phase.

Example: `:start`


**:stop**

```text
:stop
```

Stop a running background presentation at a sample boundary and checkpoint its resumable state. Does not delete learned memory. **Returns:** Background progress and phase.

Example: `:stop`


**:quit**

```text
:quit
```

Terminal only: leave the terminal loop; stop and checkpoint in cleanup. Not a browser/API command, not a script line. **Returns:** Process returns.

Example: `:quit`


## Uniform observation protocol

These are the only commands normally needed for student ML experiments. Every observation is encoded into a native Instruction; the implementation is `observations.py`.


**:educate**

```text
:educate FILE
```

One-argument form: run a trusted .syn educational script. A bare word resolves to `education/observation/WORD.syn`; bundled words are classifier, regression, sequence, xor, transition. A path with .syn is used directly. A file education may appear in an outer experiment script; recursive file education is rejected. No implicit newborn. **Returns:** Script status and line results; the education sets the competence/schema and can acquire examples.

Example: `:educate classifier`


**:relation**

```text
:relation NAME LEFT RIGHT [hard=true|false] [temperature=0.1] [readout=mean|map]
```

Declare and select a record relation. LEFT/RIGHT are comma-separated r/s types or r*N/s*N. LEFT alone can be r* or s* for dimension learned from first complete row. A compatible existing name retains witnesses; conflicting schema rejected. Clears context. Default hard=true iff all coordinates symbolic. T must be positive. **Returns:** Active schema and witness count. A declaration by itself has no stored witness table.

Example: `:relation myclassifier r*4 s`


**:sequence**

```text
:sequence NAME ORDER [r|s] [hard=true|false] [temperature=0.1] [readout=mean|map]
```

Declare and activate a rolling temporal relation of ORDER=1–63 tokens to one next token. Default type s and hard=true. A compatible name retains witnesses; resets context. The user supplies the window order. **Returns:** Active schema and witness count.

Example: `:sequence text 3 s`


**:use**

```text
:use NAME
```

Select a declared typed relation or a native object with typed provenance. Clears temporal context. Locally stored inference settings retained; defaults for imported typed objects. Ordinary native objects without typed metadata are rejected. **Returns:** Active schema and policy.

Example: `:use classifier`


**:learn**

```text
:learn
```

Set observation policy to learn. Complete records/windows acquire or reinforce witnesses. Partial records still query; no automatic imputation learning. **Returns:** Observation status.

Example: `:learn`


**:freeze**

```text
:freeze
```

Set observation policy to freeze. Full record examines right boundary, complete temporal tokens update context only, partial inputs query. Does not prevent separate native teaching commands. **Returns:** Observation status.

Example: `:freeze`


**:context**

```text
:context
```

Clear the rolling temporal history. Does not remove any relation or alter learn/freeze policy. **Returns:** Observation status.

Example: `:context`


**:inference**

```text
:inference [hard=true|false] [temperature=T] [readout=mean|map]
```

Change the active schema’s completion parameters. Hard means exact compatible evidence (native tolerance); graded means residual weighting over all witnesses. T>0, map selects first minimum-energy row, mean uses numeric means and categorical marginal modes. No arguments reports current settings. **Returns:** Observation status.

Example: `:inference hard=false temperature=0.03 readout=mean`


**:read**

```text
:read PATH [header=true|false] [episodes=true|false]
```

Read UTF-8 text records exactly as interactive observations. Default header=false, episodes=false. Header skips first nonblank/noncomment line. For sequence only, episodes=true resets history before each data line. Stops at first error, earlier records remain. File may contain data only. **Returns:** Record/status counts, witness count and query results.

Example: `:read school/experiments/data/iris_train.csv header=true`


**:test**

```text
:test PATH [header=true|false] [episodes=true|false] [mask=plus|minus]
```

Independent frozen assessment. Default mask=plus and other options false. Masks all evaluated target coordinates; target values must be known, other evidence can be NaN. Sequence requires mask=plus, scores next tokens with a fresh private context. Never changes acquired tables, live context or policy. Increments execution audit. **Returns:** Cases, unresolved, categorical coverage/accuracy and numeric coverage/RMSE; per-case detail in structured output.

Example: `:test school/experiments/data/iris_test.csv header=true`


## Native construction, completion and regulation

These commands address the actual instruction-relations and operate on their numeric endpoint realizations. They are the original bipolar OS language. Explicit native composition requires matching encoded interfaces. Typed symbolic metadata is not inferred for a native composition, reverse or quotient.


**:educate**

```text
:educate NAME X->Y X->Y ...
```

Paired-example form (at least one full pair). Construct or replace NAME with one witness per example. All examples have equal left/right dimensions; X,Y are numeric vectors without masks. Unlike typed acquisition, duplicate native examples get separate witness rows initially. **Returns:** Native object summary.

Example: `:educate xor_native 0,0->0 0,1->1 1,0->1 1,1->0`


**:complete / :execute**

```text
:complete NAME [minus=V] [plus=V] [hard=true|false] [temperature=0.1] [mode=exact|local|direct] [sweeps=1] [tolerance=1e-8]
```

Reflect the supplied clamps into the existing relation, then realize weighted and selected endpoints. Omitted sides or * are fully free; ? masks a coordinate. Console default hard=true, exhaustive exact scan. Graded local/direct only for binary-grid instructions; sweeps>=0, temperature>0, tolerance>=0. Hard ignores local/direct. Alias `:execute` accepts the identical arguments. **Returns:** Native execution dictionary: compatibility, support/weights, weighted and selected endpoints, residual energy, work, trace; explicit contradiction.

Example: `:complete xor_native minus=1,0`


**:reverse**

```text
:reverse A NAME
```

Construct NAME from A by swapping left and right endpoint matrices; retain symbols, mass and cost. Native name replacement permitted. **Returns:** Object summary.

Example: `:reverse identity reverse_identity`


**:compose**

```text
:compose A B NAME
```

Construct NAME via exact matching of A.plus to B.minus, each row a pair of component witnesses. Mass multiplies and cost adds. Dimensions must align, Cartesian budget <=1,000,000, nonempty join. **Returns:** Object summary and composition provenance.

Example: `:compose edge edge path2`


**:quotient**

```text
:quotient A NAME
```

Group rows of A having identical left/right realizations and identical cost. Sum their masses, retain member witnesses in provenance, name the new quotient. **Returns:** Object summary and quotient metadata.

Example: `:quotient path2 qpath2`


**:assimilate**

```text
:assimilate A NAME [eta=0.2] [epochs=100]
```

Create a student relation aligned with A’s witnesses; start realizations at zero and adapt toward teacher endpoints for the given number of residual updates. Preserve masses/costs. This is explicitly aligned imitation, not unsupervised discovery. **Returns:** Object summary, including reconstruction error in provenance.

Example: `:assimilate identity student_identity eta=0.2 epochs=100`


**:grid**

```text
:grid NAME X->Y X->Y ... [bits=5] [pairs=false] [seed=0] [eta=0.05] [epochs=1]
```

Train a real decoder of an enumerated binary witness space. Bits 1–12; optional pairwise bit features; random seed initializes decoder, epochs/eta control hard-assignment residual updates. Full paired observations supplied; target not separately fed to inference. **Returns:** Native binary-grid object, learned linear and decoder coefficients in provenance.

Example: `:grid square 0->0 1->1 2->4 bits=4 epochs=20`


**:study**

```text
:study NAME primitives=A,B train=X->Y;X->Y validation=X->Y;X->Y [depth=4] [budget=512] [patience=2] [penalty=0.00001]
```

Bounded breadth-first construction of programs by native composition of named primitives. Quotient extensional duplicates; nominate on training loss; retain on validation loss plus length penalty. Depth/budget/patience positive. No test access. **Returns:** Selected composed object, program, losses, examined count and stopping status.

Example: `:study learned primitives=identity train=0->0 validation=1->1 depth=2`


**:regulate**

```text
:regulate NAME [minus=V] [plus=V] [weight=0.05] [explore=true]
```

Execute a binary-grid relation through an adaptive effort policy that chooses direct, one-sweep, four-sweep or exact inference based on prior loss, cost and exploration bonus. Requires no outstanding pending episode. Leaves pending feedback. **Returns:** Chosen mode, completion and work/situation key.

Example: `:regulate square minus=2`


**:feedback**

```text
:feedback minus=V plus=V
```

Provide full true numeric endpoints for the pending regulation episode. Score mean squared error over the previously unknown coordinates; update the effort policy and clear pending. Both endpoints required; no unknown coordinates. **Returns:** Loss scalar.

Example: `:feedback minus=2 plus=4`


## Coupled-field and sensory controls

These are the original Syn²Pre Boolean dyad interface. The typed record interface is independent of the selected sensory architecture. To observe raw text or streams, use the advanced page; its raw sensory input is never parsed as Human Control.


**:machine**

```text
:machine [synpre|syn2pre]
```

No argument reports current sensory architecture; one argument selects architecture for future presentations, invalidates the probe/episode without deleting native instructions. Use synpre for legacy raw/serial curricula. **Returns:** Architecture, settings and acquired dyads.

Example: `:machine syn2pre`


**:dyad-settings**

```text
:dyad-settings [horizon=N] [rounds=N] [quantum=Q]
```

Configure future dyad presentations: horizon 1–63, rounds 0–256 (0 convergence bound), quantum 0–1e12 (0 exact, positive bins at multiples). Incompatible quantization/schema cannot extend existing memory. No args reports settings. **Returns:** Dyad status.

Example: `:dyad-settings horizon=8 rounds=0 quantum=0`


**:dyad-status**

```text
:dyad-status
```

List B1/B2 native memories, mode/schema/quantum, settings and active probe name. **Returns:** Dyad summary.

Example: `:dyad-status`


**:dyad-learn**

```text
:dyad-learn NAME "TEXT"
```

Teach an independent 2–4000-character Unicode episode under syn2pre sensory architecture. Code points are literal, including punctuation; append witnessed transitions and within-episode B2 adjacency. Existing name must have compatible schema. **Returns:** Dyad status and object sizes.

Example: `:dyad-learn letters "abcabcabc"`


**:dyad-query**

```text
:dyad-query NAME V V V ...
```

Open a temporal manual probe with at least two vector positions, each numeric V or * (all unknown); at most 63 boundary pairs. Adjacent positions form B1 clamps. Does not converge automatically. **Returns:** Initial B1/B2 support counts and target alternatives.

Example: `:dyad-query recurrence 49 50 *`


**:dyad-text**

```text
:dyad-text NAME "TEXT" MASK
```

Open a literal Unicode temporal probe. TEXT length fixes positions; MASK is comma-separated zero-based positions to unobserve, or - for none. Needs a Unicode dyad, not an arbitrary numeric object. **Returns:** Initial supports and Unicode target alternatives.

Example: `:dyad-text letters "ab." 2`


**:dyad-next**

```text
:dyad-next NAME "PAST"
```

Append an unknown next character to the literal Unicode prefix and run the manual probe to convergence. Does not acquire the inferred character. **Returns:** Converged support summary and Unicode target alternatives.

Example: `:dyad-next letters "ab"`


**:dyad-pair**

```text
:dyad-pair NAME V->V V->V ...
```

Open paired-mode probe, one clamp pair or more. V may contain ? or be *; each pair corresponds to a B1 position. Needs acquired paired-mode dyad. **Returns:** Initial support summary.

Example: `:dyad-pair xor 0,1->* 1,0->*`


**:dyad-cycle / :cycle, :step**

```text
:dyad-cycle [N]
```

Advance the existing manual probe N internal support-propagation cycles (default 1, range 1–256); stop early if converged. Aliases :cycle, :step. Does not change acquired relations. **Returns:** New supports, trace, convergence status.

Example: `:cycle 1`


**:dyad-converge / :converge**

```text
:dyad-converge
```

Run current manual probe to convergence bound (no arguments). Alias :converge. **Returns:** Support summary, convergence and alternatives.

Example: `:converge`


**:dyad-last**

```text
:dyad-last
```

Inspect current manual probe without advancing it. Error if no active probe. **Returns:** Last support summary.

Example: `:dyad-last`


## Original School application and benchmark extensions

The following commands remain fully available for reproducing historical comparisons or investigating particular schedulers. They are not required to educate an ordinary classifier, regressor or fixed-order predictor. Teacher preprocessing and host search schedules are explicit, not new native arithmetic primitives.


**:school-help**

```text
:school-help
```

Show School extension and custom-data command syntax. **Returns:** Plain-text help.

Example: `:school-help`


**:school-demo**

```text
:school-demo TASK
```

Install an inspectable live demonstration and open a probe for TASK in classifier, sequence, graph, planner, clique. Existing conflicting object names are rejected. Clique delegates to its demonstration. **Returns:** Object names, initial support/experiment summary.

Example: `:school-demo planner`


**:school-iris**

```text
:school-iris
```

Install the original fixed-seed-0 Iris graded and Boolean models: 90 training, 30 validation, 30 test. Training-only scaling/binning and validation temperature are host protocol. **Returns:** Objects and split/next-command information.

Example: `:school-iris`


**:school-classify**

```text
:school-classify V
```

Read the installed original Iris models with exactly four real measurements. Scales/bin-encodes and performs soft class readout and Boolean paired dyad probe. No unknowns in these four values. **Returns:** Soft posterior, class index, bins, dyad supports.

Example: `:school-classify 5.1,3.5,1.4,0.2`


**:school-digits**

```text
:school-digits
```

Install the original fixed-seed-0 digit witness classifier, 600/200/300 train/validation/test, validated temperatures for full/masked observations. **Returns:** Objects and next command.

Example: `:school-digits`


**:school-digit**

```text
:school-digit INDEX [full|checkerboard]
```

Classify a held-out index 0–299 in the original digit experiment; default full, or hide alternating pixels. **Returns:** Predicted class, reference label, class weights and 8x8 observed grid.

Example: `:school-digit 0 checkerboard`


**:school-episode**

```text
:school-episode NAME temporal V V ...
```

Teach an independent sequence of at least two and at most 1000 full numeric frames, consistent dimensions, exact quantum; do not connect across episode boundaries. **Returns:** B1/B2 witness counts.

Example: `:school-episode walk temporal 0 1 2 3`


**:school-episode**

```text
:school-episode NAME paired X->Y X->Y ...
```

Teach an independent paired episode of 2–1000 full numeric pairs; consistent left/right dimensions. Uses school-specific schema. **Returns:** B1/B2 witness counts.

Example: `:school-episode pairs paired 0,1->1 1,0->1`


**:school-bench**

```text
:school-bench TASK [SEEDS]
```

Run a separate benchmark of the chosen School task, no live witness acquisition. TASK classifier, sequence, graph, planner, clique; default one seed, 1–10 in console. **Returns:** Compact original benchmark metrics.

Example: `:school-bench classifier 3`


**:school-search**

```text
:school-search NAME START GOAL [MAX]
```

Use an educated exact temporal dyad with B2 adjacency to search increasing horizons. START full V; GOAL V may contain masks; matching state dimension. MAX default 12, 1–63. **Returns:** Compatible path or explicit no path within bound, work, cycles, horizon trace.

Example: `:school-search walk 0 3 6`


**:school-path**

```text
:school-path
```

Read a compatible path from the current temporal probe, typically after :converge. **Returns:** Path or none, work/cycles; action labels for school.planner.

Example: `:school-path`


**:school-clique**

```text
:school-clique GRAPH [ROUNDS]
```

Run the original bilateral MaxClique demonstration for bundled graph case: C5, multipartite, bipartite, ER24_0.3, ER24_0.7, ER50_0.5, ER80_0.5, planted8, historical150. Default 20 rounds, 1–100. Install graph-related memories. **Returns:** Regime bounds, candidates, local reconstruction and educated solver reference; long proofs may be truncated in report.

Example: `:school-clique C5 20`


**:school-clique-educate**

```text
:school-clique-educate [MODE]
```

Install the original cyclic search curriculum in native objects. MODE plain, greedy, color (default), multi. **Returns:** Object name and row count.

Example: `:school-clique-educate color`


**:school-clique-solve**

```text
:school-clique-solve GRAPH [MODE]
```

Execute previously installed cyclic search education on bundled graph; default color. Budget 1,200,000 scheduler steps. Independent certificate verifier checks result. **Returns:** Optimality or budget-limited feasibility, clique, counters and certificate status.

Example: `:school-clique-solve C5 color`


**:school-fit**

```text
:school-fit NAME TRAIN.csv VALID.csv
```

Original custom classifier adapter: train/validation CSV final header label; complete training features, fit scaling on training, choose temperature on validation. Installs a native object and metadata; conflicting names rejected. **Returns:** Object provenance, validation scores and scaling.

Example: `:school-fit iris_custom school/experiments/data/iris_train.csv school/experiments/data/iris_validation.csv`


**:school-predict**

```text
:school-predict NAME V
```

Read a :school-fit model with numeric comma-vector or *; ? masks individual coordinates. Uses its stored scale and temperature. **Returns:** Class and class weights, observed count, work.

Example: `:school-predict iris_custom 5.1,?,1.4,0.2`


**:school-fit-regression**

```text
:school-fit-regression NAME TRAIN.csv VALID.csv
```

Original scalar regression adapter: final CSV header target, fit scaling from training, choose temperature on validation. Install native object. **Returns:** Object/provenance and validation MSE.

Example: `:school-fit-regression sine_custom school/experiments/data/sine_train.csv school/experiments/data/sine_validation.csv`


**:school-regress**

```text
:school-regress NAME V
```

Read original :school-fit-regression object, applying stored scaling and numeric masks. **Returns:** Weighted real prediction, observed count and work.

Example: `:school-regress sine_custom 0.35`


**:school-fit-sequence**

```text
:school-fit-sequence NAME TRAIN.jsonl
```

Teach integer episodes, each JSON line an array of 3–1000 integers. Separate episodes, native B1/B2. **Returns:** Dyad counts.

Example: `:school-fit-sequence recurrence_custom school/experiments/data/recurrence_train.jsonl`


**:school-next**

```text
:school-next NAME A B
```

Original integer dyad predictor using the two supplied integer tokens; compare B1 and B2 supports. **Returns:** Next-token alternatives, weights/status/top-one for both fields.

Example: `:school-next recurrence_custom 1 2`


**:school-fit-graph**

```text
:school-fit-graph NAME EDGES.json
```

Teach an explicit state-transition graph and its legal adjacent walks from JSON. **Returns:** Dyad counts.

Example: `:school-fit-graph nav_custom school/experiments/data/graph_edges.json`


## Raw Unicode and serial legacy lessons

Select `:machine synpre` first for these legacy commands (help is accessible in either architecture). They teach exact native temporal windows through the original sensory adapter. The ordinary typed observation console has a separate token grammar.


**:raw-help**

```text
:raw-help
```

Read the raw-stream syntax summary. **Returns:** Help text.

Example: `:raw-help`


**:raw-learn**

```text
:raw-learn NAME WIDTH FILE
```

Learn raw UTF-8 characters with a uniform causal delay sensor; WIDTH 2–32, stream length WIDTH+2 to 4000 chars. Includes punctuation, spaces, newlines and literal question marks. **Returns:** Delay-width, counts and capacity misses.

Example: `:raw-learn grammar 4 raw_education/history.txt`


**:raw-check**

```text
:raw-check NAME FILE
```

Check all full native windows of a raw UTF-8 file against acquired exact support; length from encoded boundary width to 4000. **Returns:** Window coverage, unsupported examples and work.

Example: `:raw-check grammar raw_education/probe_good.txt`


**:raw-text**

```text
:raw-text NAME "TEXT"
```

Same check on explicit Unicode text argument. **Returns:** Window support counts.

Example: `:raw-text grammar "abacabad"`


**:raw-mask**

```text
:raw-mask NAME "TEXT" POSITIONS
```

Supply exactly the full native window width of characters. Mask comma-separated zero-based positions, or - for none. **Returns:** Supported alternative strings, weights, work and ambiguity.

Example: `:raw-mask grammar "abacabad" 2,3`


**:raw-next**

```text
:raw-next NAME "LEFT"
```

Supply exactly the left encoded window width of literal characters; complete the entirely free right boundary. **Returns:** Supported continuation alternatives and weights.

Example: `:raw-next grammar "abac"`


**:serial-help**

```text
:serial-help
```

Show original Lesson 1–2 serial stream commands. **Returns:** Help text.

Example: `:serial-help`


**:serial-learn**

```text
:serial-learn FILE
```

Teach raw 4–100000-character history to the original lesson.serial relation, retaining prior experience. In this interface literal ? is reserved as mask marker. **Returns:** Memory and witness counts.

Example: `:serial-learn education/history_A.txt`


**:serial-run**

```text
:serial-run CHARACTERS
```

Frozen serial alternating completion of an explicit string, max 10000 characters. **Returns:** Serial trace and responses.

Example: `:serial-run "0N01"`


**:serial-query**

```text
:serial-query MASK
```

Four chronological positions, ? unobserved, internally rearranged into past/future delay coordinates. **Returns:** Supported strings, multiplicity, determinate/ambiguous/unsupported status.

Example: `:serial-query "0N??"`


## Linguistic education

These inherited teacher-aligned protocols use native memories plus host tokenization, template extraction and dialogue logic. They are research examples, not unrestricted natural language ability. ACT is assert, ask_object, ask_subject, answer or ack; ? marks a queried role.


**:ling-help**

```text
:ling-help
```

Show linguistic command syntax. **Returns:** Help text.

Example: `:ling-help`


**:ling-status**

```text
:ling-status
```

Read acquired lexical/template/fact memory status. **Returns:** Counts and status.

Example: `:ling-status`


**:ling-load**

```text
:ling-load PATH
```

Load a trusted linguistic JSON lesson file, constructing examples and relations. **Returns:** Loaded count and status.

Example: `:ling-load curricula/ling/01_contact.json`


**:ling-ground**

```text
:ling-ground "UTTERANCE" ACT RELATION SUBJECT OBJECT
```

Teach an input utterance aligned by the teacher to a semantic frame; rebuild parse memory. **Returns:** Teaching result and template status.

Example: `:ling-ground "Ada knows Bob" assert knows ada bob`


**:ling-express**

```text
:ling-express "UTTERANCE" ACT RELATION SUBJECT OBJECT
```

Teach an output realization for a teacher-provided semantic frame. **Returns:** Teaching result.

Example: `:ling-express "Ada knows Bob" assert knows ada bob`


**:ling-correct**

```text
:ling-correct "UTTERANCE" ACT RELATION SUBJECT OBJECT
```

Supersede earlier input grounding of this utterance with explicit corrected frame. **Returns:** Correction/teaching result.

Example: `:ling-correct "Ada knows Bob" assert knows ada bob`


**:ling-pair**

```text
:ling-pair "UTTERANCE" "REPLY"
```

Teach an exact dialogue exchange. **Returns:** Stored pair status.

Example: `:ling-pair "Hello" "Hello"`


**:ling-understand**

```text
:ling-understand "UTTERANCE"
```

Frozen comprehension using acquired parse templates and lexical constraints. **Returns:** Candidate frames and status.

Example: `:ling-understand "Ada knows Bob"`


**:ling-generate**

```text
:ling-generate ACT RELATION SUBJECT OBJECT
```

Generate utterance candidates from the learned emit relation for a semantic frame. **Returns:** Possible realizations.

Example: `:ling-generate assert knows ada bob`


**:ling-say**

```text
:ling-say "UTTERANCE"
```

Interpret and respond, potentially recording supported testimony in the dialogue memory. **Returns:** Status, interpretation and reply.

Example: `:ling-say "Ada knows Bob"`


## Recursive linguistic education

Semantic trees are quoted JSON arrays `[sort,head,child1,...]` (the internal curriculum format, not a shell expression); supplied sorts include np, s, q. Parsing/generation is bounded and externally scheduled.


**:rec-help**

```text
:rec-help
```

Show recursive language command syntax. **Returns:** Help text.

Example: `:rec-help`


**:rec-status**

```text
:rec-status
```

Inspect recursive example/rule/fact counts and constructors. **Returns:** Status dictionary.

Example: `:rec-status`


**:rec-load**

```text
:rec-load PATH
```

Load a recursive JSON lesson file with lessons and optional policy (default fifo); acquire constructions. **Returns:** Education report.

Example: `:rec-load curricula/ling/00_recursive_all.json`


**:rec-teach**

```text
:rec-teach "UTTERANCE" 'JSON TREE'
```

Add one explicitly aligned utterance and semantic tree to recursive education. **Returns:** Acquisition report.

Example: `:rec-teach "Ada" '["np","ada"]'`


**:rec-parse**

```text
:rec-parse "UTTERANCE" [SORT]
```

Parse to possible semantic trees of the requested sort (default s). **Returns:** Candidate trees, work/status.

Example: `:rec-parse "Ada" np`


**:rec-generate**

```text
:rec-generate 'JSON TREE'
```

Generate realizations of the supplied semantic tree using learned rules. **Returns:** Utterance candidates and work/status.

Example: `:rec-generate '["np","ada"]'`


**:rec-create**

```text
:rec-create "UTTERANCE" [SORT]
```

Parse, generate and verify equivalent paraphrases, then reify their relation. Default sort s. **Returns:** Created equivalence object and results.

Example: `:rec-create "Ada" np`


**:rec-equivalents**

```text
:rec-equivalents "UTTERANCE"
```

Query previously compiled paraphrase/equivalence relation. **Returns:** Known equivalents or unsupported status.

Example: `:rec-equivalents "Ada"`


**:rec-say**

```text
:rec-say "UTTERANCE"
```

Interpret utterance; unambiguous s testimony may be recorded, q/ask can invoke bounded propositional inference. **Returns:** Tree/status, reply, inference when applicable.

Example: `:rec-say "Ada knows Bob"`


## Multilingual and acquired-frame research

LANG, FROM and TO are en, it or es. The multilingual extension is not a general translation model. Its corpus and optional external resources are distinct from native acquisition. Ollama/OMW features may require additional software/models/corpora; no model is needed for the ordinary console.


**:ml-help**

```text
:ml-help
```

Show multilingual command syntax. **Returns:** Help text.

Example: `:ml-help`


**:ml-status**

```text
:ml-status
```

Read multilingual memory and corpus status. **Returns:** Counts/status.

Example: `:ml-status`


**:ml-load**

```text
:ml-load
```

Load supplied teacher trilingual lexicon and starter world. **Returns:** Acquisition status.

Example: `:ml-load`


**:ml-teach**

```text
:ml-teach SUBJECT PREDICATE OBJECT
```

Record an explicit canonical testimony triple with provenance. **Returns:** Recorded fact status.

Example: `:ml-teach ada knows bob`


**:ml-alias**

```text
:ml-alias LANG CONCEPT "FORM"
```

Approve a new lexical realization of a concept in the specified language. **Returns:** Updated alias status.

Example: `:ml-alias en ada "Ada"`


**:ml-pair**

```text
:ml-pair FROM TO "SOURCE" "TARGET"
```

Approve an explicit translation pair. **Returns:** Stored pair status.

Example: `:ml-pair en it "hello" "ciao"`


**:ml-retract**

```text
:ml-retract SUBJECT PREDICATE OBJECT
```

Retract exactly the specified triple. **Returns:** Retraction status.

Example: `:ml-retract ada knows bob`


**:ml-query**

```text
:ml-query LANG SUBJECT PREDICATE OBJECT
```

Query known canonical evidence; ? marks any unknown field. **Returns:** Matches and rendered response.

Example: `:ml-query en ada knows ?`


**:ml-lex**

```text
:ml-lex LANG WORD
```

Look up a native lexical concept and corpus examples. **Returns:** Lexical matches/evidence.

Example: `:ml-lex it casa`


**:ml-translate**

```text
:ml-translate FROM TO "TEXT"
```

Retrieve explicit/lexical or corpus translation evidence; exact/similar status distinguished. **Returns:** Translation evidence and provenance.

Example: `:ml-translate en it "hello"`


**:ml-say**

```text
:ml-say LANG "UTTERANCE"
```

Run the inherited multilingual dialogue parser: supported assertions, questions, translation/arithmetic patterns. May record testimony. **Returns:** Interpretation and reply or unparsed status.

Example: `:ml-say en "hello"`


**:ml-chat**

```text
:ml-chat LANG "UTTERANCE"
```

Same as :ml-say; if unparsed and SYNPRE_OLLAMA_MODEL is set, invoke optional local model assistance. **Returns:** Native reply or proposed assistance result.

Example: `:ml-chat it "ciao"`


**:ml-omw**

```text
:ml-omw LANG WORD
```

Optional Open Multilingual WordNet lookup through installed NLTK resources. **Returns:** Sense/evidence list or dependency error.

Example: `:ml-omw it cane`


**:ml-assist**

```text
:ml-assist LANG "TEXT"
```

Invoke optional locally configured Ollama assistance to propose evidence/facts; not automatically trusted. **Returns:** Proposed facts and review indices or unavailable/error.

Example: `:ml-assist en "What is a dog?"`


**:ml-accept**

```text
:ml-accept INDEX
```

Explicitly approve one proposed fact from the last assistance result. **Returns:** Recorded testimony/approval status.

Example: `:ml-accept 0`


**:ml-learn**

```text
:ml-learn LANG "INPUT" "REPLY"
```

Explicitly retain a language-specific dialogue example. **Returns:** Stored dialogue status.

Example: `:ml-learn en "hello" "hello"`


**:ac-help**

```text
:ac-help
```

Show annotated-frame acquisition commands. **Returns:** Help text.

Example: `:ac-help`


**:ac-status**

```text
:ac-status
```

Report counts of frame examples, consolidated frames, facts and corrections. **Returns:** Counts.

Example: `:ac-status`


**:ac-load**

```text
:ac-load PATH
```

Read trusted JSON list of approved annotations with language, text, kind, predicate, spans; teach on temporary copy and commit validated frame objects. **Returns:** Frame/example counts.

Example: `:ac-load curricula/multi/acquisition_frames.json`


**:ac-observe**

```text
:ac-observe LANG KIND PREDICATE "UTTERANCE" "SUBJECT SPAN" "OBJECT SPAN"
```

Teach an approved annotation. KIND assert/polar require both roles; forward requires subject, reverse requires object; write - for missing role. Each specified span must occur uniquely and not overlap. Productive frame requires distinct teacher examples per role. **Returns:** Acquired annotation/frame status.

Example: `:ac-observe en assert knows "Ada knows Bob" "Ada" "Bob"`


**:ac-parse**

```text
:ac-parse LANG "UTTERANCE"
```

Interpret using acquired frame patterns and known lexical realizations; does not assert the result. **Returns:** Candidate interpretation/status.

Example: `:ac-parse en "Ada knows Bob"`


**:ac-say**

```text
:ac-say LANG "UTTERANCE"
```

Interpret and respond via acquired frames; supported assertion may record testimony. **Returns:** Status, triple and rendered reply.

Example: `:ac-say en "Ada knows Bob"`


**:ac-correct**

```text
:ac-correct SUBJECT PREDICATE OLD_OBJECT NEW_OBJECT
```

Correct a previously recorded triple with explicit provenance. **Returns:** Old/new triples and corrected status.

Example: `:ac-correct ada knows bob charlie`


## Command coverage audit

The catalogue covers **120 distinct command names** (including aliases and terminal-only quit). The build checked the set of exact command literals in the 13 dispatch modules against this catalogue. This is a static coverage check, not an execution test of every extension or example. The full machine-readable catalogue is `docs/commands.json`.
