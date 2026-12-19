# SynPre — Lesson 3: educating mathematical competence

Graduate Machine Learning, 120 minutes. This is the complete Lesson 2 browser lab with a new lesson guide, verification scripts and separate default checkpoint names. No changes to native kernel, OS, controller logic or command parser; the interface version label is updated. No new compiler. All demonstrations use existing Human Control commands on one machine. The explicit `:educate` and `:load` operations are **human-control educational operations**, not syntax learned from raw text. Lesson 1 raw-stream acquisition remains distinct. This is a separate installation; stop other SynPre servers before launching and keep prior checkpoints.

## Launch

```sh
unzip SynPre_Lesson3_Lab.zip
cd SynPre_Lesson3_Lab
bash launch.sh
```

Open http://127.0.0.1:8773; enter each command separately in **Human control terminal**. Optional `bash launch.sh --terminal` uses the same controller with a separate checkpoint. No external language model or multilingual corpus preparation is needed. The launcher installs NumPy in its own virtual environment if necessary. Before resetting any important state, `:save checkpoints/before_lesson3.json`. `:new` resets live memory. If continuing from an earlier checkpoint, stop sensory presentation and avoid overwriting existing object names; the full route below assumes a newborn.

## A. Start from the original single stream

```
:new
:serial-learn education/history_A.txt
:serial-run 0NON
:inspect lesson.serial
```

16 witnesses; `0N1O1N0`. In the rest of the lesson keep this object. We now explicitly construct relations with the console, using teacher-specified domains. This is not a claim that the machine independently infers the truth tables or decodes mathematical notation from raw text.

## B. Boolean calculus

```
:load curricula/fol/01_logic.json
:complete fol.and minus=1,?
:complete fol.and plus=1
:compose fol.and fol.not lesson3.nand
:complete lesson3.nand minus=0,0
:complete lesson3.nand minus=0,1
:complete lesson3.nand minus=1,0
:complete lesson3.nand minus=1,1
:inspect lesson3.nand
```

The first query has two support witnesses; its mean output 0.5 is not a Boolean value. Inverse AND=1 is determinate at (1,1). NAND is **constructed**, not taught with its own examples. Four compatible rows result from eight examined pairs. For direct authoring of a new object (same syntax as the existing native OS): `:educate my.and 0,0->0 0,1->0 1,0->0 1,1->1`. Use unique names.

## C. Discover a composition from partial observations

Use six scalar identifiers on a ring; A is rotation by +1 mod 6, B is reflection x -> -x mod 6. The teacher teaches the two primitive relations in full; the target relation is disclosed only at 0, 2 (training) and 1 (validation). The target's remaining three pairs are held out.

```
:educate lesson3.rotate 0->1 1->2 2->3 3->4 4->5 5->0
:educate lesson3.reflect 0->0 1->5 2->4 3->3 4->2 5->1
:study lesson3.discovered primitives=lesson3.rotate,lesson3.reflect train=0->5;2->3 validation=1->4 depth=3 budget=30
:complete lesson3.discovered minus=3
:complete lesson3.discovered minus=4
:complete lesson3.discovered minus=5
:inspect lesson3.discovered
```

The existing OS study operation examines six candidates across depths 1 and 2, selects rotation then reflection, stores a quotient of the composition, and achieves zero train/validation loss. Held-out outputs 2,1,0. All primitives have same 1->1 interface; `:study` scores primitives directly and is not a general typed program synthesizer. Python OS provides bounded breadth-first enumeration and scoring; native joins construct candidates. This is compositional generalization inside a finite supplied universe, not induction of arithmetic on arbitrary integers.

## D. Binding and substitution

```
:load curricula/fol/02_binding.json
:complete fol.match2 minus=11,12,2,3
:complete fol.match2 minus=11,11,2,3
:complete fol.match2 minus=11,11,2,2
:complete fol.substitute2 minus=11,12,3,4
```

Constants 1..4; x=11, y=12; 0 = unbound in the output environment. Input is [pattern1,pattern2,ground1,ground2]. Match `(x,y)` against `(2,3)` yields [2,3], `(x,x)` against `(2,3)` yields empty support, `(x,x)` against `(2,2)` yields [2,0]. Substitution yields [3,4]. `fol.match2` is formed by a native join of local paired matching and binding consistency, then quotiented. No recursive terms or general unification yet.

## E. Derive a theorem by repeated completion

```
:load curricula/fol/03_resolution.json
:complete fol.resolve_bit minus=1,0,0
:complete fol.resolve3 minus=1,0,0,0,0,0,0,1,1,0,0,0,1,1,0,0,0,0
:complete fol.resolve3 minus=0,0,1,0,0,0,0,0,0,1,1,0,0,0,1,1,0,0
:complete fol.resolve3 minus=0,0,0,0,1,0,0,0,0,0,0,1,0,0,0,0,1,1
```

Clause encoding [p,¬p,q,¬q,r,¬r]; each query concatenates L, R, pivot mask P. The teacher supplies non-tautological premises with opposite pivot signs. Resolution is constructed by composing the finite union-with-pivot and pivot-removal relations. Outputs are q, r, then the empty clause, proving r from p, p→q, q→r by adding ¬r and deriving contradiction. The empty clause is a **valid supported output** with six zeros, whereas empty support indicates no stored witness. The human chooses premises, pivot, next step and negated goal. This is a manually directed proof using native inference, not autonomous theorem search or general FOL. The 486 finite resolution cases are independently checked against truth tables.

## F. Introduce regulation

```
:load curricula/search/01_frontier.json
:complete search.priority minus=0,1,0
:complete search.priority minus=1,1,0
:complete search.priority minus=1,0,1
:load curricula/search/02_effort.json
:regulate search.effort_xor minus=0,1 plus=?
:feedback minus=0,1 plus=1
:serial-run 0NON
:save checkpoints/lesson3_educated.json
```

Priority inputs (pressure, promising, aged) yield 2,1,0 respectively; smaller is better. The teacher explicitly provides policy factors. The effort experiment is separate: native OS uses feedback to choose direct, local sweeps or exact graded computation, trading empirical loss and work. Repeat the regulate/feedback pair eight times to reproduce the logged modes; only score undisclosed coordinates. Numerical XOR grid outputs can be inaccurate and are not logical facts. No wall-time or general learning advantage is claimed. The next lesson can investigate regulated search: here there is no autonomous proof scheduler. All earlier learned objects remain executable.

## Verification

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python verify_lesson3.py
OPENBLAS_NUM_THREADS=1 .venv/bin/python verify_lesson3_http.py
```

Tests use temporary states, independent oracles, and the actual Controller and browser HTTP `/control` interface. `lesson3_results.json` and `lesson3_http_results.json` contain results. The native SHA-256 files match Lesson 2. 4 NAND combinations, 3 unseen target pairs, 576 matching examinations (456 correctly rejected), 486 signed resolution/pivot cases, 8 priority cases, checkpoint restoration and original serial competence preservation all passed. Counts for matching/resolution are finite-domain exhaustive correctness checks, not novel generalization from sparse samples. Exact completion scans the stored rows; matching, composition and search remain resource-bounded. The full dashboard's optional older modules are carried forward unchanged; this verification covers the lecture route, not every optional mode.
