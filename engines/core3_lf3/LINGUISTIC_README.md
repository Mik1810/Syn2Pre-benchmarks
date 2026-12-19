# SynPre 2.0 — Linguistic education, pilot 01

This add-on targets **Student Release 02 / Unified Stream UI 1.0**. It preserves the kernel, the existing symbolic-calculus and search curricula and the original sensory/background execution mechanisms. It adds a linguistic panel to the same dashboard and routes colon commands to a teacher-supervised construction-learning adapter. It is an initial controlled-language chatbot, not a general-purpose language model.

## Install and start

From the existing SynPre directory, stop the server. Back up `unified_lab.py`, `lab.html`, and your current machine checkpoint. Extract the add-on into that directory, then run `bash launch.sh`. Open http://127.0.0.1:8773 and look for **Unified Stream UI 1.1 • Linguistic Lab**. Hard-refresh the browser if needed. No new dependencies are required. The installed state need not be reset. The `ling.` namespace is reserved for the adapter; an existing unrelated object with that prefix is rejected. Do not manually edit linguistic tables while using the adapter.

You can also use a fresh isolated experiment by starting `.venv/bin/python lab.py --state linguistic_state.json --port 8773` after stopping the other server. All examples, induced constructions, recorded assertions and episodes are stored in the same machine checkpoint. The adapter holds no independent persistent database. As with all local checkpoint files, use only trusted educational and state files. Dialogue is stored locally in the checkpoint; avoid entering confidential information and save/share checkpoints accordingly.

## First contact: no learned grammar

In the Human control terminal (one command per execution):

```
:save before_linguistics.json
:ling-status
:ling-say "Hello!"
:ling-load curricula/ling/01_contact.json
:ling-say "Hello!"
```

The first response is a bracketed diagnostic that the language is unknown. The second is the taught reply. The dashboard's Linguistic laboratory panel provides a plain-text utterance input, Say, Understand only, teaching, lesson selection and an inspectable transcript. You can use those controls instead of typing the equivalent colon commands. Clearing the displayed transcript does not delete persistent episodes. Use `:inspect ling.episodes` or the Memory panel to examine the stored episodes.

## Grounding, comprehension and expression

Load the second lesson. It supplies six annotated incoming examples and four annotated outgoing examples, using *likes* as the first predicate. The examples describe syntax/meaning, not facts about the world.

```
:ling-load curricula/ling/02_grounding.json
:ling-understand "Cara likes cocoa."
:ling-say "What does Cara like?"
:ling-say "Cara likes cocoa."
:ling-say "What does Cara like?"
:ling-say "Who likes cocoa?"
:ling-status
```

The machine first recognizes the unseen statement, but has no recorded answer. The assertion then adds a fact. Both questions produce `Cara likes cocoa.` using acquired answer constructions. The two question directions correspond to two ways of completing the same stored relation. `:ling-understand` does not add a fact or episode; native execution ticks still advance. `:ling-generate answer likes cara cocoa` can generate an expression without recording it as a fact.

An input frame has four fields: `act relation subject object`. Roles use one lexical token; `?` denotes a queried subject or object. Supported acts are `assert`, `ask_object`, `ask_subject`, `answer`, `ack`. No externally supplied English grammar, pretrained embeddings, or LLM calls are used. The act vocabulary, frame schema and semantic scheduling are host-defined bootstrap scaffolding. Case is normalized and output punctuation is reconstructed by a small generic detokenizer. A bracketed reply is a host diagnostic, not acquired natural language. The system treats recorded assertions as testimony, not independently verified truth. It does not infer a fact's negation merely because it has not been told the fact.

## Growing language during interaction

Try a previously unseen question form:

```
:ling-say "Tell me what Cara likes."
:ling-ground "Tell me what Alice likes." ask_object likes alice ?
:ling-ground "Tell me what Bob likes." ask_object likes bob ?
:ling-say "Tell me what Cara likes."
```

The first utterance is unknown. The two contrasts teach a reusable construction. The final utterance queries the earlier recorded fact. Neither Cara nor cocoa appears in the grounding lesson. A user can teach new expression forms, too:

```
:ling-express "Alice is fond of tea." answer likes alice tea
:ling-express "Bob is fond of coffee." answer likes bob coffee
:ling-generate answer likes cara cocoa
```

Multiple valid generations are exposed in the evidence; the pilot uses the first one for conversational output. To teach an exact dialogue exchange without an explicit semantics, use `:ling-pair "How are you?" "I am ready to learn."`. This only memorizes a single exchange; it is not productive linguistic competence.

When conflicting labels are supplied for one utterance, comprehension reports ambiguity. To explicitly supersede earlier grounding, use `:ling-correct "utterance" ACT RELATION SUBJECT OBJECT`. Prior conflicting annotations are retained in `ling.revisions`; derived comprehension constructions are rebuilt. Earlier facts and interaction episodes are not retroactively reinterpreted or retracted. There is no fact-level revision/negation mechanism yet. Human correction is distinct from the chatbot's own generated response: episodes are observations, never automatically promoted to trusted grammar examples.

## Transfer and conservation

```
:ling-understand "Dara reads essays."
:ling-load curricula/ling/03_transfer.json
:ling-say "Dara reads essays."
:ling-say "What does Dara read?"
:save after_linguistics.json
```

The third lesson adds another grounded predicate and examples of the same kinds of acts. A variable predicate is allowed in a construction only when it is a previously grounded predicate; a generic three-word assertion pattern does not turn every unfamiliar verb into an accepted predicate. This is a conservative prototype guard, not a complete lexical or syntactic type system.

The linguistic objects are additive with respect to the calculus and search curricula. Within the linguistic namespace, derived templates can be rebuilt after new evidence. They are not protected against arbitrary manual console overwrites; keep checkpoints. The linguistic panel requires a stopped sensory stream. `:ling-status` and `:ling-help` are permitted during background execution. Other linguistic activities, like original computational commands, invalidate a paused stream cursor after confirmation in the dashboard. The browser does not drive background execution. A conversation is a sequence of user-driven turns, not a continuously running autonomous agent.

## How the machine works

A paired example is an observed relation between a sequence of token addresses and four semantic coordinates. Every persistent table is a native `Instruction`. `ling.example.parse.*` and `ling.example.emit.*` hold aligned examples; `ling.pattern.parse.*` and `ling.pattern.emit.*` hold induced construction families. Surface constants and semantic constants occupy the two native interfaces, while the witness describes the variable-role correspondence. Each family has a surface mask and frame mask. Exact bipolar completion selects compatible witnesses using the observed constants; host code copies the variable roles. For generation, the other interface is clamped. Candidate constructions are induced by comparing same-length examples with the same act: all differences must be accounted for by corresponding changed semantic roles. Repeated role occurrences must agree. Candidate comprehension constructions inconsistent with other supplied examples are removed. A new interpretation must be supported by an example or compatible construction. Multiple distinct frame interpretations are reported, not averaged or treated as established truth.

The current comparison routine is pairwise anti-unification, not a learned general grammar induction algorithm. It requires aligned examples and single-token roles and does not discover arbitrary recursive structure. Role copying, tokenization, generalization, predicate guards, fact insertion, conversational scheduling and formatting are implemented in Python. Native completion selects compatible exemplars/constructions and performs the factual forward/backward query. The engine is not an end-to-end native cyclic program. No calls to the Internet or external AI are made.

| Native object family | Meaning |
|---|---|
| `ling.lexicon` | Token and utterance/reply address registry (numeric identifiers; no semantic embedding) |
| `ling.example.parse.*` | Teacher-aligned incoming utterance to semantic frame |
| `ling.example.emit.*` | Teacher-aligned expression examples, queried from the semantic side |
| `ling.pattern.*` | Generalized finite construction witnesses; derived, replaceable |
| `ling.facts` | (predicate, subject) ↔ object, from received assertions |
| `ling.exchange.*` | Exact dialogue pairs |
| `ling.episodes` | Prior user inputs and system responses, including diagnostics; not trusted teaching pairs |
| `ling.revisions` | Superseded grounding examples (when present) |

Because exact completion uses witness support, categorical IDs are not treated as meaningful numerical distances in the linguistic interpretation. Never interpret an arithmetic mean of token IDs as a linguistic answer. Each compatible witness is interpreted individually.

## Roadmap toward full linguistic competence

This is a research curriculum, with explicit milestones and held-out examinations. The initial prototype implements only the first two/three stages in a bounded form. Later stages must reuse acquired objects and existing educations rather than treating a conventional parser or LLM as the solution.

| Stage | Competence | Experience format | Criterion |
|---|---|---|---|
| L0 Contact | Turn taking and exact responses | Dialogue pairs | Recall / abstention on novel input |
| L1 Grounding | Word roles and simple acts | Contrasting annotated scenes or utterances | Novel entity substitution, two directions |
| L2 Construction | Paraphrase, predicate transfer | Corrected and contrasted forms | Novel combinations and syntax, ambiguity |
| L3 Hierarchical grammar | Multiword phrases, recursion, composition | Structured examples at varying depths | Generalize to unseen depths and phrase combinations |
| L4 Situated semantics | Objects, actions, time, reference, negation, quantification | Shared environments and demonstrations | Execute and verify novel commands, grounded truth |
| L5 Dialogue | Anaphora, ellipsis, context, clarification, repair | Multi-turn interactions with contrastive context | Correct context-sensitive interpretation and repairs |
| L6 Reasoning in language | Compose meaning with calculus, search, tools | Language-to-task demonstrations and checked proofs | Correct, grounded reasoning in unseen tasks |
| L7 Self-regulated education | Ask clarifying questions, select useful teaching experiences, consolidate and revise | Interaction, feedback, replay, independent evaluation | Sample efficiency, retention and transfer without uncontrolled drift |

Do not equate language competence with a memorized response dictionary. Evaluate separately: perception/segmentation; interpretation; truth or action grounding; expression; contextual inference; uncertainty; new-rule acquisition; retention. Use raw conversational experiences for hypothesis generation, feedback or independent grounding for validation, and disjoint test dialogues for examination. Next research task: derive symbolic phrases and typed compositional transformations from examples, using SynPre's own composition and quotient operations and the bilateral observer. That is the bridge from this host-assisted finite construction learner toward a native, indefinitely growing grammar.

## Verification

Run in the installation root:

```
OPENBLAS_NUM_THREADS=1 .venv/bin/python verify_linguistic.py
OPENBLAS_NUM_THREADS=1 .venv/bin/python verify_linguistic_http.py
OPENBLAS_NUM_THREADS=1 .venv/bin/python verify_student.py
OPENBLAS_NUM_THREADS=1 .venv/bin/python verify_unified.py
```

The first test uses 36 fixed unseen controlled-language probes, 12 new conversational assertions, 24 forward/reverse questions, paraphrase learning, ambiguity/correction, unknown predicate and nonlexical-role tests, and restore. The second tests actual HTTP commands, quoted text and dashboard delivery. The original curriculum and 40,000-sample streaming regression were rerun successfully. The JavaScript was syntax-checked, but the graphical browser interaction has not been tested end-to-end. Results are in `linguistic_results.json`. The test set is small and deliberately matches the intended construction family; it establishes controlled productive substitution, not generalization to natural language as a whole. The system currently rebuilds example-derived constructions pairwise and saves state at each conversational command; large-scale linguistic acquisition requires a different indexing/consolidation mechanism.
