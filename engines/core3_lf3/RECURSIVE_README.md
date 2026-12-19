# SynPre 2.0 — Recursive Linguistic Education 02

A final controlled-language experiment for Student Release 03 (Unified Stream UI 1.2). The native kernel is unchanged. The full dashboard still supports sensory streaming, the old flat linguistic laboratory and the colon-command console. The recursive linguistic adapter is a separate educational organization, in the `rec.` namespace.

## Install and start

If you have Student Release 02, stop its server, back up `lab.html`, `unified_lab.py` and your state file, then extract `SynPre_Linguistic_Education_02.zip` inside the installation root. It includes the earlier flat linguistic add-on, so it works with or without that add-on. Alternatively extract Student Release 03 into a new directory. No previous state is included. `bash launch.sh` opens the normal dashboard at http://127.0.0.1:8773. Select **Recursive construction** in the Linguistic laboratory, leaving the full interface available. The flat and recursive dialogue adapters are separate; switching modes does not delete either repertoire. Stop an active background stream before teaching or inference. As in UI 1.1, executing a non-status linguistic command abandons a paused sensory cursor, so save its state first if needed.

## Tutorial: educate a newborn

Use the Human Control console. Commands below are separate lines. The first loads the previous mathematical and search educations on a fresh machine; skip it if already installed. An existing checkpoint may be saved before education.

```
:save before_recursive.json
:load curricula/student_01_all.json
:rec-load curricula/ling/04_recursive_lexicon.json
:rec-load curricula/ling/05_recursive_np.json
:rec-load curricula/ling/06_recursive_logic.json
:rec-load curricula/ling/07_recursive_vocabulary.json
:rec-status
```

The first four recursive lessons supply 39 surface/meaning examples: 4 initial atoms; 13 noun phrase examples; 16 examples of atomic statements, logical connectives and questions; 6 additional atoms. 22 constructions (10 lexical and 12 productive) are induced. No nesting beyond tree depth two occurs in the lessons. One can load the final lesson separately:

```
:rec-load curricula/ling/08_recursive_paraphrase.json
```

Or, on a fresh machine, `:rec-load curricula/ling/00_recursive_all.json` loads all five lessons, including paraphrase, together. The original flat lessons and `:ling-*` commands are unaffected. `:rec-status` shows the acquired counts. `:inspect rec.rules` shows the native relation and the supporting example indices (zero-based). `:inspect rec.examples` shows the original education evidence.

A semantic tree is an ordered JSON array `[sort, head, child1, ...]`, with each child itself a tree. The teacher supplies meanings and types, but no surface grammar productions. `np` denotes a nominal expression, `s` a statement, and `q` a question. Leaf words are grounded separately; unknown lexical items are not guessed. The runtime tokenizes case-insensitively and uses controlled forms with no terminal period in statements; the question template includes a final question mark. Capitalization of proper names is not retained. The grammar is not a realistic grammar of English.

```
:rec-parse "the owner of the red book" np
:rec-generate '["np","the",["np","owner",["np","the",["np","red",["np","book"]]]]]'
:rec-parse "the friend of nora likes the red lamp" s
```

The first command returns a unique nested semantic tree of depth 4. The second generates the same nominal expression from the tree. The third returns a statement with structured children. Try replacing `book` with a word never grounded: the parse should fail, even though its surrounding syntax is familiar. To teach it: `:rec-teach "vase" '["np","vase"]'`.

## Constructive grammar acquisition

Given aligned examples and previously grounded realizations of the child trees, enumerate all nonoverlapping placements of the child strings in the sentence. Replace the placements by typed holes. Retain the remaining literal tokens. A candidate is admitted when every hole varies across at least two supporting examples and no grounded example yields a conflicting meaning via that candidate. Lexical leaves need one example. The surface must contain at least one literal token outside the holes (so every recursive parse reduces span length). A binary rule can reorder its semantic child roles. The teacher grammar in `verify_recursive.py` is used exclusively to generate the lessons and frozen exam, never by the runtime. Inference is bounded chart parsing and recursive realization in Python; native hard completion retrieves compatible rule witnesses from `rec.rules` by sort and head. Rule witnesses carry literal patterns and typed holes. These are native stored symbolic objects interpreted by a host recursive adapter, not self-executing recursive kernel instructions. The curriculum is supervised and its type/meaning inventory is supplied, so grammar induction is constrained by that choice.

Test ambiguity and hypothesis rejection:

```
:rec-teach "Alice beside alice" '["np","beside",["np","alice"],["np","alice"]]'
:rec-teach "Bob beside bob" '["np","beside",["np","bob"],["np","bob"]]'
:rec-parse "Alice beside bob" np
:rec-teach "Alice beside bob" '["np","beside",["np","alice"],["np","bob"]]'
:rec-parse "Alice beside bob" np
```

Two possible role orders fit the first two examples. The unseen mixed input is ambiguous. The third example discriminates, eliminating the reversed candidate. Grammar re-evaluation can invalidate old constructions, deliberately; other education namespaces remain unchanged. No general conservative-extension guarantee is claimed.

## Creative construction: equivalence through common meaning

After loading lesson 08:

```
:rec-create "the friend of nora likes the red lamp" s
:rec-equivalents "the friend of nora likes the red lamp"
:inspect rec.creative.equivalence
```

The machine generates the `likes` and `is fond of` alternatives, checks that both parse uniquely to the same teacher-defined meaning, reifies the surface/meaning relation, reverses it and composes it using the unmodified native Core. The native equivalence relation is then executable in either direction. A change to the induced grammar invalidates compiled equivalences, which must be rebuilt. A compiled surface may have only one meaning within this table; an ambiguous parse is not admitted.

For a larger creative experiment, use the four-clause expressions in `recursive_results.json` (`creativity` and `exam` fields). Each of four independent occurrences of `likes` can be realized two ways: 16 combinations. The verifier constructs two distinct such ordered meaning trees, checks all 32 realizations, and constructs 512 ordered within-class pairs (including reflexive pairs); no cross-class pairs. This is equivalence relative to a supplied semantic algebra, not proof of natural-language semantic equivalence or human-like creativity. Different ordered conjunction trees are deliberately treated as distinct structural meanings even when classically logically equivalent.

## Dialogue with the existing mathematics education

In recursive mode use Say, or enter these commands after the combined mathematical/search curriculum and recursive curriculum:

```
:rec-say "The friend of nora likes the red lamp"
:rec-say "If the friend of nora likes the red lamp then the owner of the key sees the friend of nora"
:rec-say "If the owner of the key sees the friend of nora then the owner of the key likes the red lamp"
:rec-say "Is it true that the owner of the key likes the red lamp?"
```

Reply after lesson 08: `Entailed: The owner of the key is fond of the red lamp`.

The first three utterances add testimony, not independently established truths. The question is parsed into a goal. The adapter interprets the teacher-provided heads `not`, `and`, `implies` as classical propositional operators, maps at most three distinct statement atoms to signed integers and constructs truth-table CNF (only the atoms occurring in each formula). It calls the existing `student_search.prove` with native `fol.resolve3` and `search.priority`, then independently checks the resolution certificate and truth table. The returned proof contains parent indices and pivots. It does not derive new premises automatically or endorse inconsistent testimony. Ask the negative question `Is it true that it is false that the owner of the key likes the red lamp?`: it is not established, and the result includes a truth assignment counterexample. More than three distinct atoms returns Unknown, rather than silently discarding context. This is limited propositional reasoning about structured atoms, not first-order quantification or reasoning about the meanings of descriptions. The initial implementation's unnecessarily expanded CNF exhausted the 200-step proof budget; eliminating irrelevant atoms corrected that avoidable representation cost.

## Reproduction

```
OPENBLAS_NUM_THREADS=1 .venv/bin/python verify_recursive.py
OPENBLAS_NUM_THREADS=1 .venv/bin/python verify_recursive_http.py
```

The first verifier uses a fresh temporary state, regenerates the small curricula, and writes `recursive_results.json`. It never uses the live dashboard state. Seed 27062026, 40 held-out expressions per depth 1–8 (20 noun phrases and 20 statements). All exact educational surfaces excluded. The oracle grammar creates the fixtures, and the tests compare exact trees and generated surface strings. All leaves are taught beforehand. The shallow control uses the same induced rules, with a fixed maximum tree depth 1 for NP and 2 for statements; exact lookup is a simple memorization control. This is a designed in-distribution compositional generalization test, not a held-out natural-text corpus or comparison against a strong external grammar learner.

| Depth | Exact lookup | Shallow parsing | Recursive parsing | Recursive generation |
|---:|---:|---:|---:|---:|
| 1 | 0/40 | 40/40 | 40/40 | 40/40 |
| 2 | 0/40 | 20/40 | 40/40 | 40/40 |
| 3–8 | 0/240 | 0/240 | 240/240 | 240/240 |
| Total | 0/320 | 60/320 | 320/320 | 320/320 |

Longest held-out example: 64 tokens. No parse budget exhaustion. After two additional paraphrase examples, 3/3 independently composed paraphrase cases parse correctly (0/3 before). The experiment reuses the actual regulated frontier for construction-hypothesis evaluation: both exhaustive FIFO and regulated order examine 25 candidates and admit 22; regulation incurs 25 additional priority queries. This validates transfer of the search machinery, not a speed improvement. Ambiguity discrimination, creative equivalence reification, proof replay, a nonentailed query, invalidation of stale equivalences, restoration and retention of 38 prior instruction objects (26 calculus/search and 12 flat linguistic) pass. `verify_student.py`, `verify_linguistic.py`, `verify_linguistic_http.py` and `verify_unified.py` also pass. HTTP and JavaScript syntax checked; graphical browser operation has not been tested end-to-end.

## Controls and resource safeguards

`:rec-help`, `:rec-status`, `:rec-load PATH`, `:rec-teach "text" 'JSON tree'`, `:rec-parse "text" [sort]`, `:rec-generate 'JSON tree'`, `:rec-say "text"`, `:rec-create "text" [sort]`, `:rec-equivalents "text"`. Same `:save`, `:restore`, `:inspect` commands as before. The recursive adapter uses the existing 80-token limit, a depth limit of 12, 150,000 chart work units, 64 meanings per chart entry, up to 32 generated surfaces per call, 1000 compiled surfaces, and the existing million-pair join limit. Bounded/incomplete search is not proof of impossibility. Facts and grammar survive normal checkpointing; transcript display is ephemeral. New semantic alignment examples must be explicitly supplied; the machine can acquire new facts in ordinary dialogue but cannot infer arbitrary meanings merely by hearing sentences.

## Student challenges

1. Extend the lexicon and test untrained combinations without additional rule lessons.
2. Teach a construction with reversed child order and try repeated roles; analyze competing hypotheses. Supply discriminating examples.
3. Teach two new paraphrases, then explore how equivalence class size changes with nesting depth. Verify that new grammar invalidates stale derived relations.
4. Construct a different three-atom deduction, compare FIFO and regulated proof search, and ask a nonentailed question. Keep truth and search priority distinct.
5. Measure chart work, ambiguity and budget limits as depth grows. Design a stronger natural-language test with unseen structures, agreement, pronouns or attachment. Do not equate exact recovery of the teacher grammar with general linguistic intelligence.

Freeze the experimental baseline here. Productive recursive construction, native finite composition, supervised grammar-hypothesis discovery and reuse of mathematical education are demonstrated. Autonomous grammar invention, open-domain grounding, reference, robust dialogue, general first-order language and native cyclic recursive execution remain research objectives.
