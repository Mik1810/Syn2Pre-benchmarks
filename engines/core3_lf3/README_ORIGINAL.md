# Student Release 04 — Multilingual laboratory

For the new multilingual education, run `bash prepare_multilingual.sh` before `bash launch.sh`. See [MULTILINGUAL_README.md](MULTILINGUAL_README.md). The earlier release material below remains applicable.

# Student Release 03 — Unified Stream UI 1.2

Latest release adds flat and recursive linguistic education to the unchanged kernel and previous mathematical/search curricula. Begin with [RECURSIVE_README.md](RECURSIVE_README.md) for the new experiments, [LINGUISTIC_README.md](LINGUISTIC_README.md) for flat dialogue, and [UNIFIED_README.md](UNIFIED_README.md) for streaming. Run `bash launch.sh`. The earlier release documentation follows.

---

# Student Release 02 — unified dashboard

See [UNIFIED_README.md](UNIFIED_README.md) for the new background execution mode. The original educational curriculum and kernel remain unchanged. The instructions below describe the original interactive teaching mode.

# SynPre 2.0 — Student release 01
## Education in symbolic calculus and regulated search

This standalone distribution combines the recovered SynPre 2.0 sensory laboratory and Audio UI 1.1 with the first console educational curricula. The kernel and console are unchanged. The newborn state is intentionally empty: competence is introduced via explicit educational operations. The two educations can be loaded independently and in either order. The historical 2.1 cyclic pilot, including the extended FOL and regulated mathematical explorer, is separately archived as a reference/control in `reference/legacy/`.

### 1. Start (Ubuntu/Linux, Python 3.10+ recommended)

Extract the full zip into a new directory, then from a terminal:

```sh
cd SynPre_Student_Release_01
bash launch.sh
```

The launcher creates `.venv` and installs NumPy if needed (internet needed on first installation). Open http://127.0.0.1:8773 if the browser does not open automatically. If port 8773 is occupied, stop the other server first, or start a separate instance with `.venv/bin/python lab.py --state student_state.json --port 8774` and open that port. The server is local only. Ctrl+C stops it. The launcher retains state across restarts in `lab_state.json`; to start a new experiment, save the old state and explicitly use `:new`. No checkpoint is preinstalled. On an existing installation use the separate add-on zip, extracted at the installation root; it leaves the kernel and interface unchanged. Do not mix in the legacy 2.1 source files.

### 2. Human Control: start with a newborn

Enter one command per line in Human Control, not the sensory input panel. The files are internal JSON data; no JSON syntax is needed in the console.

```text
:status
:save student_before.json
:new
:educate demo.identity 0->0 1->1
:complete demo.identity minus=1
:reverse demo.identity demo.inverse
:compose demo.identity demo.inverse demo.cycle
:complete demo.cycle minus=0
```

Inspect `:objects` and `:inspect demo.cycle`. A composed relation is an executable object; applying it again is a manually sustained cycle, not an autonomous scheduler. Use `:help` for the installed grammar. Before starting the curricula you may save this experiment and use `:new` again.

### 3. Education A — symbolic calculus (finite FOL bootstrap)

```text
:load curricula/fol/01_logic.json
:complete fol.and minus=1,0
:load curricula/fol/02_binding.json
:complete fol.match2 minus=11,12,2,3
:complete fol.match2 minus=11,11,2,3
:complete fol.substitute2 minus=11,12,3,4
:load curricula/fol/03_resolution.json
:complete fol.resolve3 minus=1,0,1,0,0,0,0,1,0,0,1,0,1,1,0,0,0,0
:save student_calculus.json
```

Expected: `[0]`, `[2,3]`, contradiction, `[3,4]`, `[0,0,1,0,1,0]`. Constants a,b,c,d are 1,2,3,4, variables x,y are 11,12, unbound is 0. Signed clause coordinates are (p,not-p,q,not-q,r,not-r). Each resolution request concatenates L, R and P: three six-bit vectors. It resolves p OR q with NOT p OR r to q OR r. Only admissible nontautological premise clauses with a complementary designated pivot are taught. The empty clause is the all-zero vector. For inverse completion use the plus boundary; multiple compatible witnesses are alternatives, not an average logical proof. See `FOL_CONSOLE_README.md` for exact representations and limits.

### 4. Education B — regulated search

```text
:load curricula/search/01_frontier.json
:complete search.priority minus=0,1,0
:complete search.priority minus=1,1,0
:complete search.priority minus=1,0,1
:inspect search.priority
:load curricula/search/02_effort.json
:regulate search.effort_xor minus=0,1 plus=?
:feedback minus=0,1 plus=1
:save student_educated.json
```

Priority inputs are (pressure, promising, aged), all bits. Smaller is better. Outputs for the three queries are 2,1,0. `search.gate` constructs a two-bit contextual representation; `search.rank` maps that representation to priority. Native composition and quotient create `search.priority`, and reversal provides an inverse relation. This is a teacher-supplied policy; not learned by proof search. When the frontier is small all non-aged candidates tie; under pressure promising candidates get priority; aged candidates take precedence in either condition. FIFO breaks ties. The scheduler regards age >=12 selections and frontier >=5 pending items as the default thresholds. These thresholds are experimental choices, not universal constants.

The second education is distinct: the existing native OS feedback regulator selects direct, one-sweep, four-sweep or exact completion of a learned real-valued grid, balancing observed prediction loss against work. Repeat the `:regulate`/`:feedback` pair with XOR input-output examples and record mode, error and work. The initial grid is approximate and can be quite inaccurate. Feedback updates regulator statistics, not the exact calculus. No feedback should be pending when issuing another regulated episode. Do not interpret a graded completion as a logical fact.

From an empty machine, `:load curricula/student_01_all.json` is an alternative to all five stages; produces 26 named objects. The staged and combined curricula are alternatives. Save and restore with `:save student_educated.json` / `:restore student_educated.json`. Names `fol.` and `search.` are conventions, not protected namespaces. The OS can overwrite an existing name; save before experiments, and give new objects unique names.

### 5. Let the two educations cooperate

From the release directory, using the existing environment:

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python student_search.py --checkpoint student_educated.json --problem student/example_problem.json --out student/my_proof.json
OPENBLAS_NUM_THREADS=1 .venv/bin/python student_search.py --checkpoint student_educated.json --out student/my_results.json
```

Omit `--checkpoint` to load a fresh copy of the exact calculus and frontier curriculum in a temporary machine. The program does not modify any supplied checkpoint. `student/example_problem.json` is a three-atom propositional example: signed integers identify literals, a list is a disjunction, and the premises are a conjunction of clauses. Use a copy to define new problems; the goal is a single clause. Empty premises and empty clauses are allowed; tautological clauses are excluded by this lab. Search adds negated goal units and tries to derive the empty clause. Certificates include parents and pivots, and are independently replayed. A separate truth-table oracle checks entailment; Unknown is never claimed to be false by the prover. The script compares FIFO and regulated proof search, and transfers the identical native priority object to host-generated 10x10 maze reachability. Maze paths need not be shortest.

The host supplies frontier storage, candidate enumeration, observation features, repeated invocation and resource bounds. Exact resolvents and priority transformations are native objects; selection is made by the native bipolar `Core.choose` in the regulated mode. The experiment is hybrid, with no autonomous native nested cycles or general FOL proof search claimed. `student_search.py` is intentionally short and readable, to expose that boundary. The original advanced 2.1 prover is separate; its host logic is not used by this experiment.

### 6. Student experiments

See `student/ASSIGNMENT.md` for the experimental sequence and report requirements. First reproduce the supplied results, then vary parameters, then construct a new education. All measurements count expansions separately from policy-query overhead. Test new policies on independent seeds, keeping the recorded seed for reproduction only. The finite native tables are explicit teacher data, not evidence of generalization to arbitrary terms.

### 7. Verification and reference

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python verify_student.py
OPENBLAS_NUM_THREADS=1 .venv/bin/python verify_interface.py
OPENBLAS_NUM_THREADS=1 .venv/bin/python verify_lab.py
```

The first command verifies 576 pattern/ground matching cases, 486 propositional resolution cases against independent truth-table semantics, eight priority cases, two load orders, the combined load, feedback and save/restore. `student/verification.json` records the release test. `student/search_results.json` records the 60-case proof and maze comparisons; 43 of 60 proof problems are entailed by the truth-table oracle. FIFO and regulated both proved 41 within 40 expansions per problem; expansions 840 vs 731, peak frontier 67 vs 89, with 1,623 native policy queries for regulated. Maze budget 75, FIFO 28/60, regulated 32/60; total expansions 3859 vs 3739 and 6,856 policy queries for regulated. These are deterministic pilot data, no wall-time advantage is established. The proof frontier may grow despite a decrease in expansions.

`reference/` includes the earlier cyclic education and FOL gym as historical material, not 2.0 `:load` input. Extract `reference/legacy/SynPre_2_1_Cyclic_Pilot.zip` in a separate directory and follow its own `FOL_README.md`, `EXPLORER_README.md` and `CYCLIC_README.md` to reproduce the stronger historical systems. The native bootstrap does not yet support general first-order terms, variable scope, quantifiers, equality inference, or universal proof search. Current FOL competence is a bounded first step, with an explicit target examination retained. The next research milestone is recursive symbolic construction and reusable inference cycles within the general machine.
