# SynPre — Linguistic Assimilation Pilot 01

Experimental add-on to **Student Release 04**. This is a controlled multilingual replay, not an unrestricted-language benchmark and not a measured live-LLM comparison. The environment used to build it had no installed local language model. The annotation curriculum consists of assistant-authored teaching examples and is supplied as explicit approved data. No model call or corpus retrieval is used during the reported examination. The code does not change `synpre/core.py`, `synpre/os.py`, the previous educational curricula or the multilingual fact semantics.

## Install

Stop the dashboard server. From the Release 04 root, preserve the two interface files before extracting this archive:

```sh
cp unified_lab.py unified_lab.py.before_assimilation
cp lab.html lab.html.before_assimilation
unzip -o ~/Downloads/SynPre_Linguistic_Assimilation_01.zip -d .
bash launch.sh
```

This add-on targets the exact Release 04 interface files; it is not intended for arbitrary later releases. It adds `:ac-` commands to the existing Human Control console. It does not replace the ordinary multilingual panel or `:ml-` commands. The controller was exercised programmatically, including restore; no graphical browser test was performed. Existing state files remain compatible. Save a checkpoint before experimenting. Stop any running stream before education or execution. As with other linguistic commands, execution/modification abandons a paused presentation cursor.

## Try the curriculum

```text
:ml-load
:ac-load curricula/multi/acquisition_frames.json
:ac-status
:ac-say it "Elena Moretti si dedica allo studio di logica."
:ac-say es "¿A qué materia dedica sus estudios Elena Moretti?"
:ac-say en "Could you tell me what Elena Moretti is studying?"
```

The Spanish question succeeds. The final English question initially returns `unparsed`. Teach it with two distinct examples (a dash indicates an unknown role):

```text
:ac-observe en forward studies "Could you tell me what Julia Reed is studying?" "Julia Reed" -
:ac-observe en forward studies "Could you tell me what Daniel Bell is studying?" "Daniel Bell" -
:ac-say en "Could you tell me what Elena Moretti is studying?"
:ac-correct "elena moretti" studies logic mathematics
:ac-say es "¿A qué materia dedica sus estudios Elena Moretti?"
:ac-say it "Elena Moretti si dedica allo studio di logica?"
:inspect multi.frames
:save acquired_language.json
```

The old fact is no longer supported after the explicit correction. Unknown is not false. Assertions are recorded as testimony, not certified world truth. Avoid using the prototype on untrusted or consequential information: slot typing, scope, negation, dialogue context and reliable semantic ambiguity resolution remain incomplete. Explicit correction requires the exact old fact and retains a correction audit row. The limited punctuation/negation safeguards are not a general natural-language safety or correctness parser. The ordinary `:ml-` tools and optional LLM are still available separately. No automatic ingestion of arbitrary model output is enabled.

`:ac-observe LANG KIND PREDICATE "utterance" "subject span or -" "object span or -"` approves one linguistic annotation. KIND is `assert`, `forward`, `reverse` or `polar`. Role spans must be distinct, contiguous, and occur exactly once in the normalized utterance. The adapter abstracts them to `@s` and `@o`. At least two distinct examples for every present role are required to install a frame. `:ac-parse` inspects interpretations; `:ac-say` records a supported assertion or queries the native memory. `:ac-load` loads approved annotations, not the benchmark facts. Inspect `multi.frame_examples`, `multi.frames`, `multi.facts`, and `multi.corrections` via the ordinary console.

## Reproduce the reported experiment

From the Release 04 root (with numpy installed):

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python experiment.py --out assimilation_dev --no-specificity --cohort dev
OPENBLAS_NUM_THREADS=1 .venv/bin/python experiment.py --out assimilation_exam --cohort exam
.venv/bin/python dialogue_demo.py assimilation_exam/educated.json
```

Each cohort starts with all 38 previous educational objects and the starter multilingual world. Four predicates, three languages, four forms per predicate (statement, forward/reverse/polar question) yield 48 frames from 96 annotated examples. Each cohort adds 120 new facts and 36 edges forming 12 independent three-hop taxonomy chains. It corrects 30 earlier facts explicitly. It saves and restores a checkpoint, then asks 336 examination questions with no model or corpus calls. Novel multiword names are disjoint between cohorts and annotation examples. The intended sentence families are common to development and examination: this is generalization over slot fillers, not unseen syntactic constructions. An independent set closure checks semantic answers and verifies proof paths against the reference testimony. Six genuinely new question forms are a separate coverage stress test. The delivered checkpoint contains synthetic facts, not real knowledge; keep it separate from production.

Four controls:

* Release 04 text-only: same free-text assertions and questions, no new construction education. It may fail to recognize or misinterpret utterances outside its fixed grammar.
* Release 04 matched-memory: receives the same canonical facts and explicit corrections, but not the new frames; receives the same linguistic examination questions.
* Canonical matched-memory: that same memory queried directly using canonical triples; isolates the linguistic bottleneck.
* Stateless ideal semantic interpreter: receives only the starter knowledge, with exact interpretation supplied by the reference oracle. This is NOT a live LLM and not a fair comparison to a model with a full conversation transcript. It measures the consequence of missing retained experience.

On development, ambiguity-preserving selection without specificity answered 276/336. The 60 unresolved items matched a polar question plus a more specific wh-question. We then added a structural specificity rule: suppress a polar interpretation only if another question frame literally specializes exactly the omitted slot, has the same predicate and agrees on the retained role. It is a teacher-designed host policy, not autonomous learned regulation. The new cohort answered 336/336 with this rule. Equal-pattern distinct-predicate ambiguity was preserved. The same 336/336 were answerable in canonical matched-memory; free-text matched-memory and text-only each got 6/336 (all six were unknown replies on retraction items, not evidence of correct interpretation). The stateless oracle returned 30/336 (all retraction items were already absent from its memory). Six unseen syntactic forms remained unparsed. All 38 prior instruction definitions were unchanged. The high scores are controlled diagnostics, not general-language accuracy. There is no evidence here of a speed advantage, or of native discovery of syntax from unannotated interaction.

`results/dev.json`, `results/exam.json`, `results/dialogue.json` contain all generated utterances, approved annotations, reference answers, system responses and native evidence. Output timing is machine-dependent. `experiment.py` creates its own isolated state, never modifies live dashboard state. The code does not use a model or the bilingual corpus index for the examination. The acquired rule tables are native SynPre instructions; matching variable spans, abstracting them, the specificity policy, correction scheduling and transitive traversal are Python adapters. Native completion retrieves frame semantics and facts. It is a mechanism for retaining approved linguistic competence, not a fully internal cyclic grammar learner.

## Optional live-model comparison (not executed against a real model here)

Install and start Ollama locally. For example, after downloading a supported model:

```sh
ollama pull qwen2.5:7b
.venv/bin/python live_compare.py --model qwen2.5:7b --per-language 3 --out live_assimilation
```

Default: one predicate, 24 actual teacher calls and nine standalone examination calls. `--all-predicates` expands the experiment. The model proposes structured annotations; an independent reference gate admits only correct ones. The resulting SynPre reads new statements and answers cross-language questions without calling the model. The standalone model receives the complete assertion transcript at each test question (not just an empty context). The script records rejected annotations and transport errors. The model is called only at loopback `127.0.0.1:11434`, with a fixed schema and temperature zero. It writes results after each response; use separate output directories for different models. An unavailable or low-quality model can leave incomplete acquisition; this is part of the evaluation. The optional live script measures annotation quality and answer-set accuracy on the controlled task, not broad conversational ability, and has not been run with a live model in the development environment. The replay does not compare the hybrid system with an unrestricted LLM. For a stronger live study, independently author a broader corpus of interactions and test corrections, genuinely new syntax, multiple-turn reference, proof search and novel mathematical definitions.
