# SynPre Raw Language 01 — a single-stream proof of concept

This add-on targets the Lesson 2 and Lesson 3 full browser/terminal laboratories. It preserves the exact native core and OS and all existing machine checkpoints. It introduces a **separate** raw sensory panel; the old parser-based panels remain available as comparisons and are not used in this experiment.

## Launch the standalone laboratory

Extract `SynPre_RawLanguage_Lab.zip` into a fresh directory, enter `SynPre_RawLanguage_Lab`, and run `bash launch.sh`. Stop any other SynPre server on port 8773 first. This release has its own default `raw_language_browser.json` checkpoint. Terminal mode: `bash launch.sh --terminal`. The new section is **Raw character laboratory — no parser**, immediately above the original Linguistic laboratory. Existing Lesson 2/3 installations can instead use the separate `SynPre_RawLanguage_01.zip` add-on.

## Experiment from Human Control

Stop any running presentation. A newborn is convenient but optional: do not use `:new` unless you have saved the old machine. New object names use the `raw.` namespace; choose a fresh state if those names already exist (the native curriculum intentionally replaces named derived objects).

```
:save checkpoints/before_raw.json
:raw-learn raw.delay4 4 raw_education/history.txt
:load raw_education/develop.json
:objects
:raw-check raw.observed raw_education/probe_good.txt
:raw-check raw.syntax raw_education/probe_good.txt
:raw-check raw.syntax raw_education/probe_bad.txt
:raw-next raw.syntax "cat "
:raw-next raw.syntax "cats"
:raw-mask raw.syntax "cat ...." 4,5,6,7
:save checkpoints/raw_language.json
```

`raw.observed` rejects the withheld good example. `raw.syntax` supports every consecutive eight-character window in it, but rejects at least one window in the agreement violation. `:raw-next` displays alternative compatible right boundary blocks, not a weighted mean of character codes. The mask is a separate list of coordinate indices; even `?` is an ordinary literal character in the raw text. Quoting is Human Control syntax only. `:raw-text raw.syntax "the cat runs."` is a convenient explicitly compiled control query; use the raw panel for genuinely uninterpreted text.

In the raw sensory panel select `raw.syntax` as Object, type `the cat runs.` and click Check support, then type `the cat run.`. Try `cat ` (including the trailing space) or `cats` and click Complete right boundary. Learn raw stream expects an empirical relation name (`raw.delay4`), not a constructed one. You can paste your own raw educational history or load the text file into the panel. Reapply the Human Control curriculum after changing the history. Browser text areas may normalize line endings; `:raw-learn` and `:raw-check` read exact UTF-8 bytes without trimming.

## Mathematical construction

All 672 characters in history.txt are observed as one serial stream, with a fixed-width causal delay filter (4 Unicode code points in chronological order), advancing one character per sample. No word boundaries, token categories or sentence markers are detected. The original `Lab.step` empirical acquisition stores triples of successive delay vectors (left at t−2, center t−1, right t). The left and right vectors therefore represent lag 2. `raw.delay4` has 208 witnesses. The native quotient consolidates identical endpoint/cost realizations. Native composition constructs the lag-4 relation A = T ∘ T with 358 distinct endpoint relations, each corresponding to two adjacent 4-character blocks. Native reflection and composition construct E = A⁻¹ ∘ A (shared continuation), then G = A ∘ E. A native quotient produces `raw.syntax` (472 distinct endpoint relations). E is a similarity relation, not necessarily transitive; this is one expansion step, not an unrestricted equivalence closure.

The teacher's curriculum explicitly selects these generic transformations. The machine is not autonomously discovering the delay width or the sequence of operators. Four-character blocks are useful for this small controlled universe; they are not words and are not a generally adequate context length. The expansion can introduce unsupported linguistic structures in other corpora. `raw.check` tests every fully observed adjacent window via native hard completion; its summary is a generic host readout, not a native grammaticality or truth judgement. The original empirical acquisition rule resides in Lab, outside the mathematical kernel, as in Lesson 1. No language-specific algorithm is added to it. Native exact completion and join still scan finite witness populations.

## Independent examination

From the installed lab directory:

```bash
.venv/bin/python verify_raw.py
.venv/bin/python verify_raw_http.py
```

The first builds fresh machines in temporary directories, tests 48 supplied sentences, 24 withheld correct combinations and 24 number-agreement violations, checks frozen relation integrity, repeats under bijective relabeling of every character (including space, full stop and newline), and repeats using a deliberately incorrect education. `raw_education/examination.json` is the independent examiner's labelled set, never read by the sensory runtime; only `history.txt` and native `develop.json` are used for education. The 48-sentence corpus and split are deliberately constructed for this proof of concept, not a statistical benchmark of English. The alternate `opposite.txt` changes only the teaching stream and reverses the withheld grammatical preferences. `results.json` contains exact flags, window counts, audit and native hashes.

Measured results: A supports 48/48 training, 0/24 withheld correct, 0/24 violations. G supports 48/48 training, 24/24 withheld correct, 0/24 violations. With opposite history, G supports 0/24 original withheld correct and 24/24 violations. A bijective relabeling preserves every flag. The second verification runs the actual HTTP console and raw sensory endpoint; it checks literal `?`, literal `:new`, persistence and native construction.

This is syntax induction by experience and generic relational development in a tiny fixed-length setting, not open-ended language understanding, learned tokenization, autonomous grammar discovery or a conversational agent. The existing external linguistic parser is neither called nor needed on this route. The next research step is to educate a general procedure that selects context widths, discovers higher-level reusable objects, and regulates relational expansion without task-specific orchestration.
