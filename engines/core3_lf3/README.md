# Core 3 LF3 (15 December 2026)

**Start with [LF3_README.md](LF3_README.md).** LF1/LF2 and the documentation below are historical reference material.

# Core 02 experimental branch — read [SPLIT_FIELDS_README.md](SPLIT_FIELDS_README.md) first.

The School 04 text below is historical reference documentation.

# Syn²Pre School 04 — CoreISA 0.1

**Pasquale Caianiello** · DISIM, University of L’Aquila, Italy  
**Documentation edition:** 4 December 2026 · Appendices A and B  
**AI-assisted:** development, experiments and documentation with OpenAI ChatGPT.

The default Human Control interface is an observation console. Commands start with `:`; complete observations educate the active instruction-relation, and partial observations with `?` or `NaN` request completion.

## Start

```sh
bash launch.sh
```

Open http://127.0.0.1:8782. The first launch installs NumPy and Pillow in a local virtual environment if necessary. The advanced laboratory remains at `/advanced`. For terminal Human Control, run `bash launch.sh --terminal`.

```text
:new
:educate classifier
5.1 3.5 1.4 0.2 setosa
7.0 3.2 4.7 1.4 versicolor
5.0 NaN 1.5 0.2 ?
```

The first labelled sample sets the input width. Use `:freeze` to stop acquisition, `:learn` to resume, `:objects` to see native objects, and `:inspect classifier` to inspect its witnesses. Save work before `:new`.

## Documentation and examples

- [Relational analysis and technical reference (PDF, 65 pages)](TECHNICAL_MANUAL.pdf), also served at `/school/manual.pdf`. The original command-reference Markdown and HTML remain available at `TECHNICAL_MANUAL.md` and `/school/manual`.
- [Command catalogue (JSON)](docs/commands.json): 120 command names, checked against the dispatcher.
- `school/experiments/records/`: ordinary scripts for the default observation console.
- `school/experiments/tree.json`: editable experiment registry.
- `evidence/school04/`: regression tests and recorded batch results.

```sh
bash launch.sh --script-batch school/experiments/script_batch.json --output-dir school/results/run01
bash launch.sh --school04-verify
```

The original advanced laboratory, benchmarks, curricula and specialized interfaces remain in the distribution; historical School 03 instructions are archived under `reference/school03_manual/`. The underlying native CoreISA, OS and dyad are unchanged. The new interface uses explicit finite witness relations, not a new classification or prediction algorithm.

## Developmental studies

`studies/` contains the complete archived experimental packages, plus extracted scripts, samples, statistics and plots. See Appendix A for the newborn survey and Appendix B for the matched SynPre / Syn²Pre comparison. To reproduce the studies, install the optional dependencies described in `studies/README.md`.

The documentation edition does not alter native CoreISA, OS, dyad, acquired curricula or stored benchmark evidence.
