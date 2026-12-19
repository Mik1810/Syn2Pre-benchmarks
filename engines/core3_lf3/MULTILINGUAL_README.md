# SynPre 2.0 — Multilingual laboratory 01 / Student Release 04

## Objective and scientific boundary

This release changes the goal from minimal bootstrap induction to operational competence. The existing SynPre 2.0 kernel, sensory dashboard, symbolic calculus, regulated search, flat and recursive language experiments remain. The new panel uses a substantial external language resource, an explicitly taught trilingual concept vocabulary, persistent native relations, bounded reasoning, and optional language-model assistance. The model's general linguistic knowledge is not counted as acquired SynPre knowledge. No model weights or internet API key are bundled. Do not equate retrieval of similar sentences with translation or teacher-supplied templates with learned syntax.

## Install on Ubuntu

Full distribution: extract `SynPre_Student_Release_04.zip`, enter its directory, run:

```bash
bash prepare_multilingual.sh
bash launch.sh
```

Add-on: stop the current Release 03 server, back up `lab.html`, `unified_lab.py` and your state file, extract `SynPre_Multilingual_Education_01.zip` over your existing installation, and run those same commands. Existing curricula and checkpoints need no conversion. The dashboard should report Unified Stream UI 1.3. Preparation creates/reuses `.venv`, installs numpy/scipy as needed, and builds a local SQLite FTS5 index and bilingual candidate table. It needs approximately 200–300 MB free disk space, plus Python dependencies; more if Spanish is added. Building may use hundreds of MB of RAM and can take longer on older computers. Run preparation only once per corpus version, with the server stopped. The prepared database is excluded from distribution so students can reproduce it from the included source archive. Do not replace the live database while a presentation is active.

In Human Control:

```
:ml-load
:ml-status
:save multilingual_01.json
```

For an already educated machine, only these new commands are necessary. On a newborn you may additionally load `:load curricula/student_01_all.json`, `:ling-load curricula/ling/02_grounding.json` and `:rec-load curricula/ling/00_recursive_all.json` to acquire the earlier educations. They are separate from the new multilingual mode. The full dashboard's new panel has language selectors, Talk, Vocabulary, Translation evidence, an optional model button and a proposal-approval control. The original console remains the complete control interface. Stop background sensory execution before dialogue. A modifying command abandons any paused sensory cursor, as in Release 03.

## Resources and epistemic roles

| Resource | Role | Persistent representation |
|---|---|---|
| Italian–English Tatoeba corpus | Large attested example memory | Indexed SQLite corpus, full attribution |
| Distributional bilingual word candidates | Suggest lexical correspondences | Indexed, ranked associations, not certified synonyms |
| 147 concept IDs, 441 trilingual entries | Shared teacher-supplied semantic vocabulary | `multi.lexicon`, a native bipolar instruction |
| 55 starter propositions | Elementary seed world | `multi.facts`, a native instruction, source labels |
| User testimony and approved proposals | Growth through interaction | Native fact relation, checkpointed |
| User-approved lexical aliases, translation pairs and replies | Explicit acquisition | Native lexicon, `multi.translations`, `multi.dialogue` |
| Optional WordNet/OMW | Sense-level lexicon | External tool, not automatically installed in native memory |
| Optional local model | Open-ended interpretation and expression | Explicitly labeled external outputs and bounded episodic record |

### Corpus provenance

`resources/ita-eng.zip` is the user-supplied 2026-02-13 ManyThings/Tatoeba file (403,478 pairs). It is redistributed unchanged, including `_about.txt` and the individual Tatoeba sentence attribution field on every row. The original data is CC BY 2.0 (France); credit ManyThings (https://www.manythings.org/anki/) and Tatoeba (https://tatoeba.org/). The original corpus can contain errors. The test corpus is grouped by normalized English source: SHA-256 modulo 50 selects test groups, so no held-out normalized English source occurs in the training index. Reverse Italian sources are not independently split. Counts: 395,379 training pairs, 8,099 test pairs; 14,648 English and 29,924 Italian distinct training word forms. They are not lemma or sense counts. Normalization uses Unicode casefolding, punctuation separation and preserved diacritics. Case/punctuation equivalence is lossy.

The full Spanish corpus was unavailable in the build environment. The starter vocabulary and dialogue templates support Spanish; large-scale corpus retrieval and lexical associations presently cover English and Italian only. To add the Spanish–English archive, download `spa-eng.zip` from https://www.manythings.org/anki/ and run, while stopped:

```bash
bash prepare_multilingual.sh --spanish /path/to/spa-eng.zip
```

The builder accepts the same three-field archive format, maintains original attribution, and adds the Spanish index and English–Spanish word associations. Italian–Spanish corpus lookup uses an exact English pivot, never a chain of approximate results. This third-corpus import is implemented, not evaluated on a full Spanish archive here.

### Open Multilingual WordNet (optional)

Install the NLTK interface and resources locally:

```bash
.venv/bin/python -m pip install nltk
.venv/bin/python -m nltk.downloader wordnet omw-1.4
```

Then use `:ml-omw it cane` or the WordNet senses button. The tool shows distinct synsets, their English definitions and available English/Italian/Spanish lemmas. OMW includes wordnets under their individual licenses; see https://omwn.org/omw1.html and the NLTK data packages. This lookup is optional, requires network access during preparation, and was not executed against the actual resource here because downloads were unavailable. Do not merge polysemous entries solely on shared strings.

## Tutorial: native conversational growth

```
:ml-say it "Ada vive a Roma."
:ml-say es "¿Dónde vive Ada?"
:ml-say en "Who lives in Rome?"
:ml-say it "Vivo a Milano."
:ml-say es "¿Dónde vivo?"
:ml-say es "Nora ama el café."
:ml-say en "Who likes coffee?"
:ml-say en "Is it true that a dolphin is an animal?"
:ml-say it "Che cos'è un quadrato?"
:ml-say en "Calculate (2+3)**4 / 7"
:inspect multi.facts
```

The native relation stores canonical triples `[subject, predicate, object]`, e.g. `[ada,lives_in,rome]`. Language-specific realizations are linked to concepts, not assumed to be globally synonymous. A fact is recorded as testimony, not automatically established truth. A missing fact returns unknown, not false. The graph traversal uses native masked completion for each hop, with a Python worklist; `is_a`, `located_in`, `part_of` are teacher-selected coarse transitive predicates. The evidence includes every contributing fact and its source. Use `:ml-retract nora likes coffee` to retract exactly one triple. There is no general treatment of negation, time, intensional semantics, contradictions or coreference. The grammar uses teacher-supplied finite templates and is not a robust parser for unrestricted speech. In particular use simple single-clause assertions when recording facts; complex or ambiguous sentences should be handled by the external interpreter and approved explicitly.

### Enlarge knowledge and language deliberately

```
:ml-teach iris studies logic
:ml-alias es computer computadora
:ml-translate es it computadora
:ml-pair it es "una frase mai vista" "una frase nunca vista"
:ml-translate es it "una frase nunca vista"
:ml-learn it "Come va il laboratorio?" "Il laboratorio è pronto."
:ml-say it "Come va il laboratorio?"
:ml-query en iris studies ?
:ml-status
:save multilingual_02.json
```

A learned dialogue reply is an approved example, not a theorem. The bilingual phrase pair is reversible and stores explicit approval. Lexical aliases may conflict; ambiguous concepts are rejected on parsing and require teacher clarification. Do not overwrite `multi.*` objects with unrelated console commands. There is a namespace check when the adapter is invoked but no kernel-level immutable protection; a deliberate direct overwrite can still damage memory. Repeated `:ml-load` adds missing starter lexical entries, but does not restore retracted starter facts.

## Corpus experiments

```
:ml-lex en dog
:ml-lex it cane
:ml-translate en it "I love you."
:ml-translate en it "A peculiar experimental sentence about a blue planet."
```

Exact indexed source matches and the shared native dictionary return labeled attested or approved correspondences. Otherwise the FTS index supplies related example sentences with similarity and individual attribution. Approximate examples are never displayed as exact translations. Word links use binary sentence incidence matrices `X`, `Y`, sparse `X.T @ Y` for co-occurrence, and a support-corrected Dice score `2*c/(f_x+f_y)*c/(c+3)`. They are candidates for education, not word alignment ground truth. Rare words below four paired occurrences are excluded. The association file contains 168,559 directional links across the two languages. In a separate teacher reference of 145 single-word English–Italian pairs, the expected Italian spelling is first for 115, among the top five for 125. This is a small nonrepresentative lexical diagnostic, not accuracy on open vocabulary. The 100/100 indexed example lookup is a training retrieval test; among 40 randomly selected held-out utterances, similar examples were found for all, and exact lookup returned none by construction. Translation correctness of those examples is not asserted.

## Optional general linguistic competence via a local model

Install Ollama from https://ollama.com/download/linux using its official instructions. Choose a locally available model; for example Qwen2.5 7B supports the three languages, with a model download of about 4.7 GB (runtime memory is larger). On limited hardware a smaller model may be necessary. Model licenses and sizes differ, see https://ollama.com/library/qwen2.5. Example (after installing Ollama):

```bash
ollama pull qwen2.5:7b
# Ensure the local Ollama server is running on its normal loopback port.
export SYNPRE_OLLAMA_MODEL=qwen2.5:7b
bash launch.sh
```

Choose the model fallback checkbox in the Multilingual panel or explicitly use:

```
:ml-chat en "Could you explain how a proof by contradiction works?"
:ml-assist it "Iris si dedica allo studio della logica."
```

The adapter requests structured JSON over `http://127.0.0.1:11434/api/chat` (https://ollama.com/blog/structured-outputs). The external model receives the utterance, at most 30 selected recorded facts, eight approved dialogue examples and six recent unverified assisted turns. It can propose an assertion or map a question to a query pattern, or provide general conversation. If a valid query retrieves native evidence, SynPre returns the native answer with tool-interpreted provenance. The interpretation may still be wrong. Otherwise the tool response is explicitly unverified. A proposed fact remains pending until approved:

```
:ml-accept 1
:ml-say es "¿Qué estudia Iris?"
:inspect multi.facts
```

Inspect the actual proposed fact before accepting. A new assisted turn replaces the pending proposals; up to 30 unverified assisted exchanges are retained in a separate native object for continuity, never automatically incorporated as facts. Use `:ml-learn` to retain an approved reply. `:ml-chat` falls back only for utterances the offline grammar cannot interpret, not for understood questions lacking evidence. Use the explicit assistant button for an open-ended task. The local model and corpus can supply language and knowledge but do not change the SynPre kernel. The local API contract and proposal/accept/query path were tested with a mock model response; **no real model is bundled or was executed in the verification environment**. Its open-ended quality, latency, adherence to the schema and multilingual accuracy need examination on an actual installed model. The adapter does not execute model-produced commands or code. The optional arithmetic tool uses a bounded AST parser and exact rational arithmetic, independent of the model.

## Evaluation and student exercises

Run independently of the live server, after preparing the database:

```bash
OPENBLAS_NUM_THREADS=1 .venv/bin/python verify_multilingual.py
OPENBLAS_NUM_THREADS=1 .venv/bin/python verify_multilingual_http.py
```

`multilingual_results.json` includes diagnostic outputs, reference words, held-out example retrieval, and the 3×3 language matrix. The controlled cross-language test uses 90 novel names, one living-location construction per language, and 10 tests per language pair. All 90 passed; six additional deduction chains were independently replayed. Prior objects (38) remained unchanged through the education and checkpoint reload. HTTP control and JS syntax checks passed, and the earlier student curriculum verifier passed. This is not a broad chatbot benchmark; GUI browser interaction and actual pretrained-model quality still need local evaluation.

Suggested serious investigation: install a multilingual model and perform three arms on a frozen set of at least 100 natural questions and 100 interactive learning episodes across the three languages: (A) external model alone, (B) native linguistic/semantic memory and corpus without a model, (C) integrated machine. Test immediate and delayed recall, conflicting testimony, language switching, paraphrases, reasoning over newly taught facts, uncertainty and provenance. Separately test 100 novel translations using independently judged references. Measure correctness, coverage, unjustified assertions, response latency and transfer after model disconnection. Use a held-out test set; no test utterance or answer should become education prior to evaluation. Only improvement that survives disconnection of the tool counts as persistent acquired competence.

## Files and commands

`multilingual.py`, `multilingual_corpus.py`, `multilingual_alignment.py`, `curricula/multi/lexicon.tsv`, `curricula/multi/world.json`, `prepare_multilingual.sh`, `requirements_multilingual.txt`, `verify_multilingual.py`, `verify_multilingual_http.py`, `multilingual_results.json`, and the patched `lab.html`/`unified_lab.py`. `:ml-help` prints the actual command vocabulary. The native kernel is unchanged. Earlier releases remain available as reference experiments. The add-on includes the source corpus; rebuild the index rather than copying a database from another machine.
